---
type: Task
id: CE-296
title: 'When in doubt, escalate: sonnet to opus, opus to fable, fable to the owner (DEC-411)'
brief: Fable stays one capped reader, never a fan-out (DEC-18)
pri: LATER
state: closed
deps: []
goals: [G-7]
source: session 2026-12-06k
created: 2026-12-06
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

When in doubt, escalate: sonnet to opus, opus to fable, fable to the owner (DEC-411)

Write the escalation ladder into FRAMEWORK 6.5/6.6, the kit contract (at the next contract version bump) and fan-out.md, with what "in doubt" means (a close call, an underspecified requirement, a verifier split) and a prompt template for the escalated reader. Raised by adhoc 2026-12-06 (close calls to one fable arbiter).

## Traps
- DEC-18 and 6.6 still bind fable: one capped reader, never a fan-out; DEC-411 makes doubt a reason to call it.
- Log each escalation as a task comment starting escalated: (existing practice).

## Read first
- DEC-411, DEC-369, DEC-18; docs/evidence/engine-feedback-2026-12-06.md § AH3; FRAMEWORK 6.5, 6.6

## Log

- 2026-12-08b (claude-code/claude-opus-5-5): 2026-12-08b: owner (DEC-416) wants every question routed up the ladder or to fable under DEC-342's list before it reaches the owner. Already in prose: FRAMEWORK 6.5 (decisions to the arbiter) and 5.3 'Triage before raising' (one arbiter opinion per question). Engine today: ask new needs a Recommendation and takes --ruled-by/--ruling; decision accept records accepted_by and guards BUILT. Not enforced: that a question saw the next tier or the arbiter before it was filed, or that the ladder (opus between sonnet and fable) was climbed. Scope this task to add that.
- 2026-12-09b (claude-code/claude-opus-5-5): escalated: planner->fable (DEC-419 batch): rulings in .scratch/ce-237-related/fable-rulings.md; plan .scratch/ce-237-related/plan.md
- 2026-12-09b (claude-code/claude-sonnet-5-5): 2026-12-09b: docs part built and verified (FRAMEWORK 6.5/6.6, fan-out.md both copies). Remains: the kit contract line at the next contract version bump; engine enforcement split to its own LATER task (owner decides design). Left open.
- 2026-12-22d (claude-code/opus-5.6): closed: Carried by framework 0.7 (46e8f6b5, CE-330); verified independently; CI green on bfb34f80 (run 51237426368)
