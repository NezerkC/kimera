"""ORCHESTRATE mode handler — PARSE → DELEGATE → SYNTHESIZE.

Parses a complex goal into sub-tasks, delegates them (parallel where possible),
then synthesizes results into a coherent response.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import TYPE_CHECKING

from engine.modes.manager import ChatMode, OrchestratePhase
from engine.modes.prompts.orchestrate_prompts import (
    ORCHESTRATE_PARSE_PROMPT,
    ORCHESTRATE_DELEGATE_PROMPT,
    ORCHESTRATE_SYNTHESIZE_PROMPT,
)

if TYPE_CHECKING:
    from engine.chat import JarvisChat

logger = logging.getLogger(__name__)

from tools import TOOL_IMPLEMENTATIONS
from tools.declarations import TOOL_DECLARATIONS


def _extract_json(text: str) -> dict:
    """Extract the first JSON object from a string."""
    markers = ["```json", "```"]
    for marker in markers:
        if marker in text:
            start_idx = text.index(marker) + len(marker)
            end_idx = text.index("```", start_idx) if "```" in text[start_idx:] else len(text)
            text = text[start_idx:end_idx].strip()
            break
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    brace_start = text.find("{")
    if brace_start == -1:
        raise ValueError("No JSON object found")
    depth = 0
    for i in range(brace_start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[brace_start:i + 1])
    raise ValueError("Unbalanced JSON braces")


async def _execute_sub_task(chat: JarvisChat, task: dict) -> tuple[str, str]:
    """Execute a single sub-task and return (task_id, result_string)."""
    task_id = task["id"]
    description = task.get("description", "")
    prompt = ORCHESTRATE_DELEGATE_PROMPT.format(
        task_id=task_id,
        task_description=description,
    )

    # Build a focused message chain: system mode context + task prompt
    mode_marker = chat._make_mode_message("system",
        f"[ORCHESTRATE DELEGATE — {task_id}]")
    task_msg = chat._make_mode_message("user",
        f"Ejecutá esta tarea: {description}")

    messages = [mode_marker, task_msg]
    # We need the actual chat call. Use _mode_call but with focused messages.
    # However, _mode_call builds messages from history. For delegation we want
    # a clean focused call per sub-task.
    try:
        response = await chat.provider.tool_chat_loop(
            messages=messages,
            tools=TOOL_DECLARATIONS,
            tool_implementations=TOOL_IMPLEMENTATIONS,
            max_turns=5,
        )
        result = response.content or "Sin resultado."
    except Exception as e:
        result = f"Error en sub-tarea {task_id}: {e}"
        logger.exception("Sub-task %s failed", task_id)

    return task_id, result


async def handle(chat: JarvisChat, text: str) -> str:
    """Handle a user message in ORCHESTRATE mode."""
    mgr = chat.mode_manager
    assert mgr.mode == ChatMode.ORCHESTRATE

    # ── PARSE ─────────────────────────────────────────────────────────
    if mgr.phase == OrchestratePhase.PARSE:
        chat._history.append(chat._make_mode_message("user", text))
        response = await chat._mode_call(prompt_override=ORCHESTRATE_PARSE_PROMPT)
        try:
            parsed = _extract_json(response.content)
            mgr.sub_tasks = parsed.get("tasks", [])
            parallel_groups = parsed.get("parallel_groups", [])
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning("Failed to parse orchestrate tasks: %s", e)
            mgr.reset()
            return (f"No pude dividir la tarea en sub-tareas. Error: {e}\n\n"
                    "Intentá de nuevo con un objetivo más claro.")

        mgr.transition(OrchestratePhase.DELEGATE)

        # ── DELEGATE ──────────────────────────────────────────────
        n_tasks = len(mgr.sub_tasks)
        result_lines = [f"🧩 Dividí el objetivo en {n_tasks} sub-tareas.", ""]

        # Build dependency map
        task_map = {t["id"]: t for t in mgr.sub_tasks}

        # Execute tasks respecting dependencies
        completed: set[str] = set()

        while len(completed) < n_tasks:
            # Find tasks whose dependencies are all met
            ready = [
                t for t in mgr.sub_tasks
                if t["id"] not in completed
                and all(dep in completed for dep in t.get("depends_on", []))
            ]
            if not ready:
                # Circular dependency or stalled
                stalled = [t["id"] for t in mgr.sub_tasks if t["id"] not in completed]
                result_lines.append(f"⚠️ Tareas bloqueadas por dependencias: {stalled}")
                break

            # Run ready tasks in parallel
            results = await asyncio.gather(*[
                _execute_sub_task(chat, task) for task in ready
            ])

            for task_id, result in results:
                mgr.sub_results[task_id] = result
                completed.add(task_id)
                result_lines.append(f"  ✅ {task_id}: {result[:200]}")

        result_lines.append(f"\nCompletadas {len(completed)}/{n_tasks} sub-tareas.")

        mgr.transition(OrchestratePhase.SYNTHESIZE)

        # ── SYNTHESIZE ────────────────────────────────────────────
        sub_results_text = json.dumps(mgr.sub_results, indent=2, ensure_ascii=False)
        synthesis_prompt = ORCHESTRATE_SYNTHESIZE_PROMPT.format(
            sub_results=sub_results_text
        )

        chat._history.append(chat._make_mode_message("system",
            "[ORCHESTRATE SYNTHESIZE] Resultados de sub-tareas recolectados."))
        chat._history.append(chat._make_mode_message("user",
            "Sintetizá los resultados en una respuesta coherente."))

        response = await chat._mode_call(prompt_override=synthesis_prompt)
        chat._history.append(response)
        mgr.transition(OrchestratePhase.DONE)

        final = "\n".join(result_lines) + "\n\n" + (response.content or "")
        return final

    # ── DONE → reset ──────────────────────────────────────────────
    elif mgr.phase == OrchestratePhase.DONE:
        mgr.reset()
        return "✅ Orquestación completada. Volviendo a modo normal."

    return "❓ Modo ORCHESTRATE activo. Describí el objetivo complejo, o /normal para salir."
