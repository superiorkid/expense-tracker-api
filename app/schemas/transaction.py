from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.models.transaction import TransactionType

class CreateTransaction(BaseModel):
    amount: Decimal = Field(gt=0, decimal_places=2)
    type: TransactionType
    description: Optional[str] = Field(None, max_length=255)
    transaction_date: datetime = Field(default_factory=datetime.now


class UpdateTransaction(BaseModel):
    pass


class TransactionOut(BaseModel):
    id: int
    amount: Decimal
    type: TransactionType
    description: Optional[str]
    transaction_date: object
    created_at: object
    updated_at: object
