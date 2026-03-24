from sqlalchemy.ext.hybrid import hybrid_property
from typing import Optional, List
from decimal import Decimal
from datetime import datetime, date
from sqlalchemy import (
    Integer,
    DateTime,
    func,
    String,
    Numeric,
    Date,
    ForeignKey,
    Boolean,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SavingGoal(Base):
    __tablename__ = "saving_goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    target_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    current_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=0
    )
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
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
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    user: Mapped["User"] = relationship(back_populates="saving_goals")

    transactions: Mapped[List["SavingTransaction"]] = relationship(
        back_populates="goal"
    )

    @hybrid_property
    def is_reached(self) -> bool:
        return self.current_amount >= self.target_amount

    @property
    def progress_percentage(self) -> float:
        if self.target_amount <= 0:
            return 0.0
        return float((self.current_amount / self.target_amount) * 100)

    __table_args__: tuple[CheckConstraint, CheckConstraint] = (
        CheckConstraint("target_amount > 0", name="check_target_amount_positive"),
        CheckConstraint(
            "current_amount >= 0", name="check_current_amount_not_negative"
        ),
    )
