import time

from core.config import load_config
from core.mqtt_client import NodeMqttClient
from core.wifi import connect
from drivers.ir_rf import IrRfDevice
from drivers.pwm import PwmOutput
from drivers.relay import Relay
from drivers.sensor_dht import SensorDHT
from drivers.sensor_gpio import SensorGPIO

SENSOR_DRIVERS = {
    "dht22": SensorDHT,
    "dht11": SensorDHT,
    "gpio": SensorGPIO,
}


def build_device(config):
    device_type = config["type"]
    if device_type == "switch":
        return Relay(config)
    if device_type == "sensor":
        return SENSOR_DRIVERS[config["driver"]](config)
    if device_type == "pwm":
        return PwmOutput(config)
    if device_type in ("ir", "rf"):
        return IrRfDevice(config)
    raise ValueError("unknown device type: {}".format(device_type))


def public_config(config):
    return {
        "node_id": config["node_id"],
        "name": config.get("name"),
        "location": config.get("location"),
        "devices": config.get("devices", []),
    }


def main():
    config = load_config()
    connect(config)
    devices = {item["id"]: build_device(item) for item in config["devices"]}
    state = {device_id: device.state() for device_id, device in devices.items()}

    def on_command(payload):
        device_id = payload.get("device_id")
        device = devices.get(device_id)
        if device is None:
            print("command: unknown device", device_id)
            return
        try:
            result = device.apply(payload.get("action"), payload.get("value"))
        except Exception as exc:
            print("command failed:", exc)
            return
        if result is not None:
            state[device_id] = result
            mqtt.publish_state(state)

    mqtt = NodeMqttClient(config, on_command)
    mqtt.connect()
    mqtt.publish_discovery(public_config(config))
    mqtt.publish_state(state)

    last_publish = time.time()
    while True:
        try:
            mqtt.check()
            changed = False
            for device_id, device in devices.items():
                result = device.tick()
                if result is not None:
                    state[device_id] = result
                    changed = True
            if changed or time.time() - last_publish >= 30:
                mqtt.publish_state(state)
                last_publish = time.time()
            time.sleep_ms(100)
        except OSError as exc:
            print("mqtt: connection lost:", exc)
            mqtt.connected = False
            time.sleep(5)
            try:
                mqtt.connect()
                mqtt.publish_discovery(public_config(config))
                mqtt.publish_state(state)
            except Exception as reconnect_error:
                print("mqtt: reconnect failed:", reconnect_error)
                time.sleep(5)
        except KeyboardInterrupt:
            break
        except Exception as exc:
            print("main loop error:", exc)
            time.sleep(1)

    mqtt.disconnect()


main()
