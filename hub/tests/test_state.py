from app.state import StateCache


def test_update_and_snapshot() -> None:
    cache = StateCache()
    cache.set_online("living-room", True)
    cache.update("living-room", {"light": {"value": "on"}, "temperature": 21.5})

    assert cache.online("living-room") is True
    assert cache.value("living-room", "light") == "on"
    assert cache.value("living-room", "temperature") == 21.5

    snapshot = cache.snapshot()
    assert snapshot["living-room"]["light"]["value"] == "on"
    assert snapshot["living-room"]["temperature"]["value"] == 21.5


def test_missing_values_are_none() -> None:
    cache = StateCache()
    assert cache.value("missing", "device") is None
    assert cache.online("missing") is False
