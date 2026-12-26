"""Connects to Gemini. The rest of the code only knows LangChain's BaseChatModel."""

from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI

from gearpc_agent.config import Settings


def create_chat_model(settings: Settings) -> BaseChatModel:
    if settings.llm_api_key is None:
        raise ValueError("AGENT_LLM_API_KEY is not set")
    return ChatGoogleGenerativeAI(
        model=settings.llm_model,
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        max_output_tokens=settings.llm_max_output_tokens,
        thinking_level=settings.llm_effort,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_attempts,
    )
