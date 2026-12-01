from drivers.base import Device


class IrRfDevice(Device):
    def __init__(self, config):
        super().__init__(config)
        self.commands = config.get("commands", {})
        self._value = None

    def _send(self, code):
        raise NotImplementedError("wire up the IR/RF transmitter for this node")

    def apply(self, action, value=None):
        if action != "set":
            raise ValueError("IR/RF devices only support the set action")
        code = self.commands.get(value)
        if code is None:
            raise ValueError("unknown IR/RF command: {}".format(value))
        self._send(code)
        self._value = value
        return self.state()

    def state(self):
        return {"value": self._value}
