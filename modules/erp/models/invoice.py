"""
Invoice Model (الفاتورة)
==========================
الفاتورة بتتولد (عادة) من أمر شراء بعد ما يوصل لحالة RECEIVED.
ليها دورة حياة أبسط من أمر الشراء: مسودة -> مُرحّلة -> مدفوعة.
"""
import enum
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Numeric
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from modules.erp.core.database import Base


class InvoiceStatus(str, enum.Enum):
    DRAFT = "draft"
    POSTED = "posted"      # اتأكدت واتسجلت رسميًا في الحسابات
    PAID = "paid"
    CANCELLED = "cancelled"


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)

    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=True)

    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.DRAFT, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False, default=0)

    invoice_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    due_date = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    supplier = relationship("Supplier")
    purchase_order = relationship("PurchaseOrder", back_populates="invoices")

    def __repr__(self):
        return f"<Invoice {self.invoice_number} status={self.status.value}>"
