from pathlib import Path
from typing import Any, cast

import pytest

from app.config import Settings
from app.history import HistoryStore
from app.mqtt_bridge import MqttBridge
from app.state import EventBus, StateCache


class FakeMessage:
    def __init__(self, topic: str, payload: bytes) -> None:
        self.topic = topic
        self.payload = payload


@pytest.mark.asyncio
async def test_state_message_updates_cache_and_history(tmp_path: Path) -> None:
    settings = Settings(mqtt_enabled=False, mqtt_base_topic="esp-home")
    cache = StateCache()
    history = HistoryStore(f"sqlite+aiosqlite:///{tmp_path / 'mqtt.db'}")
    await history.init()
    bridge = MqttBridge(settings, cache, history, EventBus())

    try:
        payload = b'{"light": {"value": "on"}, "temperature": {"value": 21.5}}'
        await bridge._handle(
            cast(Any, FakeMessage("esp-home/living-room/state", payload))
        )

        assert cache.value("living-room", "light") == "on"
        assert cache.value("living-room", "temperature") == 21.5

        rows = await history.query("living-room", "temperature", hours=1)
        assert [row["value"] for row in rows] == [21.5]
    finally:
        await history.close()


@pytest.mark.asyncio
async def test_availability_message_updates_cache(tmp_path: Path) -> None:
    settings = Settings(mqtt_enabled=False, mqtt_base_topic="esp-home")
    cache = StateCache()
    history = HistoryStore(f"sqlite+aiosqlite:///{tmp_path / 'mqtt.db'}")
    await history.init()
    bridge = MqttBridge(settings, cache, history, EventBus())

    try:
        await bridge._handle(
            cast(Any, FakeMessage("esp-home/garage/availability", b'"online"'))
        )
        assert cache.online("garage") is True

        await bridge._handle(
            cast(Any, FakeMessage("esp-home/garage/availability", b'"offline"'))
        )
        assert cache.online("garage") is False
    finally:
        await history.close()


@pytest.mark.asyncio
async def test_publish_command_without_connection_fails(tmp_path: Path) -> None:
    settings = Settings(mqtt_enabled=False, mqtt_base_topic="esp-home")
    history = HistoryStore(f"sqlite+aiosqlite:///{tmp_path / 'mqtt.db'}")
    await history.init()
    bridge = MqttBridge(settings, StateCache(), history, EventBus())

    try:
        with pytest.raises(RuntimeError, match="not connected"):
            await bridge.publish_command("living-room", {"device_id": "light"})
    finally:
        await history.close()
