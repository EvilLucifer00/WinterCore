"""Async and sync SQLAlchemy session factories for PostgreSQL storage."""

from __future__ import annotations

from typing import AsyncGenerator, Optional

from app.core.config import get_settings
from app.db.base import SQLALCHEMY_AVAILABLE

_engine = None
_session_factory = None


def get_async_engine():
    """Lazily initialize async SQLAlchemy engine."""
    global _engine
    if not SQLALCHEMY_AVAILABLE:
        raise RuntimeError("SQLAlchemy is not installed. Install requirements.txt to enable PostgreSQL.")
    if _engine is None:
        from sqlalchemy.ext.asyncio import create_async_engine

        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url,
            echo=False,
            pool_pre_ping=True,
        )
    return _engine


def get_session_factory():
    """Lazily initialize async session maker."""
    global _session_factory
    if _session_factory is None:
        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

        _session_factory = async_sessionmaker(
            bind=get_async_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def get_db_session() -> AsyncGenerator[Optional[object], None]:
    """FastAPI dependency yielding an async DB session when postgres backend is active."""
    settings = get_settings()
    if settings.storage_backend != "postgres":
        yield None
        return
    factory = get_session_factory()
    async with factory() as session:
        yield session
