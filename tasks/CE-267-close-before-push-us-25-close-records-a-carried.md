---
type: Task
id: CE-267
title: 'Close before push (US-25): close records a carried push, orient lists owed CI verdicts, engine ledger writes do not stale the gate'
brief: an engine-written ledger line must not force the 2-min readers re-run before a push
pri: NEXT
state: open
deps: []
goals: [G-7]
source: session 2026-11-30a
created: 2026-11-30
moved: 2026-12-06b
updated: 2026-12-06l
---

Close before push (US-25): close records a carried push, orient lists owed CI verdicts, engine ledger writes do not stale the gate.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-11-30a (claude-code/claude-opus-5-5): Fable review (owner asked, 2026-11-30a): adopt with changes; docs/evidence/close-before-push-fable-2026-11-30.md. No carries-push flag (the close cannot know its own push): derive the push from git, attribute a pushed close commit to its Session trailer (else orient flags every such push as made with no session open), owed verdict keyed on sha, recorded as a session close --ci receipt like --pushed; red after close is --follows, not --continues.
- 2026-11-30a (claude-code/claude-opus-5-5): Owner (US-25 amendment): the extra readers run is fine if it costs zero tokens, but the agent should not have to think about it: the engine or tool runs it unprompted (e.g. in the background on the record write, or inside the push step), never a step the agent must remember.
- 2026-12-05a (claude-code/claude-opus-5-5): Owner 2026-12-05a (US-25 amendment): still expects close-then-push; adhoc closed after a push again (a67d16c) because the kit runbook still orders push before close. Not built yet.
- 2026-12-06b (claude-code/claude-opus-5-5): rerank: US-25 (owner, re-raised 2026-12-05a); G-3
- 2026-12-06k (claude-code/claude-opus-5-5): Feedback ZK1b (engine-feedback-2026-12-06): engine writes under tasks/ staled zanzibar's code gate because its own scripts/gate_status.py does not exclude records; the engine already does ([gate.scopes.code], gate.md +readers).
- 2026-12-06l (claude-code/claude-opus-5-5): 2026-12-06l pieces 1 and 2 landed: 569eccf (gate status +push names gate run --push; readers-only push run tested), next commit (runbook/contract/spec order close then push). Next: piece 3 (close --ci receipt, orient CI verdict owed, trailer attribution).
