"""
Module: app.core.database
Purpose: SQLAlchemy engine, session factory, declarative base, and schema upkeep.
"""
from __future__ import annotations

import logging
import uuid
from collections.abc import Iterator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


def new_id() -> str:
    return uuid.uuid4().hex


_settings = get_settings()
engine = create_engine(
    _settings.sqlalchemy_url,
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:  # noqa: ANN001
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Columns added after the first release. create_all() creates missing tables but
# never alters existing ones, so these are added in place.
# shortcut: hand-rolled additive column upgrades, switch to Alembic before a
# shared or production database exists.
_ADDED_COLUMNS: dict[str, dict[str, str]] = {
    "otp_challenges": {"failed_attempts": "INTEGER NOT NULL DEFAULT 0"},
    "submissions": {"deleted_at": "DATETIME", "reason_code": "VARCHAR"},
    "influencers": {"deleted_at": "DATETIME"},
    "invoices": {"corrected_json": "TEXT"},
}


def upgrade_schema() -> None:
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        for table, columns in _ADDED_COLUMNS.items():
            if table not in tables:
                continue
            existing = {column["name"] for column in inspector.get_columns(table)}
            for name, ddl in columns.items():
                if name not in existing:
                    # Identifiers come from the constant above, never from input.
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                    logger.info("Added column %s.%s", table, name)


def create_schema() -> None:
    import app.models  # noqa: F401  (registers every table on Base.metadata)

    Base.metadata.create_all(bind=engine)
    upgrade_schema()
