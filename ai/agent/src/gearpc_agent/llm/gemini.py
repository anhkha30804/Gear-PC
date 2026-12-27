"""Connects to Gemini. The rest of the code only knows LangChain's BaseChatModel."""

from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from redis.asyncio import Redis

from gearpc_agent.config import Settings
from gearpc_agent.llm.rate_limit import RequestLimit
from gearpc_agent.llm.rotation import RotatingChatModel


def create_chat_model(settings: Settings, redis: Redis) -> BaseChatModel:
    if not settings.llm_api_keys:
        raise ValueError("AGENT_LLM_API_KEYS is not set")
    return RotatingChatModel(
        models=[
            ChatGoogleGenerativeAI(
                model=settings.llm_model,
                api_key=key,
                base_url=settings.llm_base_url,
                max_output_tokens=settings.llm_max_output_tokens,
                thinking_level=settings.llm_effort,
                timeout=settings.llm_timeout_seconds,
                max_retries=1,  # RotatingChatModel retries
            )
            for key in settings.llm_api_keys
        ],
        before_request=RequestLimit(redis, settings.llm_requests_per_minute).take,
        attempts=settings.llm_attempts,
    )
