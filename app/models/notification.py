import enum

from sqlalchemy.ext.hybrid import hybrid_property
from typing import Optional, Any
from datetime import datetime, timezone
from sqlalchemy import (
    Integer,
    DateTime,
    func,
    Enum,
    Text,
    Boolean,
    ForeignKey,
    JSON,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class NotificationType(enum.Enum):
    BUDGET = "budget"
    PAYMENT = "payment"
    GOAL = "goal"


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, name="notificationtype"), nullable=False
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    metadata_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user: Mapped["User"] = relationship(back_populates="notifications")

    __table_args__: tuple[Index] = (
        Index("ix_notifications_user_unread", "user_id", "is_read", "created_at"),
    )

    @hybrid_property
    def age_in_seconds(self) -> float:
        """Helper to see how long ago the notification was sent."""
        return (datetime.now(timezone.utc) - self.created_at).total_seconds()
