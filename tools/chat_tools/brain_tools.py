"""
Brain Tools — CRUD + search for the 7-note-type Digital Brain.

Each tool maps directly to memory.brain_manager operations.
LLM should call these autonomously to read/write/delete/search brain notes.
"""

from typing import Any

from tools.base import BaseTool
from memory import brain_manager as brain


class BrainNoteTool(BaseTool):
    name = "brain_note"
    description = (
        "Write a note to your Digital Brain (7 types: vision, capture, daily, "
        "knowledge, wisdom, assets, projects). "
        "Use this to store ANY information the user shares: ideas, plans, learnings, "
        "daily events, resources, mental models, possessions, or project updates. "
        "The brain is your persistent wiki — write EVERYTHING worth remembering here. "
        "If the note_id already exists, it updates instead of creating a duplicate."
    )
    parameters = {
        "type": "OBJECT",
        "properties": {
            "collection": {
                "type": "STRING",
                "description": (
                    "vision — long-term goals, life purpose, aspirations | "
                    "capture — inbox, resources, things to process later | "
                    "daily — journal, daily log, temporal notes | "
                    "knowledge — concepts, reference, things learned | "
                    "wisdom — mental models, life lessons, principles | "
                    "assets — possessions, digital assets, tools owned | "
                    "projects — active/past projects, progress tracking"
                ),
                "enum": ["vision", "capture", "daily", "knowledge", "wisdom", "assets", "projects"],
            },
            "title": {
                "type": "STRING",
                "description": "Title of the note (short, descriptive)",
            },
            "content": {
                "type": "STRING",
                "description": "The note content — what you want to remember",
            },
            "tags": {
                "type": "ARRAY",
                "items": {"type": "STRING"},
                "description": "Optional tags for cross-referencing (e.g. ['project-x', 'python'])",
            },
            "note_id": {
                "type": "STRING",
                "description": "Existing note ID to update. Omit to create a new note.",
            },
        },
        "required": ["collection", "title", "content"],
    }

    def execute(self, args: dict, ui: Any) -> str:
        col = args.get("collection", "")
        title = args.get("title", "")
        content = args.get("content", "")
        tags = args.get("tags", [])
        note_id = args.get("note_id")

        if note_id:
            # Update existing
            result = brain.note_update(col, note_id, title=title, content=content, tags=tags)
            if not result:
                return f"Note not found or invalid collection: {col}/{note_id}"
            return f"Brain note updated: [{col}] {title} (id: {note_id})"
        else:
            # Create new
            result = brain.note_create(col, title, content, tags)
            if not result:
                return f"Invalid collection: {col}. Use one of: {', '.join(brain.NOTE_TYPES)}"
            return f"Brain note saved: [{col}] {title} (id: {result['id']})"


class BrainReadTool(BaseTool):
    name = "brain_read"
    description = (
        "Read notes from your Digital Brain. "
        "Returns all notes from a collection, or a specific note by ID. "
        "Use this to recall stored information, check what the brain knows, "
        "or browse a specific collection."
    )
    parameters = {
        "type": "OBJECT",
        "properties": {
            "collection": {
                "type": "STRING",
                "description": (
                    "Which brain collection to read from. "
                    "Use 'all' to search across ALL collections."
                ),
                "enum": ["vision", "capture", "daily", "knowledge", "wisdom", "assets", "projects", "all"],
            },
            "note_id": {
                "type": "STRING",
                "description": "Optional — specific note ID to read. Omit to list all notes in the collection.",
            },
            "limit": {
                "type": "INTEGER",
                "description": "Max notes to return (default: 10, max: 50)",
            },
        },
        "required": ["collection"],
    }

    def execute(self, args: dict, ui: Any) -> str:
        col = args.get("collection", "all")
        note_id = args.get("note_id")
        limit = min(args.get("limit", 10), 50)

        if note_id:
            if col == "all":
                return "Specify a collection when reading by note_id."
            result = brain.note_read(col, note_id)
            if not result:
                return f"Note not found: {col}/{note_id}"
            return _format_single_note(col, result)

        if col == "all":
            return _format_all_collections(limit)

        notes = brain.note_read(col)
        if not notes:
            return f"[{col}] — empty collection"
        return _format_note_list(col, notes, limit)


class BrainDeleteTool(BaseTool):
    name = "brain_delete"
    description = "Delete a note from the Digital Brain by its ID."
    parameters = {
        "type": "OBJECT",
        "properties": {
            "collection": {
                "type": "STRING",
                "description": "The collection the note belongs to",
                "enum": ["vision", "capture", "daily", "knowledge", "wisdom", "assets", "projects"],
            },
            "note_id": {
                "type": "STRING",
                "description": "The ID of the note to delete",
            },
        },
        "required": ["collection", "note_id"],
    }

    def execute(self, args: dict, ui: Any) -> str:
        col = args.get("collection", "")
        note_id = args.get("note_id", "")
        if brain.note_delete(col, note_id):
            return f"Brain note deleted: [{col}] {note_id}"
        return f"Note not found: [{col}] {note_id}"


class BrainSearchTool(BaseTool):
    name = "brain_search"
    description = (
        "Search across ALL Digital Brain collections by keyword. "
        "Matches against note titles, content, and tags. "
        "Use this when you need to find something in the brain but don't know "
        "which collection it's in."
    )
    parameters = {
        "type": "OBJECT",
        "properties": {
            "query": {
                "type": "STRING",
                "description": "Search terms to match against notes",
            },
            "n_results": {
                "type": "INTEGER",
                "description": "Number of results (default: 8, max: 20)",
            },
        },
        "required": ["query"],
    }

    def execute(self, args: dict, ui: Any) -> str:
        query = args.get("query", "")
        n_results = min(args.get("n_results", 8), 20)
        if not query.strip():
            return "No search query provided."
        results = brain.search(query, n_results=n_results)
        if not results:
            return f"No brain notes matching '{query}'."
        return _format_search_results(results)


# ── Formatting helpers ──────────────────────────────────────────────

def _format_single_note(col: str, note: dict) -> str:
    tags = ", ".join(note.get("tags", []))
    tag_line = f" [{tags}]" if tags else ""
    return (
        f"[{col.upper()}] {note.get('title', 'Untitled')}{tag_line}\n"
        f"  ID: {note.get('id', '?')}\n"
        f"  Updated: {note.get('updated', '?')}\n"
        f"  {note.get('content', '')}\n"
    )


def _format_note_list(col: str, notes: list[dict], limit: int) -> str:
    lines = [f"[{col.upper()}] — {len(notes)} note(s):"]
    for note in notes[:limit]:
        tags = ", ".join(note.get("tags", []))
        tag_str = f" [{tags}]" if tags else ""
        preview = note.get("content", "")[:80].replace("\n", " ")
        lines.append(f"  {note.get('id', '?'):8s} {note.get('title', 'Untitled')}{tag_str}")
        lines.append(f"           {preview}")
    if len(notes) > limit:
        lines.append(f"  ... and {len(notes) - limit} more")
    return "\n".join(lines)


def _format_all_collections(limit: int) -> str:
    lines = ["[DIGITAL BRAIN — ALL COLLECTIONS]"]
    for col in brain.NOTE_TYPES:
        label = brain.NOTE_TYPE_LABELS.get(col, col)
        notes = brain.note_read(col)
        if isinstance(notes, list) and notes:
            lines.append(f"\n  {label} ({len(notes)}):")
            for note in notes[:limit]:
                preview = note.get("content", "")[:60].replace("\n", " ")
                lines.append(f"    {note.get('id', '?'):8s} {note.get('title', 'Untitled')} — {preview}")
        else:
            lines.append(f"\n  {label}: (empty)")
    return "\n".join(lines)


def _format_search_results(results: list[dict]) -> str:
    lines = [f"[BRAIN SEARCH — {len(results)} result(s)]"]
    for note in results:
        col = note.get("_collection", "?")
        lines.append(
            f"  [{col}] {note.get('title', 'Untitled')} "
            f"(id: {note.get('id', '?')})"
        )
        preview = note.get("content", "")[:120].replace("\n", " ")
        lines.append(f"         {preview}")
    return "\n".join(lines)
