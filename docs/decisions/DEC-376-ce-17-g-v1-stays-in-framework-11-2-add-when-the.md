---
type: Decision
id: DEC-376
title: 'CE-17: G-V1 stays in FRAMEWORK 11.2 (add when the trigger fires), not the 11.1 minimum set'
actor: claude-code/claude-sonnet-5-5
decision_status: ACCEPTED
decided: 2026-12-05
session: 2026-12-05c
body_sha: sha256:6641f82909a0b9e01da1eaca5bffda78e672dc2d56312d4e373248dcae7a4266
refs: [CE-17, ASK-58]
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-397
---

Agent call (ruled fable, planner open call 2, option A), PROVISIONAL. CE-17's task text left 'decide whether G-V1 joins the 11.1 minimum set' open. The spec has said since the scaffold (a764d4b) that the trigger 'did the gate pass on this tree?' keeps coming up -> G-V1 in 11.2, and 11.1's gate paragraph uses G-V1 where [gate] is set. This records that as the call; no spec change. One spec line to undo; the owner can overturn it. Links: CE-17, US-10.
