from __future__ import annotations
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from modules.erp.core.database import SessionLocal
from modules.virtual_office.models import OfficeTaskRecord
from modules.virtual_office.core.task import Task, TaskStatus

_TERMINAL = {TaskStatus.DONE, TaskStatus.REJECTED}


class DatabaseTaskStore:
    """Relational task store; the office and ERP share the same SQLAlchemy engine."""
    def save(self, tasks: dict[str, Task], company_id: int | None = None) -> None:
        try:
            with SessionLocal.begin() as db:
                existing = {row.id: row for row in db.query(OfficeTaskRecord).filter(OfficeTaskRecord.company_id == company_id).all()}
                for task_id, task in tasks.items():
                    row = existing.get(task_id)
                    if row is None:
                        row = OfficeTaskRecord(id=task_id, company_id=company_id, payload=task.to_dict())
                        db.add(row)
                    else:
                        row.payload = task.to_dict()
        except SQLAlchemyError:
            # Startup ordering/migration errors must not corrupt in-memory work.
            return

    def load(self, company_id: int | None = None) -> dict[str, Task]:
        try:
            with SessionLocal() as db:
                rows = db.query(OfficeTaskRecord).filter(OfficeTaskRecord.company_id == company_id).all()
                tasks = {row.id: Task.from_dict(row.payload) for row in rows}
        except SQLAlchemyError:
            return {}
        for task in tasks.values():
            if task.status not in _TERMINAL:
                task.status = TaskStatus.NEEDS_REVIEW
                task.assigned_to = None
                task.log(actor="system", kind="interrupted", message="أُوقفت المهمة بسبب إعادة تشغيل الخادم — تحتاج مراجعة")
        return tasks
