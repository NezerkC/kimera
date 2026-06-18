"""REVIEW mode handler — SCOPE → ANALYZE → REPORT → FIX.

Reviews code quality, runs tests, produces structured findings,
and optionally applies fixes.
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from engine.modes.manager import ChatMode, ReviewPhase
from engine.modes.prompts.review_prompts import (
    REVIEW_SCOPE_PROMPT,
    REVIEW_ANALYZE_PROMPT,
    REVIEW_REPORT_PROMPT,
    REVIEW_FIX_PROMPT,
)

if TYPE_CHECKING:
    from engine.chat import JarvisChat

logger = logging.getLogger(__name__)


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


def _format_report(report: dict) -> str:
    """Pretty-print the review report for the user."""
    score = report.get("overall_score", "?")
    score_icon = {"PASS": "✅", "PASS_WITH_WARNINGS": "⚠️", "FAIL": "❌"}.get(score, "❓")
    lines = [
        f"━━━ {score_icon} REVIEW REPORT ━━━",
        report.get("summary", ""),
        "",
    ]

    findings = report.get("findings", [])
    if findings:
        groups = {"CRITICAL": [], "WARNING": [], "SUGGESTION": []}
        for f in findings:
            groups.get(f.get("severity", "SUGGESTION"), []).append(f)

        for severity, items in groups.items():
            if not items:
                continue
            icon = {"CRITICAL": "🔴", "WARNING": "🟡", "SUGGESTION": "🔵"}.get(severity, "⚪")
            lines.append(f"{icon} {severity} ({len(items)})")
            for item in items:
                file_str = item.get("file", "")
                line_str = f":{item.get('line', '')}" if item.get("line") else ""
                location = f"  {file_str}{line_str}" if file_str else ""
                lines.append(f"{location}  — {item.get('title', '')}")
                lines.append(f"     {item.get('detail', '')}")
            lines.append("")

    tests_passed = report.get("tests_passed")
    tests_failed = report.get("tests_failed")
    if tests_passed is not None or tests_failed is not None:
        lines.append(f"🧪 Tests: {tests_passed or 0} passed, {tests_failed or 0} failed")

    lines.append(f"\nOverall: {score}")
    return "\n".join(lines)


# ── Public handler ──────────────────────────────────────────────────────────

async def handle(chat: JarvisChat, text: str) -> str:
    """Handle a user message in REVIEW mode."""
    mgr = chat.mode_manager
    assert mgr.mode == ChatMode.REVIEW

    # ── SCOPE ─────────────────────────────────────────────────────────
    if mgr.phase == ReviewPhase.SCOPE:
        chat._history.append(chat._make_mode_message("user", text))
        response = await chat._mode_call(prompt_override=REVIEW_SCOPE_PROMPT)
        try:
            scope = _extract_json(response.content)
            mgr.review_targets = scope.get("targets", [])
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning("Failed to extract review scope: %s", e)
            mgr.review_targets = []

        mgr.transition(ReviewPhase.ANALYZE)

        # ── ANALYZE ───────────────────────────────────────────────
        chat._history.append(chat._make_mode_message("system",
            f"[REVIEW SCOPE] Targets: {mgr.review_targets}"))
        chat._history.append(chat._make_mode_message("user",
            "Analizá estos archivos a fondo."))
        response = await chat._mode_call(prompt_override=REVIEW_ANALYZE_PROMPT)
        chat._history.append(response)

        mgr.transition(ReviewPhase.REPORT)

        # ── REPORT ────────────────────────────────────────────────
        # Feed the analysis result back as context for the report
        chat._history.append(chat._make_mode_message("system",
            "[REVIEW ANALYSIS COMPLETE] Generá el reporte estructurado ahora."))
        chat._history.append(chat._make_mode_message("user",
            "Generá el reporte de revisión en formato JSON."))
        response = await chat._mode_call(prompt_override=REVIEW_REPORT_PROMPT)
        chat._history.append(response)

        try:
            report = _extract_json(response.content)
            mgr.review_findings = report.get("findings", [])
        except (json.JSONDecodeError, ValueError):
            mgr.review_findings = []
            report = {"summary": response.content, "findings": [],
                      "overall_score": "PASS_WITH_WARNINGS"}

        mgr.transition(ReviewPhase.FIX)

        # Check if there's anything critical to fix
        criticals = [f for f in mgr.review_findings
                     if f.get("severity") == "CRITICAL"]
        warnings = [f for f in mgr.review_findings
                    if f.get("severity") == "WARNING"]

        report_text = _format_report(report)
        if criticals or warnings:
            report_text += (
                "\n\n🔧 Se encontraron issues para corregir. "
                "Decí 'fix' para aplicar correcciones automáticas, o 'skip' para saltar."
            )
        else:
            mgr.transition(ReviewPhase.DONE)
            report_text += "\n\n✅ Sin issues críticos. Revisión completada."

        return report_text

    # ── FIX ───────────────────────────────────────────────────────────
    elif mgr.phase == ReviewPhase.FIX:
        text_lower = text.strip().lower()
        if text_lower in ("skip", "saltar", "no", "paso"):
            mgr.transition(ReviewPhase.DONE)
            return "Correcciones saltadas. Revisión completada."

        # Apply fixes
        chat._history.append(chat._make_mode_message("user",
            "Aplicá las correcciones necesarias."))
        response = await chat._mode_call(prompt_override=REVIEW_FIX_PROMPT)
        chat._history.append(response)
        mgr.transition(ReviewPhase.DONE)
        return (response.content or "✅ Correcciones aplicadas. Revisión completada.")

    # ── DONE → reset ──────────────────────────────────────────────────
    elif mgr.phase == ReviewPhase.DONE:
        mgr.reset()
        return "✅ Revisión completada. Volviendo a modo normal."

    return "❓ Modo REVIEW activo. Decí qué querés revisar, o /normal para salir."
