---
type: Task
id: CE-303
title: "Enforce the escalation ladder in the engine: ask new needs the next tier's look first (owner decides the design)"
pri: LATER
state: open
deps: [CE-296]
goals: [G-1]
source: session 2026-12-09b
created: 2026-12-09
moved: 2026-12-09b
updated: 2026-12-31a
brief: 'design settled (DEC-528): ask new refuses a question that does not say what was tried and which model looked'
---

Split from CE-296 (fable ruling 4, docs/evidence/scratch-fable-rulings-2026-12-09.md). DEC-416: the owner wants every question routed up the ladder (sonnet, opus, fable) before it reaches the owner. The ladder is prose now (FRAMEWORK 6.6, fan-out.md). Not enforced: that a question saw the next tier or the arbiter before it was filed.

The design is an OWNER question, not an agent's call: what gates `ask new` is a who-decides rule. Candidate: `ask new` requires an `escalated:` comment on the task or --ruled-by from a higher tier. Raise it as an ASK before any build.

## Settled design

DEC-528 (owner, 2026-12-30), in place of the candidate above; no ASK is needed.

- An owner question carries one more part: what was tried, which model looked at it first, and why that did not settle it. Where only the owner can know the answer, it says so instead.
- `ask new` refuses a question without the part and names the remedy, as it does for `**Context:**`. It does not prove the claim; the owner sees it.
- Build: `ask new`, its by-hand page and template, FRAMEWORK §5.3 and §6.6, the kit's copies, the release notes. Questions already filed are left alone.

Done when: a question without the part is refused, seen red, and the by-hand template carries it.

## Log

- 2026-12-24b (claude-code/opus-5.6): The scratch notes this item cites are now tracked: docs/evidence/scratch-fable-rulings-2026-12-09.md and docs/evidence/scratch-ce278-verify-2026-12-09.md
- 2026-12-30e (claude-code/opus-5.6): The owner settled the design in DEC-528. Ready to build; not started, on their word (update the tasks only).
- 2026-12-31a (claude-code/opus-5.6): 1d1d569: CE-303, CE-350, CE-90, CE-404: the owner's three decisions written into the tasks (DEC-528..530)
