import asyncio
import json
import logging
from typing import Any

import aiomqtt

from app.automations import AutomationEngine
from app.config import Settings
from app.history import HistoryStore
from app.state import EventBus, StateCache

logger = logging.getLogger(__name__)


class MqttBridge:
    """Connects the hub to Mosquitto and moves messages between broker and app."""

    def __init__(
        self,
        settings: Settings,
        cache: StateCache,
        history: HistoryStore,
        bus: EventBus,
    ) -> None:
        self.settings = settings
        self.cache = cache
        self.history = history
        self.bus = bus
        self.engine: AutomationEngine | None = None
        self._client: aiomqtt.Client | None = None

    async def run(self) -> None:
        while True:
            try:
                async with aiomqtt.Client(
                    hostname=self.settings.mqtt_host,
                    port=self.settings.mqtt_port,
                    username=self.settings.mqtt_user,
                    password=self.settings.mqtt_pass,
                ) as client:
                    self._client = client
                    base = self.settings.mqtt_base_topic.strip("/")
                    await client.subscribe(f"{base}/+/state")
                    await client.subscribe(f"{base}/+/availability")
                    await client.subscribe(f"{base}/+/discovery")
                    logger.info(
                        "connected to MQTT broker %s:%s",
                        self.settings.mqtt_host,
                        self.settings.mqtt_port,
                    )
                    async for message in client.messages:
                        await self._handle(message)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("MQTT connection failed: %s; retrying in 5s", exc)
                await asyncio.sleep(5)
            finally:
                self._client = None

    async def publish_command(self, node_id: str, payload: dict[str, Any]) -> None:
        if self._client is None:
            raise RuntimeError("MQTT broker is not connected")
        topic = f"{self.settings.mqtt_base_topic.strip('/')}/{node_id}/command"
        await self._client.publish(topic, payload=json.dumps(payload), qos=1)

    async def _handle(self, message: aiomqtt.Message) -> None:
        topic = str(message.topic)
        base_parts = self.settings.mqtt_base_topic.strip("/").split("/")
        parts = topic.split("/")
        if parts[: len(base_parts)] != base_parts:
            return

        rest = parts[len(base_parts) :]
        if len(rest) < 2:
            return
        node_id, kind = rest[0], rest[1]

        try:
            payload = json.loads(message.payload.decode())
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.warning("invalid JSON on %s", topic)
            return

        if kind == "availability":
            online = _as_online(payload)
            self.cache.set_online(node_id, online)
            await self.bus.publish(
                {"type": "availability", "node_id": node_id, "online": online}
            )
        elif kind == "state":
            if not isinstance(payload, dict):
                return
            values = payload.get("devices", payload)
            if not isinstance(values, dict):
                return
            updated = self.cache.update(node_id, values)
            for device_id, value, ts in updated:
                await self.history.record(node_id, device_id, value, ts)
                if self.engine is not None:
                    await self.engine.on_state(node_id, device_id, value)
            await self.bus.publish(
                {
                    "type": "state",
                    "node_id": node_id,
                    "updated": [device_id for device_id, _, _ in updated],
                }
            )
        elif kind == "discovery":
            logger.info("discovery message from node %s", node_id)


def _as_online(payload: Any) -> bool:
    if isinstance(payload, dict):
        return bool(payload.get("online", payload.get("value", False)))
    if isinstance(payload, str):
        return payload.strip().lower() == "online"
    return bool(payload)
