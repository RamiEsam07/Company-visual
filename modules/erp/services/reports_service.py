"""
Reports Service
================
بيجاوب على السؤال اللي ظهر كأهم ألم في بحث السوق: "أنا مديون كام
لمين، وإيه اللي اتأخر سداده؟"

القاعدة: فاتورة "مستحقة" (outstanding) = حالتها posted، لسه مش paid.
فاتورة "متأخرة" (overdue) = مستحقة + ليها due_date فات معاده.
"""
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from modules.erp.models.invoice import Invoice, InvoiceStatus
from modules.erp.models.supplier import Supplier
from modules.erp.schemas.reports import OutstandingSummary, OverdueInvoiceItem


def get_outstanding_summary(db: Session, company_id: int) -> OutstandingSummary:
    outstanding_invoices = (
        db.query(Invoice)
        .filter(Invoice.company_id == company_id, Invoice.status == InvoiceStatus.POSTED)
        .all()
    )

    total = sum(inv.amount for inv in outstanding_invoices)
    now = datetime.now(timezone.utc)

    overdue_items = []
    for inv in outstanding_invoices:
        days_overdue = None
        is_overdue = False

        if inv.due_date:
            # due_date متخزنة من غير timezone في القاعدة، فنضيفها هنا
            # عشان نقارن بشكل صحيح مع "دلوقتي"
            due = inv.due_date if inv.due_date.tzinfo else inv.due_date.replace(tzinfo=timezone.utc)
            if due < now:
                is_overdue = True
                days_overdue = (now - due).days

        if is_overdue:
            supplier = db.query(Supplier).filter(Supplier.id == inv.supplier_id).first()
            overdue_items.append(
                OverdueInvoiceItem(
                    invoice_id=inv.id,
                    invoice_number=inv.invoice_number,
                    supplier_name=supplier.name if supplier else "غير معروف",
                    amount=inv.amount,
                    due_date=inv.due_date,
                    days_overdue=days_overdue,
                )
            )

    # الأكثر تأخرًا أولًا - الأهم إنك تتابعه
    overdue_items.sort(key=lambda x: x.days_overdue or 0, reverse=True)

    return OutstandingSummary(
        total_outstanding=total,
        overdue_count=len(overdue_items),
        overdue_invoices=overdue_items,
    )
