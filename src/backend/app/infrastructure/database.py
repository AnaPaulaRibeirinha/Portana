from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()


def create_database_engine(database_url: str) -> Engine:
    """Cria o engine com opções específicas para SQLite e PostgreSQL."""
    is_sqlite = database_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine_options: dict[str, object] = {
        "connect_args": connect_args,
        "pool_pre_ping": True,
    }
    if not is_sqlite:
        engine_options.update(pool_size=10, max_overflow=20)
    # Um banco SQLite em memória precisa de uma conexão única para que as
    # tabelas continuem disponíveis entre sessões, especialmente nos testes.
    if database_url.endswith(":memory:"):
        engine_options["poolclass"] = StaticPool
    return create_engine(database_url, **engine_options)


engine = create_database_engine(settings.database_url)
SessionLocal = sessionmaker[Session](bind=engine, autoflush=False, expire_on_commit=False)


def init_db(database_engine: Engine = engine) -> None:
    from app.infrastructure import models  # noqa: F401

    Base.metadata.create_all(bind=database_engine)
    _ensure_access_attempt_reason_column(database_engine)
    _ensure_column(database_engine, "access_attempts", "user_name", "VARCHAR(120)")
    _ensure_column(database_engine, "access_attempts", "origin", "VARCHAR(20)")
    _ensure_column(database_engine, "access_attempts", "direction", "VARCHAR(20)")
    _ensure_column(database_engine, "access_attempts", "idempotency_key", "VARCHAR(128)")
    _ensure_column(database_engine, "credentials", "lookup_hash", "VARCHAR(64)")
    _ensure_column(database_engine, "ports", "network_address", "VARCHAR(255)")
    _ensure_column(database_engine, "ports", "wiegand_number", "INTEGER")
    _ensure_column(database_engine, "ports", "open_time", "INTEGER")
    _ensure_column(database_engine, "ports", "relay_active", "BOOLEAN NOT NULL DEFAULT FALSE")
    _ensure_column(database_engine, "ports", "auxiliary_relay_active", "BOOLEAN NOT NULL DEFAULT FALSE")
    _ensure_column(database_engine, "ports", "relay_expires_at", "TIMESTAMP")


def _ensure_access_attempt_reason_column(database_engine: Engine) -> None:
    """Completa a tabela do MVP sem apagar tentativas existentes."""

    inspector = inspect(database_engine)
    if "access_attempts" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("access_attempts")}
    if "denial_reason" in columns:
        return
    with database_engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE access_attempts "
                "ADD COLUMN denial_reason VARCHAR(60) NOT NULL DEFAULT 'none'"
            )
        )


def _ensure_column(database_engine: Engine, table_name: str, column_name: str, column_definition: str) -> None:
    inspector = inspect(database_engine)
    if table_name not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns(table_name)}
    if column_name in columns:
        return
    with database_engine.begin() as connection:
        connection.execute(
            text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}")
        )


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
