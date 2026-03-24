from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from decimal import Decimal
from pydantic import BaseModel, Field


class CreateSavingGoal(BaseModel):
    name: str = Field(
        ..., min_length=3, max_length=100, description="Name of the saving goal"
    )
    target_amount: Decimal = Field(
        ..., gt=0, decimal_places=2, description="The total amount you want to save"
    )
    due_date: Optional[date] = Field(None, description="Optional deadline for the goal")
    is_active: bool = Field(True, description="Whether the goal is currently active")


class UpdateSavingGoal(BaseModel):
    name: Optional[str] = Field(
        None, min_length=3, max_length=100, description="New name for the goal"
    )
    target_amount: Optional[Decimal] = Field(
        None, gt=0, decimal_places=2, description="New target amount"
    )
    due_date: Optional[date] = Field(None, description="New deadline for the goal")
    is_active: Optional[bool] = Field(None, description="Toggle goal activity status")


class SavingGoalOut(BaseModel):
    id: int
    name: str
    target_amount: Decimal
    current_amount: Decimal
    due_date: Optional[date]
    is_active: bool
    user_id: int
    created_at: datetime
    updated_at: datetime

    is_reached: bool
    progress_percentage: float

    class Config:
        from_attributes = True
