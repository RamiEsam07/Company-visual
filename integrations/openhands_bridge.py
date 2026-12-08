"""اختياري: تشغيل مهام المطور عبر OpenHands SDK داخل Workspace محدد.

لا يُستورد هذا الملف من مسار ZEROONE الأساسي حتى يظل النظام يعمل بدون OpenHands.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def run_developer_task(task: Any, workspace: str | Path | None = None) -> str:
    """ينفذ مخرج المطور عبر OpenHands ويعيد النص النهائي.

    الاستدعاء صريح ومقصود؛ لا يسمح للمستخدم أو النموذج بتغيير Assignment.
    يفضل تشغيله داخل مجلد عمل منفصل أو Docker قبل استخدامه على ملفات حقيقية.
    """
    try:
        from openhands.sdk import Agent, Conversation, LLM, Tool
        from openhands.tools.file_editor import FileEditorTool
        from openhands.tools.task_tracker import TaskTrackerTool
        from openhands.tools.terminal import TerminalTool
    except ImportError as exc:
        raise RuntimeError(
            "OpenHands غير مثبت. ثبّت requirements-openhands.txt باستخدام Python 3.12+."
        ) from exc

    root = Path(workspace or os.getenv("ZEROONE_OPENHANDS_WORKSPACE", ".")).resolve()
    if not root.is_dir():
        raise ValueError(f"Workspace غير موجود: {root}")

    assignment = task.assignment_for(task.assigned_to) if task.assigned_to else None
    if assignment is None:
        raise ValueError("لا يوجد Assignment نشط للمهمة")

    model = os.getenv("OPENHANDS_MODEL") or os.getenv("LLM_MODEL")
    api_key = os.getenv("OPENHANDS_LLM_API_KEY") or os.getenv("LLM_API_KEY")
    if not model or not api_key:
        raise RuntimeError("حدد OPENHANDS_MODEL و OPENHANDS_LLM_API_KEY قبل التشغيل")
    if "api key" in model.lower() or "مفتاح" in model.lower():
        raise RuntimeError(
            "OPENHANDS_MODEL يجب أن يكون اسم نموذج مثل gemini/gemini-2.5-flash، "
            "وليس مفتاح API أو عبارة Gemini API Key. ضع المفتاح في OPENHANDS_LLM_API_KEY."
        )

    agent = Agent(
        llm=LLM(model=model, api_key=api_key, base_url=os.getenv("OPENHANDS_BASE_URL")),
        tools=[
            Tool(name=TerminalTool.name),
            Tool(name=FileEditorTool.name),
            Tool(name=TaskTrackerTool.name),
        ],
    )
    prompt = (
        f"ZEROONE developer assignment. Title: {task.title}\n"
        f"Brief: {task.brief}\n"
        f"Objective: {assignment.objective}\n"
        f"Required deliverable: {assignment.deliverable}\n"
        "Respect this assignment. Do not make final visual/design decisions. "
        "Work only inside the provided workspace and summarize changes when done."
    )
    conversation = Conversation(agent=agent, workspace=str(root))
    conversation.send_message(prompt)
    conversation.run()
    return "OpenHands conversation completed for ZEROONE developer assignment."
