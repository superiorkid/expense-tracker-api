import enum

from decimal import Decimal
from typing import Optional, List
from datetime import datetime, date
from sqlalchemy import (
    Integer,
    DateTime,
    func,
    Float,
    Enum,
    Text,
    Date,
    Numeric,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TransactionType(enum.Enum):
    EXPENSE = "expense"
    INCOME = "income"


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    type: Mapped[TransactionType] = mapped_column(
        Enum(TransactionType, name="transactionType"), nullable=False
    )
    description: Mapped[Optional[str]] = mapped_column(Text)
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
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
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    user: Mapped["User"] = relationship(back_populates="transactions")

    category_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    category: Mapped[Optional["Category"]] = relationship(back_populates="transactions")

    recurring_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("recurring_transactions.id", ondelete="SET NULL"), nullable=True
    )
    recurring: Mapped[Optional["RecurringTransaction"]] = relationship(
        back_populates="transactions"
    )
    attachments: Mapped[List["TransactionAttachment"]] = relationship(
        back_populates="transaction"
    )

    __table_args__: tuple[Index] = (
        # High-performance index for fetching user history
        Index("ix_transaction_user_date", "user_id", "transaction_date"),
    )
