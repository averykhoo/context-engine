---
type: Decision
id: DEC-359
title: The worker type starts every default subagent through a PreToolUse hook in the engine, not a rule (CE-261's design calls)
actor: claude-code/claude-opus-5-5
decided: 2026-11-27
session: 2026-11-26c
decision_status: ACCEPTED
body_sha: sha256:bbb6f99aff7088c5f2237b31b4f9cef09cf70c589bde97ea58b6fd09cf3efc00
refs: [ASK-57]
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-397
---

**Context:** the owner asked that the worker type ship with the engine and start every subagent at every depth, "by a rule or tool call ... whichever is easier or costs fewer tokens in the long run" (DEC-358). A spike (`docs/evidence/worker-hooks-spike-2026-11-26.md`) found that a PreToolUse hook can rewrite the Agent tool's `subagent_type`, fires for subagents' and workflow agents' own calls, sees a Workflow call's script, and costs the model no tokens. CE-261's planner made these calls (`.scratch/ce-261/plan.md` § 9); the session (2026-11-26c) adopts them as its own, PROVISIONAL until the owner reviews them. Related: DEC-358, DEC-97, DEC-306, DEC-310.

**Decision:**

- D0: a hook, not a rule. It costs no tokens and cannot be forgotten. A rule costs tokens in every agent's context and relies on the agent following it.
- D1: the hook's logic is engine code (`context_engine.hook`), reached through `plugin/scripts/ce-engine` like orient and the MCP server. So it runs the repo's pinned engine and is tested by pytest. A repo pinned before the hook gets neither the rewrite nor the refusal, silently, until it moves its pin.
- D2: the hooks act only where `context.toml` exists, as orient does.
- D3: the Agent rewrite matches `general-purpose`, `claude`, blank or absent exactly, after stripping whitespace and case-sensitive, and passes every other type through. It copies every input field, since `updatedInput` replaces the whole input, and sends no `permissionDecision`, since an `allow` would skip the session's permission checks.
- D4: the Workflow hook only ever denies. It masks comments and strings, then matches `agent(` calls and their parentheses. Its listed limits are accepted: regex literals, `${}` inside a template, an untyped call wrapping a typed one, options passed by a variable, and a local `function agent(`.
- D5: a Workflow call whose `scriptPath` is unreadable, or that carries only `name` or `resumeFromRunId`, passes silently.
- D6: this repo keeps `.claude/agents/worker.md`, byte-equal to `plugin/agents/worker.md` and held so by a test (AC-213 rewritten). This repo does not enable its own plugin.
- D7: the plugin ships one named agent type (`context-engine:worker`). This is a narrow exception to DEC-97 and DEC-306; the roster stays text.
- D8: the kit contract's line for a harness without the plugin waits for the next contract version bump (DEC-310), filed as CE-262. FRAMEWORK §6.6 and §11.2 and the kit README carry the rule now.

## Amendments

- **2026-12-20a (claude-code/sonnet-5.5):** Overtaken (CE-280, an agent's note): D6's "This repo does not enable its own plugin" was overturned by DEC-360 (the owner: enable it here and in every repo using the engine). This repo enables the plugin; `.claude/agents/worker.md` stays byte-equal to `plugin/agents/worker.md` as D6 says.
