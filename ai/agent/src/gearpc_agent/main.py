"""Builds the application and wires its parts together."""

import logging
import sys
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from functools import partial

import uvicorn
from fastapi import FastAPI
from jwt import PyJWKClient
from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg import AsyncConnection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool
from redis.asyncio import Redis

from gearpc_agent.api import chat as chat_api
from gearpc_agent.api import conversations, health
from gearpc_agent.api.auth import TokenVerifier
from gearpc_agent.api.errors import register_error_handlers
from gearpc_agent.config import Settings
from gearpc_agent.conversations.chat import ChatService
from gearpc_agent.conversations.quota import TurnQuota
from gearpc_agent.conversations.repository import ConversationRepository
from gearpc_agent.conversations.turns import TurnRepository
from gearpc_agent.graph.builder import build_graph
from gearpc_agent.llm.gemini import create_chat_model
from gearpc_agent.tools.connection import connect
from gearpc_agent.tools.gateway import ToolGateway

logger = logging.getLogger(__name__)

API_PREFIX = "/api/v1"
STARTUP_TIMEOUT_SECONDS = 10
AUTH_TIMEOUT_SECONDS = 3
# psycopg's async mode does not support the default Windows event loop.
EVENT_LOOP = "asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto"


def create_app(
    settings: Settings, create_model: Callable[[Settings, Redis], BaseChatModel] = create_chat_model
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # LangGraph's checkpointer requires these connection settings.
        pool: AsyncConnectionPool[AsyncConnection[DictRow]] = AsyncConnectionPool(
            settings.database_url.get_secret_value(),
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
            open=False,
        )
        redis = Redis.from_url(
            settings.redis_url.get_secret_value(),
            decode_responses=True,
            socket_connect_timeout=AUTH_TIMEOUT_SECONDS,
            socket_timeout=AUTH_TIMEOUT_SECONDS,
        )
        try:
            await pool.open(wait=True, timeout=STARTUP_TIMEOUT_SECONDS)
            checkpointer = AsyncPostgresSaver(pool)
            # Creates or updates LangGraph's own tables; Alembic does not manage them.
            await checkpointer.setup()
            app.state.checkpointer = checkpointer
            app.state.conversations = ConversationRepository(pool)
            if not settings.llm_api_keys:
                logger.warning("AGENT_LLM_API_KEYS is not set: chat answers 503, everything else works")
            chat = ChatService(
                app.state.conversations,
                TurnRepository(pool, settings.lease_seconds),
                build_graph(checkpointer),
                ToolGateway(partial(connect, settings.mcp_url), settings),
                create_model(settings, redis) if settings.llm_api_keys else None,
                TurnQuota(redis, settings),
                settings.evidence_mode,
                settings,
            )
            app.state.chat = chat
            app.state.token_verifier = TokenVerifier(
                PyJWKClient(settings.jwks_uri, timeout=AUTH_TIMEOUT_SECONDS), settings.jwt_issuer, redis
            )
            try:
                yield
            finally:
                await chat.close()
        finally:
            await redis.aclose()
            await pool.close()

    app = FastAPI(title="GearPC Agent", lifespan=lifespan)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(conversations.router, prefix=API_PREFIX)
    app.include_router(chat_api.router, prefix=API_PREFIX)
    return app


def run() -> None:
    settings = Settings()
    logging.basicConfig(level=settings.log_level)
    uvicorn.run(
        create_app(settings),
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        loop=EVENT_LOOP,
    )
