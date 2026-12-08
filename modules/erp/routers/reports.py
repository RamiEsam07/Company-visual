from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from modules.erp.core.database import get_db
from modules.erp.core.tenancy import get_current_company_id
from modules.erp.schemas.reports import OutstandingSummary
from modules.erp.services import reports_service

router = APIRouter(prefix="/reports", tags=["التقارير"])


@router.get("/outstanding", response_model=OutstandingSummary)
def get_outstanding_summary(
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    """
    أهم تقرير في النظام من ناحية القيمة العملية: إجمالي المستحقات
    غير المدفوعة، وقائمة الفواتير المتأخرة مرتبة بالأكثر تأخرًا أولًا.
    متاح لأي دور (حتى viewer) - معرفة الموقف المالي مفيدة للجميع.
    """
    return reports_service.get_outstanding_summary(db, company_id)
