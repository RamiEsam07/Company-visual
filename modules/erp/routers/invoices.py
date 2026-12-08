"""
Invoice Router
==============
لاحظ: فيه endpoint واحد بس لإنشاء فاتورة، وهو مربوط بأمر شراء موجود.
مفيش endpoint لإنشاء فاتورة "حرة" من غير أمر شراء - ده قرار تصميمي
مقصود يمنع فواتير "معلّقة" مش مرتبطة بحاجة حقيقية.

كل الكتابة محصورة على admin/accountant - القراءة متاحة للجميع.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from modules.erp.core.database import get_db
from modules.erp.core.tenancy import get_current_company_id, require_roles
from modules.erp.schemas.invoice import InvoiceCreateFromPO, InvoiceResponse
from modules.erp.services import invoice_service, purchase_order_service as po_service

router = APIRouter(prefix="/invoices", tags=["الفواتير"])


@router.post(
    "/",
    response_model=InvoiceResponse,
    dependencies=[Depends(require_roles("admin", "accountant"))],
)
def create_invoice(
    data: InvoiceCreateFromPO,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    po = po_service.get_purchase_order(db, data.purchase_order_id, company_id)
    if not po:
        raise HTTPException(status_code=404, detail="أمر الشراء غير موجود")

    try:
        return invoice_service.create_invoice_from_po(db, po, data)
    except invoice_service.PurchaseOrderNotReceivedError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except invoice_service.AlreadyInvoicedError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.get("/", response_model=list[InvoiceResponse])
def list_invoices(
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    return invoice_service.list_invoices(db, company_id)


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    invoice = invoice_service.get_invoice(db, invoice_id, company_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="الفاتورة غير موجودة")
    return invoice


@router.post(
    "/{invoice_id}/post",
    response_model=InvoiceResponse,
    dependencies=[Depends(require_roles("admin", "accountant"))],
)
def post_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    invoice = invoice_service.get_invoice(db, invoice_id, company_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="الفاتورة غير موجودة")
    try:
        return invoice_service.post_invoice(db, invoice)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/{invoice_id}/pay",
    response_model=InvoiceResponse,
    dependencies=[Depends(require_roles("admin", "accountant"))],
)
def pay_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    invoice = invoice_service.get_invoice(db, invoice_id, company_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="الفاتورة غير موجودة")
    try:
        return invoice_service.mark_as_paid(db, invoice)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
