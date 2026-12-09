---
type: Task
id: CE-284
title: "session close counts --covered-by acceptances as silent: an owner-covered accept is not an arbiter's"
pri: NOW
state: closed
deps: []
goals: [G-2]
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-09b
updated: 2026-12-09b
status: deprecated
closed: 2026-12-09b
---

2026-12-06c: the close refused a summary for not counting '68 accepted silently', but all 68 were decision accept --covered-by DEC-396/397, the owner's answers to ASK-57/58. DEC-391's count is for calls a non-owner accepted with no owner review (--gap); Engine.session_close should leave covered-by acceptances out of it. Sabotage the fix both ways.

## Log

- 2026-12-09b (claude-code/claude-sonnet-5-5): closed: covered-by accepts no longer counted silent; verifier PASS
  residual risk: none
