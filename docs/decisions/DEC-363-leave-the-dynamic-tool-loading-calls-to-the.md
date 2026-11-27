---
type: Decision
id: DEC-363
title: Leave the dynamic tool loading calls to the agent (or fable)
actor: owner
decided: 2026-11-27
session: 2026-11-27c
decision_status: ACCEPTED
body_sha: sha256:6556ac96455c025479429f61b2d9cd3acd6be99fee171236daf3b011e9fd53aa
---

Owner, 2026-11-27 (session 2026-11-27c), in chat. They asked "Any way for an agent to request more tools? Or dynamically load them?". The session's answer, in its words (the session's, not the owner's), was: no mid-run request exists; ToolSearch loads deferred tools only from the type's own list; escalate through the type's report or through a lead's context-engine:worker child. It proposed probe P5: does a custom type that lists ToolSearch keep Monitor, TaskStop, WebFetch and WebSearch deferred as names, and does `tools:` accept an MCP server entry such as `mcp__context-engine__*`? If so, fold that into the role types. It offered: "Want me to?"

The owner's reply, verbatim:

"Some of these seem like good ideas, I'll leave it to you or fable to decide"
