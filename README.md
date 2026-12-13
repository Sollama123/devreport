# DevReport

**What did I do today?** A local, read-only daily report over your AI coding-agent
sessions and GitHub activity.

📖 **[Full project overview →](OVERVIEW.md)** — architecture, data sources,
verification, CLI reference, roadmap and FAQ. · [Vision](VISION.md)

![status: beta](https://img.shields.io/badge/status-beta-orange)
![python: 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen)

> **Status: Beta (v0.1).** The CLI works and its numbers are verified against
> `opencode-cost` (spend) and `gh` (GitHub). The menu-bar app is the next
> milestone. See [VISION.md](VISION.md) for where this is going.

```
$ devreport
DevReport · 2026-12-11 · Friday

  sessions    7 active (4 started)
  turns       1,272
  tokens      29.0M  (in 27.5M · out 1.4M)
  cost        $6.3673

  models
    deepseek-v4.1-flash-free              3 sessions     $5.2230
    deepseek/deepseek-v4.1-flash          2 sessions     $0.5106
    deepseek-v4.1-flash:floor             1 session      $0.4286
    deepseek-v4.1-flash-1017-uncensored   1 session      $0.2051

  directories
    ~   7 sessions

  GitHub
    16 commits · 2 pushes · 7 PRs opened · 6 PRs merged · 1 issue opened · 1 release
    repos  OLLAMA123/Top-Frame-Plugins, OLLAMA123/top-frame
```

## Install & quick start

Requires Python 3.9+ and Git. Install the command directly from GitHub (no clone
or runtime dependencies required):

```sh
pipx install 'git+https://github.com/samckaplan/devreport.git'
devreport --demo --html -o report.html --open
```

The demo is fictional and works without OpenCode or GitHub. If `pipx` is not
installed, see [pipx installation](https://pipx.pypa.io/stable/installation/),
or install into a virtual environment with pip:

```sh
python3 -m venv .venv
. .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install 'git+https://github.com/samckaplan/devreport.git'
devreport --demo --html -o report.html
```

To install from a local checkout instead, run `pipx install .` or
`python -m pip install .` from the repository root. You can also run
`python3 -m devreport` directly from the checkout without installing.

For your real report, OpenCode's database must be present at
`~/.local/share/opencode/opencode.db` (or supply `--db PATH` or `OPENCODE_DB`).
GitHub activity is optional: install the [GitHub CLI](https://cli.github.com/)
and run `gh auth login`, or use `--no-github` to stay offline.

```sh
devreport --html -o report.html --open          # visual report, last 7 days
devreport yesterday --html --days 14 -o week.html # up to 31 days of history
devreport --html --no-github -o report.html     # offline, OpenCode only
devreport                                      # today's text report
devreport 2026-12-09 --json                    # machine-readable output
```

The HTML report is a single portable file with no external assets: open it in a
browser, or use its **Print / save PDF** button. It includes daily activity,
model and directory breakdowns, token details and GitHub activity for the
selected day. The chart includes the selected date and previous days; it
attributes the entire session and cost to its last-active or start date, not
across each day. GitHub is queried only for the selected day. Reports can
contain private paths, costs and repository names; protect the saved file and
share it only with people you trust.

Options:

```
devreport [DATE] [--json | --html] [--days N] [-o PATH] [--open] [--demo]
                 [--by updated|created] [--user LOGIN] [--db PATH] [--no-github]
```

- `--days N` sets HTML history to 1–31 days (default: 7).
- `-o PATH` / `--output PATH` saves any format; otherwise it prints to stdout.
  `--open` opens an HTML file and requires `--html -o PATH`.
- `--demo` uses fictional data and accesses neither OpenCode nor GitHub.
- `--by updated` (default) attributes a session's spend to the day it was **last
  active** — this matches `opencode-cost`.
- `--by created` attributes it to the day the session **started**.
- `--no-github` skips GitHub; `--db PATH` selects another OpenCode database;
  `--user LOGIN` overrides the authenticated GitHub login.

## What it reports

| Field | Source |
|---|---|
| Sessions (active / started) | `session_v2.time_updated` / `time_created` |
| Turns | `session_message` rows of type `user` or `assistant` |
| Tokens in / out | `session_v2.tokens_input` / `tokens_output` |
| Cost | `session_v2.cost` |
| Top models | `json_extract(session_v2.model, '$.id')` |
| Directories | `session_v2.directory` |
| Commits | GitHub commit search, by author + local day |
| Pushes / PRs / issues / releases | GitHub events feed, filtered to the local day |

## How it works

DevReport is a **reader over data that already exists** — it does not collect or
upload anything.

- **OpenCode** — opens `~/.local/share/opencode/opencode.db` strictly
  **read-only** (`mode=ro`) and queries `session_v2` + `session_message`. If
  OpenCode changes its schema, the report gets quieter, never destructive.
- **GitHub** — shells out to the authenticated `gh` CLI. Two calls:
  `/users/<login>/events` for pushes/PRs/issues/releases, and
  `/search/commits` for commit counts. The event feed only returns **public**
  events and is capped at the most recent 100 events / 90 days; commit search
  does see private repos the authenticated user can access.

No accounts. No telemetry. No network calls except GitHub via `gh`, and only
when you don't pass `--no-github`.

## Status & limitations (beta)

- **OpenCode-only** for AI sessions today. Claude Code / Codex log readers are
  on the roadmap (v2).
- Sessions that span midnight are attributed wholly to one day; per-message cost
  is not stored in the database, so this cannot be split more precisely.
- GitHub's event feed is public-only and shallow (100 events / 90 days).
  Historical reports older than that will under-count PRs/issues; commits come
  from search and are less affected.
- The menu-bar app does not exist yet — that's v1.

## Roadmap

| Milestone | What | Status |
|---|---|---|
| v0 | CLI: OpenCode + GitHub, text/JSON and visual HTML | ✅ done (beta) |
| v1 | SwiftUI menu-bar app, today view | next |
| v1.5 | Local daily cache, date navigation, sparkline | planned |
| v2 | Claude Code / Codex logs, files touched | optional |

The full product thinking lives in [VISION.md](VISION.md).

## Development

```sh
python3 -m devreport --help
python3 -m unittest discover -s tests -v   # smoke tests, no network needed
```

Repo layout:

```
devreport/
├── cli.py              # argument parsing + entry point
├── report.py           # text and JSON rendering
├── html_report.py      # self-contained visual dashboard
└── sources/
    ├── opencode.py     # read-only SQLite reader
    └── github.py       # gh CLI reader
```

## License

MIT
