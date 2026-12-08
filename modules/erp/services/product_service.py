from sqlalchemy.orm import Session

from modules.erp.models.product import Product
from modules.erp.schemas.product import ProductCreate


class DuplicateProductNameError(Exception):
    pass


def create_product(db: Session, data: ProductCreate, company_id: int) -> Product:
    # منع تكرار اسم نفس المنتج داخل نفس الشركة - بيحافظ على نظافة
    # الكتالوج (الهدف الأساسي من وجوده أصلًا)
    existing = (
        db.query(Product)
        .filter(Product.company_id == company_id, Product.name == data.name)
        .first()
    )
    if existing:
        raise DuplicateProductNameError(f"يوجد بالفعل صنف بالاسم '{data.name}' في كتالوجك")

    product = Product(**data.model_dump(), company_id=company_id)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def get_product(db: Session, product_id: int, company_id: int) -> Product | None:
    return (
        db.query(Product)
        .filter(Product.id == product_id, Product.company_id == company_id)
        .first()
    )


def list_products(db: Session, company_id: int) -> list[Product]:
    return (
        db.query(Product)
        .filter(Product.company_id == company_id)
        .order_by(Product.name)
        .all()
    )
