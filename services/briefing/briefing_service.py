"""MARK XL — Morning Briefing: 2-phase greeting + news.

Phase 1 (instant): time-based greeting with user name and optional weather.
Phase 2 (background): fetch news headlines via DuckDuckGo, summarize via LLM.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class MorningBriefing:
    """2-phase morning briefing — instant greeting + background news.

    Args:
        engine: Reference to the engine (JarvisLive / JarvisChat) for TTS / logging.
        config: Config dict (from memory.config_manager.load_config).
    """

    def __init__(self, engine, config: dict) -> None:
        self.engine = engine
        self.config = config
        self._news_cache: list[str] = []

    # ── Pattern conformance ────────────────────────────────────────────

    @staticmethod
    def is_available() -> bool:
        """Check if dependencies are installed."""
        try:
            import duckduckgo_search  # noqa: F401
            return True
        except ImportError:
            return False

    @staticmethod
    def is_configured(config: dict) -> bool:
        """Check if config enables this service."""
        return bool(config.get("briefing_enabled", True))

    # ── Phase 1: instant greeting ──────────────────────────────────────

    async def send_greeting(self) -> str:
        """Phase 1 — time-based greeting spoken / logged on startup.
        
        Reads user.md first to synchronize user name, language, news topics, and active LLM configuration before greeting.
        """
        import re
        from pathlib import Path
        from memory.config_manager import BASE_DIR, load_config, save_config, get_model
        
        # 1. Sincronizar desde user.md si existe
        user_md_path = BASE_DIR / "user.md"
        updated_config = {}
        
        if user_md_path.exists():
            try:
                content = user_md_path.read_text(encoding="utf-8")
                name_match = re.search(r"-\s*\*\*Nombre:\*\*\s*(.*)", content)
                lang_match = re.search(r"-\s*\*\*Idioma:\*\*\s*(.*)", content)
                topics_match = re.search(r"-\s*\*\*Temas de Interés:\*\*\s*(.*)", content)
                prov_match = re.search(r"-\s*\*\*Proveedor Activo:\*\*\s*(.*)", content)
                mod_match = re.search(r"-\s*\*\*Modelo Activo:\*\*\s*(.*)", content)
                
                if name_match:
                    p_name = name_match.group(1).strip()
                    if p_name and p_name != self.config.get("user_name"):
                        updated_config["user_name"] = p_name
                
                if lang_match:
                    p_lang = lang_match.group(1).strip().lower()
                    normalized_lang = "es" if "es" in p_lang or "sp" in p_lang else "en"
                    if normalized_lang != self.config.get("briefing_language"):
                        updated_config["briefing_language"] = normalized_lang
                        
                if topics_match:
                    p_topics = topics_match.group(1).strip()
                    if p_topics and p_topics != self.config.get("briefing_news_topics"):
                        updated_config["briefing_news_topics"] = p_topics
                        
                if prov_match:
                    p_prov = prov_match.group(1).strip().lower()
                    if p_prov.endswith("s"):  # e.g., openrouters -> openrouter
                        p_prov = p_prov[:-1]
                    if p_prov in ("gemini", "openrouter", "ollama", "lmstudio"):
                        if p_prov != self.config.get("selected_provider"):
                            updated_config["selected_provider"] = p_prov
                            
                if mod_match:
                    p_mod = mod_match.group(1).strip()
                    active_prov = updated_config.get("selected_provider") or self.config.get("selected_provider", "gemini")
                    if p_mod and p_mod != get_model(active_prov):
                        updated_config[f"model_{active_prov}"] = p_mod
                        
                if updated_config:
                    logger.info(f"Sincronizando configuración desde user.md: {updated_config}")
                    save_config(updated_config)
                    self.config = load_config()
            except Exception as ex:
                logger.error(f"Error al leer/sincronizar desde user.md: {ex}")

        now = datetime.now()
        hour = now.hour
        lang = self.config.get("briefing_language", "en")
        topics = self.config.get("briefing_news_topics", "top stories")

        if lang == "es":
            if hour < 12:
                salutation = "Buenos días"
            elif hour < 20:
                salutation = "Buenas tardes"
            else:
                salutation = "Buenas noches"
        else:
            if hour < 12:
                salutation = "Good morning"
            elif hour < 18:
                salutation = "Good afternoon"
            else:
                salutation = "Good evening"

        name = self.config.get("user_name", "Sir")
        
        if lang == "es":
            dias = {
                "Monday": "lunes", "Tuesday": "martes", "Wednesday": "miércoles",
                "Thursday": "jueves", "Friday": "viernes", "Saturday": "sábado", "Sunday": "domingo"
            }
            meses = {
                "January": "enero", "February": "febrero", "March": "marzo", "April": "abril",
                "May": "mayo", "June": "junio", "July": "julio", "August": "agosto",
                "September": "septiembre", "October": "octubre", "November": "noviembre", "December": "diciembre"
            }
            dia_sem = dias.get(now.strftime("%A"), now.strftime("%A"))
            mes = meses.get(now.strftime("%B"), now.strftime("%B"))
            dia_num = int(now.strftime("%d"))
            time_str = now.strftime("%I:%M %p")
            msg = f"{salutation}, {name}. Hoy es {dia_sem} {dia_num} de {mes} y son las {time_str}."
        else:
            time_str = now.strftime("%A, %B %d, %I:%M %p")
            msg = f"{salutation}, {name}. It's {time_str}."

        self._log_msg(f"BRIEFING: {msg}")

        # 2. Volver a escribir user.md para actualizar la marca del último inicio de sesión y normalizar formato
        try:
            provider = self.config.get("selected_provider", "gemini")
            active_model = get_model(provider)
            lang_label = "español" if lang == "es" else "english"
            
            user_md_content = (
                f"# Perfil de Usuario - J.A.R.V.I.S.\n\n"
                f"- **Nombre:** {name}\n"
                f"- **Idioma:** {lang_label}\n"
                f"- **Temas de Interés:** {topics}\n"
                f"- **Sistema Operativo:** {self.config.get('os_system', 'windows')}\n"
                f"- **Proveedor Activo:** {provider}\n"
                f"- **Modelo Activo:** {active_model}\n"
                f"- **Último Inicio de Sesión:** {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
            )
            user_md_path.write_text(user_md_content, encoding="utf-8")
            logger.info(f"Actualizado user.md en: {user_md_path}")
        except Exception as e:
            logger.error(f"Error al escribir user.md: {e}")

        await self._speak(msg)
        return msg

    # ── Phase 2: background news ───────────────────────────────────────

    async def _news_phase(self) -> None:
        """Phase 2 — fetch news after a short delay (non-blocking)."""
        await asyncio.sleep(2)

        if not self.config.get("briefing_news", True):
            logger.info("Briefing news disabled by config.")
            return

        # Dedup: skip if already delivered this session
        if self._news_cache:
            logger.info("Briefing news already delivered this session — skipping.")
            return

        lang = self.config.get("briefing_language", "en")
        topics = self.config.get("briefing_news_topics", "top stories")

        headlines: list[str] = []
        try:
            from duckduckgo_search import DDGS

            with DDGS() as ddgs:
                results = list(ddgs.news(topics, max_results=3))
                for r in results:
                    title = r.get("title", "")
                    if title:
                        headlines.append(f"- {title}")
        except Exception as exc:
            logger.warning("DDG news fetch failed: %s", exc)

        if not headlines:
            if lang == "es":
                headlines.append("No se pudieron obtener titulares en este momento.")
            else:
                headlines.append("Could not fetch news headlines at this time.")

        self._news_cache = headlines.copy()
        summary = "\n".join(headlines)
        
        if lang == "es":
            msg = f"Titulares sobre {topics}:\n{summary}"
        else:
            msg = f"Headlines about {topics}:\n{summary}"

        self._log_msg(f"BRIEFING: {msg}")
        await self._speak(msg)

    # ── Helpers ────────────────────────────────────────────────────────

    async def _speak(self, text: str) -> None:
        """Deliver text via the engine's available TTS or log."""
        ui = getattr(self.engine, "ui", None)
        if not ui:
            logger.info("[Briefing TTS fallback] %s", text)
            return

        # Try Gemini Live audio (session-based TTS via text injection)
        session = getattr(self.engine, "session", None)
        if session and hasattr(session, "send_client_content"):
            try:
                from google.genai import types as _types
                await session.send_client_content(
                    turns={"parts": [{"text": text}]},
                    turn_complete=False,
                )
                return
            except Exception:
                logger.debug("Gemini Live TTS unavailable for briefing, falling back to log.")

        # Try chat-mode TTS pipeline (Gemini/Piper voice wrapper)
        if hasattr(self.engine, "_process_message"):
            try:
                from engine.audio import _clean_text_for_tts, _synthesize_speech_in_memory, _play_wav_file
                cleaned = _clean_text_for_tts(text)
                if cleaned:
                    tts_engine = self.config.get("tts_engine", "gemini")
                    if tts_engine == "piper":
                        from core.tts_piper import PiperTTSProvider
                        piper = PiperTTSProvider()
                        await asyncio.to_thread(piper.speak, cleaned, True)
                    else:
                        wav_bytes = await _synthesize_speech_in_memory(text, self.config)
                        if wav_bytes:
                            spk_cfg = self.config.get("audio_output_device")
                            spk_dev = spk_cfg if isinstance(spk_cfg, int) and spk_cfg not in (0, 2) else None
                            vol = max(0, min(100, self.config.get("audio_volume", 80))) / 100.0
                            await asyncio.to_thread(_play_wav_file, wav_bytes, vol, spk_dev)
            except Exception:
                logger.debug("Chat TTS unavailable for briefing, falling back to log.")

    def _log_msg(self, text: str) -> None:
        ui = getattr(self.engine, "ui", None)
        if ui:
            try:
                ui.write_log(text)
            except Exception:
                pass
        logger.info("%s", text)
