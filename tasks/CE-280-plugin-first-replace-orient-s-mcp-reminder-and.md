---
type: Task
id: CE-280
title: "Plugin first: replace orient's MCP reminder and init's claude mcp add step with 'the plugin is recommended, the CLI the fallback'"
pri: LATER
state: open
deps: []
goals: [G-4]
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-06c
updated: 2026-12-11b
---

DEC-395, DEC-397: the plugin bundles the MCP server. Rework DEC-260 (a reminder with no opt-out), DEC-261 (init's next step) and their machinery DEC-258/259/263, which went back to PROVISIONAL for this. Also note overtaken parts on DEC-97 (the plugin now ships agent types) and DEC-359 D6 (overturned by DEC-360), and DEC-302's old tool names. Contract text waits for the version bump (DEC-394).

## Log

- 2026-12-11b (claude-code/sonnet-5.5): feedback 2026-12-11b (python-peass, bullets 4 and 7): README plugin install versus a directory marketplace; orient's 'MCP server not seen' remedy. 0.7 contract row 1.
