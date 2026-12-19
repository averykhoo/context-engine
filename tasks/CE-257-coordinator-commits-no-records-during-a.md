---
type: Task
id: CE-257
title: Coordinator commits no records during a workflow; the commit step writes the message from the final diff after PASS
pri: NOW
state: closed
deps: []
goals: [G-1]
source: session 2026-11-26a
created: 2026-11-26
moved: 2026-12-20a
updated: 2026-12-20a
status: deprecated
closed: 2026-12-20a
---

Stop the coordinator's bookkeeping from failing verifier rounds (owner, DEC-356: "Okay to the 2nd point").

In run wf_d9db9b98-34e (session 2026-11-25a), CE-253's three FAIL rounds were all bookkeeping, not the work: a lint-red task file the coordinator had committed (round 1); a false clause in the pre-written commit message (round 2); the message and path list made stale by a record commit the coordinator made mid-run (6c443df), with a loose op line that would have pulled CE-255 into the commit (round 3). About 28M of the run's 127M cached re-reads (measured 2026-11-26). Two rules, written into `docs/runbooks/fan-out.md` (both copies) and the coordinator's workflow scripts:

1. While a workflow is running, the coordinator commits no records; owner words and record writes wait for the run to end, or go to their own commit after its last commit step.
2. The commit message and path list are written from the final diff after the verifier's PASS, by the commit step, not by the builder before verification; the verifier checks the work, not a draft message.

## Traps

- `context-engine commit` takes this session's uncommitted op lines: a record written during the run still rides on the task's commit unless it is committed first. Rule 1 must say what happens to owner words that arrive mid-run (they are recorded at once, procedures § Intake; only their commit waits, or goes in its own commit before the task's).
- The runbook copies are byte-equal with the kit's; a change to the kit's runbook text is a kit change (DEC-310).
- Never pass gitignored `.scratch` paths to the commit step (the 2025a script did).

## Read first

- `docs/runbooks/fan-out.md` § Build rounds
- `docs/decisions/DEC-356-*.md`

## Log

- 2026-11-26c (claude-code/claude-opus-5-5): DEC-357: owner confirmed the 3rd point, which this task now carries as rule 3: from round 2 a verifier re-checks only the fix and re-runs only the tests it affects plus an always-run set (the integration tests, run on any code change); the whole gate runs once, on the final tree.
- 2026-11-26c (claude-code/claude-opus-5-5): 2026-11-26c: the trap struck three times in one session: context-engine commit took every uncommitted op line under the session key, so a builder's criterion.new lines rode on the coordinator's record commit (8fd2d22: AC-213 with DEC-358; 324ce70: AC-214..216 with CE-262). A workflow's agents write under the coordinator's session key, so rule 1 must cover the commit step's op lines too, or commit should take only the op lines naming a path it carries.
- 2026-11-27a (claude-code/claude-opus-5-5): 8e8e8e0: CE-259, CE-257: owner go-ahead and rule 3 (DEC-357)
- 2026-11-27a (claude-code/claude-opus-5-5): f934abb: CE-257: the op-line sweep struck three times in 2026-11-26c
- 2026-12-11a (claude-code/opus-5.5): rerank: to NEXT: DEC-356/357, verifier rounds failed on coordinator bookkeeping (~28M cached re-reads in one run) (G-1)
- 2026-12-20a (claude-code/sonnet-5.5): Not built: engine fix so commit takes only op lines naming a carried path (CE-125 deprecated, no open task); rules text covers it by procedure. Contract sentence for 0.7 left to CE-330.
- 2026-12-20a (claude-code/sonnet-5.5): closed: done in 879d033
