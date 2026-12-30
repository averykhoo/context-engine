---
type: Task
id: CE-277
title: "G-V3: lock the sync pass's background agents per tree, when the sync pass is built"
brief: deferred with the unbuilt §6.1 sync pass (CE-135 ruling 1a); follow ASK-46 on the key
pri: SOMEDAY
state: closed
deps: [CE-135]
goals: [G-7]
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-30d
updated: 2026-12-30d
status: deprecated
closed: 2026-12-30d
---

G-V3: lock the §6.1 sync pass's background agents per tree, when the sync pass is built

FRAMEWORK §8.5 G-V3 and §6.1 (rules for all background agents: keyed on the tree hash, with a lock file). CE-135 built the gate-run lock and pinned that housekeeping (`hk run`) runs under one hold of the engine lock; the engine runs no background agent of its own, and the §6.1 sync pass (tier-1 agents reporting to `.scratch/sync/<hash>/`) is not built. Its lock is deferred with it: CE-135 fable ruling 1 (a), an agent call (PROVISIONAL), session 2026-12-05c. This item records that deferral where `context-engine coverage` reads it.

Un-defers when: the sync pass is built (or the owner drops it). Then: a lock per tree on a sync run, a second run refused or skipped, a test that fails without it (sabotaged).

## Traps
- ASK-46 decides whether rule 5's key is the tree hash or the working tree; follow its answer.

## Read first
- FRAMEWORK §6.1 (background agents), §8.5 G-V3; `src/context_engine/lock.py::RunLock`; CE-135's log.

## Log

- 2026-12-05c (claude-code/claude-opus-5-5): DEC-382: locks are keyed on the working tree, the tree hash keys results; the quoted 6.1 'keyed on the tree hash' wording above is superseded (FRAMEWORK reworded in CE-135 part 2)
- 2026-12-06b (claude-code/claude-opus-5-5): rerank: G-V3: its brief defers it until the §6.1 sync pass exists, which is not built
- 2026-12-28a (claude-code/opus-5.6): DEC-516 (owner): the background check pass is deferred, likely never, in the job scope FRAMEWORK §6.1 gives it; capturing the owner's words (CE-397) covers the part about unrecorded words.
- 2026-12-30d (claude-code/opus-5.6): closed: Dropped on the owner's word (DEC-527): the pass it would lock is likely never built (DEC-516). The coverage map of 2026-12-28 is frozen and still names this task; the next map cites DEC-516 instead
