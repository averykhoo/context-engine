---
type: Task
id: CE-288
title: 'Local history capture: hook stores edit-tool writes per agent'
brief: The hook never blocks or fails an edit
pri: SOMEDAY
state: open
deps: [CE-287]
goals: [G-7]
source: session 2026-12-06g
created: 2026-12-06
moved: 2026-12-10a
updated: 2026-12-27d
---

Local history capture: a hook stores before and after bytes of every edit-tool write, per agent (DEC-407)

Pre/PostToolUse on Write|Edit|NotebookEdit, paired on tool_use_id; objects in .context/history/objects (zlib, sha256), one JSONL log per harness session and agent; session start records harness_session; a git status + hash sweep line at session start and close.

## Traps
- The hook decides nothing and never blocks a tool call; a hook failure must not fail the edit.
- The log is a lower bound (Bash, MCP, other harnesses, humans are not captured): never infer ownership from a tree diff.
- Provisional agent calls, flagged for the owner: own object folder, not git's object DB (fable: prune is not ours); a [history] switch in context.toml or on by default is still the owner's (call 4).
- Sabotage every guard with a fresh PYTHONPYCACHEPREFIX.

## Read first
- docs/evidence/rollback-local-history-fable-2026-12-06.md § 2; the probe task's evidence; src/context_engine/hook.py; plugin/hooks/hooks.json

## Log

- 2026-12-06h (claude-code/claude-opus-5-5): DEC-408: a [history] switch in context.toml, off by default; record per-edit latency and storage per thousand edits so the owner can decide to default it on later.
- 2026-12-10a (claude-code/claude-opus-5-5): rerank: SOMEDAY. Owner called local history not the highest priority; CE-252 is to class 6.13 as deferred.
- 2026-12-27d (claude-code/opus-5.6): From CE-290's close: its uncommitted arm (undoing an edit never committed) is to be drilled again once local history exists.
