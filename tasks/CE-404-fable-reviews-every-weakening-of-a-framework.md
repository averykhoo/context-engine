---
type: Task
id: CE-404
title: Fable reviews every weakening of a framework rule before it is committed
brief: 'DEC-529: clean-ups go ahead and the owner reviews later; a real weakening is raised to the owner'
pri: LATER
state: open
deps: []
goals: [G-7]
source: session 2026-12-30e
created: 2026-12-30
moved: 2026-12-30e
updated: 2026-12-31a
---

DEC-529 (owner, 2026-12-30). Today an agent can weaken a rule in FRAMEWORK.md (DEC-19), the contract or a kit runbook as a PROVISIONAL decision that the owner sees only afterwards. The rule to write:

- Any edit that loosens, narrows or removes a rule there gets one capped `fable` review of the diff before it is committed. This is the standing owner's word the contract's fable rule asks for.
- Fable finds it a clean-up or a rephrase that loses nothing: it goes ahead, PROVISIONAL, and the owner reviews it later. Work is not blocked.
- Fable finds it a real weakening: the owner is told, with the old and new text and fable's view of whether it is needed.
- An edit that only adds or tightens needs no fable review.

One call left to the build: whether a real weakening waits for the owner's answer or goes ahead flagged. The owner prefers not to block progress, so the proposal is: hold only that edit and carry on with the rest of the work.

Done when: FRAMEWORK §6.5 or §6.6, the contract, `contract-why.md` and their kit copies say so, and the decision's review is recorded where `decision accept` can name it.

## Traps

- Take the agent's own word for "only a clean-up" and the rule does nothing: when in doubt, it goes to fable.

## Read first

- DEC-529, DEC-19, DEC-18; docs/evidence/loop-engineering-2026-12-15.md § 1

## Log

- 2026-12-31a (claude-code/opus-5.6): 1d1d569: CE-303, CE-350, CE-90, CE-404: the owner's three decisions written into the tasks (DEC-528..530)
