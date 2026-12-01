#!/usr/bin/env python3
"""Create per-node MQTT credentials, ACLs, and deployment secrets."""

import json
import os
import secrets
import shutil
import subprocess
from pathlib import Path

try:
    import yaml
except ImportError as exc:
    raise SystemExit(
        "PyYAML is required. Install it with: python3 -m pip install pyyaml"
    ) from exc

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config" / "nodes"
MOSQUITTO_DIR = ROOT / "mosquitto"
SECRETS_DIR = ROOT / "secrets"
NODE_SECRETS_DIR = SECRETS_DIR / "nodes"
ENV_PATH = ROOT / ".env"
ENV_EXAMPLE = ROOT / ".env.example"


def node_ids() -> list[str]:
    ids: list[str] = []
    for path in sorted(CONFIG_DIR.glob("*.yaml")) + sorted(CONFIG_DIR.glob("*.yml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and raw.get("node_id"):
            ids.append(str(raw["node_id"]))
    return ids


def ensure_env() -> None:
    if not ENV_PATH.exists() and ENV_EXAMPLE.exists():
        shutil.copyfile(ENV_EXAMPLE, ENV_PATH)


def set_env_value(key: str, value: str) -> None:
    ensure_env()
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines()
    updated = False
    for index, line in enumerate(lines):
        if line.startswith(f"{key}="):
            lines[index] = f"{key}={value}"
            updated = True
            break
    if not updated:
        lines.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_passwd(users: list[tuple[str, str]]) -> None:
    passwd_path = MOSQUITTO_DIR / "passwd"
    tool = shutil.which("mosquitto_passwd")
    if tool is None:
        commands = [
            f"mosquitto_passwd -b -c mosquitto/passwd {user} {password}"
            for user, password in users
        ]
        (MOSQUITTO_DIR / "passwd.commands").write_text(
            "\n".join(commands) + "\n", encoding="utf-8"
        )
        print("warning: mosquitto_passwd not found")
        print("run the generated commands in mosquitto/passwd.commands")
        return

    for index, (user, password) in enumerate(users):
        command = [tool, "-b"]
        if index == 0:
            command.append("-c")
        command.extend([str(passwd_path), user, password])
        subprocess.run(command, check=True)


def write_acl(ids: list[str]) -> None:
    lines = [
        "user hub",
        "topic readwrite esp-home/#",
        "topic read $SYS/#",
        "",
    ]
    for node_id in ids:
        lines.extend(
            [
                f"user node-{node_id}",
                f"topic readwrite esp-home/{node_id}/#",
                "",
            ]
        )
    (MOSQUITTO_DIR / "acl").write_text("\n".join(lines), encoding="utf-8")


def write_node_secrets(ids: list[str], passwords: dict[str, str], host: str) -> None:
    NODE_SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    for node_id in ids:
        path = NODE_SECRETS_DIR / f"{node_id}.json"
        existing: dict[str, object] = {}
        if path.exists():
            existing = json.loads(path.read_text(encoding="utf-8"))
        wifi = existing.get(
            "wifi", {"ssid": "CHANGE_ME", "password": "CHANGE_ME"}
        )
        payload = {
            "wifi": wifi,
            "mqtt": {
                "host": host,
                "port": 1883,
                "user": f"node-{node_id}",
                "password": passwords[f"node-{node_id}"],
                "base_topic": "esp-home",
            },
        }
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    MOSQUITTO_DIR.mkdir(parents=True, exist_ok=True)
    ids = node_ids()
    if not ids:
        raise SystemExit("no node configs found under config/nodes")

    hub_password = os.environ.get("MQTT_HUB_PASSWORD") or secrets.token_urlsafe(24)
    passwords = {"hub": hub_password}
    for node_id in ids:
        passwords[f"node-{node_id}"] = secrets.token_urlsafe(24)

    write_passwd(list(passwords.items()))
    write_acl(ids)
    write_node_secrets(ids, passwords, os.environ.get("MQTT_HOST", "192.168.1.10"))

    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    (SECRETS_DIR / "hub.json").write_text(
        json.dumps({"user": "hub", "password": hub_password}, indent=2) + "\n",
        encoding="utf-8",
    )
    set_env_value("MQTT_HUB_USER", "hub")
    set_env_value("MQTT_HUB_PASSWORD", hub_password)

    print(f"created credentials for hub and {len(ids)} node(s)")
    print("edit secrets/nodes/*.json with your Wi-Fi and broker host")
    print("then deploy with: python firmware/tools/deploy.py --port /dev/ttyUSB0 --node <id>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
