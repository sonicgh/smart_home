# ESP32 + MicroPython Home Automation — Plan

## Goal

Build a scalable, easy-to-configure home automation system using ESP32 modules
programmed in MicroPython, controlled from a browser/PWA dashboard.

The system is intentionally split into independent ESP32 nodes and a central hub:

- ESP32 nodes own the hardware: relays, sensors, PWM outputs, IR/RF.
- A central hub owns configuration, state history, automations, and the UI.
- Nodes communicate with the hub over MQTT.
- The hub runs anywhere Docker runs (PC, Mac, NAS, Raspberry Pi).
- Remote access is provided by Tailscale, not by exposing services publicly.

## Architecture

```text
ESP32 nodes (MicroPython)
  relay / sensor / PWM / IR-RF drivers
        |
        |  MQTT: retained state, last-will, commands, discovery
        v
Mosquitto broker  <-->  FastAPI hub
                        |- config registry + validation
                        |- state cache + SQLite history
                        |- automations engine
                        `- HTMX/Alpine PWA dashboard

Remote access: Tailscale (hub and user devices join the same tailnet)
```

### Scalability model

- Add a node by writing one YAML file, flashing the same generic firmware, and
  deploying that node's generated `config.json`.
- Add a device type by adding one firmware driver, one capability definition, and
  one dashboard renderer.
- Nodes are stateless with respect to the hub: they can reboot independently.
- MQTT retained state lets the dashboard recover after a hub restart.

## Chosen stack

| Layer | Choice |
| --- | --- |
| Firmware | MicroPython 1.23+, `machine`, `umqtt`, JSON config |
| Broker | Eclipse Mosquitto 2.x |
| Hub | FastAPI, Jinja2, HTMX, Alpine.js, Pydantic v2 |
| Storage | SQLite via SQLAlchemy async + aiosqlite |
| Automations | Async rule engine in the hub |
| Deployment | Docker Compose |
| Remote access | Tailscale |
| Tests / quality | pytest, ruff, mypy, GitHub Actions |

## Repository layout

```text
.
├── plan.md
├── README.md
├── docker-compose.yml
├── docker-compose.secure.yml
├── .env.example
├── .gitignore
├── config/
│   ├── nodes/
│   │   ├── living-room.yaml
│   │   └── garage.yaml
│   ├── automations.yaml
│   └── schema/
├── hub/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── models.py
│   │   ├── registry.py
│   │   ├── state.py
│   │   ├── history.py
│   │   ├── mqtt_bridge.py
│   │   ├── automations.py
│   │   ├── api/routes.py
│   │   ├── templates/
│   │   └── static/
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile
├── firmware/
│   ├── boot.py
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── wifi.py
│   │   └── mqtt_client.py
│   ├── drivers/
│   │   ├── base.py
│   │   ├── relay.py
│   │   ├── sensor_dht.py
│   │   ├── sensor_gpio.py
│   │   ├── pwm.py
│   │   └── ir_rf.py
│   ├── config.example.json
│   └── tools/deploy.py
├── sim/
│   └── mock_node.py
├── scripts/
│   ├── bootstrap.sh
│   └── generate_mqtt_auth.py
├── mosquitto/
│   ├── mosquitto.conf
│   └── mosquitto.secure.conf
├── docs/
│   ├── setup.md
│   ├── hardware.md
│   ├── adding-devices.md
│   └── safety.md
└── .github/workflows/ci.yml
```

## Configuration model

`config/nodes/<node>.yaml` is the source of truth. The hub validates it, generates
the firmware `config.json`, and renders dashboard controls from the same device
capabilities.

```yaml
node_id: living-room
name: Living Room
location: Ground Floor

devices:
  - id: ceiling_light
    type: switch
    name: Ceiling Light
    pin: 26
    active_low: true
    safe_default: off

  - id: temperature
    type: sensor
    name: Temperature
    driver: dht22
    pin: 27
    unit: "°C"
    poll_interval: 30

  - id: led_strip
    type: pwm
    name: LED Strip
    pin: 25
    frequency: 1000
```

Rules:

- `node_id` and device `id` values use lowercase letters, digits, `_`, and `-`.
- Device ids are unique per node.
- GPIO pins are unique per node.
- Switches and PWM outputs require a `pin`.
- Sensors require a `driver`.
- Unknown extra keys are preserved for future drivers.

## MQTT contract

```text
esp-home/<node>/availability   retained "online"; LWT publishes "offline"
esp-home/<node>/state          retained JSON map of device states
esp-home/<node>/command        JSON {device_id, action, value}
esp-home/<node>/discovery      retained node capabilities/config
esp-home/<node>/config/set     reserved for remote config updates
```

State payload example:

```json
{
  "ceiling_light": {"value": "on"},
  "temperature": {"value": 21.5}
}
```

Command payload example:

```json
{"device_id": "ceiling_light", "action": "toggle"}
```

Supported actions: `turn_on`, `turn_off`, `toggle`, `set`.

## Hub responsibilities

- Validate node YAML and expose a normalized registry.
- Subscribe to node state, availability, and discovery topics.
- Keep an in-memory state cache for fast rendering.
- Persist numeric and boolean state to SQLite for charts.
- Serve the dashboard, node detail pages, and JSON APIs.
- Stream live updates to the browser over SSE.
- Publish commands to nodes.
- Evaluate simple automation rules on state changes.
- Prune history according to `HISTORY_RETENTION_DAYS`.

## Automations model

```yaml
- id: motion-turns-on-garage-light
  name: Motion turns on garage light
  when:
    node: garage
    device: motion
    equals: true
  then:
    - action: turn_on
      node: garage
      device: door_light
  cooldown: 30
```

Supported conditions: `equals`, `above`, `below`, `is_true`. Rules are evaluated
on state changes. `cooldown` prevents command loops.

## Security

- Local development defaults to anonymous MQTT on the LAN for convenience.
- Production uses per-node MQTT users and topic ACLs:
  - `scripts/generate_mqtt_auth.py` creates credentials and ACLs.
  - `docker-compose.secure.yml` enables password authentication.
- Wi-Fi and MQTT credentials live in generated node configs and are gitignored.
- The hub UI is only exposed on the LAN or Tailscale; no port forwarding.
- OTA updates should be checksummed and rolled back on failure.
- Mains switching requires certified relay modules, isolation, fusing, earthing,
  proper enclosures, and compliance with local electrical code.

## Build phases

1. **Scaffold and infrastructure** — repo layout, Docker Compose, Mosquitto,
   environment template, CI.
2. **Configuration system** — YAML schema, Pydantic models, registry, examples,
   MQTT auth generator.
3. **Hub core** — MQTT bridge, state cache, SQLite history, SSE, REST API.
4. **Dashboard UI** — responsive layout, device cards, controls, charts, PWA.
5. **Automations** — YAML rules, state triggers, cooldowns, action dispatch.
6. **Firmware framework** — boot, Wi-Fi, MQTT, config loader, driver base,
   state/command loop, last-will, retained state.
7. **Drivers** — relay, DHT sensors, GPIO sensors, PWM, IR/RF.
8. **Tooling** — `mpremote` deploy script, config generation, mock node.
9. **Testing and CI** — unit tests, integration tests with the mock node, lint
   and type checks.
10. **Hardware bring-up and safety** — per-device checklist, wiring guidance,
    enclosure review, Tailscale access test.

## Status

- [x] Phase 1: scaffold and infrastructure
- [x] Phase 2: configuration system
- [x] Phase 3: hub core
- [x] Phase 4: dashboard UI
- [x] Phase 5: automations engine
- [x] Phase 6: firmware framework
- [x] Phase 7: drivers
- [x] Phase 8: tooling and mock node
- [x] Phase 9: tests and CI
- [ ] Phase 10: physical hardware bring-up and safety review

## Verification

- `docker compose up --build` starts Mosquitto and the hub.
- `pytest`, `ruff`, and `mypy` pass in `hub/`.
- The mock node publishes state and appears in the dashboard.
- A real ESP32 node can be controlled and reports state.
- History charts render for sensor devices.
- The dashboard is reachable over Tailscale and not exposed publicly.
