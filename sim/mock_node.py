#!/usr/bin/env python3
"""Publish a fake ESP32 node so the hub and dashboard can be tested without hardware."""

import argparse
import json
import random
import signal
import sys
import time
from typing import Any

import paho.mqtt.client as mqtt

NODE_DEVICES = {
    "living-room": [
        {"id": "ceiling_light", "type": "switch", "name": "Ceiling Light"},
        {"id": "temperature", "type": "sensor", "name": "Temperature", "unit": "°C"},
        {"id": "led_strip", "type": "pwm", "name": "LED Strip", "min": 0, "max": 1023},
    ],
    "garage": [
        {"id": "door_light", "type": "switch", "name": "Garage Light"},
        {"id": "motion", "type": "sensor", "name": "Motion"},
        {"id": "garage_door", "type": "rf", "name": "Garage Door"},
    ],
}


def initial_state(devices: list[dict[str, Any]]) -> dict[str, Any]:
    state: dict[str, Any] = {}
    for device in devices:
        if device["type"] == "switch":
            state[device["id"]] = {"value": "off"}
        elif device["type"] == "sensor" and device["id"] == "temperature":
            state[device["id"]] = {"value": 21.5}
        elif device["type"] == "sensor":
            state[device["id"]] = {"value": False}
        elif device["type"] == "pwm":
            state[device["id"]] = {"value": 0}
        else:
            state[device["id"]] = {"value": None}
    return state


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="living-room", choices=sorted(NODE_DEVICES))
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--username", default=None)
    parser.add_argument("--password", default=None)
    parser.add_argument("--base-topic", default="esp-home")
    parser.add_argument("--interval", type=float, default=5.0)
    args = parser.parse_args()

    node_id = args.node
    devices = NODE_DEVICES[node_id]
    state = initial_state(devices)
    base = args.base_topic.strip("/")
    state_topic = f"{base}/{node_id}/state"
    command_topic = f"{base}/{node_id}/command"
    availability_topic = f"{base}/{node_id}/availability"
    discovery_topic = f"{base}/{node_id}/discovery"

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"connection failed: {reason_code}", file=sys.stderr)
            return
        client.subscribe(command_topic)
        client.publish(availability_topic, "online", retain=True)
        client.publish(
            discovery_topic,
            json.dumps(
                {
                    "node_id": node_id,
                    "name": node_id.replace("-", " ").title(),
                    "devices": devices,
                }
            ),
            retain=True,
        )
        print(f"connected to {args.host}:{args.port} as {node_id}")

    def on_message(client, userdata, message):
        try:
            payload = json.loads(message.payload.decode())
        except (UnicodeDecodeError, json.JSONDecodeError):
            return

        device_id = payload.get("device_id")
        action = payload.get("action")
        value = payload.get("value")
        if device_id not in state:
            return

        if device_id == "temperature":
            return
        if device_id == "motion":
            state[device_id] = {"value": action == "turn_on" or value is True}
        elif device_id in ("ceiling_light", "door_light"):
            current = state[device_id]["value"]
            if action == "toggle":
                state[device_id] = {"value": "off" if current == "on" else "on"}
            elif action == "turn_on":
                state[device_id] = {"value": "on"}
            elif action == "turn_off":
                state[device_id] = {"value": "off"}
            elif action == "set":
                state[device_id] = {"value": "on" if value else "off"}
        elif device_id == "led_strip":
            if action == "turn_on":
                state[device_id] = {"value": 1023}
            elif action == "turn_off":
                state[device_id] = {"value": 0}
            elif action == "toggle":
                state[device_id] = {"value": 0 if state[device_id]["value"] else 1023}
            elif action == "set":
                state[device_id] = {"value": int(value)}
        elif device_id == "garage_door":
            state[device_id] = {"value": value}

        client.publish(state_topic, json.dumps(state), retain=True)

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"sim-{node_id}",
        protocol=mqtt.MQTTv311,
    )
    if args.username:
        client.username_pw_set(args.username, args.password)
    client.will_set(availability_topic, "offline", retain=True)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(args.host, args.port, keepalive=60)
    client.loop_start()

    running = True

    def stop(signum, frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    try:
        while running:
            if "temperature" in state:
                temperature = state["temperature"]["value"]
                state["temperature"] = {
                    "value": round(temperature + random.uniform(-0.4, 0.4), 1)
                }
            if "motion" in state and random.random() < 0.15:
                state["motion"] = {"value": not state["motion"]["value"]}
            client.publish(state_topic, json.dumps(state), retain=True)
            time.sleep(args.interval)
    finally:
        client.publish(availability_topic, "offline", retain=True)
        time.sleep(0.2)
        client.loop_stop()
        client.disconnect()

    return 0


if __name__ == "__main__":
    sys.exit(main())
