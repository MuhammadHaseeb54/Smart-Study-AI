from collections.abc import Generator
import os

from sqlalchemy import MetaData, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def normalize_database_url(database_url: str) -> str:
    """Ensure PostgreSQL URLs use the psycopg (v3) SQLAlchemy driver."""
    url = database_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def build_engine(database_url: str) -> Engine:
    runtime_settings = get_settings()
    normalized_url = normalize_database_url(database_url)
    is_sqlite = normalized_url.startswith("sqlite")
    is_serverless = bool(os.getenv("VERCEL"))
    if is_sqlite:
        connect_args: dict = {"check_same_thread": False}
    elif is_serverless or "-pooler" in normalized_url:
        # Disable psycopg3 server-side prepared statements for PgBouncer / Neon transaction poolers.
        connect_args = {"prepare_threshold": None}
    else:
        connect_args = {}
    engine_kwargs: dict = {
        "connect_args": connect_args,
        "pool_pre_ping": not is_sqlite,
    }
    if not is_sqlite:
        engine_kwargs.update(
            {
                "pool_size": min(runtime_settings.DB_POOL_SIZE, 3) if is_serverless else runtime_settings.DB_POOL_SIZE,
                "max_overflow": min(runtime_settings.DB_MAX_OVERFLOW, 5) if is_serverless else runtime_settings.DB_MAX_OVERFLOW,
                "pool_recycle": min(runtime_settings.DB_POOL_RECYCLE_SECONDS, 300) if is_serverless else runtime_settings.DB_POOL_RECYCLE_SECONDS,
                "pool_timeout": 30,
            }
        )
    eng = create_engine(normalized_url, **engine_kwargs)

    if is_sqlite:
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return eng


settings = get_settings()
engine = build_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
