import pytest

from core.event_bus import EventBus


@pytest.mark.asyncio
async def test_slow_subscriber_queue_is_bounded_and_keeps_newest_event():
    bus = EventBus(queue_size=1)
    queue = bus.subscribe()
    await bus.publish({"id": 1})
    await bus.publish({"id": 2})
    assert queue.qsize() == 1
    assert await queue.get() == {"id": 2}
    bus.unsubscribe(queue)
    assert not bus._subscribers
