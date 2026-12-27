---
type: Question
id: ASK-79
title: 'US-22: what do you want from a task scheduled for a set time?'
brief: "US-22 is a thin story: its first design needs the owner's answer (FRAMEWORK 6.5)"
pri: NEXT
state: closed
deps: []
source: session 2026-12-27d
created: 2026-12-27
moved: 2026-12-27d
updated: 2026-12-27d
last_asked: 2026-12-27d
blocks: [CE-199]
status: deprecated
closed: 2026-12-27d
answered: {on: 2026-12-27, session: 2026-12-27d, decision: DEC-514}
---

**Question:** US-22: what do you want from a task scheduled for a set time?

**Context:** Your request (SAID-22) was: "Help me add a task or something so we can figure out how to have scheduled tasks, that will only be done at or after some time". It does not say what should happen when the time comes, so US-22 is still marked `unspecified`, and the framework asks you before the first design under it can be accepted. An agent has drafted a design; nothing is built. It assumes:

1. Nothing wakes a session at the set time. A due task waits until a session is next opened, however long that is.
2. When the time has come, the start-of-session summary lists the task as due, every session, until someone moves it, closes it or gives it a new time. It does not go up the board by itself. This adds a line per due task to that summary, and nothing when none is due.
3. Before the time, the engine refuses to move the task off HOLD or to close it. Doing it early, or dropping it, means removing the time first.
4. A task has one time. Repeating tasks are not covered.

Is that what you meant? If not, say what a scheduled task should do for you, for example whether it must run at its time with nobody there.

**Why owner-only:** what you wanted from this is not in any record, and an agent cannot supply it.

**Recommendation:** none (needs context): what should happen when a task's time comes, and whether it must happen with no session open. "Yes, that is what I meant" is a full answer.

**Blocks:** CE-199, and through it the build task

## Log

- 2026-12-27d (claude-code/opus-5.6): answered by the owner: DEC-514
