---
type: Task
id: CE-261
title: Ship the worker agent type in the engine's plugin, with hooks that start every subagent at every depth as it
brief: a hook over a rule (no tokens, can't be forgotten); test in a real bridge session after the owner restarts
pri: LATER
state: closed
deps: [CE-259]
goals: [G-1]
source: session 2026-11-26c
created: 2026-11-26
moved: 2026-11-27a
updated: 2026-12-19d
status: deprecated
closed: 2026-11-27a
---

Ship the `worker` agent type with the engine, through its Claude Code plugin, and make every subagent at every depth start as it (owner, DEC-358: "It needs to be used for sub sub agents recursively too", "Let's ship it with the engine yes, and make it a rule or tool call to start the subagent, whichever is easier or costs fewer tokens in the long run").

Measured 2026-11-26 in a Remote Control session (CE-259's log): a subagent's tools come from its own type, not its parent's. A `worker` started a `general-purpose` child at 79,793 first-call tokens with all 34 `mcp__claude-code-remote__*` tools and Artifact; a `worker` child started at 39,734 with none. A Workflow `agent()` with `agentType: 'worker'` started at 39,537, against 80,978 with none. Workflow agents have no Agent tool, so nesting comes only through the Agent tool.

The session's proposal (an agent's call, PROVISIONAL): a hook, not a rule, because a hook costs no tokens and cannot be forgotten.

1. `plugin/agents/worker.md`: the type, from this repo's `.claude/agents/worker.md` (AC-213).
2. A `PreToolUse` hook on the Agent tool that rewrites `subagent_type` to the plugin's worker when it is `general-purpose`, `claude` or absent, and passes any other type through (`Explore`, `housekeeper`, a repo's own). Hooks fire for a subagent's own tool calls, which makes it recursive.
3. A `PreToolUse` hook on `Workflow` that refuses a script with an `agent()` call naming no `agentType`, with the remedy in its message. Rewriting the script is too fragile.
4. One line in the kit's contract naming the type, for a harness or session without the plugin.

## Traps

- Untested: whether a `PreToolUse` hook may change the Agent tool's input (`updatedInput`), or only allow or deny it; whether it fires inside subagents and inside a workflow's agents; what name a plugin agent type gets (it may be prefixed, `context-engine:worker`); whether a plugin agent may carry `disallowedTools`. Test each in a real Remote Control session: the owner restarts Claude Code to load the plugin (owner, DEC-358: "I can restart this Claude cli when you're ready to test things").
- A custom type's body replaces Claude Code's default subagent prompt. Keep it short; the CLAUDE.md files still load.
- The kit and plugin ship to every adopter's repos: the bridge's tool names do not exist where there is no Remote Control, and naming them must stay harmless there.
- Then drop this repo's `.claude/agents/worker.md` and AC-213's test for the plugin's copy, or keep them pinned to it: never two copies that can drift.
- The CLAUDE.md rule was tried in 2026-11-26c and dropped: CLAUDE.md is at its G-D1 cap (140 lines, 10,000 bytes), a cap that keeps every agent's start small (diff kept at `.scratch/ce-259/dropped-claude-md-rule.diff`).

## Read first

- `docs/evidence/agent-startup-context-2026-11-26.md`, CE-259's log
- `plugin/hooks/hooks.json`, `tests/test_plugin.py`, FRAMEWORK §11.2
- `docs/decisions/DEC-358-*.md`, DEC-97, DEC-306 (the kit ships no agent types today: this reverses that for the plugin)

## Log

- 2026-11-26c (claude-code/claude-opus-5-5): Spike 2026-11-26 (claude -p, CLI 2.1.304, sonnet; log .scratch/ce-261/spike.md, to be moved into docs/evidence by the build): a PreToolUse hook (matcher Agent|Task) returning updatedInput with no permissionDecision rewrites subagent_type and the child runs as it; it fires for a subagent's own Agent call (stdin carries agent_id, agent_type), so the grandchild is a worker too (spawnDepth 2); a plugin agent is listed as <plugin>:worker and a bare 'worker' fails; a plugin agent's disallowedTools works; Workflow exists in -p, its hook sees tool_input.script and can deny, and hooks fire inside workflow agents; a silent or allowing hook added 0 tokens (33,752 both). Traps: updatedInput replaces the whole input (copy every field); agent() has a prompt-only form; scriptPath/name/resumeFromRunId carry no script; a hook 'allow' skips permission checks, so send updatedInput without a decision and only ever deny on Workflow.
- 2026-11-27a (claude-code/claude-opus-5-5): df47598: CE-261: spike findings on the hooks
- 2026-11-27a (claude-code/claude-opus-5-5): 380cf23: CE-261: the plugin ships the worker type, and a PreToolUse hook starts every default subagent as it
- 2026-11-27a (claude-code/claude-opus-5-5): L2 2026-11-27a: 'claude --plugin-dir ... rc' does NOT load the plugin into Remote Control sessions: rc spawns each session as its own 'claude --print --sdk-url ...' worker and does not pass --plugin-dir on (a general-purpose probe and its child both ran general-purpose with the 34 remote tools). Installed instead at local scope ('claude plugin marketplace add <repo> --scope local', 'claude plugin install context-engine@context-engine --scope local'; read from the working tree's plugin/). A headless claude -p in this repo then ran a general-purpose Agent call as context-engine:worker (session e8cbc323, meta agentType context-engine:worker), through the git launcher on Windows. The Remote Control trial needs rc restarted so its worker reads the setting.
- 2026-11-27a (claude-code/claude-opus-5-5): closed: L2 passed in a live Remote Control session (ff859d6): default subagents run as context-engine:worker at depths 1 and 2 (44.1k/43.9k first call against 83k), an untyped workflow agent() is refused with the remedy
  residual risk: INV-266
- 2026-12-19d (claude-code/sonnet-5.5): Moved from src/context_engine/hook.py (CE-333): the Workflow check's known limits (a regex literal holding a quote can desynchronise the mask; an agent() inside a template's ${...} is not seen; an untyped call wrapping a typed one reads as typed; options passed only by a variable or spread, and a local function agent(, are refused; a workflow name is not resolved to its file) are accepted because a false refusal costs one retry with the remedy in hand and a miss costs only tokens.
