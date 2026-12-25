"""The only place that reads environment variables."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# ai/.env in a checkout; it does not exist in an installed package, where only real variables apply.
_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MCP_", env_file=_ENV_FILE, env_ignore_empty=True, extra="ignore"
    )

    # Only the agent calls this server, so it must not be reachable from outside.
    host: str = "127.0.0.1"
    port: int = Field(default=8100, ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    backend_url: str = "http://localhost:8080"
