import pytest
from pydantic import ValidationError

from gearpc_agent.config import Settings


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
