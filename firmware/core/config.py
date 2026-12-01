import json


def load_config(path="config.json"):
    with open(path, "r") as handle:
        return json.load(handle)
