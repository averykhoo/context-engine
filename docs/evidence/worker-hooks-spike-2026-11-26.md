# The plugin's default subagent type and its PreToolUse hooks: spike and build checks (CE-261, 2026-11-26)

FROZEN 2026-11-26 (session 2026-11-26c). The CE-261 spike's log, transcribed, with two checks from the build (live probe L1 and the launcher's wall time). Agent findings, not owner words. Every number was measured on 2026-11-26 with Claude Code CLI 2.1.304 on this Windows laptop. The raw runs (`claude -p` stream-json), the hook logs and the throwaway project and plugin were in `.scratch/ce-261/`, and they are not kept.

Why it was asked: CE-259 (DEC-357) measured that a subagent's tools come from its own type, not its parent's. A `worker` started a `general-purpose` child at 79,793 first-call tokens, with all 34 `mcp__claude-code-remote__*` tools and Artifact, and a `worker` child at 39,734 with none. A workflow `agent()` with `agentType: 'worker'` started at 39,537, against 80,978 with none (`docs/evidence/agent-startup-context-2026-11-26.md`, CE-259's log). DEC-358 asked whether a hook could make that the default at every depth, so nobody has to remember it.

## Setup

- Runner: `claude -p "<prompt>" --model sonnet --output-format stream-json --verbose --include-hook-events --permission-prompts none`, with every `CLAUDE*` env var unset and session persistence on (so the subagent transcripts and their `.meta.json` could be read).
- A temp project with its own `git init`. For Q1 and Q2 it held `.claude/agents/worker.md` with `disallowedTools: mcp__remote` and a `.claude/settings.json` PreToolUse hook, matcher `Agent|Task|Workflow`, running a Python hook that logged every stdin and rewrote `subagent_type` `general-purpose`, `claude` or absent to `worker`.
- A fake MCP config with two servers, `remote` and `artifact`, stood in for the Remote Control bridge.
- For Q3 to Q5 the project's agent and settings were moved aside, and a throwaway plugin (`.claude-plugin/plugin.json` named `cespike`, `agents/worker.md`, `hooks/hooks.json`) was loaded with `--plugin-dir`. Its manifest named neither `agents/` nor `hooks/hooks.json`, and both loaded by convention.

## Runs

### Q1: does a PreToolUse rewrite of `subagent_type` take effect?

- **q1a.** The tool is `Agent` in the tool_use and in the hook's `tool_name`, but `Task` in init's tools list, so the matcher `Agent|Task|Workflow` covers both. The hook's output copied the whole input with `subagent_type: worker` and `permissionDecision: allow`. Subagent meta: `{"agentType":"worker","spawnDepth":1,"requestShape":"foreground"}`. Its transcript held 0 `mcp__remote__*` names and 1 `mcp__artifact__*`. First call: 28,817 tokens.
- **q1b (control: the hook only logs).** Meta `{"agentType":"general-purpose","launchedWithDefaults":true,"requestShape":"background"}`. The transcript held 34 `mcp__remote__*` names. First call: 28,374 tokens. MCP tools were deferred behind ToolSearch in this run, so the type showed as names in the deferred list, not as a jump in tokens.
- **q1-rewrite-nodecision.** `updatedInput` (the full input, the type swapped) with NO `permissionDecision` was honoured: meta `agentType: cespike:worker`. So the hook need not return `allow`, which leaves every permission rule and prompt in force.
- **q1-rewrite-partial.** `allow` with `updatedInput: {subagent_type}` alone failed: `PreToolUse hook for Agent returned updatedInput that failed schema validation: ... required parameter description is missing ... prompt is missing`. updatedInput REPLACES the input; it is not merged.

Verdict: YES. The rewrite is honoured, and the type's `disallowedTools` apply.

### Q2: does it hold at every depth?

- **q2a.** Parent -> Agent(general-purpose "middle") -> middle told to Agent(general-purpose "leaf"). The hook fired twice. The second stdin carried `agent_id` and `agent_type: worker`, so a hook can tell a subagent's call from the top level's. Metas: middle `{"agentType":"worker","spawnDepth":1}`, leaf `{"agentType":"worker","parentAgentId":"...","spawnDepth":2}`. Neither transcript held a remote name.

Verdict: YES. PreToolUse fires for a subagent's own Agent call, and the grandchild is a worker.

### Q3: a plugin's agent and hooks

- **q3a.** init's `agents`: `['cespike:worker', 'claude', 'Explore', 'general-purpose', 'Plan', 'statusline-setup', 'web-fetch']`; `/context` listed `worker | Plugin | 42` under Custom agents (42 tokens).
- **q3b.** The plugin's own hooks.json fired, rewriting to `cespike:worker`. Meta `{"agentType":"cespike:worker","spawnDepth":1}`; 0 remote names in its transcript. `disallowedTools` in a plugin agent's frontmatter works.
- **q3c.** Rewriting to a bare `worker` fails: `Agent type 'worker' not found. Available agents: cespike:worker, claude, ...`. A plugin's agent is named `<plugin name>:<agent name>`, and the error names a type the model never asked for. A repo that also keeps its own `.claude/agents/worker.md` lists both `worker` and the plugin's.

### Q4: Workflow

- init's tools list includes `Workflow` in every `-p` run.
- **q4a.** The model wrote `await agent("Reply DONE.")`, the prompt-only form with no options object. The hook's stdin had `tool_input.script` holding the full script. The hook's `deny` came back as a tool error with its reason, which the model read.
- **q4b.** A typed `agent()` with the hook silent was then denied by the harness's own check ("Review dynamic workflow before running"), which has no approval surface under `--permission-prompts none`. The Workflow tool's inputs: `args`, `description` (ignored), `name` (a predefined workflow, built-in or in `.claude/workflows/`), `resumeFromRunId`, `script`, `scriptPath` (a file on disk, which takes precedence over `script` and `name`), `title` (ignored).
- **q4c.** With `--allowedTools Workflow Read`, `await agent("...", { agentType: "cespike:worker" })` ran. Workflow agent meta: `{"agentType":"cespike:worker","workflowPhase":"Run","spawnDepth":1}`; 0 remote names. A PreToolUse `Read` hook fired for the workflow agent's own Read, its stdin carrying `agent_id` and `agent_type`: hooks fire inside a workflow's agents too.

Verdict: YES. A Workflow hook sees the script and can deny with a reason. `agentType` takes the plugin-prefixed name.

### Q5: what a hook costs

Prompt "Read README.md once, reply OK", the plugin loaded in all three runs, `--allowedTools Read`, a hook on matcher `Read`:

| run | hook | parent call 1 | parent call 2 (after the tool result) |
|---|---|---|---|
| q5-none | `{"hooks": {}}` | 33,752 | 37,786 |
| q5-log | silent, no stdout | 33,752 | 37,786 |
| q5-allow-echo | `allow` + reason + updatedInput | 33,752 | 37,786 |

The three runs match to the token. Registering a hook adds nothing to the system prompt. The allow-echo run stored one `hook_success` attachment in the session file, which is not sent to the model. The spike's Python hook took about 65 ms a call (5 runs, 0.324 s in all).

Verdict: a PreToolUse hook that stays silent, or returns updatedInput, costs 0 model tokens. For Agent, the rewrite changes the child's context by design.

## Summary

1. An Agent `updatedInput` rewrite to the worker is honoured (q1a; control q1b), with no permission decision too (q1-rewrite-nodecision).
2. It fires for a subagent's own Agent call; the grandchild is a worker (q2a, spawnDepth 2).
3. A plugin's agent is listed as `<plugin>:worker`; a bare `worker` is "not found" (q3c). Its `disallowedTools` work (q3b).
4. Workflow is present in `-p`; its hook sees `tool_input.script` and can deny with a reason (q4a); a typed `agentType` runs (q4c); hooks fire inside workflow agents (q4c).
5. A silent PreToolUse hook, or one that returns updatedInput, costs 0 tokens (q5).

## Traps

- updatedInput replaces the whole input: copy every field.
- A plugin agent's name is prefixed with the plugin's name.
- `agent()` has a prompt-only form, so a check must parse calls, not look for `agent({`.
- A Workflow call through `scriptPath`, `name` or `resumeFromRunId` carries no script in `tool_input`.
- Returning `allow` skips the "Review dynamic workflow" prompt and other permission checks: send updatedInput with no decision, and never `allow` a Workflow.
- The tool is `Agent` in tool_use and in the hook's stdin, but `Task` in init's tool list: match both.
- The real plugin runs its hook through `git -c alias.ce-run=!sh ce-run <launcher> ...`, so stdin must pass through and stdout must carry only the JSON (CE-261's tests run the manifest's own command line with the event on stdin).

## Build checks (CE-261 build, 2026-11-26)

- **L1: a type whose `disallowedTools` names tools that do not exist starts normally.** In a fresh `git init`ed directory, `.claude/agents/w.md` held the worker's text with `name: w`. With every `CLAUDE*` env var unset: `claude -p "Call the Agent tool once with subagent_type w and prompt 'Reply OK.', then reply with its answer." --model haiku --max-turns 3 --strict-mcp-config --mcp-config '{"mcpServers":{}}' --permission-prompts none`. That session had no MCP server and no bridge tools. init listed `w`; the child's meta was `{"agentType":"w","spawnDepth":1,"requestShape":"foreground","finished":true}`; it answered OK, and the run ended `success` in 2 turns. PASS: naming the bridge's tools is harmless where there is no bridge.
- **The launcher's wall time.** One Agent event through the plugin's real path (`git -c alias.ce-run=!sh ce-run plugin/scripts/ce-engine <root> pre-tool-use`, then sh, then the engine's `python -m context_engine.hook`, the env interpreter named by `.context-engine/engine-python`) took a median of 117 ms (min 110, max 150) over 10 runs after one warm-up. That is the real per-call cost, beside the spike's bare 65 ms.

## L2: the live Remote Control trial (2026-11-27a)

- **`--plugin-dir` does not reach Remote Control sessions.** `claude rc` runs each session as its own
  `claude --print --sdk-url ...` worker and does not pass the flag on: with `claude --plugin-dir <repo>/plugin rc`,
  a `general-purpose` probe and its child both ran `general-purpose`, with all 34 `mcp__claude-code-remote__*` tools
  (first calls 83,098 and 82,873). The plugin has to be installed through settings or the CLI; this trial used local
  scope (`claude plugin marketplace add <repo> --scope local`, `claude plugin install context-engine@context-engine
  --scope local`, read from the working tree's `plugin/`), then restarted `claude rc` with no flag.
- **Results, first-call tokens measured 2026-11-27 in the bridge session:**

| Probe | agentType (meta.json) | depth | remote tools | first call |
|---|---|---|---|---|
| Agent, `subagent_type: general-purpose` | `context-engine:worker` | 1 | 0, no Artifact/SendUserFile | 44,051 |
| its own Agent call, `general-purpose` | `context-engine:worker` | 2 | 0 | 43,874 |
| Workflow `agent()` with no `agentType` | refused by the hook, with the remedy, before any agent started | - | - | - |
| Workflow `agent()`, `agentType: 'context-engine:worker'` | `context-engine:worker` | 1 | 0 | 42,478 |

- Against 83k without the plugin, this is a saving of about 39k tokens (47%) on every subagent's first call, at every
  depth. That's about 4k more than CE-259's 39.5-41.0k. The likely cause is that while the plugin is installed beside this
  repo's local registrations, the engine's MCP server is registered twice (`mcp__context-engine__*` and
  `mcp__plugin_context-engine_engine__*`, a second deferred name for each engine tool; not measured apart). The orient hook also runs twice at the top level.
  The kit README's install steps (`init --skip-settings`, `claude mcp remove --scope local context-engine`) remove both.
- The refusal's text, verbatim: "context-engine: the agent() call on line 7 of this workflow names no agentType, so its
  agent would start with every tool of the top-level session, the Remote Control bridge's among them. Name a type in
  each call's options, agent(prompt, { agentType: 'context-engine:worker' }) (or another type, such as 'Explore'), and
  run the workflow again."

Verdict: PASS. The plugin's hook starts every default subagent as `context-engine:worker` at depths 1 and 2 in a real
Remote Control session, and refuses an untyped workflow `agent()`.
