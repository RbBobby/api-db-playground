from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict


class ProductResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    name: str
    price: Decimal
    stock: int
    created_at: datetime


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    product_id: int
    quantity: int
    unit_price: Decimal


class OrderResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    user_id: int
    status: Literal["created", "cancelled"]
    total_amount: Decimal
    created_at: datetime
    cancelled_at: Optional[datetime]
    items: list[OrderItemResponse]
