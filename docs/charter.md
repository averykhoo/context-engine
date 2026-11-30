---
type: Charter
title: context-engine charter
description: What the system is for, how success is measured, what is out of scope or forbidden, and which principle wins a tradeoff
actor: agent (claude-opus-5-5, reconstructed from the owner's words of 2026-10-07 and 2026-10-08); confirmed and widened by the owner 2026-10-08 (DEC-10)
charter_status: confirmed
confirmed: { by: owner, on: 2026-10-08, session: 2026-10-08b, decision: DEC-10 }
generated: { by: claude-code/claude-opus-5-5, at: 2026-10-08T17:00:00+08:00 }
---

# Charter

Reconstructed by an agent from the owner's own words (stories US-1 to US-9 in `docs/stories/`
and `docs/framework/FRAMEWORK.md` §12), then confirmed by the owner, who widened the scope and
turned one non-goal into an anti-goal (ASK-1, answered as DEC-10; words verbatim in US-9).

## What this is

**The whole system described in `docs/framework/FRAMEWORK.md`, built as something the owner
can deploy across all their repos** (US-9): the components (charter, stories, criteria,
contract, orientation note, board, batons and pause records, decisions, ledger, deviations,
evidence, archive), the procedures that run them, the guard catalogue that checks them (§8.1 to §8.5), and
the bootstrap and adoption path for new and existing repos (§6.9, §10, §11).

**The record engine (§8.0) is the first piece and the backbone:** one Python package that owns
every component that is a set of id'd records, stores them as OKF markdown, and exposes them
through a CLI, a per-session MCP server, and a housekeeping script that calls no model. It is
pointed at a repo; it is never installed into one.

**Order (DEC-10):** build it here and dogfood it on this repo first; work out how other repos
adopt it after that.

## Goals, each with how it is measured

Goal ids take the standard id form `G-n` (DEC-33, owner 2026-10-13). Stories stamped before then
name them `G1` to `G7` in `goals:`; lint (G-I1) reads `G1` as `G-1`, and owner words are never rewritten.

| # | Goal | Measured by | Stories |
|---|---|---|---|
| G-1 | **Sessions stop spending context on reading and re-reading files to edit records** | context read at session start and clean close, against a baseline taken by hand before cutover (CE-4 / CE-7) | US-1, US-6 |
| G-2 | **Every component has room for its records and checks on what is inside** | each record kind has a schema, a cap and a way out (archive or promotion); each rule has a write-time refusal and a lint check on the stored files that has been shown to fail (sabotage) | US-2 |
| G-3 | **Routine upkeep is done by tools, not by hand** | housekeeping operations replace hand edits for stamps, comments, expiry and evidence-backed closes; no `hk_` operation can make a judgement call | US-3, US-8 |
| G-4 | **Nothing to run by hand: it is text in a repo that Claude Code manages** | committed files (`context.toml`, `CLAUDE.md`) and the context-engine plugin are the whole setup; the plugin's server is started and stopped by Claude Code as part of a session (DEC-368) | US-4, US-9 |
| G-5 | **Records stay plain files that humans and git can read and edit** | records are OKF markdown; a hand edit is legal and is caught by lint if it breaks something; no database is a source of truth | US-5, US-7 |
| G-6 | **Works for every repo the owner has**, whatever its language or environment | dogfooded here first (CE-8), then adopted by the owner's other repos (adhoc, intervals, zanzibar, audio-workspace) | US-9 |
| G-7 | **The whole framework is built, not just the engine** | every component, procedure and guard in FRAMEWORK.md is either built (tool, guard or skill), or written down as deliberately prose-only, or explicitly deferred with a reason | US-9 |

## Next milestone

The one milestone the board is ranked against (DEC-64, owner 2026-10-20b; FRAMEWORK §5.2). A
milestone change is the owner's call; the rerank (procedures.md § Rerank) never makes it.

**Framework fully built** (G-7). Its exit criteria:

1. Every component, procedure and guard FRAMEWORK.md names is built (a tool, guard or skill), or
   written down as deliberately prose-only, or deferred with a reason.
2. FRAMEWORK.md is rewritten for its users: what is needed to understand and use the framework
   (CE-93, DEC-49).

Last rerank: 2026-11-20d

The `Last rerank:` line above holds the session key of the last full rerank, or `never`. The
rerank writes it (procedures.md § Rerank), the one edit to this file that needs no owner. It
records when the rerank ran; it never makes one due (orient says "rerank due" only when NEXT holds
no task, DEC-64).

## Anti-goals (must not happen)

- **A server the owner has to start or manage** (owner: *"not just a non-goal, its an
  anti-goal"*, US-9). Claude Code may start its own server during a session; the owner never does.

## Non-goals (owner's words)

- **SQLite or any database as the source of truth**: *"not as friendly to human readers/editors
  or git"* (US-5; DEC-9). A derived, disposable index is allowed.
- **Edit subagents, for now**: *"if a script (or mcp) might work lets try that out first"*
  (DEC-4).
- **Migrating existing repos' records yet**: *"for now we'll work on the framework not the
  migration"* (DEC-5), and *"lets start with it in here and dogfood it, then we'll figure out how
  to adopt it in new repos"* (US-9).

## Ranked principles (for tradeoffs)

Proposed by the agent; the owner found it *"not incorrect"* (DEC-10):

1. **Never lose owner words or evidence** (FRAMEWORK P9, P10).
2. **Files stay human-readable and git-friendly** over speed or cleverness (G-5).
3. **A mechanical refusal beats a written warning** (FRAMEWORK §0.2).
4. **Less context per procedure** over more features (G-1).
5. **One versioned implementation**, built and dogfooded here; never copy engine code into a
   target repo (DEC-1, DEC-2, DEC-10).

## Owner mandates

- **Sabotage every test and guard before believing it** (owner, 2026-10-08, DEC-11: *"i want
  the test sabotage rule to be in there somewhere"*). Break the thing a test or guard protects,
  watch it go red, restore it, and record the sabotage. A check that has never failed is not
  evidence (FRAMEWORK P7; global `CLAUDE.md § Assurance traps`). This holds for the engine's own
  tests here, and for every guard the system ships to other repos.
- Otherwise, the owner's global `CLAUDE.md` (commit freely when green; push and open PRs only
  with permission; every push gets a CI watcher; Recycle Bin for bulk deletes; never bare
  `python`).
