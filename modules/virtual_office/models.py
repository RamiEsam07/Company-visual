from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, JSON, String
from modules.erp.core.database import Base


class OfficeTaskRecord(Base):
    __tablename__ = "office_tasks"

    id = Column(String(32), primary_key=True)
    company_id = Column(Integer, nullable=True, index=True)
    payload = Column(JSON, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
