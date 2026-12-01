import time

from machine import Pin

from drivers.base import Device


class SensorGPIO(Device):
    def __init__(self, config):
        super().__init__(config)
        kwargs = {}
        pull = config.get("pull")
        if pull == "up":
            kwargs["pull"] = Pin.PULL_UP
        elif pull == "down":
            kwargs["pull"] = Pin.PULL_DOWN

        self.pin = Pin(config["pin"], Pin.IN, **kwargs)
        self.invert = config.get("invert", False)
        self.poll_interval = config.get("poll_interval", 1)
        self._last = 0
        self._value = None

    def tick(self):
        now = time.time()
        if now - self._last < self.poll_interval:
            return None
        self._last = now

        value = bool(self.pin.value())
        if self.invert:
            value = not value

        if value == self._value:
            return None

        self._value = value
        return {"value": value}

    def state(self):
        return {"value": self._value}
