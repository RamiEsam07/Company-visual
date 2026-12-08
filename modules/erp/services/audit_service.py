from sqlalchemy.orm import Session
from modules.erp.models.audit import AuditEvent


def record(db: Session, *, company_id: int | None, actor_user_id: int | None,
           actor_type: str, action: str, resource_type: str | None = None,
           resource_id: str | None = None, metadata: dict | None = None) -> AuditEvent:
    event = AuditEvent(company_id=company_id, actor_user_id=actor_user_id,
                       actor_type=actor_type, action=action,
                       resource_type=resource_type, resource_id=resource_id,
                       metadata_json=metadata or {})
    db.add(event)
    db.flush()
    return event
