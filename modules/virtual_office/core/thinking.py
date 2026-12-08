"""
core/thinking.py — طبقة التفكير المشتركة بين الوكلاء.

لا يصطنع هذا الملف إجابات عند غياب المزود؛ يرفع خطأ واضحًا كي يعلن
الوكيل عن استخدام المسار الاحتياطي. استدعاء SDK المتزامن يعمل داخل thread
حتى لا يحجب FastAPI أو بث WebSocket أثناء انتظار النموذج.
"""

from __future__ import annotations

import asyncio
import os
from functools import partial

_client = None
_client_init_error: str | None = None


def _get_client():
    """يبني عميل Anthropic مرة واحدة ويحفظ أي خطأ إعداد بوضوح."""
    global _client, _client_init_error
    if _client is not None or _client_init_error is not None:
        return _client

    if not os.environ.get("ANTHROPIC_API_KEY"):
        _client_init_error = "ANTHROPIC_API_KEY غير معرّف كمتغير بيئة"
        return None

    try:
        import anthropic
        _client = anthropic.Anthropic()
    except Exception as exc:  # pragma: no cover - يعتمد على إعداد المستخدم
        _client_init_error = f"فشل تهيئة مكتبة anthropic: {exc}"
        return None

    return _client


class ThinkingUnavailable(RuntimeError):
    """يُرفع عندما يتعذر استدعاء نموذج لغوي فعلي."""


def _request_completion(client, *, model: str, persona: str, task_context: str) -> str:
    response = client.messages.create(
        model=model,
        max_tokens=800,
        system=persona,
        messages=[{"role": "user", "content": task_context}],
    )
    text_parts = [block.text for block in response.content if getattr(block, "type", None) == "text"]
    return "\n".join(text_parts).strip()


async def think(persona: str, task_context: str, model: str | None = None) -> str:
    """
    يستدعي Claude بشخصية الوكيل وسياق المهمة، ويعيد النص الخام.

    يمكن ضبط اسم النموذج عبر وسيط model أو متغير ANTHROPIC_MODEL.
    يرفع ThinkingUnavailable برسالة صريحة عند غياب المفتاح أو فشل الاتصال.
    """
    client = _get_client()
    if client is None:
        raise ThinkingUnavailable(_client_init_error or "العميل غير مهيأ لسبب غير معروف")

    selected_model = model or os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")
    try:
        result = await asyncio.to_thread(
            partial(
                _request_completion,
                client,
                model=selected_model,
                persona=persona,
                task_context=task_context,
            )
        )
    except Exception as exc:
        raise ThinkingUnavailable(f"فشل استدعاء Claude API: {exc}") from exc

    if not result:
        raise ThinkingUnavailable("أعاد المزود ردًا فارغًا")
    return result
