"""
api/app.py — REST لإدارة المهام وWebSocket لبث الحركة الحية.

تشغيل محلي:
    uvicorn api.app:app --reload --port 8000
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from modules.virtual_office.core.event_bus import bus
from modules.virtual_office.core.office import office
from modules.erp.api import ERP_ROUTERS, initialize_erp

app = FastAPI(
    title="ZEROONE Virtual Company",
    description="واجهة تشغيل الشركة الافتراضية وإدارة المهام بين الوكلاء.",
    version="1.0.0",
)

API_KEY = os.environ.get("ZEROONE_API_KEY", "")

# Composition root: bounded contexts are mounted here, while each module
# owns its routers, services and persistence models.
initialize_erp()
for _router in ERP_ROUTERS:
    app.include_router(_router, prefix="/erp")


async def require_key(x_api_key: str | None = Header(default=None)) -> None:
    """إن عُيّن ZEROONE_API_KEY فلا تُقبل مهام جديدة إلا بالترويسة X-API-Key."""
    if API_KEY and not secrets.compare_digest(x_api_key or "", API_KEY):
        raise HTTPException(status_code=401, detail="invalid_api_key")


DASHBOARD_DIR = Path(__file__).resolve().parent.parent / "dashboard"


class NewTaskRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=160, description="عنوان مختصر للمهمة")
    brief: str = Field(min_length=1, max_length=12_000, description="تفاصيل وسياق المهمة")
    created_by: str = Field(default="owner", min_length=1, max_length=120)


EMPLOYEES = [
    {"id": "ceo", "name": "Rami Esam", "role": "ceo", "title": "CEO & Founder", "department": "executive", "zone": "executive", "skills": ["Vision", "Strategy", "Digital Transformation"], "personality": "Founder and final decision-maker", "avatar": "/dashboard/assets/rami-ceo-rigged.glb"},
    {"id": "layla", "name": "ليلى أحمد", "role": "manager", "title": "مديرة العمليات", "department": "executive", "zone": "executive", "skills": ["التخطيط", "التنسيق"], "personality": "حازمة ومنظمة"},
    {"id": "omar", "name": "عمر حسن", "role": "developer", "title": "مهندس برمجيات", "department": "engineering", "zone": "engineering", "skills": ["Python", "APIs"], "personality": "تحليلي وهادئ"},
    {"id": "sara", "name": "سارة النور", "role": "designer", "title": "مصممة تجربة", "department": "engineering", "zone": "engineering", "skills": ["UX", "الأنظمة البصرية"], "personality": "فضولية ودقيقة"},
    {"id": "yassin", "name": "ياسين علي", "role": "marketer", "title": "مسؤول نمو", "department": "growth", "zone": "growth", "skills": ["المحتوى", "تحليل السوق"], "personality": "اجتماعي ومبادر"},
    {"id": "noor", "name": "نور محمد", "role": "qa_reviewer", "title": "محللة جودة", "department": "ai", "zone": "ai", "skills": ["الاختبار", "المخاطر"], "personality": "دقيقة ومستقلة"},
]

DEPARTMENTS = [
    {"id": "executive", "name": "الإدارة التنفيذية", "short": "EXEC", "color": "gold", "manager": "Rami Esam", "zone": "executive"},
    {"id": "engineering", "name": "هندسة البرمجيات", "short": "ENG", "color": "blue", "manager": "عمر حسن", "zone": "engineering"},
    {"id": "ai", "name": "الذكاء والأنظمة", "short": "AI LAB", "color": "violet", "manager": "نور محمد", "zone": "ai"},
    {"id": "growth", "name": "النمو والعلاقات", "short": "GROWTH", "color": "green", "manager": "ياسين علي", "zone": "growth"},
]


@app.get("/health", tags=["system"])
async def health():
    """فحص خفيف لمعرفة أن API متاح."""
    return {"status": "ok", "service": "zeroone", "auth_required": bool(API_KEY)}


@app.get("/company/state", tags=["company"])
async def company_state():
    """قراءة واحدة لحالة الشركة؛ الواجهة لا تعتبر نفسها مصدر الحقيقة."""
    tasks = office.list_tasks()
    # ترتيب حتمي: لكل موظف تُعرض أقدم مهمة نشطة عنده، والباقي يُحسب كطابور
    tasks_by_role: dict[str, list] = {}
    for task in tasks:
        if task.assigned_to and task.status.value == "in_progress":
            tasks_by_role.setdefault(task.assigned_to.value, []).append(task)
    employees = []
    for employee in EMPLOYEES:
        queue = tasks_by_role.get(employee["role"], [])
        task = queue[0] if queue else None
        assignment = task.assignment_for(task.assigned_to) if task else None
        is_ceo = employee["id"] == "ceo"
        employees.append({
            **employee,
            "status": "working" if task else "available",
            "current_task": task.title if task else ("لا توجد مهمة وكيل مخصصة" if is_ceo else "مستعد لاستلام مهمة"),
            "task_id": task.id if task else None,
            "assignment": assignment.to_dict() if assignment else None,
            "queued_tasks": max(0, len(queue) - 1),
            "activity": (assignment.objective if assignment else "تنفيذ مهمة قيد المعالجة") if task else (
                "حضور تنفيذي افتراضي" if is_ceo else "متاح في القسم"),
            "real_execution": bool(task and any(
                event.payload.get("real_thinking") for event in task.history
            )),
        })
    active = [task for task in tasks if task.status.value in {"in_progress", "handed_off", "needs_review"}]
    completed = [task for task in tasks if task.status.value == "done"]
    return {
        "company": {
            "name": "ZEROONE",
            "legal_name": "ZEROONE for Advanced Digital Solutions",
            "mode": "local_simulation",
            "truth_source": "backend",
        },
        "departments": DEPARTMENTS,
        "employees": employees,
        "metrics": {
            "employees": len(employees),
            "active_tasks": len(active),
            "completed_tasks": len(completed),
            "attention": sum(1 for task in tasks if task.status.value in {"rejected", "needs_review"}),
        },
        "tasks": [task.to_dict() for task in tasks[-12:]],
    }


@app.post("/tasks", tags=["tasks"], dependencies=[Depends(require_key)])
async def create_task(req: NewTaskRequest):
    task = await office.submit(req.title, req.brief, req.created_by)
    return task.to_dict()


@app.get("/tasks", tags=["tasks"])
async def list_tasks():
    return [task.to_dict() for task in office.list_tasks()]


@app.get("/tasks/{task_id}", tags=["tasks"])
async def get_task(task_id: str):
    task = office.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task_not_found")
    return task.to_dict()


@app.websocket("/ws/live")
async def live_feed(ws: WebSocket):
    await ws.accept()
    queue = bus.subscribe()
    try:
        while True:
            event = await queue.get()
            await ws.send_json(event)
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(queue)


# تقديم لوحة المتابعة الثابتة
app.mount("/dashboard", StaticFiles(directory=str(DASHBOARD_DIR)), name="dashboard")


@app.get("/", include_in_schema=False)
async def root():
    return FileResponse(str(DASHBOARD_DIR / "index.html"))


@app.get("/virtual-hq", include_in_schema=False)
async def virtual_hq():
    return FileResponse(str(DASHBOARD_DIR / "3d.html"))
