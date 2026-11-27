---
type: Task
id: CE-264
title: Trial a tools allowlist per subagent role
brief: Each role keeps the tools its real tasks use; ToolSearch with any MCP tool
pri: LATER
state: closed
deps: []
goals: [G-1]
source: session 2026-11-27c
created: 2026-11-27
moved: 2026-11-27c
updated: 2026-11-27c
status: deprecated
closed: 2026-11-27c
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

- 2026-11-27c (claude-code/claude-opus-5-5): design 2026-11-27c (.scratch/ce-264/design.md, 94 real agents sampled): five types, reader (Bash Read Grep Glob Write Edit TaskStop, sonnet), builder and verifier (Bash Read Grep Write Edit Monitor TaskStop), watcher (Bash Write Monitor TaskStop, haiku), lead (builder's plus Agent); est. 22-29k first call against worker's 44.1k; no PowerShell or Skill (powershell.exe from Bash). Trial copies went into .claude/agents/ at 2026-11-27T09:06:58+08:00 (untracked) and did NOT load mid-session in this Remote Control session: 'Agent type reader not found' via the Agent tool and a workflow agentType, twice, minutes apart. So the 2026-11-26 hot-load observation does not hold here; the trial needs an rc restart.
- 2026-11-27c (claude-code/claude-opus-5-5): correction: the trial types DID load, at the next turn boundary (listed as new agent types when the CI watcher's report arrived, a few minutes after the copy); a call made in the same turn as the copy, or right after, gets 'not found'. No restart needed. Push f0469ad: CI gate run 45920686944 and pages 45920686858 green (.scratch/ci-watch/f0469ad.md).
- 2026-11-27c (claude-code/claude-opus-5-5): closed: Five role types with a tools allowlist ship in the plugin (755256a) and load Monitor, TaskStop and the web tools on demand (ceca9b1, DEC-364); trial first calls 20.1-27.2k against 42.9-44.1k for context-engine:worker
  residual risk: INV-267
