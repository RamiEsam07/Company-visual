"""
Supplier Model (المورد)
=========================
ده أول "business object" في النظام - زي ما Odoo بيسميها.
كل class هنا بيتحول تلقائيًا لجدول في قاعدة البيانات بفضل SQLAlchemy ORM،
بالظبط زي ما شرحنا في معمارية Odoo (class بايثون -> عمود في الداتابيز).
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from modules.erp.core.database import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    # كل مورد لازم يتبع لشركة محددة - ده قلب الـ multi-tenancy. أي
    # استعلام عن الموردين لازم يترشّح بالعمود ده، وإلا شركة هتشوف
    # موردين شركة تانية بالغلط.
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    contact_person = Column(String(200), nullable=True)
    phone = Column(String(50), nullable=True)
    email = Column(String(200), nullable=True)
    tax_number = Column(String(100), nullable=True)
    address = Column(String(300), nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # العلاقة مع أوامر الشراء - مورد واحد ممكن يكون ليه كذا أمر شراء
    purchase_orders = relationship("PurchaseOrder", back_populates="supplier")

    def __repr__(self):
        return f"<Supplier id={self.id} name={self.name!r}>"
