from sqlalchemy.ext.hybrid import hybrid_property
from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Mapped, mapped_column, MappedCollection, relationship
from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    func,
    Boolean,
    UniqueConstraint,
    null,
)

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    username: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, index=True
    )
    hashed_password: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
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
    categories: Mapped[List["Category"]] = relationship(back_populates="user")
    transactions: Mapped[List["Transaction"]] = relationship(back_populates="user")
    recurring_transactions: Mapped[List["RecurringTransaction"]] = relationship(
        back_populates="user"
    )
    budgets: Mapped[List["Budget"]] = relationship(back_populates="user")
    saving_goals: Mapped[List["SavingGoal"]] = relationship(back_populates="user")
    notifications: Mapped[List["Notification"]] = relationship(back_populates="user")
    data_exports: Mapped[List["DataExportLog"]] = relationship(back_populates="user")
    saving_transactions: Mapped[List["SavingTransaction"]] = relationship(
        back_populates="user"
    )

    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        UniqueConstraint("username", name="uq_users_username"),
    )

    @hybrid_property
    def is_verified(self):
        return self.verified_at is not None
