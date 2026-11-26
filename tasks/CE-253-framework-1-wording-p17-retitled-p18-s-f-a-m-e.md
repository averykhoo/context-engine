---
type: Task
id: CE-253
title: "FRAMEWORK §1 wording: P17 retitled, P18's F.A.M.E. rewritten, sabotage as P20, extension as P21 (DEC-348)"
brief: No renumbering, no contract change; design-review keys stay F/A/M/E
pri: LATER
state: closed
deps: []
goals: [G-7]
source: session 2026-11-25a
created: 2026-11-26
moved: 2026-11-25a
updated: 2026-11-25a
status: deprecated
closed: 2026-11-25a
---

FRAMEWORK §1 wording: P17 retitled, P18 rewritten with a new F.A.M.E., sabotage promoted to P20, extensibility added as P21 (DEC-348 and its amendments).

## What the owner settled (DEC-348; the advice is docs/evidence/principles-rework-advice-2026-11-25a.md)

- **P17:** retitle in software words; keep the "Here:" mapping and the hierarchy of controls in §1 (`review.py::RUNGS` is keyed on the ladder). The Singapore-regulation bullets leave §1 for P17's section of the why-file (the next task); until that file exists, keep them where they are or move them in that task, the planner decides which, so no content is lost between commits. Fable's draft headline: "Design for safety: foresee whom a change can hurt, and remove the harm by design rather than by asking anyone to remember a rule."
- **P18:** Design for maintainability, F.A.M.E. spelled out in full in the principle, owner-approved meanings: **F** Forecast the upkeep, including day-2 ops (upgrades, adoption into other repos, migrations, rollback: what needs doing later, who, how often, what makes it stale; make the provision now); **A** As simple as possible (fewest steps, one command, a by-hand path short enough to follow; by-hand access itself is P16 and §6.10); **M** Minimise interventions (forms that do not drift: P1, P5, P7, append-only owner words with a hash); **E** Enable through standard components (one engine, one record format, one name per operation across library/CLI/MCP, one runbook section per process). The design-review keys stay `F:`/`A:`/`M:`/`E:` (§5.2, `review.py::FAME`, promote template): P18 says a review answers them as those lines. Old reviews whose A meant "access" are backfilled later, not now (owner). The "Use:" line no longer names F.A.M.E. as an unexplained term.
- **P20:** "No check is believed until it has caught a regression, real or injected." Because-clause: "a check that has never gone red is not a check; it is a comment that costs CI time" (zanzibar docs/sabotage-procedure.md, 2026-07-29). Body per the advice §3: tests, guards, refusals, hooks, CI watchers and a verifier's claim; inject exactly the regression it protects against, read the failure (not only the exit code), restore and see green; record `Sabotage: <what was broken> -> <check> red`; a check that cannot be made to go red is a finding; procedure and traps in `docs/runbooks/sabotage.md`; G-T5 mechanises it, the runbook stays its fallback (P16). The repo's word for the practice stays "sabotage".
- **P21:** "Design for extension: add without editing the core." New record kinds, guards and routes come in through config; adopting repos map the framework onto their own files; the kit is replaced whole at a pinned version. Say how it pulls against P18 (fewer moving parts vs deliberate seams) and that the charter's rank 4 resolves the tension.
- **P7:** keep its sabotage bullet so the kit contract's "FRAMEWORK P7" stays true; reword "every guard has been shown to fail" so "fail" is not ambiguous (owner: did the guard fail, or go red when tripped?), e.g. "every guard has caught a regression (P20 widens this to every check)".

## Traps

- P3: new principles take the next numbers, P20 and P21, at the end. Nothing renumbered.
- No contract change (needs a version bump; DEC-310, CE-228). The contract's "seen to fail" wording stays until then; the owner's global CLAUDE.md is the owner's, not touched.
- `tests/test_principles.py::PINNED` matches the first words of pinned principles: extend it for P20 and P21 and keep the existing pins true (or change them in the same commit); the §1 "at a glance" row must say P1 to P21.
- `docs/runbooks/sabotage.md` `source:` gains P20 in both copies (kit and repo byte-equal; CRLF, CE-46). One RELEASE-NOTES 0.6 line, "no upgrade step".
- §1 changes are A4-tier calls (§6.5): the headline wording is agent wording under DEC-348, recorded PROVISIONAL with DEC-348 in refs, shown in the close digest.
- Sabotage every new or changed test clause, with a fresh PYTHONPYCACHEPREFIX.

## Read first

- `docs/framework/FRAMEWORK.md` §0.2, §1, §5.2 (design-review lines), §6.5 (A4), §6.12
- `docs/decisions/DEC-348-*.md` (all amendments), `docs/evidence/principles-rework-advice-2026-11-25a.md`
- `tests/test_principles.py`, `src/context_engine/review.py`, `docs/runbooks/sabotage.md`, `docs/framework/RELEASE-NOTES.md`

## Log

- 2026-11-25a (claude-code/claude-sonnet-5-5): closed: FRAMEWORK §1 wording done in 1edf476: P17 retitled, P18 F.A.M.E. spelled out, P20 and P21 added; DEC-349..352 await ASK-42
  residual risk: none
