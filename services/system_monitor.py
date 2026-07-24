"""MARK XL — System Monitor: background hardware alerting.

Background thread polling CPU, RAM, disk, GPU thresholds with TTS alerts.
Follows kimera's service pattern: is_available(), is_configured(), start(), stop().
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from typing import Any

logger = logging.getLogger(__name__)

_ALERT_RATE_LIMIT: float = 300  # 5 minutes between same-metric alerts


class SystemMonitor:
    """Background hardware monitor with configurable threshold alerts.

    Args:
        engine: Engine reference (JarvisLive / JarvisChat) for TTS + logging.
        config: Config dict (from memory.config_manager.load_config).
    """

    def __init__(self, engine: Any, config: dict) -> None:
        self.engine = engine
        self.config = config
        self._running = False
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._last_alert_time: dict[str, float] = {}
        self._has_gpu = False  # Lazy-detected at start()

    # ── Pattern conformance ────────────────────────────────────────────

    @staticmethod
    def is_available() -> bool:
        try:
            import psutil  # noqa: F401
            return True
        except ImportError:
            return False

    @staticmethod
    def is_configured(config: dict) -> bool:
        return bool(config.get("monitor_enabled", False))

    # ── Lifecycle ──────────────────────────────────────────────────────

    def start(self) -> None:
        """Spawn the background polling thread (daemon, joins on stop)."""
        if self._running:
            return

        # Detect GPU availability at start for clean graceful-skip logging
        try:
            import GPUtil  # noqa: F401
            gpus = GPUtil.getGPUs()  # type: ignore[attr-defined]
            if gpus:
                self._has_gpu = True
        except Exception:
            self._has_gpu = False

        self._running = True
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="sysmon"
        )
        self._thread.start()
        logger.info(
            "System monitor started (GPU: %s).",
            "enabled" if self._has_gpu else "N/A",
        )

    def stop(self) -> None:
        """Signal stop and join the polling thread (timeout 5 s)."""
        self._running = False
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
            if self._thread.is_alive():
                logger.warning("System monitor thread did not stop within 5 s.")
        logger.info("System monitor stopped.")

    # ── Polling loop ───────────────────────────────────────────────────

    def _poll_loop(self) -> None:
        while not self._stop_event.is_set():
            interval = int(self.config.get("monitor_interval", 30))
            try:
                self._check_thresholds()
            except Exception as exc:
                logger.warning("Monitor poll error: %s", exc)
            self._stop_event.wait(timeout=interval)

    def _check_thresholds(self) -> None:
        import psutil

        alerts: list[str] = []
        now = time.time()

        # ── CPU ────────────────────────────────────────────────────────
        cpu = psutil.cpu_percent(interval=1)
        threshold = int(self.config.get("monitor_cpu_threshold", 90))
        if cpu > threshold and self._should_alert("cpu", now):
            alerts.append(f"CPU at {cpu:.0f}%")
            self._last_alert_time["cpu"] = now

        # ── RAM ────────────────────────────────────────────────────────
        ram = psutil.virtual_memory().percent
        threshold = int(self.config.get("monitor_ram_threshold", 90))
        if ram > threshold and self._should_alert("ram", now):
            alerts.append(f"RAM at {ram:.0f}%")
            self._last_alert_time["ram"] = now

        # ── Disk ───────────────────────────────────────────────────────
        disk = psutil.disk_usage("/").percent
        threshold = int(self.config.get("monitor_disk_threshold", 95))
        if disk > threshold and self._should_alert("disk", now):
            alerts.append(f"Disk at {disk:.0f}%")
            self._last_alert_time["disk"] = now

        # ── GPU (optional, graceful skip) ──────────────────────────────
        if self._has_gpu:
            try:
                import GPUtil

                gpus = GPUtil.getGPUs()
                if gpus:
                    gpu = gpus[0]
                    gpu_load = gpu.load * 100
                    gpu_temp_threshold = int(
                        self.config.get("monitor_gpu_temp_threshold", 85)
                    )
                    # GPU load > 90 % triggers load alert
                    if gpu_load > 90 and self._should_alert("gpu_load", now):
                        alerts.append(f"GPU load at {gpu_load:.0f}%")
                        self._last_alert_time["gpu_load"] = now
                    # GPU temp above threshold triggers temp alert
                    if gpu.temperature > gpu_temp_threshold and self._should_alert(
                        "gpu_temp", now
                    ):
                        alerts.append(f"GPU temperature at {gpu.temperature:.0f}°C")
                        self._last_alert_time["gpu_temp"] = now
            except Exception:
                self._has_gpu = False  # Graceful skip on any error

        # ── Coalesce into one alert ────────────────────────────────────
        if alerts:
            msg = "Warning: " + ", ".join(alerts) + "."
            self._alert(msg)

    def _should_alert(self, metric: str, now: float) -> bool:
        last = self._last_alert_time.get(metric, 0.0)
        return (now - last) >= _ALERT_RATE_LIMIT

    # ── TTS delivery ──────────────────────────────────────────────────

    def _alert(self, text: str) -> None:
        """Log alert and schedule async TTS on the engine's event loop."""
        logger.info("[Monitor] %s", text)

        ui = getattr(self.engine, "ui", None)
        if ui:
            try:
                ui.write_log(text)
            except Exception:
                pass

        loop = getattr(self.engine, "_loop", None)
        if loop and not loop.is_closed():
            asyncio.run_coroutine_threadsafe(self._do_tts(text), loop)

    async def _do_tts(self, text: str) -> None:
        """Multi-tier TTS — same fallback pattern as MorningBriefing._speak."""
        # Tier 1: Gemini Live session audio
        session = getattr(self.engine, "session", None)
        if session and hasattr(session, "send_client_content"):
            try:
                await session.send_client_content(
                    turns={"parts": [{"text": text}]},
                    turn_complete=False,
                )
                return
            except Exception:
                pass

        # Tier 2: Chat-mode TTS pipeline
        if hasattr(self.engine, "_process_message"):
            try:
                from engine.audio import (
                    _clean_text_for_tts,
                    _play_wav_file,
                    _synthesize_speech_in_memory,
                )

                cleaned = _clean_text_for_tts(text)
                if cleaned:
                    wav = await _synthesize_speech_in_memory(text, self.config)
                    if wav:
                        spk_cfg = self.config.get("audio_output_device")
                        spk_dev = (
                            spk_cfg
                            if isinstance(spk_cfg, int) and spk_cfg not in (0, 2)
                            else None
                        )
                        vol = (
                            max(0, min(100, self.config.get("audio_volume", 80)))
                            / 100.0
                        )
                        await asyncio.to_thread(_play_wav_file, wav, vol, spk_dev)
                        return
            except Exception:
                pass
