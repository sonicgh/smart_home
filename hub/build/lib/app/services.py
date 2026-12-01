from dataclasses import dataclass

from fastapi.templating import Jinja2Templates

from app.automations import AutomationEngine
from app.config import Settings
from app.history import HistoryStore
from app.mqtt_bridge import MqttBridge
from app.registry import Registry
from app.state import EventBus, StateCache


@dataclass
class Services:
    settings: Settings
    registry: Registry
    cache: StateCache
    bus: EventBus
    history: HistoryStore
    bridge: MqttBridge
    automations: AutomationEngine
    templates: Jinja2Templates
