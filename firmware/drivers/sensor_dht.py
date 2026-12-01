import time

import dht
from machine import Pin

from drivers.base import Device


class SensorDHT(Device):
    def __init__(self, config):
        super().__init__(config)
        if config.get("driver") == "dht11":
            self.sensor = dht.DHT11(Pin(config["pin"]))
        else:
            self.sensor = dht.DHT22(Pin(config["pin"]))
        self.metric = config.get("metric", "temperature")
        self.poll_interval = config.get("poll_interval", 30)
        self._last = 0
        self._value = None

    def tick(self):
        now = time.time()
        if now - self._last < self.poll_interval:
            return None
        self._last = now

        try:
            self.sensor.measure()
            if self.metric == "humidity":
                value = self.sensor.humidity()
            else:
                value = self.sensor.temperature()
        except OSError as exc:
            print("dht: read failed:", exc)
            return None

        self._value = value
        return {"value": value}

    def state(self):
        return {"value": self._value}
