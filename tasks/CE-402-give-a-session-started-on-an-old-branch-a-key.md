---
type: Task
id: CE-402
title: Give a session started on an old branch a key the main branch has not used
brief: two sessions can end up under one key once the branches meet
pri: LATER
state: open
deps: []
goals: [G-1]
source: session 2026-12-29a
created: 2026-12-29
moved: 2026-12-29a
updated: 2026-12-29a
labels: [bug]
---

A session started on an old branch cannot see the sessions that `main` has recorded since, so `session start` can give it a key that `main` already uses. Moving to a branch of `main` then brings two sessions under one key. Found while checking CE-400; `docs/runbooks/manual-mode/session-tasks.md` step 5 says to rename yours by hand.

Done when: `session start` also reads the keys in the main branch's ledger (local refs only, no network) and skips them, or the gap is accepted with its reason; seen red.
