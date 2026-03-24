from __future__ import annotations

from typing import Optional
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, Field


class CreateSavingTransaction(BaseModel):
    amount: Decimal = Field(
        ..., gt=0, decimal_places=2, description="Amount to add to the goal"
    )
    goal_id: int = Field(..., description="The ID of the Saving Goal this money is for")
    transaction_date: date = Field(default_factory=date.today)
    note: Optional[str] = Field(
        None, max_length=255, description="Optional note about this contribution"
    )


class SavingTransactionOut(BaseModel):
    id: int
    amount: Decimal
    transaction_date: date
    note: Optional[str]
    goal_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
