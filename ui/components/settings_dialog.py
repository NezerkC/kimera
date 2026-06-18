"""MARK XL — Settings Dialog (Flet)

Full-screen modal with 7 tabs for configuration.
All data persists through memory.config_manager.
"""

import flet as ft
from ui.theme import Theme as C


class SettingsDialog:
    """Full-screen settings overlay with 7 configuration tabs."""

    def __init__(self, page: ft.Page):
        self.page = page
        self._config = {}
        self._overlay = None
        self._build()

    # ── Public API ────────────────────────────────────────────────────────

    def open(self):
        """Open the settings overlay."""
        self._config = self._load_config()
        self._rebuild_tabs()
        self._overlay.open = True
        self.page.update()

    def close(self):
        """Close the settings overlay."""
        self._overlay.open = False
        self.page.update()

    # ── Internal helpers ──────────────────────────────────────────────────

    def _load_config(self):
        # Avoid circular import at module level
        from memory.config_manager import load_config
        return load_config()

    def _save_config(self, data: dict):
        from memory.config_manager import save_config
        save_config(data)
        self._config.update(data)

    def _snack(self, msg: str, color: str = C.GREEN):
        self.page.show_snack_bar(
            ft.SnackBar(ft.Text(msg, color="#fff"), bgcolor=color, duration=2000)
        )

    def _build(self):
        """Create the AlertDialog shell (tabs built on open)."""
        self._overlay = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Text("⚙️ Configuración", color=C.PRI, weight=ft.FontWeight.BOLD, size=18),
                ft.Container(expand=True),
                ft.IconButton(ft.Icons.CLOSE, icon_color=C.TEXT_MED, on_click=lambda e: self.close()),
            ]),
            content=ft.Container(
                width=680,
                height=520,
                padding=10,
                content=ft.Column([ft.Text("Cargando...", color=C.TEXT_DIM)], expand=True),
            ),
            actions=[],
        )

    def _rebuild_tabs(self):
        """Rebuild tab content from current config."""
        tab_names = [
            ("🔑", "API Keys"),
            ("🖥️", "Servidores"),
            ("🧠", "Modelos"),
            ("⚡", "Skills"),
            ("🔌", "MCP"),
            ("🎤", "Audio"),
            ("🔊", "Voz"),
        ]
        tab_builders = [
            self._tab_api_keys,
            self._tab_local_servers,
            self._tab_models,
            self._tab_skills,
            self._tab_mcp,
            self._tab_audio,
            self._tab_voice,
        ]
        tabs = []
        for (icon, label), builder in zip(tab_names, tab_builders):
            tabs.append(ft.Tab(text=f"{icon} {label}", content=builder()))

        self._overlay.content = ft.Container(
            width=680,
            height=520,
            padding=10,
            content=ft.Tabs(
                selected_index=0,
                animation_duration=300,
                tabs=tabs,
                expand=True,
            ),
        )

    # ── Tab: API Keys ─────────────────────────────────────────────────────

    def _tab_api_keys(self):
        keys = self._config
        gemini_field = ft.TextField(
            label="Gemini API Key",
            value=keys.get("gemini_api_key", ""),
            password=True,
            can_reveal_password=True,
            expand=True,
            hint_text="Ingresa tu clave de Gemini",
        )
        openrouter_field = ft.TextField(
            label="OpenRouter API Key",
            value=keys.get("openrouter_api_key", ""),
            password=True,
            can_reveal_password=True,
            expand=True,
            hint_text="Ingresa tu clave de OpenRouter",
        )

        def save_keys(e):
            self._save_config({
                "gemini_api_key": gemini_field.value.strip(),
                "openrouter_api_key": openrouter_field.value.strip(),
            })
            self._snack("✅ API Keys guardadas")

        return ft.Column([
            ft.Text("API Keys", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Las claves se guardan encriptadas en api_keys.json", color=C.TEXT_DIM, size=12),
            ft.Divider(height=16, color=C.BORDER),
            gemini_field,
            openrouter_field,
            ft.Container(expand=True),
            ft.Row([
                ft.Container(expand=True),
                ft.ElevatedButton("💾 Guardar Keys", on_click=save_keys, color=C.DARK, bgcolor=C.PRI),
            ]),
        ], expand=True)

    # ── Tab: Local Servers ────────────────────────────────────────────────

    def _tab_local_servers(self):
        cfg = self._config
        ollama_url = ft.TextField(
            label="Ollama URL", value=cfg.get("ollama_url", "http://localhost:11434"), expand=True,
        )
        lmstudio_url = ft.TextField(
            label="LM Studio URL", value=cfg.get("lmstudio_url", "http://localhost:1234"), expand=True,
        )
        lmstudio_port = ft.TextField(
            label="LM Studio Port", value=cfg.get("lmstudio_port", "1234"), expand=True,
        )
        lmstudio_auto = ft.Switch(
            label="Iniciar LM Studio automáticamente",
            value=cfg.get("lmstudio_auto_launch", True),
        )

        def save_servers(e):
            self._save_config({
                "ollama_url": ollama_url.value.strip(),
                "lmstudio_url": lmstudio_url.value.strip(),
                "lmstudio_port": lmstudio_port.value.strip(),
                "lmstudio_auto_launch": lmstudio_auto.value,
            })
            self._snack("✅ Servidores guardados")

        return ft.Column([
            ft.Text("Servidores Locales", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Configura los endpoints de tus proveedores locales", color=C.TEXT_DIM, size=12),
            ft.Divider(height=16, color=C.BORDER),
            ollama_url,
            lmstudio_url,
            lmstudio_port,
            lmstudio_auto,
            ft.Container(expand=True),
            ft.Row([
                ft.Container(expand=True),
                ft.ElevatedButton("💾 Guardar Servidores", on_click=save_servers, color=C.DARK, bgcolor=C.PRI),
            ]),
        ], expand=True)

    # ── Tab: Models ───────────────────────────────────────────────────────

    def _tab_models(self):
        cfg = self._config
        gemini_models = [
            "gemini-2.5-pro-exp-03-25", "gemini-2.0-flash", "gemini-2.0-flash-exp",
            "gemini-1.5-pro", "gemini-1.5-flash",
        ]
        openrouter_models = [
            "google/gemini-2.5-pro-exp-03-25:free", "google/gemma-4-31b-it:free",
            "nvidia/nemotron-3-super-120b-a12b:free", "meta-llama/llama-4-maverick:free",
            "deepseek/deepseek-chat:free", "qwen/qwen3-coder:free",
            "moonshotai/kimi-k2.6:free",
        ]
        ollama_models = [
            "llama3.2", "llama3.1", "deepseek-r1:14b", "deepseek-r1:7b",
            "mistral", "qwen2.5", "codellama",
        ]
        lmstudio_models = ["local-model"]

        def make_dd(label, key, options):
            dd = ft.Dropdown(
                label=label,
                value=cfg.get(key, ""),
                options=[ft.Option(o) for o in options],
                editable=True,
                expand=True,
            )
            def on_change(e):
                model = e.control.value
                provider = key.replace("model_", "")
                from memory.config_manager import set_model
                set_model(model, provider)
                self._snack(f"✅ Modelo {model} guardado para {provider}")
            dd.on_change = on_change
            return dd

        return ft.Column([
            ft.Text("Modelos por Proveedor", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Seleccioná o escribí el modelo para cada proveedor", color=C.TEXT_DIM, size=12),
            ft.Divider(height=16, color=C.BORDER),
            make_dd("Gemini", "model_gemini", gemini_models),
            make_dd("Ollama", "model_ollama", ollama_models),
            make_dd("OpenRouter", "model_openrouter", openrouter_models),
            make_dd("LM Studio", "model_lmstudio", lmstudio_models),
        ], expand=True, scroll=ft.ScrollMode.AUTO)

    # ── Tab: Skills ──────────────────────────────────────────────────────

    def _tab_skills(self):
        skills_list = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, expand=True)

        def refresh_skills():
            skills_list.controls.clear()
            try:
                from services.skills.manager import SkillManager
                mgr = SkillManager()
                skills = mgr.list_skills() if hasattr(mgr, 'list_skills') else []
                if not skills:
                    skills_list.controls.append(
                        ft.Text("📭 No hay skills instaladas", color=C.TEXT_DIM, italic=True)
                    )
                else:
                    for s in skills:
                        name = getattr(s, 'name', str(s))
                        skills_list.controls.append(
                            ft.Container(
                                content=ft.Row([
                                    ft.Text(f"⚡ {name}", color=C.TEXT, expand=True),
                                    ft.IconButton(ft.Icons.DELETE, icon_color=C.RED, icon_size=18),
                                ]),
                                padding=6,
                                bgcolor=C.PANEL2,
                                border_radius=6,
                            )
                        )
            except Exception as ex:
                skills_list.controls.append(
                    ft.Text(f"⚠️ Error: {ex}", color=C.RED, size=12)
                )

        refresh_skills()

        github_url = ft.TextField(
            label="URL de GitHub (repositorio de skill)",
            hint_text="https://github.com/usuario/repo",
            expand=True,
        )

        def install_skill(e):
            url = github_url.value.strip()
            if not url:
                self._snack("⚠️ Ingresá una URL de GitHub", C.RED)
                return
            try:
                from services.skills.manager import SkillManager
                SkillManager().install_skill(url)
                self._snack(f"✅ Skill instalada desde {url}")
                refresh_skills()
                self.page.update()
            except Exception as ex:
                self._snack(f"❌ Error: {ex}", C.RED)

        return ft.Column([
            ft.Text("Skills", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Gestioná las skills instaladas en tu J.A.R.V.I.S.", color=C.TEXT_DIM, size=12),
            ft.Divider(height=8, color=C.BORDER),
            ft.Container(
                content=skills_list,
                height=180,
                bgcolor=C.PANEL,
                border_radius=6,
                padding=8,
            ),
            ft.Divider(height=8, color=C.BORDER),
            ft.Row([github_url, ft.IconButton(ft.Icons.DOWNLOAD, icon_color=C.PRI, on_click=install_skill)]),
        ], expand=True)

    # ── Tab: MCP Servers ────────────────────────────────────────────────

    def _tab_mcp(self):
        servers_list = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, expand=True)

        def refresh_servers():
            servers_list.controls.clear()
            servers = self._config.get("mcp_servers", {})
            if not servers:
                servers_list.controls.append(
                    ft.Text("🔌 No hay servidores MCP configurados", color=C.TEXT_DIM, italic=True)
                )
            else:
                for name, info in servers.items():
                    cmd = info.get("command", info.get("cmd", ""))
                    servers_list.controls.append(
                        ft.Container(
                            content=ft.Row([
                                ft.Column([
                                    ft.Text(f"🔗 {name}", color=C.TEXT, weight=ft.FontWeight.BOLD),
                                    ft.Text(cmd, color=C.TEXT_DIM, size=11),
                                ], expand=True),
                                ft.IconButton(ft.Icons.DELETE, icon_color=C.RED, icon_size=18),
                            ]),
                            padding=6,
                            bgcolor=C.PANEL2,
                            border_radius=6,
                        )
                    )

        refresh_servers()

        name_field = ft.TextField(label="Nombre", expand=True, hint_text="my-server")
        cmd_field = ft.TextField(label="Comando", expand=True, hint_text="npx")
        args_field = ft.TextField(label="Argumentos", expand=True, hint_text="-y @modelcontextprotocol/server-filesystem /path")

        def add_server(e):
            name = name_field.value.strip()
            cmd = cmd_field.value.strip()
            args = args_field.value.strip()
            if not name or not cmd:
                self._snack("⚠️ Nombre y comando son requeridos", C.RED)
                return
            servers = dict(self._config.get("mcp_servers", {}))
            servers[name] = {"command": cmd, "args": args.split() if args else []}
            self._save_config({"mcp_servers": servers})
            self._snack(f"✅ Servidor {name} agregado")
            name_field.value = ""
            cmd_field.value = ""
            args_field.value = ""
            refresh_servers()
            self.page.update()

        return ft.Column([
            ft.Text("Servidores MCP", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Configurá servidores MCP para extender capacidades", color=C.TEXT_DIM, size=12),
            ft.Divider(height=8, color=C.BORDER),
            ft.Container(
                content=servers_list,
                height=150,
                bgcolor=C.PANEL,
                border_radius=6,
                padding=8,
            ),
            ft.Divider(height=8, color=C.BORDER),
            name_field, cmd_field, args_field,
            ft.Row([
                ft.Container(expand=True),
                ft.ElevatedButton("➕ Agregar Servidor", on_click=add_server, color=C.DARK, bgcolor=C.PRI),
            ]),
        ], expand=True)

    # ── Tab: Audio ────────────────────────────────────────────────────────

    def _tab_audio(self):
        cfg = self._config

        stt_dd = ft.Dropdown(
            label="Motor STT (Voz a Texto)",
            value=cfg.get("stt_engine", "gemini"),
            options=[ft.Option("gemini", "Gemini"), ft.Option("whisper", "Whisper.cpp")],
            expand=True,
        )
        whisper_path = ft.TextField(
            label="Ruta a Whisper", value=cfg.get("whisper_path", ""), expand=True,
            hint_text="C:/whisper/main.exe",
        )
        whisper_model = ft.TextField(
            label="Modelo Whisper", value=cfg.get("whisper_model", ""), expand=True,
            hint_text="ggml-base.bin",
        )
        tts_dd = ft.Dropdown(
            label="Motor TTS (Texto a Voz)",
            value=cfg.get("tts_engine", "gemini"),
            options=[ft.Option("gemini", "Gemini"), ft.Option("piper", "Piper")],
            expand=True,
        )
        piper_path = ft.TextField(
            label="Ruta a Piper", value=cfg.get("piper_path", ""), expand=True,
            hint_text="C:/piper/piper.exe",
        )
        piper_model = ft.TextField(
            label="Modelo Piper", value=cfg.get("piper_model", ""), expand=True,
            hint_text="es_ES-sharp.voice",
        )

        def save_audio(e):
            self._save_config({
                "stt_engine": stt_dd.value,
                "whisper_path": whisper_path.value.strip(),
                "whisper_model": whisper_model.value.strip(),
                "tts_engine": tts_dd.value,
                "piper_path": piper_path.value.strip(),
                "piper_model": piper_model.value.strip(),
            })
            self._snack("✅ Configuración de audio guardada")

        return ft.Column([
            ft.Text("Audio", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Configuración de reconocimiento y síntesis de voz", color=C.TEXT_DIM, size=12),
            ft.Divider(height=8, color=C.BORDER),
            stt_dd, whisper_path, whisper_model,
            ft.Divider(height=8, color=C.BORDER),
            tts_dd, piper_path, piper_model,
            ft.Container(expand=True),
            ft.Row([
                ft.Container(expand=True),
                ft.ElevatedButton("💾 Guardar Audio", on_click=save_audio, color=C.DARK, bgcolor=C.PRI),
            ]),
        ], expand=True, scroll=ft.ScrollMode.AUTO)

    # ── Tab: Voice ────────────────────────────────────────────────────────

    def _tab_voice(self):
        cfg = self._config

        volume_slider = ft.Slider(
            label="{value}%",
            min=0, max=100, divisions=20,
            value=cfg.get("audio_volume", 80),
            expand=True,
        )
        volume_label = ft.Text(f"Volumen: {int(volume_slider.value)}%", color=C.TEXT, size=14)

        def on_volume_change(e):
            volume_label.value = f"Volumen: {int(volume_slider.value)}%"
            volume_label.update()

        volume_slider.on_change = on_volume_change

        voice_wrapper = ft.Switch(
            label="Voice Wrapper (asistente de voz activo)",
            value=cfg.get("voice_wrapper_enabled", False),
        )

        def save_voice(e):
            self._save_config({
                "audio_volume": int(volume_slider.value),
                "voice_wrapper_enabled": voice_wrapper.value,
                "audio_input_device": None,
                "audio_output_device": None,
            })
            self._snack("✅ Configuración de voz guardada")

        return ft.Column([
            ft.Text("Voz", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Ajustes de volumen y asistente de voz", color=C.TEXT_DIM, size=12),
            ft.Divider(height=16, color=C.BORDER),
            volume_label,
            volume_slider,
            voice_wrapper,
            ft.Container(expand=True),
            ft.Row([
                ft.Container(expand=True),
                ft.ElevatedButton("💾 Guardar Voz", on_click=save_voice, color=C.DARK, bgcolor=C.PRI),
            ]),
        ], expand=True)
