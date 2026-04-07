import datetime
from typing import List
from decimal import Decimal
from pydantic import BaseModel


class OCROutput(BaseModel):
    merchant_name: str
    merchant_address: str
    transaction_date: str
    transaction_time: str
    total_amount: Decimal
    line_items: List[Item]


class Item(BaseModel):
    item_name: str
    item_quantity: int
    item_price: Decimal
