---
type: Decision
id: DEC-513
title: "Agents' calls in scheduled tasks: a time on a held task, and an orient notice"
actor: claude-code/opus-5.6
decision_status: ACCEPTED
refs: [US-22, SAID-22, ASK-79]
tasks: [CE-199]
decided: 2026-12-27
session: 2026-12-27d
body_sha: sha256:eaaa0ee3854b1e46aeaf47e2204bf13b4561336dcc900a016ce791c9f8044e23
accepted_by: claude-code/opus-5.6
covered_by: DEC-514
---

Calls made while specifying US-22 (scheduled tasks); all cheap to undo. US-22 is a thin story, so these wait for the owner's answer to the question in `refs`; the story stays `unspecified` and nothing is built until then.

- A scheduled task is an ordinary task at HOLD that carries `not_before`, a frontmatter field. HOLD already means "parked until something outside the board releases it"; here the clock does. No new kind, tier, operation or setting.
- `not_before` is a timestamp with its offset, e.g. `2027-01-05T09:00:00+08:00`, the same form as `stale_after`. A bare date is refused: two machines in different time zones would release it at different times.
- It is set and removed with `task set`. A time still to come is allowed only on an open task at HOLD, so leaving HOLD (any tier) and closing are both refused until then. Unsetting it first is the way to do the task early or drop it: one deliberate, logged step.
- When the time comes nothing moves by itself. Orient lists the task as due at every session start until it leaves HOLD, is closed, or gets a new time. Its new tier is a ranking call, so housekeeping does not make it, and the caps on NOW and NEXT stay as they are.
- Lint reads the stored field under G-W5, so a hand edit stays legal and a wrong one is caught. Time passing can only turn it green, never red. A repo that turns G-W5 off turns the refusals off with it, as G-D4 does for `stale_after`; orient still lists what is due.
- Housekeeping's scan of `Closes:` trailers passes over a task whose time is still to come and says so, in its plan as in its run.
- Nothing wakes a session at the time: a due task waits for the next session. A Claude Code scheduled run can be added later without changing the record. Rejected for now: it needs setup outside the repo, on one machine or account.
- Repeating tasks are not covered. The mutation run (CE-34) waits on the suite's size, not on a time, and stays as it is.
