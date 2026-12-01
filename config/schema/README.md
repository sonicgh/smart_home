# Configuration schema

The authoritative schema is defined by the Pydantic models in
`hub/app/models.py`. The hub validates every file under `config/nodes/` at
startup and refuses to start if a node is invalid.

To generate a JSON Schema file for editor completion:

```bash
cd hub
python -c "import json; from app.models import NodeConfig; print(json.dumps(NodeConfig.model_json_schema(), indent=2))" \
  > ../config/schema/node.schema.json
```
