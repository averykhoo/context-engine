---
type: Decision
id: DEC-425
title: 'coverage map 2026-12-10b supersedes 2026-11-07e: every unbuilt-by-lint row re-checked and marked (built) where it holds; 6.13 and G-T5 DEFERRED; 6.1, 6.11 and G-V3 built with their deferred parts named'
tasks: [CE-252]
actor: claude-code/claude-sonnet-5-5
decided: 2026-12-10
session: 2026-12-10b
decision_status: ACCEPTED
body_sha: sha256:64e4f44b03ff612e522c2ca80148fc91f1ad2f5acfd8510d377b3b60d1ad4ed6
accepted_by: claude-code/opus-5.5
covered_by: DEC-434
---

Coverage map 2026-12-10b (`docs/evidence/framework-coverage-2026-12-10b.md`) supersedes 2026-11-07e (DEC-287: the newest map wins). Every row lint does not report was re-checked first-hand at HEAD and marked `(built)` where its home holds (DEC-424). Section 6.13 and G-T5 are DEFERRED (reason and un-defer trigger in the rows); 6.1, 6.11 and G-V3 are built with their deferred parts named in Reason (sync pass and background-agent lock: CE-277; `hk.ratchet`: CE-168). Memory is PROSE-ONLY. A 6.14 Rerank row is new. Agent call, PROVISIONAL.

This departs from the task brief's "6.11 DEFERRED", on the fable reader's ruling (escalated: planner->fable): `hk run` works, and DEFERRED on the whole row would count the deferred part twice and report a working procedure as not built.
