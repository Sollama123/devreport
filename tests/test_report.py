from __future__ import annotations

import unittest
from datetime import date

from devreport.cli import _parse_day
from devreport.report import as_dict, format_tokens, render_text, shorten_path
from devreport.sources.github import GitHubDay
from devreport.sources.opencode import DayStats, Usage


def sample_stats() -> DayStats:
    return DayStats(
        day=date(2026, 12, 11),
        sessions=7,
        sessions_started=4,
        turns=1261,
        messages=1300,
        cost=6.367292,
        tokens_input=27_500_000,
        tokens_output=1_400_000,
        models=[
            Usage(name="deepseek-v4.1-flash-free", sessions=3, cost=5.2230),
            Usage(name="deepseek/deepseek-v4.1-flash", sessions=2, cost=0.5106),
        ],
        directories=[Usage(name="/Users/someone/projects/app", sessions=2, cost=1.0)],
    )


class ReportTests(unittest.TestCase):
    def test_render_contains_headline_fields(self):
        out = render_text(sample_stats(), GitHubDay(commits=16, pushes=2, prs_opened=7))
        self.assertIn("DevReport · 2026-12-11 · Friday", out)
        self.assertIn("7 active (4 started)", out)
        self.assertIn("1,261", out)
        self.assertIn("$6.3673", out)
        self.assertIn("16 commits", out)
        self.assertIn("7 PRs opened", out)

    def test_render_handles_empty_day(self):
        out = render_text(DayStats(day=date(2026, 12, 1)), GitHubDay())
        self.assertIn("sessions    none", out)
        self.assertIn("no activity", out)

    def test_render_shows_github_error(self):
        out = render_text(
            DayStats(day=date(2026, 12, 1)),
            GitHubDay(available=False, error="gh not authenticated"),
        )
        self.assertIn("unavailable — gh not authenticated", out)

    def test_json_shape(self):
        data = as_dict(sample_stats(), GitHubDay(commits=1))
        self.assertEqual(data["date"], "2026-12-11")
        self.assertEqual(data["opencode"]["sessions"], 7)
        self.assertEqual(data["opencode"]["tokens"]["total"], 28_900_000)
        self.assertEqual(data["github"]["commits"], 1)
        self.assertTrue(data["github"]["available"])

    def test_token_formatting(self):
        self.assertEqual(format_tokens(999), "999")
        self.assertEqual(format_tokens(1_500), "1.5k")
        self.assertEqual(format_tokens(2_500_000), "2.5M")

    def test_shorten_path(self):
        import os

        self.assertEqual(shorten_path(os.path.expanduser("~/projects/app")), "~/projects/app")
        self.assertEqual(shorten_path("/opt/elsewhere"), "/opt/elsewhere")


class DateParsingTests(unittest.TestCase):
    def test_iso(self):
        self.assertEqual(_parse_day("2026-12-09"), date(2026, 12, 9))

    def test_today(self):
        self.assertEqual(_parse_day("today"), date.today())

    def test_invalid(self):
        import argparse

        with self.assertRaises(argparse.ArgumentTypeError):
            _parse_day("not-a-date")


if __name__ == "__main__":
    unittest.main()
