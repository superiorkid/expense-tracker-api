from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Schema for creating a user."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8)


class UserUpdate(BaseModel):
    """Schema for updating a user (all fields are optional)."""

    email: EmailStr | None = None
    username: str | None = Field(default=None, min_length=3, max_length=50)


class UserOut(BaseModel):
    """Schema for user responses."""

    id: int
    email: EmailStr
    username: str
    created_at: object
    is_active: bool
    last_login: datetime | None

    class Config:
        from_attributes = True  # Allows creating from SQLAlchemy models
