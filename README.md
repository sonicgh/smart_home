# ESP Home

A scalable, local-first home automation system built with ESP32 nodes running
MicroPython and a central Python hub.

- ESP32 nodes own relays, sensors, PWM outputs, and IR/RF devices.
- Nodes talk MQTT to a hub running Mosquitto + FastAPI.
- The hub validates YAML configuration, stores history in SQLite, runs simple
  automations, and serves a responsive HTMX/Alpine PWA dashboard.
- Add a node by writing one YAML file and flashing the same generic firmware.
- Remote access is designed for Tailscale, not public port forwarding.

## Quick start

```bash
cp .env.example .env
docker compose up --build -d
```

Open <http://localhost:8000>.

To test without hardware:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r sim/requirements.txt
python sim/mock_node.py --node living-room
```

For secure MQTT credentials, firmware deployment, and Tailscale setup, see
[docs/setup.md](docs/setup.md).

## Layout

| Path | Purpose |
| --- | --- |
| `config/nodes/` | YAML node and device definitions |
| `config/automations.yaml` | State-triggered automation rules |
| `hub/` | FastAPI hub, dashboard, history, MQTT bridge |
| `firmware/` | Generic MicroPython firmware and drivers |
| `sim/` | Mock node for development |
| `scripts/` | Bootstrap and MQTT credential generation |
| `docs/` | Setup, hardware, device, and safety guides |
| `plan.md` | Full architecture and phased plan |

## Development checks

```bash
cd hub
pip install -e ".[dev]"
ruff check .
mypy app
pytest
```

## Safety

This system can switch mains AC voltage. Read [docs/safety.md](docs/safety.md)
before connecting any mains load. Use certified relay modules, enclosures,
fusing, earthing, and local electrical code.
