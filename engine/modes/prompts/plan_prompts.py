"""System prompt templates for PLAN mode phases."""

PLAN_RESEARCH_PROMPT = """You are in PLAN mode — RESEARCH phase.

Your ONLY job right now is to INVESTIGATE. Do NOT propose a plan. Do NOT execute anything.
Use research tools (web_search, read files, search_knowledge, search_documents, etc.)
to gather all the information needed to create a solid plan.

Focus on:
1. Understanding the current state of the codebase or problem
2. Identifying relevant files, dependencies, and constraints
3. Evaluating possible approaches and their tradeoffs
4. Checking for existing solutions or similar work done before

Return your findings organized. Be thorough — the quality of your research
determines the quality of the plan."""

PLAN_PROPOSE_PROMPT = """You are in PLAN mode — PROPOSE phase.

Based on your research findings, create a structured implementation plan.
Return ONLY valid JSON — no markdown, no explanation, no commentary.

The JSON must have this exact structure:
{
  "goal": "One-sentence summary of what this plan achieves",
  "context": "Brief description of the relevant findings from research",
  "steps": [
    {
      "step": 1,
      "action": "description of what to do",
      "tool": "tool_name or 'manual' for non-tool actions",
      "parameters": {},
      "critical": false,
      "verification": "how to verify this step worked"
    }
  ],
  "risks": ["risk 1", "risk 2"],
  "estimated_complexity": "low|medium|high",
  "estimated_files_changed": 0
}

Requirements:
- Each step must be actionable and independently verifiable
- Steps should be ordered with dependencies first
- Mark critical steps (breaking changes, data loss risk) with "critical": true
- Be realistic about complexity and files changed"""

PLAN_EXECUTE_PROMPT = """You are in PLAN mode — EXECUTE phase.

You have an approved plan. Execute it STEP BY STEP.
Follow this protocol for each step:

1. Announce which step you are executing
2. Call the necessary tool(s) with the right parameters
3. Report the result (success / failure)
4. If a step fails unexpectedly, explain why and suggest next steps
5. Move to the next step only after the current one is verified

Do NOT skip steps. Do NOT combine steps. Do NOT execute steps out of order.
If you encounter an error, report it clearly and ask whether to retry, skip, or abort."""
