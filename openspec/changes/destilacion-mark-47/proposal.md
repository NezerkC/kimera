# Proposal: Destilación Mark-XLVII

## Intent

Absorber las 3 funcionalidades clave de Mark-XLVII que kimera no tiene: morning briefing, system monitor background alerts, y remote dashboard. Kimera ya tiene la arquitectura base (engine modes, services layer, Gemini Live) para integrarlas limpiamente.

## Scope

### In Scope
1. **Morning Briefing** — Saludo instantáneo con hora/clima/nombre + background news via DuckDuckGo/Gemini
2. **System Monitor** — Background thread monitoreando CPU/RAM/GPU/disk/thermal con alertas por voz
3. **Remote Dashboard** — FastAPI web server con relay de audio teléfono, comandos, y status real-time

### Out of Scope
- Browser actions (Mark-XLVII tiene, out of scope para este destilado)
- File operations (kimera ya las cubre)
- Tools/declarations refactor (kimera ya tiene BaseTool abstraction superior)
- Audio pipeline replacement (kimera ya tiene su propio pipeline)

## Capabilities

### New Capabilities
- `morning-briefing`: Startup greeting + background async news fetch with voice output
- `system-monitor`: Background hardware monitoring with configurable threshold alerts
- `remote-dashboard`: FastAPI web server for phone audio relay, command relay, and status

### Modified Capabilities
None — all 3 are new capabilities with no existing spec-level behavior to modify.

## Approach

1. **Morning Briefing**: New `services/briefing/` module with 2-phase pattern (instant greeting from cached data, background news via DuckDuckGo/Gemini). Hook into engine startup.
2. **System Monitor**: New `services/system_monitor.py` using `psutil` + `GPUtil` for GPU. Background polling thread with configurable thresholds. Voice alerts via Gemini Live.
3. **Remote Dashboard**: New `services/dashboard/` with FastAPI app. Audio relay via WebSocket. Command relay to engine. Auto-login flow.

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `services/briefing/` | New | Morning briefing module |
| `services/system_monitor.py` | New | System monitor with alerts |
| `services/dashboard/` | New | FastAPI web dashboard |
| `engine/` | Modified | Hook briefing + monitor startup |
| `requirements.txt` | Modified | Add fastapi, uvicorn, psutil, gputil |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Platform-specific monitoring gaps | Low | psutil covers Win/Linux/Mac; GPU requires nvidia-smi fallback |
| Dashboard adds web attack surface | Low | LAN-only by default, optional auth |
| News fetch latency blocks startup | Low | 2-phase pattern keeps greeting instant |

## Rollback Plan

Remove each service directory/file individually. Each is self-contained with no coupling to core engine beyond a startup hook.

## Dependencies

- `psutil` — cross-platform system monitoring (already common dep)
- `fastapi` + `uvicorn` — web server for dashboard
- `GPUtil` — optional GPU monitoring

## Success Criteria

- [ ] `services/briefing/` produces greeting + news on startup
- [ ] System monitor triggers voice alert when CPU > 90%
- [ ] Dashboard serves web UI on `http://localhost:8765`
- [ ] Phone audio relay works via WebSocket
- [ ] All 3 services have `is_available()` and `is_configured()` per kimera convention
