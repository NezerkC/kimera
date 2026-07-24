# SDD Spec — system-monitor

**Change:** destilacion-mark-47
**Capability:** `system-monitor`
**Estado:** SPECS
**Versión:** 1.0

---

## SC1 — Background Monitoring

### services/system_monitor.py — `SystemMonitor`

```python
class SystemMonitor:
    """Background thread monitoring hardware with voice alerts."""

    def __init__(self, engine, config: dict):
        self.engine = engine
        self.config = config
        self._running = False
        self._thread: threading.Thread | None = None
```

### Monitored Metrics
| Metric | Source | Default Threshold |
|--------|--------|-------------------|
| CPU % | `psutil.cpu_percent(interval=1)` | > 90% |
| RAM % | `psutil.virtual_memory().percent` | > 90% |
| Disk % | `psutil.disk_usage('/').percent` | > 95% |
| GPU % | `GPUtil.getGPUs()[0].load * 100` | > 90% (optional) |
| GPU Temp | `GPUtil.getGPUs()[0].temperature` | > 85°C (optional) |
| CPU Temp | `psutil.sensors_temperatures()` | > 85°C (platform dep.) |

### Behavior
| Condición | Acción |
|-----------|--------|
| Threshold exceeded | Speak alert via Gemini Live TTS: "Warning: CPU at 95%" |
| Multiple thresholds | Coalesce into one alert message |
| Alert already spoken in last 5min | Skip (rate-limit `_last_alert_time`) |
| Monitor disabled in config | Skip entirely |

---

## SC2 — Configurable Thresholds

### Config
| Key | Default | Description |
|-----|---------|-------------|
| `monitor_enabled` | `False` | Enable/disable (opt-in) |
| `monitor_cpu_threshold` | `90` | CPU % alert threshold |
| `monitor_ram_threshold` | `90` | RAM % alert threshold |
| `monitor_disk_threshold` | `95` | Disk % alert threshold |
| `monitor_gpu_temp_threshold` | `85` | GPU temp °C alert threshold |
| `monitor_interval` | `30` | Polling interval in seconds |

---

## SC3 — Lifecycle

### Start/Stop
```python
monitor = SystemMonitor(engine, config)
monitor.start()   # Spawns background thread
monitor.stop()    # Joins thread cleanly
```

### Integration
```python
# On engine start:
if config.get("monitor_enabled", False):
    self.monitor = SystemMonitor(self, config)
    self.monitor.start()

# On engine shutdown:
if self.monitor:
    self.monitor.stop()
```

### Data Flow
```
Thread loop [every N sec] → poll metrics → thresholds exceeded?
  → Yes → rate-limit check → TTS alert
  → No → sleep
```
