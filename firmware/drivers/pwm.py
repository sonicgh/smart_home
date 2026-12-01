from machine import Pin, PWM

from drivers.base import Device


class PwmOutput(Device):
    def __init__(self, config):
        super().__init__(config)
        self.min = config.get("min", 0)
        self.max = config.get("max", 1023)
        self.pwm = PWM(Pin(config["pin"]), freq=config.get("frequency", 1000))
        self._value = 0
        self.set(config.get("safe_default_value", self.min))

    def set(self, value):
        value = int(value)
        if value < self.min:
            value = self.min
        if value > self.max:
            value = self.max
        self._value = value
        self.pwm.duty(value)

    def apply(self, action, value=None):
        if action == "turn_on":
            self.set(self.max)
        elif action == "turn_off":
            self.set(self.min)
        elif action == "toggle":
            self.set(self.min if self._value else self.max)
        elif action == "set":
            self.set(value)
        else:
            raise ValueError("unsupported pwm action: {}".format(action))
        return self.state()

    def state(self):
        return {"value": self._value}
