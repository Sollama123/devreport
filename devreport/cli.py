"""Command-line entry point for DevReport."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from typing import List, Optional

from . import __version__
from .report import as_dict, render_text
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
    parser.add_argument(
        "--json",
        action="store_true",
        help="print the report as JSON instead of text",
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


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        stats = opencode.collect(args.day, db_path=args.db, attribution=args.by)
    except FileNotFoundError as exc:
        print(f"devreport: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - CLI should never traceback at the user
        print(f"devreport: could not read OpenCode data: {exc}", file=sys.stderr)
        return 1

    if args.no_github:
        gh = github.GitHubDay(available=False, error="disabled with --no-github")
    else:
        gh = github.collect(args.day, args.user)

    if args.json:
        print(json.dumps(as_dict(stats, gh), indent=2))
    else:
        print(render_text(stats, gh))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
