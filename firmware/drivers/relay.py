from machine import Pin

from drivers.base import Device


class Relay(Device):
    def __init__(self, config):
        super().__init__(config)
        self.active_low = config.get("active_low", False)
        self._on = config.get("safe_default", "off") == "on"
        self.pin = Pin(config["pin"], Pin.OUT)
        self._write(self._on)

    def _write(self, on):
        level = not on if self.active_low else on
        self.pin.value(1 if level else 0)

    def set(self, on):
        self._on = bool(on)
        self._write(self._on)

    def apply(self, action, value=None):
        if action == "turn_on":
            self.set(True)
        elif action == "turn_off":
            self.set(False)
        elif action == "toggle":
            self.set(not self._on)
        elif action == "set":
            if isinstance(value, str):
                self.set(value.lower() in ("on", "true", "1"))
            else:
                self.set(bool(value))
        else:
            raise ValueError("unsupported relay action: {}".format(action))
        return self.state()

    def state(self):
        return {"value": "on" if self._on else "off"}
