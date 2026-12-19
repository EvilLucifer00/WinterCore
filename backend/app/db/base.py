"""SQLAlchemy declarative base (imports cleanly even when SQLAlchemy isn't installed)."""

try:
    from sqlalchemy.orm import DeclarativeBase

    class Base(DeclarativeBase):
        """Declarative base for all PostgreSQL ORM models."""

        pass

    SQLALCHEMY_AVAILABLE = True
except ImportError:  # pragma: no cover

    class Base:  # type: ignore[no-redef]
        pass

    SQLALCHEMY_AVAILABLE = False
