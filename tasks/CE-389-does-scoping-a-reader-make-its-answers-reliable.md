---
type: Task
id: CE-389
title: 'Does scoping a reader make its answers reliable: readers bare and scoped, and the ask-files tool with its top 3'
brief: The scoped briefs are written blind to the answer key
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-26a
created: 2026-12-26
moved: 2026-12-26a
updated: 2026-12-26a
status: deprecated
closed: 2026-12-26a
---

CE-361's trial gave a cheap model a bare question and whole files, estimated the reader agent's cost, and never tested its answers. The owner asks for that comparison, and whether scoping a reader, or taking only its top 3 places, makes its answers reliable (SAID-49).

Done when:

- the method, the scoped briefs and the pass rule are committed before the first run;
- the same 10 questions are answered twice each by a reader with the bare question, a reader with a scoped brief, and the trial tool scoped with its top 3, on Sonnet, and graded blind beside CE-361's old Sonnet and direct answers;
- the result is in a tracked file, and either a short rule on briefing a reader is proposed for fan-out.md, or it says why none is.

## Traps

- The scoped briefs are written by someone who has not seen the key, or they give the answers away.
- The key is on main: the readers work in a copy of commit 8e026359, and their transcripts are checked for reads outside it.
- CE-361's first grading passed every Sonnet answer; a second, refuting read changed four.

## Read first

- docs/evidence/ask-files-trial-2026-12-25.md; branch lane/w4-ask (the tool and the raw replies); CE-361

## Log

- 2026-12-26a (claude-code/opus-5.6): compared with CE-361 (--not-dup): not a duplicate
- 2026-12-26a (claude-code/opus-5.6): closed: a scoped reader did no better than a bare one (18 of 20 each), so no briefing rule; top 3 passed on weak evidence and is put to the owner
