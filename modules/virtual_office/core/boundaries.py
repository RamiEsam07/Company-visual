"""حدود أدوار الوكلاء: حواجز برمجية قبل حفظ أي مخرج."""
from __future__ import annotations

import re
from dataclasses import dataclass
from modules.virtual_office.core.task import Role


@dataclass(frozen=True)
class BoundaryResult:
    allowed: bool
    violations: tuple[str, ...] = ()


_CODE = re.compile(r"\b(function|import|export|class|def|async|await|const|let|var)\b|```(?:js|javascript|python|typescript|ts)?", re.I)
_VISUAL_FINAL = re.compile(r"\b(final visual|final design|choose the colors|اختيار الألوان النهائي|القرار البصري النهائي)\b", re.I)
_TECH_STRUCTURE = re.compile(r"\b(api|endpoint|database|schema|backend|frontend code|architecture|كود|واجهة برمجية|قاعدة بيانات)\b", re.I)
_QA_EXECUTION = re.compile(r"\b(function|import|class|def|implement|implementation|build|create a new|أنشئ|نفّذ|كود)\b", re.I)
_MANAGER_SPECIALTY = re.compile(r"\b(function|import|class|def|write code|design the logo|campaign copy|كود|صمّم الشعار|اكتب المحتوى)\b", re.I)


def validate_output(role: Role, text: str) -> BoundaryResult:
    """يتحقق من النص الخام فقط؛ لا يمنح النموذج صلاحية تغيير التكليف."""
    value = text or ""
    violations: list[str] = []
    if role is Role.DESIGNER and _CODE.search(value):
        violations.append("designer_cannot_produce_code")
    if role is Role.DEVELOPER and _VISUAL_FINAL.search(value):
        violations.append("developer_cannot_make_final_visual_decision")
    if role is Role.MARKETER and (_CODE.search(value) or _TECH_STRUCTURE.search(value)):
        violations.append("marketer_cannot_produce_technical_structure_or_code")
    if role is Role.QA and _QA_EXECUTION.search(value):
        violations.append("qa_must_only_accept_or_reject_with_reason")
    if role is Role.MANAGER and _MANAGER_SPECIALTY.search(value):
        violations.append("manager_must_coordinate_not_produce_specialist_output")
    return BoundaryResult(not violations, tuple(violations))
