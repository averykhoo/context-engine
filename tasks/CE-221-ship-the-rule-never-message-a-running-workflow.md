---
type: Task
id: CE-221
title: 'Ship the rule: never message a running workflow agent; hand it input by file'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-11-10b
created: 2026-11-10
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Ship the rule: never message a running workflow agent (adhoc's layer-2 note, 2026-11-10; audit item 3). In adhoc, messaging one created duplicates.

- To give a running workflow agent input, write it to a scratch file the agent's prompt told it to read, or let the agent finish and pass the input to the next run.

Changes: kit/docs/runbooks/fan-out.md § Workflows (the docs/runbooks copy stays byte-equal, LF).

## Log

- 2026-12-10b (claude-code/sonnet-5.5): escalated: planner->fable: option A, CE-221 frees its own lines in the same commit as its bullet
- 2026-12-10b (claude-code/sonnet-5.5): closed: built and verified; see commits f219be7 f4fac3b 390370e 40c72d0
