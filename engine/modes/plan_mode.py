"""PLAN mode handler — RESEARCH → PROPOSE → APPROVE → EXECUTE.

Each phase has a distinct system prompt. The mode manager tracks state
transitions between phases.
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from engine.modes.manager import ChatMode, PlanPhase
from engine.modes.prompts.plan_prompts import (
    PLAN_RESEARCH_PROMPT,
    PLAN_PROPOSE_PROMPT,
    PLAN_EXECUTE_PROMPT,
)

if TYPE_CHECKING:
    from engine.chat import JarvisChat

logger = logging.getLogger(__name__)

APPROVAL_WORDS = {"dale", "ejecuta", "ejecutá", "si", "sí", "go", "execute",
                  "continue", "yes", "aprobar", "aprobado", "ok", "okay", "yep"}
REVISION_WORDS = {"cambia", "cambiá", "modifica", "modificá", "ajusta",
                  "ajustá", "revisa", "revisá", "no", "change", "revise",
                  "modify", "edit"}


def _extract_json(text: str) -> dict:
    """Extract the first JSON object from a string, robustly."""
    # Try to find a JSON block between ```json and ``` markers
    markers = ["```json", "```"]
    for marker in markers:
        if marker in text:
            start_idx = text.index(marker) + len(marker)
            end_idx = text.index("```", start_idx) if "```" in text[start_idx:] else len(text)
            text = text[start_idx:end_idx].strip()
            break

    # Try parsing directly
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try finding { ... } with balanced braces
    brace_start = text.find("{")
    if brace_start == -1:
        raise ValueError("No JSON object found in response")

    depth = 0
    for i in range(brace_start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[brace_start:i + 1])
                except json.JSONDecodeError:
                    raise ValueError("Unparseable JSON content")
    raise ValueError("Unbalanced JSON braces")


def _is_approval(text: str) -> bool:
    stripped = text.strip().lower().rstrip(".!?")
    return stripped in APPROVAL_WORDS


def _is_revision(text: str) -> bool:
    stripped = text.strip().lower().rstrip(".!?")
    return stripped in REVISION_WORDS


def _format_plan_for_user(plan: dict) -> str:
    """Pretty-print plan as a human-readable message."""
    lines = [
        "━━━ 📋 PLAN ━━━",
        f"🎯 {plan.get('goal', 'Sin objetivo')}",
        "",
        "Pasos:",
    ]
    for step in plan.get("steps", []):
        critical = " ⚠️" if step.get("critical") else ""
        lines.append(f"  {step['step']}. {step['action']}{critical}")
    if plan.get("risks"):
        lines.extend(["", "Riesgos:", *[f"  ⚡ {r}" for r in plan["risks"]]])
    lines.extend([
        "",
        f"Complejidad: {plan.get('estimated_complexity', '?')}  |  "
        f"Archivos: {plan.get('estimated_files_changed', '?')}",
        "",
        "¿Aprobás el plan? Decí 'dale', 'ejecutá', o pedí cambios.",
    ])
    return "\n".join(lines)


# ── Public handler ──────────────────────────────────────────────────────────

async def handle(chat: JarvisChat, text: str) -> str:
    """Handle a user message in PLAN mode, dispatching by current phase."""
    mgr = chat.mode_manager
    assert mgr.mode == ChatMode.PLAN

    # ── RESEARCH ──────────────────────────────────────────────────────
    if mgr.phase == PlanPhase.RESEARCH:
        chat._history.append(chat._make_mode_message("user", text))
        response = await chat._mode_call(prompt_override=PLAN_RESEARCH_PROMPT)
        chat._history.append(response)
        mgr.transition(PlanPhase.PROPOSE)
        return response.content

    # ── PROPOSE ───────────────────────────────────────────────────────
    elif mgr.phase == PlanPhase.PROPOSE:
        chat._history.append(chat._make_mode_message("user", text))
        response = await chat._mode_call(prompt_override=PLAN_PROPOSE_PROMPT)
        try:
            plan = _extract_json(response.content)
            mgr.plan = plan
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning("Failed to extract plan JSON: %s", e)
            mgr.transition(PlanPhase.PROPOSE)
            return (f"No pude generar un plan estructurado. Error: {e}\n\n"
                    "Intentá de nuevo con instrucciones más específicas.")

        mgr.transition(PlanPhase.APPROVE)
        return _format_plan_for_user(plan)

    # ── APPROVE ───────────────────────────────────────────────────────
    elif mgr.phase == PlanPhase.APPROVE:
        if _is_approval(text):
            mgr.plan_approved = True
            mgr.transition(PlanPhase.EXECUTE)
            # Inject the plan context into history so the model knows what to execute
            plan_context = (
                f"[PLAN APPROVED]\n"
                f"Goal: {mgr.plan.get('goal', '')}\n"
                f"Steps: {json.dumps(mgr.plan.get('steps', []), indent=2)}"
            )
            chat._history.append(chat._make_mode_message("system", plan_context))
            chat._history.append(chat._make_mode_message("user",
                "Ejecutá el plan paso a paso."))
            response = await chat._mode_call(prompt_override=PLAN_EXECUTE_PROMPT)
            chat._history.append(response)
            mgr.transition(PlanPhase.DONE)
            return response.content

        elif _is_revision(text):
            mgr.rollback()  # Back to PROPOSE
            chat._history.append(chat._make_mode_message("user",
                f"Corrección al plan: {text}"))
            response = await chat._mode_call(prompt_override=PLAN_PROPOSE_PROMPT)
            try:
                plan = _extract_json(response.content)
                mgr.plan = plan
            except (json.JSONDecodeError, ValueError) as e:
                logger.warning("Failed to extract revised plan JSON: %s", e)
            mgr.transition(PlanPhase.APPROVE)
            return _format_plan_for_user(mgr.plan)

        else:
            # Still waiting for approval — re-explain
            return _format_plan_for_user(mgr.plan)

    # ── EXECUTE — continuation after approval ──────────────────────────
    elif mgr.phase == PlanPhase.EXECUTE:
        chat._history.append(chat._make_mode_message("user", text))
        response = await chat._mode_call(prompt_override=PLAN_EXECUTE_PROMPT)
        chat._history.append(response)
        mgr.transition(PlanPhase.DONE)
        return response.content

    # ── DONE → reset ──────────────────────────────────────────────────
    elif mgr.phase == PlanPhase.DONE:
        mgr.reset()
        return "✅ Plan completado. Volviendo a modo normal."

    return "❓ Modo PLAN activo. Usá /plan, describe tu objetivo, o /normal para salir."
