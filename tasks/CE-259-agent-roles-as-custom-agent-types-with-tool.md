---
type: Task
id: CE-259
title: Agent roles as custom agent types with tool allowlists, to drop the bridge's inline tool block from every start
pri: LATER
state: closed
deps: []
goals: [G-1]
source: session 2026-11-26b
created: 2026-11-26
moved: 2026-11-26c
updated: 2026-11-26c
status: deprecated
closed: 2026-11-26c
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

- 2026-11-26c (claude-code/claude-opus-5-5): DEC-357: owner go-ahead (roles planner, builder, verifier, commit/close), reframed: cut the bridge's tools (claude-code-remote + Artifact) from every subagent, since only the top level needs them. First settle, in a bridge session, whether a blocklist (disallowedTools) works and whether a Workflow agent() naming the type (agentType) gets its tool list.
- 2026-11-26c (claude-code/claude-opus-5-5): Probed 2026-11-26 (session 2026-11-26c, CLI 2.1.304, opus). In this bridge session, Workflow run wf_2908266d-fbc: agent() with no agentType started at 81,180 tokens with 34 claude-code-remote tools + Artifact inline (50 tools); general-purpose 81,499 and claude 81,628, the same set; Explore 53,164 (no CLAUDE.md, no Artifact, still the 34 remote tools); agentType housekeeper 19,610 with only its 2 allowlisted tools. So a Workflow agent() naming a custom type does get its tool list. In a subprocess (emptydir, a fake MCP server serving the 34 remote schemas + Artifact's, /context with --agents/--agent): disallowedTools as server names (mcp__remote), as every tool name, or as mcp__remote__* each removed all 54.5k of them and kept the 7.2k of built-in tools; the control with no disallowedTools kept them. Not yet seen in a real bridge session: a disallowedTools type there (types load at session start only).
- 2026-11-26c (claude-code/claude-opus-5-5): closed: done in f46815f
  residual risk: INV-265
