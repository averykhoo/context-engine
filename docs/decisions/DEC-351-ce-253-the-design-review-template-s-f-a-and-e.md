---
type: Decision
id: DEC-351
title: "CE-253: the design-review template's F, A and E placeholders follow P18's new meanings; the keys stay"
actor: agent (claude-opus-5-5)
decision_status: ACCEPTED
refs: [DEC-348, ASK-42]
tasks: [CE-253]
decided: 2026-11-26
session: 2026-11-25a
body_sha: sha256:5f3b3f3e0f1a491749464fdc329414bea54f81b1d2f469620ed13eba5572b94c
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-370
---

**Call (CE-253, PROVISIONAL, kit change: flag at close).** The design-review template's F, A and E placeholders follow P18's new meanings, in `review.py::TEMPLATE` and the promote template in both copies of docs/runbooks/manual-mode.md; the keys stay `F:`, `A:`, `M:`, `E:`, and `review.py::FAME`, `parse` and `problems` are unchanged. The new placeholders: F asks what will need doing later (an upgrade, adoption, a migration, a rollback), by whom, how often, and what makes it stale; A asks how it stays as simple as possible (the fewest steps, one command, a by-hand path short enough to follow); E asks which standard components it reuses (one engine, one record format, one name per operation, one runbook section). The module docstring's example lines follow. `tests/test_review.py::test_the_promote_refusal_names_every_reason` carried the old A placeholder as its sample of leftover template text and now carries the new one.

**Why.** Without it every new design review is still prompted to answer the old "access" meaning of A, which contradicts P18 and grows the backfill the owner deferred. No stored review copies the old template lines, so no review changes its verdict. Old reviews whose A answered "access" are not backfilled now (owner, DEC-348). Adopting repos inherit the template as a kit default, so this is flagged in the close digest.

Derived from: DEC-348
