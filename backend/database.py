"""
WebSpector Database Module
===========================
Sets up the SQLAlchemy engine, session factory, declarative base, and
provides FastAPI-compatible dependency injection helpers.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

from config import config

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
# pool_pre_ping=True ensures stale connections are detected before use,
# which is important for long-running Docker environments.
engine = create_engine(
    config.DATABASE_URL,
    pool_pre_ping=True,
    echo=config.DEBUG,  # Log SQL statements in debug mode
)

# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

# ---------------------------------------------------------------------------
# Declarative base – imported by all model modules
# ---------------------------------------------------------------------------
Base = declarative_base()


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def init_db() -> None:
    """
    Create all database tables defined in SQLAlchemy models.

    This is called once during application startup via FastAPI's lifespan
    events. It is idempotent – existing tables are not recreated.
    """
    # Import models so their metadata is registered with Base before we call
    # create_all. The import is local to avoid circular-import issues.
    from models import database_models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    print("[Database] All tables created / verified OK.")


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a database session.

    Usage in a route::

        from fastapi import Depends
        from database import get_db

        @app.get("/items")
        def read_items(db: Session = Depends(get_db)):
            ...

    The session is always closed after the request finishes, even if an
    exception is raised.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
