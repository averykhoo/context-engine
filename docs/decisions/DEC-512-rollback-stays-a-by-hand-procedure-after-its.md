---
type: Decision
id: DEC-512
title: Rollback stays a by-hand procedure after its drill; the engine operation stays deferred
actor: claude-code/opus-5.6
decision_status: PROVISIONAL
date: '2026-12-27'
refs: [DEC-322]
tasks: [CE-215]
decided: 2026-12-27
session: 2026-12-27d
body_sha: sha256:15b0ad5efd92d8845f26b9729a11594623db9bb611096b8c5dfbf922ef1bb981
---

CE-215 (an engine operation for rollback) stays deferred, though its trigger fired: the drill (CE-290) ran and its findings are in the runbook (DEC-322's amendment). Three runs by hand undid one session's work and kept the other's, so the steps work, and no real rollback has been needed. FRAMEWORK §6.13 now names two triggers: the first real rollback, or the owner asks. Rejected for now: building it, which is large and depends on local history (CE-289).
