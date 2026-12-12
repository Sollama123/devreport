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

## Quick start

```sh
# from the repo root — no dependencies, Python 3.9+
python3 -m devreport              # today
python3 -m devreport 2026-12-09   # any day
python3 -m devreport yesterday    # yesterday
python3 -m devreport --json       # machine-readable (for the menu-bar app later)
```

Install it as a command:

```sh
pipx install .        # or: pip install --user .
devreport
```

Options:

```
devreport [DATE] [--json] [--by updated|created] [--user LOGIN]
                  [--db PATH] [--no-github] [--version]
```

- `--by updated` (default) attributes a session's spend to the day it was **last
  active** — this matches `opencode-cost`.
- `--by created` attributes it to the day the session **started**.
- `--no-github` skips the GitHub half (useful offline).
- `--db PATH` points at an alternate OpenCode database.
- `--user LOGIN` overrides the GitHub login (default: whoever `gh` is authed as).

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
| v0 | CLI: today + any day, OpenCode + GitHub, text/JSON | ✅ done (beta) |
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
└── sources/
    ├── opencode.py     # read-only SQLite reader
    └── github.py       # gh CLI reader
```

## License

MIT
