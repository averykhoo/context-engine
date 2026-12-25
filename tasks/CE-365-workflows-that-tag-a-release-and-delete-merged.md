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
updated: 2026-12-25a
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

- 2026-12-24b (claude-code/opus-5.6): Built and merged (53220828, 3df5b4a4); an independent verifier passed it on round 2, after six defects in round 1 were fixed. Kept open for its first real run, which needs it on `main`.  Owed, in order: the owner's settings (Settings > Environments > `release`: themselves as required reviewer, "Prevent self-review" off, administrators' bypass off, deployment branch `main` only); then a run with a bad hash, which must refuse; then a real version with the approval rejected; one unmerged `ci/` branch kept to see it survive the cleanup. Untried until then: whether the job's token may read the environment, tag and delete; the approval pause; GitHub's refusal on differing workflow files; how odd run names show. If main's workflow files change while a run waits for approval, the push may be refused, which is safe.
- 2026-12-25a (claude-code/opus-5.6): On main since 8e026359 (owner's yes, 2026-12-25). First clean-up run green (run 51732652359): it deleted the 7 ci/ branches whose heads are on main and nothing else. Not yet seen: an unmerged ci/ branch surviving it. The release workflow still waits for the owner's release environment settings.
