"""Each test gets its own throwaway database on the configured server; assistant_db is never touched."""

from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from alembic.config import Config
from psycopg import sql
from sqlalchemy import make_url

from gearpc_agent.config import Settings

ALEMBIC_INI = Path(__file__).parents[2] / "alembic.ini"


@pytest.fixture
def alembic_config() -> Iterator[Config]:
    name = f"assistant_test_{uuid4().hex}"
    url = make_url(Settings().database_url.get_secret_value())
    server_url = url.set(database="postgres").render_as_string(hide_password=False)
    with psycopg.connect(server_url, autocommit=True, connect_timeout=5) as server:
        server.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            config = Config(ALEMBIC_INI)
            config.attributes["database_url"] = url.set(database=name).render_as_string(hide_password=False)
            yield config
        finally:
            server.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))
