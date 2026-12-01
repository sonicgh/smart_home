from typing import Any

import pytest

from app.automations import Action, AutomationEngine, Condition, Rule


class FakePublisher:
    def __init__(self) -> None:
        self.commands: list[tuple[str, dict[str, Any]]] = []

    async def publish_command(self, node_id: str, payload: dict[str, Any]) -> None:
        self.commands.append((node_id, payload))


def make_engine(condition: Condition, cooldown: int = 0) -> tuple[AutomationEngine, FakePublisher]:
    publisher = FakePublisher()
    rule = Rule(
        id="test-rule",
        when=condition,
        then=[Action(action="turn_on", node="garage", device="light")],
        cooldown=cooldown,
    )
    return AutomationEngine([rule], publisher), publisher


@pytest.mark.asyncio
async def test_boolean_condition_triggers_action() -> None:
    engine, publisher = make_engine(Condition(node="garage", device="motion", equals=True))
    await engine.on_state("garage", "motion", True)

    assert publisher.commands == [
        ("garage", {"device_id": "light", "action": "turn_on", "value": None})
    ]


@pytest.mark.asyncio
async def test_condition_ignores_other_devices() -> None:
    engine, publisher = make_engine(Condition(node="garage", device="motion", equals=True))
    await engine.on_state("garage", "door", True)

    assert publisher.commands == []


@pytest.mark.asyncio
async def test_cooldown_blocks_repeated_actions() -> None:
    engine, publisher = make_engine(
        Condition(node="garage", device="motion", equals=True), cooldown=60
    )
    await engine.on_state("garage", "motion", True)
    await engine.on_state("garage", "motion", True)

    assert len(publisher.commands) == 1


@pytest.mark.asyncio
async def test_numeric_thresholds() -> None:
    engine, publisher = make_engine(Condition(node="living-room", device="temp", above=25))
    await engine.on_state("living-room", "temp", 26.0)
    await engine.on_state("living-room", "temp", 20.0)

    assert len(publisher.commands) == 1
