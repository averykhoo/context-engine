---
type: Task
id: CE-280
title: "Plugin first: replace orient's MCP reminder and init's claude mcp add step with 'the plugin is recommended, the CLI the fallback'"
pri: NOW
state: closed
deps: []
goals: [G-4]
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-20a
updated: 2026-12-20a
status: deprecated
closed: 2026-12-20a
---

DEC-395, DEC-397: the plugin bundles the MCP server. Rework DEC-260 (a reminder with no opt-out), DEC-261 (init's next step) and their machinery DEC-258/259/263, which went back to PROVISIONAL for this. Also note overtaken parts on DEC-97 (the plugin now ships agent types) and DEC-359 D6 (overturned by DEC-360), and DEC-302's old tool names. Contract text waits for the version bump (DEC-394).

## Log

- 2026-12-11b (claude-code/sonnet-5.5): feedback 2026-12-11b (python-peass, bullets 4 and 7): README plugin install versus a directory marketplace; orient's 'MCP server not seen' remedy. 0.7 contract row 1.
- 2026-12-12c (claude-code/opus-5.5): python-peass feedback 2026-12-12: orient says 'MCP server not seen' while the plugin's server is connected; the check only counts an MCP tool having run in this clone, so CLI-only sessions keep getting it. Tell 'not registered' from 'registered, not called yet' (e.g. plugin enabled) and never suggest claude mcp add under the plugin. Owner saw it 2026-12-12c.
- 2026-12-18a (claude-code/sonnet-5.5): engine half landed in a7466e5 (orient part now 'MCP server not seen: the plugin is recommended', init's next step names the plugin install, CLI-works-without; runbook/kit README heading follows). Remains: contract text and kit README § 1 prose (0.7 integration, DEC-394); DEC-258..263 / DEC-97 / DEC-359 D6 / DEC-302 overtaken-notes; 'plugin enabled but not called' is not told apart from 'not registered' (wording says both read the same). Left open.
- 2026-12-20a (claude-code/sonnet-5.5): 2026-12-20a (claude-code/sonnet-5.5): done in f7a761e: orient tells 'plugin enabled, not called yet' from 'not registered' (working.py::Engine.plugin_enabled reads enabledPlugins from repo .claude/settings.local.json, settings.json, then the user's settings.json honouring CLAUDE_CONFIG_DIR; first file naming context-engine decides; local files only, so a plugin enabled but whose server fails to start still reads as enabled: detection cannot see a failing server). Enabled form names no install command and never claude mcp add. Runbook (kit + copy) updated. Overtaken-notes added as agent amendments (not owner voice) on DEC-258, 259, 260, 261, 263, 97, 359 (D6, overturned by DEC-360), 302 (old tool names; housekeeper.md already has the plugin names); no new decision needed, nothing superseded. Contract text and kit README § 1 prose handed to CE-330 (comment there). Gate: --tests (changed tests + test_mcp.py) and --readers green; whole gate not run.
- 2026-12-20a (claude-code/sonnet-5.5): closed: orient tells plugin-enabled from unregistered; overtaken-notes on DEC-258..263, 97, 359 D6, 302; contract text handed to CE-330. Verified PASS (opus), one DEC-97 correction applied.
  residual risk: INV-282
