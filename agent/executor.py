"""MARK XL — Provider-agnostic task executor.

Runs multi-step plans created by the planner module.
Uses the configured AI provider for error analysis and summarization.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Callable

from agent.planner            import create_plan, replan
from agent.error_handler      import generate_fix, ErrorDecision, analyze_error
from agent.llm_helper         import ask_llm_sync


def _detect_language(text: str) -> str:
    try:
        return ask_llm_sync(
            f"What language is this text written in? "
            f"Reply with ONLY the language name in English (e.g. Turkish, English, French).\n\n"
            f"Text: {text[:200]}",
            ""
        ).strip()
    except Exception:
        return "English"


def _translate_to_goal_language(content: str, goal: str) -> str:
    """Translate *content* into the language of *goal* using a single LLM call.

    Merges language detection + translation into one call, avoiding
    the previous 2-LLM-call pattern (detect + translate separately).
    """
    if not goal:
        return content
    try:
        prompt = (
            f"First, determine what language this goal text is written in:\n\n"
            f"GOAL: {goal[:200]}\n\n"
            f"Now, translate the following content into that same language. "
            f"If it is already in that language, return it unchanged.\n\n"
            f"CONTENT:\n{content[:4000]}\n\n"
            f"Output ONLY the translated text, nothing else."
        )
        translated = ask_llm_sync(prompt, "").strip()
        if translated:
            print(f"[Executor] ✅ Translation done (merged detect+translate)")
        return translated or content
    except Exception as e:
        print(f"[Executor] ⚠️ Translation failed: {e}")
        return content


def _run_generated_code(description: str, speak: Callable | None = None) -> str:
    if speak:
        speak("Writing custom code for this task, sir.")

    home      = Path.home()
    desktop   = home / "Desktop"
    downloads = home / "Downloads"
    documents = home / "Documents"

    if not desktop.exists():
        try:
            import winreg
            key     = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders")
            desktop = Path(winreg.QueryValueEx(key, "Desktop")[0])
        except Exception:
            pass

    code_prompt = (
        f"You are an expert Python developer. "
        f"Write clean, complete, working Python code. "
        f"Use standard library + common packages. "
        f"Install missing packages with subprocess + pip if needed. "
        f"Return ONLY the Python code. No explanation, no markdown, no backticks.\n\n"
        f"SYSTEM PATHS:\n"
        f"  Desktop   = r'{desktop}'\n"
        f"  Downloads = r'{downloads}'\n"
        f"  Documents = r'{documents}'\n"
        f"  Home      = r'{home}'\n\n"
        f"Write Python code to accomplish this task:\n\n{description}"
    )

    try:
        code = ask_llm_sync(code_prompt, "").strip()
        code = re.sub(r"```(?:python)?", "", code).strip().rstrip("`").strip()

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(code)
            tmp_path = f.name

        print(f"[Executor] 🐍 Running generated code: {tmp_path}")

        result = subprocess.run(
            [sys.executable, tmp_path],
            capture_output=True, text=True,
            timeout=120, cwd=str(Path.home())
        )

        try:
            os.unlink(tmp_path)
        except Exception:
            pass

        output = result.stdout.strip()
        error  = result.stderr.strip()

        if result.returncode == 0 and output:
            return output
        elif result.returncode == 0:
            return "Task completed successfully."
        elif error:
            raise RuntimeError(f"Code error: {error[:400]}")
        return "Completed."

    except subprocess.TimeoutExpired:
        raise RuntimeError("Generated code timed out after 120 seconds.")
    except RuntimeError:
        raise
    except Exception as e:
        raise RuntimeError(f"Generated code failed: {e}")


def _inject_context(params: dict, tool: str, step_results: dict, goal: str = "") -> dict:
    if not step_results:
        return params

    params = dict(params)

    if tool == "file_controller" and params.get("action") in ("write", "create_file"):
        content = params.get("content", "")
        if not content or len(content) < 50:
            all_results = [
                v for v in step_results.values()
                if v and len(v) > 100 and v not in ("Done.", "Completed.")
            ]
            if all_results:
                combined = "\n\n---\n\n".join(all_results)
                translated = _translate_to_goal_language(combined, goal)
                params["content"] = translated
                print(f"[Executor] 💉 Injected + translated content")

    return params


def _call_tool(tool: str, parameters: dict, speak: Callable | None) -> str:
    if tool == "open_app":
        from actions.open_app import open_app
        return open_app(parameters=parameters, player=None) or "Done."

    elif tool == "web_search":
        from actions.web_search import web_search
        return web_search(parameters=parameters, player=None) or "Done."

    elif tool == "game_updater":
        from actions.game_updater import game_updater
        return game_updater(parameters=parameters, player=None, speak=speak) or "Done."

    elif tool == "browser_control":
        from actions.browser_control import browser_control
        return browser_control(parameters=parameters, player=None) or "Done."

    elif tool == "file_controller":
        from actions.file_controller import file_controller
        return file_controller(parameters=parameters, player=None) or "Done."

    elif tool == "code_helper":
        from actions.code_helper import code_helper
        return code_helper(parameters=parameters, player=None, speak=speak) or "Done."

    elif tool == "dev_agent":
        from actions.dev_agent import dev_agent
        return dev_agent(parameters=parameters, player=None, speak=speak) or "Done."

    elif tool == "screen_process":
        from actions.screen_processor import screen_process
        screen_process(parameters=parameters, player=None)
        return "Screen captured and analyzed."

    elif tool == "send_message":
        from actions.send_message import send_message
        return send_message(parameters=parameters, player=None) or "Done."

    elif tool == "reminder":
        from actions.reminder import reminder
        return reminder(parameters=parameters, player=None) or "Done."

    elif tool == "youtube_video":
        from actions.youtube_video import youtube_video
        return youtube_video(parameters=parameters, player=None) or "Done."

    elif tool == "weather_report":
        from actions.weather_report import weather_action
        return weather_action(parameters=parameters, player=None) or "Done."

    elif tool == "computer_settings":
        from actions.computer_settings import computer_settings
        return computer_settings(parameters=parameters, player=None) or "Done."

    elif tool == "desktop_control":
        from actions.desktop import desktop_control
        return desktop_control(parameters=parameters, player=None) or "Done."

    elif tool == "computer_control":
        from actions.computer_control import computer_control
        return computer_control(parameters=parameters, player=None) or "Done."

    elif tool == "generated_code":
        description = parameters.get("description", "")
        if not description:
            raise ValueError("generated_code requires a 'description' parameter.")
        return _run_generated_code(description, speak=speak)

    elif tool == "flight_finder":
        from actions.flight_finder import flight_finder
        return flight_finder(parameters=parameters, player=None, speak=speak) or "Done."

    else:
        print(f"[Executor] ⚠️ Unknown tool '{tool}' — falling back to generated_code")
        return _run_generated_code(f"Accomplish this task: {parameters}", speak=speak)


class AgentExecutor:
    """Invokes the multi-agent Swarm goal loop instead of the legacy single planner."""

    def execute(
        self,
        goal:        str,
        speak:       Callable | None        = None,
        cancel_flag: threading.Event | None = None,
    ) -> str:
        import asyncio
        from agent.swarm.goal_loop import run_goal

        print(f"\n[Swarm Executor] 🎯 Goal: {goal}")
        if speak:
            speak("Configurando el equipo de agentes para esta tarea, señor.")

        # Callback to stream log updates to console and potentially the UI
        def ui_callback(text: str):
            print(f"[Swarm Engine] {text}")
            # If we want voice notifications for key turn updates:
            if speak and ("👤 " in text or "🏢 " in text or "🔄 " in text):
                # Only speak small updates or status transitions to avoid audio noise
                clean_text = text.replace("🏢", "").replace("👤", "").replace("🔄", "").replace("➔", "está").strip()
                if len(clean_text) < 100:
                    try:
                        speak(clean_text)
                    except Exception:
                        pass

        try:
            # Safely execute the async run_goal in sync context
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    import threading
                    result_container = []
                    
                    def _run():
                        new_loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(new_loop)
                        try:
                            r = new_loop.run_until_complete(run_goal(goal, ui_callback))
                            result_container.append(r)
                        finally:
                            new_loop.close()
                    
                    t = threading.Thread(target=_run, daemon=True)
                    t.start()
                    t.join()
                    summary = result_container[0] if result_container else "Fallo en la ejecución del Swarm."
                else:
                    summary = loop.run_until_complete(run_goal(goal, ui_callback))
            except RuntimeError:
                summary = asyncio.run(run_goal(goal, ui_callback))
            
            if speak and summary:
                speak("Misión completada, señor.")
            return summary
            
        except Exception as e:
            print(f"[Swarm Executor] ❌ Swarm execution crashed: {e}")
            msg = f"Task failed with error: {e}"
            if speak:
                speak("Ocurrió un error ejecutando el enjambre de agentes, señor.")
            return msg
