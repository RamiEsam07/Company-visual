"""إرسال تقارير ZEROONE عبر Meta WhatsApp Cloud API.

التفعيل اختياري عبر متغيرات البيئة، ولا تُحفظ الأسرار في ملفات المشروع.
"""
from __future__ import annotations

import asyncio
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class WhatsAppConfig:
    token: str
    phone_number_id: str
    recipient: str
    graph_version: str = "v26.0"
    template_name: str = ""
    template_language: str = "en_US"

    @classmethod
    def from_env(cls) -> "WhatsAppConfig | None":
        token = os.getenv("ZEROONE_WHATSAPP_TOKEN", "").strip()
        phone_number_id = os.getenv("ZEROONE_WHATSAPP_PHONE_NUMBER_ID", "").strip()
        recipient = os.getenv("ZEROONE_WHATSAPP_TO", "").strip()
        if not all((token, phone_number_id, recipient)):
            return None
        return cls(
            token, phone_number_id, recipient,
            os.getenv("ZEROONE_WHATSAPP_GRAPH_VERSION", "v26.0"),
            os.getenv("ZEROONE_WHATSAPP_TEMPLATE_NAME", "").strip(),
            os.getenv("ZEROONE_WHATSAPP_TEMPLATE_LANGUAGE", "en_US").strip(),
        )


def _chunks(text: str, limit: int = 3800) -> list[str]:
    return [text[i : i + limit] for i in range(0, len(text), limit)] or [""]


def _post(config: WhatsAppConfig, payload: dict[str, Any]) -> dict[str, Any]:
    url = f"https://graph.facebook.com/{config.graph_version}/{config.phone_number_id}/messages"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {config.token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"WhatsApp API HTTP {exc.code}: {detail[:500]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"WhatsApp API connection failed: {exc.reason}") from exc


def build_report(task: Any) -> str:
    status = getattr(task.status, "value", task.status)
    lines = [
        f"ZEROONE — تقرير المهمة: {task.title}",
        f"الحالة: {status}",
        f"المعرّف: {task.id}",
        f"المراجعات: {task.revision_count}",
    ]
    if task.artifacts:
        lines.append("المخرجات:")
        for role, artifact in task.artifacts.items():
            summary = artifact.get("summary", str(artifact)) if isinstance(artifact, dict) else str(artifact)
            lines.append(f"- {role}: {summary[:900]}")
    if task.history:
        lines.append(f"آخر حدث: {task.history[-1].message[:500]}")
    return "\n".join(lines)


async def send_report(task: Any) -> dict[str, Any] | None:
    """يرسل تقريراً نصياً عند توفر إعدادات Meta؛ يعيد None إذا كان غير مفعّل."""
    config = WhatsAppConfig.from_env()
    if config is None:
        return None
    results = []
    for body in _chunks(build_report(task)):
        if config.template_name:
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": config.recipient,
                "type": "template",
                "template": {
                    "name": config.template_name,
                    "language": {"code": config.template_language},
                    "components": [{"type": "body", "parameters": [{"type": "text", "text": body}]}],
                },
            }
        else:
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": config.recipient,
                "type": "text",
                "text": {"preview_url": False, "body": body},
            }
        results.append(await asyncio.to_thread(_post, config, payload))
    return {"messages": results, "chunks": len(results)}
