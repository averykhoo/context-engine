---
type: Task
id: CE-372
title: A cherry-pick or revert begun during a partial engine commit is silently ended by it
brief: Rare; was so before CE-364; do with CE-371
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-25a
updated: 2026-12-25a
status: deprecated
closed: 2026-12-25a
---

A conflicted cherry-pick or revert that another process begins while a partial engine commit is under way is silently ended by that commit; after a cherry-pick, the engine's commit also takes the picked commit's author. Found by CE-364's verifier; it was so before CE-364 too. The engine checks for an operation in progress before it commits, so this needs one to begin inside that moment.

Done when the reply names it (as CE-364 does for a merge), or the commit refuses, with a test seen red.

## Traps

- Putting the other operation's state back was tried for merges in CE-364 and lost work: warn, do not restore.

## Read first

- `src/context_engine/commit.py::_commit_partial`, CE-364, CE-371

## Log

- 2026-12-25a (claude-code/sonnet-5.6): Built in 26455f59 (DEC-504; AC-316, narrowed to the commit built from its own index). Not seen: an operation that left no conflict, one ended by a commit of ours that was then taken back, and a revert begun during the `git commit --only` form, which the release note does not except: CE-383.
- 2026-12-25a (claude-code/opus-5.6): closed: an engine commit refuses or names a cherry-pick or revert begun meanwhile (26455f59); the --only form is left to CE-383
