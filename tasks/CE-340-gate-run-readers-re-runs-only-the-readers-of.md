---
type: Task
id: CE-340
title: gate run --readers re-runs only the readers of the files that changed
brief: 'DEC-458: ~990 readers re-run on every doc edit; the 2026-10-14 census maps tests to the files they read'
pri: NEXT
state: closed
deps: []
goals: [G-1]
source: session 2026-12-20b
created: 2026-12-20
moved: 2026-12-22d
updated: 2026-12-24b
status: deprecated
closed: 2026-12-22d
---

gate run --readers re-runs only the readers of the files that changed.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-20b (claude-code/opus-5.5): Measured 2026-12-20b (CE-338): gate run --tests tests/test_commit.py ran 1098 tests in 2174s under load, because --tests also runs the readers; a one-file fix cost 36 min. Affected-only readers would cut this most.
- 2026-12-22d (claude-code/opus-5.6): rerank: part of DEC-458; a targeted run took 36 min under load (G-1). Order: last of this sprint.
- 2026-12-22d (claude-code/opus-5.6): Planner measured (2026-12-23): of 772 s of readers, a truthful affected-only selector saves about 36 s (5%); 3 tests take 91%. Coordinator's call, PROVISIONAL: no selector, speed up the stamp and orient tests instead. This differs from the owner's 'affected-readers only' in DEC-458, and the owner was told in chat.
- 2026-12-22d (claude-code/opus-5.6): closed: The two costliest reader tests made cheap (4b2419ec: 323 s to about 1 s, 170 s to about 20 s); the changed-files selector was deliberately not built (PROVISIONAL); verified independently; CI green on bfb34f80 (run 51237426368)
- 2026-12-24b (claude-code/opus-5.6): The owner accepted this task's call (faster record tests instead of a selector) in DEC-478, 2026-12-24.
