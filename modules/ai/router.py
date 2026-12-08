from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from modules.erp.core.database import get_db
from modules.erp.core.tenancy import CurrentUser
from modules.rbac import AgentContext, require_permission
from modules.ai.tools import issue_invoice_from_purchase_order, transition_purchase_order
from modules.ai.orchestrator import orchestrator
from pydantic import BaseModel, Field


class AgentCommand(BaseModel):
    message: str = Field(min_length=1, max_length=4000)

router = APIRouter(prefix="/ai", tags=["ai-agents"])


@router.post("/execute")
def execute_agent_command(
    command: AgentCommand,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_permission("erp.read")),
):
    """Ask Nemotron to select one allow-listed ERP tool; RBAC is rechecked at execution."""
    context = AgentContext(company_id=user.company_id, user_id=user.user_id,
                           role=user.role, agent_name="nemotron_erp_agent")
    return orchestrator.run(db, user_prompt=command.message, context=context)


@router.post("/invoices/from-purchase-order")
def agent_issue_invoice(
    purchase_order_id: int,
    due_date: datetime | None = None,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_permission("erp.invoice.create")),
):
    """Allow-listed agent action; the JWT user's RBAC is always enforced."""
    context = AgentContext(company_id=user.company_id, user_id=user.user_id,
                           role=user.role, agent_name="erp_invoice_agent")
    return issue_invoice_from_purchase_order(db, po_id=purchase_order_id,
                                             context=context, due_date=due_date)


@router.post("/purchase-orders/transition")
def agent_transition_purchase_order(
    purchase_order_id: int,
    new_status: str,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_permission("erp.purchase_order.manage")),
):
    context = AgentContext(company_id=user.company_id, user_id=user.user_id,
                           role=user.role, agent_name="erp_operations_agent")
    return transition_purchase_order(db, po_id=purchase_order_id,
                                     new_status=new_status, context=context)
