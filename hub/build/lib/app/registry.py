from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml

from app.models import DeviceConfig, NodeConfig


class Registry:
    """Loads and validates node configuration from YAML files."""

    def __init__(self, config_dir: Path) -> None:
        self.config_dir = config_dir
        self._nodes: dict[str, NodeConfig] = {}

    @property
    def nodes(self) -> dict[str, NodeConfig]:
        return self._nodes

    def load(self) -> None:
        nodes_dir = self.config_dir / "nodes"
        if not nodes_dir.is_dir():
            raise FileNotFoundError(f"node config directory not found: {nodes_dir}")

        paths = sorted(nodes_dir.glob("*.yaml")) + sorted(nodes_dir.glob("*.yml"))
        if not paths:
            raise ValueError(f"no node configuration files found in {nodes_dir}")

        loaded: dict[str, NodeConfig] = {}
        for path in paths:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError(f"{path}: expected a YAML mapping")
            node = NodeConfig.model_validate(raw)
            if node.node_id in loaded:
                raise ValueError(f"duplicate node_id: {node.node_id}")
            loaded[node.node_id] = node

        self._nodes = loaded

    def get_node(self, node_id: str) -> NodeConfig:
        try:
            return self._nodes[node_id]
        except KeyError as exc:
            raise KeyError(f"unknown node: {node_id}") from exc

    def get_device(self, node_id: str, device_id: str) -> DeviceConfig:
        node = self.get_node(node_id)
        device = node.device(device_id)
        if device is None:
            raise KeyError(f"unknown device {device_id} on node {node_id}")
        return device

    def firmware_config(self, node_id: str) -> dict[str, Any]:
        node = self.get_node(node_id)
        return {
            "node_id": node.node_id,
            "name": node.name,
            "location": node.location,
            "devices": [
                device.model_dump(exclude_none=True, mode="json") for device in node.devices
            ],
        }

    def devices(self) -> Iterator[tuple[str, DeviceConfig]]:
        for node in self._nodes.values():
            for device in node.devices:
                yield node.node_id, device
