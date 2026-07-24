"""
services/dashboard/server.py — Remote control dashboard for J.A.R.V.I.S.

FastAPI web server with:
- GET  /status      → JSON engine status, system stats
- POST /command     → Send text commands to engine
- WS   /events      → Real-time status push every 5s
- WS   /audio       → Phone ↔ Gemini Live audio relay
- GET  /            → Dashboard HTML UI

Config keys (memory/config_manager.py):
  dashboard_enabled    (default: False)
  dashboard_port       (default: 8765)
  dashboard_host       (default: "0.0.0.0")
  dashboard_auth_token (default: "")
"""

import asyncio
import logging
import time
from pathlib import Path

logger = logging.getLogger(__name__)

_DEPS_OK = False
try:
    from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
    from fastapi.responses import HTMLResponse, JSONResponse
    import uvicorn
    _DEPS_OK = True
except ImportError:
    pass

BASE_DIR   = Path(__file__).resolve().parent.parent.parent
STATIC_DIR = Path(__file__).parent / "static"


def _local_ip() -> str:
    """Best-effort LAN IPv4 address."""
    import socket
    for probe in ("8.8.8.8", "1.1.1.1", "192.168.1.1"):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(0.5)
            s.connect((probe, 80))
            ip = s.getsockname()[0]
            s.close()
            if not ip.startswith("127."):
                return ip
        except Exception:
            pass
    return "127.0.0.1"


def _read_html(name: str) -> str:
    path = STATIC_DIR / name
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return "<html><body><h1>Dashboard</h1></body></html>"


class DashboardServer:
    """FastAPI web server for remote control and phone audio relay."""

    def __init__(self, engine, config: dict):
        self.engine = engine
        self.config = config
        self._port = int(config.get("dashboard_port", 8765))
        self._host = config.get("dashboard_host", "0.0.0.0")
        self._auth_token = config.get("dashboard_auth_token", "")
        self._start_time = time.time()
        self._event_clients: set[WebSocket] = set()
        self._phone_audio_queue: asyncio.Queue | None = None
        self._app = self._build_app() if _DEPS_OK else None
        self._server: uvicorn.Server | None = None

    # ── Auth ────────────────────────────────────────────────────────────

    def _check_auth(self, request: Request) -> bool:
        if not self._auth_token:
            return True  # no auth = LAN-only
        token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
        return token == self._auth_token

    def _ws_auth(self, token: str) -> bool:
        if not self._auth_token:
            return True
        return token == self._auth_token

    # ── FastAPI app ─────────────────────────────────────────────────────

    def _build_app(self):
        app = FastAPI(docs_url=None, redoc_url=None)

        @app.get("/")
        async def index():
            html = _read_html("index.html")
            return HTMLResponse(html)

        @app.get("/status")
        async def status(req: Request):
            if not self._check_auth(req):
                return JSONResponse({"error": "Unauthorized"}, status_code=401)
            import psutil
            uptime = time.time() - self._start_time
            cfg = self.config
            provider = cfg.get("selected_provider", "unknown")
            return JSONResponse({
                "provider": provider,
                "uptime": round(uptime),
                "cpu": psutil.cpu_percent(interval=0),
                "ram": psutil.virtual_memory().percent,
                "active_tools": [],
                "monitor_enabled": cfg.get("monitor_enabled", False),
                "briefing_enabled": cfg.get("briefing_enabled", True),
            })

        @app.post("/command")
        async def command(req: Request):
            if not self._check_auth(req):
                return JSONResponse({"error": "Unauthorized"}, status_code=401)
            try:
                body = await req.json()
                text = (body.get("text") or "").strip()
                if not text:
                    return JSONResponse({"error": "Empty command"}, status_code=400)

                # Attempt to process via engine
                engine = self.engine
                if hasattr(engine, "process_command"):
                    result = engine.process_command(text)
                    return JSONResponse({"status": "ok", "response": str(result)})

                # Fallback: queue via UI text command
                ui = getattr(engine, "ui", None)
                if ui and hasattr(ui, "on_text_command"):
                    ui.on_text_command(text)
                    return JSONResponse({"status": "ok", "response": "Command queued."})

                return JSONResponse({"error": "Engine not available"}, status_code=503)
            except Exception as e:
                logger.exception("Command error")
                return JSONResponse({"error": str(e)}, status_code=500)

        @app.websocket("/events")
        async def events(ws: WebSocket, token: str = ""):
            if not self._ws_auth(token):
                await ws.close(code=4001)
                return
            await ws.accept()
            self._event_clients.add(ws)
            try:
                import psutil
                while True:
                    cfg = load_config()
                    data = {
                        "provider": cfg.get("selected_provider", "unknown"),
                        "cpu": psutil.cpu_percent(interval=0),
                        "ram": psutil.virtual_memory().percent,
                        "uptime": round(time.time() - self._start_time),
                    }
                    try:
                        await ws.send_json(data)
                    except Exception:
                        break
                    await asyncio.sleep(5)
            except WebSocketDisconnect:
                pass
            finally:
                self._event_clients.discard(ws)

        @app.websocket("/audio")
        async def audio_ws(websocket: WebSocket, token: str = ""):
            if not self._ws_auth(token):
                await websocket.close(code=4001)
                return
            await websocket.accept()
            logger.info("Phone audio WebSocket connected.")
            try:
                while True:
                    data = await websocket.receive_bytes()
                    if self._phone_audio_queue is not None:
                        try:
                            self._phone_audio_queue.put_nowait({
                                "data": data,
                                "mime_type": "audio/pcm",
                            })
                        except asyncio.QueueFull:
                            pass
            except WebSocketDisconnect:
                pass
            finally:
                logger.info("Phone audio WebSocket disconnected.")

        return app

    # ── Lifecycle ───────────────────────────────────────────────────────

    async def start(self):
        if not _DEPS_OK:
            logger.warning("Dashboard: fastapi/uvicorn not installed. Run: pip install fastapi uvicorn")
            return

        ip = _local_ip()
        logger.info("Dashboard starting on http://%s:%s", ip, self._port)

        cfg = uvicorn.Config(
            self._app,
            host=self._host,
            port=self._port,
            log_level="warning",
        )
        self._server = uvicorn.Server(cfg)
        await self._server.serve()

    async def stop(self):
        if self._server:
            self._server.should_exit = True
            self._server = None
            logger.info("Dashboard stopped.")


def load_config():
    """Lazy import to avoid circular deps at module level."""
    from memory.config_manager import load_config as _lc
    return _lc()
