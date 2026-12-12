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
updated: 2026-12-12c
---

DEC-395, DEC-397: the plugin bundles the MCP server. Rework DEC-260 (a reminder with no opt-out), DEC-261 (init's next step) and their machinery DEC-258/259/263, which went back to PROVISIONAL for this. Also note overtaken parts on DEC-97 (the plugin now ships agent types) and DEC-359 D6 (overturned by DEC-360), and DEC-302's old tool names. Contract text waits for the version bump (DEC-394).

## Log

- 2026-12-11b (claude-code/sonnet-5.5): feedback 2026-12-11b (python-peass, bullets 4 and 7): README plugin install versus a directory marketplace; orient's 'MCP server not seen' remedy. 0.7 contract row 1.
- 2026-12-12c (claude-code/opus-5.5): python-peass feedback 2026-12-12: orient says 'MCP server not seen' while the plugin's server is connected; the check only counts an MCP tool having run in this clone, so CLI-only sessions keep getting it. Tell 'not registered' from 'registered, not called yet' (e.g. plugin enabled) and never suggest claude mcp add under the plugin. Owner saw it 2026-12-12c.
