# DevReport — Project Overview

**A local, read-only daily report over AI coding-agent sessions and GitHub activity.**

| | |
|---|---|
| **Status** | Beta — v0.1.0 |
| **Repo** | <https://github.com/Sollama123/devreport> (public) |
| **Owner** | [@Sollama123](https://github.com/Sollama123) |
| **Created** | 2026-12-11 |
| **Stack** | Python 3.9+ · standard library only · SwiftUI `MenuBarExtra` planned |
| **License** | MIT |
| **Data** | Local only. Read-only. No accounts, no cloud, no telemetry. |

> This document is the long-form overview: what DevReport is, why it exists, how
> it works, what is verified, what is missing, and where it is going. If you only
> read one section, read [§1](#1-executive-summary) and [§9](#9-correctness--verification).

---

## Table of contents

1. [Executive summary](#1-executive-summary)
2. [The problem](#2-the-problem)
3. [What DevReport does](#3-what-devreport-does)
4. [See it](#4-see-it)
5. [Architecture](#5-architecture)
6. [Data sources](#6-data-sources)
7. [The day-attribution model](#7-the-day-attribution-model)
8. [What the numbers mean](#8-what-the-numbers-mean)
9. [Correctness & verification](#9-correctness--verification)
10. [CLI reference](#10-cli-reference)
11. [JSON output](#11-json-output)
12. [Design principles & decisions](#12-design-principles--decisions)
13. [Known limitations (beta)](#13-known-limitations-beta)
14. [Roadmap](#14-roadmap)
15. [Development guide](#15-development-guide)
16. [Privacy & security](#16-privacy--security)
17. [FAQ](#17-faq)
18. [Glossary](#18-glossary)
19. [Changelog](#19-changelog)
20. [Appendix: exact SQL](#20-appendix-exact-sql)

---

## 1. Executive summary

DevReport answers one question: **“what did I actually do today?”**

Developers who work through AI coding agents generate an enormous amount of
activity that leaves no trace in `git log`: sessions, turns, tokens, spend,
model choices, directories touched. DevReport reads the traces those tools
already write to disk — today that means the local **OpenCode SQLite database**
plus **GitHub activity via the authenticated `gh` CLI** — and rolls them into one
readable report per day.

One line per day, e.g.:

> **2026-12-09** · 6 sessions · 5.3M tokens · $2.07 · 31 commits · 9 PRs opened

**Current state (v0.1.0, beta):** the command-line app is complete and verified.
It reports today or any prior day, as formatted text or JSON, in under two
seconds, with **zero third-party dependencies**. A native macOS menu-bar app is
the next milestone.

**What exists today**

- `devreport` — today’s report.
- `devreport 2026-12-04` — any prior day.
- `devreport yesterday` — convenience keyword.
- `--json` — stable machine-readable output, intended as the UI contract.
- `--by created|updated`, `--no-github`, `--db PATH`, `--user LOGIN`.
- A 9-test suite that runs offline.
- Full documentation: this file, [README](README.md), [VISION](VISION.md).

**What does not exist yet**

- The menu-bar app (v1).
- The local history cache and sparkline (v1.5).
- Readers for Claude Code / Codex logs (v2).

---

## 2. The problem

### 2.1 Work became invisible

A developer’s day used to be legible through commits: each commit is a durable,
timestamped artifact with a message. AI agents changed the shape of the day
without changing the tools that record it. A single afternoon can now contain:

- 6 agent sessions across 3 projects,
- 400 turns,
- 30 million tokens,
- $7 of spend,
- 2 commits.

Git records the last line only. Cost dashboards record the fourth line only, and
usually as a running total rather than a per-day story. Nothing reconstructs the
whole day, and nothing makes past days browsable.

### 2.2 Existing tools cover halves

| Tool type | Examples | What it shows | What it misses |
|---|---|---|---|
| Cost trackers | `opencode-cost`, `codeburn`, `tokenrunway`, `QuotaBar` | spend, quotas | the work itself, history as narrative |
| Git viewers | `git log`, GitHub UI | commits, PRs | agent activity, tokens, spend |
| System monitors | `exelban/stats` | CPU, RAM, battery | everything developer-specific |

DevReport is deliberately the missing third column: a **daily rollup across
agent activity and GitHub**, with history.

### 2.3 Why this is cheap to build

The expensive parts already exist:

- OpenCode stores sessions, messages, cost, and token counts in SQLite with
  millisecond timestamps.
- GitHub stores events and commits behind a well-documented API.
- `opencode-cost` already proved the database queries and the read-only
  access pattern.

DevReport is a **reader**, not a new data-collection pipeline. There is no agent
instrumentation, no daemon, no upload, no schema to migrate.

---

## 3. What DevReport does

### 3.1 Today

```
$ devreport
DevReport · 2026-12-12 · Saturday

  sessions    2 active
  turns       14
  tokens      25.9M  (in 24.7M · out 1.1M)
  cost        $5.2230

  models
    deepseek-v4.1-flash-free   2 sessions     $5.2230

  directories
    ~   2 sessions

  GitHub
    no activity
```

### 3.2 Any prior day

```
$ devreport 2026-12-09
DevReport · 2026-12-09 · Wednesday

  sessions    6 active (7 started)
  turns       2,089
  tokens      5.3M  (in 4.9M · out 477.9k)
  cost        $2.0737

  models
    deepseek/deepseek-v4.1-flash   6 sessions     $2.0737

  directories
    ~   6 sessions

  GitHub
    31 commits · 6 pushes · 9 PRs opened · 9 PRs merged
    repos  OLLAMA123/top-frame, Sollama123/canvas-brief
```

### 3.3 Machine-readable

`--json` emits the same data as a stable object (see [§11](#11-json-output)).
This exists so the future menu-bar app can shell out to the CLI and have one
source of truth instead of reimplementing the queries.

### 3.4 Designed around three horizons

1. **Today** — one honest rollup, one click away (v0 CLI done, v1 menubar next).
2. **History** — every day cached locally, browsable, with a sparkline (v1.5).
3. **Memory** — a private, queryable record of AI-assisted work (v2+).

The long-term product thesis is in [VISION.md](VISION.md).

---

## 4. See it

### 4.1 Text output

The default renderer is plain text, aligned for a terminal, no color, no
dependencies. Sections appear only when they have data:

- `sessions` — active sessions that day, plus how many *started* that day.
- `turns` — user + assistant messages created that day.
- `tokens` — total in/out, abbreviated (`28.9M`, `477.9k`).
- `cost` — dollar amount to four decimal places.
- `models` — per-model session counts and spend, capped at 8 rows.
- `directories` — per-directory session counts, capped at 6 rows, `~`-shortened.
- `GitHub` — commits, pushes, PRs, issues, releases, plus repo names (capped at 4
  with a `+N more` suffix).

### 4.2 JSON output

```json
{
  "date": "2026-12-12",
  "opencode": {
    "sessions": 2,
    "sessions_started": 0,
    "turns": 14,
    "messages": 19,
    "cost": 5.223015,
    "tokens": {
      "input": 24730366,
      "output": 1144293,
      "reasoning": 2038979,
      "cache_read": 651506199,
      "cache_write": 0,
      "total": 25874659
    },
    "models": [
      { "id": "deepseek-v4.1-flash-free", "sessions": 2, "cost": 5.223015 }
    ],
    "directories": [
      { "path": "/Users/samuelkaplan", "sessions": 2, "cost": 5.223015 }
    ]
  },
  "github": {
    "available": true,
    "error": null,
    "commits": 0,
    "pushes": 0,
    "prs_opened": 0,
    "prs_merged": 0,
    "prs_closed": 0,
    "issues_opened": 0,
    "issues_closed": 0,
    "releases": 0,
    "repos": []
  }
}
```

### 4.3 Graceful degradation

- No OpenCode database → clean error on stderr, exit 1.
- No `gh`, no network, or not authenticated → the OpenCode half still prints;
  the GitHub section says `unavailable — <reason>`.
- Explicitly offline → `--no-github`.

---

## 5. Architecture

### 5.1 Shape

```
┌────────────────────┐   read-only SQLite (mode=ro)   ┌────────────────────┐
│  OpenCode database │ ─────────────────────────────▶ │ sources/opencode.py│
│  ~/.local/share/   │                                └─────────┬──────────┘
│  opencode/         │                                          │ DayStats
│  opencode.db       │                                          ▼
└────────────────────┘                                 ┌────────────────────┐
                                                       │      report.py     │──▶ text
┌────────────────────┐   gh api ×2 (parallel)         │  render / as_dict  │──▶ JSON
│      GitHub        │ ─────────────────────────────▶ └────────────────────┘
│  events + commits  │        sources/github.py                 ▲
└────────────────────┘                                          │ GitHubDay
                                                                │
                                                       ┌────────────────────┐
                                                       │       cli.py       │
                                                       │ argparse + dispatch│
                                                       └────────────────────┘
```

### 5.2 Modules

| Path | Responsibility | Notes |
|---|---|---|
| `devreport/cli.py` | Argument parsing, date keywords, error handling, dispatch | Entry point for `python -m devreport` and the `devreport` script |
| `devreport/report.py` | Text rendering and JSON serialization | Pure functions; no I/O; unit-tested |
| `devreport/sources/opencode.py` | Read-only SQLite access | Opens `mode=ro`; returns `DayStats` dataclasses |
| `devreport/sources/github.py` | `gh` CLI access | Parallel calls; returns `GitHubDay`; never raises at the caller |
| `tests/test_report.py` | Offline smoke tests | 9 tests, no network, no database |

### 5.3 Data flow

1. `cli.py` parses the day (`today`, `yesterday`, or ISO date) and flags.
2. `opencode.collect()` computes local-day epoch bounds, opens the DB
   read-only, runs four aggregate queries, returns `DayStats`.
3. `github.collect()` resolves the login (GraphQL), then runs the event feed and
   commit search **in parallel**, filters events to the local day, returns
   `GitHubDay`.
4. `report.render_text()` or `report.as_dict()` produces output.

### 5.4 Performance

Measured on the owner’s machine (Apple Silicon, 157 MB database):

| Path | Cold | Warm |
|---|---|---|
| `devreport` (OpenCode + GitHub) | 1.88s | 1.27s |
| `devreport --no-github` | ~0.1s | ~0.1s |
| Full test suite | <0.1s | <0.1s |

The two GitHub calls dominate. Mitigations already in place:

- GraphQL `{viewer{login}}` (~0.35s) instead of REST `/user` (~0.78s).
- Events and commit search run concurrently.
- OpenCode queries are indexed and return in milliseconds.

The stated goal is **<2s for a full report**, which holds on this machine.

---

## 6. Data sources

### 6.1 OpenCode database (primary)

**Path:** `~/.local/share/opencode/opencode.db` (~157 MB at the time of writing)

**Access:** `sqlite3 file:…?mode=ro` — the file is never opened for writing.

**Tables used**

`session_v2` — one row per session. Fields of interest:

| Column | Type | Meaning |
|---|---|---|
| `id` | text | Session id (`ses_…`) |
| `project_id` | text | Joins to `project` |
| `directory` | text | Working directory recorded for the session |
| `title` | text | Human-readable session title |
| `model` | text (JSON) | e.g. `{"id":"deepseek-v4.1-flash-free","providerID":"opencode"}` |
| `cost` | real | Authoritative spend for the session |
| `tokens_input/output/reasoning/cache_read/cache_write` | int | Lifetime counters |
| `time_created`, `time_updated` | int | **Milliseconds** since epoch |

`session_message` — one row per message/event in a session (`type` is one of
`user`, `assistant`, `system`, `idle`, `compaction`, `synthetic`,
`agent-switched`, `model-switched`). Used for **turn counts**.

**Gotchas, verified the hard way**

1. The time column is **`time_created`**, not `created`. A query using `created`
   silently returns nothing.
2. `model` is a **JSON string**. Extract ids with
   `json_extract(model, '$.id')`; some ids include a provider prefix
   (`deepseek/deepseek-v4.1-flash`), others do not (`deepseek-v4.1-flash-free`).
3. Session `cost` and token columns are **lifetime totals**, not per-day values.
   DevReport therefore attributes each session to a day (see §7).
4. `project_directory` can be empty; `session_v2.directory` is the reliable
   field today. On this machine all sessions currently record
   `/Users/samuelkaplan`, so the directories section is homogeneous — accurate,
   if not yet interesting.

### 6.2 GitHub (secondary)

**Access:** authenticated `gh` CLI (`/opt/homebrew/bin/gh`), account
`Sollama123`. Never tokens in URLs.

Two endpoints:

1. **`GET /users/<login>/events?per_page=100`** — pushes, pull requests,
   issues, releases. Limitations: **public events only**, most recent 100
   events, 90-day window. Filtered to the requested **local** day.
2. **`GET /search/commits?q=author:<login> committer-date:<start>..<end>`** —
   commit counts. Paginated count only (`per_page=1`, read `total_count`).
   Search is authenticated, so commits in private repositories the user can
   access are included. Search indexes the default branch and may lag slightly.

Counted event types:

| Event | Counted as |
|---|---|
| `PushEvent` | pushes |
| `PullRequestEvent` action `opened` | PRs opened |
| `PullRequestEvent` action `merged`, or `closed` + `merged=true` | PRs merged |
| `PullRequestEvent` action `closed` (not merged) | PRs closed |
| `IssuesEvent` action `opened` / `closed` | issues opened / closed |
| `ReleaseEvent` action `published` | releases |

Any event on the day adds its repository to the `repos` list, even if it is not
one of the counted types (e.g. issue comments).

**Note on payload shape:** this environment’s event payloads are slim — pushes
carry no commit list, and PR payloads may omit `merged`. That is why commits are
counted through commit search rather than `payload.commits`.

### 6.3 Sources deliberately not used

| Source | Why not |
|---|---|
| `~/.zsh_history` | 568 lines, **no timestamps** — cannot attribute to a day |
| `~/.claude/projects`, `~/.codex/sessions` | Not present on this machine; v2 |
| OpenCode server API | Only needed for live context (`opencode-cost`); not for history |

---

## 7. The day-attribution model

This is the most important subtlety in the product, and the one most likely to
confuse a reader of the numbers.

### 7.1 The problem

A session row has two timestamps and one set of lifetime totals. If a session
starts at 23:50 on Monday and is last active at 00:10 on Tuesday, where does its
$3 of spend belong? The database does not store per-message cost, so it cannot
be split exactly.

### 7.2 The two available answers

| Mode | Bucket column | Behaviour | Use |
|---|---|---|---|
| `updated` (default) | `time_updated` | All of the session’s cost/tokens land on the day it was **last active** | Matches `opencode-cost`; “what did I spend today?” |
| `created` | `time_created` | All of it lands on the day the session **started** | “What did I start today?” |

`--by created` exposes the second mode. Both are honest; neither is exact for
sessions crossing midnight.

### 7.3 Why `updated` is the default

The brief’s definition of done says spend must match `opencode-cost`, which
buckets by `time_updated`. Matching the existing source of truth was judged more
important than a theoretical ideal. The CLI makes the alternative one flag away.

### 7.4 Worked example

Session `ses_x`: created 2026-12-09 23:40, updated 2026-12-10 00:20, cost $0.90.

- `devreport 2026-12-09` (default) → session counted on **Dec 10**, $0.90.
- `devreport 2026-12-09 --by created` → session counted on **Dec 9**, $0.90.

Documented, visible, and not silently pretending precision that does not exist.

---

## 8. What the numbers mean

| Field | Definition | Caveat |
|---|---|---|
| **Sessions (active)** | Sessions whose `time_updated` falls in the local day | A session touched at 00:00:01 counts that day |
| **Sessions (started)** | Sessions whose `time_created` falls in the day | Subset of interest, not necessarily of “active” |
| **Turns** | `session_message` rows of type `user` or `assistant` created that day | Excludes `system`, `idle`, `compaction`, `synthetic`, switches |
| **Messages** | All `session_message` rows that day | Shown only in JSON |
| **Tokens in / out** | Sum of session lifetime `tokens_input` / `tokens_output` | Not per-message; see attribution |
| **Total tokens** | input + output | Cache/reasoning tokens are exposed in JSON separately |
| **Cost** | Sum of `session_v2.cost` | Authoritative spend; do not recompute from token averages |
| **Top models** | `json_extract(model,'$.id')`, grouped | Provider prefix varies |
| **Directories** | `session_v2.directory`, grouped | Often the launch directory, not the repo |
| **Commits** | Commit search `total_count` for author + local day | Search lags; default branch only |
| **Pushes** | Count of `PushEvent`s | A push may contain many commits |
| **PRs opened / merged / closed** | Event actions | Public events feed only |
| **Issues opened / closed** | `IssuesEvent` actions | Public events feed only |
| **Releases** | `ReleaseEvent` action `published` | Public events feed only |

---

## 9. Correctness & verification

### 9.1 Method

Every headline number is cross-checked against the system that owns it:

1. **Spend** — compare `devreport` cost against `opencode-cost` (same database,
   same `time_updated` bucketing).
2. **GitHub counts** — compare against `gh api` output and commit search.
3. **Runtime** — `/usr/bin/time -p` over repeated runs.
4. **Tests** — `python3 -m unittest discover -s tests -v`.

### 9.2 Results (2026-12-11/12)

| Check | Expected | Observed | Verdict |
|---|---|---|---|
| Today’s spend (`2026-12-11`) | `$6.37` (`opencode-cost`) | `$6.3673` | ✅ |
| Commits (`2026-12-11`) | 16 (commit search) | 16 | ✅ |
| PRs opened / merged | 7 / 6 (event feed) | 7 / 6 | ✅ |
| Full report runtime | <2s | 1.27–1.88s | ✅ |
| Offline report | <0.2s | ~0.1s | ✅ |
| Test suite | all pass | 9/9 | ✅ |

### 9.3 Why trust the cost column

Session `cost` is written by OpenCode itself. Recomputing from lifetime tokens
would be wrong: a session’s context grows, and cache reads/pricing vary by
model. The brief is explicit about this — **use `cost` directly**. DevReport
does.

---

## 10. CLI reference

```
usage: devreport [-h] [--json] [--db PATH] [--user LOGIN] [--no-github]
                 [--by {updated,created}] [--version] [DATE]
```

| Argument | Default | Description |
|---|---|---|
| `DATE` | `today` | `YYYY-MM-DD`, `today`, `yesterday` |
| `--json` | off | Emit JSON instead of text |
| `--db PATH` | `~/.local/share/opencode/opencode.db` | Alternate OpenCode database |
| `--user LOGIN` | authenticated `gh` user | Override GitHub login |
| `--no-github` | off | Skip GitHub entirely (offline mode) |
| `--by {updated,created}` | `updated` | Session day attribution |
| `--version` | — | Print version |
| `-h`, `--help` | — | Help |

### Examples

```sh
devreport                          # today, text
devreport 2026-12-04               # a specific day
devreport yesterday                # convenience keyword
devreport --json                   # machine-readable
devreport --json --no-github       # fast local-only JSON
devreport --by created 2026-12-09  # attribute sessions to their start day
devreport --db /tmp/copy.db        # alternate database
```

### Exit codes

| Code | Meaning |
|---|---|
| 0 | Report printed |
| 1 | Database missing/unreadable |
| 2 | Invalid arguments (argparse) |

### Environment

| Variable | Effect |
|---|---|
| `OPENCODE_DB` | Default database path, overridden by `--db` |

---

## 11. JSON output

Top-level object:

| Field | Type | Notes |
|---|---|---|
| `date` | string | ISO local date |
| `opencode` | object | Present even when nothing happened |
| `opencode.sessions` | int | Active sessions |
| `opencode.sessions_started` | int | Sessions created that day |
| `opencode.turns` | int | user + assistant messages |
| `opencode.messages` | int | All message rows |
| `opencode.cost` | float | Rounded to 6 dp in JSON |
| `opencode.tokens` | object | `input`, `output`, `reasoning`, `cache_read`, `cache_write`, `total` |
| `opencode.models` | array | `{id, sessions, cost}`, sorted by cost desc |
| `opencode.directories` | array | `{path, sessions, cost}`, sorted by sessions desc |
| `github.available` | bool | False if `gh` failed or `--no-github` |
| `github.error` | string/null | Reason for unavailability |
| `github.commits` | int | Commit search count |
| `github.pushes` | int | Push events |
| `github.prs_opened` | int | PR opened events |
| `github.prs_merged` | int | PR merged events |
| `github.prs_closed` | int | PR closed without merge |
| `github.issues_opened` | int | Issue opened events |
| `github.issues_closed` | int | Issue closed events |
| `github.releases` | int | Published releases |
| `github.repos` | array | Repos with any event that day, sorted |

The JSON shape is intended to be the **contract** for the v1 menu-bar app.

---

## 12. Design principles & decisions

### 12.1 Principles

- **Local-first.** Everything lives on the Mac. No accounts, no cloud, no
  telemetry.
- **Read-only.** The OpenCode database is opened with `mode=ro`. DevReport can
  under-report a schema it does not understand; it can never corrupt one.
- **One source of truth.** The CLI owns the numbers; the future UI consumes
  `--json` rather than reimplementing queries.
- **Boring stack.** Python standard library and `sqlite3`. No dependency tree to
  rot, audit, or install.
- **Fast.** A report should feel like `git status`. Budget: <2s.
- **Reversible.** Uninstall is deleting a symlink and a venv.

### 12.2 Decisions

| Decision | Rationale |
|---|---|
| CLI before UI | Prove the numbers before designing around them |
| Python 3 stdlib | Zero deps; easy to cross-check against `opencode-cost` |
| `--json` from day one | Locks the interface the SwiftUI app will consume |
| `time_updated` default | Matches `opencode-cost`; `--by created` available |
| GraphQL login + parallel `gh` calls | Keeps full reports under 2s |
| `gh` CLI rather than HTTP tokens | Standing owner rule: no tokens in URLs, use `gh` |
| Sentinels for GitHub failure | A broken network must not hide the local half |
| Plain text, no color | Pipes, logs, and diffs stay clean |

### 12.3 Rejected alternatives

| Option | Why rejected |
|---|---|
| Electron / Tauri shell | Overkill for a menu-bar reader; native is lighter |
| Cloud sync / accounts | Contradicts local-first and adds a backend for no benefit |
| Shell-history mining | History is not timestamped on this machine |
| Recomputing cost from tokens | Misleading; `cost` is authoritative |
| Live session HUD | Different, crowded product; brief explicitly excludes |
| System monitor | Owner already runs one |

---

## 13. Known limitations (beta)

1. **OpenCode only** for agent sessions. Claude Code and Codex readers are v2.
2. **Sessions spanning midnight are not split.** Per-message cost does not exist
   in the database. Choose `--by updated` or `--by created`.
3. **GitHub events are public-only** and limited to 100 events / 90 days.
   Historical PR/issue counts older than the window under-report.
4. **Commit search** indexes default branches and may lag by seconds/minutes.
5. **Directories are launch directories.** On this machine every session records
   `/Users/samuelkaplan`, so the section is currently a single row.
6. **No menu-bar app yet.** v0.1 is CLI-only.
7. **macOS-centric assumptions** (paths, `gh` location, local timezone). Linux
   likely works; Windows is untested.
8. **No caching.** Every run re-queries SQLite and GitHub. That is fast enough
   now; v1.5 adds a daily cache for history.

---

## 14. Roadmap

| Version | Deliverable | Acceptance criteria | Status |
|---|---|---|---|
| **v0** | CLI: today + any day, OpenCode + GitHub, text/JSON | Spend matches `opencode-cost`; GitHub matches `gh`; <2s | ✅ beta |
| **v1** | Native `MenuBarExtra`, today view | Click menu-bar item → today’s rollup; reads `devreport --json` | next |
| **v1.5** | History | SQLite cache in `~/Library/Application Support/devreport/`; date navigation; sparkline | planned |
| **v2** | More sources | Claude Code / Codex JSONL; files-touched; timestamped shell history (if ever available) | optional |
| **Polish** | Distribution | DMG, Homebrew cask, signed/notarised release via `gh` | planned |

### v1 sketch

- SwiftUI `MenuBarExtra` in the menu bar showing today’s cost.
- Popover: the same sections as the text report, native typography.
- Shell out to `devreport --json`; no duplicated SQL.
- Reuse the Top Frame menu-bar shell if it fits, **without destabilising Top
  Frame** (separate repo, no shared identifiers).

### v1.5 sketch

- `daily` table caching per-day rollups.
- Refresh on launch; date arrows; 14-day sparkline of cost/tokens.
- Instant back-navigation without hitting GitHub.

---

## 15. Development guide

### 15.1 Requirements

- macOS (tested on Apple Silicon), Python 3.9+.
- `gh` authenticated (optional; only for the GitHub half).

### 15.2 Run from source

```sh
git clone https://github.com/Sollama123/devreport.git
cd devreport
python3 -m devreport
```

### 15.3 Install as a command

```sh
python3 -m venv .venv
.venv/bin/pip install -e .
ln -sf "$PWD/.venv/bin/devreport" ~/.local/bin/devreport
devreport
```

### 15.4 Uninstall (fully reversible)

```sh
rm ~/.local/bin/devreport
rm -rf .venv
```

### 15.5 Tests

```sh
python3 -m unittest discover -s tests -v
```

Nine tests cover rendering (headline fields, empty day, GitHub failure, JSON
shape), formatting helpers, and date parsing. No network or database required.

### 15.6 Layout

```
devreport/
├── devreport/
│   ├── __init__.py       # version
│   ├── __main__.py       # python -m devreport
│   ├── cli.py            # argparse + dispatch
│   ├── report.py         # text + JSON rendering
│   └── sources/
│       ├── opencode.py   # read-only SQLite
│       └── github.py     # gh CLI
├── tests/test_report.py
├── README.md
├── OVERVIEW.md           # this file
├── VISION.md
├── pyproject.toml
└── LICENSE
```

### 15.7 Contribution notes

- All GitHub work goes through `gh` (no tokens in URLs).
- Keep the package dependency-free.
- Any change to numbers must be re-verified against `opencode-cost` and `gh`.
- The JSON shape is a public contract once v1 ships; extend, don’t break.

---

## 16. Privacy & security

- **No network calls of its own.** The only outbound traffic is `gh` talking to
  GitHub, because the user asked for GitHub data.
- **No credentials handled.** DevReport never reads tokens, keychains, or
  `hosts.yml`; it delegates auth entirely to `gh`.
- **No writes outside its own repo/venv.** The OpenCode DB is `mode=ro`.
- **No telemetry, analytics, or identifiers.**
- **Repo is public; data is not.** The code contains no personal data. Reports
  stay on the machine.

---

## 17. FAQ

**Does DevReport upload my sessions?**
No. It reads a local SQLite file. Only GitHub queries leave the machine, via
`gh`, and only when GitHub reporting is enabled.

**Can it corrupt OpenCode’s database?**
No. The connection string is `file:…?mode=ro`; SQLite rejects writes.

**Why does today’s cost include sessions that started yesterday?**
Because cost is attributed to the day a session was **last active**, matching
`opencode-cost`. Use `--by created` to attribute to the start day instead.

**Why do commits say 0 when I pushed?**
Commit search can lag, and commit search counts commits authored by the login.
Pushes are counted separately. If the event feed shows a push but search has not
indexed it yet, the totals will differ temporarily.

**Why are PR/issue counts missing for old days?**
The GitHub events endpoint returns at most 100 events and 90 days. Historical
counts degrade; commit search is less affected.

**Does it work without `gh`?**
Yes. `devreport --no-github` or simply no `gh` installed: the OpenCode half
still prints and GitHub shows `unavailable`.

**Is there a menu-bar app?**
Not yet. v0.1 is the CLI. v1 is the `MenuBarExtra` app.

**Why Python and not Swift for the CLI?**
SQLite + JSON + subprocess is exactly Python’s sweet spot, and it let the
numbers be cross-checked against the existing `opencode-cost` implementation
immediately. The UI will be Swift; the data layer stays one place.

---

## 18. Glossary

| Term | Meaning |
|---|---|
| **Session** | One OpenCode conversation/workspace row in `session_v2` |
| **Turn** | A user or assistant message in a session |
| **Tokens in / out** | Prompt tokens consumed / completion tokens produced |
| **Cache read/write** | Prompt-cache tokens, exposed in JSON |
| **Cost** | Dollar value recorded by OpenCode per session |
| **Attribution** | Which local day a session’s totals are assigned to |
| **Event feed** | GitHub’s `/users/<login>/events` stream |
| **Commit search** | GitHub’s `/search/commits` index, used for commit counts |
| **Beta** | Usable daily, numbers verified, interfaces may still change |

---

## 19. Changelog

### 0.1.0 — 2026-12-11 (beta)

- Initial public beta.
- `devreport [DATE]` with `today` / `yesterday` keywords.
- OpenCode reader: sessions, turns, tokens, cost, models, directories.
- GitHub reader: commits, pushes, PRs, issues, releases, repos.
- Text and `--json` output.
- `--by updated|created` day attribution.
- `--no-github`, `--db`, `--user`.
- Parallel GitHub calls; GraphQL login; full report in <2s.
- 9 offline tests.
- Documentation: README, VISION, this overview.

---

## 20. Appendix: exact SQL

### 20.1 Session aggregates for a day (`--by updated`)

```sql
select count(*)                               as sessions,
       coalesce(sum(cost), 0)                 as cost,
       coalesce(sum(tokens_input), 0)         as tokens_input,
       coalesce(sum(tokens_output), 0)        as tokens_output,
       coalesce(sum(tokens_reasoning), 0)     as tokens_reasoning,
       coalesce(sum(tokens_cache_read), 0)    as tokens_cache_read,
       coalesce(sum(tokens_cache_write), 0)   as tokens_cache_write
from session_v2
where time_updated >= :start_ms
  and time_updated <  :end_ms;
```

### 20.2 Sessions started that day

```sql
select count(*)
from session_v2
where time_created >= :start_ms
  and time_created <  :end_ms;
```

### 20.3 Turns and messages

```sql
select count(*) as messages,
       coalesce(sum(case when type in ('user', 'assistant') then 1 else 0 end), 0) as turns
from session_message
where time_created >= :start_ms
  and time_created <  :end_ms;
```

### 20.4 Models

```sql
select coalesce(json_extract(model, '$.id'),
                json_extract(model, '$.providerID'),
                'unknown')             as name,
       count(*)                        as sessions,
       coalesce(sum(cost), 0)          as cost
from session_v2
where time_updated >= :start_ms
  and time_updated <  :end_ms
group by name
order by cost desc, sessions desc;
```

### 20.5 Directories

```sql
select directory               as name,
       count(*)                as sessions,
       coalesce(sum(cost), 0)  as cost
from session_v2
where time_updated >= :start_ms
  and time_updated <  :end_ms
group by directory
order by sessions desc, cost desc;
```

### 20.6 Reference: `session_v2` schema

```sql
CREATE TABLE `session_v2` (
  `id` text PRIMARY KEY,
  `project_id` text NOT NULL,
  `workspace_id` text,
  `slug` text NOT NULL,
  `directory` text NOT NULL,
  `title` text,
  `version` text NOT NULL,
  `summary_additions` integer,
  `summary_deletions` integer,
  `summary_files` integer,
  `cost` real DEFAULT 0 NOT NULL,
  `tokens_input` integer DEFAULT 0 NOT NULL,
  `tokens_output` integer DEFAULT 0 NOT NULL,
  `tokens_reasoning` integer DEFAULT 0 NOT NULL,
  `tokens_cache_read` integer DEFAULT 0 NOT NULL,
  `tokens_cache_write` integer DEFAULT 0 NOT NULL,
  `agent` text,
  `model` text,
  `time_created` integer NOT NULL,
  `time_updated` integer NOT NULL,
  `time_busy` integer,
  `time_idle` integer,
  `time_viewed` integer
);
```

---

*DevReport — because “what did I do today?” should not require archaeology.*
