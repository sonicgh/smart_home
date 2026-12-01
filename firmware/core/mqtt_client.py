import json
import time

from umqtt.simple import MQTTClient


class NodeMqttClient:
    def __init__(self, config, on_command):
        mqtt = config.get("mqtt", {})
        self.node_id = config["node_id"]
        self.base_topic = mqtt.get("base_topic", "esp-home").strip("/")
        self.state_topic = "{}/{}/state".format(self.base_topic, self.node_id)
        self.command_topic = "{}/{}/command".format(self.base_topic, self.node_id)
        self.availability_topic = "{}/{}/availability".format(self.base_topic, self.node_id)
        self.discovery_topic = "{}/{}/discovery".format(self.base_topic, self.node_id)
        self.on_command = on_command
        self.connected = False

        self.client = MQTTClient(
            client_id=self.node_id,
            server=mqtt["host"],
            port=mqtt.get("port", 1883),
            user=mqtt.get("user"),
            password=mqtt.get("password"),
            keepalive=60,
        )
        self.client.set_callback(self._on_message)

    def connect(self):
        try:
            self.client.set_last_will(self.availability_topic, b"offline", retain=True)
        except Exception:
            pass

        self.client.connect()
        self.client.subscribe(self.command_topic)
        self.publish_availability("online")
        self.connected = True

    def _on_message(self, topic, message):
        try:
            if isinstance(message, (bytes, bytearray)):
                message = message.decode()
            payload = json.loads(message)
        except Exception as exc:
            print("mqtt: invalid command:", exc)
            return
        self.on_command(payload)

    def check(self):
        try:
            self.client.check_msg()
        except OSError:
            self.connected = False
            raise

    def publish_state(self, state):
        self.client.publish(self.state_topic, json.dumps(state), retain=True)

    def publish_discovery(self, config):
        self.client.publish(self.discovery_topic, json.dumps(config), retain=True)

    def publish_availability(self, status):
        self.client.publish(self.availability_topic, status, retain=True)

    def disconnect(self):
        try:
            self.publish_availability("offline")
        except Exception:
            pass
        try:
            self.client.disconnect()
        except Exception:
            pass
        self.connected = False
