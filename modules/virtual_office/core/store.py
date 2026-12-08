"""
core/store.py — حفظ المهام في ملف JSON حتى لا تضيع عند إعادة تشغيل الخادم.

كتابة ذرّية (ملف مؤقت ثم استبدال) فلا يتلف الملف إن انقطع التشغيل أثناء الحفظ.
المسار من ZEROONE_DATA_DIR (الافتراضي ./data). عيّن ZEROONE_PERSIST=0 للتعطيل.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from modules.virtual_office.core.task import Task, TaskStatus
from modules.virtual_office.core.db_store import DatabaseTaskStore

_TERMINAL = {TaskStatus.DONE, TaskStatus.REJECTED}


class TaskStore:
    def __init__(self, directory: str | os.PathLike[str]) -> None:
        self.path = Path(directory) / "tasks.json"

    def save(self, tasks: dict[str, Task]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps([task.to_dict() for task in tasks.values()], ensure_ascii=False)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def load(self) -> dict[str, Task]:
        if not self.path.exists():
            return {}
        try:
            rows = json.loads(self.path.read_text(encoding="utf-8"))
            tasks = {row["id"]: Task.from_dict(row) for row in rows}
        except (ValueError, KeyError, TypeError):
            # ملف تالف: نحتفظ بنسخته ونبدأ نظيفين بدل أن ينهار الخادم
            self.path.replace(self.path.with_suffix(".corrupt"))
            return {}
        for task in tasks.values():
            if task.status not in _TERMINAL:
                task.status = TaskStatus.NEEDS_REVIEW
                task.assigned_to = None
                task.log(actor="system", kind="interrupted", message="أُوقفت المهمة بسبب إعادة تشغيل الخادم — تحتاج مراجعة")
        return tasks


def store_from_env() -> TaskStore | None:
    if os.environ.get("ZEROONE_PERSIST", "1") == "0":
        return None
    if os.environ.get("ZEROONE_TASK_STORAGE", "json").lower() == "postgres":
        return DatabaseTaskStore()
    return TaskStore(os.environ.get("ZEROONE_DATA_DIR", "data"))
