---
type: Task
id: CE-354
title: A beta state for a framework version, such as 0.7-beta, until it is frozen
brief: Owner's idea, form not chosen; settle before 0.7 is frozen
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

The owner, 2026-12-23: "Maybe we need a way to have 0.7 beta or something like that". An idea to design, not yet a ruling.

Context: a framework version has no frozen point today. `main` holds 0.7, no other repo has adopted it, and changing the contract after one has means that repo must replace its copy again, though both say `framework: 0.7`.

Sketch (the agent's, PROVISIONAL): the contract says `framework: 0.7-beta` until the version is frozen, so an adopter knows the text may still change; orient and `upgrade --dry-run` say so; freezing drops the suffix, dates the release notes and is the point after which a contract change needs a new version. To settle: what freezes it (the owner's word, after a trial on one repo), whether it is tagged, and what an adopter on the beta must do at the freeze.

Done when the owner has picked a form and a version can be told apart as beta or frozen by lint, orient and the upgrade preview.

## Traps

- none yet

## Read first

- FRAMEWORK §8.0 (upgrade), `docs/framework/RELEASE-NOTES.md`

## Log

- 2026-12-24b (claude-code/opus-5.6): Owner said okay, 2026-12-24 (the newest decision linked here), to this, as put to them: 0.7 is labelled beta until it is frozen, as 0.7-beta. The rest of the sketch above stays the agent's, PROVISIONAL, for the planner to settle.
- 2026-12-24b (claude-code/sonnet-5.6): Built, 0.7 not frozen (cb764696, DEC-494). The freeze waits for the owner's word after a trial on one repo, by release.md § Freeze a framework version; filed as CE-373. INV-32's control may add the frozen-contract test.
- 2026-12-24b (claude-code/sonnet-5.6): closed: the beta label is built; the freeze of 0.7 is filed as CE-373 (cb764696, DEC-494)
  residual risk: none
