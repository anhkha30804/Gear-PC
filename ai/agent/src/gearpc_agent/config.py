"""The only place that reads environment variables."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from gearpc_agent.limits import Limits

# ai/.env in a checkout; it does not exist in an installed package, where only real variables apply.
_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings, Limits):
    """Everything in `Limits` is a setting too.

    Defaults are the local Compose stack. URLs that may hold a password are secret, to stay out of logs."""

    model_config = SettingsConfigDict(
        env_prefix="AGENT_", env_file=_ENV_FILE, env_ignore_empty=True, extra="ignore"
    )

    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    database_url: SecretStr = SecretStr("postgresql://postgres:postgres@localhost:5433/assistant_db")
    # The gateway's Redis: identity-service records there which accounts were logged out or locked.
    redis_url: SecretStr = SecretStr("redis://localhost:6379/0")
    jwks_uri: str = "http://localhost:8081/.well-known/jwks.json"
    jwt_issuer: str = "http://identity-service"
    llm_model: str = "gemini-3.5-flash-lite"
    # How long the model thinks before it answers; more is slower and costs more.
    llm_effort: Literal["minimal", "low", "medium", "high"] = "low"
    # A JSON array. The first is used until Gemini refuses it, then the next. Quotas belong to a Google
    # project, so keys of the same project do not add up.
    llm_api_keys: list[SecretStr] = []
    # Only for a gateway in front of Gemini; empty means Google's own API.
    llm_base_url: str | None = None
    # What to do with an answer that states a price or specification no tool returned: have it corrected, or
    # only write it to the log.
    evidence_mode: Literal["log", "enforce"] = "enforce"
    # An IP address, because on Windows "localhost" first tries IPv6 and loses time on it.
    mcp_url: str = "http://127.0.0.1:8100/mcp"

    @field_validator("llm_api_keys")
    @classmethod
    def drop_blank_and_repeated_keys(cls, keys: list[SecretStr]) -> list[SecretStr]:
        values = dict.fromkeys(key.get_secret_value().strip() for key in keys)
        return [SecretStr(value) for value in values if value]
