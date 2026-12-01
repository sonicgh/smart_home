#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ ! -f .env ]; then
  cp .env.example .env
fi

python3 scripts/generate_mqtt_auth.py

cat <<'EOF'

Secure stack:
  docker compose -f docker-compose.yml -f docker-compose.secure.yml up --build -d

Development stack (anonymous MQTT, trusted LAN only):
  docker compose up --build -d
EOF
