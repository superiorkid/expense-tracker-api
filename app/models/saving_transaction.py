from operator import index
from typing import Optional
from decimal import Decimal
from datetime import datetime, date
from sqlalchemy import (
    Integer,
    DateTime,
    func,
    Numeric,
    Date,
    String,
    ForeignKey,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class SavingTransaction(Base):
    __tablename__ = "saving_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    transaction_date: Mapped[date] = mapped_column(
        Date, nullable=False, default=date.today
    )
    note: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    goal_id: Mapped[int] = mapped_column(
        ForeignKey("saving_goals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    goal: Mapped["SavingGoal"] = relationship(back_populates="transactions")

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user: Mapped["User"] = relationship(back_populates="saving_transactions")

    __tableargs__ = CheckConstraint(
        "amount > 0", name="check_saving_tx_amount_positive"
    )
