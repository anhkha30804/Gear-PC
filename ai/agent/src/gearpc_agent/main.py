"""Builds the application and wires its parts together."""

import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from jwt import PyJWKClient
from psycopg_pool import AsyncConnectionPool
from redis.asyncio import Redis

from gearpc_agent.api import conversations, health
from gearpc_agent.api.auth import TokenVerifier
from gearpc_agent.api.errors import register_error_handlers
from gearpc_agent.config import Settings
from gearpc_agent.conversations.repository import ConversationRepository

API_PREFIX = "/api/v1"
STARTUP_TIMEOUT_SECONDS = 10
AUTH_TIMEOUT_SECONDS = 3
# psycopg's async mode does not support the default Windows event loop.
EVENT_LOOP = "asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto"


def create_app(settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        pool = AsyncConnectionPool(settings.database_url.get_secret_value(), open=False)
        redis = Redis.from_url(
            settings.redis_url.get_secret_value(),
            decode_responses=True,
            socket_connect_timeout=AUTH_TIMEOUT_SECONDS,
            socket_timeout=AUTH_TIMEOUT_SECONDS,
        )
        try:
            await pool.open(wait=True, timeout=STARTUP_TIMEOUT_SECONDS)
            app.state.conversations = ConversationRepository(pool)
            app.state.token_verifier = TokenVerifier(
                PyJWKClient(settings.jwks_uri, timeout=AUTH_TIMEOUT_SECONDS), settings.jwt_issuer, redis
            )
            yield
        finally:
            await redis.aclose()
            await pool.close()

    app = FastAPI(title="GearPC Agent", lifespan=lifespan)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(conversations.router, prefix=API_PREFIX)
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
