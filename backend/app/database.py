"""Database engine/session. Works with SQLite today and PostgreSQL later - only DATABASE_URL changes."""
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import get_settings

settings = get_settings()
settings.storage_dir.mkdir(parents=True, exist_ok=True)

_is_sqlite = settings.database_url.startswith("sqlite")
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables. For production schema changes use Alembic (see docs/POSTGRESQL.md)."""
    from . import models  # noqa: F401  (register models)

    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    with engine.begin() as connection:
        category_missing = "category" not in {
            column["name"] for column in inspector.get_columns("artifacts")
        }
        if category_missing:
            connection.exec_driver_sql(
                "ALTER TABLE artifacts ADD COLUMN category VARCHAR(50) NOT NULL DEFAULT 'Artifact'"
            )
            connection.exec_driver_sql(
                "UPDATE artifacts SET category = 'Monument' WHERE class_label IS NOT NULL"
            )
        if "enhanced_path" not in {
            column["name"] for column in inspector.get_columns("restored_images")
        }:
            connection.exec_driver_sql(
                "ALTER TABLE restored_images ADD COLUMN enhanced_path VARCHAR(300)"
            )
