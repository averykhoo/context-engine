---
type: Task
id: CE-358
title: "Clearer refusals and less noise: seven small points from another PC's session"
brief: Close, residual, abandon, decision help, wrong session key, gate run, housekeeping
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Reported 2026-12-23 by a session on another PC (engine 0.6.0.dev0). Agent-raised, not checked against current `main`: some may be fixed already.

1. `session close` refuses one missing piece at a time (guards without a pass count, then a grant's words not quoted). List every missing piece at once.
2. `task close --residual` with a wrong rung: the refusal should show one full example of the format.
3. `session abandon` on a session that a PC restart had killed called it "not stale": it needed `--force` and owner words, and made a baton.
4. `decision new` does not exist: `decision --help` should point to `record new decision`.
5. Owner words went in under the wrong `CE_SESSION`: warn when it names a closed session, or not this actor's newest open one.
6. `gate run` said INCONSISTENT while other agents edited files: say that files changed during the run, and to run it again.
7. Close housekeeping prints "not done by hk run (do these rows yourself)" even when nothing is owed.

It also asked for `--ci "<sha>: pending"` for a push whose watcher has not reported; today that is `--owed`.

Done when each is fixed, or closed here with the reason.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-24b (claude-code/sonnet-5.6): closed: the seven points are fixed or answered here (88d46912, 724da530, DEC-501)
  residual risk: none
