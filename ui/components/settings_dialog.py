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
        self.page.show_dialog(self._overlay)

    def close(self):
        """Close the settings overlay."""
        self.page.pop_dialog()

    # ── Internal helpers ──────────────────────────────────────────────────

    def _load_config(self):
        # Avoid circular import at module level
        from memory.config_manager import load_config
        return load_config()

    def _save_config(self, data: dict):
        from memory.config_manager import save_config
        try:
            save_config(data)
            self._config.update(data)
            self._snack("✅ Configuración guardada con éxito")
        except Exception as e:
            self._snack(f"❌ Error al guardar: {e}", C.RED)

    def _snack(self, msg: str, color: str = C.GREEN):
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(msg, color="#fff", text_align=ft.TextAlign.CENTER),
            bgcolor=color,
            duration=2000,
            behavior=ft.SnackBarBehavior.FLOATING,
            width=300,
            shape=ft.RoundedRectangleBorder(radius=20),
            elevation=5
        )
        self.page.snack_bar.open = True
        self.page.update()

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
        """Rebuild tab content from current config using Flet 0.26+ syntax."""
        tab_names = [
            ("🔑", "API Keys"),
            ("🖥️", "Servidores"),
            ("🧠", "Modelos"),
            ("🏢", "Agentes"),
            ("⚡", "Skills"),
            ("🔌", "MCP"),
            ("🎤", "Audio"),
            ("🔊", "Voz"),
        ]
        tab_builders = [
            self._tab_api_keys,
            self._tab_local_servers,
            self._tab_models,
            self._tab_agents,
            self._tab_skills,
            self._tab_mcp,
            self._tab_audio,
            self._tab_voice,
        ]
        
        tab_list = []
        content_list = []
        for (icon, label), builder in zip(tab_names, tab_builders):
            tab_list.append(ft.Tab(label=f"{icon} {label}"))
            content_list.append(ft.Container(content=builder(), expand=True))

        self._overlay.content = ft.Container(
            width=680,
            height=520,
            padding=10,
            content=ft.Tabs(
                length=len(tab_names),
                selected_index=0,
                animation_duration=300,
                expand=True,
                content=ft.Column(
                    expand=True,
                    controls=[
                        ft.TabBar(tabs=tab_list),
                        ft.TabBarView(
                            expand=True,
                            controls=content_list
                        )
                    ]
                )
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
                options=[ft.DropdownOption(key=o, text=o) for o in options],
                editable=True,
                expand=True,
            )
            def on_change(e):
                model = e.control.value
                provider = key.replace("model_", "")
                from memory.config_manager import set_model
                set_model(model, provider)
            dd.on_select = on_change
            return dd

        openrouter_dd = make_dd("OpenRouter", "model_openrouter", openrouter_models)
        spinner = ft.ProgressRing(width=20, height=20, stroke_width=2, visible=False)

        async def on_refresh_click(e):
            spinner.visible = True
            refresh_btn.visible = False
            self.page.update()
            
            try:
                import aiohttp
                async with aiohttp.ClientSession() as session:
                    async with session.get("https://openrouter.ai/api/v1/models", timeout=10) as r:
                        if r.status == 200:
                            data = await r.json()
                            models_data = data.get("data", [])
                            fetched_free = []
                            for m in models_data:
                                model_id = m.get("id", "")
                                pricing = m.get("pricing", {})
                                is_free = model_id.endswith(":free") or (pricing and float(pricing.get("prompt", 1)) == 0)
                                if is_free and model_id:
                                    fetched_free.append(model_id)
                            
                            if fetched_free:
                                current_val = openrouter_dd.value
                                if current_val and current_val not in fetched_free:
                                    fetched_free.insert(0, current_val)
                                
                                openrouter_dd.options = [ft.DropdownOption(key=o, text=o) for o in sorted(fetched_free)]
                            else:
                                pass
                        else:
                            pass
            except Exception as ex:
                pass
            finally:
                spinner.visible = False
                refresh_btn.visible = True
                self.page.update()

        refresh_btn = ft.IconButton(
            icon=ft.Icons.REFRESH,
            tooltip="Actualizar modelos de OpenRouter",
            icon_color=C.PRI,
            on_click=on_refresh_click
        )

        openrouter_row = ft.Row([
            openrouter_dd,
            refresh_btn,
            spinner
        ], alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=ft.CrossAxisAlignment.CENTER, expand=True)

        return ft.Column([
            ft.Text("Modelos por Proveedor", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Seleccioná o escribí el modelo para cada proveedor", color=C.TEXT_DIM, size=12),
            ft.Divider(height=16, color=C.BORDER),
            make_dd("Gemini", "model_gemini", gemini_models),
            make_dd("Ollama", "model_ollama", ollama_models),
            openrouter_row,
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
                skill_names = list(mgr.loaded_skills.keys())
                if not skill_names:
                    skills_list.controls.append(
                        ft.Text("📭 No hay skills instaladas", color=C.TEXT_DIM, italic=True)
                    )
                else:
                    for name in skill_names:
                        def make_delete_btn(skill_name):
                            def on_delete(e):
                                try:
                                    from services.skills.manager import SkillManager
                                    SkillManager().remove_skill(skill_name)
                                    refresh_skills()
                                    self.page.update()
                                except Exception as ex:
                                    pass
                            return ft.IconButton(ft.Icons.DELETE, icon_color=C.RED, icon_size=18, on_click=on_delete)

                        skills_list.controls.append(
                            ft.Container(
                                content=ft.Row([
                                    ft.Text(f"⚡ {name}", color=C.TEXT, expand=True),
                                    make_delete_btn(name),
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
                return
            try:
                from services.skills.manager import SkillManager
                SkillManager().install_skill(url)
                refresh_skills()
                self.page.update()
            except Exception as ex:
                pass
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
                    def make_delete_btn(server_name):
                        def on_delete(e):
                            servers = dict(self._config.get("mcp_servers", {}))
                            if server_name in servers:
                                del servers[server_name]
                                self._save_config({"mcp_servers": servers})
                                refresh_servers()
                                self.page.update()
                        return ft.IconButton(ft.Icons.DELETE, icon_color=C.RED, icon_size=18, on_click=on_delete)

                    servers_list.controls.append(
                        ft.Container(
                            content=ft.Row([
                                ft.Column([
                                    ft.Text(f"🔗 {name}", color=C.TEXT, weight=ft.FontWeight.BOLD),
                                    ft.Text(cmd, color=C.TEXT_DIM, size=11),
                                ], expand=True),
                                make_delete_btn(name),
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
                return
            servers = dict(self._config.get("mcp_servers", {}))
            servers[name] = {"command": cmd, "args": args.split() if args else []}
            self._save_config({"mcp_servers": servers})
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
            options=[ft.DropdownOption(key="gemini", text="Gemini"), ft.DropdownOption(key="whisper", text="Whisper.cpp")],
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
            options=[ft.DropdownOption(key="gemini", text="Gemini"), ft.DropdownOption(key="piper", text="Piper")],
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

        input_device_dd = ft.Dropdown(
            label="Dispositivo de Entrada (Micrófono)",
            value=cfg.get("audio_input_device", ""),
            options=[
                ft.DropdownOption(key="", text="Predeterminado"),
                ft.DropdownOption(key="mic_1", text="Micrófono 1"),
                ft.DropdownOption(key="mic_2", text="Micrófono 2"),
            ],
            editable=True,
            expand=True,
        )
        output_device_dd = ft.Dropdown(
            label="Dispositivo de Salida (Altavoz)",
            value=cfg.get("audio_output_device", ""),
            options=[
                ft.DropdownOption(key="", text="Predeterminado"),
                ft.DropdownOption(key="speaker_1", text="Altavoz 1"),
                ft.DropdownOption(key="speaker_2", text="Altavoz 2"),
            ],
            editable=True,
            expand=True,
        )

        def save_voice(e):
            self._save_config({
                "audio_volume": int(volume_slider.value),
                "voice_wrapper_enabled": voice_wrapper.value,
                "audio_input_device": input_device_dd.value or None,
                "audio_output_device": output_device_dd.value or None,
            })

        return ft.Column([
            ft.Text("Voz", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Ajustes de volumen y asistente de voz", color=C.TEXT_DIM, size=12),
            ft.Divider(height=16, color=C.BORDER),
            volume_label,
            volume_slider,
            voice_wrapper,
            input_device_dd,
            output_device_dd,
            ft.Container(expand=True),
            ft.Row([
                ft.Container(expand=True),
                ft.ElevatedButton("💾 Guardar Voz", on_click=save_voice, color=C.DARK, bgcolor=C.PRI),
            ]),
        ], expand=True)

    # ── Tab: Agentes (Swarm) ─────────────────────────────────────────────

    def _tab_agents(self):
        from agent.swarm.loader import load_dynamic_agents, get_agent_by_name
        import os
        from pathlib import Path
        
        # UI controls
        agent_dropdown = ft.Dropdown(
            label="Seleccionar Agente",
            expand=True,
            options=[],
        )
        
        name_field = ft.TextField(
            label="Nombre del Agente",
            hint_text="ej: CoderAgent",
            expand=True,
        )
        
        office_field = ft.TextField(
            label="Oficina / Departamento",
            hint_text="ej: Coding & Development",
            expand=True,
        )
        
        provider_dd = ft.Dropdown(
            label="Proveedor LLM",
            options=[
                ft.DropdownOption("gemini", "Gemini"),
                ft.DropdownOption("openrouter", "OpenRouter"),
                ft.DropdownOption("ollama", "Ollama"),
                ft.DropdownOption("lmstudio", "LM Studio"),
            ],
            value="gemini",
        )
        
        model_field = ft.TextField(
            label="Modelo LLM (Vacío para default)",
            hint_text="ej: gemini-2.5-pro",
            expand=True,
        )
        
        temp_slider = ft.Slider(
            min=0.0,
            max=1.0,
            divisions=10,
            label="Temperatura: {value}",
            value=0.3,
        )
        
        instructions_field = ft.TextField(
            label="Instrucciones del Sistema (Prompt)",
            hint_text="Escribí aquí cómo debe actuar este agente...",
            multiline=True,
            min_lines=4,
            max_lines=8,
            expand=True,
        )
        
        tools_field = ft.TextField(
            label="Herramientas y Skills (Separadas por comas)",
            hint_text="ej: web_search, file_controller, code_helper",
            expand=True,
        )

        def load_agent_fields(agent_name):
            agent = get_agent_by_name(agent_name)
            if not agent:
                return
            name_field.value = agent.name
            name_field.disabled = True
            office_field.value = agent.office
            
            provider = agent.llm_config.get("provider") or "gemini"
            provider_dd.value = provider
            model_field.value = agent.llm_config.get("model") or ""
            
            temp_val = agent.llm_config.get("temperature", 0.3)
            try:
                temp_slider.value = float(temp_val)
            except Exception:
                temp_slider.value = 0.3
                
            instructions_field.value = agent.instructions
            
            clean_tools = [t for t in agent.tools if not str(t).startswith("transfer_to_")]
            tools_field.value = ", ".join(clean_tools)
            
            self.page.update()

        def refresh_dropdown():
            agents = load_dynamic_agents()
            agent_dropdown.options = [ft.DropdownOption(name) for name in sorted(agents.keys())]
            if agents:
                first_name = sorted(agents.keys())[0]
                agent_dropdown.value = first_name
                load_agent_fields(first_name)
            else:
                agent_dropdown.value = None
                clear_fields()
            self.page.update()

        def clear_fields():
            name_field.value = ""
            name_field.disabled = False
            office_field.value = ""
            provider_dd.value = "gemini"
            model_field.value = ""
            temp_slider.value = 0.3
            instructions_field.value = ""
            tools_field.value = ""
            self.page.update()

        def on_agent_select(e):
            if agent_dropdown.value:
                load_agent_fields(agent_dropdown.value)

        agent_dropdown.on_change = on_agent_select

        def on_new_click(e):
            clear_fields()
            self._snack("Completá los campos para crear un nuevo agente.")

        def on_save_click(e):
            name = name_field.value.strip()
            office = office_field.value.strip()
            inst = instructions_field.value.strip()
            
            if not name or not office or not inst:
                self._snack("❌ Error: Nombre, Oficina e Instrucciones son campos requeridos.", C.RED)
                return
            
            tools_list = [t.strip() for t in tools_field.value.split(",") if t.strip()]
            
            yaml_lines = [
                "---",
                f'name: "{name}"',
                f'office: "{office}"',
                "llm:",
                f'  provider: "{provider_dd.value}"'
            ]
            if model_field.value.strip():
                yaml_lines.append(f'  model: "{model_field.value.strip()}"')
            yaml_lines.append(f"  temperature: {temp_slider.value}")
            
            if tools_list:
                yaml_lines.append("tools:")
                for t in tools_list:
                    yaml_lines.append(f'  - "{t}"')
            
            yaml_lines.append("---")
            
            full_content = "\n".join(yaml_lines) + "\n" + inst + "\n"
            
            from agent.swarm.loader import AGENT_DEFS_DIR
            AGENT_DEFS_DIR.mkdir(parents=True, exist_ok=True)
            file_path = AGENT_DEFS_DIR / f"{name}.agent.md"
            
            try:
                file_path.write_text(full_content, encoding="utf-8")
                load_dynamic_agents()
                self._snack(f"✅ Agente '{name}' guardado correctamente.")
                refresh_dropdown()
            except Exception as ex:
                self._snack(f"❌ Error al guardar agente: {ex}", C.RED)

        def on_delete_click(e):
            name = name_field.value.strip()
            if not name:
                return
                
            from agent.swarm.loader import AGENT_DEFS_DIR
            file_path = AGENT_DEFS_DIR / f"{name}.agent.md"
            if file_path.exists():
                try:
                    os.remove(file_path)
                    load_dynamic_agents()
                    self._snack(f"🗑️ Agente '{name}' eliminado.")
                    refresh_dropdown()
                except Exception as ex:
                    self._snack(f"❌ Error al eliminar: {ex}", C.RED)
            else:
                self._snack("❌ No se encontró el archivo del agente en disco.", C.RED)

        refresh_dropdown()

        return ft.Column([
            ft.Text("🏢 Oficinas & Agentes Swarm", size=16, weight=ft.FontWeight.BOLD, color=C.TEXT),
            ft.Text("Definí agentes con Markdown dinámico (.agent.md) y asignalos a oficinas.", color=C.TEXT_DIM, size=12),
            ft.Divider(height=8, color=C.BORDER),
            
            ft.Row([
                agent_dropdown,
                ft.IconButton(ft.Icons.ADD, tooltip="Nuevo Agente", icon_color=C.PRI, on_click=on_new_click),
                ft.IconButton(ft.Icons.DELETE, tooltip="Eliminar Agente", icon_color=C.RED, on_click=on_delete_click),
            ], spacing=10),
            
            ft.Container(
                content=ft.Column([
                    ft.Row([name_field, office_field], spacing=10),
                    ft.Row([
                        ft.Container(content=provider_dd, width=160),
                        model_field
                    ], spacing=10),
                    ft.Text("Temperatura", color=C.TEXT_DIM, size=12),
                    temp_slider,
                    instructions_field,
                    tools_field,
                ], spacing=10, scroll=ft.ScrollMode.AUTO, expand=True),
                expand=True,
            ),
            
            ft.Divider(height=8, color=C.BORDER),
            
            ft.Row([
                ft.Container(expand=True),
                ft.ElevatedButton(
                    "💾 Guardar Agente",
                    on_click=on_save_click,
                    color=C.DARK,
                    bgcolor=C.PRI,
                )
            ]),
        ], expand=True)
