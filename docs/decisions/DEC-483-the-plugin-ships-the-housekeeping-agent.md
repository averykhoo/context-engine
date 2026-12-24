---
type: Decision
id: DEC-483
title: The plugin ships the housekeeping agent
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-281]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:9f32c0e4b24783716e6e8332f168d37a4946173da379e37444fef84441384baf
supersedes: [DEC-306]
---

**Decision:** the housekeeping agent is shipped by the plugin, as `context-engine:housekeeper` (plugin/agents/housekeeper.md), with only the hk_run and hk_comment tools; this repo's .claude/agents/ copy keeps its bytes. It replaces DEC-306.

**Why:** DEC-306 kept it repo-only because the kit shipped no named agents; the plugin now ships them (DEC-397).

- The kit ships no copy, so `init` writes the worker and the five role types and the housekeeper comes with the plugin only.
- No live run of the type has been made yet: it needs an updated plugin and a restart.
