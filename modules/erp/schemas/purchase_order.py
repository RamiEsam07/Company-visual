"""Pydantic Schemas لأمر الشراء وبنوده."""
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, List
from decimal import Decimal

from modules.erp.models.purchase_order import PurchaseOrderStatus


class PurchaseOrderLineCreate(BaseModel):
    """
    قاعدتان:
    - لو product_id اتبعت: product_name وunit_price يُملآن تلقائيًا
      من الكتالوج لو متسابوش فاضيين (ويقدر المستخدم يغيّر السعر
      عن السعر المرجعي لو السعر الفعلي اختلف هذه المرة).
    - لو product_id متبعتش: البند "حر" زي الوضع القديم، ومينفعش
      product_name يبقى فاضي.
    """
    product_id: Optional[int] = None
    product_name: Optional[str] = None
    quantity: Decimal
    unit_price: Optional[Decimal] = None


class PurchaseOrderLineResponse(BaseModel):
    id: int
    product_id: Optional[int]
    product_name: str
    quantity: Decimal
    unit_price: Decimal
    subtotal: float

    model_config = ConfigDict(from_attributes=True)


class PurchaseOrderCreate(BaseModel):
    supplier_id: int
    expected_date: Optional[datetime] = None
    notes: Optional[str] = None
    lines: List[PurchaseOrderLineCreate]


class PurchaseOrderResponse(BaseModel):
    id: int
    order_number: str
    supplier_id: int
    status: PurchaseOrderStatus
    order_date: datetime
    expected_date: Optional[datetime]
    notes: Optional[str]
    lines: List[PurchaseOrderLineResponse]
    total_amount: float

    model_config = ConfigDict(from_attributes=True)
