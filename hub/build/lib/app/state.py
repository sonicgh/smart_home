import asyncio
import time
from dataclasses import dataclass
from typing import Any


@dataclass
class DeviceState:
    value: Any = None
    ts: float = 0.0


class StateCache:
    """In-memory state for every known node and device."""

    def __init__(self) -> None:
        self._states: dict[str, dict[str, DeviceState]] = {}
        self._availability: dict[str, bool] = {}

    def set_online(self, node_id: str, online: bool) -> None:
        self._availability[node_id] = online

    def online(self, node_id: str) -> bool:
        return self._availability.get(node_id, False)

    def update(self, node_id: str, values: dict[str, Any]) -> list[tuple[str, Any, float]]:
        now = time.time()
        node_states = self._states.setdefault(node_id, {})
        updated: list[tuple[str, Any, float]] = []

        for device_id, raw in values.items():
            if isinstance(raw, dict) and "value" in raw:
                value = raw.get("value")
                ts = float(raw.get("ts", now))
            else:
                value = raw
                ts = now
            node_states[device_id] = DeviceState(value=value, ts=ts)
            updated.append((device_id, value, ts))

        return updated

    def value(self, node_id: str, device_id: str) -> Any:
        state = self._states.get(node_id, {}).get(device_id)
        return state.value if state else None

    def ts(self, node_id: str, device_id: str) -> float:
        state = self._states.get(node_id, {}).get(device_id)
        return state.ts if state else 0.0

    def snapshot(self) -> dict[str, dict[str, dict[str, Any]]]:
        return {
            node_id: {
                device_id: {"value": state.value, "ts": state.ts}
                for device_id, state in devices.items()
            }
            for node_id, devices in self._states.items()
        }


class EventBus:
    """Fan-out queue used by the SSE endpoint."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()

    def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=20)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        self._subscribers.discard(queue)

    async def publish(self, event: dict[str, Any]) -> None:
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                queue.put_nowait(event)
