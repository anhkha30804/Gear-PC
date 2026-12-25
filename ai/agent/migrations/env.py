"""Runs migrations against AGENT_DATABASE_URL, or the URL a test passes in `config.attributes`."""

import logging

from alembic import context
from sqlalchemy import create_engine, make_url
from sqlalchemy.pool import NullPool

from gearpc_agent.config import Settings

logging.basicConfig(level=logging.INFO, format="%(message)s")

database_url = context.config.attributes.get("database_url") or Settings().database_url.get_secret_value()
engine = create_engine(make_url(database_url).set(drivername="postgresql+psycopg"), poolclass=NullPool)

with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
