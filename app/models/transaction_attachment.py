from typing import Optional
from datetime import datetime
from sqlalchemy import Integer, DateTime, func, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TransactionAttachment(Base):
    __tablename__ = "transaction_attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_name: Mapped[Optional[str]] = mapped_column(String(255))
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)  # in bytes
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    transaction_id: Mapped[int] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    transaction: Mapped["Transaction"] = relationship(back_populates="attachments")

    __table_args__ = (
        Index("ix_attachment_transaction_type", "transaction_id", "file_type"),
    )
