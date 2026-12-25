"""Connects to Gemini. The rest of the code only knows LangChain's BaseChatModel."""

from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI

from gearpc_agent.config import Settings

# Gemini counts its hidden thinking here too, so this is more than the visible answer needs.
MAX_OUTPUT_TOKENS = 4_000
REQUEST_TIMEOUT_SECONDS = 30
# Counts the first request: one retry.
MAX_ATTEMPTS = 2


def create_chat_model(settings: Settings) -> BaseChatModel:
    if settings.llm_api_key is None:
        raise ValueError("AGENT_LLM_API_KEY is not set")
    return ChatGoogleGenerativeAI(
        model=settings.llm_model,
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        max_output_tokens=MAX_OUTPUT_TOKENS,
        thinking_level=settings.llm_effort,
        timeout=REQUEST_TIMEOUT_SECONDS,
        max_retries=MAX_ATTEMPTS,
    )
