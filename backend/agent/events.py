"""
Per-run event emitter registry.

LangGraph nodes call emit(run_id, event_dict). main.py registers a callable
that pushes onto the SSE asyncio.Queue via run_coroutine_threadsafe — so events
fan out to the browser *as nodes execute*, not in a single burst at the end.

If no emitter is registered for a run_id (e.g. invoked from a test or CLI),
emit() is a no-op.
"""
import time
from typing import Callable, Any

_emitters: dict[str, Callable[[dict], Any]] = {}


def register(run_id: str, fn: Callable[[dict], Any]) -> None:
    _emitters[run_id] = fn


def unregister(run_id: str) -> None:
    _emitters.pop(run_id, None)


def emit(run_id: str, event: dict) -> None:
    """Fire-and-forget. Stamps a monotonic ts_ms for client-side timing."""
    event.setdefault("ts_ms", int(time.time() * 1000))
    fn = _emitters.get(run_id)
    if fn:
        try:
            fn(event)
        except Exception:
            # Never let a broken consumer crash a node.
            pass
