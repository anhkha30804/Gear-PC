import pytest
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import SecretStr
from redis.asyncio import Redis

from gearpc_agent.config import Settings
from gearpc_agent.llm.gemini import create_chat_model
from gearpc_agent.llm.rotation import RotatingChatModel


def test_every_key_gets_a_model_from_the_settings() -> None:
    keys = [SecretStr("not-a-real-key"), SecretStr("nor-this-one")]
    model = create_chat_model(
        Settings(llm_model="gemini-test", llm_effort="medium", llm_api_keys=keys, llm_attempts=3), Redis()
    )
    assert isinstance(model, RotatingChatModel)
    assert model.attempts == 3
    assert len(model.models) == 2
    for one in model.models:
        assert isinstance(one, ChatGoogleGenerativeAI)
        assert (one.model, one.reasoning_effort, one.max_retries) == ("gemini-test", "medium", 1)
    assert "not-a-real-key" not in repr(model)


def test_missing_keys_are_named() -> None:
    with pytest.raises(ValueError, match="AGENT_LLM_API_KEYS"):
        create_chat_model(Settings(llm_api_keys=[]), Redis())
