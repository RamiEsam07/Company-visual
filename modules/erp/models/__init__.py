"""
لازم نستورد كل الموديلز هنا، عشان SQLAlchemy يعرف يبني العلاقات (relationships)
بينهم صح وقت إنشاء الجداول. لو نسيت تستورد موديل هنا، هتلاقي error غريب
بيقول "relationship not found" حتى لو الكود شكله سليم.
"""
from modules.erp.models.company import Company
from modules.erp.models.user import User, UserRole
from modules.erp.models.supplier import Supplier
from modules.erp.models.product import Product
from modules.erp.models.purchase_order import PurchaseOrder, PurchaseOrderLine, PurchaseOrderStatus
from modules.erp.models.invoice import Invoice, InvoiceStatus
from modules.erp.models.audit import AuditEvent

__all__ = [
    "Company",
    "User",
    "UserRole",
    "Supplier",
    "Product",
    "PurchaseOrder",
    "PurchaseOrderLine",
    "PurchaseOrderStatus",
    "Invoice",
    "InvoiceStatus",
    "AuditEvent",
]
