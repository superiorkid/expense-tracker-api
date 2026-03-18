from typing import Optional
from pydantic import BaseModel, Field

from app.models.category import CategoryType


class CreateCategory(BaseModel):
    name: str = Field(max_length=50)
    type: CategoryType
    color: Optional[str] = Field(default=None, max_length=7)


class UpdateCategory(BaseModel):
    pass


class CategoryOut(BaseModel):
    id: int
    name: str
    type: CategoryType
    color: Optional[str]
    created_at: object
    updated_at: object

    class Config:
        from_attributes = True
