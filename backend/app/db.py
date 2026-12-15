from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.settings import get_settings


class Base(DeclarativeBase):
    pass


def normalize_database_url(url: str) -> str:
    """Use the psycopg 3 driver whatever scheme Supabase hands out."""
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def engine_options() -> dict:
    """Connection settings for where we run.

    On Vercel every invocation may be a fresh process: keeping a pool alive per instance would
    exhaust the database's connections, and Supabase's transaction pooler (port 6543) does not
    support prepared statements, so those are turned off too.
    """
    if get_settings().on_vercel:
        return {"poolclass": NullPool, "connect_args": {"prepare_threshold": None}}
    return {"pool_pre_ping": True}


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(
            normalize_database_url(get_settings().database_url), **engine_options()
        )
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), expire_on_commit=False)
    return _session_factory


def get_db() -> Iterator[Session]:
    with get_session_factory()() as session:
        yield session
