---
type: Task
id: CE-264
title: Trial a tools allowlist per subagent role
brief: Each role keeps the tools its real tasks use; ToolSearch with any MCP tool
pri: LATER
state: open
deps: []
goals: [G-1]
source: session 2026-11-27c
created: 2026-11-27
moved: 2026-11-27c
updated: 2026-11-27c
---

Trial a `tools` allowlist per subagent role, to cut what every subagent loads at start (owner, DEC-361: "let's try out the tool allowlist for subagents"; residual INV-265 of CE-259).

Measured 2026-11-27 in a Remote Control session (CE-261 L2): a `context-engine:worker` starts at 44.1k first-call tokens. It still carries every built-in tool schema (Agent, Bash, PowerShell, Read, Edit, Write, Glob, Grep, Skill, ToolSearch ...), the skill listing, and every MCP tool's name. The housekeeper, with a two-tool allowlist, started at 19.6k on 2026-11-26.

## Traps

- With any MCP tool on the list, `ToolSearch` must be on it too; otherwise every allowed MCP schema goes inline (R9, +67k).
- A custom type's body replaces Claude Code's default subagent prompt; CLAUDE.md files still load.
- Every role needs Write (or Edit) to persist its output (contract § The coordinator).
- An agent that delegates needs Agent; its children are rewritten to `context-engine:worker` unless typed.
- On Windows the Bash tool is Git Bash; this repo's commands are written for it. PowerShell may be droppable.
- A role that turns out to lack a tool fails quietly mid-task: the trial must run a real task per role, not only a hello.

## Read first

- `docs/evidence/agent-startup-context-2026-11-26.md` (levers, R9, R12)
- `docs/evidence/worker-hooks-spike-2026-11-26.md` § L2
- `.claude/agents/housekeeper.md`, `plugin/agents/worker.md`

## Log
