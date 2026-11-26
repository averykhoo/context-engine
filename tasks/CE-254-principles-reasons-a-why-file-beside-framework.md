---
type: Task
id: CE-254
title: "Principles' reasons: a why-file beside FRAMEWORK.md, a because-line per principle, and a test that keeps them in step (DEC-348)"
brief: 'Never invent a story: every cite verified first-hand; no record means REASONED'
pri: LATER
state: closed
deps: [CE-253]
goals: [G-7]
source: session 2026-11-25a
created: 2026-11-26
moved: 2026-11-25a
updated: 2026-11-25a
status: deprecated
closed: 2026-11-25a
---

Every principle P1-P21 gets a motivating story in a why-file beside FRAMEWORK.md, linked from each principle, with a test that keeps them in step (DEC-348).

Owner, DEC-348: "it would probably be good if all principles had motivating stories behind them, like the laws in platos magnesia"; "Maybe the reasoning / story can go in a separate file, that the principles link to? Kind of like dogfooding the framework into itself?" Shape per docs/evidence/principles-rework-advice-2026-11-25a.md §2; origins per docs/evidence/principles-origins-census-2026-11-26.md.

## What to build

- **`docs/framework/principles-why.md`**, hand-written, replaced, LIVING; registered as a route ("Principles' reasons", beside Spec). One `## Pn. <headline>` section per principle P1-P21, each with: a label line (`- **known:** READ | REASONED | IMPORTED`, P4's vocabulary plus IMPORTED for prior art); a 3-6 line preamble in the lawgiver's voice (Plato, Laws IV: persuasion before the command, mostly argument, addressed to a free reader): what goes wrong without it, and for whom; `- **record:**` lines citing ids or paths. The incident narrative stays in its own record (P1): the why-file holds the preamble and pointers.
- **Labels, settled by the owner (DEC-348's last amendment):** READ where the census found a dated record; REASONED for P3 (standard practice inherited from Jira-like trackers), P14 ("reasoned plus unverifiable anecdotes": do not write the anecdotes in), P15 (minimise the need to gather context from scratch; the owner recalls sonnet/haiku starting in the wrong place, costing tokens), P12's no-stash clause (see below), P2's and P9's weak cases (the owner recalls incidents but not their detail); IMPORTED for P17, P18. Owner recollections may be cited as "owner recalls (DEC-348)", marked UNVERIFIED; never invented detail. P16: the owner recalls sessions that fell back to running scripts by hand when the MCP server ran stale code before a restart (the banner records this); cite what a record holds.
- **P12's no-stash clause, REASONED:** the argument is mechanical, so state it: `git stash` takes every uncommitted change in the shared tree, not just this session's, and the stash list is shared by every session in the checkout, so one session's stash or pop moves another's work; committing by path and branching give the same with no shared state. The owner is open to overturning it only given a way to rule out the race; per-session worktrees would, and are not this framework's model (P12, CE-135).
- **Drop two unverified v0.1 attributions** the census could not find ("27 files absorbed", "D-157 three doc warnings lost"): neither enters the why-file.
- **FRAMEWORK §0.2's claim** "every component exists because its absence caused a recorded failure" is false as written for some principles. The owner: "It's likely true that many failures were not recorded, but as far as I recall just about everything has a motivating incident or near miss." Reword it to match (a failure or near miss, most recorded, the rest argued), citing the why-file.
- **Each principle in §1** ends its first paragraph with one inline sentence, "Because: <one sentence>", then a "why" link to that principle's own section of the why-file; where the headline already is the because, the link alone. Check the doc-size guards before adding.
- **The guard is a test in `tests/test_principles.py`, not a lint guard** (FRAMEWORK.md is not in the kit; adopting repos read it at the pinned ref): every Pn in §1 has a `## Pn` section; every section has a label from the set; every cited DEC-n/US-n/CE-n/path resolves; every §1 link resolves. Sabotage each clause (delete a section, mis-label one, cite a decision id that does not exist, break a link), fresh PYTHONPYCACHEPREFIX.

## Traps

- **Never invent a story.** The builder re-verifies every citation first-hand before writing it; the verifier opens every cited record. A writer who cannot find a record writes REASONED.
- The census's P19 correction: ci-divergence-2026-10-13.md motivates the Linux gate (US-18/CE-67), not P19; P19's incident is zanzibar 49b97a5 (762 tests outside verify.sh).
- Records in other repos (zanzibar, audio-workspace) are cited by repo, path and commit, since they do not resolve inside this repo; the test checks only in-repo cites.
- §0.2 and §1 changes are A4-tier calls: wording is PROVISIONAL with DEC-348 in refs.
- Kit copies byte-equal where touched; no contract change.

## Read first

- `docs/decisions/DEC-348-*.md` (all amendments)
- `docs/evidence/principles-origins-census-2026-11-26.md`, `docs/evidence/principles-rework-advice-2026-11-25a.md`
- `docs/framework/FRAMEWORK.md` §0.2, §1; `tests/test_principles.py`; `context.toml` `[[routes]]`

## Log

- 2026-11-25a (claude-code/claude-opus-5-5): From CE-253 (DEC-350): P17's five regulation bullets and its 'Adapted from ... Regulations 2015. What it takes from them...' sentence, and P18's BCA 'Adapted from' sentence, are still in FRAMEWORK §1: move P17's bullets into principles-why.md § P17 in the commit that creates the file, so no commit loses them, and point P18's Use line ('re-derive the intent from P17 and P18') at the why-file. P20 already carries its because-sentence ('a check that has never gone red is not a check; it is a comment that costs CI time'): give it the link only. Its source is zanzibar docs/sabotage-procedure.md, 2026-07-29 (cite by repo, path, date; verify first-hand). Keep tests/test_principles.py's P17 ladder and P18 tests green through the move.
- 2026-11-25a (claude-code/claude-sonnet-5-5): closed: principles' reasons shipped in 6e0a786: why-file, because-lines, cite test; DEC-353..355 PROVISIONAL behind ASK-43
  residual risk: none
