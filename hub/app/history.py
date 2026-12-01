import json
import time
from pathlib import Path
from typing import Any

from sqlalchemy import Float, Integer, String, Text, delete, select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class StateRecord(Base):
    __tablename__ = "state_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    node_id: Mapped[str] = mapped_column(String(100), index=True)
    device_id: Mapped[str] = mapped_column(String(100), index=True)
    value_json: Mapped[str] = mapped_column(Text)
    value_num: Mapped[float | None] = mapped_column(Float, nullable=True)
    recorded_at: Mapped[float] = mapped_column(Float, index=True)


class HistoryStore:
    """SQLite-backed state history."""

    def __init__(self, database_url: str, retention_days: int = 30) -> None:
        self.database_url = database_url
        self.retention_days = retention_days
        self._engine: AsyncEngine | None = None
        self._session: async_sessionmaker[AsyncSession] | None = None

    async def init(self) -> None:
        self._ensure_sqlite_parent()
        self._engine = create_async_engine(self.database_url)
        self._session = async_sessionmaker(self._engine, expire_on_commit=False)
        async with self._engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    def _ensure_sqlite_parent(self) -> None:
        prefix = "sqlite+aiosqlite:///"
        if not self.database_url.startswith(prefix):
            return
        path = self.database_url[len(prefix) :]
        if not path or path == ":memory:":
            return
        Path(path).parent.mkdir(parents=True, exist_ok=True)

    def _require_session(self) -> async_sessionmaker[AsyncSession]:
        if self._session is None:
            raise RuntimeError("history store has not been initialized")
        return self._session

    async def record(self, node_id: str, device_id: str, value: Any, ts: float) -> None:
        session_factory = self._require_session()
        value_num: float | None = None
        if isinstance(value, bool):
            value_num = 1.0 if value else 0.0
        elif isinstance(value, (int, float)):
            value_num = float(value)

        record = StateRecord(
            node_id=node_id,
            device_id=device_id,
            value_json=json.dumps(value, default=str),
            value_num=value_num,
            recorded_at=ts,
        )
        async with session_factory() as session:
            session.add(record)
            await session.commit()

    async def query(
        self, node_id: str, device_id: str, hours: int = 24
    ) -> list[dict[str, Any]]:
        session_factory = self._require_session()
        since = time.time() - (hours * 3600)
        statement = (
            select(StateRecord)
            .where(
                StateRecord.node_id == node_id,
                StateRecord.device_id == device_id,
                StateRecord.recorded_at >= since,
            )
            .order_by(StateRecord.recorded_at.asc())
        )
        async with session_factory() as session:
            result = await session.execute(statement)
            rows = result.scalars().all()

        return [
            {"ts": row.recorded_at, "value": json.loads(row.value_json)} for row in rows
        ]

    async def prune(self) -> int:
        session_factory = self._require_session()
        cutoff = time.time() - (self.retention_days * 86400)
        async with session_factory() as session:
            result = await session.execute(
                delete(StateRecord).where(StateRecord.recorded_at < cutoff)
            )
            await session.commit()
        return int(result.rowcount or 0)

    async def close(self) -> None:
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
            self._session = None
