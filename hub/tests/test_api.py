import os
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMP_DIR = Path(tempfile.mkdtemp(prefix="esp-home-test-"))
os.environ["CONFIG_DIR"] = str(REPO_ROOT / "config")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEMP_DIR / 'hub.db'}"
os.environ["MQTT_ENABLED"] = "false"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402


def test_health_and_dashboard() -> None:
    app = create_app()
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok"}

        dashboard = client.get("/")
        assert dashboard.status_code == 200
        assert "Living Room" in dashboard.text
        assert "Ceiling Light" in dashboard.text


def test_nodes_api_returns_firmware_config() -> None:
    app = create_app()
    with TestClient(app) as client:
        response = client.get("/api/nodes")
        assert response.status_code == 200
        nodes = {node["node_id"]: node for node in response.json()}
        assert "living-room" in nodes
        assert nodes["living-room"]["devices"][0]["id"] == "ceiling_light"


def test_command_returns_503_without_mqtt() -> None:
    app = create_app()
    with TestClient(app) as client:
        response = client.post(
            "/api/nodes/living-room/devices/ceiling_light/command",
            json={"action": "toggle"},
        )
        assert response.status_code == 503


def test_node_detail_and_automations_pages_render() -> None:
    app = create_app()
    with TestClient(app) as client:
        node_page = client.get("/nodes/living-room")
        assert node_page.status_code == 200
        assert "Sensor history" in node_page.text
        assert 'data-device="temperature"' in node_page.text

        automations = client.get("/automations")
        assert automations.status_code == 200
        assert "Motion turns on garage light" in automations.text

        config = client.get("/config")
        assert config.status_code == 200
        assert "ceiling_light" in config.text


def test_history_api_returns_empty_list_initially() -> None:
    app = create_app()
    with TestClient(app) as client:
        response = client.get("/api/history/living-room/temperature?hours=24")
        assert response.status_code == 200
        assert response.json() == []
