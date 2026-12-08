"""
Pydantic Schemas للمورد.

ليه محتاجين Schema منفصل عن الـ Model؟
- الـ Model (في app/models/) هو تمثيل قاعدة البيانات
- الـ Schema هو "شكل" البيانات اللي بتتبادلها مع العميل (frontend/Postman)
فصلهم عن بعض معناه إنك تقدر تتحكم بالظبط في إيه اللي العميل يقدر
يبعته وإيه اللي يرجعله، من غير ما تكشف تفاصيل داخلية في قاعدة البيانات.
"""
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class SupplierBase(BaseModel):
    name: str
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    tax_number: Optional[str] = None
    address: Optional[str] = None


class SupplierCreate(SupplierBase):
    """شكل البيانات لما تيجي تنشئ مورد جديد - نفس الأساسي بالظبط هنا."""
    pass


class SupplierResponse(SupplierBase):
    """شكل البيانات لما ترجع مورد موجود للعميل - بيضيف id و created_at."""
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)  # يسمح بالتحويل مباشرة من SQLAlchemy model
