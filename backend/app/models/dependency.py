"""Dependency edge SQLAlchemy ORM model."""

from app.db.base import Base, SQLALCHEMY_AVAILABLE

if SQLALCHEMY_AVAILABLE:
    from sqlalchemy import Boolean, Float, ForeignKey, String
    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.orm import Mapped, mapped_column, relationship
    from sqlalchemy.types import JSON

    JSONType = JSON().with_variant(JSONB(), "postgresql")

    class DependencyModel(Base):
        __tablename__ = "dependencies"

        id: Mapped[str] = mapped_column(String(64), primary_key=True)
        event_id: Mapped[str] = mapped_column(
            String(64), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
        )
        source_node: Mapped[str] = mapped_column(String(128), nullable=False)
        target_node: Mapped[str] = mapped_column(String(128), nullable=False)
        type: Mapped[str] = mapped_column(String(64), default="all_required")
        required: Mapped[bool] = mapped_column(Boolean, default=True)
        condition: Mapped[str | None] = mapped_column(String(32), nullable=True)
        min_capacity: Mapped[float | None] = mapped_column(Float, nullable=True)
        deadline_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
        edge_metadata: Mapped[dict] = mapped_column(JSONType, default=dict)

        event = relationship("EventModel", back_populates="dependencies")
