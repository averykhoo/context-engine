---
type: Task
id: CE-365
title: Workflows that tag a release and delete merged ci/ branches, so a cloud session can do both
brief: 'DEC-481: owner approves each release; no tag or main push without their yes'
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-24b
updated: 2026-12-24b
---

A cloud session cannot push a tag or delete a branch (CE-362's Log has the findings). Two workflows do it instead (DEC-481):

- **release**: started by hand with a version and a commit. A read-only job refuses unless the commit is a full hash, on `main`, green in the gate workflow, its version matches, and the tag does not exist. A second job, in a `release` environment the owner approves, creates the tag. Inputs reach scripts only through `env:`.
- **cleanup**: on a push to `main`, deletes each `ci/*` branch whose head is already on `main`.

Done when both exist, tests pin their permissions, triggers and refusals (each seen red), and release.md and procedures § Push and CI say when to use them, with the by-hand commands kept.

## Traps

- This repo is public: no pull-request trigger, and nothing from a branch runs in a job that can write.
- A workflow can be started only once it is on `main`, which needs the owner's yes.
- The kit's runbooks are for every repo: they may say "a release workflow, if the repo has one", never assume it.

## Read first

- `.github/workflows/gate.yml`, `tests/test_ci.py`, `docs/runbooks/release.md`

## Log
