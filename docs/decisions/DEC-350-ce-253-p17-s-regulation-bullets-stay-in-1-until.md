---
type: Decision
id: DEC-350
title: "CE-253: P17's regulation bullets stay in §1 until CE-254 moves them into the why-file"
actor: agent (claude-opus-5-5)
decision_status: ACCEPTED
refs: [DEC-348, ASK-42]
tasks: [CE-253]
decided: 2026-11-26
session: 2026-11-25a
body_sha: sha256:ca0d1d3dd3ab8e8f95a96afed08f82a7594df988633ba8ffdddcb50a6cf9b3bb
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-370
---

**Call (CE-253, PROVISIONAL).** P17's Singapore-regulation bullets, and the "Adapted from" sentences of P17 (the Workplace Safety and Health (Design for Safety) Regulations 2015) and P18 (the Building and Construction Authority's Design for Maintainability), stay in FRAMEWORK §1 for now. CE-254 moves P17's bullets into P17's section of the why-file in the same commit that creates that file.

**Why.** The task left the choice to the planner. Moving the bullets now has no destination, since the why-file is CE-254's to create; leaving them until then means no commit loses them. Recorded on CE-254 as a comment so the move is not forgotten.

Derived from: DEC-348
