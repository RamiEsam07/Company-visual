"""
PurchaseOrder Router
====================
لاحظ endpoint "/transition" - ده endpoint منفصل خصيصًا لتغيير الحالة،
مش جزء من "تعديل عام". ده قرار تصميمي مقصود: تغيير الحالة عملية لها
معنى خاص (زي "اعتماد" في agent-engine)، مش مجرد تعديل حقل عادي،
فبيستاهل endpoint واضح لوحده.

كل الكتابة (إنشاء، تحويل حالة) محصورة على admin/accountant.
القراءة متاحة لأي دور مسجّل دخول.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from modules.erp.core.database import get_db
from modules.erp.core.tenancy import get_current_company_id, require_roles
from modules.erp.models.purchase_order import PurchaseOrderStatus
from modules.erp.schemas.purchase_order import PurchaseOrderCreate, PurchaseOrderResponse
from modules.erp.services import purchase_order_service as po_service

router = APIRouter(prefix="/purchase-orders", tags=["أوامر الشراء"])


class TransitionRequest(BaseModel):
    new_status: PurchaseOrderStatus


@router.post(
    "/",
    response_model=PurchaseOrderResponse,
    dependencies=[Depends(require_roles("admin", "accountant"))],
)
def create_purchase_order(
    data: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    try:
        return po_service.create_purchase_order(db, data, company_id)
    except po_service.SupplierNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except po_service.ProductNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except po_service.IncompleteLineError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/", response_model=list[PurchaseOrderResponse])
def list_purchase_orders(
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    return po_service.list_purchase_orders(db, company_id)


@router.get("/{po_id}", response_model=PurchaseOrderResponse)
def get_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    po = po_service.get_purchase_order(db, po_id, company_id)
    if not po:
        raise HTTPException(status_code=404, detail="أمر الشراء غير موجود")
    return po


@router.post(
    "/{po_id}/transition",
    response_model=PurchaseOrderResponse,
    dependencies=[Depends(require_roles("admin", "accountant"))],
)
def transition_purchase_order(
    po_id: int,
    request: TransitionRequest,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    po = po_service.get_purchase_order(db, po_id, company_id)
    if not po:
        raise HTTPException(status_code=404, detail="أمر الشراء غير موجود")

    try:
        return po_service.transition_status(db, po, request.new_status)
    except po_service.InvalidTransitionError as e:
        raise HTTPException(status_code=400, detail=str(e))
