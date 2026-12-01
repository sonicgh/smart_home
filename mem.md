# Session Memory

Date: 2026-11-30

## User goal

Build a fresh home automation system using ESP32 modules programmed in
MicroPython. The system must:

- Control devices and check their state from a UI
- Be scalable and easy to configure
- Use MicroPython on the ESP32
- Start over; do not reuse the existing repository contents

## Decisions made

- Architecture: central hub plus multiple ESP32 nodes over MQTT
- Devices: mix of relays, sensors, PWM outputs, and IR/RF
- UI: browser-based dashboard installable as a PWA
- Configuration: YAML files as the source of truth, validated by the hub, with a
  web config viewer
- Hub host: always-on PC/Mac/NAS via Docker Compose
- Voltage: support both mains AC and low-voltage DC, with explicit safety docs
- Remote access: Tailscale, not public port forwarding
- Hardware: user already has ESP32 boards; docs include optional module list
- Hub stack: all-Python FastAPI + Jinja2 + HTMX + Alpine.js
- Delivery: full scaffold first
- V1 features: control, state, history, and basic automations

## What was built

### Planning and docs

- `plan.md` — full architecture, configuration model, MQTT contract, security,
  phases, and status
- `README.md` — project overview and quick start
- `docs/setup.md` — dev/secure startup, firmware deployment, Tailscale, local dev
- `docs/hardware.md` — ESP32 pin notes, relay/sensor/power guidance
- `docs/adding-devices.md` — adding devices, drivers, device types, automations
- `docs/safety.md` — mains and network safety rules
- `mem.md` — this session summary

### Hub (`hub/`)

- FastAPI application with Jinja2 templates and SSE live updates
- YAML node registry with Pydantic validation
- MQTT bridge using `aiomqtt`
- In-memory state cache and availability tracking
- SQLite history via SQLAlchemy async + aiosqlite
- Simple state-triggered automation engine with cooldowns
- REST endpoints for health, nodes, state, history, and commands
- Dashboard, node detail pages with Chart.js history, automations page, and
  generated config page
- PWA manifest, service worker, and locally vendored HTMX/SSE/Alpine/Chart.js
- Dockerfile and pyproject configuration

### Firmware (`firmware/`)

- Generic MicroPython firmware driven by `config.json`
- Wi-Fi connection helper with optional static IP
- MQTT client with availability, retained state, discovery, commands, and LWT
- Drivers: relay, DHT22/DHT11, GPIO sensor, PWM, IR/RF stub
- `firmware/tools/deploy.py` to deploy firmware and generated node config over
  `mpremote`
- Example firmware config

### Configuration and tooling

- `config/nodes/living-room.yaml`
- `config/nodes/garage.yaml`
- `config/automations.yaml`
- `config/schema/node.schema.json` (generated from Pydantic)
- `scripts/bootstrap.sh`
- `scripts/generate_mqtt_auth.py` for per-node MQTT users, ACLs, and secrets
- `sim/mock_node.py` to simulate nodes without hardware
- `.github/workflows/ci.yml`

### Infrastructure

- `docker-compose.yml` for development mode
- `docker-compose.secure.yml` for authenticated MQTT
- `mosquitto/mosquitto.conf` and `mosquitto/mosquitto.secure.conf`
- `.env.example` and `.gitignore`

## Verification performed

- `ruff check .` passed
- `mypy app` passed
- `pytest` passed: 26 tests
- `python -m compileall` passed for hub, scripts, sim, and firmware
- Local HTTP smoke test returned 200 for `/`, `/config`, `/automations`,
  `/nodes/living-room`, `/api/health`, and `/api/nodes`
- Both Compose configurations validated with `docker compose config`
- Python wheel built successfully and included templates, static assets, and
  vendored JavaScript

## Known limitations / notes

- Docker image build was not executed because the Docker daemon was not running
- MQTT end-to-end test with a real broker was not run; the bridge has unit tests
  and the mock node is ready for manual testing
- MQTT development mode is anonymous and intended for a trusted LAN only
- Firmware IR/RF driver is a stub; `_send()` must be wired to hardware
- OTA updates, UI-based config editing, and advanced automations are future work
- No git commit was made

## How to run

Development mode:

```bash
cp .env.example .env
docker compose up --build -d
python sim/mock_node.py --node living-room
```

Secure mode:

```bash
./scripts/bootstrap.sh
docker compose -f docker-compose.yml -f docker-compose.secure.yml up --build -d
```

Deploy firmware:

```bash
pip install mpremote pyyaml
python firmware/tools/deploy.py --port /dev/ttyUSB0 --node living-room
```

## Suggested next steps

1. Start Docker and run the full stack with the mock node.
2. Wire one ESP32 relay and one sensor, then deploy `living-room`.
3. Review mains wiring and enclosure safety before connecting real AC loads.
4. Add a real IR/RF transmitter implementation.
5. Add UI-based config editing and OTA updates.
6. Add integration tests against a real or embedded MQTT broker.
