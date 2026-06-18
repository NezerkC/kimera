# SDD Tasks — flet-settings-chatbar

**Change:** `flet-settings-chatbar`
**Estado:** TASKS
**Versión:** 1.0

---

## Task Overview

| # | Descripción | Archivos | Deps |
|---|-------------|----------|------|
| T1 | Fix async focus bug in chat input | `ui/flet_main.py` | — |
| T2 | Connect on_text_command callback | `ui/flet_main.py` | T1 |
| T3 | Create SettingsDialog component | `ui/components/settings_dialog.py` | — |
| T4 | Connect gear icon to SettingsDialog | `ui/flet_main.py` | T3 |
| T5 | Create ChatBar component | `ui/components/chat_bar.py` | — |
| T6 | Integrate ChatBar into JarvisUI | `ui/flet_main.py` | T5 |
| T7 | Provider switch flow (theme + engine restart) | `ui/flet_main.py`, `ui/components/chat_bar.py` | T5 |
| T8 | Verify and test | `ui/flet_main.py` (run check) | T1-T7 |

---

## T1 — Fix async focus bug

**File**: `ui/flet_main.py`
**Location**: `_on_text_submit` method (or equivalent handler), line ~135

**Change**:
```python
# ANTES:
self.chat_input.focus()

# DESPUÉS:
await self.chat_input.focus_async()
```

**Also**: Ensure the method signature is `async def` and `self.page.update()` is called after. The `on_submit` handler must be async.

**Verification**: Run the app, type a message, press Enter → no `RuntimeWarning: coroutine 'FormFieldControl.focus' was never awaited`.

---

## T2 — Connect on_text_command callback

**File**: `ui/flet_main.py`
**Location**: `_on_text_submit`, after sending, line ~140

**Change**:
```python
# ANTES:
if self.on_text_command:
    pass  # TODO
    self.write_log("SYS: Command handler not connected")

# DESPUÉS:
if self.on_text_command:
    self.set_activity_state("PENSANDO")
    self.on_text_command(text)
```

**Also**: Add `self.write_log(f"USER: {text}")` before calling the callback.

**Verification**: Type a message → log shows "USER: message", activity panel shows "PENSANDO", engine receives and processes the message.

---

## T3 — Create SettingsDialog component

**File**: `ui/components/settings_dialog.py` (NEW)

**Structure**:
- `class SettingsDialog` with full-screen overlay containing 7 tabs
- Each tab is a separate builder method
- Config loaded once via `load_config()` on open, written via `save_config()`

**Tabs**: API Keys (masked fields), Local Servers (URLs + switch), Models (dropdowns per provider), Skills (list + install/remove), MCP Servers (list + add/remove), Audio (STT/TTS engine selectors + paths), Voice (volume slider + switches)

**Functions to implement**:
- `__init__(self, ui, page)`
- `_build_tabs(self)` → returns `ft.Tabs`
- `_tab_api_keys(self)` → `ft.Tab`
- `_tab_local_servers(self)` → `ft.Tab`
- `_tab_models(self)` → `ft.Tab`
- `_tab_skills(self)` → `ft.Tab`
- `_tab_mcp(self)` → `ft.Tab`
- `_tab_audio(self)` → `ft.Tab`
- `_tab_voice(self)` → `ft.Tab`
- `open(self)` → sets page.dialog and opens
- `close(self)` → closes dialog

**Behavior**: Each change triggers `save_config()` directly. Close button calls `close()`.

---

## T4 — Connect gear icon to SettingsDialog

**File**: `ui/flet_main.py`

**Changes**:
1. Add `from ui.components.settings_dialog import SettingsDialog` import
2. Add `self._settings_dialog: SettingsDialog | None = None` in `__init__`
3. Add `_open_settings(self, e)` method that creates/opens SettingsDialog
4. Change the gear IconButton's `on_click` to `self._open_settings`

**Verification**: Click ⚙️ → Settings modal opens with 7 tabs.

---

## T5 — Create ChatBar component

**File**: `ui/components/chat_bar.py` (NEW)

**Structure**:
```python
class ChatBar(ft.Container):
    def __init__(self, ui: JarvisUI):
        super().__init__()
        self.ui = ui
        self.config = load_config()
        self._build()
    
    def _build(self):
        # Row with: Provider, Model, Thinking, skills badge, MCP status, voice, mute
        pass
    
    def refresh(self):
        self.config = load_config()
        # Update all controls from config
        pass
    
    def _on_provider_changed(self, e):
        # Save provider, update theme, trigger restart
        pass
    
    def _on_model_changed(self, e):
        # Save model for current provider
        pass
```

**Controls to build**:
- `ft.Dropdown` for provider (4 options, with color coding)
- `ft.Dropdown` for model (editable, populated per provider)
- `ft.Dropdown` for thinking level (Low/Medium/High/Maximum)
- `ft.Container` for skills badge (icon + count, click shows tooltip)
- `ft.Container` for MCP status (icon + green/red dot)
- `ft.IconButton` for voice wrapper toggle
- `ft.IconButton` for mute toggle

**Provider model lists**: Use `PROVIDER_MODEL_LISTS` dict from design document.

**Imports needed**: `from memory.config_manager import load_config, save_config, set_model, get_model`, `from ui.theme import Theme, PROVIDER_COLORS`

---

## T6 — Integrate ChatBar into JarvisUI

**File**: `ui/flet_main.py`

**Changes**:
1. Replace the direct ChatInput row with a Column containing ChatBar + ChatInput
2. Import `from ui.components.chat_bar import ChatBar`
3. Build ChatBar after ActivityPanel and before ChatInput
4. Wire ChatBar to state/engine

**Layout structure**:
```python
# En vez de solo self.chat_input en un Row:
self.chat_bar = ChatBar(ui=self)
self.chat_input = ft.TextField(...)

self.chat_input_row = ft.Row([
    self.chat_input,
    self.send_btn
])

self.content = ft.Column([
    self.header,
    ft.Row([self.sys_monitor, self.main_col], expand=True),
    self.chat_bar,           # NEW
    self.chat_input_row,     # WAS: just input row
])
```

**Verification**: ChatBar appears below chat log, controls are interactive.

---

## T7 — Provider switch flow

**File**: `ui/components/chat_bar.py`, `ui/flet_main.py`

**Flow when provider changes**:
1. `ChatBar._on_provider_changed` fires
2. Save `selected_provider` to config
3. Call `Theme.set_provider_theme(provider)` 
4. Update model dropdown with models for new provider
5. Call `self.ui.on_provider_changed(provider)` to trigger engine restart
6. Show SnackBar: "Switching to {provider}..."

**In JarvisUI**: Add `on_provider_changed` callback attribute and wire it.

---

## T8 — Verify & Test

**Actions**:
1. Run `python main.py` (or `python ui/flet_main.py` if runnable standalone)
2. Test each acceptance criteria from specs:
   - AC1: ⚙️ opens settings modal
   - AC2: Save API keys persists
   - AC6: Chat sends to engine (no RuntimeWarning)
   - AC8: Provider dropdown changes provider and theme
   - AC9: Model dropdown shows models per provider
   - AC10: Skills badge shows count
3. Check console for warnings/errors

---

## Review Workload Forecast

- Estimated changed lines: ~450 (settings_dialog.py ~200, chat_bar.py ~150, flet_main.py ~100)
- New files: 2 (settings_dialog.py, chat_bar.py)
- Modified files: 1 (flet_main.py)
- **400-line budget risk**: Moderate (~50 over)
- **Chained PRs**: Not strictly needed given 800-line budget (user chose D2)
- **Decision**: Continue as single batch with `size:moderate`
