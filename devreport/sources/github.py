"""GitHub activity for one day, via the authenticated ``gh`` CLI.

Two endpoints are used:

* ``/users/<login>/events`` — the event feed (pushes, PRs, issues, releases).
  Only public events are returned by this endpoint, and only the most recent
  100 events / 90 days are available.
* ``/search/commits`` — commit counts by author and day. This one does see
  private repositories the authenticated user can access.

Everything is read-only and GitHub is entirely optional: if ``gh`` is missing
or unauthenticated, DevReport still prints the OpenCode half of the report.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date, datetime, time as dtime, timedelta
from typing import Any, List, Optional
from urllib.parse import quote


class GitHubError(RuntimeError):
    pass


def _gh(*args: str) -> str:
    if shutil.which("gh") is None:
        raise GitHubError("gh CLI not found on PATH")
    try:
        proc = subprocess.run(
            ["gh", *args],
            capture_output=True,
            text=True,
            timeout=25,
        )
    except subprocess.TimeoutExpired:
        raise GitHubError("gh timed out")
    if proc.returncode != 0:
        lines = (proc.stderr or proc.stdout).strip().splitlines()
        raise GitHubError(lines[-1] if lines else f"gh exited {proc.returncode}")
    return proc.stdout


def _api(path: str) -> Any:
    return json.loads(_gh("api", path))


def _login() -> str:
    """The authenticated GitHub login. GraphQL is materially faster than REST /user."""
    data = json.loads(_gh("api", "graphql", "-f", "query={viewer{login}}"))
    try:
        return data["data"]["viewer"]["login"]
    except (KeyError, TypeError):
        raise GitHubError("could not determine the authenticated GitHub user")


def _event_day(stamp: str) -> date:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().date()


def _pr_merged(payload: dict) -> bool:
    pr = payload.get("pull_request") or {}
    return pr.get("merged") is True or payload.get("action") == "merged"


@dataclass
class GitHubDay:
    available: bool = True
    error: Optional[str] = None
    commits: int = 0
    pushes: int = 0
    prs_opened: int = 0
    prs_merged: int = 0
    prs_closed: int = 0
    issues_opened: int = 0
    issues_closed: int = 0
    releases: int = 0
    repos: List[str] = field(default_factory=list)


def _commit_count(login: str, day: date) -> int:
    start = datetime.combine(day, dtime.min).astimezone()
    end = datetime.combine(day + timedelta(days=1), dtime.min).astimezone()
    query = f"author:{login} committer-date:{start.isoformat()}..{end.isoformat()}"
    data = _api(f"/search/commits?q={quote(query, safe='')}&per_page=1")
    return int(data.get("total_count") or 0)


def collect(day: date, user: Optional[str] = None) -> GitHubDay:
    """Collect GitHub activity for ``day`` (local timezone)."""
    out = GitHubDay()
    try:
        login = user or _login()

        # The event feed and the commit search are independent; run them in
        # parallel so a report stays well under the 2s budget.
        with ThreadPoolExecutor(max_workers=2) as pool:
            events_future = pool.submit(_api, f"/users/{login}/events?per_page=100")
            commits_future = pool.submit(_commit_count, login, day)
            events = events_future.result()
            out.commits = commits_future.result()

        if isinstance(events, dict):
            raise GitHubError(str(events.get("message") or "unexpected events response"))

        repos = set()
        for event in events:
            stamp = event.get("created_at")
            if not stamp:
                continue
            try:
                if _event_day(stamp) != day:
                    continue
            except ValueError:
                continue

            repo = (event.get("repo") or {}).get("name")
            if repo:
                repos.add(repo)

            kind = event.get("type")
            payload = event.get("payload") or {}
            action = payload.get("action")

            if kind == "PushEvent":
                out.pushes += 1
            elif kind == "PullRequestEvent":
                if action == "opened":
                    out.prs_opened += 1
                elif _pr_merged(payload):
                    out.prs_merged += 1
                elif action == "closed":
                    out.prs_closed += 1
            elif kind == "IssuesEvent":
                if action == "opened":
                    out.issues_opened += 1
                elif action == "closed":
                    out.issues_closed += 1
            elif kind == "ReleaseEvent" and action == "published":
                out.releases += 1

        out.repos = sorted(repos)
        return out
    except GitHubError as exc:
        out.available = False
        out.error = str(exc)
        return out
