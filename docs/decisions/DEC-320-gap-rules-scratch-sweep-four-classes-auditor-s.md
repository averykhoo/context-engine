---
type: Decision
id: DEC-320
title: GAP rules (.scratch sweep four classes, auditor's own report dir, eager commit on a green gate, CI/CD config out of feature branches) are not moved into the kit inside CE-40; a LATER follow-up carries the kit change
tasks: [CE-40]
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
decided: 2026-11-08
session: 2026-11-07e
body_sha: sha256:4cc85c3d2d3d96d7af5313861395bd18d18b30ee87053f175c9ba5e3f4b99491
refs: [ASK-57]
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-396
---

An agent's call under P8 (cheap to undo: a board row), made by CE-40's builder in session 2026-11-07e on 2026-11-08, following the planner's design. Not owner words.

The framework-shaped rules in the owner's global `CLAUDE.md` that no FRAMEWORK, contract or runbook text holds (the `.scratch/` sweep's four classes and "SALVAGE is the deliverable", excluding the auditing agent's own report directory, committing eagerly once the gate is green, keeping CI/CD config changes out of feature branches) are not moved into the kit inside CE-40. Moving them is a kit change: it ships to every adopting repo, needs the byte-equal kit copy of each runbook, may touch the contract (a framework version bump) and has its own design. DEC-162 limits CE-40 to drafting the trimmed text. A LATER follow-up task carries the kit change; until then the trimmed global text keeps these rules in its "Not yet in the framework" section.
