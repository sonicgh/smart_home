import time
from pathlib import Path

import pytest

from app.history import HistoryStore


@pytest.mark.asyncio
async def test_record_and_query(tmp_path: Path) -> None:
    store = HistoryStore(f"sqlite+aiosqlite:///{tmp_path / 'history.db'}")
    await store.init()
    try:
        now = time.time()
        await store.record("living-room", "temperature", 21.5, now - 10)
        await store.record("living-room", "temperature", 22.0, now)

        rows = await store.query("living-room", "temperature", hours=1)
        assert [row["value"] for row in rows] == [21.5, 22.0]
    finally:
        await store.close()


@pytest.mark.asyncio
async def test_prune_removes_old_rows(tmp_path: Path) -> None:
    store = HistoryStore(f"sqlite+aiosqlite:///{tmp_path / 'history.db'}", retention_days=30)
    await store.init()
    try:
        now = time.time()
        await store.record("living-room", "temperature", 20.0, now - (40 * 86400))
        await store.record("living-room", "temperature", 21.0, now)

        removed = await store.prune()
        rows = await store.query("living-room", "temperature", hours=24)
        assert removed == 1
        assert [row["value"] for row in rows] == [21.0]
    finally:
        await store.close()
