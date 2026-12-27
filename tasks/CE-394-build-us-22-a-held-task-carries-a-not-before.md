---
type: Task
id: CE-394
title: 'Build US-22: a held task carries a not-before time, and orient lists it when the time comes'
brief: Owner said go (DEC-514); build after CE-392, same files. No daemon, new op or tier; nothing moves by itself
pri: NOW
state: closed
deps: [CE-199]
goals: [G-3]
source: session 2026-12-27d
created: 2026-12-27
moved: 2026-12-27e
updated: 2026-12-27e
status: deprecated
closed: 2026-12-27e
---

Build US-22: a task at HOLD can carry `not_before`; it cannot leave HOLD or close before that time, and orient lists it once the time comes.

The design is the decision titled "Agents' calls in scheduled tasks: a time on a held task, and an orient notice"; the criteria are the ones from US-22 in docs/criteria.md. Do not start before CE-199 is closed: it waits for the owner's answer on US-22, and an answer that differs changes the design and the criteria first.

**Build**
- One helper in working.py reads the field with `guards.py::instant` and compares it with `Engine.now` (equal counts as due). Every check below uses it.
- `Engine.set`: refuse a value that is not a timestamp with its offset, and a future one unless the item is an open task at HOLD. The remedy is `task promote <id> HOLD`, or, where the kind has no HOLD, the hint `Engine.promote` already gives. A time already past is taken, and the reply says the task is due now. Unsetting is always taken.
- `Engine.promote` out of HOLD and `Engine.close` (so `hk close` too): refuse while the time is still to come, naming it; the remedy is `task set <id> --unset not_before`.
- With G-W5 in `[guards] off`, the refusals in `set`, `promote` and `close` are off too, as `Engine._stale_after_check` is with G-D4. Orient's part and the printed time stay; a value that cannot be read is then passed over, never an error.
- `Engine._hk_close_scan`: before it looks for evidence, skip a task whose time is still to come, with `dry` and without, as `<id>: not closed (held until <time>)`. Its dry plan does not see refusals made inside `close`, so without this it would plan a close the run then refuses.
- `Engine.orient`: a part "Held tasks now due", rank 1, one line per open task at HOLD whose time has come, oldest first, with `task promote <id> <tier>`; no part when there is none.
- `Engine.list` and `Engine.show`: print the time.
- G-W5 on the stored files, open items only: a value that is not a timestamp with its offset, or a future one on an item that is not a task at HOLD.
- Docs: FRAMEWORK §5.2 (HOLD) and §8.4 (G-W5); the kit's procedures.md § Rerank, whose intro says how an item enters and leaves HOLD (add the time as a release, and that a due one is still moved by hand); the kit's manual-mode parts task-set, task-promote (its "neither move is restricted" becomes false: leaving HOLD is refused before the time), task-close, task-list, task-show, orient, hk-close and lint-g-w, then the stitched manual-mode.md and this repo's copies; a release note (no upgrade step: a repo whose task kind has HOLD needs no config change).

**Out of scope:** waking a session at the time, repeating tasks, `not_before` on owner questions (`ask later` covers those), a `task new` flag (file at HOLD, then `task set`).

Done when: the US-22 criteria are `tested`, each claiming test was seen red, and one real task here has been held and released.

## Traps

- YAML reads an unquoted timestamp as a datetime and a quoted one as text: test both, since a hand edit may write either.
- Test each refusal with G-W5 on and off, and a held task named in a `Closes:` trailer in both the plan and the run of `hk run close`.
- `set` checks the tier inside the store's lock (its `check` callback), not on a record read earlier.
- Tests inject `Engine.now`; none sleeps or reads the real clock.
- `rerank_due` and `_now_short` leave HOLD items out: a due task still at HOLD must not start counting there.
- A due list must not push the batons or owner questions out of orient's byte cap: keep it at rank 1.

## Read first

- US-22, SAID-22
- working.py::Engine.promote, working.py::Engine.set, working.py::Engine.close, working.py::Engine.rerank_due
- guards.py::instant, tests/test_hold.py, tests/test_orient_rerank.py

## Log

- 2026-12-27d (claude-code/opus-5.6): compared with CE-199 (--not-dup): not a duplicate
- 2026-12-27d (claude-code/opus-5.6): DEC-514 reads the refusal as 'after it's due'; the design refuses only BEFORE the time (SAID-22: 'only be done at or after some time'). Told the owner so; build it that way: once due, start and close work as for any task.
- 2026-12-27e (claude-code/opus-5.6): closed: built and independently verified (4220 tests in a clone); CE-393 was held for 70 seconds here, refused early, listed as due, then released
  residual risk: none
