"""ModeManager — central state machine for PLAN / ORCHESTRATE / REVIEW modes.

Each mode has its own phase lifecycle with distinct system prompts injected
into the chat loop. The manager handles detection, transitions, and context.
"""

from __future__ import annotations

import json
import logging
from enum import Enum

logger = logging.getLogger(__name__)


# ── Mode & Phase Enums ──────────────────────────────────────────────────────

class ChatMode(Enum):
    NORMAL = "normal"
    PLAN = "plan"
    ORCHESTRATE = "orchestrate"
    REVIEW = "review"


class PlanPhase(Enum):
    RESEARCH = "research"
    PROPOSE = "propose"
    APPROVE = "approve"
    EXECUTE = "execute"
    DONE = "done"


class OrchestratePhase(Enum):
    PARSE = "parse"
    DELEGATE = "delegate"
    SYNTHESIZE = "synthesize"
    DONE = "done"


class ReviewPhase(Enum):
    SCOPE = "scope"
    ANALYZE = "analyze"
    REPORT = "report"
    FIX = "fix"
    DONE = "done"


# ── ModeManager ─────────────────────────────────────────────────────────────

class ModeManager:
    """State machine that tracks the active mode + phase and holds mode context.

    Each (mode, phase) pair can have a registered system-prompt template that
    gets injected into the chat loop when that phase is active.
    """

    def __init__(self):
        self.mode = ChatMode.NORMAL
        self.phase: Enum | None = None
        self._phase_stack: list[tuple[ChatMode, Enum | None]] = []

        # ── PLAN state ──
        self.plan: dict | None = None
        self.plan_approved = False

        # ── ORCHESTRATE state ──
        self.sub_tasks: list[dict] = []
        self.sub_results: dict[str, str] = {}

        # ── REVIEW state ──
        self.review_targets: list[str] = []
        self.review_findings: list[dict] = []

        # ── Prompt registry: (mode, phase_enum_or_phase_value) → str ──
        self._prompt_registry: dict[tuple[ChatMode, object], str] = {}

    # ── Prompt registration ───────────────────────────────────────────

    def register_prompt(self, mode: ChatMode, phase: Enum, prompt: str):
        key = (mode, phase)
        self._prompt_registry[key] = prompt

    def get_prompt(self) -> str | None:
        """Return the registered prompt for the current (mode, phase), if any."""
        if self.phase is None:
            return None
        # Try exact (mode, phase) first, then fall back to (mode, phase.value)
        key = (self.mode, self.phase)
        prompt = self._prompt_registry.get(key)
        if prompt is not None:
            return prompt
        key = (self.mode, self.phase.value)
        return self._prompt_registry.get(key)

    def get_mode_prompt_header(self) -> str:
        """Return a short header like '[MODE: plan / research]' for system prompt injection."""
        if self.mode == ChatMode.NORMAL:
            return ""
        phase_str = self.phase.value if self.phase else ""
        return f"[ACTIVE MODE: {self.mode.value} / {phase_str}]"

    # ── Mode detection ────────────────────────────────────────────────

    def detect(self, text: str) -> ChatMode:
        """Detect desired mode from message text.

        Explicit commands (/plan, /orch, /review, /normal) always win.
        Otherwise stay in the current mode.
        """
        stripped = text.strip()
        if not stripped.startswith("/"):
            return self.mode

        cmd = stripped.split(maxsplit=1)[0].lower()
        mapping: dict[str, ChatMode] = {
            "/plan": ChatMode.PLAN,
            "/planificar": ChatMode.PLAN,
            "/orch": ChatMode.ORCHESTRATE,
            "/orchestrate": ChatMode.ORCHESTRATE,
            "/review": ChatMode.REVIEW,
            "/revisar": ChatMode.REVIEW,
            "/normal": ChatMode.NORMAL,
        }
        return mapping.get(cmd, self.mode)

    def is_mode_command(self, text: str) -> bool:
        """Return True if text is only a mode-switch command (no payload)."""
        stripped = text.strip()
        if not stripped.startswith("/"):
            return False
        cmd = stripped.split(maxsplit=1)[0].lower()
        return cmd in ("/plan", "/planificar", "/orch", "/orchestrate",
                       "/review", "/revisar", "/normal")

    # ── Phase management ──────────────────────────────────────────────

    def initial_phase(self) -> Enum | None:
        mapping = {
            ChatMode.PLAN: PlanPhase.RESEARCH,
            ChatMode.ORCHESTRATE: OrchestratePhase.PARSE,
            ChatMode.REVIEW: ReviewPhase.SCOPE,
            ChatMode.NORMAL: None,
        }
        return mapping.get(self.mode)

    def transition(self, to_phase: Enum):
        """Advance to the given phase, saving current on stack."""
        self._phase_stack.append((self.mode, self.phase))
        logger.debug("Mode transition: %s → %s", self.phase, to_phase)
        self.phase = to_phase

    def rollback(self):
        """Restore the previous phase (for user corrections)."""
        if self._phase_stack:
            self.mode, self.phase = self._phase_stack.pop()
            logger.debug("Rolled back to mode=%s phase=%s", self.mode, self.phase)

    def reset(self):
        """Full reset — wipe all state."""
        self.__init__()

    # ── Serialization (for memory/logging) ────────────────────────────

    def to_dict(self) -> dict:
        return {
            "mode": self.mode.value,
            "phase": self.phase.value if self.phase else None,
            "has_plan": self.plan is not None,
            "plan_approved": self.plan_approved,
            "sub_task_count": len(self.sub_tasks),
            "review_findings": len(self.review_findings),
        }

    def __repr__(self) -> str:
        phase = self.phase.value if self.phase else "none"
        return f"<ModeManager mode={self.mode.value} phase={phase}>"
