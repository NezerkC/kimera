# SDD Design — flet-settings-chatbar

**Change:** `flet-settings-chatbar`
**Estado:** DESIGN
**Versión:** 1.0

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│  ui/flet_main.py (JarvisUI)                                  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ Header: [MARK XL] [J.A.R.V.I.S title] [⚙️ Settings]   │  │
│  ├──────────────────────┬─────────────────────────────────┤  │
│  │ SysMonitor           │ ActivityPanel                   │  │
│  │ (CPU/MEM/NET)        │ (IDLE/PENSANDO/LISTENING...)    │  │
│  │                      ├─────────────────────────────────┤  │
│  │                      │ ChatLog (ListView)              │  │
│  │                      │ (messages from engine)          │  │
│  │                      ├─────────────────────────────────┤  │
│  │                      │ ChatBar (ui/components/)        │  │
│  │                      │ [Provider▼][Model▼][Think▼]     │  │
│  │                      │ [Skills:N][MCP:●][🔊][🎤]      │  │
│  │                      ├─────────────────────────────────┤  │
│  │                      │ ChatInput + Send Button         │  │
│  └──────────────────────┴─────────────────────────────────┘  │
│                                                              │
│  ┌─ SettingsDialog (ft.AlertDialog) ───────────────────────┐ │
│  │  [API Keys][Servers][Models][Skills][MCP][Audio][Voice] │ │
│  │  ┌────────────────────────────────────────────────────┐ │ │
│  │  │ Tab content per spec                              │ │ │
│  │  └────────────────────────────────────────────────────┘ │ │
│  │  [Close]                                                │ │
│  └─────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

## Component Design

### C1 — SettingsDialog (ui/components/settings_dialog.py)

#### Class Structure
```python
class SettingsDialog:
    def __init__(self, ui: JarvisUI, page: ft.Page):
        self.ui = ui
        self.page = page
        self.config = load_config()  # loaded once on open
        self._build_tabs()
    
    def _build_tabs(self): ...
    def _tab_api_keys(self) -> ft.Tab: ...
    def _tab_local_servers(self) -> ft.Tab: ...
    def _tab_models(self) -> ft.Tab: ...
    def _tab_skills(self) -> ft.Tab: ...
    def _tab_mcp(self) -> ft.Tab: ...
    def _tab_audio(self) -> ft.Tab: ...
    def _tab_voice(self) -> ft.Tab: ...
    
    def _save(self, data: dict):
        save_config(data)
        self.config = load_config()  # refresh
```

#### Key Design Decisions
- **Modal overlay**: Flet `AlertDialog` no soporta `ft.Tabs` bien en todas las versiones. Si `AlertDialog` no funciona, usar un `ft.Container` full-screen con opacidad.
- **Self-saving fields**: Cada campo importante (API keys, URLs) tiene su propio botón Save para evitar perder datos.
- **Config refresh**: Después de save, recargar config para que otros tabs vean valores actualizados.
- **Skills operations**: Necesitan `SkillManager` singleton. Usar `SkillManager()` sin args para obtener la instancia.

### C2 — ChatBar (ui/components/chat_bar.py)

#### Class Structure
```python
class ChatBar(ft.Container):
    def __init__(self, ui: JarvisUI):
        self.ui = ui
        self.config = load_config()
        self._build()
    
    def _build(self):
        """Build horizontal row of controls."""
        self.provider_dd = ft.Dropdown(...)
        self.model_dd = ft.Dropdown(...)
        self.thinking_dd = ft.Dropdown(...)
        self.skills_badge = ft.Container(...)
        self.mcp_status = ft.Container(...)
        self.voice_btn = ft.IconButton(...)
        self.mute_btn = ft.IconButton(...)
        
        self.content = ft.Row([
            self.provider_dd,
            ft.VerticalDivider(),
            self.model_dd,
            ft.VerticalDivider(),
            self.thinking_dd,
            ft.Container(expand=True),
            self.skills_badge,
            self.mcp_status,
            self.voice_btn,
            self.mute_btn,
        ], alignment=ft.MainAxisAlignment.START)
    
    def refresh(self):
        """Reload config and update all controls."""
        self.config = load_config()
        self._update_provider_dd()
        self._update_model_dd()
        self._update_skills_badge()
        self._update_mcp_status()
    
    def _on_provider_changed(self, e):
        provider = e.control.value
        save_config({"selected_provider": provider})
        Theme.set_provider_theme(provider)
        if self.ui.on_provider_changed:
            self.ui.on_provider_changed(provider)
        self._update_model_dd()
    
    def _on_model_changed(self, e):
        model = e.control.value
        provider = self.config.get("selected_provider", "gemini")
        set_model(model, provider)
```

### C3 — Flet_main.py modifications

#### Chat input submit handler
```python
async def _on_text_submit(self, e):
    text = self.chat_input.value.strip()
    if not text:
        return
    self.write_log(f"USER: {text}")
    self.chat_input.value = ""
    await self.chat_input.focus_async()
    self.page.update()
    
    if self.on_text_command:
        self.set_activity_state("PENSANDO")
        self.on_text_command(text)
```

Note: `on_submit` en Flet puede ser un callable normal o async. Flet lo maneja internamente. Si no funciona como async, hay que usar `self.page.run_task(self._on_text_submit, e)`.

#### Settings gear icon handler
```python
# En header, cambiar el IconButton:
ft.IconButton(
    icon=ft.Icons.SETTINGS,
    icon_color=C.TEXT_MED,
    on_click=self._open_settings
)

# Método nuevo:
def _open_settings(self, e):
    if not hasattr(self, '_settings_dialog') or self._settings_dialog is None:
        from ui.components.settings_dialog import SettingsDialog
        self._settings_dialog = SettingsDialog(ui=self, page=self.page)
    self._settings_dialog.open()
```

## Model Mapping

### Thinking Level → Temperature
| Level | Temperature | Uso típico |
|-------|-------------|------------|
| Low | 0.9 | Creativo, brainstorming |
| Medium | 0.7 | Balanceado (default) |
| High | 0.4 | Preciso, código |
| Maximum | 0.1 | Determinístico, facts |

El thinking level se guarda en `config["thinking_level"]` y el engine lo leería para setear temperatura. Por ahora, se guarda en config para uso futuro; el engine actual usa hardcode 0.7.

### Provider Model Lists
```python
PROVIDER_MODEL_LISTS = {
    "gemini": [
        "gemini-2.5-pro-exp-03-25",
        "gemini-2.0-flash",
        "gemini-2.0-flash-exp",
        "gemini-1.5-pro",
        "gemini-1.5-flash",
    ],
    "openrouter": [
        "google/gemini-2.5-pro-exp-03-25:free",
        "google/gemma-4-31b-it:free",
        "nvidia/nemotron-3-super-120b-a12b:free",
        "meta-llama/llama-4-maverick:free",
        "deepseek/deepseek-chat:free",
        "qwen/qwen3-coder:free",
        "anthropic/claude-sonnet-4:free",
        "mistralai/mistral-small-3.1:free",
        "moonshotai/kimi-k2.6:free",
    ],
    "ollama": [
        "llama3.2",
        "llama3.1",
        "deepseek-r1:14b",
        "deepseek-r1:7b",
        "mistral",
        "qwen2.5",
        "codellama",
    ],
    "lmstudio": [
        "local-model",
    ],
}
```

## Theme Integration

El `ChatBar` debe aplicar los colores del provider activo:

```python
def _apply_provider_theme(self, provider: str):
    colors = PROVIDER_COLORS.get(provider, PROVIDER_COLORS["gemini"])
    self.provider_dd.color = colors["primary"]
    self.provider_dd.border_color = colors["primary"]
    self.update()
```

## Error Handling Strategy

| Error | UI Response |
|-------|-------------|
| save_config() fails | SnackBar rojo: "Error al guardar configuración" |
| Skill install fails from GitHub | SnackBar rojo con mensaje de error |
| MCP connection fails | Badge rojo en MCP status |
| Provider switch fails | Log + SnackBar: "Error al cambiar de proveedor" |
| Chat send without engine | Log: "SYS: Engine not ready" + IDLE state |
