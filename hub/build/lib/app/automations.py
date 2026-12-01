import asyncio
import time
from pathlib import Path
from typing import Any, Literal, Protocol, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Condition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node: str
    device: str
    equals: Any = None
    above: float | None = None
    below: float | None = None
    is_true: bool | None = None

    @model_validator(mode="after")
    def require_a_test(self) -> Self:
        if (
            self.equals is None
            and self.above is None
            and self.below is None
            and self.is_true is None
        ):
            raise ValueError("condition requires equals, above, below, or is_true")
        return self


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["turn_on", "turn_off", "toggle", "set"]
    node: str
    device: str
    value: Any = None


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    name: str | None = None
    when: Condition
    then: list[Action] = Field(min_length=1)
    cooldown: int = Field(default=5, ge=0)


class CommandPublisher(Protocol):
    async def publish_command(self, node_id: str, payload: dict[str, Any]) -> None: ...


def load_rules(path: Path) -> list[Rule]:
    if not path.exists():
        return []

    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError(f"{path}: expected a list of automation rules")
    return [Rule.model_validate(item) for item in raw]


class AutomationEngine:
    """Evaluates simple state-triggered rules and dispatches commands."""

    def __init__(self, rules: list[Rule], publisher: CommandPublisher) -> None:
        self.rules = rules
        self.publisher = publisher
        self._last_run: dict[str, float] = {}
        self._lock = asyncio.Lock()

    async def on_state(self, node_id: str, device_id: str, value: Any) -> None:
        async with self._lock:
            now = time.monotonic()
            for rule in self.rules:
                if not self._matches(rule, node_id, device_id, value):
                    continue
                last_run = self._last_run.get(rule.id, 0.0)
                if now - last_run < rule.cooldown:
                    continue
                self._last_run[rule.id] = now
                for action in rule.then:
                    await self.publisher.publish_command(
                        action.node,
                        {
                            "device_id": action.device,
                            "action": action.action,
                            "value": action.value,
                        },
                    )

    @staticmethod
    def _matches(
        rule: Rule, node_id: str, device_id: str, value: Any
    ) -> bool:
        condition = rule.when
        if condition.node != node_id or condition.device != device_id:
            return False

        if condition.is_true is not None:
            return bool(value) == condition.is_true

        if condition.equals is not None:
            if isinstance(value, bool) or isinstance(condition.equals, bool):
                return bool(value) == bool(condition.equals)
            return value == condition.equals

        numeric = _as_number(value)
        if numeric is None:
            return False
        if condition.above is not None and not numeric > condition.above:
            return False
        if condition.below is not None and not numeric < condition.below:
            return False
        return True


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None
