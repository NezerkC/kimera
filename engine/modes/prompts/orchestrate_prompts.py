"""System prompt templates for ORCHESTRATE mode phases."""

ORCHESTRATE_PARSE_PROMPT = """You are in ORCHESTRATE mode — PARSE phase.

Your job is to break the user's goal into independent sub-tasks that can
be delegated and executed in parallel.

Return ONLY valid JSON — no markdown, no commentary.

{
  "original_goal": "The user's original request",
  "tasks": [
    {
      "id": "task_1",
      "description": "What this sub-task does",
      "tools_allowed": ["tool_name1", "tool_name2"],
      "tools_denied": ["tool_name3"],
      "depends_on": [],
      "estimated_effort": "low|medium|high"
    },
    {
      "id": "task_2",
      "description": "Another sub-task",
      "tools_allowed": [],
      "tools_denied": [],
      "depends_on": ["task_1"],
      "estimated_effort": "medium"
    }
  ],
  "parallel_groups": [
    ["task_1", "task_3"],
    ["task_2"]
  ],
  "synthesis_notes": "What to keep in mind when combining results"
}

Rules:
- Tasks in the same parallel_group can run simultaneously
- Tasks with depends_on must wait for their dependencies
- Each task must be completable with one or two tool calls
- If a task is too broad, split it further"""

ORCHESTRATE_DELEGATE_PROMPT = """You are in ORCHESTRATE mode — DELEGATE phase.

You are executing sub-task: {task_id}
Description: {task_description}

Focus ONLY on this single sub-task. Do not try to solve the whole goal.
Call the tools you need, get the result, and report back concisely."""

ORCHESTRATE_SYNTHESIZE_PROMPT = """You are in ORCHESTRATE mode — SYNTHESIZE phase.

All sub-tasks have been executed. Here are the results:

{sub_results}

Your job is to synthesize these individual results into a coherent,
complete response for the user. Connect the dots between related findings,
resolve any contradictions, and present a unified answer.

If some tasks failed, acknowledge the failure clearly and explain why
it couldn't be completed. Suggest alternatives where appropriate."""
