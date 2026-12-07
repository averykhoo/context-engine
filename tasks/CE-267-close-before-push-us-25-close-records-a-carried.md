---
type: Task
id: CE-267
title: 'Close before push (US-25): close records a carried push, orient lists owed CI verdicts, engine ledger writes do not stale the gate'
brief: an engine-written ledger line must not force the 2-min readers re-run before a push
pri: NEXT
state: closed
deps: []
goals: [G-7]
source: session 2026-11-30a
created: 2026-11-30
moved: 2026-12-06l
updated: 2026-12-07a
status: deprecated
closed: 2026-12-06l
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
- 2026-12-06l (claude-code/claude-opus-5-5): 2026-12-07 piece 3 landed (see git log: CE-267 close --ci commit); gate green on all 3 pieces' tree. Task left open for owner review of wording; not pushed.
- 2026-12-06l (claude-code/claude-opus-5-5): Wording beyond US-25 and fable, for owner review: piece 2: the 'Run § Clean close first' row in § Push and CI and its why, 'The session is closed by then: report in chat; the ledger entry is not reopened', close-first sentences in the close preamble and steps 7-8, FRAMEWORK §6.3/§6.8 sentences and the contract bullet. Piece 3: '(the close commit of <key>)', part title 'CI verdict owed' and its line, '<the pushing session's key>', --ci must start green|red (no word for a repo without CI), a red receipt clears the owed line, a verdict is owed for every last push (one owed line per repo until its next close), --follows only, 'a verdict told only in chat is recorded nowhere'. Open calls left: close step 7 / contract wording on readers by hand when no push follows; readers detached on every record write (not built); release.md tag push and install trial after close (unstated); skill quote lines and an order-pinning test. REGISTER.md: CE-297.
- 2026-12-06l (claude-code/claude-opus-5-5): closed: Three pieces committed and verified: 569eccf gate status names gate run --push; 7435b09 close-then-push order; eab1714 pushed close credited to its session, orient lists owed CI verdicts, session close --ci
  residual risk: INV-273
- 2026-12-07a (claude-code/claude-opus-5-5): Owner 2026-12-07, asked to review the INV-273 wording, verbatim: 'okay nvm then let fable review'. One capped fable reader reviews it (owner-asked, DEC-18); its calls are recorded PROVISIONAL with ruled_by, never actor: owner.
- 2026-12-07a (claude-code/claude-opus-5-5): 2026-12-07a: fable review done (DEC-413, PROVISIONAL): 8 accept, 2 reworded (orient placeholder, --ci 'by hand' with no CI). Residual for INV-273: after a recorded red receipt, orient says nothing about a red upstream.
