---
type: Task
id: CE-393
title: "Rollback follow-ups: tests for the runbook's new checks, and a way to unlink removed code from a decision"
brief: From the CE-290 drill; the engine operation itself stays CE-215
pri: LATER
state: closed
deps: []
goals: [G-2, G-7]
source: session 2026-12-27d
created: 2026-12-27
moved: 2026-12-28a
updated: 2026-12-28a
status: deprecated
closed: 2026-12-28a
---

The drill (docs/evidence/rollback-drill-2026-12-27.md) corrected the runbook's § Rollback and close in ways no test holds, and met one gap in the engine.

- Tests in tests/test_rollback_recipe.py, each seen red: the untracked and ignored file check before a restore; the forward patch that puts a hunk back, and its order when two commits touch one line; the crash pick-up, with a rename's old name and a put-back among its cases.
- No operation removes a decision's `code:` link, and G-T3 stays red on a REJECTED decision whose code a rollback removed. Either exempt REJECTED as SUPERSEDED is, or let `decision unlink` take `code`.

Done when: both are built, each guard seen red.

## Traps

- The runbook's commands are quoted word for word by the tests: change both together, kit copy included.

## Read first

- docs/runbooks/procedures.md § Rollback and close; tests/test_rollback_recipe.py

## Log

- 2026-12-28a (claude-code/opus-5.6): closed: 210fe53d: both built, each guard seen red, independent verifier PASS and its small findings fixed. A standing decision whose linked code a rollback removed is still refused by unlink: relink or supersede it.
  residual risk: none
