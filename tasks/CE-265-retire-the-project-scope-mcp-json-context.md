---
type: Task
id: CE-265
title: Retire the project-scope .mcp.json context-engine server now the plugin carries the MCP server
brief: 'housekeeper names mcp__context-engine__hk_*: move it to the plugin server first'
pri: LATER
state: closed
deps: []
goals: [G-1]
source: session 2026-11-27d
created: 2026-11-27
moved: 2026-11-30a
updated: 2026-11-30a
status: deprecated
closed: 2026-11-30a
---

Retire the project-scope .mcp.json context-engine server now the plugin carries the MCP server.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-11-27d (claude-code/claude-opus-5-5): 2026-11-27d: tracked .mcp.json (CE-3, e62410c) registers context-engine with command ${CE_PYTHON}. CE_PYTHON is unset under claude rc, so it fails to connect at every start (CONNECTION_CLOSED); the plugin's server (plugin:context-engine:engine) connects. CLAUDE.md says no second server beside the plugin. The housekeeper agent's tools name mcp__context-engine__hk_run and hk_comment, which are therefore unavailable: give it the plugin server's names (mcp__plugin_context-engine_engine__hk_*), then remove .mcp.json and whatever tests or docs pin it.
- 2026-11-30a (claude-code/claude-opus-5-5): closed: done in 4b11b1e: root .mcp.json and .claude/settings.json removed, housekeeper on the plugin server's hk_ tools; verifier PASS (sonnet, .scratch/verify-ce265-2026-11-30.md)
  residual risk: none
