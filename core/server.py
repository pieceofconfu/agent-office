"""Async HTTP + WebSocket server powering the Ajan Ofisi Studio UI."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from aiohttp import WSMsgType, web

from .llm_client import ENV_KEY_MAP
from .pipeline import PipelineOrchestrator
from .registry import AgentRegistry

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

REGISTRY_KEY: web.AppKey[AgentRegistry] = web.AppKey("registry", AgentRegistry)
ORCHESTRATOR_KEY: web.AppKey[PipelineOrchestrator] = web.AppKey("orchestrator", PipelineOrchestrator)
ENV_PATH_KEY: web.AppKey[Path] = web.AppKey("env_path", Path)
SOCKETS_KEY: web.AppKey[set[web.WebSocketResponse]] = web.AppKey("sockets", set)


def create_app(
    registry: AgentRegistry,
    env_path: Path = ENV_FILE,
    orchestrator: PipelineOrchestrator | None = None,
) -> web.Application:
    """Create configured aiohttp web application bound to the given AgentRegistry."""
    app = web.Application()
    app[REGISTRY_KEY] = registry
    app[ORCHESTRATOR_KEY] = orchestrator or PipelineOrchestrator(registry)
    app[ENV_PATH_KEY] = env_path
    app[SOCKETS_KEY] = set()

    app.router.add_get("/", handle_index)
    app.router.add_get("/api/state", handle_state)
    app.router.add_post("/api/dispatch", handle_dispatch)
    app.router.add_post("/api/pipeline/run", handle_pipeline_run)
    app.router.add_get("/api/pipeline/state", handle_pipeline_state)
    app.router.add_post("/api/agents/{agent_id}/reset", handle_reset_agent)
    app.router.add_post("/api/config/llm", handle_update_llm)
    app.router.add_get("/ws", handle_websocket)

    if STATIC_DIR.is_dir():
        app.router.add_static("/static", STATIC_DIR, show_index=False)

    app.on_shutdown.append(_close_websockets)
    return app


async def handle_index(request: web.Request) -> web.StreamResponse:
    index_file = STATIC_DIR / "index.html"
    if not index_file.is_file():
        return web.Response(text="static/index.html bulunamadı.", status=404)
    return web.FileResponse(index_file)


async def handle_state(request: web.Request) -> web.Response:
    registry = request.app[REGISTRY_KEY]
    orchestrator = request.app[ORCHESTRATOR_KEY]
    state = registry.office_state()
    state["pipeline"] = orchestrator.state_dict()
    return web.json_response(state)


async def handle_pipeline_state(request: web.Request) -> web.Response:
    orchestrator = request.app[ORCHESTRATOR_KEY]
    return web.json_response({"pipeline": orchestrator.state_dict()})


async def handle_pipeline_run(request: web.Request) -> web.Response:
    payload = await _read_json_object(request)
    if payload is None:
        return web.json_response({"error": "Geçersiz JSON gövdesi."}, status=400)

    prompt = str(payload.get("prompt", "")).strip()
    if not prompt:
        return web.json_response({"error": "Pipeline için prompt alanı boş olamaz."}, status=400)

    orchestrator = request.app[ORCHESTRATOR_KEY]
    try:
        orchestrator.start(prompt)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=400)
    except RuntimeError as exc:
        return web.json_response({"error": str(exc)}, status=409)

    return web.json_response({"status": "accepted", "mode": "pipeline"}, status=202)


async def handle_dispatch(request: web.Request) -> web.Response:
    payload = await _read_json_object(request)
    if payload is None:
        return web.json_response({"error": "Geçersiz JSON gövdesi."}, status=400)

    prompt = str(payload.get("prompt", "")).strip()
    target = str(payload.get("target", "all")).strip()
    if not prompt:
        return web.json_response({"error": "Prompt alanı boş olamaz."}, status=400)

    registry = request.app[REGISTRY_KEY]
    try:
        if target == "all":
            dispatched = registry.dispatch_all(prompt)
        else:
            registry.dispatch_one(target, prompt)
            dispatched = [target]
    except KeyError as exc:
        return web.json_response({"error": str(exc)}, status=404)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=400)
    except RuntimeError as exc:
        return web.json_response({"error": str(exc)}, status=409)

    return web.json_response(
        {"status": "accepted", "dispatched": dispatched},
        status=202,
    )


async def handle_reset_agent(request: web.Request) -> web.Response:
    agent_id = request.match_info["agent_id"]
    registry = request.app[REGISTRY_KEY]
    try:
        agent = registry.get(agent_id)
        await agent.reset()
    except KeyError as exc:
        return web.json_response({"error": str(exc)}, status=404)
    except RuntimeError as exc:
        return web.json_response({"error": str(exc)}, status=409)

    return web.json_response({"status": "reset", "agent": agent.snapshot().to_dict()})


async def handle_update_llm(request: web.Request) -> web.Response:
    payload = await _read_json_object(request)
    if payload is None:
        return web.json_response({"error": "Geçersiz JSON gövdesi."}, status=400)

    provider = str(payload.get("provider", "demo")).strip().lower()
    api_key = str(payload.get("api_key", "")).strip()
    model = str(payload.get("model", "")).strip()
    base_url = str(payload.get("base_url", "")).strip()
    save_to_env = bool(payload.get("save_to_env", False))

    registry = request.app[REGISTRY_KEY]
    try:
        config = registry.llm_client.update_config(provider, api_key, model, base_url)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=400)

    if save_to_env and config.is_live:
        _persist_env_key(
            request.app[ENV_PATH_KEY],
            config.provider,
            config.api_key,
            config.model,
            config.effective_base_url(),
        )

    state = registry.office_state()
    await registry.broadcast(state)
    return web.json_response({"llm": config.public_summary()})


async def handle_websocket(request: web.Request) -> web.WebSocketResponse:
    ws = web.WebSocketResponse(heartbeat=25.0)
    await ws.prepare(request)

    registry = request.app[REGISTRY_KEY]
    sockets = request.app[SOCKETS_KEY]
    sockets.add(ws)

    async def send_event(event: dict[str, Any]) -> None:
        if ws.closed:
            return
        await ws.send_json(event)

    registry.subscribe(send_event)
    initial_state = registry.office_state()
    initial_state["pipeline"] = request.app[ORCHESTRATOR_KEY].state_dict()
    await send_event(initial_state)

    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT and msg.data == "ping":
                await ws.send_str("pong")
            elif msg.type == WSMsgType.ERROR:
                break
    finally:
        registry.unsubscribe(send_event)
        sockets.discard(ws)

    return ws


async def _read_json_object(request: web.Request) -> dict[str, Any] | None:
    try:
        data = await request.json()
    except (json.JSONDecodeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _persist_env_key(
    env_path: Path,
    provider: str,
    api_key: str,
    model: str,
    base_url: str = "",
) -> None:
    key_name = ENV_KEY_MAP.get(provider)
    if not key_name:
        return

    existing_lines: dict[str, str] = {}
    if env_path.is_file():
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            existing_lines[k.strip()] = v.strip()

    existing_lines["AGENT_OFFICE_PROVIDER"] = provider
    existing_lines[key_name] = api_key
    if model:
        existing_lines["AGENT_OFFICE_MODEL"] = model
    if provider == "evren" and base_url:
        existing_lines["EVREN_BASE_URL"] = base_url

    content = "\n".join(f"{k}={v}" for k, v in existing_lines.items()) + "\n"
    env_path.write_text(content, encoding="utf-8")


async def _close_websockets(app: web.Application) -> None:
    for ws in list(app[SOCKETS_KEY]):
        await ws.close()
    app[SOCKETS_KEY].clear()
