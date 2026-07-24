# SDD Spec — morning-briefing

**Change:** destilacion-mark-47
**Capability:** `morning-briefing`
**Estado:** SPECS
**Versión:** 1.0

---

## SC1 — Startup Greeting (Phase 1)

### services/briefing/briefing_service.py — `MorningBriefing`

```python
class MorningBriefing:
    """2-phase briefing: instant greeting + background news."""

    def __init__(self, engine, config: dict):
        self.engine = engine  # Engine reference for Gemini Live TTS
        self.config = config
        self._news_cache: list[str] = []

    async def send_greeting(self):
        """Phase 1: Instant — time, weather, user name."""
```

### Behavior
| Condición | Acción |
|-----------|--------|
| Engine starts | `send_greeting()` called after provider ready |
| Time known | Greeting: "Buenos días/tardes/noches {name}" based on hour |
| Weather available | Append weather summary from `services/weather_report.py` |
| User name available | Pull from config `user_name` |
| TTS active | Speak greeting via Gemini Live TTS |
| TTS inactive | Log greeting string only |

---

## SC2 — News Briefing (Phase 2)

### services/briefing/briefing_service.py — `_fetch_news_background`

```python
async def _news_phase(self):
    """Phase 2: Background — fetch news via DuckDuckGo + Gemini fallback."""
```

### Behavior
| Condición | Acción |
|-----------|--------|
| Engine starts | Schedule `_news_phase()` after 2s delay (non-blocking) |
| DDG news fetch succeeds | Parse top 3 headlines, summarize via Gemini |
| DDG fails | Fallback: generate generic news prompt via Gemini |
| News ready | Speak "Here are today's headlines: {summary}" |
| News already spoken in session | Skip (dedup via `_news_cache`) |
| Briefing disabled in config | Skip entirely |

### Config
| Key | Default | Description |
|-----|---------|-------------|
| `briefing_enabled` | `True` | Enable/disable entire briefing |
| `briefing_news` | `True` | Enable/disable news phase |

---

## SC3 — Integration

### engine/main.py or equivalent startup hook

```python
# On engine ready:
if config.get("briefing_enabled", True):
    briefing = MorningBriefing(self, config)
    await briefing.send_greeting()
    asyncio.create_task(briefing._news_phase())
```

### Data Flow
```
Engine ready → briefing_enabled? → send_greeting() [instant TTS]
                                  → _news_phase() [2s delay → DDG → Gemini → TTS]
```
