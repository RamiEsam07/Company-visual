"""
core/planning.py — بناء خطة تكليف حتمية ومفسّرة لكل مهمة.

يُستخرج كل اختصاص مطلوب من نص الطلب بقواعد ثابتة، ثم تُرتب المخرجات
كتسلسل عمل مفهوم: التسويق قبل التصميم عند اجتماعهما، ثم التنفيذ التقني،
ثم مراجعة الجودة. لا يختار نموذج لغوي الموظف ولا توجد عشوائية.
"""

from __future__ import annotations

from modules.virtual_office.core.task import Assignment, Role, Task

# الكلمات ثابتة، وتظهر المطابقات في سبب إسناد المهمة.
ROUTING_HINTS: dict[Role, tuple[str, ...]] = {
    Role.DESIGNER: ("تصميم", "واجهة", "شعار", "هوية", "ألوان", "design"),
    Role.MARKETER: ("تسويق", "إعلان", "محتوى", "حملة", "سوشال", "marketing"),
    Role.DEVELOPER: ("كود", "برمجة", "تطوير", "باغ", "api", "موقع", "تطبيق", "website", "app"),
}

# تُضاف خطوة التنفيذ عند طلب منتج رقمي بعد التصميم، حتى إن كانت صياغة الطلب
# لم تستخدم كلمة «برمجة» صراحة.
NEEDS_DEV_HINTS = ("موقع", "تطبيق", "واجهة تفاعلية", "صفحة", "website", "app")

ROLE_LABELS = {
    Role.MANAGER: "المدير",
    Role.DEVELOPER: "المطور",
    Role.DESIGNER: "المصممة",
    Role.MARKETER: "المسوّق",
    Role.QA: "محللة الجودة",
}


def task_text(task: Task) -> str:
    return f"{task.title} {task.brief}".lower()


def matched_keywords(task: Task, hints: tuple[str, ...]) -> list[str]:
    text = task_text(task)
    return [hint for hint in hints if hint.lower() in text]


def specialist_matches(task: Task) -> dict[Role, list[str]]:
    """يرجع كل الاختصاصات التي تطابق الطلب، لا أول تطابق فقط."""
    return {role: matched_keywords(task, hints) for role, hints in ROUTING_HINTS.items()}


def selected_specialists(task: Task) -> list[tuple[Role, list[str], str]]:
    """ينشئ قائمة العاملين المطلوبين بترتيب حتمي مع مصدر كل خطوة."""
    matches = specialist_matches(task)
    chosen: list[tuple[Role, list[str], str]] = []

    # في المهام المشتركة يسبق إعداد الرسالة التسويقية التصميم البصري.
    if matches[Role.MARKETER]:
        chosen.append((Role.MARKETER, matches[Role.MARKETER], "keyword_rules"))
    if matches[Role.DESIGNER]:
        chosen.append((Role.DESIGNER, matches[Role.DESIGNER], "keyword_rules"))

    needs_dev = matched_keywords(task, NEEDS_DEV_HINTS)
    if matches[Role.DEVELOPER]:
        chosen.append((Role.DEVELOPER, matches[Role.DEVELOPER], "keyword_rules"))
    elif matches[Role.DESIGNER] and needs_dev:
        chosen.append((Role.DEVELOPER, needs_dev, "workflow"))

    if not chosen:
        chosen.append((Role.DEVELOPER, [], "default"))
    return chosen


def classify(task: Task) -> tuple[Role, list[str], str]:
    """يرجع أول دور في خطة التنفيذ والكلمات التي بررت اختياره ومصدر القرار."""
    role, matched, source = selected_specialists(task)[0]
    return role, matched, source


def _reason(role: Role, source: str, matched: list[str]) -> str:
    if source == "default":
        return "لا توجد كلمات اختصاص واضحة؛ أُسند الطلب افتراضيًا إلى المهندس"
    if source == "workflow":
        return "أُضيف التنفيذ التقني لأن نوع المنتج يحتاج بناءً بعد التصميم: " + "، ".join(matched)
    return "طابقت كلمات الطلب اختصاص " + ROLE_LABELS[role] + ": " + "، ".join(matched)


def build_plan(task: Task, primary: Role, source: str, matched: list[str] | None = None) -> list[Assignment]:
    """يبني خطوات الاختصاصات المطلوبة، ثم يضيف مراجعة الجودة في النهاية."""
    specialists = selected_specialists(task)
    # يحافظ على واجهة الدالة القديمة للمهام التي تُبنى خطتها يدويًا.
    if not specialists and primary != Role.QA:
        specialists = [(primary, matched or [], source)]

    title = task.title
    plan: list[Assignment] = []
    objectives = {
        Role.MARKETER: ("تحديد الجمهور والرسالة وصياغة الجانب التسويقي", "مسودة رسالة أو محتوى مرتبط بهدف الطلب"),
        Role.DESIGNER: ("تصميم الهوية والتخطيط والألوان بما يخدم الطلب", "مسودة تصميمية مع شرح قراراتها"),
        Role.DEVELOPER: ("تنفيذ الجانب التقني وتوثيق الافتراضات", "مسودة تقنية قابلة للمراجعة مع توثيق الافتراضات"),
    }
    for role, hits, origin in specialists:
        objective, deliverable = objectives[role]
        plan.append(Assignment(
            role=role,
            order=len(plan) + 1,
            objective=f"{objective} للمهمة «{title}»",
            deliverable=deliverable,
            reason=_reason(role, origin, hits),
            source=origin,
        ))

    plan.append(Assignment(
        role=Role.QA,
        order=len(plan) + 1,
        objective=f"مراجعة مخرجات الفريق مقابل المطلوب في «{title}»",
        deliverable="قرار قبول أو رفض مع السبب",
        reason="كل مهمة تمر بمراجعة الجودة قبل الإغلاق",
        source="workflow",
    ))
    return plan
