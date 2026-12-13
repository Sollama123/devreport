"""Command-line entry point for DevReport."""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from pathlib import Path
from datetime import date, timedelta
from typing import List, Optional

from . import __version__
from .report import as_dict, render_text
from .html_report import render_html
from .sources import github, opencode


def _parse_day(value: str) -> date:
    text = value.strip().lower()
    if text in ("today", "now"):
        return date.today()
    if text in ("yesterday", "yday"):
        return date.today() - timedelta(days=1)
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"invalid date: {value!r} (use YYYY-MM-DD, 'today' or 'yesterday')"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devreport",
        description="What did I do today? A local daily report over OpenCode sessions and GitHub activity.",
    )
    parser.add_argument(
        "day",
        nargs="?",
        default="today",
        type=_parse_day,
        metavar="DATE",
        help="day to report on: YYYY-MM-DD, 'today' (default) or 'yesterday'",
    )
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument(
        "--json",
        action="store_true",
        help="print the report as JSON instead of text",
    )
    formats.add_argument(
        "--html", action="store_true", help="generate a self-contained visual HTML report"
    )
    parser.add_argument(
        "--days", type=int, default=7, metavar="N",
        help="days of OpenCode history in the HTML report, ending on DATE (1–31; default: 7)",
    )
    parser.add_argument(
        "--output", "-o", metavar="PATH", help="write the report to a file instead of stdout"
    )
    parser.add_argument(
        "--open", action="store_true", help="open the HTML output in your browser (requires --html and --output)"
    )
    parser.add_argument(
        "--demo", action="store_true", help="use fictional preview data; do not access OpenCode or GitHub"
    )
    parser.add_argument(
        "--db",
        metavar="PATH",
        help="path to the OpenCode database (default: ~/.local/share/opencode/opencode.db)",
    )
    parser.add_argument(
        "--user",
        metavar="LOGIN",
        help="GitHub login to query (default: the authenticated gh user)",
    )
    parser.add_argument(
        "--no-github",
        action="store_true",
        help="skip GitHub and report OpenCode activity only",
    )
    parser.add_argument(
        "--by",
        choices=["updated", "created"],
        default="updated",
        help="day attribution for sessions: last active (default, matches opencode-cost) or start day",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def _demo_stats(day: date) -> opencode.DayStats:
    """A deterministic fictional example, clearly labeled in every format."""
    sessions = (day.toordinal() * 7 % 6) + 2
    return opencode.DayStats(
        day=day, sessions=sessions, sessions_started=max(1, sessions - 2),
        turns=sessions * 28, messages=sessions * 31, cost=sessions * 0.32,
        tokens_input=sessions * 182000, tokens_output=sessions * 24000,
        tokens_reasoning=sessions * 5000, tokens_cache_read=sessions * 42000,
        tokens_cache_write=sessions * 8000,
        models=[opencode.Usage("example-model", sessions, sessions * 0.32)],
        directories=[opencode.Usage("~/projects/example", sessions, sessions * 0.32)],
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not 1 <= args.days <= 31:
        parser.error("--days must be between 1 and 31")
    if args.open and (not args.html or not args.output):
        parser.error("--open requires --html and --output")
    if args.html and args.day.toordinal() < args.days:
        parser.error("DATE is too early for the requested --days")

    try:
        if args.demo:
            stats = _demo_stats(args.day)
        else:
            stats = opencode.collect(args.day, db_path=args.db, attribution=args.by)
        history = []
        if args.html:
            for offset in range(args.days - 1, -1, -1):
                day = args.day - timedelta(days=offset)
                history.append(stats if offset == 0 else (
                    _demo_stats(day) if args.demo else
                    opencode.collect(day, db_path=args.db, attribution=args.by)
                ))
    except FileNotFoundError as exc:
        print(f"devreport: {exc}\nTry --demo --html -o report.html for a preview.", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - CLI should never traceback at the user
        print(f"devreport: could not read OpenCode data: {exc}", file=sys.stderr)
        return 1

    if args.demo:
        gh = github.GitHubDay(commits=8, pushes=3, prs_opened=2, prs_merged=1,
                              issues_closed=2, repos=["example/project"])
    elif args.no_github:
        gh = github.GitHubDay(available=False, error="disabled with --no-github")
    else:
        gh = github.collect(args.day, args.user)

    if args.html:
        output = render_html(stats, gh, history, demo=args.demo, attribution=args.by)
    elif args.json:
        data = as_dict(stats, gh)
        if args.demo:
            data["demo"] = True
        output = json.dumps(data, indent=2)
    else:
        output = ("DEMO DATA — fictional preview\n\n" if args.demo else "") + render_text(stats, gh)

    if args.output:
        try:
            Path(args.output).write_text(output + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"devreport: could not write report: {exc}", file=sys.stderr)
            return 1
        if args.open:
            if not webbrowser.open(Path(args.output).resolve().as_uri()):
                print("devreport: could not open browser; report was saved", file=sys.stderr)
                return 1
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
