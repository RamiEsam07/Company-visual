"""
Product Model (المنتج/الصنف)
==============================
بدل ما كل بند أمر شراء يكتب اسم الصنف كنص حر، بقى فيه كتالوج
مركزي لكل شركة. الفايدة:
1. سعر مرجعي ثابت (default_price) - تقدر تقارن سعر المورد بيه
2. تناسق الأسماء (مفيش "ورق A4" و"ورق ايه 4" كصنفين مختلفين)
3. أساس لتقارير مستقبلية زي "أكتر صنف بنشتريه"
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from modules.erp.core.database import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)

    name = Column(String(200), nullable=False, index=True)
    sku = Column(String(100), nullable=True)  # كود الصنف الداخلي، اختياري
    unit = Column(String(50), nullable=True, default="قطعة")  # وحدة القياس: قطعة، كرتونة، كيلو...
    default_price = Column(Numeric(10, 2), nullable=False, default=0)  # آخر/متوقع سعر شراء

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<Product id={self.id} name={self.name!r}>"
