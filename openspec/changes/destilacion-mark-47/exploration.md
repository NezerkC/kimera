# Exploration: destilacion-mark-47

## Current State

**kimera** (MARK-40) is a multi-provider AI assistant with PyQt6 cyberpunk HUD, RAG, MCP, Skill Manager, agent system, and 19 action tools. It already has Gemini Live streaming audio, multi-provider support, and a rich service layer.

**Mark-XLVII** is a Gemini Live API assistant focused on real-time audio interaction with a morning briefing, system monitor, and FastAPI remote dashboard.

## Feature Comparison

| Feature | Mark-XLVII | kimera | Absorb? |
|---------|-----------|--------|---------|
| Gemini Live streaming audio | ✅ sounddevice | ✅ engine/live.py | ❌ Already ported |
| save_memory utility | ✅ | ✅ engine/live.py | ❌ Already ported |
| Tool declarations pattern | ✅ Flat list | ✅ BaseTool registry | ❌ Kimera's is superior |
| Browser actions | ✅ | ❌ | ❌ Out of scope |
| System monitor | ✅ Background alerts | ❌ | ✅ Absorb |
| Morning briefing | ✅ 2-phase | ❌ | ✅ Absorb |
| Remote dashboard | ✅ FastAPI | ❌ | ✅ Absorb |
| File operations | ✅ | ✅ | ❌ Already covered |
| Terminal control | ❌ | ✅ | Already in kimera |

## Key Gaps in kimera

### 1. Morning Briefing Module
- `_send_startup_briefing()` — instant greeting with time, weather, user name
- `_briefing_news_phase()` — background news fetch via DuckDuckGo/Gemini
- Clean 2-phase pattern: instant + deferred background

### 2. System Monitor Background Alerts
- `SystemMonitor` class monitoring CPU, RAM, GPU, disk, thermal
- Configurable thresholds with voice alerts
- Background polling thread

### 3. Remote Dashboard
- FastAPI web server with:
  - Phone audio relay (receive/transmit audio via web)
  - Command relay (send text commands from browser)
  - Auto-login flow
  - Real-time status

## What to Skip
- Browser actions (complex, out of scope)
- Simple file operations (already covered)
- The flat tool declaration style (kimera's BaseTool abstraction is better)
- Direct sounddevice audio streaming (kimera already has its own audio pipeline)

## Recommendation
Absorb all 3 gaps. Kimera already has the architectural foundation (engine modes, services) to integrate these cleanly.

## Risks
- System monitor requires platform-specific monitoring (psutil covers most)
- Remote dashboard adds a web server dependency
- Morning briefing depends on Gemini availability (fallback exists)

## Ready for Proposal
Yes
