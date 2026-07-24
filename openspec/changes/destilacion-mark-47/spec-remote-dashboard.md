# SDD Spec — remote-dashboard

**Change:** destilacion-mark-47
**Capability:** `remote-dashboard`
**Estado:** SPECS
**Versión:** 1.0

---

## SC1 — FastAPI Web Server

### services/dashboard/server.py — `DashboardServer`

```python
class DashboardServer:
    """FastAPI web server for remote control and phone audio relay."""

    def __init__(self, engine, config: dict):
        self.engine = engine
        self.config = config
        self.app = FastAPI()
        self._register_routes()
```

### Routes
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Serve dashboard HTML UI |
| GET | `/status` | JSON: engine status, provider, uptime, system stats |
| POST | `/command` | Send text command to engine |
| WS | `/audio` | WebSocket for audio relay (phone ↔ Gemini Live) |
| WS | `/events` | WebSocket for real-time status events |
| GET | `/login` | Auto-login page |

### Behavior
| Condición | Acción |
|-----------|--------|
| Server starts | Bind to `0.0.0.0:8765` |
| GET `/status` | Return `{provider, mode, uptime, cpu, ram, active_tools}` |
| POST `/command` | Queue command via `engine.process_command(text)` |
| WS `/audio` | Relay audio chunks bidirectional |
| WS `/events` | Push status updates every 5s |

---

## SC2 — Phone Audio Relay

### WebSocket Audio Protocol
```
Client → Server: binary audio chunk (Opus/PCM)
Server → Gemini: audio chunk via Google GenAI Live API
Gemini → Server: response audio chunk
Server → Client: binary audio chunk
```

### Behavior
| Condición | Acción |
|-----------|--------|
| Phone connects via WebSocket `/audio` | Initialize Gemini Live session |
| Phone sends audio chunk | Forward to Gemini Live |
| Gemini responds with audio | Forward to phone via WebSocket |
| Phone disconnects | Close Gemini Live session |

---

## SC3 — Command Relay

### POST /command
```json
// Request:
{ "text": "what's the weather in Tokyo?" }

// Response:
{ "status": "ok", "response": "The weather in Tokyo is 22°C..." }
```

### Behavior
| Condición | Acción |
|-----------|--------|
| Valid command | `engine.process_command(text)` → return response |
| Engine busy | Queue command, return `{status: "queued"}` |
| Invalid command | Return `{status: "error", message: "..."}` |

---

## SC4 — Security & Config

### Config
| Key | Default | Description |
|-----|---------|-------------|
| `dashboard_enabled` | `False` | Enable/disable (opt-in) |
| `dashboard_port` | `8765` | Server port |
| `dashboard_host` | `0.0.0.0` | Bind address |
| `dashboard_auth_token` | `""` | Optional bearer token (empty = no auth) |

### Security
- Default: LAN-only (no auth, bind `127.0.0.1` if `auth_token` is empty)
- If `auth_token` set: require `Authorization: Bearer <token>` on all routes
- No persistent storage of commands or audio

---

## SC5 — Lifecycle

```python
# On engine start:
if config.get("dashboard_enabled", False):
    self.dashboard = DashboardServer(self, config)
    asyncio.create_task(self.dashboard.start())

# On engine shutdown:
if self.dashboard:
    await self.dashboard.stop()
```
