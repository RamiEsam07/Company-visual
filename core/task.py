"""
core/task.py — نموذج المهمة الأساسي.

كل طلب يدخل الشركة الافتراضية يتحول إلى Task واحد يتنقل بين
الموظفين-الوكلاء، كل وحد يضيف مخرجاته ويمرره للي بعده.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class TaskStatus(str, Enum):
    QUEUED = "queued"           # بانتظار موظف يلتقطها
    IN_PROGRESS = "in_progress"  # موظف شغال عليها الآن
    HANDED_OFF = "handed_off"   # سُلّمت لموظف تالي
    NEEDS_REVIEW = "needs_review"  # بانتظار مراجعة الجودة
    REJECTED = "rejected"       # المراجع رفضها، رجعت لصاحبها
    DONE = "done"               # اكتملت ووُفقت عليها


class Role(str, Enum):
    MANAGER = "manager"
    DEVELOPER = "developer"
    DESIGNER = "designer"
    MARKETER = "marketer"
    QA = "qa_reviewer"


class AssignmentStatus(str, Enum):
    PENDING = "pending"   # مخصصة لموظف لكنه لم يستلمها بعد
    ACTIVE = "active"     # استلمها الموظف ويعمل عليها الآن
    DONE = "done"         # سلّم الموظف مخرجه


@dataclass
class Assignment:
    """تكليف محدد لموظف واحد داخل مهمة: ماذا يفعل، وما المطلوب منه، ولماذا هو بالذات."""
    role: Role
    order: int
    objective: str
    deliverable: str
    reason: str
    source: str  # "llm" | "keyword_rules" | "default" | "workflow"
    status: AssignmentStatus = AssignmentStatus.PENDING

    def to_dict(self) -> dict[str, Any]:
        return {
            "role": self.role.value,
            "order": self.order,
            "objective": self.objective,
            "deliverable": self.deliverable,
            "reason": self.reason,
            "source": self.source,
            "status": self.status.value,
        }


@dataclass
class TaskEvent:
    """سجل واحد في تاريخ المهمة — يُستخدم لتغذية الواجهة الحية."""
    at: str
    actor: str
    kind: str          # "created" | "started" | "handoff" | "comment" | "approved" | "rejected" | "completed"
    message: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class Task:
    title: str
    brief: str
    created_by: str = "owner"
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    status: TaskStatus = TaskStatus.QUEUED
    assigned_to: Role | None = None
    history: list[TaskEvent] = field(default_factory=list)
    artifacts: dict[str, Any] = field(default_factory=dict)  # مخرجات كل موظف باسمه
    revision_count: int = 0
    plan: list[Assignment] = field(default_factory=list)  # خطة التكليف: تُبنى مرة واحدة بقرار المدير

    # ---- خطة التكليف ----
    def set_plan(self, plan: list[Assignment]) -> None:
        self.plan = sorted(plan, key=lambda item: item.order)

    def assignment_for(self, role: Role) -> Assignment | None:
        """تكليف هذا الدور: النشط أولًا، ثم الأقدم المعلّق، ثم الأخير المنجز (حالة إعادة العمل)."""
        mine = [item for item in self.plan if item.role == role]
        for wanted in (AssignmentStatus.ACTIVE, AssignmentStatus.PENDING):
            found = next((item for item in mine if item.status == wanted), None)
            if found:
                return found
        return mine[-1] if mine else None

    def next_pending_after(self, order: int) -> Assignment | None:
        return next(
            (item for item in self.plan if item.order > order and item.status == AssignmentStatus.PENDING),
            None,
        )

    def log(self, actor: str, kind: str, message: str, **payload: Any) -> TaskEvent:
        event = TaskEvent(
            at=datetime.now(timezone.utc).isoformat(),
            actor=actor,
            kind=kind,
            message=message,
            payload=payload,
        )
        self.history.append(event)
        return event

    def assign(self, role: Role) -> None:
        self.assigned_to = role
        self.status = TaskStatus.IN_PROGRESS

    def hand_off(self, to_role: Role, note: str = "") -> None:
        self.status = TaskStatus.HANDED_OFF
        self.log(
            actor=self.assigned_to.value if self.assigned_to else "system",
            kind="handoff",
            message=note or f"تسليم المهمة إلى {to_role.value}",
            to=to_role.value,
        )
        self.assigned_to = to_role

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Task":
        """يعيد بناء مهمة من to_dict() (للتحميل بعد إعادة تشغيل الخادم)."""
        task = cls(title=data["title"], brief=data.get("brief", ""), created_by=data.get("created_by", "owner"))
        task.id = data["id"]
        task.status = TaskStatus(data["status"])
        task.assigned_to = Role(data["assigned_to"]) if data.get("assigned_to") else None
        task.artifacts = dict(data.get("artifacts") or {})
        task.revision_count = int(data.get("revision_count", 0))
        task.history = [
            TaskEvent(at=e["at"], actor=e["actor"], kind=e["kind"], message=e["message"], payload=dict(e.get("payload") or {}))
            for e in data.get("history", [])
        ]
        task.plan = [
            Assignment(
                role=Role(a["role"]), order=a["order"], objective=a["objective"], deliverable=a["deliverable"],
                reason=a["reason"], source=a["source"], status=AssignmentStatus(a["status"]),
            )
            for a in data.get("plan", [])
        ]
        return task

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "brief": self.brief,
            "created_by": self.created_by,
            "status": self.status.value,
            "assigned_to": self.assigned_to.value if self.assigned_to else None,
            "revision_count": self.revision_count,
            "artifacts": self.artifacts,
            "plan": [item.to_dict() for item in self.plan],
            "history": [
                {"at": e.at, "actor": e.actor, "kind": e.kind, "message": e.message, "payload": e.payload}
                for e in self.history
            ],
        }
