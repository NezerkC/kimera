# SDD Design — destilacion-mark-47

**Change:** destilacion-mark-47
**Estado:** DESIGN
**Versión:** 1.0

---

## Architecture Overview

3 new services, each self-contained, following kimera's existing `services/*` convention with `is_available()` and `is_configured()`.

```
engine/                          [modified - startup hooks]
├── core.py → _init_services()   [new: briefing, monitor, dashboard]
└── shutdown()                   [new: stop monitor + dashboard]

services/
├── briefing/
│   ├── __init__.py              [MorningBriefing class + factory]
│   └── briefing_service.py      [2-phase greeting + news]
├── system_monitor.py            [SystemMonitor class + background thread]
└── dashboard/
    ├── __init__.py              [DashboardServer class + factory]
    ├── server.py                [FastAPI app + WebSocket handlers]
    └── static/
        └── index.html           [minimal dashboard UI]

requirements.txt                 [new: fastapi, uvicorn, psutil, gputil]
```

---

## Service Pattern

Each service follows kimera's existing convention:

```python
class MorningBriefing:
    def __init__(self, engine, config: dict):
        self.engine = engine
        self.config = config

    @staticmethod
    def is_available() -> bool:
        """Check if dependencies are installed."""
        return True  # No external deps beyond duckduckgo_search

    @staticmethod
    def is_configured(config: dict) -> bool:
        """Check if config enables this service."""
        return config.get("briefing_enabled", True)
```

---

## Engine Hooks

### Startup (engine/core.py or equivalent)
```python
async def _init_services(self):
    # ... existing service init ...

    # Morning Briefing (opt-out)
    if config.get("briefing_enabled", True):
        self.briefing = MorningBriefing(self, config)
        await self.briefing.send_greeting()
        asyncio.create_task(self.briefing._news_phase())

    # System Monitor (opt-in)
    if config.get("monitor_enabled", False):
        self.monitor = SystemMonitor(self, config)
        self.monitor.start()

    # Remote Dashboard (opt-in)
    if config.get("dashboard_enabled", False):
        self.dashboard = DashboardServer(self, config)
        asyncio.create_task(self.dashboard.start())
```

### Shutdown
```python
async def shutdown(self):
    if hasattr(self, 'monitor') and self.monitor:
        self.monitor.stop()
    if hasattr(self, 'dashboard') and self.dashboard:
        await self.dashboard.stop()
```

---

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Self-contained services** | Each can be disabled independently, zero coupling between them |
| **Opt-in for monitor + dashboard** | System resources + web server should be explicit user choices |
| **Thread for monitor, async for dashboard** | Monitor is CPU-bound polling; dashboard is I/O-bound web server |
| **Briefing uses engine's TTS** | Reuses existing Gemini Live audio pipeline, no new TTS dependency |
| **No new config file** | Extend existing `memory/config_manager.py` with new keys |

---

## Dependencies

| Package | Version | Usage |
|---------|---------|-------|
| `fastapi` | ≥0.100 | Dashboard web server |
| `uvicorn[standard]` | ≥0.23 | ASGI server for dashboard |
| `psutil` | ≥5.9 | System monitoring (CPU, RAM, disk) |
| `gputil` | ≥1.4 | GPU monitoring (optional) |

---

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Dashboard WebSocket audio relay latency | Buffer management, adjustable chunk size |
| Monitor thread blocking engine shutdown | `stop()` with timeout + join |
| Briefing news fetch slow | Phase 2 runs async after 2s delay |
| GPU monitoring unavailable | Graceful skip if no NVIDIA GPU |
