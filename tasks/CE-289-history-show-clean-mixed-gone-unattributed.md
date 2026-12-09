---
type: Task
id: CE-289
title: 'history show: clean, mixed, gone, unattributed; retention; runbook'
brief: Read-only; the undo stays manual
pri: SOMEDAY
state: open
deps: [CE-288]
goals: [G-7]
source: session 2026-12-06g
created: 2026-12-06
moved: 2026-12-10a
updated: 2026-12-10a
---

history show: sort a session's files into clean, mixed, gone and unattributed, with retention and the runbook (DEC-407)

A read-only report with the restore step for each file; the undo stays manual under procedures § Rollback and close. Retention at hk run start: drop agent logs older than N days, then objects no log names.

## Traps
- Clean needs the chain check (each write's before equals the previous write's after, and current equals the last after); clean restores my first before, not HEAD. Fable showed the simpler rule loses another session's edit (H1).
- Mixed is never restored whole: offer a reverse 3-way (git merge-file), leave it on conflict.
- DEC-407: at rollback time one capped fable reader decides what to keep or remove among mixed and unattributed files; rare, so its cost amortizes.
- Retention days is provisional at 14 (fable's suggestion) until the owner says otherwise; never drop at close.
- Write the by-hand fallback in manual-mode.md (DEC-20) and keep the kit copies byte-equal.

## Read first
- docs/evidence/rollback-local-history-fable-2026-12-06.md § 2 (undo rule, retention); docs/runbooks/procedures.md § Rollback and close; DEC-323

## Log

- 2026-12-06i (claude-code/claude-opus-5-5): DEC-409: fable rules on each deletion of a session-created file. Untracked files are not in git, so store a created file's bytes in local history (or confirm the Write capture already holds them) before any deletion; a file created by Bash has no copy and stays left and listed.
- 2026-12-10a (claude-code/claude-opus-5-5): rerank: SOMEDAY. As CE-288: local history is low priority to the owner; 6.13 to be classed deferred by CE-252.
