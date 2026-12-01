from pathlib import Path

import pytest

from app.registry import Registry


def write_node(directory: Path, filename: str, content: str) -> None:
    nodes = directory / "nodes"
    nodes.mkdir(parents=True, exist_ok=True)
    (nodes / filename).write_text(content, encoding="utf-8")


def test_loads_nodes_and_builds_firmware_config(tmp_path: Path) -> None:
    write_node(
        tmp_path,
        "living-room.yaml",
        """
node_id: living-room
name: Living Room
devices:
  - id: light
    type: switch
    name: Light
    pin: 26
    active_low: true
""",
    )
    registry = Registry(tmp_path)
    registry.load()

    assert list(registry.nodes) == ["living-room"]
    config = registry.firmware_config("living-room")
    assert config["node_id"] == "living-room"
    assert config["devices"][0]["active_low"] is True
    assert registry.get_device("living-room", "light").pin == 26


def test_duplicate_node_ids_are_rejected(tmp_path: Path) -> None:
    content = """
node_id: duplicate
name: First
devices:
  - id: light
    type: switch
    name: Light
    pin: 26
"""
    write_node(tmp_path, "one.yaml", content)
    write_node(tmp_path, "two.yaml", content)

    registry = Registry(tmp_path)
    with pytest.raises(ValueError, match="duplicate node_id"):
        registry.load()


def test_missing_config_directory_is_reported(tmp_path: Path) -> None:
    registry = Registry(tmp_path)
    with pytest.raises(FileNotFoundError):
        registry.load()
