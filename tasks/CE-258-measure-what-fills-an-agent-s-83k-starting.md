---
type: Task
id: CE-258
title: Measure what fills an agent's 83k starting context, by configuration (claude -p in a subprocess)
pri: LATER
state: closed
deps: []
goals: [G-1]
source: session 2026-11-26b
created: 2026-11-26
moved: 2026-11-26b
updated: 2026-11-26b
status: deprecated
closed: 2026-11-26b
---

Measure what fills an agent's ~83k-token starting context, by configuration, so the trim (DEC-356's first point) is designed from numbers.

The owner, 2026-11-26 (session 2026-11-26b), verbatim: "Hmm I'm going to need you to test it however you can since I'm not at the PC. Maybe spin up a Claude cli in a subprocess? And how would we cut the cost of the mcp? I thought mcps were cheap"

Run wf_d9db9b98-34e (session 2026-11-25a): every agent's first call was 83-85k tokens; the three instruction files are 39k characters (about 10k tokens). Method: one-turn `claude -p` runs from a subprocess, one configuration each, reading the first call's input + cache_creation + cache_read from `--output-format json`. Findings go to an evidence doc, numbers dated.

## Traps

- A `claude -p` run in this repo fires its SessionStart hook (orient): its text inflates the count and does not reach a workflow subagent the same way. Measure with and without it.
- Token counts depend on the model's tokenizer: measure with the model the subagents use (opus).
- Never print a credential; a run must not write to the repo (no tools needed: the prompt asks for one word).
- One run per configuration is enough unless two runs of the same configuration differ.

## Read first

- `docs/evidence/us23-planner-and-cost-2026-11-08.md` (the 60k baseline of 2026-11-08)

## Log

- 2026-11-26b (claude-code/claude-opus-5-5): closed: measured in cf4e5e8 (docs/evidence/agent-startup-context-2026-11-26.md); independent sonnet verifier PASS, its 3 wording fixes applied; follow-ups CE-259, CE-260
