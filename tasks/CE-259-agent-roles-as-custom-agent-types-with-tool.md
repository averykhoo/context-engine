---
type: Task
id: CE-259
title: Agent roles as custom agent types with tool allowlists, to drop the bridge's inline tool block from every start
pri: LATER
state: open
deps: []
goals: [G-1]
source: session 2026-11-26b
created: 2026-11-26
moved: 2026-11-26b
updated: 2026-11-26b
---

Give each agent role (planner, builder, verifier, commit/close, reviewer) a custom agent type in `.claude/agents/` with a `tools` allowlist, so an agent no longer starts with the bridge's inline tool block (CE-258: ~43-54k of the ~83k start; the `housekeeper` type, which has an allowlist, started at 21,152 in a bridge session).

## Traps

- An allowlist without `ToolSearch` inlines every MCP schema in full (CE-258 R9, +67k): any role that uses the context-engine MCP tools must list `ToolSearch`.
- Not yet tested: that a Workflow `agent()` call naming the type (`agentType`) gets the allowlist, and what a custom type still loads (CLAUDE.md files loaded in CE-258's custom-agent run).
- Role packs (which runbooks each role reads) are the second half: design them with the owner (DEC-356 thread).

## Read first

- `docs/evidence/agent-startup-context-2026-11-26.md`
- `.claude/agents/housekeeper.md`, `docs/runbooks/fan-out.md`

## Log
