"""Modes system — PLAN / ORCHESTRATE / REVIEW chat modes.

Each mode transforms how user messages are processed:
- PLAN: Research → Propose → Approve → Execute (step-by-step planning)
- ORCHESTRATE: Parse → Delegate → Synthesize (parallel sub-tasks)
- REVIEW: Scope → Analyze → Report → Fix (code quality inspection)
"""

from engine.modes.manager import (
    ChatMode,
    ModeManager,
    PlanPhase,
    OrchestratePhase,
    ReviewPhase,
)

__all__ = [
    "ChatMode",
    "ModeManager",
    "PlanPhase",
    "OrchestratePhase",
    "ReviewPhase",
]
