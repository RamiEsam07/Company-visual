"""
PurchaseOrder Model (أمر الشراء)
=================================
ده قلب الـ workflow. أمر الشراء بيمر بحالات (states) زي بالظبط
مبدأ approve/execute اللي بنيته في agent-engine:

    DRAFT -> CONFIRMED -> RECEIVED -> INVOICED

كل حالة ليها معنى واضح، ومينفعش تقفز من حالة لحالة بعيدة
(مثلاً من DRAFT لـ INVOICED مباشرة) - ده بنتأكد منه في الـ service layer
مش في الـ Model نفسه.
"""
import enum
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Numeric
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from modules.erp.core.database import Base


class PurchaseOrderStatus(str, enum.Enum):
    DRAFT = "draft"              # مسودة - لسه بتتعدل
    CONFIRMED = "confirmed"      # اتأكد وبقى رسمي، اتبعت للمورد
    RECEIVED = "received"        # البضاعة/الخدمة وصلت فعليًا
    INVOICED = "invoiced"        # اتعمله فاتورة
    CANCELLED = "cancelled"      # اتلغى


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    order_number = Column(String(50), unique=True, nullable=False, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    status = Column(Enum(PurchaseOrderStatus), default=PurchaseOrderStatus.DRAFT, nullable=False)

    order_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    expected_date = Column(DateTime, nullable=True)

    notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    supplier = relationship("Supplier", back_populates="purchase_orders")
    lines = relationship("PurchaseOrderLine", back_populates="purchase_order", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="purchase_order")

    @property
    def total_amount(self):
        """المجموع الكلي - بيتحسب تلقائي من بنود الأمر، مش قيمة مخزّنة ثابتة."""
        return sum(line.subtotal for line in self.lines)

    def __repr__(self):
        return f"<PurchaseOrder {self.order_number} status={self.status.value}>"


class PurchaseOrderLine(Base):
    """
    بند في أمر الشراء - صنف واحد بكميته وسعره.

    product_id اختياري عمدًا: لو موجود، البند مرتبط بمنتج حقيقي من
    الكتالوج. لكن product_name بيفضل متخزن دايمًا كـ"صورة لحظية"
    (snapshot) لاسم الصنف وقت إنشاء الأمر - لو المنتج اتغيّر اسمه
    في الكتالوج بعدين، أمر الشراء القديم يفضل يعرض الاسم القديم
    اللي كان صحيح وقتها، مش الاسم الجديد.
    """
    __tablename__ = "purchase_order_lines"

    id = Column(Integer, primary_key=True, index=True)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)

    product_name = Column(String(200), nullable=False)
    quantity = Column(Numeric(10, 2), nullable=False, default=1)
    unit_price = Column(Numeric(10, 2), nullable=False, default=0)

    purchase_order = relationship("PurchaseOrder", back_populates="lines")

    @property
    def subtotal(self):
        return float(self.quantity) * float(self.unit_price)
