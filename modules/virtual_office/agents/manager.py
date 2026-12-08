"""
agents/manager.py — المدير: ينشئ خطة دورية حتمية ويعلنها قبل التنفيذ.

قرار الإسناد يعتمد قواعد الاختصاص الشفافة فقط، حتى عند توافر نموذج لغوي؛
يظل استخدام النموذج اختياريًا داخل أعمال الموظفين ومراجعة الجودة.
"""

from __future__ import annotations

from modules.virtual_office.agents.base_agent import BaseAgent
from modules.virtual_office.core.planning import ROLE_LABELS, build_plan, classify
from modules.virtual_office.core.task import Role, Task


class ManagerAgent(BaseAgent):
    role = Role.MANAGER
    display_name = "المدير"
    persona = "مدير عمليات منظم يعلن تسلسل العمل وسبب اختيار كل اختصاص."

    def route(self, task: Task) -> Role:
        """يرجع أول دور من تصنيف حتمي لا يستدعي نموذجًا لغويًا."""
        return classify(task)[0]

    async def handle(self, task: Task) -> None:
        await self._emit(task, "started", "استلمت الطلب، أبني خطة اختصاصات واضحة")

        target, matched, plan_source = classify(task)
        await self._emit(
            task,
            "routing_decision",
            f"حددت أن هذا الطلب يبدأ عند: {target.value}",
            target=target.value,
            routing_source=plan_source,
            matched_keywords=matched,
        )

        # الخطة كاملة ومرتبة قبل تحرك أول موظف.
        plan = build_plan(task, target, plan_source, matched)
        task.set_plan(plan)
        team = "، ".join(f"{item.order}) {ROLE_LABELS[item.role]}" for item in plan)
        await self._emit(
            task,
            "plan_created",
            f"وزّعت المهمة على {len(plan)} موظفين بالترتيب: {team}",
            plan=[item.to_dict() for item in plan],
        )

        task.assign(Role.MANAGER)
        task.hand_off(target, note=f"توجيه حتمي من المدير إلى {target.value}")
