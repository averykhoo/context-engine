---
type: Task
id: CE-381
title: The kit offers the release and ci/ clean-up workflows to other repos
brief: Optional, and only after CE-365's first real release has worked
pri: LATER
state: open
deps: [CE-365]
goals: [G-6]
source: session 2026-12-25a
created: 2026-12-25
moved: 2026-12-25a
updated: 2026-12-25a
---

The owner wants other repos to be able to tag a release from a session that cannot push a tag itself (SAID-42). Here that is the release workflow of CE-365, started by hand and approved by the owner; the kit's `release.md` already says how to use one, but ships none.

Done when: the kit offers the release and `ci/` clean-up workflows as optional files, with their tests' checks as far as another repo can run them, and the owner's settings steps.

## Traps

- Not before CE-365's first real release run has worked.
- Optional, never assumed: private repos may have few CI minutes.
- GitHub creates a missing environment with no protection, so the settings step comes first.

## Read first

- CE-365; `docs/runbooks/release.md`; `.github/workflows/`

## Log
