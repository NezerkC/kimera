import asyncio
import logging
import os
import sounddevice as sd
from typing import Any

from providers import Message
from memory.memory_manager import load_memory, format_memory_for_prompt
from memory.config_manager import load_config, get_model
from tools.declarations import TOOL_DECLARATIONS
from tools import TOOL_IMPLEMENTATIONS
from engine.events import engine_stop
from engine.smart_router import SmartRouter
from engine.audio import (
    find_fallback_device, 
    _clean_text_for_tts, 
    _synthesize_speech_in_memory, 
    _play_wav_file,
    _save_pcm_to_wav,
    _transcribe_audio
)
from engine.live import _load_system_prompt
from engine.modes import ModeManager, ChatMode
from services.briefing.briefing_service import MorningBriefing

logger = logging.getLogger(__name__)

class JarvisChat:
    """Text-based chat using any provider (Ollama, OpenRouter, Gemini text) with synchronized voice wrapper support."""

    def __init__(self, ui: Any, provider: Any):
        self.ui = ui
        self.provider = provider
        self._history: list[Message] = []
        self._loop = None
        self.ui.on_text_command = self._on_text_command
        self.cfg = load_config()
        self.voice_enabled = self.cfg.get("voice_wrapper_enabled", False)
        self._is_playing_tts = False
        self.router = SmartRouter()
        self.mode_manager = ModeManager()
        self._briefing_done = False

    def _on_text_command(self, text: str):
        if not self._loop or self._loop.is_closed() or engine_stop.is_set():
            return

        # ── Mode switching ────────────────────────────────────────
        detected = self.mode_manager.detect(text)
        if detected != self.mode_manager.mode:
            self.mode_manager.reset()
            self.mode_manager.mode = detected
            self.mode_manager.phase = self.mode_manager.initial_phase()
            msg = self._mode_activated_message(detected)
            self.ui.write_log(msg)
            return

        asyncio.run_coroutine_threadsafe(self._process_message(text), self._loop)

    async def _process_message(self, text: str, from_voice: bool = False) -> str | None:
        """Process a user message through the chat provider."""
        cfg = load_config()
        selected_prov = cfg.get("selected_provider", "gemini")
        if selected_prov != "gemini" and not cfg.get("llm_active", True):
            self.ui.write_log("SYS: El motor LLM está desactivado. Actívalo para enviar comandos.")
            if not getattr(self.ui, "muted", False):
                self.ui.set_state("LISTENING")
            else:
                self.ui.set_state("MUTED")
            return None

        self.ui.set_state("THINKING")
        if not from_voice:
            self.ui.write_log(f"You: {text}")
        else:
            self.ui.write_log(f"You (Voice): {text}")

        response_content = None
        try:
            # ── Mode routing ────────────────────────────────────────
            if self.mode_manager.mode != ChatMode.NORMAL:
                return await self._route_by_mode(text)

            if not self._history:
                sys_prompt = self._build_chat_system_prompt()
                self._history.append(Message(role="system", content=sys_prompt))

            self._history.append(Message(role="user", content=text))

            cfg = load_config()
            selected_prov = cfg.get("selected_provider", "gemini")
            new_model = get_model(selected_prov)

            # ── Smart Router: pick best model for this message ──
            routed_model = self.router.select(text, selected_prov, new_model)
            self.provider.model = routed_model
            if hasattr(self.provider, 'config') and hasattr(self.provider.config, 'model'):
                self.provider.config.model = routed_model

            response = await self.provider.tool_chat_loop(
                messages=self._history,
                tools=TOOL_DECLARATIONS,
                tool_implementations=TOOL_IMPLEMENTATIONS,
                max_turns=10,
            )

            self._history.append(response)
            short_model = routed_model.split("/")[-1].split(":")[0]
            self.ui.write_log(f"{selected_prov.upper()}/{short_model}: {response.content}")
            response_content = response.content

            # ── History cap: keep system prompt + last N exchanges ──
            # Local providers (ollama, lmstudio) have tighter context windows (~4K),
            # so we keep fewer messages. Cloud providers have 32K-128K+ context.
            provider_name = getattr(self.provider, 'name', '').lower()
            is_local = provider_name in ('ollama', 'lmstudio')
            max_msgs = 20 if is_local else 50
            self._trim_history(max_messages=max_msgs)

        except Exception as e:
            self.ui.write_log(f"ERR: {str(e)}")
            logger.exception("Chat loop exception")

        if not from_voice and self.voice_enabled and response_content and not engine_stop.is_set():
            self._is_playing_tts = True
            self.ui.set_state("SPEAKING")
            try:
                cleaned = _clean_text_for_tts(response_content)
                if cleaned:
                    tts_engine = self.cfg.get("tts_engine", "gemini")
                    if tts_engine == "piper":
                        if not hasattr(self, 'piper_provider'):
                            from core.tts_piper import PiperTTSProvider
                            self.piper_provider = PiperTTSProvider()
                        await asyncio.to_thread(self.piper_provider.speak, cleaned, True)
                    else:
                        wav_bytes = await _synthesize_speech_in_memory(response_content, self.cfg)
                        if wav_bytes:
                            spk_cfg = self.cfg.get("audio_output_device")
                            spk_dev = spk_cfg if isinstance(spk_cfg, int) and spk_cfg not in (0, 2) else None
                            vol = max(0, min(100, self.cfg.get("audio_volume", 80))) / 100.0
                            await asyncio.to_thread(_play_wav_file, wav_bytes, vol, spk_dev)
            except Exception as e:
                logger.error(f"[TTS Text-Mode] exception: {e}")
            finally:
                self._is_playing_tts = False

        if not from_voice:
            if not getattr(self.ui, "muted", False):
                self.ui.set_state("LISTENING")
            else:
                self.ui.set_state("MUTED")
        return response_content

    def _trim_history(self, max_messages: int = 50):
        """Keep history bounded: system prompt + last N messages.

        Uses FIFO eviction: older user/assistant exchanges are dropped.
        The system prompt (index 0) is always preserved.

        Token budget estimate (for reference when tuning):
        - System prompt + memory: ~600-1000 tokens
        - Each user/assistant pair: ~200-500 tokens
        - Tool call chains can add 2-4 extra messages per turn
        - Local models typically have 4096-8192 context windows
        - Cloud models typically have 32000-128000+ context windows
        """
        if len(self._history) <= max_messages:
            return
        # Preserve system prompt (index 0), drop oldest messages beyond cap
        # Keep system + last (max_messages - 1) messages
        prev_count = len(self._history)
        self._history = [self._history[0]] + self._history[-(max_messages - 1):]
        dropped = prev_count - len(self._history)
        logger.info(f"History trimmed: {prev_count} → {len(self._history)} ({dropped} messages dropped)")

    def _build_chat_system_prompt(self) -> str:
        from datetime import datetime
        memory = load_memory()
        mem_str = format_memory_for_prompt(memory)
        sys_prompt = _load_system_prompt()
        now = datetime.now()
        time_str = now.strftime("%A, %B %d, %Y — %I:%M %p")

        # Load Digital Brain context
        brain_str = ""
        try:
            from memory import brain_manager as brain
            brain_str = brain.format_for_prompt(max_notes=15)
        except ImportError:
            brain_str = ""
        except Exception:
            brain_str = ""

        cfg = load_config()
        selected = cfg.get("selected_provider", "gemini")
        model_name = get_model(selected)
        prov_name = {"gemini": "Gemini", "ollama": "Ollama", "openrouter": "OpenRouter", "lmstudio": "LM Studio"}.get(selected, selected)

        parts = [
            f"[SYSTEM IDENTITY]\nYou are currently running via {prov_name} using the model: {model_name}.\n",
            f"[CURRENT DATE & TIME]\nRight now it is: {time_str}\n\n"
        ]
        if mem_str:
            parts.append(mem_str)
        if brain_str:
            parts.append(brain_str)
        parts.append(sys_prompt)
        return "\n".join(parts)

    # ── Mode system: helpers ────────────────────────────────────────────

    def _mode_activated_message(self, mode: ChatMode) -> str:
        msgs = {
            ChatMode.NORMAL: "Modo NORMAL activado.",
            ChatMode.PLAN: (
                "━━━ 🎯 Modo PLAN activado ━━━\n"
                "Describí tu objetivo. Voy a investigar, proponer un plan, "
                "esperar tu aprobación, y ejecutarlo paso a paso.\n"
                "Usá /normal para volver al modo normal."
            ),
            ChatMode.ORCHESTRATE: (
                "━━━ 🧠 Modo ORCHESTRATE activado ━━━\n"
                "Dame un objetivo complejo. Lo divido en sub-tareas, las ejecuto "
                "en paralelo donde sea posible, y sintetizo los resultados.\n"
                "Usá /normal para volver al modo normal."
            ),
            ChatMode.REVIEW: (
                "━━━ 🔍 Modo REVIEW activado ━━━\n"
                "Decime qué archivos o código querés revisar. Voy a analizar, "
                "reportar issues (CRITICAL/WARNING/SUGGESTION) y ofrecer correcciones.\n"
                "Usá /normal para volver al modo normal."
            ),
        }
        m = msgs.get(mode, f"Modo {mode.value} activado.")
        self.ui.write_log(m)
        return m

    def _make_mode_message(self, role: str, content: str) -> Message:
        """Create a Message with mode context marker."""
        return Message(role=role, content=content)

    async def _mode_call(self,
                         prompt_override: str | None = None,
                         max_turns: int = 10) -> Message:
        """Call the provider with mode-specific system prompt injected.

        Instead of appending to the main _history, this builds a focused
        message chain: base mode context + mode prompt header + user text.
        The mode handlers manage their own history flow.
        """
        # Build a system message with the mode context
        mode_header = self.mode_manager.get_mode_prompt_header()
        mode_prompt = prompt_override or self.mode_manager.get_prompt() or ""

        sys_content = (
            f"{mode_header}\n"
            f"{mode_prompt}\n\n"
            f"[CORE IDENTITY]\n"
            f"{_load_system_prompt()}"
        )
        sys_msg = Message(role="system", content=sys_content)

        # Collect user messages from _history since last mode system message
        user_msgs = [m for m in self._history if m.role in ("user", "assistant", "tool")]

        messages = [sys_msg] + user_msgs

        # Route through SmartRouter for model selection
        last_user = next(
            (m.content for m in reversed(self._history) if m.role == "user"),
            "",
        )
        cfg = load_config()
        selected_prov = cfg.get("selected_provider", "gemini")
        new_model = get_model(selected_prov)
        routed_model = self.router.select(last_user, selected_prov, new_model)
        self.provider.model = routed_model
        if hasattr(self.provider, 'config') and hasattr(self.provider.config, 'model'):
            self.provider.config.model = routed_model

        return await self.provider.tool_chat_loop(
            messages=messages,
            tools=TOOL_DECLARATIONS,
            tool_implementations=TOOL_IMPLEMENTATIONS,
            max_turns=max_turns,
        )

    async def _route_by_mode(self, text: str) -> str | None:
        """Route message to the active mode handler."""
        from engine.modes import plan_mode, orchestrate_mode, review_mode

        handlers = {
            ChatMode.PLAN: plan_mode.handle,
            ChatMode.ORCHESTRATE: orchestrate_mode.handle,
            ChatMode.REVIEW: review_mode.handle,
        }
        handler = handlers.get(self.mode_manager.mode)
        if handler is None:
            self.ui.write_log(f"ERR: Unknown mode {self.mode_manager.mode}")
            return None

        try:
            result = await handler(self, text)
            if result:
                self.ui.write_log(result)
            return result
        except Exception as e:
            logger.exception("Mode handler error")
            err_msg = f"ERR en modo {self.mode_manager.mode.value}: {e}"
            self.ui.write_log(err_msg)
            return err_msg

    async def _voice_loop(self):
        logger.info("Starting microphone listener...")
        audio_queue = asyncio.Queue()
        
        def callback(indata, frames, time_info, status):
            if engine_stop.is_set() or getattr(self.ui, "muted", False) or self._is_playing_tts or getattr(self, '_is_processing_voice', False):
                return
            data = indata.tobytes()
            try:
                self.ui._win.hud.push_audio_chunk(data)
            except Exception:
                pass
            self._loop.call_soon_threadsafe(audio_queue.put_nowait, data)

        mic_cfg = self.cfg.get("audio_input_device")
        if isinstance(mic_cfg, int) and mic_cfg == 0:
            import platform
            if platform.system() == "Windows":
                mic_dev = None
            else:
                mic_dev = 0
        elif isinstance(mic_cfg, int):
            mic_dev = mic_cfg
        else:
            mic_dev = None

        try:
            try:
                stream = sd.InputStream(
                    samplerate=16000,
                    channels=1,
                    dtype="int16",
                    blocksize=1024,
                    callback=callback,
                    device=mic_dev,
                )
            except sd.PortAudioError as pa_err:
                if "Invalid sample rate" in str(pa_err) and mic_dev is not None:
                    fallback = find_fallback_device(mic_dev, "input", 16000, 1)
                    logger.warning(f"Mic device {mic_dev} doesn't support 16000Hz. Falling back to device index {fallback}.")
                    mic_dev = fallback
                    stream = sd.InputStream(
                        samplerate=16000,
                        channels=1,
                        dtype="int16",
                        blocksize=1024,
                        callback=callback,
                        device=mic_dev,
                    )
                else:
                    raise
            stream.start()
        except Exception as e:
            logger.error(f"Mic error: {e}")
            self.ui.write_log(f"ERR: No se pudo iniciar el micrófono: {e}")
            return

        logger.info("Microphone active and listening.")

        recording = False
        audio_buffer = []
        silence_counter = 0
        
        VAD_THRESHOLD = 0.02
        SILENCE_CHUNKS = 24  # ~1.5 seconds at 16000Hz

        try:
            while not engine_stop.is_set():
                try:
                    chunk = await asyncio.wait_for(audio_queue.get(), timeout=0.1)
                except asyncio.TimeoutError:
                    continue

                if self._is_playing_tts or getattr(self, '_is_processing_voice', False):
                    recording = False
                    audio_buffer.clear()
                    silence_counter = 0
                    continue

                import struct
                import math
                n = len(chunk) // 2
                if n == 0:
                    continue
                samples = struct.unpack(f"{n}h", chunk)
                rms = math.sqrt(sum(s * s for s in samples) / n) / 32768.0
                
                if rms > VAD_THRESHOLD:
                    if not recording:
                        recording = True
                        logger.info("Habla detectada. Grabando...")
                        self.ui.set_state("LISTENING")
                    audio_buffer.append(chunk)
                    silence_counter = 0
                else:
                    if recording:
                        audio_buffer.append(chunk)
                        silence_counter += 1
                        
                        if silence_counter >= SILENCE_CHUNKS:
                            logger.info("Silencio detectado. Procesando audio...")
                            recording = False
                            silence_counter = 0
                            
                            speech_data = b"".join(audio_buffer)
                            audio_buffer.clear()
                            
                            self._is_processing_voice = True
                            asyncio.create_task(self._handle_voice_turn(speech_data))
        except Exception as e:
            logger.error(f"Loop exception: {e}")
        finally:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass

    async def _handle_voice_turn(self, speech_data: bytes):
        if not speech_data or len(speech_data) < 3200:
            return

        cfg = load_config()
        selected_prov = cfg.get("selected_provider", "gemini")
        if selected_prov != "gemini" and not cfg.get("llm_active", True):
            return

        self.ui.set_state("THINKING")
        temp_in = "temp_input.wav"

        try:
            _save_pcm_to_wav(temp_in, speech_data, sample_rate=16000)

            stt_engine = self.cfg.get("stt_engine", "gemini")
            self.ui.write_log(f"🎙 Transcribiendo vía {stt_engine.upper()} STT...")
            transcription = await _transcribe_audio(temp_in, self.cfg)
            if not transcription or not transcription.strip():
                logger.info("Transcripción vacía. Ignorando.")
                if not getattr(self.ui, "muted", False):
                    self.ui.set_state("LISTENING")
                else:
                    self.ui.set_state("MUTED")
                return

            response_text = await self._process_message(transcription, from_voice=True)
            
            if response_text and not engine_stop.is_set():
                self._is_playing_tts = True
                self.ui.set_state("SPEAKING")
                
                tts_engine = self.cfg.get("tts_engine", "gemini")
                self.ui.write_log(f"🗣 Hablando vía {tts_engine.upper()} TTS...")
                cleaned_text = _clean_text_for_tts(response_text)
                
                if cleaned_text:
                    if tts_engine == "piper":
                        if not hasattr(self, 'piper_provider'):
                            from core.tts_piper import PiperTTSProvider
                            self.piper_provider = PiperTTSProvider()
                        await asyncio.to_thread(self.piper_provider.speak, cleaned_text, True)
                    else:
                        wav_bytes = await _synthesize_speech_in_memory(response_text, self.cfg)
                        if wav_bytes:
                            spk_cfg = self.cfg.get("audio_output_device")
                            import platform
                            if isinstance(spk_cfg, int) and spk_cfg in (0, 2) and platform.system() == "Windows":
                                spk_dev = None
                            elif isinstance(spk_cfg, int):
                                spk_dev = spk_cfg
                            else:
                                spk_dev = None
                                
                            vol = max(0, min(100, self.cfg.get("audio_volume", 80))) / 100.0
                            await asyncio.to_thread(_play_wav_file, wav_bytes, vol, spk_dev)
                    
        except Exception as e:
            logger.error(f"Voice turn exception: {e}")
            self.ui.write_log(f"ERR: Error en procesamiento de voz: {e}")
        finally:
            self._is_processing_voice = False
            self._is_playing_tts = False
            if not getattr(self.ui, "muted", False):
                self.ui.set_state("LISTENING")
            else:
                self.ui.set_state("MUTED")

            if os.path.exists(temp_in):
                try:
                    os.remove(temp_in)
                except Exception:
                    pass

    async def run(self):
        self._loop = asyncio.get_event_loop()
        prov_name = {"GeminiProvider": "Gemini", "OllamaProvider": "Ollama", "OpenRouterProvider": "OpenRouter", "LMStudioProvider": "LM Studio"}.get(self.provider.__class__.__name__, self.provider.__class__.__name__)
        model_name = getattr(self.provider.config, 'model', 'default')
        
        logger.info(f"{prov_name} provider started and server ready with model: {model_name}")
        self.ui.set_state("LISTENING")

        # Morning Briefing (once per startup)
        if not self._briefing_done:
            self._briefing_done = True
            cfg = load_config()
            if cfg.get("briefing_enabled", True):
                briefing = MorningBriefing(self, cfg)
                await briefing.send_greeting()
                asyncio.create_task(briefing._news_phase())
        
        if self.voice_enabled:
            logger.info(f"Listen started ({prov_name} Voice Wrapper)")
            self.ui.write_log(f"SYS: JARVIS online ({prov_name} - Modo de Voz). Habla para comunicarte.")
            asyncio.create_task(self._voice_loop())
        else:
            logger.info(f"Text mode started ({prov_name})")
            self.ui.write_log(f"SYS: JARVIS online ({prov_name}). Escribe un mensaje para comenzar.")

        while not engine_stop.is_set():
            await asyncio.sleep(1)

    async def stop(self):
        engine_stop.set()
