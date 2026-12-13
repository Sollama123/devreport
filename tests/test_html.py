from __future__ import annotations

import contextlib
import io
import json
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from devreport.cli import main
from devreport.html_report import render_html
from devreport.sources.github import GitHubDay
from devreport.sources.opencode import DayStats, Usage, _bounds


class HtmlReportTests(unittest.TestCase):
    def test_escape_untrusted_data_and_show_unavailable(self):
        day = DayStats(date(2026, 12, 11), sessions=1,
                       models=[Usage('<script>alert("x")</script>', 1, 0.1)],
                       directories=[Usage('/tmp/<unsafe>', 1, 0.1)])
        html = render_html(day, GitHubDay(available=False, error='<bad>'), [day])
        self.assertNotIn('<script>alert', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('/tmp/&lt;unsafe&gt;', html)
        self.assertIn('GitHub unavailable: &lt;bad&gt;', html)
        self.assertIn('2026-12-11: 1 sessions', html)
        self.assertNotIn('https://', html)

    def test_empty_github_and_zero_activity(self):
        day = DayStats(date(2026, 12, 11))
        html = render_html(day, GitHubDay(), [day])
        self.assertIn('No model activity on this day.', html)
        self.assertIn('No directory activity on this day.', html)
        self.assertIn('0 sessions', html)
        self.assertIn('Commits', html)

    def test_demo_requires_no_sources_and_is_labeled(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch('devreport.cli.opencode.collect', side_effect=AssertionError('read DB')), \
             patch('devreport.cli.github.collect', side_effect=AssertionError('network')):
            path = Path(tmp) / 'report.html'
            self.assertEqual(main(['2026-12-11', '--demo', '--html', '--days', '3', '-o', str(path)]), 0)
            html = path.read_text(encoding='utf-8')
            self.assertIn('DEMO DATA', html)
            self.assertIn('2026-12-09:', html)
            self.assertIn('2026-12-11:', html)
            self.assertNotIn('2026-12-08:', html)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(main(['--demo', '--json']), 0)
            self.assertTrue(json.loads(stdout.getvalue())['demo'])

    def test_html_collects_days_and_github_only_once(self):
        selected = date(2026, 12, 11)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'opencode.db'
            conn = sqlite3.connect(str(db))
            conn.executescript('''
                create table session_v2 (time_created integer, time_updated integer, cost real,
                  tokens_input integer, tokens_output integer, tokens_reasoning integer,
                  tokens_cache_read integer, tokens_cache_write integer, model text, directory text);
                create table session_message (time_created integer, type text);
            ''')
            for offset in (0, 1):
                stamp = _bounds(selected - timedelta(days=offset))[0] + 1000
                conn.execute('insert into session_v2 values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                             (stamp, stamp, 1.25, 100, 20, 2, 3, 4, '{"id":"model"}', '/project'))
                conn.execute('insert into session_message values (?, ?)', (stamp, 'user'))
            conn.commit()
            conn.close()
            output = Path(tmp) / 'report.html'
            with patch('devreport.cli.github.collect', return_value=GitHubDay(commits=3)) as gh:
                self.assertEqual(main([selected.isoformat(), '--db', str(db), '--html', '--days', '2', '-o', str(output)]), 0)
                gh.assert_called_once_with(selected, None)
            html = output.read_text(encoding='utf-8')
            self.assertIn('2026-12-10: 1 sessions, $1.2500', html)
            self.assertIn('2026-12-11: 1 sessions, $1.2500', html)
            self.assertIn('$2.5000', html)
            self.assertIn('model', html)
            self.assertIn('/project', html)

    def test_bad_options_and_missing_database(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for args in (['--days', '0'], ['--days', '32'], ['--open'], ['--json', '--html'],
                         ['0001-01-01', '--html', '--days', '2']):
                with self.assertRaises(SystemExit):
                    main(args)
            self.assertEqual(main(['--db', '/definitely/missing', '--no-github']), 1)

    def test_output_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(['--demo', '--html', '-o', '/definitely/missing/report.html']), 1)


if __name__ == '__main__':
    unittest.main()
