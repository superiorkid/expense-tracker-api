from __future__ import annotations

from app.models.recurring_transaction import Frequency
from app.models.transaction import TransactionType
from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel


class RecurringOut(BaseModel):
    id: int
    amount: Decimal
    type: TransactionType
    description: Optional[str] = None
    frequency: Frequency
    start_time: datetime
    end_date: Optional[datetime] = None
    next_occurrence: datetime
    is_active: bool
    created_at: datetime
    updated_at: datetime
    user_id: int
    user: Optional["UserOut"] = None
    category_id: int
    category: Optional["CategoryOut"] = None
    transactions: List["TransactionOut"] = []

    class Config:
        from_attributes = True
