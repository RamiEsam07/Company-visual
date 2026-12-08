from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, JSON, String, ForeignKey
from modules.erp.core.database import Base


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    actor_type = Column(String(30), nullable=False, default="user")
    action = Column(String(120), nullable=False, index=True)
    resource_type = Column(String(80), nullable=True)
    resource_id = Column(String(120), nullable=True)
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
