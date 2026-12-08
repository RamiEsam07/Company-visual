from pydantic import BaseModel
from datetime import datetime
from decimal import Decimal


class OverdueInvoiceItem(BaseModel):
    invoice_id: int
    invoice_number: str
    supplier_name: str
    amount: Decimal
    due_date: datetime | None
    days_overdue: int | None  # None لو مفيش due_date أصلًا


class OutstandingSummary(BaseModel):
    """
    ملخص "مديون كام لمين" - أهم ألم اكتشفناه في بحث السوق الأول.
    """
    total_outstanding: Decimal  # إجمالي كل الفواتير اللي لسه ما اتدفعتش (posted بس، مش paid)
    overdue_count: int
    overdue_invoices: list[OverdueInvoiceItem]
