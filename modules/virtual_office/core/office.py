"""
core/office.py — "المكتب الافتراضي": يدير دورة حياة المهمة بالكامل،
من لحظة دخولها حتى إغلاقها أو توقفها عند حد الإعادة الأقصى.

هذا هو المكان الوحيد اللي يقرر "مين يشتغل بعد مين" فعليًا بالتنفيذ —
كل وكيل يقرر الوجهة (hand_off)، والمكتب ينفّذها.
"""

from __future__ import annotations

import os

from modules.virtual_office.agents.base_agent import BaseAgent
from modules.virtual_office.agents.developer import DeveloperAgent
from modules.virtual_office.agents.designer import DesignerAgent
from modules.virtual_office.agents.manager import ManagerAgent
from modules.virtual_office.agents.marketer import MarketerAgent
from modules.virtual_office.agents.qa_reviewer import QAReviewerAgent
from modules.virtual_office.core.event_bus import bus
from modules.virtual_office.core.store import TaskStore, store_from_env
from modules.virtual_office.core.task import Role, Task, TaskStatus
from modules.virtual_office.core.whatsapp import send_report

MAX_STEPS = 12  # سقف أمان يمنع أي حلقة تنقل لا نهائية بين الوكلاء


class VirtualOffice:
    def __init__(self, step_delay: float = 0.0, store: TaskStore | None = None) -> None:
        # step_delay: مدة بقاء الموظف على مكتبه بعد استلام التكليف (ثوانٍ). صفر في الاختبارات.
        self.step_delay = step_delay
        self.agents: dict[Role, BaseAgent] = {
            Role.MANAGER: ManagerAgent(),
            Role.DEVELOPER: DeveloperAgent(),
            Role.DESIGNER: DesignerAgent(),
            Role.MARKETER: MarketerAgent(),
            Role.QA: QAReviewerAgent(),
        }
        self.store = store
        self.tasks: dict[str, Task] = store.load() if store else {}
        for agent in self.agents.values():
            agent.step_delay = step_delay

    async def submit(self, title: str, brief: str, created_by: str = "owner") -> Task:
        task = Task(title=title, brief=brief, created_by=created_by)
        task.log(actor="system", kind="created", message="مهمة جديدة دخلت المكتب")
        self.tasks[task.id] = task
        await bus.publish({
            "task_id": task.id, "task_title": task.title, "actor": "system", "actor_name": "النظام",
            "kind": "created", "message": f"مهمة جديدة: {task.title}",
        })

        task.assign(Role.MANAGER)
        self._persist()
        try:
            await self._run_until_settled(task)
            if task.status in {TaskStatus.DONE, TaskStatus.REJECTED}:
                try:
                    result = await send_report(task)
                    if result is not None:
                        task.log(actor="system", kind="whatsapp_report_sent", message="تم إرسال تقرير المهمة إلى واتساب", **result)
                        await bus.publish({
                            "task_id": task.id, "task_title": task.title, "actor": "system",
                            "actor_name": "النظام", "kind": "whatsapp_report_sent",
                            "message": "تم إرسال تقرير المهمة إلى واتساب", **result,
                        })
                except Exception as exc:
                    task.log(actor="system", kind="whatsapp_report_failed", message=f"فشل إرسال تقرير واتساب: {exc}")
                    await bus.publish({
                        "task_id": task.id, "task_title": task.title, "actor": "system",
                        "actor_name": "النظام", "kind": "whatsapp_report_failed",
                        "message": f"فشل إرسال تقرير واتساب: {exc}",
                    })
        finally:
            self._persist()
        return task

    def _persist(self) -> None:
        if self.store:
            try:
                self.store.save(self.tasks)
            except OSError:
                pass  # فشل الحفظ لا يجب أن يوقف المكتب

    async def _run_until_settled(self, task: Task) -> None:
        steps = 0
        terminal = {TaskStatus.DONE, TaskStatus.REJECTED}
        while task.status not in terminal and steps < MAX_STEPS:
            if task.assigned_to is None:
                break
            agent = self.agents[task.assigned_to]
            await agent.handle(task)
            steps += 1

        if steps >= MAX_STEPS and task.status not in terminal:
            task.status = TaskStatus.REJECTED
            task.log(
                actor="system", kind="safety_stop",
                message=f"إيقاف أمان بعد {MAX_STEPS} خطوة بدون استقرار — تحتاج مراجعة بشرية",
            )
            await bus.publish({
                "task_id": task.id, "task_title": task.title, "actor": "system", "actor_name": "النظام",
                "kind": "safety_stop", "message": "إيقاف أمان: عدد خطوات غير طبيعي",
            })

    def get(self, task_id: str) -> Task | None:
        return self.tasks.get(task_id)

    def list_tasks(self) -> list[Task]:
        return list(self.tasks.values())


# نسخة واحدة مشتركة للتطبيق كله
# ZEROONE_STEP_DELAY: ثوانٍ يقضيها كل موظف على مكتبه لتظهر الحركة (الافتراضي 8، ضع 0 للتعطيل)
office = VirtualOffice(step_delay=float(os.environ.get("ZEROONE_STEP_DELAY", "8")), store=store_from_env())
