from typing import Optional, List
from pygments.token import String
from datetime import datetime
from sqlalchemy import (
    Integer,
    DateTime,
    func,
    String,
    Enum,
    Index,
    UniqueConstraint,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum


class CategoryType(enum.Enum):
    EXPENSE = "expense"
    INCOME = "income"


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    type: Mapped[CategoryType] = mapped_column(Enum(CategoryType), nullable=False)
    color: Mapped[Optional[str]] = mapped_column(String(7), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    user: Mapped[Optional["User"]] = relationship(back_populates="categories")

    transactions: Mapped[List["Transaction"]] = relationship(back_populates="category")
    recurring_transactions: Mapped[List["RecurringTransaction"]] = relationship(
        back_populates="category"
    )
    budgets: Mapped[List["Budget"]] = relationship(back_populates="category")

    __table_args__ = (
        # Index("ix_category_user_type", "user_id", "type"),
        Index(
            "uq_category_user_name",
            "user_id",
            "name",
            unique=True,
            postgresql_where=(user_id.isnot(None)),
        ),
        Index(
            "uq_category_global_name",
            "name",
            unique=True,
            postgresql_where=(user_id.is_(None)),
        ),
        UniqueConstraint("user_id", "name", name="uq_category_user_name"),
    )
