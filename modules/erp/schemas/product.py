from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional
from decimal import Decimal


class ProductCreate(BaseModel):
    name: str
    sku: Optional[str] = None
    unit: Optional[str] = "قطعة"
    default_price: Decimal = Decimal("0")


class ProductResponse(BaseModel):
    id: int
    name: str
    sku: Optional[str]
    unit: Optional[str]
    default_price: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
