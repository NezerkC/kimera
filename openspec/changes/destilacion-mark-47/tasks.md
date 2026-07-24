# SDD Tasks — destilacion-mark-47

**Change:** destilacion-mark-47
**Estado:** TASKS
**Versión:** 1.0

---

## Review Workload Forecast

| Metric | Value |
|--------|-------|
| Estimated files changed | 14 |
| Estimated lines changed | ~600 |
| 400-line budget risk | **High** (exceeds 400) |
| Chained PRs recommended | **Yes** |
| Decision needed before apply | **Yes — chained PRs required per preflight** |

## PR Chain Strategy

Per session preflight (`force-chained`), split into 3 stacked PRs:

| PR | Scope | Est. Lines |
|----|-------|------------|
| PR #1 | Morning Briefing | ~180 |
| PR #2 | System Monitor | ~150 |
| PR #3 | Remote Dashboard | ~270 |

Each PR merges to main, independent, order-independent.

---

## T1 — Briefing: Service + Config ✅

**PR:** #1 | **Files:** 3 | **Est. lines:** 80 | **Status:** ✅ Implemented

### What
Create `services/briefing/__init__.py` and `services/briefing/briefing_service.py` with `MorningBriefing` class implementing 2-phase pattern.

### Implementation Notes
- Phase 1: `send_greeting()` — read config for user_name, get weather from existing `services/weather_report.py`, speak via `engine.tts.speak(text)` or fallback to log
- Phase 2: `_news_phase()` — async with 2s delay, fetch via duckduckgo_search, summarize via Gemini, speak via TTS
- Config keys: `briefing_enabled` (default: True), `briefing_news` (default: True)
- Follow `is_available()` / `is_configured()` pattern

### Files
| File | Action |
|------|--------|
| `services/briefing/__init__.py` | Create — exports `MorningBriefing` |
| `services/briefing/briefing_service.py` | Create — main implementation |
| `memory/config_manager.py` | Modify — add default config keys |

### Dependencies
- `duckduckgo_search` (add to requirements.txt)

---

## T2 — Briefing: Engine Hook ✅

**PR:** #1 | **Files:** 1 | **Est. lines:** 15 | **Status:** ✅ Implemented

### What
Hook `MorningBriefing` into engine startup after provider is ready.

### Implementation Notes
- After engine initializes and provider is ready, call:
  ```python
  if config.get("briefing_enabled", True):
      self.briefing = MorningBriefing(self, config)
      await self.briefing.send_greeting()
      asyncio.create_task(self.briefing._news_phase())
  ```
- No changes needed for shutdown (briefing is fire-and-forget)

### Files
| File | Action |
|------|--------|
| `engine/main.py` or `engine/core.py` | Modify — add briefing startup hook |

---

## T3 — System Monitor: Service ✅

**PR:** #2 | **Files:** 2 | **Est. lines:** 100 | **Status:** ✅ Implemented

### What
Create `services/system_monitor.py` with `SystemMonitor` class that polls hardware metrics on a background thread.

### Implementation Notes
- Use `psutil` for CPU, RAM, disk
- Use `GPUtil` for GPU load/temperature (optional, graceful skip)
- Configurable thresholds with defaults (CPU: 90%, RAM: 90%, Disk: 95%, GPU Temp: 85°C)
- Alert rate-limit: 5 minutes per metric using `_last_alert_time` dict
- Alerts via `engine.tts.speak(f"Warning: {metric} at {value}%")`
- Thread lifecycle: `start()` spawns thread, `stop()` sets event + join
- Config keys: `monitor_enabled` (default: False), `monitor_cpu_threshold`, `monitor_ram_threshold`, `monitor_disk_threshold`, `monitor_gpu_temp_threshold`, `monitor_interval` (default: 30s)

### Files
| File | Action |
|------|--------|
| `services/system_monitor.py` | Create — `SystemMonitor` class |
| `memory/config_manager.py` | Modify — add default config keys |
| `requirements.txt` | Modify — add `psutil`, `gputil` |

---

## T4 — System Monitor: Engine Hook ✅

**PR:** #2 | **Files:** 1 | **Est. lines:** 10 | **Status:** ✅ Implemented

### What
Hook `SystemMonitor` into engine startup and shutdown.

### Implementation Notes
- Startup:
  ```python
  if config.get("monitor_enabled", False):
      self.monitor = SystemMonitor(self, config)
      self.monitor.start()
  ```
- Shutdown:
  ```python
  if hasattr(self, 'monitor') and self.monitor:
      self.monitor.stop()
  ```

### Files
| File | Action |
|------|--------|
| `engine/main.py` or `engine/core.py` | Modify — add monitor startup + shutdown |

---

## T5 — Dashboard: Server ✅

**PR:** #3 | **Files:** 4 | **Est. lines:** 180 | **Status:** ✅ Implemented

### What
Create `services/dashboard/` with FastAPI web server: status endpoint, command relay, audio WebSocket relay, and minimal HTML UI.

### Implementation Notes
- FastAPI app with routes: `/`, `/status`, `/command`, `/audio` (WS), `/events` (WS)
- `/status` returns: `{provider, mode, uptime, cpu, ram, active_tools}`
- `/command` accepts POST with `{text: "..."}`, calls `engine.process_command(text)`
- `/audio` WebSocket: relay audio chunks bidirectionally to Gemini Live
- HTML UI at `static/index.html` — minimal: status display + command input + audio toggle
- Config keys: `dashboard_enabled` (default: False), `dashboard_port` (8765), `dashboard_host` (0.0.0.0), `dashboard_auth_token` ("")

### Files
| File | Action |
|------|--------|
| `services/dashboard/__init__.py` | Create — exports `DashboardServer` |
| `services/dashboard/server.py` | Create — FastAPI app + WebSocket handlers |
| `services/dashboard/static/index.html` | Create — minimal dashboard UI |
| `memory/config_manager.py` | Modify — add default config keys |
| `requirements.txt` | Modify — add `fastapi`, `uvicorn[standard]` |

---

## T6 — Dashboard: Engine Hook ✅

**PR:** #3 | **Files:** 1 | **Est. lines:** 10 | **Status:** ✅ Implemented

### What
Hook `DashboardServer` into engine startup and shutdown.

### Implementation Notes
- Startup:
  ```python
  if config.get("dashboard_enabled", False):
      self.dashboard = DashboardServer(self, config)
      asyncio.create_task(self.dashboard.start())
  ```
- Shutdown:
  ```python
  if hasattr(self, 'dashboard') and self.dashboard:
      await self.dashboard.stop()
  ```

### Files
| File | Action |
|------|--------|
| `engine/main.py` or `engine/core.py` | Modify — add dashboard startup + shutdown |
