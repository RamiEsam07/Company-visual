"""اختبارات خطة التكليف — تخصصات واضحة، ترتيب ثابت، بلا عشوائية أو تجاوز بالنموذج."""

import pytest

from agents.manager import ManagerAgent
from core.office import VirtualOffice
from core.planning import build_plan, classify
from core.task import AssignmentStatus, Role, Task, TaskStatus


def roles(task):
    return [item.role for item in task.plan]


def test_design_for_web_plans_designer_developer_qa():
    task = Task(title="تصميم موقع جديد", brief="واجهة تفاعلية كاملة")
    plan = build_plan(task, Role.DESIGNER, "keyword_rules", ["تصميم"])
    assert [a.role for a in plan] == [Role.DESIGNER, Role.DEVELOPER, Role.QA]
    assert [a.order for a in plan] == [1, 2, 3]
    assert all(a.objective and a.deliverable and a.reason for a in plan)


def test_pure_design_skips_developer():
    task = Task(title="تصميم شعار", brief="ألوان فقط")
    assert [a.role for a in build_plan(task, Role.DESIGNER, "keyword_rules", ["تصميم"])] == [Role.DESIGNER, Role.QA]


def test_mixed_marketing_design_and_implementation_has_ordered_specialists():
    task = Task(title="حملة تسويق وهوية لموقع", brief="تصميم واجهة وتطوير صفحة تفاعلية")
    plan = build_plan(task, *classify(task))
    assert [a.role for a in plan] == [Role.MARKETER, Role.DESIGNER, Role.DEVELOPER, Role.QA]
    assert "تسويق" in plan[0].reason
    assert "تصميم" in plan[1].reason
    assert plan[2].source == "keyword_rules"
    assert all(a.order == index for index, a in enumerate(plan, 1))


def test_marketing_plus_visual_work_starts_with_message_then_design():
    task = Task(title="تصميم إعلان لحملة تسويقية", brief="محتوى للسوشال")
    plan = build_plan(task, *classify(task))
    assert [a.role for a in plan] == [Role.MARKETER, Role.DESIGNER, Role.QA]


def test_plan_is_deterministic():
    task = Task(title="حملة إعلانية", brief="محتوى للسوشال")
    first = [a.to_dict() for a in build_plan(task, *classify(task))]
    second = [a.to_dict() for a in build_plan(task, *classify(task))]
    assert first == second


def test_reason_names_matched_keywords_or_default():
    task = Task(title="شي غامض", brief="")
    assert "افتراضيًا" in build_plan(task, Role.DEVELOPER, "default")[0].reason
    task = Task(title="حملة", brief="")
    assert "حملة" in build_plan(task, Role.MARKETER, "keyword_rules", ["حملة"])[0].reason


@pytest.mark.asyncio
async def test_manager_publishes_plan_before_handoff():
    task = Task(title="تصميم صفحة", brief="")
    await ManagerAgent().handle(task)
    kinds = [e.kind for e in task.history]
    assert kinds.index("plan_created") < kinds.index("handoff")
    assert roles(task) == [Role.DESIGNER, Role.DEVELOPER, Role.QA]
    assert task.assigned_to == Role.DESIGNER


@pytest.mark.asyncio
async def test_llm_cannot_override_deterministic_assignment(monkeypatch):
    import agents.manager as manager_module

    async def choose_marketer(*_args, **_kwargs):
        raise AssertionError("manager routing must not call the LLM")

    monkeypatch.setattr(manager_module, "llm_think", choose_marketer, raising=False)
    task = Task(title="تصميم شعار", brief="هوية بصرية")
    await ManagerAgent().handle(task)
    assert [item.role for item in task.plan] == [Role.DESIGNER, Role.QA]
    assert task.plan[0].source == "keyword_rules"


@pytest.mark.asyncio
async def test_mixed_assignment_executes_each_role_in_plan_order():
    office = VirtualOffice()
    task = await office.submit("حملة تسويق وهوية لموقع", "تصميم واجهة وتطوير صفحة تفاعلية")
    starts = [e.actor for e in task.history if e.kind == "started" and e.actor != "manager"]
    assert starts == ["marketer", "designer", "developer", "qa_reviewer"]
    assert task.status == TaskStatus.DONE
    assert all(item.status == AssignmentStatus.DONE for item in task.plan)


@pytest.mark.asyncio
async def test_each_worker_starts_with_its_own_assignment_and_all_finish():
    office = VirtualOffice()
    task = await office.submit("تصميم صفحة هبوط", "صفحة لمنتج جديد")
    starts = [e for e in task.history if e.kind == "started" and e.actor != "manager"]
    assert [e.actor for e in starts] == ["designer", "developer", "qa_reviewer"]
    for event in starts:
        assert event.payload["assignment"]["role"] == event.actor
        assert event.payload["assignment"]["objective"]
    assert task.status == TaskStatus.DONE
    assert all(a.status == AssignmentStatus.DONE for a in task.plan)


@pytest.mark.asyncio
async def test_worker_context_contains_own_assignment():
    task = Task(title="تصميم شعار", brief="")
    task.set_plan(build_plan(task, *classify(task)))
    from agents.designer import DesignerAgent
    context = DesignerAgent()._build_context(task)
    assert "مهمتك المحددة" in context and "المخرج المطلوب" in context


@pytest.mark.asyncio
async def test_rework_returns_to_producer_then_qa_again(monkeypatch):
    office = VirtualOffice()
    qa = office.agents[Role.QA]
    calls = {"n": 0}

    async def reject_once(task):
        calls["n"] += 1
        return (calls["n"] > 1), "ملاحظة", True

    monkeypatch.setattr(qa, "_passes_quality_bar", reject_once)
    task = await office.submit("حملة إعلانية", "محتوى")
    order = [e.actor for e in task.history if e.kind == "started" and e.actor != "manager"]
    assert order == ["marketer", "qa_reviewer", "marketer", "qa_reviewer"]
    handback = next(e for e in task.history if e.kind == "handoff" and e.actor == "qa_reviewer")
    assert handback.payload["to"] == "marketer"
    assert task.status == TaskStatus.DONE
