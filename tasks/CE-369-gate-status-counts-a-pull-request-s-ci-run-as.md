---
type: Task
id: CE-369
title: gate status counts a pull request's CI run as the commit's own
brief: Medium; adopters whose gate workflow also runs on pull requests
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

`gate status` reads CI's verdict for a commit through `src/context_engine/ci.py` (`_pick`, `verdict`) without looking at the run's `event`. A probe got green for a red `push` run followed by a newer green `pull_request` run on the same hash. A pull request's run tests the merge commit, not that hash, so the answer can be a wrong green, or a wrong red, before a push.

This repo's gate workflow runs on pushes only, so it cannot happen here today; a repo whose gate workflow also runs on pull requests can hit it.

Done when only runs of the exact commit count (`push`, `workflow_dispatch`, and any other event shown to test that hash), a test with both events is seen red without it, and the by-hand page says the same.

## Traps

- `tools/release_check.py::check_ci` already filters by event (CE-365); keep the two in agreement.
- Say what happens when the only run is a pull request's: `not run`, never red.

## Read first

- `src/context_engine/ci.py`, `tools/release_check.py`

## Log

- 2026-12-24b (claude-code/sonnet-5.6): closed: only a pushed or hand-started CI run counts (c9a1f0e1, DEC-498)
  residual risk: none
