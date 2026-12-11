---
type: Task
id: CE-287
title: Probe the session and agent ids hooks see, for local history
brief: Spike only; no code kept
pri: SOMEDAY
state: open
deps: []
goals: [G-7]
source: session 2026-12-06g
created: 2026-12-06
moved: 2026-12-11a
updated: 2026-12-11a
---

Probe what session and agent ids Claude Code hooks and shells see, before building local history (DEC-407)

A spike, no code kept: the findings go in an evidence doc and the history design.

## Traps
- Answer each probe first-hand: the main conversation, an Agent-tool subagent, a Workflow agent, after resume and after compaction.
- Questions: is a subagent's hook session_id the parent's; does it equal CLAUDE_CODE_SESSION_ID in that agent's Bash; does PostToolUse fire for subagent and Workflow edits; are agent_id and tool_use_id present; does the MCP server see CLAUDE_CODE_SESSION_ID.
- Also time one hook doing both Pre and Post work against the 0.5 s per edit fable measured (owner call 3 waits on this).

## Read first
- docs/evidence/rollback-local-history-fable-2026-12-06.md § 2 (Attribution, Probes still needed); docs/evidence/worker-hooks-spike-2026-11-26.md (q2a, q4c)

## Log

- 2026-12-06h (claude-code/claude-opus-5-5): DEC-408: the timings here feed the later default-on call; measure hook latency per edit.
- 2026-12-11a (claude-code/opus-5.5): rerank: to SOMEDAY: its consumers CE-288/289/292 are SOMEDAY; owner 'not the highest priority'; 6.13 deferred so EC1 holds
