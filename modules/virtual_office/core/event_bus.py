"""Compatibility export for the process-wide event bus."""

# During migration both import paths must resolve to the same singleton.
from core.event_bus import EventBus, bus

__all__ = ["EventBus", "bus"]
