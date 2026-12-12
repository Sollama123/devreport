# Vision

**DevReport — the git log for the agent era.**

> Status: **Beta** · v0.1 · December 2026

---

## The one-liner

A tiny macOS menu-bar app (and CLI) that answers one question — *what did I
actually do today?* — by reading the traces your AI coding agents already leave
on disk.

## Why this exists

AI agents changed the shape of a developer's day. The work is now forty agent
turns, a handful of sessions, a dozen files, a few commits, and a bill — but at
6pm the only durable record is `git log`, which shows a fraction of it.

Existing tools show either cost (`codeburn`, `tokenrunway`, `QuotaBar`) or git
history. Nobody rolls the whole day into one honest report, and nobody makes
history clickable. DevReport is that missing layer.

## The vision

**Three horizons:**

1. **Today.** One honest rollup: sessions, turns, tokens, spend, models, repos,
   and what landed on GitHub. Always one click away in the menu bar. *(v0 CLI is
   done; v1 is the menu-bar app.)*

2. **History.** Every day stored locally, so you can page back through weeks and
   see a sparkline of how you actually work — the busy days, the expensive days,
   the days that produced nothing. *(v1.5.)*

3. **Memory.** A private, queryable record of AI-assisted work: "what did I do
   last Tuesday?", "which repo ate my budget this month?", "what shipped the week
   of the 9th?". Eventually: weekly reviews, shareable summaries, and — only if
   it stays local — richer sources like Claude Code and Codex. *(v2+.)*

The long-term idea is simple and a little romantic: as more software gets written
through agents, the most truthful record of how it happened lives in the agent
logs, not in git. DevReport makes that record legible to the person who did the
work.

## Principles

- **Local-first.** Everything lives on this Mac. No accounts, no cloud, no
  telemetry.
- **Read-only.** DevReport never writes to OpenCode's database. The worst it can
  do is read a schema it doesn't understand and say less.
- **Private by default.** GitHub is queried through the user's own authenticated
  `gh`; nothing is sent anywhere else.
- **Fast.** A report should feel like `git status`, not a dashboard. Target:
  under two seconds.
- **Boring stack.** Python stdlib for the data layer, SwiftUI `MenuBarExtra` for
  the shell. No dependencies to rot.
- **Reversible.** Every install can be undone with one command; no daemons, no
  launch agents that phone home.

## What beta means

Beta is a promise about direction, not stability:

- ✅ The numbers are verified against the source of truth (`opencode-cost` for
  spend, `gh` for GitHub).
- ✅ It is safe to run daily; it cannot modify your data.
- ⚠️ Output shape (text and JSON) may change between releases.
- ⚠️ Only OpenCode + GitHub are supported so far.
- ⚠️ The menu-bar app is not built yet. v0.1 is CLI-only.

## Who it's for

Developers who run AI coding agents all day and want an honest, low-effort
answer to "what did I do?" — starting with one user: the person who wrote the
brief. It is deliberately a single-player tool.

## Non-goals

- ❌ A system monitor (CPU/RAM/battery) — the owner already runs one.
- ❌ A live "current session" HUD — different, crowded product.
- ❌ Cloud sync, accounts, team analytics, telemetry.
- ❌ A new data-collection pipeline. DevReport is a *reader*, not a recorder.
- ❌ Judging productivity. It reports; the human interprets.

## Roadmap

| Version | Deliverable | Status |
|---|---|---|
| v0 | CLI: today + any day, OpenCode + GitHub, text/JSON, <2s | ✅ beta |
| v1 | Native `MenuBarExtra`, today view, click for details | next |
| v1.5 | SQLite daily cache, date navigation, sparkline | planned |
| v2 | Claude Code / Codex JSONL readers, files touched | optional |

## How we'll know it worked

You stop opening it deliberately. It sits in the menu bar, quietly accurate, and
when someone asks what you've been up to — or when you ask yourself on a Friday
afternoon — the answer is one click away, already written.
