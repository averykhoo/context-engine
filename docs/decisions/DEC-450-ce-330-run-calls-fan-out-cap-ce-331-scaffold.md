---
type: Decision
id: DEC-450
title: 'CE-330 run calls: fan-out cap, CE-331 scaffold task, opus fix round, draft committed before owner review'
actor: agent (claude-code/claude-sonnet-5-5)
decision_status: ACCEPTED
refs: [CE-330, CE-331]
decided: 2026-12-18
session: 2026-12-18a
body_sha: sha256:caa917b84814a042342abd6aa9e60e683976a900d170de55302896896e691bfe
accepted_by: claude-code/opus-5.5
covered_by: DEC-451
---

CE-330 run calls, made by the agent (PROVISIONAL, cheap to undo):

1. fan-out.md's G-D1 max_lines raised 150 -> 175 (context.toml and the kit template), because the CE-214/CE-262 runbook additions needed it; its byte cap (12260 of 12500) is the next limit.
2. CE-331 opened for the contract-why scaffolding (contract-why.md, its test and route, site pages), a sub-task of CE-330 step 5.
3. The wording draft's fix round 2 ran on opus (escalated: builder fix after 2 verifier FAILs).
4. The wording draft is committed (4ca005f) before the owner reads it, so the owner reads a tracked file; nothing in the contract changed.
5. CE-330 stops before step 7; the owner's 19 calls are in the draft's `## Calls for the owner`.
