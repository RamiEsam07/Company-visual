"""
core/event_bus.py — ناقل أحداث pub/sub داخل عملية واحدة.

لكل مشترك طابور محدود؛ عند بطء الاتصال تسقط أقدم رسالة كي لا تتضخم
الذاكرة بلا حد. تبقى الحالة الكاملة قابلة لإعادة القراءة عبر REST.
"""

from __future__ import annotations

import asyncio
from typing import Any


QUEUE_SIZE = 256


class EventBus:
    def __init__(self, queue_size: int = QUEUE_SIZE) -> None:
        self.queue_size = queue_size
        self._subscribers: list[asyncio.Queue] = []

    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=self.queue_size)
        self._subscribers.append(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        if queue in self._subscribers:
            self._subscribers.remove(queue)

    async def publish(self, event: dict[str, Any]) -> None:
        for queue in list(self._subscribers):
            if queue.full():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:  # قد يكون قارئ آخر أفرغها للتو
                    pass
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:  # حماية احتياطية في حالة التنافس
                pass


# نسخة واحدة مشتركة لكل التطبيق
bus = EventBus()
