import asyncio
import contextlib
import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import router
from app.automations import AutomationEngine, load_rules
from app.config import get_settings
from app.history import HistoryStore
from app.mqtt_bridge import MqttBridge
from app.registry import Registry
from app.services import Services
from app.state import EventBus, StateCache

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    base = Path(__file__).resolve().parent
    registry = Registry(settings.config_dir)
    registry.load()

    cache = StateCache()
    bus = EventBus()
    history = HistoryStore(settings.database_url, settings.history_retention_days)
    bridge = MqttBridge(settings, cache, history, bus)

    rules = load_rules(settings.config_dir / "automations.yaml")
    automations = AutomationEngine(rules, bridge)
    bridge.engine = automations

    templates = Jinja2Templates(directory=str(base / "templates"))
    templates.env.filters["localtime"] = _format_timestamp

    services = Services(
        settings=settings,
        registry=registry,
        cache=cache,
        bus=bus,
        history=history,
        bridge=bridge,
        automations=automations,
        templates=templates,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.services = services
        await history.init()
        prune_task = asyncio.create_task(_prune_loop(history))
        mqtt_task: asyncio.Task[None] | None = None
        if settings.mqtt_enabled:
            mqtt_task = asyncio.create_task(bridge.run())

        try:
            yield
        finally:
            for task in (mqtt_task, prune_task):
                if task is not None:
                    task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await task
            await history.close()

    app = FastAPI(title="ESP Home Hub", version="0.1.0", lifespan=lifespan)
    app.state.services = services
    app.mount("/static", StaticFiles(directory=str(base / "static")), name="static")
    app.include_router(router)
    return app


def _format_timestamp(value: float) -> str:
    if not value:
        return "never"
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(value))


async def _prune_loop(history: HistoryStore) -> None:
    while True:
        try:
            removed = await history.prune()
            if removed:
                logger.info("pruned %s history rows", removed)
        except Exception:
            logger.exception("history prune failed")
        await asyncio.sleep(3600)


app = create_app()
