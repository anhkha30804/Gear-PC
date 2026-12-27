from pathlib import Path

import pytest
from pydantic import ValidationError

from gearpc_agent.config import Settings
from gearpc_agent.limits import DEFAULT_LIMITS, Limits

ENV_EXAMPLE = Path(__file__).parents[3] / ".env.example"


@pytest.fixture(autouse=True)
def ignore_local_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name in ("AGENT_HOST", "AGENT_PORT", "AGENT_LOG_LEVEL", "AGENT_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)


def test_defaults_listen_on_this_machine_only() -> None:
    settings = Settings()
    assert (settings.host, settings.port, settings.log_level) == ("127.0.0.1", 8000, "INFO")


def test_environment_overrides_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGENT_PORT", "9001")
    assert Settings().port == 9001


def test_database_password_is_not_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGENT_DATABASE_URL", "postgresql://user:hidden@db/assistant_db")
    assert "hidden" not in repr(Settings())


def test_invalid_port_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGENT_PORT", "70000")
    with pytest.raises(ValidationError):
        Settings()


def test_limits_are_settings_too(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGENT_CHAT_TURNS_PER_MINUTE", "3")
    monkeypatch.setenv("AGENT_TURN_TIMEOUT_SECONDS", "30")
    settings = Settings()
    assert (settings.chat_turns_per_minute, settings.lease_seconds) == (3, 45)


def test_api_keys_are_an_array(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGENT_LLM_API_KEYS", '["first", " second ", "", "first"]')
    settings = Settings()
    assert [key.get_secret_value() for key in settings.llm_api_keys] == ["first", "second"]
    assert "first" not in repr(settings)
    monkeypatch.setenv("AGENT_LLM_API_KEYS", "")
    assert Settings().llm_api_keys == []


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("AGENT_CHAT_TURNS_PER_DAY", "-1"),
        ("AGENT_TURN_TIMEOUT_SECONDS", "90"),
        ("AGENT_MAX_TOOL_ROUNDS", "9"),
        ("AGENT_CORRECTION_TIMEOUT_SECONDS", "50"),  # above the whole turn
    ],
)
def test_a_limit_that_would_break_the_assistant_is_refused(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        Settings()


def test_the_example_file_shows_every_setting_with_its_default() -> None:
    example = dict(
        line.split("=", 1)
        for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
        if line.startswith("AGENT_")
    )
    assert set(example) == {f"AGENT_{name.upper()}" for name in Settings.model_fields}
    assert {name: example[f"AGENT_{name.upper()}"] for name in Limits.model_fields} == {
        name: str(value) for name, value in DEFAULT_LIMITS.model_dump().items()
    }
