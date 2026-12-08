"""تشغيل تجربة OpenHands آمنة داخل integrations/openhands-sandbox."""
from __future__ import annotations

import sys
from pathlib import Path

# يسمح بالتشغيل المباشر من PowerShell عبر python integrations\run_openhands_demo.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.task import Assignment, AssignmentStatus, Role, Task
from integrations.openhands_bridge import run_developer_task


root = Path(__file__).resolve().parent / "openhands-sandbox"
root.mkdir(exist_ok=True)

assignment = Assignment(
    role=Role.DEVELOPER,
    order=1,
    objective="إنشاء ملف توثيق تجريبي يشرح أن OpenHands يعمل داخل Workspace معزول",
    deliverable="ملف OPENHANDS_RESULT.md داخل Workspace يحتوي على شرح مختصر",
    reason="اختبار يدوي آمن لمحرك التنفيذ التقني",
    source="manual_demo",
    status=AssignmentStatus.ACTIVE,
)
task = Task(
    title="اختبار OpenHands داخل ZEROONE",
    brief="أنشئ ملف OPENHANDS_RESULT.md فقط داخل مجلد الاختبار، ولا تعدّل أي ملف خارج Workspace.",
)
task.set_plan([assignment])
task.assigned_to = Role.DEVELOPER

print(f"Workspace: {root}")
print(run_developer_task(task, workspace=root))
print("راجع الملف: " + str(root / "OPENHANDS_RESULT.md"))
