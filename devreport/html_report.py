"""Self-contained, offline-friendly HTML dashboard for a daily report."""
from __future__ import annotations

from html import escape
from typing import List

from .report import format_cost, format_int, format_tokens, shorten_path
from .sources.github import GitHubDay
from .sources.opencode import DayStats


def _e(value: object) -> str:
    return escape(str(value), quote=True)


def _metric(label: str, value: str, detail: str, accent: str) -> str:
    return (f'<article class="metric {accent}"><span class="metric-label">{_e(label)}</span>'
            f'<strong>{_e(value)}</strong><span class="metric-detail">{_e(detail)}</span></article>')


def _breakdown(items, empty: str, paths: bool = False) -> str:
    if not items:
        return f'<p class="empty">{_e(empty)}</p>'
    maximum = max(item.sessions for item in items) or 1
    rows = []
    for item in items:
        name = shorten_path(item.name or "unknown") if paths else (item.name or "unknown")
        width = max(0, min(100, item.sessions / maximum * 100))
        rows.append(f'''<li><div class="row"><span class="item-name" title="{_e(name)}">{_e(name)}</span>
          <span class="row-value">{format_int(item.sessions)} <span>sessions</span> · {_e(format_cost(item.cost))}</span></div>
          <div class="track"><div class="fill" style="width:{width:.2f}%"></div></div></li>''')
    return '<ul class="breakdown">' + ''.join(rows) + '</ul>'


def render_html(stats: DayStats, gh: GitHubDay, history: List[DayStats], *, demo: bool = False,
                attribution: str = "updated") -> str:
    """Render a report without remote assets, JavaScript dependencies or network requests.

    History is chronological and includes the selected day. GitHub data is only
    collected for that selected day, not for every day in the trend.
    """
    max_sessions = max((day.sessions for day in history), default=0) or 1
    bars = []
    for day in history:
        height = day.sessions / max_sessions * 100
        label = f'{day.day.isoformat()}: {day.sessions} sessions, {format_cost(day.cost)}'
        bars.append(f'<li tabindex="0" title="{_e(label)}" aria-label="{_e(label)}"><span class="bar-value">{day.sessions}</span>'
                    f'<div class="bar-rail"><div class="bar" style="height:{height:.2f}%"></div></div>'
                    f'<span class="bar-date">{day.day.strftime("%b %d")}</span></li>')
    github_metrics = [("Commits", gh.commits), ("Pushes", gh.pushes),
                      ("PRs opened", gh.prs_opened), ("PRs merged", gh.prs_merged),
                      ("PRs closed", gh.prs_closed), ("Issues opened", gh.issues_opened),
                      ("Issues closed", gh.issues_closed), ("Releases", gh.releases)]
    if gh.available:
        gh_content = '<div class="github-grid">' + ''.join(
            f'<div><strong>{format_int(value)}</strong><span>{_e(label)}</span></div>'
            for label, value in github_metrics) + '</div>'
        if gh.repos:
            gh_content += '<p class="repos"><b>Repositories</b> ' + ', '.join(_e(repo) for repo in gh.repos) + '</p>'
        gh_content += '<p class="note">Event activity is public-only and limited to the latest 100 events / 90 days. Commit search may include private repositories.</p>'
    else:
        gh_content = f'<p class="empty">GitHub unavailable: {_e(gh.error or "unknown reason")}</p>'
    subtitle = "Fictional preview data · no local data accessed" if demo else "Your local development activity, at a glance"
    attribution_label = "last active" if attribution == "updated" else "started"
    trend_total = sum(day.sessions for day in history)
    trend_cost = sum(day.cost for day in history)
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DevReport · {_e(stats.day.isoformat())}</title><style>
:root{{--ink:#18243c;--muted:#66738b;--line:#e6eaf2;--blue:#5a5de8;--bg:#f5f7fb}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
.shell{{max-width:1240px;margin:auto;padding:38px 32px 56px}}header{{display:flex;justify-content:space-between;align-items:center;gap:20px;margin-bottom:36px}}
.brand{{display:flex;align-items:center;gap:12px;font-size:17px;font-weight:750;letter-spacing:-.04em}}.mark{{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:#242a52;color:white;font-size:19px}}
.badge{{border:1px solid #dfe5ef;border-radius:999px;padding:7px 12px;background:white;color:#65718a;font-size:12px;font-weight:650}}
.eyebrow{{color:var(--blue);font-size:11px;font-weight:800;letter-spacing:.15em;text-transform:uppercase}}h1{{font-size:clamp(30px,4vw,43px);letter-spacing:-.05em;line-height:1.15;margin:8px 0}}.intro{{display:flex;align-items:end;justify-content:space-between;gap:20px;margin-bottom:25px}}.intro p{{color:var(--muted);margin:0}}.date{{font-weight:650;background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px 15px;white-space:nowrap}}
.metrics{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}}.metric,.panel{{background:#fff;border:1px solid var(--line);border-radius:16px;box-shadow:0 5px 20px rgba(34,47,83,.035)}}.metric{{padding:20px;position:relative;overflow:hidden}}.metric:before{{content:"";position:absolute;top:0;left:0;right:0;height:3px;background:var(--accent)}}.metric-label,.metric-detail{{display:block;color:var(--muted)}}.metric-label{{font-size:12px;font-weight:650}}.metric strong{{display:block;font-size:30px;letter-spacing:-.05em;line-height:1.3;margin:10px 0 4px}}.metric-detail{{font-size:12px}}.purple{{--accent:#7168ef}}.teal{{--accent:#30b5a4}}.orange{{--accent:#eea654}}.pink{{--accent:#e57b9d}}
.layout{{display:grid;grid-template-columns:1.35fr 1fr;gap:16px;margin-top:16px}}.panel{{padding:23px;min-width:0}}.wide{{grid-column:1/-1}}.panel-head{{display:flex;align-items:start;justify-content:space-between;gap:12px}}h2{{font-size:16px;letter-spacing:-.025em;margin:0}}.sub{{color:var(--muted);font-size:12px;margin:4px 0 0}}.pill{{color:#595bcd;background:#f0f0ff;border-radius:8px;padding:5px 9px;font-size:11px;font-weight:700;white-space:nowrap}}
.trend-summary{{display:flex;gap:26px;margin-top:20px}}.trend-summary strong{{font-size:20px;letter-spacing:-.04em}}.trend-summary span{{color:var(--muted);font-size:12px;margin-left:5px}}.chart-scroll{{overflow-x:auto}}.chart{{display:flex;align-items:end;gap:10px;height:150px;list-style:none;padding:0;margin:18px 0 0;min-width:max-content}}.chart li{{display:flex;align-items:center;flex-direction:column;justify-content:end;height:100%;width:46px}}.bar-rail{{width:100%;height:100px;display:flex;align-items:end;justify-content:center;border-bottom:1px solid #e7ebf3}}.bar{{width:22px;max-width:80%;background:linear-gradient(#8a83f8,#5a5de8);border-radius:5px 5px 0 0}}.bar-value{{font-size:11px;color:#77839a}}.bar-date{{font-size:10px;color:#8490a5;margin-top:6px;white-space:nowrap}}
.breakdown{{list-style:none;padding:0;margin:22px 0 0}}.breakdown li+li{{margin-top:17px}}.row{{display:flex;justify-content:space-between;gap:12px;font-size:12px}}.item-name{{font-weight:650;overflow-wrap:anywhere}}.row-value{{white-space:nowrap;color:#56637b;font-weight:650}}.row-value span{{color:#95a0b2;font-weight:400}}.track{{height:6px;background:#f0f2f8;border-radius:10px;margin-top:8px}}.fill{{height:100%;background:#7772eb;border-radius:10px}}
.github-grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:20px}}.github-grid div{{background:#f7f8fc;border-radius:10px;padding:13px}}.github-grid strong,.github-grid span{{display:block}}.github-grid strong{{font-size:20px}}.github-grid span,.note,.repos{{font-size:12px;color:var(--muted)}}.repos{{overflow-wrap:anywhere}}.repos b{{color:var(--ink);margin-right:8px}}.note{{margin:16px 0 0}}.empty{{color:var(--muted);padding:16px 0 0}}footer{{color:#8b96a9;font-size:12px;margin-top:24px}}button{{font:inherit;cursor:pointer;color:#555ac8;background:white;border:1px solid var(--line);border-radius:9px;padding:7px 11px}}
@media(max-width:760px){{.shell{{padding:24px 16px}}.metrics{{grid-template-columns:repeat(2,1fr)}}.layout{{grid-template-columns:1fr}}.wide{{grid-column:auto}}.intro{{align-items:start;flex-direction:column}}.github-grid{{grid-template-columns:repeat(2,1fr)}}}}@media print{{body{{background:white}}.shell{{padding:0;max-width:none}}button{{display:none}}.panel,.metric{{box-shadow:none;break-inside:avoid}}}}
</style></head><body><main class="shell"><header><div class="brand"><span class="mark">✳</span> DevReport</div><div><span class="badge">{'DEMO DATA' if demo else 'LOCAL REPORT'}</span> <button type="button" onclick="window.print()">Print / save PDF</button></div></header>
<section class="intro"><div><div class="eyebrow">Your daily overview</div><h1>Make the work visible.</h1><p>{_e(subtitle)}</p></div><div class="date">{_e(stats.day.strftime('%A, %B %d, %Y'))}</div></section>
<section class="metrics" aria-label="Daily metrics">
{_metric('Sessions', format_int(stats.sessions), f'{format_int(stats.sessions_started)} started on this day', 'purple')}
{_metric('Conversation turns', format_int(stats.turns), f'{format_int(stats.messages)} total messages', 'teal')}
{_metric('Tokens', format_tokens(stats.tokens_total), f'{format_tokens(stats.tokens_input)} in · {format_tokens(stats.tokens_output)} out', 'orange')}
{_metric('Estimated cost', format_cost(stats.cost), 'OpenCode reported cost', 'pink')}
</section><div class="layout"><section class="panel"><div class="panel-head"><div><h2>Activity over time</h2><p class="sub">Sessions by {attribution_label} day · local time</p></div><span class="pill">{len(history)} {'day' if len(history) == 1 else 'days'}</span></div>
<div class="trend-summary"><div><strong>{format_int(trend_total)}</strong><span>sessions</span></div><div><strong>{_e(format_cost(trend_cost))}</strong><span>cost</span></div></div>
<div class="chart-scroll"><ul class="chart" aria-label="Daily sessions; hover or focus for date and cost">{''.join(bars)}</ul></div><p class="note">Each session and its full cost are attributed to its {attribution_label} day, not split across days. Turns are counted by message day.</p></section>
<section class="panel"><div class="panel-head"><div><h2>Models</h2><p class="sub">Sessions and cost by model</p></div><span class="pill">{len(stats.models)} total</span></div>{_breakdown(stats.models, 'No model activity on this day.')}</section>
<section class="panel"><div class="panel-head"><div><h2>Directories</h2><p class="sub">Where your sessions happened</p></div><span class="pill">{len(stats.directories)} total</span></div>{_breakdown(stats.directories, 'No directory activity on this day.', paths=True)}</section>
<section class="panel"><div class="panel-head"><div><h2>Token details</h2><p class="sub">Reported by OpenCode for this day</p></div></div><div class="github-grid">{''.join(f'<div><strong>{_e(format_tokens(value))}</strong><span>{_e(label)}</span></div>' for label, value in [('Input', stats.tokens_input), ('Output', stats.tokens_output), ('Reasoning', stats.tokens_reasoning), ('Cache read', stats.tokens_cache_read), ('Cache write', stats.tokens_cache_write)])}</div><p class="note">Total tokens are input plus output; reasoning and cache figures are shown separately.</p></section>
<section class="panel wide"><div class="panel-head"><div><h2>GitHub activity</h2><p class="sub">Selected day only</p></div><span class="pill">{'Connected' if gh.available else 'Unavailable'}</span></div>{gh_content}</section></div>
<footer>Generated by DevReport · Data stays in this file. Share it only with people you trust.</footer></main></body></html>'''
