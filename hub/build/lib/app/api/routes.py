import asyncio
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any, cast

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    Response,
    StreamingResponse,
)
from pydantic import ValidationError

from app.models import Command
from app.services import Services

router = APIRouter()
STATIC_DIR = Path(__file__).resolve().parents[1] / "static"


def _services(request: Request) -> Services:
    return cast(Services, request.app.state.services)


def _render_dashboard(services: Services) -> str:
    template = services.templates.env.get_template("partials/dashboard.html")
    return template.render(
        nodes=list(services.registry.nodes.values()),
        states=services.cache,
    )


def _sse(event: str, data: str) -> str:
    lines = data.splitlines() or [""]
    body = "\n".join(f"data: {line}" for line in lines)
    return f"event: {event}\n{body}\n\n"


def _wants_html(request: Request) -> bool:
    return request.headers.get("HX-Request") == "true"


async def _read_payload(request: Request) -> dict[str, Any]:
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        data = await request.json()
        return data if isinstance(data, dict) else {}

    form = await request.form()
    payload: dict[str, Any] = {key: value for key, value in form.items()}
    if payload.get("value") == "":
        payload.pop("value")
    return payload


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    services = _services(request)
    return services.templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "nodes": list(services.registry.nodes.values()),
            "states": services.cache,
            "rules": services.automations.rules,
        },
    )


@router.get("/nodes/{node_id}", response_class=HTMLResponse)
async def node_detail(request: Request, node_id: str) -> HTMLResponse:
    services = _services(request)
    try:
        node = services.registry.get_node(node_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return services.templates.TemplateResponse(
        request=request,
        name="node_detail.html",
        context={
            "node": node,
            "states": services.cache,
            "rules": services.automations.rules,
        },
    )


@router.get("/automations", response_class=HTMLResponse)
async def automations_page(request: Request) -> HTMLResponse:
    services = _services(request)
    return services.templates.TemplateResponse(
        request=request,
        name="automations.html",
        context={
            "rules": services.automations.rules,
            "nodes": list(services.registry.nodes.values()),
            "states": services.cache,
        },
    )


@router.get("/config", response_class=HTMLResponse)
async def config_page(request: Request) -> HTMLResponse:
    services = _services(request)
    configs = {
        node_id: services.registry.firmware_config(node_id)
        for node_id in services.registry.nodes
    }
    return services.templates.TemplateResponse(
        request=request,
        name="config.html",
        context={
            "configs": configs,
            "nodes": list(services.registry.nodes.values()),
            "states": services.cache,
        },
    )


@router.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/api/nodes")
async def api_nodes(request: Request) -> list[dict[str, Any]]:
    services = _services(request)
    return [
        services.registry.firmware_config(node_id)
        for node_id in services.registry.nodes
    ]


@router.get("/api/state")
async def api_state(request: Request) -> dict[str, Any]:
    return _services(request).cache.snapshot()


@router.get("/api/history/{node_id}/{device_id}")
async def api_history(
    request: Request,
    node_id: str,
    device_id: str,
    hours: int = Query(default=24, ge=1, le=24 * 30),
) -> list[dict[str, Any]]:
    services = _services(request)
    try:
        services.registry.get_device(node_id, device_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return await services.history.query(node_id, device_id, hours)


@router.post(
    "/api/nodes/{node_id}/devices/{device_id}/command",
    response_model=None,
)
async def api_command(
    request: Request, node_id: str, device_id: str
) -> Response:
    services = _services(request)
    try:
        services.registry.get_device(node_id, device_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    payload = await _read_payload(request)
    try:
        command = Command.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc

    try:
        await services.bridge.publish_command(
            node_id,
            {
                "device_id": device_id,
                "action": command.action,
                "value": command.value,
            },
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if _wants_html(request):
        return HTMLResponse(_render_dashboard(services))

    return JSONResponse(
        {
            "ok": True,
            "node_id": node_id,
            "device_id": device_id,
            "command": command.model_dump(),
        }
    )


@router.get("/api/events")
async def api_events(request: Request) -> StreamingResponse:
    services = _services(request)
    queue = services.bus.subscribe()

    async def stream() -> AsyncIterator[str]:
        try:
            yield _sse("state", _render_dashboard(services))
            while True:
                if await request.is_disconnected():
                    break
                try:
                    await asyncio.wait_for(queue.get(), timeout=15)
                except TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                yield _sse("state", _render_dashboard(services))
        finally:
            services.bus.unsubscribe(queue)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/manifest.webmanifest", include_in_schema=False)
async def manifest() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "manifest.webmanifest",
        media_type="application/manifest+json",
    )


@router.get("/sw.js", include_in_schema=False)
async def service_worker() -> FileResponse:
    return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript")
