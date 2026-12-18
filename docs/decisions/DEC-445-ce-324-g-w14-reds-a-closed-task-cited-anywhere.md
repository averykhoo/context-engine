---
type: Decision
id: DEC-445
title: 'CE-324: G-W14 reds a closed task cited anywhere in a banner; session close refuses too (fable ruling)'
actor: owner asked
ruled_by: fable
decided: 2026-12-12
session: 2026-12-12c
decision_status: ACCEPTED
body_sha: sha256:8c8fd189416c60f01f022695e1573a77112bbcf7ddca97fc1fe69f4af2f0485e
accepted_by: claude-code/opus-5.5
covered_by: DEC-448
---

Owner, DEC-444: "Hmm just fail the lint we can fix it in the middle of whatever each repo is doing. And fail it starting now since anything we don't guard gets ignored"

## Ruling

Ruled by the fable arbiter on the planner's two open calls (PROVISIONAL, agent call, not owner words).

1. A closed task, ask, pause or baton cited anywhere in a banner line is red under G-W14, including a task cited as provenance. Reason: AC-259 says "every banner line that cites a closed task" and DEC-444 says anything unguarded gets ignored; a parenthesis exemption would be such a hole. This narrows the CE-324 brief's earlier "provenance stays allowed" wording (the agent's proposal, not owner words). Decisions and stories cited as provenance stay allowed. An exemption is cheap to add later.
2. `session close` refuses when it keeps or is given a banner naming a closed item, before any write, so a close never writes what lint then fails. Housekeeping that expires a cited baton mid-close is left to lint afterwards.
