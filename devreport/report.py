"""Render a day of DevReport as human-readable text or JSON."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from .sources.github import GitHubDay
from .sources.opencode import DayStats


def shorten_path(path: str) -> str:
    home = os.path.expanduser("~")
    if path == home:
        return "~"
    if path.startswith(home + os.sep):
        return "~" + path[len(home):]
    return path


def format_int(n: int) -> str:
    return f"{n:,}"


def format_tokens(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def format_cost(cost: float) -> str:
    return f"${cost:,.4f}"


def _count(n: int, singular: str, plural: Optional[str] = None) -> str:
    word = singular if n == 1 else (plural or singular + "s")
    return f"{n} {word}"


def _github_line(gh: GitHubDay) -> str:
    bits: List[str] = []
    if gh.commits:
        bits.append(_count(gh.commits, "commit"))
    if gh.pushes:
        bits.append(_count(gh.pushes, "push", "pushes"))
    if gh.prs_opened:
        bits.append(_count(gh.prs_opened, "PR") + " opened")
    if gh.prs_merged:
        bits.append(_count(gh.prs_merged, "PR") + " merged")
    if gh.prs_closed:
        bits.append(_count(gh.prs_closed, "PR") + " closed")
    if gh.issues_opened:
        bits.append(_count(gh.issues_opened, "issue") + " opened")
    if gh.issues_closed:
        bits.append(_count(gh.issues_closed, "issue") + " closed")
    if gh.releases:
        bits.append(_count(gh.releases, "release"))
    return " · ".join(bits) if bits else "no activity"


def render_text(stats: DayStats, gh: GitHubDay) -> str:
    lines: List[str] = []
    lines.append(f"DevReport · {stats.day.isoformat()} · {stats.day.strftime('%A')}")
    lines.append("")

    def row(label: str, value: str) -> None:
        lines.append(f"  {label:<12}{value}")

    if stats.sessions:
        started = f" ({stats.sessions_started} started)" if stats.sessions_started else ""
        row("sessions", f"{stats.sessions} active{started}")
        row("turns", format_int(stats.turns))
        row(
            "tokens",
            f"{format_tokens(stats.tokens_total)}"
            f"  (in {format_tokens(stats.tokens_input)}"
            f" · out {format_tokens(stats.tokens_output)})",
        )
        row("cost", format_cost(stats.cost))
    else:
        row("sessions", "none")

    if stats.models:
        lines.append("")
        lines.append("  models")
        width = max(len(m.name) for m in stats.models)
        for model in stats.models[:8]:
            sessions = f"{model.sessions} session" + ("" if model.sessions == 1 else "s")
            lines.append(
                f"    {model.name:<{width}}  {sessions:>11}  {format_cost(model.cost):>10}"
            )

    if stats.directories:
        lines.append("")
        lines.append("  directories")
        dirs = stats.directories[:6]
        width = max(len(shorten_path(d.name)) for d in dirs)
        for directory in dirs:
            sessions = f"{directory.sessions} session" + (
                "" if directory.sessions == 1 else "s"
            )
            lines.append(f"    {shorten_path(directory.name):<{width}}  {sessions:>11}")

    lines.append("")
    lines.append("  GitHub")
    if not gh.available:
        lines.append(f"    unavailable — {gh.error}")
    else:
        lines.append(f"    {_github_line(gh)}")
        if gh.repos:
            shown = gh.repos[:4]
            extra = len(gh.repos) - len(shown)
            repos = ", ".join(shown)
            if extra > 0:
                repos += f" (+{extra} more)"
            lines.append(f"    repos  {repos}")

    return "\n".join(lines)


def as_dict(stats: DayStats, gh: GitHubDay) -> Dict[str, Any]:
    return {
        "date": stats.day.isoformat(),
        "opencode": {
            "sessions": stats.sessions,
            "sessions_started": stats.sessions_started,
            "turns": stats.turns,
            "messages": stats.messages,
            "cost": round(stats.cost, 6),
            "tokens": {
                "input": stats.tokens_input,
                "output": stats.tokens_output,
                "reasoning": stats.tokens_reasoning,
                "cache_read": stats.tokens_cache_read,
                "cache_write": stats.tokens_cache_write,
                "total": stats.tokens_total,
            },
            "models": [
                {"id": m.name, "sessions": m.sessions, "cost": round(m.cost, 6)}
                for m in stats.models
            ],
            "directories": [
                {"path": d.name, "sessions": d.sessions, "cost": round(d.cost, 6)}
                for d in stats.directories
            ],
        },
        "github": {
            "available": gh.available,
            "error": gh.error,
            "commits": gh.commits,
            "pushes": gh.pushes,
            "prs_opened": gh.prs_opened,
            "prs_merged": gh.prs_merged,
            "prs_closed": gh.prs_closed,
            "issues_opened": gh.issues_opened,
            "issues_closed": gh.issues_closed,
            "releases": gh.releases,
            "repos": gh.repos,
        },
    }
