---
type: Task
id: CE-292
title: 'Local history and manual rollback: the whole design (ASK-59)'
brief: Low priority (owner); design lives here, parts are CE-287..291
pri: SOMEDAY
state: open
deps: [CE-287, CE-288, CE-289, CE-290, CE-291]
goals: [G-7]
source: session 2026-12-06j
created: 2026-12-06
moved: 2026-12-10a
updated: 2026-12-10a
---

Local history and manual rollback: the whole design in one place (ASK-59, DEC-407..409)

Owner, 2026-12-06: "I don't think it's the highest priority although it is interesting". The parts are CE-287..291; this item holds the design and closes when they do.

## Design
- **Why:** rollback of committed work is sound (DEC-323, fable review). The hard part is uncommitted edits and untracked files when sessions share one tree: interleaved edits (H1), commit-by-path sweeping in another session's hunks (H2), no session key in hooks (H3), transcripts lost to compaction, subagents and closed sessions (H4), races (H5), crashes midway (H6).
- **Shape (DEC-407):** hybrid. Capture is programmatic; the undo stays manual, driven by a read-only report, under procedures § Rollback and close and only on the owner's word. CE-215 (an engine rollback command) stays SOMEDAY.
- **How agents edit:** (1) Claude Code's Write, Edit and NotebookEdit tools: Pre/PostToolUse hooks see session_id, tool_use_id, file path and, for subagents, agent_id and agent_type; this is the capture point. (2) Bash (sed, heredocs, scripts): the hook sees the command, not the files; not captured. (3) The engine's own writes: already in the op log.
- **Capture (CE-288):** Pre/PostToolUse on Write|Edit|NotebookEdit, paired on tool_use_id; bytes in `.context/history/objects/<aa>/<sha256>` (zlib); one JSONL per harness session and agent under `.context/history/log/` (path, before, after, session_id, agent_id, tool, time). Never blocks or fails an edit. `session start` records CLAUDE_CODE_SESSION_ID (seen in Bash env) so engine and harness sessions map. A git-status-plus-hash line at start and close gives exclusion only (dirty at start, same hash now = not mine).
- **Off by default (DEC-408):** a `[history]` switch in context.toml; CE-287/288 measure per-edit latency (~0.5 s measured launcher cost) and storage per thousand edits, so the owner can default it on later.
- **Store (provisional agent call):** own folder, not git's object DB: `git prune`/`gc --prune=now` would silently drop unreferenced blobs, and protecting them needs refs, i.e. a parallel git.
- **Report (CE-289), `history show <key>`:** clean = each write's before equals the previous write's after and current equals the last after; restore the first before (not HEAD), so another session's earlier hunks survive. Mixed = anything else: never restored whole; offer a reverse 3-way (`git merge-file -p <current> <after> <before>`), leave on conflict. Gone = objects cleared: left and listed. Unattributed = changed but in no log: left and listed. Every restore stores the current bytes first and logs a restore line.
- **Fable at rollback time (DEC-407, DEC-409):** one capped fable reader decides what to keep or remove among mixed and unattributed files, and rules on each deletion of a session-created file. Rare, so its cost amortizes. Untracked files are not in git: a deletion needs a local-history copy first; a Bash-created file has none and stays left and listed.
- **Retention (provisional, 14 days):** at `hk run start`, drop agent logs whose newest line is older than N days, then objects no log names; never at close (a later session may roll back a closed one).
- **Runbook (CE-291):** fable's amendments: files, then the gate, then records; the plan written to a file and named in a baton first; uncommitted work undone only where history shows clean; pushed, tagged and released commits marked. DEC-322/323 stay PROVISIONAL until the owner rules on them.
- **Order:** CE-290 drill and CE-287 probe first; then CE-288 capture; then CE-289 report; CE-291 alongside. Deferred: a commit-time H2 warning, an engine-applied 3-way, `history undo`, per-Bash sweeps, other harnesses.

## Traps
- `/rewind` does not substitute (per conversation, overwrites other sessions' later edits, leaves no record for a later session; unverified).
- The log is a lower bound: never infer ownership from a tree diff.

## Read first
- docs/evidence/rollback-local-history-fable-2026-12-06.md; docs/evidence/rollback-review-fable-2026-12-06.md; DEC-322, DEC-323, DEC-407, DEC-408, DEC-409

## Log

- 2026-12-10a (claude-code/claude-opus-5-5): rerank: SOMEDAY. Epic for local history and manual rollback, low priority to the owner; its parts CE-288/289 move with it.
