"""حفظ المهام وإعادة تحميلها، وسلوك الإعادة التشغيل."""

import json

import pytest

from core.office import VirtualOffice
from core.store import TaskStore
from core.task import AssignmentStatus, Task, TaskStatus


def test_task_roundtrip_keeps_plan_and_history():
    import asyncio

    async def run():
        office = VirtualOffice()
        return await office.submit("تصميم موقع", "صفحة لمنتج")

    task = asyncio.run(run())
    clone = Task.from_dict(json.loads(json.dumps(task.to_dict(), ensure_ascii=False)))
    assert clone.id == task.id and clone.status == task.status
    assert [a.to_dict() for a in clone.plan] == [a.to_dict() for a in task.plan]
    assert len(clone.history) == len(task.history)


@pytest.mark.asyncio
async def test_office_persists_and_reloads(tmp_path):
    store = TaskStore(tmp_path)
    first = VirtualOffice(store=store)
    task = await first.submit("حملة إعلانية", "محتوى للسوشال")
    second = VirtualOffice(store=TaskStore(tmp_path))
    assert task.id in second.tasks
    assert second.tasks[task.id].status == TaskStatus.DONE


def test_interrupted_tasks_are_flagged_on_load(tmp_path):
    store = TaskStore(tmp_path)
    task = Task(title="معلّقة", brief="x")
    task.status = TaskStatus.IN_PROGRESS
    store.save({task.id: task})
    loaded = store.load()[task.id]
    assert loaded.status == TaskStatus.NEEDS_REVIEW
    assert loaded.history[-1].kind == "interrupted"


def test_corrupt_file_does_not_crash(tmp_path):
    store = TaskStore(tmp_path)
    store.path.write_text("{ليست json", encoding="utf-8")
    assert store.load() == {}
    assert store.path.with_suffix(".corrupt").exists()
