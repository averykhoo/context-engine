---
type: Task
id: CE-339
title: 'CI is the whole gate: Linux+Windows chunked jobs; push to ci/<sha>, fast-forward main on green; gate status accepts the CI verdict'
brief: 'DEC-458: drop local whole gate and linux_gate before push; local path stays the fallback (DEC-20)'
pri: LATER
state: open
deps: []
goals: [G-1]
source: session 2026-12-20b
created: 2026-12-20
moved: 2026-12-20b
updated: 2026-12-20b
---

CI is the whole gate: Linux+Windows chunked jobs; push to ci/<sha>, fast-forward main on green; gate status accepts the CI verdict.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-20b (claude-code/opus-5.5): Scope (DEC-458): gate.yml as a matrix of os (ubuntu-latest, windows-latest) x test chunks run in parallel, lint its own job; chunks by test file groups balanced on measured durations (pytest --durations from one CI run), deterministic so a chunk's red is reproducible locally with gate run --tests. GitHub-hosted jobs cap at 6h, but gate.yml sets timeout-minutes: 15 and a local whole run hit 12 min under load, so chunking matters. One required aggregate job so 'CI green' is one check. Engine: gate status --require code+push (CE-279) accepts a green CI run on the pushed commit (via gh/API) instead of the local whole gate + linux_gate; push runbook and contract text (0.7, CE-330) follow; tests/test_ci.py keeps pinning the workflow. Push procedure: push HEAD to ci/<shortsha>, CI watcher, on green git push origin <sha>:main (fast-forward only), delete the ci/ branch. Repos without free CI keep the local path. Watch: CI minutes for Windows on private adopters cost 2x; free here (public).
- 2026-12-20b (claude-code/opus-5.5): Design note (owner asked 2026-12-20b whether the branch could test one OS and whether the merge re-runs the suite): promotion is a fast-forward of main to the tested SHA (no merge commit), so gate.yml triggers on ci/** pushes and workflow_dispatch only, not on main. Start with Linux and Windows in parallel on every ci/ push (wall time = the slower job); measure Windows' overhead on the first runs; fallback if too slow: Windows only when src/, tests/, the kit or pyproject.toml change. Agent's recommendation, owner not yet decided.
