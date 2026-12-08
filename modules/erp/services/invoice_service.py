"""
Invoice Service
===============
القاعدة الأساسية اللي اكتشفناها من مقارنة Odoo:
الفاتورة مينفعش تتعمل من فراغ - لازم تتولد من أمر شراء "مستلم" فعليًا
(RECEIVED)، وتاخد المبلغ والمورد منه تلقائيًا. ده بيمنع نوعين من الأخطاء:

1. فاتورة لمبلغ مختلف عن أمر الشراء الأصلي بالغلط
2. فاتورة لشغل لسه ما وصلش فعليًا (قبل ما تتأكد إنك استلمت الخدمة/المنتج)
"""
from sqlalchemy.orm import Session
import uuid

from modules.erp.models.invoice import Invoice, InvoiceStatus
from modules.erp.models.purchase_order import PurchaseOrder, PurchaseOrderStatus
from modules.erp.schemas.invoice import InvoiceCreateFromPO
from modules.erp.services.purchase_order_service import transition_status


class PurchaseOrderNotReceivedError(Exception):
    """بترفع لما حد يحاول يعمل فاتورة لأمر شراء لسه ما استلمش (RECEIVED)."""
    pass


class AlreadyInvoicedError(Exception):
    """بترفع لما يبقى فيه فاتورة اتعملت بالفعل لنفس أمر الشراء."""
    pass


def create_invoice_from_po(db: Session, po: PurchaseOrder, data: InvoiceCreateFromPO) -> Invoice:
    # القاعدة الأولى (نتحقق منها الأول لأنها أكثر تحديدًا): منع فاتورة مكررة.
    # مهم نتحقق منها قبل شرط الحالة، لأن أمر الشراء اللي اتعمله فاتورة فعلًا
    # بيبقى في حالة INVOICED أصلًا - فلو عكسنا الترتيب، هيطلع رسالة "لازم
    # يكون received" وهي رسالة مضللة؛ السبب الحقيقي هو التكرار مش الحالة.
    if po.invoices:
        raise AlreadyInvoicedError(
            f"أمر الشراء '{po.order_number}' اتعمله فاتورة بالفعل "
            f"({po.invoices[0].invoice_number})"
        )

    # القاعدة الثانية: لازم الأمر يكون RECEIVED - مينفعش تعمل فاتورة
    # لشغل لسه ما استلمتوش فعليًا
    if po.status != PurchaseOrderStatus.RECEIVED:
        raise PurchaseOrderNotReceivedError(
            f"مينفعش تعمل فاتورة لأمر الشراء '{po.order_number}' وهو في حالة "
            f"'{po.status.value}'. لازم يكون في حالة 'received' الأول."
        )

    invoice_number = f"INV-{uuid.uuid4().hex[:8].upper()}"

    invoice = Invoice(
        company_id=po.company_id,          # ياخدها من أمر الشراء نفسه - دايمًا نفس شركة الـ PO
        invoice_number=invoice_number,
        supplier_id=po.supplier_id,       # ياخدها من أمر الشراء، مش من المستخدم
        purchase_order_id=po.id,
        amount=po.total_amount,            # ياخده من أمر الشراء، مش من المستخدم
        due_date=data.due_date,
        status=InvoiceStatus.DRAFT,
    )
    db.add(invoice)

    # بعد ما نعمل الفاتورة، أمر الشراء نفسه ينتقل لحالة INVOICED
    # (زي ما اتفقنا في خريطة التحويلات الأصلية)
    transition_status(db, po, PurchaseOrderStatus.INVOICED)

    db.commit()
    db.refresh(invoice)
    return invoice


def get_invoice(db: Session, invoice_id: int, company_id: int) -> Invoice | None:
    return (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id, Invoice.company_id == company_id)
        .first()
    )


def list_invoices(db: Session, company_id: int) -> list[Invoice]:
    return (
        db.query(Invoice)
        .filter(Invoice.company_id == company_id)
        .order_by(Invoice.invoice_date.desc())
        .all()
    )


def mark_as_paid(db: Session, invoice: Invoice) -> Invoice:
    if invoice.status != InvoiceStatus.POSTED:
        raise ValueError(
            f"مينفعش تسجل الفاتورة كمدفوعة وهي في حالة '{invoice.status.value}'. "
            f"لازم تكون 'posted' الأول."
        )
    invoice.status = InvoiceStatus.PAID
    db.commit()
    db.refresh(invoice)
    return invoice


def post_invoice(db: Session, invoice: Invoice) -> Invoice:
    """ترحيل الفاتورة من مسودة لحالة رسمية معتمدة."""
    if invoice.status != InvoiceStatus.DRAFT:
        raise ValueError(
            f"مينفعش ترحّل الفاتورة وهي في حالة '{invoice.status.value}'. "
            f"لازم تكون 'draft' الأول."
        )
    invoice.status = InvoiceStatus.POSTED
    db.commit()
    db.refresh(invoice)
    return invoice
