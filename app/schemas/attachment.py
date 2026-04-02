from __future__ import annotations

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class AttachmentOut(BaseModel):
    id: int
    file_url: str
    file_type: str
    file_name: Optional[str]
    file_size: int
    uploaded_at: datetime
    transaction_id: Optional[int]
    # transaction: Optional["TransactionOut"] = None

    class Config:
        from_attributes = True
