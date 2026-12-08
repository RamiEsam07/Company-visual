"""
Supplier Router
===============
كل endpoint هنا بسيط عمدًا: بياخد الطلب، يستدعي الـ Service المناسب،
ويرجّع النتيجة. المنطق الحقيقي كله في app/services/ - الـ Router
مجرد "بوابة" بتوصل HTTP request بمنطق الشغل.

لاحظ dependencies=[Depends(require_roles(...))] في الـ POST - ده
بيتنفذ *قبل* الدالة نفسها، فلو الصلاحية مش كافية، الطلب بيترفض
بـ 403 من غير ما أي كود جوه الدالة يتنفذ خالص.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from modules.erp.core.database import get_db
from modules.erp.core.tenancy import get_current_company_id, require_roles
from modules.erp.schemas.supplier import SupplierCreate, SupplierResponse
from modules.erp.services import supplier_service

router = APIRouter(prefix="/suppliers", tags=["الموردين"])


@router.post(
    "/",
    response_model=SupplierResponse,
    dependencies=[Depends(require_roles("admin", "accountant"))],
)
def create_supplier(
    data: SupplierCreate,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    return supplier_service.create_supplier(db, data, company_id)


@router.get("/", response_model=list[SupplierResponse])
def list_suppliers(
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    # مفيش require_roles هنا - أي مستخدم (حتى viewer) يقدر يشوف القائمة
    return supplier_service.list_suppliers(db, company_id)


@router.get("/{supplier_id}", response_model=SupplierResponse)
def get_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    supplier = supplier_service.get_supplier(db, supplier_id, company_id)
    if not supplier:
        raise HTTPException(status_code=404, detail="المورد غير موجود")
    return supplier
