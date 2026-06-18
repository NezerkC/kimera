import flet as ft
from ui.theme import Theme as C
import time

from ui.components.sys_monitor import SysMonitor
from ui.components.activity_panel import ActivityPanel
from ui.components.settings_dialog import SettingsDialog
from ui.components.chat_bar import ChatBar

class DummyRoot:
    def __init__(self, app_runner):
        self._runner = app_runner
    def mainloop(self):
        self._runner()

class DummyHUD:
    def push_audio_chunk(self, chunk: bytes):
        pass

class JarvisUI:
    def __init__(self, face_path: str = None):
        self.face_path = face_path
        self.on_provider_changed = None
        self.on_text_command = None
        self.page: ft.Page = None
        self.root = DummyRoot(self._run_app)
        self.hud = DummyHUD()
        self._log_messages = []
        
        self.sys_monitor = SysMonitor()
        self.activity_panel = ActivityPanel()
        self._settings_dialog = None
        self.chat_bar = ChatBar()
        self.chat_log = ft.ListView(expand=True, spacing=4, auto_scroll=True)
        self.chat_input = ft.TextField(
            hint_text="Escribe un comando...", 
            expand=True,
            border_color=C.BORDER,
            focused_border_color=C.PRI,
            color=C.TEXT,
            on_submit=self._on_text_submit
        )

    def _run_app(self):
        ft.app(target=self._main)

    def _main(self, page: ft.Page):
        self.page = page
        page.title = "J.A.R.V.I.S — MARK XL (Flet)"
        page.theme_mode = ft.ThemeMode.DARK
        page.bgcolor = C.BG
        page.window_min_width = 820
        page.window_min_height = 580
        page.padding = 0

        # Load backlog messages
        for msg in self._log_messages:
            self._add_log_ui(msg)

        header = ft.Container(
            height=54,
            bgcolor=C.DARK,
            border=ft.Border(bottom=ft.BorderSide(1, C.BORDER_B)),
            padding=ft.Padding(left=16, top=0, right=16, bottom=0),
            content=ft.Row([
                ft.Text("MARK XL", color=C.ACC, size=11),
                ft.Container(expand=True),
                ft.Column([
                    ft.Text("J.A.R.V.I.S", size=20, weight=ft.FontWeight.BOLD, color=C.PRI),
                    ft.Text("Just A Rather Very Intelligent System", size=11, color=C.PRI_DIM)
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=0),
                ft.Container(expand=True),
                ft.IconButton(icon=ft.Icons.SETTINGS, icon_color=C.TEXT_MED, on_click=self._open_settings)
            ])
        )

        chat_console = ft.Column([
            self.chat_bar,
            ft.Container(
                bgcolor=C.PANEL,
                border_radius=8,
                padding=10,
                expand=True,
                content=self.chat_log
            ),
            ft.Row([
                self.chat_input,
                ft.IconButton(icon=ft.Icons.SEND, icon_color=C.PRI, on_click=lambda e: self._on_text_submit(e))
            ])
        ], expand=True, spacing=8)

        body = ft.Row([
            self.sys_monitor,
            ft.Container(
                expand=True,
                padding=16,
                content=ft.Column([
                    self.activity_panel,
                    ft.Divider(color=C.BORDER),
                    chat_console
                ], expand=True)
            )
        ], expand=True, spacing=0)

        # Wire ChatBar callbacks
        self.chat_bar.on_provider_changed = self._on_chatbar_provider
        self.chat_bar.on_model_changed = self._on_chatbar_model

        page.add(ft.Column([header, body], expand=True, spacing=0))
        page.update()
        self.chat_bar.refresh_config()

    def wait_for_api_key(self):
        time.sleep(1)

    def write_log(self, text: str):
        self._log_messages.append(text)
        if self.page:
            self._add_log_ui(text)
            try:
                self.page.update()
            except Exception:
                pass

    def _add_log_ui(self, text: str):
        color = C.TEXT_MED
        if text.startswith("SYS:"):
            color = C.ACC
        elif text.startswith("USER:"):
            color = C.GREEN
        elif text.startswith("JARVIS:"):
            color = C.PRI
        
        self.chat_log.controls.append(ft.Text(text, color=color, size=13))

    def set_activity_state(self, state: str):
        self.activity_panel.set_state(state)

    # ── ChatBar callbacks ─────────────────────────────────────────────────

    def _on_chatbar_provider(self, provider: str):
        from memory.config_manager import set_selected_provider
        set_selected_provider(provider)
        C.set_provider_theme(provider)
        if self.on_provider_changed:
            self.on_provider_changed(provider)
        # Update UI accent colors
        self.page.update()

    def _on_chatbar_model(self, model: str):
        provider = self.chat_bar._current_provider
        from memory.config_manager import set_model
        set_model(model, provider)
        if model and "pro" in model.lower():
            self.chat_bar.set_thinking("pro")
        else:
            self.chat_bar.set_thinking("normal")

    def _open_settings(self, e):
        if self._settings_dialog is None:
            self._settings_dialog = SettingsDialog(page=self.page)
        self._settings_dialog.open()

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
