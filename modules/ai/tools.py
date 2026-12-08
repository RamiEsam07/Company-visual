"""Allow-listed tools for AI agents; agents never receive raw DB access."""
from fastapi import HTTPException
from sqlalchemy.orm import Session
from modules.rbac import AgentContext
from modules.erp.services import invoice_service, purchase_order_service
from modules.erp.services.audit_service import record


def issue_invoice_from_purchase_order(db: Session, *, po_id: int, context: AgentContext, due_date=None):
    if not context.can("erp.invoice.create"):
        raise HTTPException(status_code=403, detail="agent_missing_permission:erp.invoice.create")
    po = purchase_order_service.get_purchase_order(db, po_id, context.company_id)
    if not po:
        raise HTTPException(status_code=404, detail="purchase_order_not_found")
    from modules.erp.schemas.invoice import InvoiceCreateFromPO
    try:
        invoice = invoice_service.create_invoice_from_po(
            db, po, InvoiceCreateFromPO(purchase_order_id=po_id, due_date=due_date)
        )
        record(db, company_id=context.company_id, actor_user_id=context.user_id,
               actor_type="agent", action="erp.invoice.create", resource_type="invoice",
               resource_id=str(invoice.id), metadata={"agent": context.agent_name, "purchase_order_id": po_id})
        db.commit()
        db.refresh(invoice)
        return invoice
    except Exception:
        db.rollback()
        raise


def transition_purchase_order(db: Session, *, po_id: int, new_status: str, context: AgentContext):
    if not context.can("erp.purchase_order.manage"):
        raise HTTPException(status_code=403, detail="agent_missing_permission:erp.purchase_order.manage")
    po = purchase_order_service.get_purchase_order(db, po_id, context.company_id)
    if not po:
        raise HTTPException(status_code=404, detail="purchase_order_not_found")
    from modules.erp.models.purchase_order import PurchaseOrderStatus
    from modules.erp.services.purchase_order_service import InvalidTransitionError
    try:
        status = PurchaseOrderStatus(new_status)
        result = purchase_order_service.transition_status(db, po, status)
        record(db, company_id=context.company_id, actor_user_id=context.user_id,
               actor_type="agent", action="erp.purchase_order.transition",
               resource_type="purchase_order", resource_id=str(po_id),
               metadata={"agent": context.agent_name, "new_status": new_status})
        db.commit()
        db.refresh(result)
        return result
    except (ValueError, InvalidTransitionError) as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
