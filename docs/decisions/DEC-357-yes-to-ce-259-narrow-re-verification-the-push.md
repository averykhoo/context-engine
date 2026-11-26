---
type: Decision
id: DEC-357
title: Yes to CE-259, narrow re-verification, the push and deleting grep.exe.stackdump; cut the bridge's tools from subagents
actor: owner
decided: 2026-11-26
session: 2026-11-26c
decision_status: ACCEPTED
body_sha: sha256:b232aac9535e4cbc79b98d15ede941fae0ce74fea19e53e6a5183b56835a3b51
---

Owner, 2026-11-26 (session 2026-11-26c), in chat, answering the four calls session 2026-11-26b left for them.

The session's four calls, in its words (the session's, not the owner's):
1. "CE-259: whether to go ahead, and which roles you want. My draft from last time was planner, builder, verifier and commit/close."
2. "Narrowing re-verification: you haven't confirmed the rule yet. Re-runs after a fix would cover only the affected tests plus a set that always runs, and the full gate would still run once on the final tree."
3. "The push: HEAD is ahead of origin/main and nothing is pushed."
4. "`grep.exe.stackdump`: whether to delete it."

The owner's reply, verbatim:

"Yes to all 4 decisions, and let's look into cutting out remote control bloat from subagents since only the top level ever really needs that (I think? Any exceptions?)"
