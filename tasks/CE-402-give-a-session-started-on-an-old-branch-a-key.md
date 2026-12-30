---
type: Task
id: CE-402
title: Give a session started on an old branch a key the main branch has not used
brief: two sessions can end up under one key once the branches meet
pri: NOW
state: open
deps: []
goals: [G-1]
source: session 2026-12-29a
created: 2026-12-29
moved: 2026-12-30b
updated: 2026-12-30b
labels: [bug]
---

A session started on an old branch cannot see the sessions that `main` has recorded since, so `session start` can give it a key that `main` already uses. Moving to a branch of `main` then brings two sessions under one key. Found while checking CE-400; `docs/runbooks/manual-mode/session-tasks.md` step 5 says to rename yours by hand.

Done when: `session start` also reads the keys in the main branch's ledger (local refs only, no network) and skips them, or the gap is accepted with its reason; seen red.

## Log

- 2026-12-30b (claude-code/opus-5.6): rerank: G-2: a live bug; two sessions under one key mix their ledger rows, and a session started from main today would get a key another branch already used. Small, and needs nothing from the owner.
- 2026-12-30b (claude-code/opus-5.6): Scope found by the rerank's verifier: main's keys alone are not enough. origin/main ended at 2026-12-29a while 2026-12-30a was closed on a pushed branch, and the local main ref was older still. Read the ledger of every local ref, refs/remotes/origin/* included, with no network. Add a lint check for two ledger entries under one key: a duplicated 2026-12-30a entry in a throwaway clone left lint clean. The code is working.py::Engine.session_start.
