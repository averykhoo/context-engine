---
type: Task
id: CE-395
title: 'Milestone records: a new coverage map, and the six reasons that are stale or circular'
brief: What is left of exit criterion 1; the background pass waits for the owner
pri: LATER
state: closed
deps: []
goals: [G-7]
source: session 2026-12-28a
created: 2026-12-28
moved: 2026-12-28a
updated: 2026-12-28a
status: deprecated
closed: 2026-12-28a
---

Exit criterion 1 of "Framework fully built" is nearly met: every unbuilt part has a reason, but six reasons are out of date, incomplete or circular (docs/evidence/milestone-review-2026-12-28.md).

- A new coverage map in docs/evidence, checked part by part against the 0.7 text; its §5.6, G-W11 and rollback rows are wrong today, and it names the unbuilt parts inside built sections.
- The six reasons, as the review's table gives them: the ledger cap set with its reason (CE-169), AC-226's decision named (DEC-468), a trigger or a number for G-T5 and G-V2.
- The background check pass (§6.1): as the owner rules, deferred with a real trigger or dropped.
- §6.1 and §10 on per-tier models, §3.3 on the generated block, §6.11 on the tier-1 agent: the text says what is so.
- AC-250, AC-254, AC-267 to AC-269 tidied, each retired one naming a decision; AC-221's second test marked.
- A test for the sessions half of the overdue rule (working.py::Engine.overdue), seen red.

Done when: each line above is done, and coverage and lint are green.

## Traps

- Coverage cannot see an unbuilt part inside a built section: read the text.
- Building half of G-T7 is a separate code task.

## Read first

- docs/evidence/milestone-review-2026-12-28.md; docs/evidence/framework-coverage-2026-12-10b.md

## Log

- 2026-12-28a (claude-code/opus-5.6): DEC-516 (owner): the background check pass is deferred, likely never. Write it so in §6.1, short, with the trigger: a stale criterion causes a real mistake.
- 2026-12-28a (claude-code/opus-5.6): closed: 4edd156c: the new coverage map (docs/evidence/framework-coverage-2026-12-28a.md), the reasons, the ledger cap (DEC-517, PROVISIONAL), the criteria and the overdue test; three verifier rounds, the last PASS. Half of G-T7 is CE-398.
  residual risk: none
