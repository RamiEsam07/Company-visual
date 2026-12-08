"""
Supplier Service
================
هنا بنحط منطق التعامل مع الموردين. الـ Router (API layer) هيستدعي
الدوال دي، مش هيتكلم مع قاعدة البيانات مباشرة. ده بيخلي الكود قابل
لإعادة الاستخدام (مثلاً، لو عايز تستخدم نفس المنطق من سكريبت مش API).
"""
from sqlalchemy.orm import Session
from modules.erp.models.supplier import Supplier
from modules.erp.schemas.supplier import SupplierCreate


def create_supplier(db: Session, data: SupplierCreate, company_id: int) -> Supplier:
    supplier = Supplier(**data.model_dump(), company_id=company_id)
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


def get_supplier(db: Session, supplier_id: int, company_id: int) -> Supplier | None:
    # لاحظ: بنفلتر بـ id و company_id مع بعض. لو مورد رقم 5 بتاع شركة A،
    # وشركة B حاولت تجيبه بنفس الـ id، النتيجة None - زي إنه مش موجود خالص.
    return (
        db.query(Supplier)
        .filter(Supplier.id == supplier_id, Supplier.company_id == company_id)
        .first()
    )


def list_suppliers(db: Session, company_id: int) -> list[Supplier]:
    return (
        db.query(Supplier)
        .filter(Supplier.company_id == company_id)
        .order_by(Supplier.name)
        .all()
    )
