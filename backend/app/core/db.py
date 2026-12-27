"""The serving database connection. It can only read.

Ingest scripts do not use this file. They open their own writable connection.
"""

from functools import lru_cache
from pathlib import Path

from sqlalchemy import Connection, Engine, create_engine, event, text

from app.core.config import Settings


def public_settings() -> Settings:
    """Settings that hold no secret: database address and frontend origin.

    Placeholders stand in for the two Gemini values, so the app can start and tests
    can run without a key. Never use this object to call Gemini.
    """
    return Settings(gemini_api_key="not-used", gemini_model="not-used")


def make_engine(url: str) -> Engine:
    engine = create_engine(url)
    if engine.dialect.name == "sqlite":
        # A second lock in case the address in .env lost its mode=ro.
        @event.listens_for(engine, "connect")
        def _read_only(connection, _record) -> None:
            connection.execute("PRAGMA query_only = ON")

    return engine


@lru_cache
def get_engine() -> Engine:
    return make_engine(public_settings().database_url)


def data_version(connection: Connection) -> int:
    """Changes when the database file does, so old cached answers are not reused.

    0 for a server database, which has no file to look at.
    """
    if connection.dialect.name != "sqlite":
        return 0
    path = connection.execute(text("PRAGMA database_list")).first()[2]
    return Path(path).stat().st_mtime_ns if path else 0
