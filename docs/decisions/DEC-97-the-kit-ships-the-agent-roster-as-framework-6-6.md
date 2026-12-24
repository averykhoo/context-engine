---
type: Decision
id: DEC-97
title: The kit ships the agent roster as FRAMEWORK §6.6 text, not as .claude/agents/*.md named agents
actor: agent (claude-opus-5-5)
decision_status: ACCEPTED
decided: 2026-10-31
session: 2026-10-30a
body_sha: sha256:1c37289f989db0a1f2deb61d84e47011ada0affcc9e2e283eac84cef6d074c6f
refs: [ASK-58]
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-397
---

The agent's call on CE-39, made while building it in session 2026-10-30a: how the kit ships the agent roster.

Options:
(a) ship each subagent role as a named agent in the kit (`.claude/agents/*.md` with its prompt, tools and model);
(b) ship the roster as FRAMEWORK §6.6 text only, each role run on the harness's built-in agent types with its row's limits in the prompt, and a repo free to add named agents.

Chose (b): it is cheap to undo and harness-neutral. The coordinator is the main thread, and making it a named agent replaces Claude Code's default system prompt (docs/evidence/claude-code-hooks-2026-10-13.md). Model choice stays in each repo's contract, so the rows use tiers (least, reading, most), with `fable` only for the arbiter where the owner asked. A kit-shipped named-agent set (with the hk agent of CE-12) can be filed later.

Built in lane commit 7f298c7, on main as cdc7261 (review fixes in 9bcdfc3); pinned by AC-113 and tests/test_roster.py. Cheap to undo: file the named-agent set as a task.

## Amendments

- **2026-12-20a (claude-code/sonnet-5.5):** Overtaken in part (CE-280, an agent's note): the plugin now ships a named agent type, `context-engine:worker` (DEC-359 D7, a narrow exception); the rest of the roster stays FRAMEWORK §6.6 text. "A kit-shipped named-agent set can be filed later" is partly done by the plugin's agents (CE-261).

- **2026-12-20a (claude-code/sonnet-5.5):** An agent's note (correction to the note above): the plugin ships six agent types, not one: builder, lead, reader, verifier, watcher and worker (plugin/agents/, CE-264, DEC-362). The earlier note's "one named agent type" and its pointer to CE-261 are wrong. DEC-359 D7's "one named agent type" is overtaken by DEC-362 the same way.

- **2026-12-22d (claude-code/opus-5.6):** see DEC-475 (a call recorded as its own decision)
