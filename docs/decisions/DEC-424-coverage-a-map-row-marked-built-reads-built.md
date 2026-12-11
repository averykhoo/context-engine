---
type: Decision
id: DEC-424
title: 'coverage: a map row marked (built) reads built whatever open item names it; an open refinement does not keep a built element open, so exit criterion 1 counts only unbuilt, undeferred, non-prose rows'
tasks: [CE-252]
actor: claude-code/claude-sonnet-5-5
decided: 2026-12-10
session: 2026-12-10b
decision_status: ACCEPTED
body_sha: sha256:4481cc12355d33ee542bf86c3943dab037090407c6a6385eaf1ad8f5701dbbfb
accepted_by: claude-code/opus-5.5
covered_by: DEC-434
---

Exit criterion 1 asks if each framework element is built, prose-only or deferred. An open refinement item that names an element already built does not keep the element open. This reads the criterion in its own words and does not change the milestone. Agent call (planner claude-opus-5-5, reader claude-fable-5-2), cheap to undo (a later map, or a one-line revert in `guards.py::_item_status`).

How coverage carries it: a row of the newest dated map whose class carries `(built)` (`EXISTING CE-n (built)`) reads built, whatever open item names it; the open refinements still show in the row's Board cell. A row without the mark keeps the old rule, so nothing reads built unless a dated map says so. `coverage` also prints, after the totals, the items that are not built, deferred or prose-only.

Rejected: (a) a closed home item means built: wrong for G-T5 (CE-14 closed, G-T5 unbuilt). (b) records only, no code: refinements keep rows open, so coverage can never print what is left.
