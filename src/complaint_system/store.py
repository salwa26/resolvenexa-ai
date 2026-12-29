"""SQLite persistence for ResolveNexa AI.

Stores every processed interaction (complaint or not) plus its approval
status so the Dashboard page can show real session history. Uses only the
Python standard library — no paid services, no cloud dependency.
"""

import os
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

DB_PATH_ENV = "RESOLVENEXA_DB_PATH"
DEFAULT_DB_FILENAME = "resolvenexa.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    mode TEXT NOT NULL,
    transcript TEXT NOT NULL,
    classification TEXT NOT NULL,
    severity TEXT,
    category TEXT,
    routing_group TEXT,
    reasoning TEXT,
    actions_taken TEXT,
    next_steps TEXT,
    approval_status TEXT NOT NULL DEFAULT 'pending'
);
"""

_lock = threading.Lock()


def _serialize_list(items: Optional[list[str]]) -> str:
    if not items:
        return ""
    return "; ".join(str(item) for item in items)


def _deserialize_list(raw: Optional[str]) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.split(";") if part.strip()]


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    if db_path:
        path = Path(db_path)
    else:
        env_path = os.environ.get(DB_PATH_ENV)
        path = Path(env_path) if env_path else Path.cwd() / DEFAULT_DB_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[str] = None) -> None:
    with _lock:
        conn = _get_connection(db_path)
        try:
            conn.execute(_SCHEMA)
            conn.commit()
        finally:
            conn.close()


def record_interaction(agent_response, transcript: str, mode: str = "live",
                       db_path: Optional[str] = None) -> int:
    """Persist one processed interaction and return its row id.

    Args:
        agent_response: The AgentResponse produced by the supervisor path.
        transcript: The raw transcript text submitted by the user.
        mode: "live" (local LLM) or "demo" (scripted demonstration mode).
    """
    init_db(db_path)

    cr = agent_response.complaint_response if agent_response.is_complaint else None
    classification = "complaint" if agent_response.is_complaint else "non_complaint"

    with _lock:
        conn = _get_connection(db_path)
        try:
            cur = conn.execute(
                """
                INSERT INTO interactions (
                    created_at, mode, transcript, classification, severity,
                    category, routing_group, reasoning, actions_taken,
                    next_steps, approval_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now().isoformat(timespec="seconds"),
                    mode,
                    transcript,
                    classification,
                    cr.severity if cr else None,
                    cr.category if cr else None,
                    cr.routing_group if cr else None,
                    agent_response.summary,
                    _serialize_list(cr.actions_taken) if cr else None,
                    _serialize_list(cr.next_steps) if cr else None,
                    "approved" if not agent_response.is_complaint else "pending",
                ),
            )
            conn.commit()
            return int(cur.lastrowid)
        finally:
            conn.close()


def set_approval_status(record_id: int, approved: bool,
                         db_path: Optional[str] = None) -> None:
    """Update the human approval outcome for a stored complaint."""
    status = "approved" if approved else "dismissed"
    with _lock:
        conn = _get_connection(db_path)
        try:
            conn.execute(
                "UPDATE interactions SET approval_status = ? WHERE id = ?",
                (status, record_id),
            )
            conn.commit()
        finally:
            conn.close()


def list_interactions(limit: int = 200,
                      db_path: Optional[str] = None) -> list[dict[str, Any]]:
    """Return stored interactions, newest first, as plain dictionaries."""
    init_db(db_path)
    with _lock:
        conn = _get_connection(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM interactions ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        finally:
            conn.close()

    results = []
    for row in rows:
        item = dict(row)
        item["actions_taken_list"] = _deserialize_list(item.get("actions_taken"))
        item["next_steps_list"] = _deserialize_list(item.get("next_steps"))
        results.append(item)
    return results


def summary_stats(db_path: Optional[str] = None) -> dict[str, Any]:
    """Aggregate counts used by the Dashboard page."""
    rows = list_interactions(limit=100000, db_path=db_path)
    complaints = [r for r in rows if r["classification"] == "complaint"]
    severity_counts: dict[str, int] = {}
    routing_counts: dict[str, int] = {}
    category_counts: dict[str, int] = {}
    for row in complaints:
        if row.get("severity"):
            severity_counts[row["severity"]] = severity_counts.get(row["severity"], 0) + 1
        if row.get("routing_group"):
            routing_counts[row["routing_group"]] = routing_counts.get(row["routing_group"], 0) + 1
        if row.get("category"):
            category_counts[row["category"]] = category_counts.get(row["category"], 0) + 1

    approved = sum(1 for r in complaints if r.get("approval_status") == "approved")
    dismissed = sum(1 for r in complaints if r.get("approval_status") == "dismissed")
    pending = sum(1 for r in complaints if r.get("approval_status") == "pending")

    return {
        "total": len(rows),
        "complaints": len(complaints),
        "non_complaints": len(rows) - len(complaints),
        "severity_counts": severity_counts,
        "routing_counts": routing_counts,
        "category_counts": category_counts,
        "approved": approved,
        "dismissed": dismissed,
        "pending": pending,
    }
