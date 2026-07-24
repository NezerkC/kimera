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
        self._active_file_path = None
        self._load_file_fn = None
        self._tabs_control = None
        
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

        # --- EDITOR DE CÓDIGO ---
        from pathlib import Path
        from memory.config_manager import BASE_DIR
        
        file_tree = ft.ListView(expand=True, spacing=2)
        current_file_label = ft.Text("Selecciona un archivo del explorador", color=C.TEXT_DIM, size=13)
        
        code_field = ft.TextField(
            multiline=True,
            min_lines=15,
            expand=True,
            text_style=ft.TextStyle(font_family="Consolas", size=12),
            bgcolor=C.PANEL,
            border_color=C.BORDER,
            focused_border_color=C.PRI,
            color=C.TEXT,
            hint_text="Contenido del archivo..."
        )

        def load_file(file_path: Path):
            self._active_file_path = file_path
            try:
                current_file_label.value = f"📂 Editando: {file_path.relative_to(BASE_DIR)}"
            except Exception:
                current_file_label.value = f"📂 Editando: {file_path.name}"
            try:
                content = file_path.read_text(encoding="utf-8")
                code_field.value = content
            except UnicodeDecodeError:
                code_field.value = "⚠️ Archivo binario o formato no soportado."
            except Exception as ex:
                code_field.value = f"⚠️ Error al abrir archivo: {ex}"
            page.update()

        self._load_file_fn = load_file

        def save_file(e):
            if not self._active_file_path:
                return
            try:
                self._active_file_path.write_text(code_field.value, encoding="utf-8")
                page.snack_bar = ft.SnackBar(
                    content=ft.Text(f"✅ Guardado: {self._active_file_path.name}", color="#fff"),
                    bgcolor=C.GREEN,
                    duration=1500
                )
                page.snack_bar.open = True
                page.update()
            except Exception as ex:
                page.snack_bar = ft.SnackBar(
                    content=ft.Text(f"❌ Error al guardar: {ex}", color="#fff"),
                    bgcolor=C.RED,
                    duration=2000
                )
                page.snack_bar.open = True
                page.update()

        def discard_changes(e):
            if self._active_file_path:
                load_file(self._active_file_path)

        def refresh_file_tree():
            file_tree.controls.clear()
            exclude_dirs = {".git", ".venv", "__pycache__", "build", "dist", ".pytest_cache", ".pytest_tmp", ".pytest_tmp2"}
            
            def scan_dir(d: Path, depth: int):
                if depth > 3:
                    return
                try:
                    for item in sorted(d.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                        if item.name in exclude_dirs or item.name.startswith(".") or item.name.startswith("_"):
                            continue
                        if item.is_dir():
                            scan_dir(item, depth + 1)
                        else:
                            def make_click_handler(path):
                                return lambda e: load_file(path)
                                
                            indent_prefix = "  " * (depth - 1)
                            file_tree.controls.append(
                                ft.Container(
                                    content=ft.Text(f"{indent_prefix}📄 {item.name}", size=12, color=C.TEXT_MED),
                                    padding=ft.padding.symmetric(vertical=4, horizontal=8),
                                    bgcolor=ft.Colors.TRANSPARENT,
                                    border_radius=4,
                                    on_click=make_click_handler(item),
                                    hover_color=C.PANEL2
                                )
                            )
                except Exception:
                    pass
            scan_dir(BASE_DIR, 1)
            page.update()

        refresh_file_tree()

        editor_console = ft.Column([
            ft.Row([
                current_file_label,
                ft.Container(expand=True),
                ft.ElevatedButton("💾 Guardar", on_click=save_file, color=C.DARK, bgcolor=C.PRI),
                ft.ElevatedButton("🧹 Descartar", on_click=discard_changes, color=C.TEXT, bgcolor=C.PANEL2)
            ], spacing=10),
            code_field
        ], expand=True, spacing=8)

        editor_tab_content = ft.Row([
            ft.Container(
                width=220,
                bgcolor=C.PANEL,
                border_radius=8,
                padding=10,
                content=ft.Column([
                    ft.Row([
                        ft.Text("🗂️ Archivos", weight=ft.FontWeight.BOLD, color=C.PRI),
                        ft.Container(expand=True),
                        ft.IconButton(ft.Icons.REFRESH, icon_size=16, icon_color=C.PRI, on_click=lambda e: refresh_file_tree())
                    ]),
                    ft.Divider(height=4, color=C.BORDER),
                    file_tree
                ], expand=True)
            ),
            ft.Container(
                expand=True,
                bgcolor=C.DARK,
                border_radius=8,
                padding=10,
                content=editor_console
            )
        ], expand=True, spacing=8)

        tabs = ft.Tabs(
            length=2,
            selected_index=0,
            animation_duration=300,
            expand=True,
            content=ft.Column(
                expand=True,
                controls=[
                    ft.TabBar(
                        tabs=[
                            ft.Tab(label="💬 Asistente"),
                            ft.Tab(label="📝 Editor de Código")
                        ]
                    ),
                    ft.TabBarView(
                        expand=True,
                        controls=[
                            chat_console,
                            editor_tab_content
                        ]
                    )
                ]
            )
        )
        self._tabs_control = tabs

        body = ft.Row([
            self.sys_monitor,
            ft.Container(
                expand=True,
                padding=16,
                content=ft.Column([
                    self.activity_panel,
                    ft.Divider(color=C.BORDER),
                    tabs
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
        if not text.startswith("USER:") and not text.startswith("You:"):
            self._hide_typing()
        self._log_messages.append(text)
        if self.page:
            self._add_log_ui(text)
            try:
                self.page.update()
            except Exception:
                pass

    def _show_typing(self):
        if not hasattr(self, "_typing_indicator"):
            import flet as ft
            from ui.theme import Theme as C
            self._typing_indicator = ft.Row([
                ft.ProgressRing(width=14, height=14, stroke_width=2, color=C.PRI),
                ft.Text("Pensando...", color=C.TEXT_DIM, size=12, italic=True)
            ])
        if self._typing_indicator not in self.chat_log.controls:
            self.chat_log.controls.append(self._typing_indicator)
            if self.page:
                self.page.update()

    def _hide_typing(self):
        if hasattr(self, "_typing_indicator") and self._typing_indicator in self.chat_log.controls:
            self.chat_log.controls.remove(self._typing_indicator)
            if self.page:
                self.page.update()

    def _add_log_ui(self, text: str):
        color = C.TEXT_MED
        if text.startswith("SYS:"):
            color = C.ACC
        elif text.startswith("USER:"):
            color = C.GREEN
        elif text.startswith("JARVIS:"):
            color = C.PRI
        
        self.chat_log.controls.append(ft.Text(text, color=color, size=13))

    def set_state(self, state: str):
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
        self.chat_input.focus()
        self.page.update()
        
        if self.on_text_command:
            self._show_typing()
            self.on_text_command(text)

    def open_file_in_editor(self, file_path_str: str):
        """Programmatically loads a file and switches to the Editor Tab."""
        if not self.page:
            return
        from pathlib import Path
        p = Path(file_path_str)
        if p.exists() and p.is_file():
            if self._load_file_fn:
                self._load_file_fn(p)
                if self._tabs_control:
                    self._tabs_control.selected_index = 1
                    self.page.update()
