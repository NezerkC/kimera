# SDD Specs — flet-settings-chatbar

**Change:** `flet-settings-chatbar`
**Estado:** SPECS
**Versión:** 1.0

---

## SC1 — Settings Dialog

### ui/components/settings_dialog.py

```python
class SettingsDialog(ft.AlertDialog):
    """Full-screen overlay modal with 7 configuration tabs."""
```

#### Tab: API Keys
| Campo | Tipo | Default | Binding |
|-------|------|---------|---------|
| Gemini Key | TextField(password=True) | `config["gemini_api_key"]` | `save_config({"gemini_api_key": value})` |
| OpenRouter Key | TextField(password=True) | `config["openrouter_api_key"]` | `save_config({"openrouter_api_key": value})` |
| Save Button | ElevatedButton | - | Save both keys, show SnackBar |

#### Tab: Local Servers
| Campo | Tipo | Default | Binding |
|-------|------|---------|---------|
| Ollama URL | TextField | `http://localhost:11434` | `save_config({"ollama_url": value})` |
| LM Studio URL | TextField | `http://localhost:1234` | `save_config({"lmstudio_url": value})` |
| LM Studio Port | TextField | `1234` | `save_config({"lmstudio_port": value})` |
| Auto-launch | Switch | True | `save_config({"lmstudio_auto_launch": value})` |

#### Tab: Models
| Campo | Tipo | Default | Binding |
|-------|------|---------|---------|
| Gemini Model | Dropdown (editable) | `config["model_gemini"]` | `set_model(value, "gemini")` |
| Ollama Model | Dropdown (editable) | `config["model_ollama"]` | `set_model(value, "ollama")` |
| OpenRouter Model | Dropdown (editable) | `config["model_openrouter"]` | `set_model(value, "openrouter")` |
| LM Studio Model | Dropdown (editable) | `config["model_lmstudio"]` | `set_model(value, "lmstudio")` |

Dropdown options para Gemini: gemini-2.0-flash-exp, gemini-2.0-flash, gemini-1.5-pro, etc.
Dropdown options para OpenRouter: se cargan de una lista predefinida de modelos gratuitos y populares.

#### Tab: Skills
| Elemento | Tipo | Comportamiento |
|----------|------|----------------|
| ListView | Column dinámica | Muestra skills instaladas: nombre + botón Remove |
| GitHub URL | TextField | Input para URL de repo |
| Install Button | ElevatedButton | Llama a `skill_manager.install_skill(url)` |
| Refresh Button | IconButton | Llama a `skill_manager.scan_and_load()` |

#### Tab: MCP Servers
| Elemento | Tipo | Comportamiento |
|----------|------|----------------|
| ListView | Column dinámica | Muestra servidores configurados con estado |
| Add Button | ElevatedButton | Abre sub-diálogo: Name, Command, Args fields |
| Remove Button | IconButton por item | Elimina server de `config["mcp_servers"]` |

#### Tab: Audio
| Campo | Tipo | Default | Binding |
|-------|------|---------|---------|
| STT Engine | Dropdown | gemini / whisper | `save_config({"stt_engine": value})` |
| Whisper Path | TextField | `config["whisper_path"]` | `save_config({"whisper_path": value})` |
| Whisper Model | TextField | `config["whisper_model"]` | `save_config({"whisper_model": value})` |
| TTS Engine | Dropdown | gemini / piper | `save_config({"tts_engine": value})` |
| Piper Path | TextField | `config["piper_path"]` | `save_config({"piper_path": value})` |
| Piper Model | TextField | `config["piper_model"]` | `save_config({"piper_model": value})` |

#### Tab: Voice
| Campo | Tipo | Default | Binding |
|-------|------|---------|---------|
| Volume | Slider (0-100) | `config["audio_volume"]` | `save_config({"audio_volume": value})` |
| Voice Wrapper | Switch | `config["voice_wrapper_enabled"]` | `save_config({"voice_wrapper_enabled": value})` |
| Input Device | Dropdown | `config["audio_input_device"]` | `save_config({"audio_input_device": value})` |
| Output Device | Dropdown | `config["audio_output_device"]` | `save_config({"audio_output_device": value})` |

### Behavior
- Dialog es `ft.AlertDialog` con `content=ft.Tabs(...)`
- Se abre desde el gear icon en header: `self.settings_dialog = SettingsDialog(ui=self)`, `page.dialog = self.settings_dialog`, `self.settings_dialog.open = True`
- Cada tab tiene su propio botón Save (o se auto-guarda on_change)
- SnackBar feedback: "Configuración guardada" en verde
- Error handling: si save_config falla, mostrar SnackBar rojo

---

## SC2 — Chat Fixes

### ui/flet_main.py — _on_text_submit method

```python
async def _on_text_submit(self, e):
    text = self.chat_input.value.strip()
    if not text:
        return
    self.write_log(f"USER: {text}")
    self.chat_input.value = ""
    await self.chat_input.focus_async()  # FIX: await the coroutine
    self.page.update()
    
    if self.on_text_command:
        self.set_activity_state("PENSANDO")
        self.on_text_command(text)  # FIX: actually call it
```

Note: `_on_text_submit` debe ser async y el `on_submit` callback debe manejarlo. En Flet, `on_submit` puede ser async si la función es async.

### Event handler registration
```python
self.chat_input = ft.TextField(
    ...
    on_submit=self._on_text_submit  # ya está, pero ahora es async
)
```

---

## SC3 — Enhanced Chat Bar

### ui/components/chat_bar.py

```python
class ChatBar(ft.Container):
    """Command bar with provider selector, model, thinking level, skills/MCP status."""
    
    def __init__(self, ui: JarvisUI):
        self.ui = ui
        # Provider dropdown
        # Model dropdown
        # Thinking level dropdown
        # Skills badge
        # MCP status
        # Voice toggle
        # Mute toggle
```

### Layout (Row, horizontal)
```
[Provider ▼] [Model ▼] [Thinking ▼] | [Skills: 3 ⚡] [MCP: ●] | [🔊] [🎤]
```

Provider dropdown: 4 options, color-coded per PROVIDER_COLORS
Model dropdown: model list per provider, editable
Thinking: Low / Medium / High / Maximum → maps to temperature values

### Provider Switch Behavior
1. User selects new provider from dropdown
2. Save `selected_provider` to config
3. Call `Theme.set_provider_theme(provider_name)`
4. Call `self.ui.on_provider_changed(provider_name)` → triggers engine restart
5. Update model dropdown to show models for new provider
6. Show SnackBar: "Switching to {provider_name}..."

---

## Data Flow Summary

```
User clicks ⚙️ → SettingsDialog opens → User edits fields → save_config() → api_keys.json
User types message → _on_text_submit() → on_text_command(text) → JarvisChat._on_text_command() → _process_message() → provider.tool_chat_loop()
User changes provider → ChatBar.on_change → save_config() → on_provider_changed() → engine_restart
```
