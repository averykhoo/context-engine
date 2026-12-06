---
type: Decision
id: DEC-362
title: The plugin ships five role types with a tools allowlist beside the worker (CE-264's ship calls)
actor: agent (claude-opus-5-5)
decision_status: ACCEPTED
refs: [DEC-361, DEC-358, DEC-359, DEC-360, ASK-58]
tasks: [CE-264]
decided: 2026-11-27
session: 2026-11-27c
body_sha: sha256:8be5764d44e616e205c7e41bf1143d4123d0b6aade1ed57385c103a49a8946eb
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-397
---

**Call (CE-264, PROVISIONAL).** The plugin ships five role types, `plugin/agents/{reader,builder,verifier,watcher,lead}.md` (listed as `context-engine:<name>`), each with a `tools` allowlist of what its role's real work used in the trial (`docs/evidence/role-allowlists-trial-2026-11-27.md`), beside the worker. The calls below were the planner's (`.scratch/ce-264/ship-plan.md` § 8, P1-P13) and are the agent's, not the owner's. Derived from DEC-361; related DEC-358, DEC-359, DEC-360.

- **P1. The watcher's body is generic.** It ships to every adopter, so "as the global CLAUDE.md says" became "as the instructions in your context say", the token sourced per command and never printed; it persists to the file the task names (`.scratch/ci-watch/<sha>.md` by default), makes one bounded wait and confirms a finish twice, and saves a failed job's full log beside its verdict.
- **P2. The PowerShell-from-Bash clause and the quoting trap are in all five bodies**, the watcher's too: "inside those single quotes, `''` closes and reopens the quote: it escapes nothing." Worded "On Windows" for adopters on other systems.
- **P3. The lead falls back to a type's name without `context-engine:` when the type is not found** (by-hand copies, and this repo while the installed plugin's cache predates the ship); it checks each child's file, waits for every child and pushes nothing. The builder also pushes nothing.
- **P4. The worker's description names the role types** and calls the worker the fallback, because the parent model chooses a type from the descriptions. Its body and `disallowedTools` are unchanged.
- **P5. The Workflow hook's refusal names the worker and four role types, not the lead**, which needs the Agent tool a workflow agent never gets (`hook.py::ROLE_TYPES`).
- **P6. The models stay as tried:** reader `sonnet`, watcher `haiku`, the others inherit. A caller's model wins over a type's, so a most-tier planner or ranking agent on the reader type passes `model`.
- **P7. `tools` stays the comma-separated string the trial ran**, and the tests pin the exact list in order.
- **P8. Left unchanged:** `CLAUDE.md`, `plugin.json`, the marketplace descriptions and the roster table.
- **P9. AC-213's "only agent" assertion widens to the six agents**, its docstring's reason for the repo copy becomes the cached plugin (DEC-360 superseded DEC-359 D6's "does not enable"); the repo copies of all six stay, byte-equal.
- **P10. No `.gitattributes` eol rule for agent files:** both copies convert alike under any autocrlf.
- **P11. Sabotage touches only `plugin/` and `src/`**, never `.claude/agents/*`, which are live types here.
- **P12. Four new criteria plus AC-213 rewritten**: the frontmatter, the copies and leaks, the lead's child names, and the refusal's names. AC-214 gets new test values and no new text.
- **P13. The release note has no upgrade step:** the types come with the plugin, not the engine pin.

**Why.** Most of the tools a subagent starts with go unused by its role and each is paid for on every call (first-call tokens 22.8-27.2k against the default type's 42.9-44.1k, measured 2026-11-27).

Derived from: DEC-361
