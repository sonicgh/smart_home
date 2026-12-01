from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class DeviceType(StrEnum):
    switch = "switch"
    sensor = "sensor"
    pwm = "pwm"
    ir = "ir"
    rf = "rf"


class DeviceConfig(BaseModel):
    """A single controllable or readable device attached to a node."""

    model_config = ConfigDict(extra="allow")

    id: str = Field(min_length=1, pattern=r"^[a-z0-9_-]+$")
    type: DeviceType
    name: str = Field(min_length=1)

    pin: int | None = Field(default=None, ge=0)
    driver: str | None = None
    unit: str | None = None
    poll_interval: int = Field(default=30, ge=1)

    active_low: bool = False
    safe_default: Literal["on", "off"] = "off"
    frequency: int | None = Field(default=None, ge=1)
    min: float | None = None
    max: float | None = None
    pull: Literal["up", "down"] | None = None
    invert: bool = False
    commands: dict[str, str] | None = None

    @field_validator("safe_default", mode="before")
    @classmethod
    def normalize_safe_default(cls, value: Any) -> Any:
        if isinstance(value, bool):
            return "on" if value else "off"
        return value

    @model_validator(mode="after")
    def validate_device(self) -> Self:
        if self.type == DeviceType.sensor and not self.driver:
            raise ValueError("sensor devices require a driver")
        if self.type in (DeviceType.switch, DeviceType.pwm) and self.pin is None:
            raise ValueError(f"{self.type.value} devices require a pin")
        if self.type == DeviceType.pwm and self.frequency is None:
            self.frequency = 1000
        if (
            self.type == DeviceType.pwm
            and self.min is not None
            and self.max is not None
            and self.min >= self.max
        ):
            raise ValueError("pwm min must be less than max")
        return self


class NodeConfig(BaseModel):
    """A single ESP32 node and all devices attached to it."""

    model_config = ConfigDict(extra="allow")

    node_id: str = Field(min_length=1, pattern=r"^[a-z0-9_-]+$")
    name: str = Field(min_length=1)
    location: str | None = None
    devices: list[DeviceConfig] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_node(self) -> Self:
        ids = [device.id for device in self.devices]
        if len(ids) != len(set(ids)):
            raise ValueError("device ids must be unique within a node")

        pins = [device.pin for device in self.devices if device.pin is not None]
        if len(pins) != len(set(pins)):
            raise ValueError("pins must be unique within a node")
        return self

    def device(self, device_id: str) -> DeviceConfig | None:
        return next((device for device in self.devices if device.id == device_id), None)


class Command(BaseModel):
    action: Literal["turn_on", "turn_off", "toggle", "set"]
    value: Any = None
