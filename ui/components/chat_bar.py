"""MARK XL — Enhanced Chat Bar (Flet)

Provider/model selector, thinking level, skills/MCP status,
and voice toggles — sits below the activity panel, above the chat log.
"""

import flet as ft
from ui.theme import Theme as C, PROVIDER_COLORS


class ChatBar(ft.Container):
    """Contextual command bar with provider, model, thinking, and status toggles."""

    def __init__(self):
        super().__init__()
        self.bgcolor = C.CMD_BAR_BG
        self.border_radius = 8
        self.border = ft.Border(
            top=ft.BorderSide(1, C.CHIP_BORDER),
            bottom=ft.BorderSide(1, C.CHIP_BORDER),
        )
        self.padding = ft.Padding(left=8, top=6, right=8, bottom=6)

        # ── Callbacks ─────────────────────────────────────────────────────
        self.on_provider_changed = None
        self.on_model_changed = None
        self.on_thinking_changed = None
        self.on_voice_toggle = None
        self.on_mute_toggle = None

        # ── State ─────────────────────────────────────────────────────────
        self._config = {}
        self._current_provider = "gemini"
        self._thinking_level = "normal"
        self._voice_enabled = False
        self._muted = False
        self._skills_count = 0
        self._mcp_count = 0

        # ── Widgets (built in _build) ─────────────────────────────────────
        self.provider_dd = None
        self.model_dd = None
        self._thinking_btn = None
        self._skills_chip = None
        self._mcp_chip = None
        self._voice_btn = None
        self._mute_btn = None

        self._build()

    # ── Public API ────────────────────────────────────────────────────────

    def set_provider(self, provider: str):
        """Update provider selection and theme."""
        self._current_provider = provider
        if self.provider_dd:
            self.provider_dd.value = provider
        self._refresh_theme()
        self._load_models_for(provider)
        self.update()

    def set_model(self, model: str):
        if self.model_dd and model:
            self.model_dd.value = model
            self.update()

    def set_thinking(self, level: str):
        self._thinking_level = level
        self._update_thinking_btn()
        self.update()

    def set_skills_count(self, count: int):
        self._skills_count = count
        if self._skills_chip:
            self._skills_chip.content = self._make_skills_content()

    def set_mcp_count(self, count: int):
        self._mcp_count = count
        if self._mcp_chip:
            self._mcp_chip.content = self._make_mcp_content()

    def set_voice_enabled(self, enabled: bool):
        self._voice_enabled = enabled
        if self._voice_btn:
            self._voice_btn.icon = ft.Icons.MIC if enabled else ft.Icons.MIC_NONE
            self._voice_btn.icon_color = C.GREEN if enabled else C.TEXT_DIM

    def set_muted(self, muted: bool):
        self._muted = muted
        if self._mute_btn:
            self._mute_btn.icon = ft.Icons.VOLUME_UP if not muted else ft.Icons.VOLUME_OFF
            self._mute_btn.icon_color = C.GREEN if not muted else C.RED

    def refresh_config(self):
        """Reload config from disk and update widgets."""
        from memory.config_manager import load_config
        self._config = load_config()
        self._current_provider = self._config.get("selected_provider", "gemini")
        self._thinking_level = "pro" if self._config.get("model", "").startswith("gemini-2.5-pro") else "normal"
        if self.provider_dd:
            self.provider_dd.value = self._current_provider
        self._refresh_theme()
        self._load_models_for(self._current_provider)
        self.update()

    # ── Internal: build ───────────────────────────────────────────────────

    def _build(self):
        self.provider_dd = ft.Dropdown(
            width=130,
            height=36,
            text_size=12,
            value=self._current_provider,
            options=[
                ft.DropdownOption(key="gemini", text="Gemini"),
                ft.DropdownOption(key="ollama", text="Ollama"),
                ft.DropdownOption(key="openrouter", text="OpenRouter"),
                ft.DropdownOption(key="lmstudio", text="LM Studio"),
            ],
            on_select=self._on_provider_change,
            content_padding=ft.Padding(left=8, top=4, right=8, bottom=4),
            bgcolor=C.PANEL2,
            border_color=C.BORDER,
        )

        self.model_dd = ft.Dropdown(
            width=180,
            height=36,
            text_size=12,
            value="",
            options=[],
            on_select=self._on_model_change,
            editable=True,
            content_padding=ft.Padding(left=8, top=4, right=8, bottom=4),
            bgcolor=C.PANEL2,
            border_color=C.BORDER,
        )
        self._load_models_for(self._current_provider)

        self._thinking_btn = ft.Container(
            content=self._make_thinking_content(),
            padding=ft.Padding(left=8, top=4, right=8, bottom=4),
            border_radius=6,
            bgcolor=C.CHIP_BG,
            border=ft.Border.all(1, C.CHIP_BORDER),
            on_click=self._on_thinking_click,
        )

        self._skills_chip = ft.Container(
            content=self._make_skills_content(),
            padding=ft.Padding(left=8, top=4, right=8, bottom=4),
            border_radius=6,
            bgcolor=C.CHIP_BG,
            border=ft.Border.all(1, C.CHIP_BORDER),
        )

        self._mcp_chip = ft.Container(
            content=self._make_mcp_content(),
            padding=ft.Padding(left=8, top=4, right=8, bottom=4),
            border_radius=6,
            bgcolor=C.CHIP_BG,
            border=ft.Border.all(1, C.CHIP_BORDER),
        )

        self._voice_btn = ft.IconButton(
            icon=ft.Icons.MIC if self._voice_enabled else ft.Icons.MIC_NONE,
            icon_size=18,
            icon_color=C.GREEN if self._voice_enabled else C.TEXT_DIM,
            tooltip="Activar/Desactivar voz",
            on_click=self._on_voice_click,
        )

        self._mute_btn = ft.IconButton(
            icon=ft.Icons.VOLUME_UP if not self._muted else ft.Icons.VOLUME_OFF,
            icon_size=18,
            icon_color=C.GREEN if not self._muted else C.RED,
            tooltip="Silenciar/Activar sonido",
            on_click=self._on_mute_click,
        )

        self.content = ft.Row(
            controls=[
                self.provider_dd,
                self.model_dd,
                ft.VerticalDivider(width=1, color=C.BORDER),
                self._thinking_btn,
                ft.VerticalDivider(width=1, color=C.BORDER),
                self._skills_chip,
                self._mcp_chip,
                ft.Container(expand=True),
                self._voice_btn,
                self._mute_btn,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        self._refresh_theme()

    # ── Internal: content builders ────────────────────────────────────────

    def _make_thinking_content(self):
        label = "Rápido" if self._thinking_level == "normal" else "Profundo"
        return ft.Row([
            ft.Text(label, size=11, color=C.TEXT),
        ], spacing=4, alignment=ft.MainAxisAlignment.CENTER)

    def _update_thinking_btn(self):
        if self._thinking_btn:
            self._thinking_btn.content = self._make_thinking_content()

    def _make_skills_content(self):
        return ft.Row([
            ft.Text("Skills", size=11, weight=ft.FontWeight.BOLD, color=C.ACC),
            ft.Text(f"({self._skills_count})", size=11, color=C.TEXT_MED),
        ], spacing=2, alignment=ft.MainAxisAlignment.CENTER)

    def _make_mcp_content(self):
        return ft.Row([
            ft.Text("MCP", size=11, weight=ft.FontWeight.BOLD, color=C.PRI),
            ft.Text(f"({self._mcp_count})", size=11, color=C.TEXT_MED),
        ], spacing=2, alignment=ft.MainAxisAlignment.CENTER)

    # ── Internal: event handlers ──────────────────────────────────────────

    def _on_provider_change(self, e):
        provider = e.control.value
        self._current_provider = provider
        C.set_provider_theme(provider)
        self._refresh_theme()
        self._load_models_for(provider)
        if self.on_provider_changed:
            self.on_provider_changed(provider)
        self.update()

    def _on_model_change(self, e):
        model = e.control.value
        if model and self.on_model_changed:
            self.on_model_changed(model)

    def _on_thinking_click(self, e):
        self._thinking_level = "pro" if self._thinking_level == "normal" else "normal"
        self._update_thinking_btn()
        if self.on_thinking_changed:
            self.on_thinking_changed(self._thinking_level)
        self.update()

    def _on_voice_click(self, e):
        self._voice_enabled = not self._voice_enabled
        self.set_voice_enabled(self._voice_enabled)
        if self.on_voice_toggle:
            self.on_voice_toggle(self._voice_enabled)

    def _on_mute_click(self, e):
        self._muted = not self._muted
        self.set_muted(self._muted)
        if self.on_mute_toggle:
            self.on_mute_toggle(self._muted)

    # ── Internal: helpers ─────────────────────────────────────────────────

    def _refresh_theme(self):
        info = PROVIDER_COLORS.get(self._current_provider, PROVIDER_COLORS["gemini"])
        acc_color = info.get("primary", C.PRI)
        self.provider_dd.focused_border_color = acc_color
        self.model_dd.focused_border_color = acc_color

    def _load_models_for(self, provider: str):
        model_key = f"model_{provider}"
        saved_model = self._config.get(model_key, self._config.get("model", ""))

        default_models = {
            "gemini": ["gemini-2.5-pro-exp-03-25", "gemini-2.0-flash", "gemini-2.0-flash-exp",
                       "gemini-1.5-pro", "gemini-1.5-flash"],
            "ollama": ["llama3.2", "llama3.1", "deepseek-r1:14b", "deepseek-r1:7b",
                       "mistral", "qwen2.5", "codellama"],
            "openrouter": ["google/gemini-2.5-pro-exp-03-25:free", "google/gemma-4-31b-it:free",
                          "nvidia/nemotron-3-super-120b-a12b:free", "meta-llama/llama-4-maverick:free",
                          "deepseek/deepseek-chat:free", "qwen/qwen3-coder:free",
                          "moonshotai/kimi-k2.6:free"],
            "lmstudio": ["local-model"],
        }
        options = [ft.DropdownOption(key=m, text=m) for m in default_models.get(provider, [])]
        self.model_dd.options = options
        self.model_dd.value = saved_model if saved_model in [o.key for o in options] else ""
