---
type: Question
id: ASK-61
title: Should gate_run expose detach over MCP, before the MCP-spawned-child case is measured?
pri: LATER
state: closed
deps: []
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-06c
updated: 2026-12-06d
last_asked: 2026-12-06d
blocks: [CE-279]
status: deprecated
closed: 2026-12-06d
answered: {on: 2026-12-06, session: 2026-12-06d, decision: DEC-404}
---

## Context
CE-279 built `gate run --detach` and `gate wait` for the CLI only. FRAMEWORK §8.0.2 lists the gate ops as MCP tools too. A detached child started from an MCP server process is a case the spike (spike/ce-279-detach/FINDINGS.md) did not run: a builder has no MCP tool, so whether such a child outlives the server's tool call, and the server's own exit, is unmeasured.

## Options
- **CLI only (now).** `gate_run` over MCP refuses `detach`; agents with only MCP tools start the run through the harness's background run of `gate wait`. Nothing unmeasured ships.
- **Expose `detach` over MCP after a spike.** Run the spike from an MCP-started server first, then add the argument.
- **Expose it untested.** Cheapest, but a child that dies with the server reads ABANDONED and is rerun: safe, never a false green, yet confusing.

## Recommendation
CLI only now, and a spike from the MCP server (a coordinator with the plugin runs it) before exposing `detach`, since a wrong guess costs only a rerun but the spike costs minutes.

## Log

- 2026-12-06d (claude-code/claude-opus-5-5): answered by the owner: DEC-404
