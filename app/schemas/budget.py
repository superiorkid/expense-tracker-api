from __future__ import annotations

from typing import Optional
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator


class CreateBudget(BaseModel):
    amount: Decimal = Field(gt=0, decimal_places=2, description="Budget amount")
    period: date
    category_id: int

    @field_validator("period", mode="before")
    @classmethod
    def parse_period(cls, v):
        if isinstance(v, date):
            return v

        try:
            year, month = map(int, v.split("-"))
            return date(year, month, 1)
        except Exception:
            raise ValueError("Period must be in YYYY-MM format")


class UpdateBudget(BaseModel):
    amount: Optional[Decimal] = Field(
        None, gt=0, decimal_places=2, description="Budget amount"
    )
    period: Optional[date] = None
    category_id: Optional[int] = None

    @field_validator("period", mode="before")
    @classmethod
    def parse_period(cls, v):
        if v is None:
            return v
        if isinstance(v, date):
            return v
        try:
            year, month = map(int, v.split("-"))
            return date(year, month, 1)
        except Exception:
            raise ValueError("Period must be in YYYY-MM format")


class BudgetDetailOut(BaseModel):
    id: int
    amount: Decimal
    period: date
    category_id: int
    category: Optional["CategoryOut"] = None
    user_id: int
    user: Optional["UserOut"] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BudgetListOut(BaseModel):
    id: int
    amount: Decimal
    period: date
    category_id: int
    category: Optional["CategoryOut"] = None
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
