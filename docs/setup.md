# Setup

## Prerequisites

- Docker and Docker Compose for the hub and broker
- Python 3.11+ for local hub development and the deploy tool
- `mpremote` for flashing and deploying firmware (`pip install mpremote`)
- ESP32 boards flashed with MicroPython
- A Wi-Fi network reachable by both the hub and the ESP32 nodes

## 1. Start the hub (development mode)

Development mode uses anonymous MQTT access. Use it only on a trusted LAN while
you are bringing the system up.

```bash
cp .env.example .env
docker compose up --build -d
```

Open <http://localhost:8000>. The dashboard will show the example nodes, but
they will be offline until a node or the mock node connects.

### Run a mock node

The mock node lets you test the full loop without hardware:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r sim/requirements.txt
python sim/mock_node.py --node living-room
```

The living-room node should turn online and the dashboard should update over
SSE. Toggle the ceiling light from the UI.

## 2. Start the hub (secure mode)

Secure mode creates one MQTT user per node and restricts each node to its own
topic subtree.

```bash
./scripts/bootstrap.sh
docker compose -f docker-compose.yml -f docker-compose.secure.yml up --build -d
```

`bootstrap.sh` writes:

- `mosquitto/passwd` and `mosquitto/acl`
- `secrets/hub.json`
- `secrets/nodes/<node>.json` with MQTT credentials
- `MQTT_HUB_PASSWORD` in `.env`

Edit `secrets/nodes/*.json` and replace the Wi-Fi placeholders and the broker
host before deploying a node.

If `mosquitto_passwd` is not installed on the host, the script writes
`mosquitto/passwd.commands`; run those commands from the repository root, or use
the `eclipse-mosquitto` container to execute them.

## 3. Prepare an ESP32

1. Flash MicroPython for your board.
2. Confirm the board appears as a serial device (`/dev/ttyUSB0`,
   `/dev/tty.usbserial-*`, or `COM3`).
3. Deploy the generic firmware plus a generated node config:

```bash
pip install mpremote pyyaml
python firmware/tools/deploy.py --port /dev/ttyUSB0 --node living-room
```

The deploy tool copies `boot.py`, `main.py`, `core/`, `drivers/`, and a
generated `config.json`. The node connects to Wi-Fi, then MQTT, publishes its
discovery document and retained state, and starts accepting commands.

If you prefer a complete JSON config instead of a YAML node file:

```bash
python firmware/tools/deploy.py --port /dev/ttyUSB0 --config firmware/config.example.json
```

## 4. Add a node

1. Copy an existing YAML file under `config/nodes/`.
2. Change `node_id`, `name`, and the device list.
3. Run `python3 scripts/generate_mqtt_auth.py` to create credentials for the new
   node (or re-run `bootstrap.sh`).
4. Restart the hub.
5. Deploy to the new board with `--node <new-node-id>`.

## 5. Remote access with Tailscale

Install Tailscale on the hub host and on your phone/laptop, then join them to the
same tailnet. Access the dashboard through the hub's Tailscale IP or MagicDNS
name, for example:

```text
http://hub-host.tailnet-name.ts.net:8000
```

Do not port-forward the dashboard or MQTT broker to the public internet.

## 6. Local hub development without Docker

From the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e "hub[dev]"
export CONFIG_DIR=config
export DATABASE_URL=sqlite+aiosqlite:///./data/hub.db
export MQTT_HOST=localhost
uvicorn --app-dir hub app.main:app --reload
```

Run Mosquitto separately or start only the broker container:

```bash
docker compose up -d mosquitto
```

## 7. Useful commands

```bash
# Run hub checks
cd hub
ruff check .
mypy app
pytest

# Watch hub logs
docker compose logs -f hub

# Watch broker logs
docker compose logs -f mosquitto

# Stop everything
docker compose down
```
