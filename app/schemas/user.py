from __future__ import annotations

from typing import Self, Optional
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, model_validator


class UserCreate(BaseModel):
    """Schema for creating a user."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8)
    confirm_password: str

    @model_validator(mode="after")
    def check_password_match(self) -> Self:
        if self.password != self.confirm_password:
            raise ValueError("Password do not match")
        return self


class UserUpdate(BaseModel):
    """Schema for updating a user (all fields are optional)."""

    username: Optional[str] = Field(default=None, min_length=3, max_length=50)


class UserOut(BaseModel):
    """Schema for user responses."""

    id: int
    email: EmailStr
    username: str
    verified_at: object
    created_at: object
    updated_at: object

    class Config:
        from_attributes = True  # Allows creating from SQLAlchemy models
