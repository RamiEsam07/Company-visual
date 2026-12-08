"""
Company Model (الشركة / Tenant)
=================================
ده الأساس لكل منطق الـ multi-tenancy. كل شركة عميل بتسجل
= صف جديد هنا. وبعدين كل جدول تاني في النظام (Supplier,
PurchaseOrder, Invoice...) هيبقى ليه عمود company_id بيشاور
على الصف ده - عشان نقدر نفصل بيانات كل عميل عن التاني.
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean
from datetime import datetime, timezone

from modules.erp.core.database import Base


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)  # مثال: zeroone, nour-store
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<Company id={self.id} name={self.name!r} slug={self.slug!r}>"
