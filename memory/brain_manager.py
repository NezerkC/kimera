"""
Brain Manager - CRUDL + search + prompt formatting for the 7-note-type digital brain.

Each note type is stored in its own JSON file under memory/brain/.
Each note has: id, title, content, tags[], created, updated.
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any

BRAIN_DIR = Path(__file__).resolve().parent / "brain"
_lock = Lock()

NOTE_TYPES = [
    "vision",
    "capture",
    "daily",
    "knowledge",
    "wisdom",
    "assets",
    "projects",
]

NOTE_TYPE_LABELS = {
    "vision": "[Vision/Goals]",
    "capture": "[Capture/Resources]",
    "daily": "[Daily/Time]",
    "knowledge": "[Knowledge/Reference]",
    "wisdom": "[Wisdom/Models]",
    "assets": "[Assets]",
    "projects": "[Projects]",
}


# ── Internal helpers ────────────────────────────────────────────────

def _load_collection(collection: str) -> dict[str, dict]:
    """Load all notes from a single brain collection."""
    path = BRAIN_DIR / f"{collection}.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_collection(collection: str, data: dict[str, dict]) -> None:
    """Save all notes to a single brain collection."""
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    path = BRAIN_DIR / f"{collection}.json"
    with _lock:
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ── CRUD ────────────────────────────────────────────────────────────

def validate_type(collection: str) -> str | None:
    """Return the collection name if valid, None otherwise."""
    c = collection.lower().strip()
    if c in NOTE_TYPES:
        return c
    # Try matching by partial name
    for nt in NOTE_TYPES:
        if nt.startswith(c) or c.startswith(nt):
            return nt
    return None


def note_create(
    collection: str,
    title: str,
    content: str,
    tags: list[str] | None = None,
) -> dict | None:
    """Create a new note in the brain."""
    col = validate_type(collection)
    if not col:
        return None
    data = _load_collection(col)
    note_id = str(uuid.uuid4())[:8]
    timestamp = _now()
    data[note_id] = {
        "id": note_id,
        "title": title.strip(),
        "content": content.strip(),
        "tags": tags or [],
        "created": timestamp,
        "updated": timestamp,
    }
    _save_collection(col, data)
    return data[note_id]


def note_read(collection: str, note_id: str | None = None) -> list[dict] | dict | None:
    """Read note(s) from a brain collection.

    If note_id is given, return that single note (or None).
    If note_id is None, return ALL notes in the collection (list).
    """
    col = validate_type(collection)
    if not col:
        return None
    data = _load_collection(col)
    if note_id:
        return data.get(note_id)
    # Return newest-first
    notes = sorted(data.values(), key=lambda n: n.get("updated", ""), reverse=True)
    return notes


def note_update(
    collection: str,
    note_id: str,
    *,
    title: str | None = None,
    content: str | None = None,
    tags: list[str] | None = None,
) -> dict | None:
    """Update an existing note. Only provided fields are changed."""
    col = validate_type(collection)
    if not col:
        return None
    data = _load_collection(col)
    if note_id not in data:
        return None
    note = data[note_id]
    if title is not None:
        note["title"] = title.strip()
    if content is not None:
        note["content"] = content.strip()
    if tags is not None:
        note["tags"] = tags
    note["updated"] = _now()
    _save_collection(col, data)
    return note


def note_delete(collection: str, note_id: str) -> bool:
    """Delete a note. Returns True if deleted."""
    col = validate_type(collection)
    if not col:
        return False
    data = _load_collection(col)
    if note_id not in data:
        return False
    del data[note_id]
    _save_collection(col, data)
    return True


# ── Search ──────────────────────────────────────────────────────────

def search(query: str, n_results: int = 8) -> list[dict]:
    """Simple substring/tag search across all brain collections.

    The RAG vector search lives in rag/retriever.py - this is a
    lightweight fallback for direct keyword matching.
    """
    query = query.lower().strip()
    if not query:
        return []
    results: list[dict] = []
    terms = query.split()
    for col in NOTE_TYPES:
        notes = note_read(col)
        if not isinstance(notes, list):
            continue
        for note in notes:
            text = (note.get("title", "") + " " + note.get("content", "")).lower()
            tag_text = " ".join(note.get("tags", [])).lower()
            if all(t in text or t in tag_text for t in terms):
                results.append({**note, "_collection": col})
    results.sort(key=lambda n: n.get("updated", ""), reverse=True)
    return results[:n_results]


# ── Stats ───────────────────────────────────────────────────────────

def stats() -> dict[str, int]:
    """Return note count per collection."""
    counts: dict[str, int] = {}
    for col in NOTE_TYPES:
        data = _load_collection(col)
        counts[col] = len(data)
    counts["total"] = sum(counts.values())
    return counts


# ── Prompt formatting ───────────────────────────────────────────────

def format_for_prompt(max_notes: int = 25) -> str:
    """Return a formatted string of brain notes for system prompt injection.

    Summarizes recent/most relevant notes across all collections.
    """
    parts: list[str] = []
    total_notes = sum(len(_load_collection(c)) for c in NOTE_TYPES)
    if total_notes == 0:
        return ""

    # Collect recent notes across all types
    all_notes: list[dict] = []
    for col in NOTE_TYPES:
        notes = note_read(col)
        if isinstance(notes, list):
            for n in notes:
                all_notes.append({**n, "_collection": col})

    all_notes.sort(key=lambda n: n.get("updated", ""), reverse=True)
    shown = 0
    for note in all_notes:
        if shown >= max_notes:
            break
        col = note.get("_collection", "notes")
        label = NOTE_TYPE_LABELS.get(col, col.title())
        title = note.get("title", "Untitled")
        content_preview = note.get("content", "")[:150].replace("\n", " ")
        tags = note.get("tags", [])
        tag_str = f" [{', '.join(tags)}]" if tags else ""
        parts.append(f"  [{label}]{tag_str} {title}: {content_preview}")
        shown += 1

    header = f"[YOUR DIGITAL BRAIN - {total_notes} note(s) total - latest {shown} shown]\n"
    return header + "\n".join(parts) + "\n"


# ── Backward compatibility alias ────────────────────────────────────

def _list_collections() -> list[str]:
    return list(NOTE_TYPES)
