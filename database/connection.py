from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from config import get_settings
from database.models import Base


def build_engine(database_url: str | None = None):
    url = database_url or get_settings().database_url
    if url.startswith("sqlite:///") and url != "sqlite:///:memory:":
        db_file = url.removeprefix("sqlite:///").split("?", 1)[0]
        if db_file and db_file != ":memory:":
            Path(db_file).parent.mkdir(parents=True, exist_ok=True)
    kwargs = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=kwargs, pool_pre_ping=True)


def initialize_database(engine=None) -> None:
    target = engine or build_engine()
    Base.metadata.create_all(target)
    # Lightweight additive upgrade for local SQLite databases created by earlier runs.
    if target.dialect.name == "sqlite" and inspect(target).has_table("agent_executions"):
        columns = {column["name"] for column in inspect(target).get_columns("agent_executions")}
        if "details" not in columns:
            with target.begin() as connection:
                connection.execute(text("ALTER TABLE agent_executions ADD COLUMN details JSON"))
    if target.dialect.name == "sqlite" and inspect(target).has_table("research_evidence"):
        columns = {column["name"] for column in inspect(target).get_columns("research_evidence")}
        if "doi" not in columns:
            with target.begin() as connection:
                connection.execute(text("ALTER TABLE research_evidence ADD COLUMN doi VARCHAR(300)"))


def build_session_factory(engine=None):
    return sessionmaker(bind=engine or build_engine(), expire_on_commit=False)

