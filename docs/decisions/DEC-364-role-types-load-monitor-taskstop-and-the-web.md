---
type: Decision
id: DEC-364
title: Role types load Monitor, TaskStop and the web tools on demand through ToolSearch; no engine MCP wildcard
actor: owner asked
ruled_by: claude-code/claude-opus-5-5
answers: DEC-363
decided: 2026-11-27
session: 2026-11-27c
decision_status: ACCEPTED
body_sha: sha256:25adb7477a4cbe27490d2edca1786bee39d93e98cb8529ffd324be9feea1b4c7
refs: [ASK-58]
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-397
---

Owner, 2026-11-27 (session 2026-11-27c), delegating the dynamic tool loading calls (recorded as DEC-363), verbatim: *"Some of these seem like good ideas, I'll leave it to you or fable to decide"*

## Ruling

**Context:** the owner left the dynamic tool loading calls to the agent (DEC-363: "Some of these seem like good ideas, I'll leave it to you or fable to decide"). This is the agent's call under that delegation. It is PROVISIONAL until the owner reviews it. It was settled by measurement, so no fable review was needed. Probe P5, 2026-11-27, session 2026-11-27c, haiku, first-call tokens (input + cache_read + cache_creation of the first assistant message):

- `watcher` (Bash, Write, Monitor, TaskStop; Monitor and TaskStop inline): 23,201.
- p5a (the same plus ToolSearch): 20,120. Monitor and TaskStop are deferred, so only their names are sent. The snapshot held Bash, Write, ToolSearch and SubagentHandback.
- p5b (p5a plus WebFetch, WebSearch and `mcp__plugin_context-engine_engine__*`): 21,654. 72 names are deferred, 68 of them the engine's. `tools:` accepts the server wildcard. WebFetch loaded through ToolSearch, and the engine's `routes` tool loaded and ran.

The 536 agents of the CE-264 census used Monitor in about half the real ones, the web in 2, and an engine MCP tool in 1.

**Decision:**

- P5-1: every role type lists ToolSearch, so Monitor and TaskStop stay deferred until an agent loads them. This saves about 3k per start for `builder`, `verifier`, `watcher` and `lead`.
- P5-2: `reader` and `verifier` also list WebFetch and WebSearch, deferred, so a check that reads a page needs no `context-engine:worker`.
- P5-3: no type lists the engine's MCP server. Its names cost about 1.5k per start, and the CLI in Bash does the same work. `context-engine:worker` stays the type for an MCP-only job.
- P5-4: each type's body and description say these tools are loaded on demand with ToolSearch (`select:<name>`), and no longer say "no web tools" for reader and verifier.
