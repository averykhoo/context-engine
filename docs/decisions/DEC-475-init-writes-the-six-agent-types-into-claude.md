---
type: Decision
id: DEC-475
title: init writes the six agent types into .claude/agents/; orient names a plugin enabled but not installed (reading of DEC-474)
actor: claude-code/opus-5.6
decision_status: ACCEPTED
refs: [DEC-474, DEC-97, CE-359]
decided: 2026-12-23
session: 2026-12-22d
body_sha: sha256:d24a02610be48e22728c3c3a2d83ef369382cfa86f6ca93d80a6281e4418c03f
accepted_by: claude-code/opus-5.6
covered_by: DEC-478
---

The agent's reading of DEC-474 (the owner: the watcher type "should be auto setup on init"), and how CE-359 carries it out. Cheap to undo.

- `init` writes the agent types into the repo's `.claude/agents/`, so a repo has them without the plugin. This overrules DEC-97's option (b) for repos `init` sets up; the roster text in FRAMEWORK §6.6 stays.
- All six types the plugin ships, not only the watcher: the contract starts every subagent as a type, and without the plugin none exists. The owner named only the watcher; the other five are the agent's addition.
- `init` never overwrites an agent file the repo already has, as with everything else it writes.
- `init` does not run `claude plugin install`: that changes the user's Claude Code setup outside the repo, so it stays a step for the owner.
- `orient` says so when the settings enable the plugin and it is not installed on this machine, and names the command (from the adopting repo's feedback the owner accepted in DEC-474).
