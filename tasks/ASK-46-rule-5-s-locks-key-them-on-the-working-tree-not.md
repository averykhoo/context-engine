---
type: Question
id: ASK-46
title: "Rule 5's locks: key them on the working tree, not the tree hash?"
brief: 'lock key for FRAMEWORK 5.5 rule 5 and 6.1: tree, hash or repo'
pri: LATER
state: closed
deps: []
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-05c
updated: 2026-12-05c
last_asked: 2026-12-05c
blocks: [CE-135]
status: deprecated
closed: 2026-12-05c
answered: {on: 2026-12-05, session: 2026-12-05c, decision: DEC-382}
---

**Context:** FRAMEWORK §5.5 rule 5 and §6.1 say background agents, gates and engine writes use locks "keyed on the tree hash". A content hash moves with every write, so a lock keyed on it excludes nothing between two writers in one checkout. Today the engine write lock is one per working tree (`.context/engine.lock`, untracked, so each `git worktree` has its own), and CE-135 builds the gate-run lock the same way. The hash keys the results (run ledger ids, sync reports).

**Options:**
1. Rule: locks are keyed on the working tree (checkout root); the tree hash keys results. Cost: a decision record, §5.5 rule 5 and §6.1 reworded, a RELEASE-NOTES line, docs/engine.md updated; no code change.
2. Keep "tree hash" and build it: a lock per content id. Cost: the key moves on each write, so a writer must re-derive and re-check under a meta-lock, which is the per-tree lock again; more code, no added safety.
3. One lock per repo (shared by all worktrees, e.g. under .git/). Cost: worktrees serialize each other's writes for no collision, against §5.5's "a worktree is recommended for building".

**Recommendation:** 1, because it is what the code already does and the only reading under which a lock excludes anything.

## Log

- 2026-12-05c (claude-code/claude-opus-5-5): answered by the owner: DEC-382
