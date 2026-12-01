import pytest
from pydantic import ValidationError

from app.models import NodeConfig


def valid_node() -> dict:
    return {
        "node_id": "test-node",
        "name": "Test Node",
        "devices": [
            {"id": "light", "type": "switch", "name": "Light", "pin": 26},
            {"id": "temperature", "type": "sensor", "name": "Temp", "driver": "dht22", "pin": 27},
            {"id": "strip", "type": "pwm", "name": "Strip", "pin": 25},
        ],
    }


def test_pwm_defaults_to_1000_hz() -> None:
    node = NodeConfig.model_validate(valid_node())
    assert node.devices[2].frequency == 1000


def test_duplicate_device_ids_are_rejected() -> None:
    data = valid_node()
    data["devices"][1]["id"] = "light"
    with pytest.raises(ValidationError, match="device ids must be unique"):
        NodeConfig.model_validate(data)


def test_duplicate_pins_are_rejected() -> None:
    data = valid_node()
    data["devices"][1]["pin"] = 26
    with pytest.raises(ValidationError, match="pins must be unique"):
        NodeConfig.model_validate(data)


def test_sensor_requires_driver() -> None:
    data = valid_node()
    del data["devices"][1]["driver"]
    with pytest.raises(ValidationError, match="sensor devices require a driver"):
        NodeConfig.model_validate(data)


def test_switch_requires_pin() -> None:
    data = valid_node()
    del data["devices"][0]["pin"]
    with pytest.raises(ValidationError, match="switch devices require a pin"):
        NodeConfig.model_validate(data)


def test_safe_default_accepts_yaml_booleans() -> None:
    data = valid_node()
    data["devices"][0]["safe_default"] = False
    node = NodeConfig.model_validate(data)
    assert node.devices[0].safe_default == "off"


def test_pwm_range_must_be_increasing() -> None:
    data = valid_node()
    data["devices"][2]["min"] = 1023
    data["devices"][2]["max"] = 0
    with pytest.raises(ValidationError, match="pwm min must be less than max"):
        NodeConfig.model_validate(data)
