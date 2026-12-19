"""Backup/Resource SQLAlchemy ORM model."""

from app.db.base import Base, SQLALCHEMY_AVAILABLE

if SQLALCHEMY_AVAILABLE:
    from sqlalchemy import Boolean, Float, ForeignKey, String
    from sqlalchemy.orm import Mapped, mapped_column, relationship

    class ResourceModel(Base):
        __tablename__ = "resources"

        id: Mapped[str] = mapped_column(String(64), primary_key=True)
        event_id: Mapped[str] = mapped_column(
            String(64), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
        )
        resource_key: Mapped[str] = mapped_column(String(128), nullable=False)
        name: Mapped[str] = mapped_column(String(255), nullable=False)
        type: Mapped[str] = mapped_column(String(64), default="backup")
        primary_resource_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
        available_quantity: Mapped[float] = mapped_column(Float, default=1.0)
        backup_capacity: Mapped[float] = mapped_column(Float, default=0.0)
        activation_cost_inr: Mapped[float] = mapped_column(Float, default=0.0)
        activation_time_minutes: Mapped[float] = mapped_column(Float, default=30.0)
        available: Mapped[bool] = mapped_column(Boolean, default=True)
        availability_status: Mapped[str] = mapped_column(String(32), default="standby")

        event = relationship("EventModel", back_populates="resources")
