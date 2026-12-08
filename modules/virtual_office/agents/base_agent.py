"""
agents/base_agent.py — الكلاس الأساسي لأي وكيل-موظف في الشركة الافتراضية.

كل دور (مدير، مطور، مصمم...) يرث من هذا الكلاس ويعرّف:
  - persona: شخصيته ونبرة تفكيره
  - handle(): كيف يعالج مهمة يستلمها

التفكير الفعلي هنا placeholder صريح (THINKING_BACKEND) — مصمم ليُستبدل
لاحقًا باستدعاء نموذج لغوي حقيقي بدون تغيير بقية النظام.
"""

from __future__ import annotations

import asyncio

from modules.virtual_office.core.event_bus import bus
from modules.virtual_office.core.boundaries import validate_output
from modules.virtual_office.core.task import AssignmentStatus, Role, Task, TaskStatus
from modules.virtual_office.core.thinking import ThinkingUnavailable, think as llm_think


class BaseAgent:
    role: Role
    display_name: str
    persona: str  # وصف شخصيته/أسلوبه — يُستخدم كـ system prompt فعلي عند استدعاء Claude

    def __init__(self) -> None:
        if not hasattr(self, "role"):
            raise NotImplementedError("كل وكيل لازم يحدد role")

    async def _emit(self, task: Task, kind: str, message: str, **payload) -> None:
        task.log(actor=self.role.value, kind=kind, message=message, **payload)
        await bus.publish({
            "task_id": task.id,
            "task_title": task.title,
            "actor": self.role.value,
            "actor_name": self.display_name,
            "kind": kind,
            "message": message,
            **payload,
        })

    async def _begin(self, task: Task, message: str) -> None:
        """استلام المهمة: يفعّل تكليف هذا الموظف ويعلن البداية مع تفاصيل التكليف."""
        assignment = task.assignment_for(self.role)
        task.status = TaskStatus.IN_PROGRESS
        task.assigned_to = self.role
        extra = {}
        if assignment is not None:
            assignment.status = AssignmentStatus.ACTIVE
            extra["assignment"] = assignment.to_dict()
        await self._emit(task, "started", message, **extra)
        delay = getattr(self, "step_delay", 0.0)
        if delay > 0:
            await asyncio.sleep(delay)  # يبقى على مكتبه فتظهر الحركة قبل التسليم

    def _next_role(self, task: Task, default: Role) -> Role:
        """يغلق تكليفي ويعيد الموظف التالي في الخطة، أو default إن لم توجد خطة."""
        assignment = task.assignment_for(self.role)
        if assignment is None:
            return default
        assignment.status = AssignmentStatus.DONE
        following = task.next_pending_after(assignment.order)
        return following.role if following else default

    def _build_context(self, task: Task) -> str:
        """يبني السياق اللي يُرسل كـ user message — عنوان المهمة ومخرجات من سبقه."""
        lines = [f"عنوان المهمة: {task.title}", f"الوصف: {task.brief}"]
        mine = task.assignment_for(self.role)
        if mine is not None:
            lines.append(f"مهمتك المحددة: {mine.objective}")
            lines.append(f"المخرج المطلوب منك: {mine.deliverable}")
        if task.artifacts:
            lines.append("مخرجات سابقة من زملاء آخرين:")
            for role_name, artifact in task.artifacts.items():
                lines.append(f"- {role_name}: {artifact}")
        lines.append("أنتج مخرجك لهذه المهمة من منظور دورك، بإيجاز ووضوح.")
        return "\n".join(lines)

    async def think(self, task: Task) -> tuple[str, bool]:
        """
        يحاول تفكيرًا فعليًا عبر Claude. لو غير متاح (لا مفتاح API، فشل
        اتصال)، يرجع نصًا احتياطيًا صريحًا — ويُعلن ذلك بوضوح عبر الـ
        boolean الثاني (real=False) بدل التظاهر بأن هذا تفكير فعلي.

        يرجّع: (النص, real) — real=True فقط لو جاء فعليًا من Claude.
        """
        try:
            context = self._build_context(task)
            result = await llm_think(self.persona, context)
            return result, True
        except ThinkingUnavailable as exc:
            fallback = f"[تفكير غير متاح: {exc}] — مخرج احتياطي أولي لـ: {task.title}"
            return fallback, False

    async def _accept_output(self, task: Task, text: str) -> bool:
        """يفحص المخرج قبل تخزينه؛ المخالفة لا تدخل artifacts."""
        result = validate_output(self.role, text)
        if result.allowed:
            return True
        await self._emit(
            task, "boundary_violation",
            f"مخرج مرفوض خارج حدود الدور: {', '.join(result.violations)}",
            violations=list(result.violations),
        )
        task.status = TaskStatus.NEEDS_REVIEW
        return False

    async def handle(self, task: Task) -> None:
        """
        كل دور يبني منطقه الخاص فوق هذي — لازم:
        1) يعلن البداية (_emit kind='started')
        2) يستدعي think() وينتج مخرج
        3) يحفظ المخرج بـ task.artifacts[self.role.value]
        4) يسلّم (task.hand_off) أو يُنهي (task.status = DONE)
        """
        raise NotImplementedError
