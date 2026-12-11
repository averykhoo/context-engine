---
type: Decision
id: DEC-429
title: A control byte in a stamped append-only body is noticed, not failed; record writes refuse it (narrows DEC-347 for G-D15)
actor: agent (claude-sonnet-5-5)
decision_status: ACCEPTED
refs: [DEC-347]
tasks: [CE-247]
decided: 2026-12-10
session: 2026-12-10b
body_sha: sha256:b4af24bb77ca661b2a2feba229687dc78c5bd54461cbba0bb261212b5353957c
accepted_by: claude-code/opus-5.5
covered_by: DEC-434
---

An agent's call under P8 (cheap to undo: a record write and a guard), ruled by claude-code/claude-fable-5-2 for CE-247's planner of session 2026-12-10b (escalated: planner->fable), built by claude-sonnet-5-5. Not owner words; PROVISIONAL until the owner reviews it.

**Call.** Lint G-D15 (a C0 control byte or DEL in a routed doc or a record) does not fail a control byte inside a stamped append-only body whose `body_sha` still matches. It reports it as a notice, printed on every plain `lint` run (exit 0) and by orient, naming the record, line, byte and hex. Every record write refuses a new control byte. This narrows DEC-347 for G-D15 only: DEC-347 rejected grandfathering, and this is a notice with a closed set, not a baseline.

**Why not a waiver (DEC-347's path).** A waiver signs off one exact, readable text. A control byte cannot be passed in argv (NUL), cannot be read by the owner who reviews the waiver, and the entry would repeat the byte and be red itself. An escaped text form would need a new branch in `record waive` and in the lint that reads waivers, and a changed rule in the framework for a case with no sighting in any record.

**Why not red everywhere.** It is the trap DEC-347 was made for: an adopter red with no legal fix.

**Why it does not contradict DEC-347's reason.** DEC-347 rejected grandfathering because it hides real findings and its baseline is arbitrary. Neither holds: the write refusal closes the set (no new byte can enter a stamped body, and a hand-inserted one breaks `body_sha`, so it is not skipped), and the notice keeps each one visible.

**Conditions (built as such).**
1. The skip covers only bodies with no legal edit: the body of an append-only record (decision, story) whose hash matches. A frontmatter, and a task, question, baton or pause body (each an operation or a hand edit can rewrite), stay red.
2. The notice is not opt-in: every plain `lint` prints it, and so does orient.
3. A body whose `body_sha` does not match is not skipped: G-D15 is red there, beside the hash failure.

DEL is included with the C0 bytes; TAB, LF and CR are text. Scope is routed docs and record files, as the task title says.

Derived from: DEC-347, CE-247.
