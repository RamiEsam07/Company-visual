"""Pydantic Schemas للفاتورة."""
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional
from decimal import Decimal

from modules.erp.models.invoice import InvoiceStatus


class InvoiceCreateFromPO(BaseModel):
    """
    لاحظ: مفيش supplier_id ولا amount هنا.
    زي ما اكتشفنا من Odoo، الفاتورة بتتولد من أمر شراء موجود،
    مش بتتعمل من الصفر ببيانات منفصلة. المورد والمبلغ بياخدهم
    النظام تلقائيًا من أمر الشراء نفسه - ده بيمنع تضارب البيانات
    (زي فاتورة بمبلغ مختلف عن أمر الشراء الأصلي من غير قصد).
    """
    purchase_order_id: int
    due_date: Optional[datetime] = None


class InvoiceResponse(BaseModel):
    id: int
    invoice_number: str
    supplier_id: int
    purchase_order_id: Optional[int]
    status: InvoiceStatus
    amount: Decimal
    invoice_date: datetime
    due_date: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)
