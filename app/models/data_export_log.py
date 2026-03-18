from ty_extensions import Unknown
from typing import Optional
from datetime import datetime
from sqlalchemy import Integer, DateTime, func, Enum, ForeignKey, String, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum


class ExportFormat(enum.Enum):
    CSV = "csv"
    PDF = "pdf"


class ExportStatus(enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class DataExportLog(Base):
    __tablename__ = "data_export_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    format: Mapped[ExportFormat] = mapped_column(
        Enum(ExportFormat, name="exportformat"), nullable=False
    )

    status: Mapped[ExportStatus] = mapped_column(
        Enum(ExportStatus, name="exportstatus"),
        default=ExportStatus.PENDING,
        server_default="PENDING",
    )

    file_path: Mapped[Optional[str]] = mapped_column(String(512))
    error_message: Mapped[Optional[str]] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    user: Mapped["User"] = relationship(back_populates="data_exports")

    __table_args__: tuple[Unknown] = (
        Index("ix_export_user_status", "user_id", "status"),
    )

    @property
    def is_available(self) -> bool:
        """Helper to check if the user can download the file yet."""
        return self.status == ExportStatus.COMPLETED and self.file_path is not None
