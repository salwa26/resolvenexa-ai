"""Usage guards for ResolveNexa AI hosted inference.

Keeps the free-tier hosted path inside its published limits so the
application can never drift toward paid usage:

- A global daily budget (requests and estimated tokens) tracked in the same
  local SQLite database used by the dashboard.
- A per-visitor session cap so a single user cannot drain the day's quota.
- No automatic provider switching: when the budget or the provider's own
  rate limit (HTTP 429) is hit, the UI explains the situation and offers the
  clearly-labelled Demonstration Mode as an explicit user choice.
"""

import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

DB_PATH_ENV = "RESOLVENEXA_DB_PATH"
DEFAULT_DB_FILENAME = "resolvenexa.db"

DAILY_REQUEST_BUDGET_ENV = "RESOLVENEXA_DAILY_REQUEST_BUDGET"
DAILY_TOKEN_BUDGET_ENV = "RESOLVENEXA_DAILY_TOKEN_BUDGET"
SESSION_RUN_BUDGET_ENV = "RESOLVENEXA_SESSION_RUN_BUDGET"
REQUESTS_PER_RUN_ENV = "RESOLVENEXA_REQUESTS_PER_RUN"
TOKENS_PER_RUN_ENV = "RESOLVENEXA_TOKENS_PER_RUN"

# Defaults sit deliberately below Groq's free tier for gpt-oss-120b
# (10 RPM, 100 requests/day, 8K tokens/min, 200K tokens/day) so the app stops
# itself first. Per-run estimates align both caps at ~30 analyses per day.
DEFAULT_DAILY_REQUEST_BUDGET = 90
DEFAULT_DAILY_TOKEN_BUDGET = 180_000
DEFAULT_SESSION_RUN_BUDGET = 10
DEFAULT_REQUESTS_PER_RUN = 3
DEFAULT_TOKENS_PER_RUN = 6_000

_LOCK = threading.Lock()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS usage_daily (
    day TEXT PRIMARY KEY,
    requests INTEGER NOT NULL DEFAULT 0,
    tokens INTEGER NOT NULL DEFAULT 0
);
"""


def _env_int(name: str, default: int) -> int:
    try:
        return max(0, int(os.environ.get(name, default)))
    except (TypeError, ValueError):
        return default


def _get_connection() -> sqlite3.Connection:
    env_path = os.environ.get(DB_PATH_ENV)
    path = Path(env_path) if env_path else Path.cwd() / DEFAULT_DB_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute(_SCHEMA)
    conn.commit()


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def hosted_provider() -> str | None:
    """Return the active hosted provider name, or None for local Ollama."""
    provider = os.environ.get("RESOLVENEXA_MODEL_PROVIDER", "ollama").strip().lower()
    return provider if provider in ("groq", "gemini") else None


def usage_today() -> dict[str, int]:
    """Read today's counters and budgets (creates the table if needed)."""
    with _LOCK:
        conn = _get_connection()
        try:
            _ensure_schema(conn)
            row = conn.execute(
                "SELECT requests, tokens FROM usage_daily WHERE day = ?", (_today(),)
            ).fetchone()
        finally:
            conn.close()

    used_requests = int(row[0]) if row else 0
    used_tokens = int(row[1]) if row else 0
    return {
        "used_requests": used_requests,
        "used_tokens": used_tokens,
        "request_budget": _env_int(DAILY_REQUEST_BUDGET_ENV, DEFAULT_DAILY_REQUEST_BUDGET),
        "token_budget": _env_int(DAILY_TOKEN_BUDGET_ENV, DEFAULT_DAILY_TOKEN_BUDGET),
        "requests_remaining": max(
            0,
            _env_int(DAILY_REQUEST_BUDGET_ENV, DEFAULT_DAILY_REQUEST_BUDGET) - used_requests,
        ),
    }


def try_begin_run(session_runs: int) -> tuple[bool, str]:
    """Atomically reserve budget for one transcript analysis run.

    Args:
        session_runs: How many live-mode runs this visitor session has
            already started (tracked by the UI in session state).

    Returns:
        (allowed, reason) — reason is a user-presentable message when the
        run is not allowed.
    """
    requests_per_run = _env_int(REQUESTS_PER_RUN_ENV, DEFAULT_REQUESTS_PER_RUN)
    tokens_per_run = _env_int(TOKENS_PER_RUN_ENV, DEFAULT_TOKENS_PER_RUN)
    session_budget = _env_int(SESSION_RUN_BUDGET_ENV, DEFAULT_SESSION_RUN_BUDGET)
    request_budget = _env_int(DAILY_REQUEST_BUDGET_ENV, DEFAULT_DAILY_REQUEST_BUDGET)
    token_budget = _env_int(DAILY_TOKEN_BUDGET_ENV, DEFAULT_DAILY_TOKEN_BUDGET)

    if session_runs >= session_budget:
        return False, (
            "Session limit reached: each visitor can run a limited number of live "
            "analyses per session to keep the free tier available for everyone."
        )

    with _LOCK:
        conn = _get_connection()
        try:
            _ensure_schema(conn)
            row = conn.execute(
                "SELECT requests, tokens FROM usage_daily WHERE day = ?", (_today(),)
            ).fetchone()
            used_requests = int(row[0]) if row else 0
            used_tokens = int(row[1]) if row else 0

            if used_requests + requests_per_run > request_budget:
                return False, (
                    "Daily free-tier request budget reached. Live hosted analysis "
                    "resumes tomorrow (UTC)."
                )
            if used_tokens + tokens_per_run > token_budget:
                return False, (
                    "Daily free-tier token budget reached. Live hosted analysis "
                    "resumes tomorrow (UTC)."
                )

            conn.execute(
                """
                INSERT INTO usage_daily (day, requests, tokens)
                VALUES (?, ?, ?)
                ON CONFLICT(day) DO UPDATE SET
                    requests = requests + excluded.requests,
                    tokens = tokens + excluded.tokens
                """,
                (_today(), requests_per_run, tokens_per_run),
            )
            conn.commit()
        finally:
            conn.close()

    return True, ""


def mark_rate_limited() -> None:
    """Record that the provider returned a rate-limit style failure.

    Consumes the remaining day's request budget so the app stops retrying
    until the next UTC day; the UI offers labelled Demonstration Mode.
    """
    with _LOCK:
        conn = _get_connection()
        try:
            _ensure_schema(conn)
            request_budget = _env_int(
                DAILY_REQUEST_BUDGET_ENV, DEFAULT_DAILY_REQUEST_BUDGET
            )
            conn.execute(
                """
                INSERT INTO usage_daily (day, requests, tokens)
                VALUES (?, ?, ?)
                ON CONFLICT(day) DO UPDATE SET requests = excluded.requests
                """,
                (_today(), request_budget, 0),
            )
            conn.commit()
        finally:
            conn.close()
