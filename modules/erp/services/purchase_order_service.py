"""
PurchaseOrder Service
=====================
هنا المنطق الأهم في الموديول كله: التحكم في التحويل بين حالات أمر الشراء.

القاعدة الأساسية (زي approve/execute في agent-engine):
لازم تتأكد من الحالة الحالية قبل ما تسمح بالانتقال للحالة الجاية.
ممنوع تقفز حالات، وممنوع ترجع للخلف من غير سبب واضح.

    DRAFT -> CONFIRMED -> RECEIVED -> INVOICED
      \\___________CANCELLED___________/
      (إلغاء مسموح من أي حالة قبل RECEIVED)
"""
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import uuid

from modules.erp.models.purchase_order import PurchaseOrder, PurchaseOrderLine, PurchaseOrderStatus
from modules.erp.models.supplier import Supplier
from modules.erp.models.product import Product
from modules.erp.schemas.purchase_order import PurchaseOrderCreate


class InvalidTransitionError(Exception):
    """بترفع لما حد يحاول يحوّل أمر شراء لحالة مش مسموحة من حالته الحالية."""
    pass


class SupplierNotFoundError(Exception):
    """بترفع لما حد يحاول ينشئ أمر شراء لمورد مش موجود فعليًا."""
    pass


class ProductNotFoundError(Exception):
    """بترفع لما يتبعت product_id مش موجود أو مش تابع لنفس الشركة."""
    pass


class IncompleteLineError(Exception):
    """بترفع لما بند يُبعت من غير product_id ومن غير product_name - مفيش
    طريقة نعرف البند ده إيه."""
    pass


def _resolve_line(db: Session, line_data, company_id: int) -> PurchaseOrderLine:
    """
    بتحوّل بيانات بند واحد (من الـ schema) لكائن PurchaseOrderLine حقيقي.
    لو اتبعت product_id، بتجيب بيانات المنتج من الكتالوج وتملا أي حقل
    ناقص بيها (الاسم والسعر)، مع احترام أي قيمة بعتها المستخدم بنفسه
    (مثلًا سعر مختلف عن السعر المرجعي في المرة دي بالذات).
    """
    product_name = line_data.product_name
    unit_price = line_data.unit_price

    if line_data.product_id is not None:
        product = (
            db.query(Product)
            .filter(Product.id == line_data.product_id, Product.company_id == company_id)
            .first()
        )
        if not product:
            raise ProductNotFoundError(f"لا يوجد صنف بالرقم {line_data.product_id} في كتالوجك")

        if product_name is None:
            product_name = product.name
        if unit_price is None:
            unit_price = product.default_price

    if product_name is None:
        raise IncompleteLineError(
            "كل بند لازم يحتوي إما على product_id (من الكتالوج) أو product_name (بند حر)"
        )
    if unit_price is None:
        unit_price = 0

    return PurchaseOrderLine(
        product_id=line_data.product_id,
        product_name=product_name,
        quantity=line_data.quantity,
        unit_price=unit_price,
    )


# خريطة التحويلات المسموحة - ده "عقل" الـ workflow كله في مكان واحد
ALLOWED_TRANSITIONS = {
    PurchaseOrderStatus.DRAFT: {PurchaseOrderStatus.CONFIRMED, PurchaseOrderStatus.CANCELLED},
    PurchaseOrderStatus.CONFIRMED: {PurchaseOrderStatus.RECEIVED, PurchaseOrderStatus.CANCELLED},
    PurchaseOrderStatus.RECEIVED: {PurchaseOrderStatus.INVOICED},
    PurchaseOrderStatus.INVOICED: set(),   # حالة نهائية - مفيش تحويل بعدها
    PurchaseOrderStatus.CANCELLED: set(),  # حالة نهائية
}


def create_purchase_order(db: Session, data: PurchaseOrderCreate, company_id: int) -> PurchaseOrder:
    # نتحقق إن المورد موجود فعليًا *ومملوك لنفس الشركة* قبل ما نربط أمر
    # الشراء بيه. لاحظ: الفلتر بـ company_id هنا مش تفصيلة - من غيره،
    # شركة A كانت تقدر تنشئ أمر شراء لمورد بتاع شركة B طالما عرفت رقمه
    # (IDOR - Insecure Direct Object Reference)، وده اختراق خطير للعزل.
    supplier = (
        db.query(Supplier)
        .filter(Supplier.id == data.supplier_id, Supplier.company_id == company_id)
        .first()
    )
    if not supplier:
        raise SupplierNotFoundError(
            f"لا يوجد مورد بالرقم {data.supplier_id} لدى شركتك - لازم تنشئ المورد أولًا"
        )

    order_number = f"PO-{uuid.uuid4().hex[:8].upper()}"

    po = PurchaseOrder(
        company_id=company_id,
        order_number=order_number,
        supplier_id=data.supplier_id,
        expected_date=data.expected_date,
        notes=data.notes,
        status=PurchaseOrderStatus.DRAFT,
    )
    for line_data in data.lines:
        po.lines.append(_resolve_line(db, line_data, company_id))

    db.add(po)
    db.commit()
    db.refresh(po)
    return po


def get_purchase_order(db: Session, po_id: int, company_id: int) -> PurchaseOrder | None:
    return (
        db.query(PurchaseOrder)
        .filter(PurchaseOrder.id == po_id, PurchaseOrder.company_id == company_id)
        .first()
    )


def list_purchase_orders(db: Session, company_id: int) -> list[PurchaseOrder]:
    return (
        db.query(PurchaseOrder)
        .filter(PurchaseOrder.company_id == company_id)
        .order_by(PurchaseOrder.order_date.desc())
        .all()
    )


def transition_status(
    db: Session, po: PurchaseOrder, new_status: PurchaseOrderStatus
) -> PurchaseOrder:
    """
    الدالة اللي بتنفّذ التحويل بين الحالات، مع التحقق إن التحويل مسموح.
    لو التحويل غير مسموح، بترفع InvalidTransitionError - والـ Router
    هو اللي هيحوّلها لرسالة خطأ واضحة للمستخدم (HTTP 400).
    """
    current = po.status
    allowed = ALLOWED_TRANSITIONS.get(current, set())

    if new_status not in allowed:
        raise InvalidTransitionError(
            f"مينفعش تحوّل أمر الشراء من '{current.value}' لـ '{new_status.value}'. "
            f"الحالات المسموحة من '{current.value}': "
            f"{[s.value for s in allowed] if allowed else 'لا يوجد - دي حالة نهائية'}"
        )

    po.status = new_status
    db.commit()
    db.refresh(po)
    return po
