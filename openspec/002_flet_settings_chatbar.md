# SDD: Flet UI — Settings Dialog & Enhanced Chat Bar

**Change:** `flet-settings-chatbar`
**Estado:** PROPUESTA
**Versión:** 1.0

---

## 1. Business Problem & Current Gap

La migración de PyQt6 a Flet dejó dos desconexiones críticas:

1. **Settings (⚙️)**: El ícono de configuración en el header no tiene handler. El usuario no puede configurar API keys, seleccionar proveedor, gestionar modelos, skills, MCP servers, ni ajustes de audio desde la UI. Todo el config system (`memory/config_manager.py`) está funcional pero invisible.

2. **Chat Input**: Enviar un mensaje produce:
   - `RuntimeWarning: coroutine 'FormFieldControl.focus' was never awaited` (bug async)
   - El callback `on_text_command(text)` nunca se ejecuta (línea 140: `pass # TODO`)
   - El mensaje no llega al engine (`JarvisChat`)

Además, la interfaz no expone controles rápidos para:
- Cambiar de proveedor/modelo activo
- Ver estado de skills cargadas
- Ver estado de conexiones MCP
- Ajustar nivel de pensamiento del modelo

## 2. Target Users & Scenarios

### Usuario avanzado / power user
- Quiere cambiar de proveedor (de OpenRouter a Ollama local) sin reiniciar
- Necesita configurar API keys nuevas
- Quiere instalar/remover skills desde GitHub
- Quiere ver qué skills están activas

### Usuario desarrollador
- Quiere conectar MCP servers custom
- Quiere ver el estado de integraciones
- Quiere ajustar temperatura, max tokens, thinking level

### Usuario daily driver
- Quiere silenciar/mute la voz
- Quiere ajustar volumen
- Quiere ver rápido qué modelo está activo

## 3. Product Outcomes & Non-Goals

### Outcomes
- ⚙️ Settings modal funcional con tabs organizados
- ✅ Chat input envía mensajes al engine correctamente
- 🔧 Chat bar con controles rápidos: provider, modelo, thinking level, skills/MCP status
- 💾 Todos los cambios de config persisten en `api_keys.json`
- 🎨 Coherencia visual cyberpunk HUD

### Non-Goals
- No se migran funcionalidades de PyQt6 que ya no aplican (DropZone, QLineEdit)
- No se toca el engine de chat (solo se conecta el callback)
- No se migran voice controls de PyQt6 (se reimplementan limpios en Flet)
- No se toca `services/`, `providers/`, `engine/`, `tools/` (solo UI)

## 4. Feature Specifications

### F1 — Settings Dialog (`ui/components/settings_dialog.py`)
Modal con `ft.Tabs` que contiene:

#### Tab 1: API Keys
- `ft.TextField` para Gemini API Key (password=True, can_reveal=True)
- `ft.TextField` para OpenRouter API Key (password=True, can_reveal=True)
- Botón "Save Keys" → llama a `save_config({"gemini_api_key": ..., "openrouter_api_key": ...})`
- Feedback visual de guardado (snackbar)

#### Tab 2: Local Servers
- `ft.TextField` para Ollama URL (default: http://localhost:11434)
- `ft.TextField` para LM Studio URL (default: http://localhost:1234)
- `ft.TextField` para LM Studio Port (default: 1234)
- `ft.Switch` para LM Studio Auto-Launch
- Botón "Save"

#### Tab 3: Models
- `ft.Dropdown` para modelo Gemini
- `ft.Dropdown` para modelo Ollama
- `ft.Dropdown` para modelo OpenRouter
- `ft.Dropdown` para modelo LM Studio
- Cargados desde `config/api_keys.json` (model_gemini, model_ollama, etc.)
- Opción editable para escribir modelo custom

#### Tab 4: Skills
- Lista de skills instaladas con nombre y estado
- `ft.TextField` para URL de GitHub + botón "Install"
- Botón "Remove" por skill
- Botón "Refresh" (re-scan)

#### Tab 5: MCP Servers
- Lista de servidores configurados (nombre, comando)
- Botón "Add Server": abre sub-diálogo con campos Name, Command, Args
- Botón "Remove" por servidor
- Estado de conexión (conectado/desconectado)

#### Tab 6: Audio
- `ft.Dropdown` para STT Engine (gemini / whisper)
- `ft.TextField` para Whisper Path
- `ft.TextField` para Whisper Model Path
- `ft.Dropdown` para TTS Engine (gemini / piper)
- `ft.TextField` para Piper Path
- `ft.TextField` para Piper Model Path

#### Tab 7: Voice
- `ft.Slider` para volumen (0-100)
- `ft.Switch` para Voice Wrapper (on/off)
- `ft.Dropdown` para audio input device
- `ft.Dropdown` para audio output device

### F2 — Chat Fixes (`ui/flet_main.py`)

#### F2.1 — Fix async focus
```python
# ANTES (bug)
self.chat_input.focus()

# DESPUÉS (fix)
await self.chat_input.focus_async()
```

#### F2.2 — Connect on_text_command callback
```python
# ANTES (TODO)
if self.on_text_command:
    pass # TODO: Connect to backend logic

# DESPUÉS
if self.on_text_command:
    self.set_activity_state("PENSANDO")
    self.on_text_command(text)
```

#### F2.3 — Restore IDLE after response
El engine (`JarvisChat.run`) llama a `self.ui.set_state("LISTENING")` después de procesar. Como el callback es síncrono (dispara un `asyncio.run_coroutine_threadsafe`), el estado se maneja solo. Pero para dar feedback visual inmediato, el `_on_text_submit` debe setear "PENSANDO" antes de llamar al callback.

### F3 — Enhanced Chat Bar (`ui/components/chat_bar.py`)

Nuevo componente debajo del log y arriba del input, que contiene:

#### F3.1 — Provider Selector
- `ft.Dropdown` con los 4 providers (Gemini, OpenRouter, Ollama, LM Studio)
- Al cambiar: actualiza `selected_provider` en config y cambia el theme via `Theme.set_provider_theme()`
- El color del dropdown refleja el provider activo

#### F3.2 — Model Selector
- `ft.Dropdown` que se actualiza según el provider seleccionado
- Lee `model_{provider}` de config
- Al cambiar: guarda en config vía `set_model()`

#### F3.3 — Thinking Level
- `ft.Dropdown` con opciones: Low, Medium, High, Maximum
- Se traduce a temperatura del modelo (0.9, 0.7, 0.4, 0.1)
- Persiste en `config["thinking_level"]`

#### F3.4 — Skills Status
- `ft.Container` con ícono + badge numérico de skills cargadas
- Al click: muestra tooltip con lista de skills activas

#### F3.5 — MCP Status
- `ft.Container` con ícono + indicador verde/rojo de conexión
- Al click: muestra tooltip con servidores MCP conectados

#### F3.6 — Voice Wrapper Toggle
- `ft.IconButton` con ícono de volumen/altavoz
- Toggle `voice_wrapper_enabled` en config

#### F3.7 — Mute Toggle
- `ft.IconButton` con ícono de micrófono
- Toggle `muted` en ui

## 5. Acceptance Criteria

1. **AC1**: Hacer click en ⚙️ abre el settings modal con 7 tabs funcionales
2. **AC2**: Guardar API keys en settings → se persisten en `api_keys.json` encriptadas
3. **AC3**: Guardar URL de servidor local → se persiste y el engine la usa al reconectar
4. **AC4**: Skills tab lista skills instaladas, permite instalar desde GitHub URL
5. **AC5**: MCP tab muestra servidores configurados
6. **AC6**: Escribir en el chat y enviar → el texto se envía al engine (no más `RuntimeWarning`)
7. **AC7**: El activity panel cambia a "PENSANDO" al enviar mensaje
8. **AC8**: El provider dropdown cambia el provider activo y el color del theme
9. **AC9**: El model dropdown muestra el modelo del provider activo
10. **AC10**: Skills badge muestra el número de skills cargadas

## 6. Edge Cases & Risks

### Edge Cases
- **API keys vacías**: mostrar placeholder "No configurada" y warning visual
- **Provider sin key/config**: deshabilitar opciones que dependen de él
- **Skills sin install**: mostrar "No hay skills instaladas"
- **MCP servers sin config**: mostrar "No hay servidores MCP configurados"
- **Provider switch con mensaje en curso**: el engine handlea restart vía `engine_restart.set()`
- **Focus bug en diferentes plataformas**: `focus_async()` es el estándar Flet para corrutinas

### Risks
- **R1**: Flet `AlertDialog` con tabs puede ser complejo de anidar → mitigación: usar overlay full-screen en vez de AlertDialog si es necesario
- **R2**: El provider switch requiere restart del engine → puede tomar segundos, mostrar loading
- **R3**: Skills system puede fallar si GitHub no responde → mostrar error amigable
- **R4**: MCP connections pueden fallar → mostrar estado "disconnected" con color rojo

## 7. Dependencies
- `memory/config_manager.py` (save_config, load_config, set_model, get_model)
- `ui/theme.py` (Theme.set_provider_theme, PROVIDER_COLORS)
- `services/skills/manager.py` (SkillManager)
- `services/mcp/integration.py` (_mcp_manager)
- `providers/__init__.py` (PROVIDER_REGISTRY)
