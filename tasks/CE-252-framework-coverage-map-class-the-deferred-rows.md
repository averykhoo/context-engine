---
type: Task
id: CE-252
title: 'Framework coverage map: class the deferred rows and settle how exit criterion 1 is read'
brief: 'Supersede the 2026-11-07e map: class §6.13, G-T5, §6.11 DEFERRED; rule if a refinement keeps a built row open'
pri: NOW
state: closed
deps: []
goals: [G-7]
source: session 2026-11-20d
created: 2026-11-20
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Framework coverage map: class the deferred rows and settle how exit criterion 1 is read

From the 2026-11-20d rerank (`.scratch/rerank-2026-11-20d/proposal.md`, verified in `verify.md`).

**What:** write a new coverage map, superseding 2026-11-07e (DEC-287: the newest map wins), that:
- classes the rows that read "open work" only because a deferred SOMEDAY item names them as DEFERRED, each with its un-defer trigger: §6.13 (CE-215, deferred by DEC-322), G-T5 (CE-34, until the suite is large), and §6.11 (CE-168; hk.ratchet itself is already `deferred`). Note that CE-199 also names G-T5, so classing G-T5 DEFERRED alone does not close that row;
- drops CE-17's rows once CE-17 closes (Verification state, §6.1, G-V1);
- decides whether an open refinement item that only names an already-built element keeps that element at "open work" in `context-engine coverage`. Today it does, so exit criterion 1 of the milestone can never read finished while any refinement is open.

**Done when:** the map is committed and `coverage` prints the exact list of what remains of exit criterion 1.

## Traps

## Read first
- `docs/charter.md` § Next milestone; DEC-287; the 2026-11-07e coverage map; `context-engine coverage`

## Log

- 2026-12-06b (claude-code/claude-opus-5-5): rerank: exit criterion 1: owns six open coverage rows; coverage cannot show what is left of the milestone until rows are classed
- 2026-12-10a (claude-code/claude-opus-5-5): rerank: NOW. EC1: it settles how exit criterion 1 is read and classes the deferred rows; coverage cannot list what is left of the milestone until then (named in six open-work rows).
- 2026-12-10b (claude-code/claude-sonnet-5-5): escalated: planner->fable: part-built rows 6.1/6.11/G-V3 class built with the deferred part in Reason; the small guards.py change goes ahead (rulings.md)
- 2026-12-10b (claude-code/opus-5.5): closed: f6109b6: coverage reads (built) map rows as built (DEC-424) and the 2026-12-10b map (DEC-425, frozen) supersedes 2026-11-07e; coverage prints 'Not yet built, deferred or prose-only (0): none'
  residual risk: none
