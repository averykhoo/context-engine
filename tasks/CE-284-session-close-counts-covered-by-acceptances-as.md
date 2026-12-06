---
type: Task
id: CE-284
title: "session close counts --covered-by acceptances as silent: an owner-covered accept is not an arbiter's"
pri: LATER
state: open
deps: []
goals: [G-2]
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-06c
updated: 2026-12-06c
---

2026-12-06c: the close refused a summary for not counting '68 accepted silently', but all 68 were decision accept --covered-by DEC-396/397, the owner's answers to ASK-57/58. DEC-391's count is for calls a non-owner accepted with no owner review (--gap); Engine.session_close should leave covered-by acceptances out of it. Sabotage the fix both ways.
