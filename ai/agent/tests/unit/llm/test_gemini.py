import pytest
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import SecretStr

from gearpc_agent.config import Settings
from gearpc_agent.llm.gemini import create_chat_model


def test_model_comes_from_settings() -> None:
    model = create_chat_model(
        Settings(llm_model="gemini-test", llm_effort="medium", llm_api_key=SecretStr("not-a-real-key"))
    )
    assert isinstance(model, ChatGoogleGenerativeAI)
    assert model.model == "gemini-test"
    assert model.reasoning_effort == "medium"
    assert "not-a-real-key" not in repr(model)


def test_missing_key_is_named() -> None:
    with pytest.raises(ValueError, match="AGENT_LLM_API_KEY"):
        create_chat_model(Settings(llm_api_key=None))
