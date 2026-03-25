from __future__ import annotations
from app.schemas.recurring import CreateRecurring

from app.models.transaction import TransactionType
from decimal import Decimal
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class CreateTransaction(BaseModel):
    amount: Decimal = Field(gt=0, decimal_places=2, description="Transaction amount")
    type: TransactionType = Field(..., description="Transaction type (income/expense)")
    description: Optional[str] = Field(
        None, max_length=255, description="Optional transaction description"
    )
    transaction_date: date = Field(
        default_factory=date.today, description="Date of the transaction"
    )
    category_id: Optional[int] = Field(None, description="The ID of the category")
    attachment_ids: Optional[List[int]] = Field(
        None,
        description="List of pre-uploaded attachment IDs to associate with this transaction",
        min_length=1,
    )
    recurring: Optional[CreateRecurring] = None

    @field_validator("amount", mode="before")
    @classmethod
    def parse_idr_amount(cls, v):
        if isinstance(v, str):
            v = v.replace(".", "").replace(",", ".")
        return Decimal(v)


class UpdateTransaction(BaseModel):
    amount: Optional[Decimal] = Field(None, gt=0, decimal_places=2)
    type: Optional[TransactionType] = None
    description: Optional[str] = Field(None, max_length=255)
    transaction_date: Optional[date] = None
    category_id: Optional[int] = None
    recurring_id: Optional[int] = None
    attachment_ids: Optional[List[int]] = Field(default=None, min_length=1)

    @field_validator("amount", mode="before")
    @classmethod
    def parse_idr_amount(cls, v):
        if v is None:
            return v
        if isinstance(v, str):
            v = v.replace(".", "").replace(",", ".")
        return Decimal(v)


class TransactionOut(BaseModel):
    id: int
    amount: Decimal
    type: TransactionType
    description: Optional[str] = None
    transaction_date: date
    category_id: Optional[int] = None
    category: Optional["CategoryOut"] = None
    attachments: List["AttachmentOut"] = []
    recurring: Optional["RecurringOut"] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
