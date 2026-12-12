"""Read-only access to the local OpenCode SQLite database.

The database is opened with ``mode=ro`` so DevReport can never modify it.
Schema notes (verified 2026-12-11):

* ``session_v2.time_created`` / ``time_updated`` are integer milliseconds.
* ``session_v2.model`` is a JSON string, e.g.
  ``{"id":"deepseek-v4.1-flash-free","providerID":"opencode"}``.
* ``session_message.type`` is one of ``user`` / ``assistant`` / ``system`` /
  ``idle`` / ``compaction`` / ``synthetic`` / ``agent-switched`` /
  ``model-switched``.
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path
from typing import List, Optional


def default_db_path() -> Path:
    env = os.environ.get("OPENCODE_DB")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".local" / "share" / "opencode" / "opencode.db"


def connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open the OpenCode database strictly read-only."""
    path = Path(db_path).expanduser() if db_path else default_db_path()
    if not path.is_file():
        raise FileNotFoundError(f"OpenCode database not found: {path}")
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _bounds(day: date):
    """Millisecond epoch bounds for a local calendar day."""
    start = datetime.combine(day, dtime.min).astimezone()
    end = datetime.combine(day + timedelta(days=1), dtime.min).astimezone()
    return int(start.timestamp() * 1000), int(end.timestamp() * 1000)


@dataclass
class Usage:
    """Sessions/cost grouped by a key (model id or directory)."""

    name: str
    sessions: int
    cost: float


@dataclass
class DayStats:
    day: date
    sessions: int = 0
    sessions_started: int = 0
    turns: int = 0
    messages: int = 0
    cost: float = 0.0
    tokens_input: int = 0
    tokens_output: int = 0
    tokens_reasoning: int = 0
    tokens_cache_read: int = 0
    tokens_cache_write: int = 0
    models: List[Usage] = field(default_factory=list)
    directories: List[Usage] = field(default_factory=list)

    @property
    def tokens_total(self) -> int:
        return self.tokens_input + self.tokens_output


def _column(attribution: str) -> str:
    if attribution == "created":
        return "time_created"
    if attribution == "updated":
        return "time_updated"
    raise ValueError(f"unknown attribution: {attribution!r}")


def collect(
    day: date,
    db_path: Optional[str] = None,
    attribution: str = "updated",
) -> DayStats:
    """Collect one day of OpenCode activity.

    ``attribution`` controls which timestamp places a session in a day:

    * ``updated`` (default) — the day the session was last active. Matches the
      spend numbers reported by ``opencode-cost``.
    * ``created`` — the day the session started.
    """
    col = _column(attribution)
    start, end = _bounds(day)
    conn = connect(db_path)
    try:
        stats = DayStats(day=day)

        row = conn.execute(
            f"""
            select count(*)                                        as sessions,
                   coalesce(sum(cost), 0)                          as cost,
                   coalesce(sum(tokens_input), 0)                  as tokens_input,
                   coalesce(sum(tokens_output), 0)                 as tokens_output,
                   coalesce(sum(tokens_reasoning), 0)              as tokens_reasoning,
                   coalesce(sum(tokens_cache_read), 0)             as tokens_cache_read,
                   coalesce(sum(tokens_cache_write), 0)            as tokens_cache_write
            from session_v2
            where {col} >= ? and {col} < ?
            """,
            (start, end),
        ).fetchone()

        stats.sessions = row["sessions"]
        stats.cost = float(row["cost"])
        stats.tokens_input = row["tokens_input"]
        stats.tokens_output = row["tokens_output"]
        stats.tokens_reasoning = row["tokens_reasoning"]
        stats.tokens_cache_read = row["tokens_cache_read"]
        stats.tokens_cache_write = row["tokens_cache_write"]

        stats.sessions_started = conn.execute(
            "select count(*) from session_v2 where time_created >= ? and time_created < ?",
            (start, end),
        ).fetchone()[0]

        messages = conn.execute(
            """
            select count(*) as messages,
                   coalesce(sum(case when type in ('user', 'assistant') then 1 else 0 end), 0) as turns
            from session_message
            where time_created >= ? and time_created < ?
            """,
            (start, end),
        ).fetchone()
        stats.messages = messages["messages"]
        stats.turns = messages["turns"]

        stats.models = [
            Usage(
                name=r["name"],
                sessions=r["sessions"],
                cost=float(r["cost"]),
            )
            for r in conn.execute(
                f"""
                select coalesce(json_extract(model, '$.id'),
                                json_extract(model, '$.providerID'),
                                'unknown') as name,
                       count(*)                as sessions,
                       coalesce(sum(cost), 0)  as cost
                from session_v2
                where {col} >= ? and {col} < ?
                group by name
                order by cost desc, sessions desc
                """,
                (start, end),
            )
        ]

        stats.directories = [
            Usage(
                name=r["name"],
                sessions=r["sessions"],
                cost=float(r["cost"]),
            )
            for r in conn.execute(
                f"""
                select directory                as name,
                       count(*)                 as sessions,
                       coalesce(sum(cost), 0)   as cost
                from session_v2
                where {col} >= ? and {col} < ?
                group by directory
                order by sessions desc, cost desc
                """,
                (start, end),
            )
        ]

        return stats
    finally:
        conn.close()
