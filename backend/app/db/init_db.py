"""Database table initialization helper."""

from app.db.base import Base, SQLALCHEMY_AVAILABLE
from app.db.session import get_async_engine


async def init_db() -> None:
    """Create all ORM tables when running in PostgreSQL mode."""
    if not SQLALCHEMY_AVAILABLE:
        return
    # Ensure models are imported so metadata registers every table
    from app import models  # noqa: F401

    engine = get_async_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
