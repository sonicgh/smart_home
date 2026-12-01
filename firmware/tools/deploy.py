#!/usr/bin/env python3
"""Deploy the generic firmware and a generated node config over mpremote."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import yaml
except ImportError as exc:
    raise SystemExit(
        "PyYAML is required. Install it with: python3 -m pip install pyyaml"
    ) from exc

ROOT = Path(__file__).resolve().parents[2]
FIRMWARE = ROOT / "firmware"
CONFIG_DIR = ROOT / "config"
SECRETS_DIR = ROOT / "secrets" / "nodes"


def run_mpremote(port, *args, check=True):
    command = ["mpremote", "connect", port, *args]
    print("+", " ".join(command))
    return subprocess.run(command, check=check)


def build_config(node_id):
    path = CONFIG_DIR / "nodes" / f"{node_id}.yaml"
    if not path.exists():
        raise SystemExit(f"node config not found: {path}")

    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    secrets_path = SECRETS_DIR / f"{node_id}.json"
    if not secrets_path.exists():
        raise SystemExit(
            f"missing secrets file: {secrets_path}\n"
            "Run scripts/generate_mqtt_auth.py to create node credentials."
        )

    secrets = json.loads(secrets_path.read_text(encoding="utf-8"))
    return {
        "node_id": raw["node_id"],
        "name": raw["name"],
        "location": raw.get("location"),
        "wifi": secrets["wifi"],
        "mqtt": secrets["mqtt"],
        "devices": raw["devices"],
    }


def copy_directory(port, name):
    run_mpremote(port, "fs", "mkdir", f":{name}", check=False)
    for path in sorted((FIRMWARE / name).glob("*.py")):
        run_mpremote(port, "fs", "cp", str(path), f":{name}/{path.name}")


def deploy(port, config, reset=True):
    copy_directory(port, "core")
    copy_directory(port, "drivers")
    run_mpremote(port, "fs", "cp", str(FIRMWARE / "boot.py"), ":boot.py")
    run_mpremote(port, "fs", "cp", str(FIRMWARE / "main.py"), ":main.py")

    with tempfile.TemporaryDirectory() as temp_dir:
        config_path = Path(temp_dir) / "config.json"
        config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        run_mpremote(port, "fs", "cp", str(config_path), ":config.json")

    if reset:
        run_mpremote(port, "reset")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, help="Serial port, e.g. /dev/ttyUSB0")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--node", help="Node id from config/nodes/<node>.yaml")
    source.add_argument("--config", help="Path to a complete firmware config JSON")
    parser.add_argument("--no-reset", action="store_true", help="Do not reset the board")
    args = parser.parse_args()

    if shutil.which("mpremote") is None:
        raise SystemExit("mpremote is not installed. Install it with: pip install mpremote")

    if args.node:
        config = build_config(args.node)
    else:
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))

    deploy(args.port, config, reset=not args.no_reset)
    print(f"deployed node {config.get('node_id', 'unknown')} to {args.port}")


if __name__ == "__main__":
    sys.exit(main())
