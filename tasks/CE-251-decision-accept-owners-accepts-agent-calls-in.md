---
type: Task
id: CE-251
title: decision accept --owners accepts agent calls in an owner decision's amendments
brief: 'Code in f8106d8. Left: owner answers ASK-47 (repair owner acceptances), then do it and close.'
pri: NEXT
state: closed
deps: []
goals: [G-6]
source: session 2026-11-19b
created: 2026-11-19
moved: 2026-12-09b
updated: 2026-12-09b
status: deprecated
closed: 2026-12-09b
---

`decision accept --owners` accepts agent calls held in an owner decision's amendments

The audio-workspace 0.6 upgrade (CE-241, 2026-11-19) ran `decision accept --owners` as RELEASE-NOTES says: it accepted 112 owner decisions keyed on frontmatter `actor: owner`. 14 of them hold agent calls in their amendments (D-312, 328, 368, 374, 376, 381, 386, 388, 389, 410, 411, 418, 419, 426); D-426's says "Agent decision under D-413, PROVISIONAL and cheap to reverse". They now read ACCEPTED though the owner never reviewed those calls. Evidence: `.scratch/ce241-audio/verify.md` § 5. adhoc's 27 were not checked for this.

Decide: should `--owners` skip (or list) records whose amendments carry a non-owner actor, and how an amendment's own status is shown? Then check adhoc's 27.

## Traps

## Read first
- DEC-347; the `decision accept` op; FRAMEWORK §6.5

## Log

- 2026-11-20d (claude-code/claude-opus-5-5): adhoc checked (2026-11-20d, read-only, .scratch/ce251-adhoc/report.md): 27 accepted by one --owners op (adhoc 06ca306, AD-113); 23 have no amendments; agent calls in amendments: DEC-76 (seed re-allocation, fable 2026-10-16a), DEC-80 (KILL and seeds SPENT, opus 2026-10-19a); mixed DEC-74 (owner 'Okay to all' plus an agent condition on a deletion in step 4); borderline DEC-69 (implementation note after owner 'lgtm'). accepted_by on all 27 is the agent, not the owner.
- 2026-12-05c (claude-code/claude-sonnet-5-5): escalated: planner->fable: three open calls ruled (A now / display only / list in reply); owner call on repo repair stays open
- 2026-12-05c (claude-code/claude-sonnet-5-5): code done in f8106d8 (--owners holds back owner decisions with hand amendments); left: owner call ASK-47 (repair audio-workspace 14 / adhoc 4 acceptances), then close
- 2026-12-09b (claude-code/claude-opus-5-5): escalated: planner->fable (DEC-419 batch): rulings in .scratch/ce-237-related/fable-rulings.md; plan .scratch/ce-237-related/plan.md
- 2026-12-09b (claude-code/claude-opus-5-5): DEC-421: file the --owners repair question wherever needed. Census .scratch/ce-237-related/lane-a2.md: needed in adhoc-microphone-array (DEC-69/74/76/80) and audio-workspace (14: D-312..426); not needed in zanzibar, intervals, python-peass. Both skipped 2026-12-09b: uncommitted engine writes from another session (adhoc 2026-12-06a, audio-workspace 2026-12-09c). Re-run when each tree is clean; then close CE-251 (unblocks CE-278's dep).
- 2026-12-09b (claude-code/claude-opus-5-5): closed: code shipped f8106d8; DEC-383/DEC-421 repair questions filed: audio-workspace ASK-113 (14 decisions, 864c8119), adhoc ASK-49 (4 decisions, 4eacffe, 05111fd); zanzibar, intervals, python-peass need none
  residual risk: none
