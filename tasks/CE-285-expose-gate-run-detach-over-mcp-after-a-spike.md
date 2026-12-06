---
type: Task
id: CE-285
title: Expose gate run --detach over MCP after a spike from a plugin session (DEC-404)
pri: LATER
state: open
deps: []
goals: [G-4]
source: session 2026-12-06d
created: 2026-12-06
moved: 2026-12-06d
updated: 2026-12-06d
---

DEC-404 (ASK-61): gate run --detach is CLI only. First run the spike case CE-279 could not: a detached child started from the MCP server's process, checked after the tool call and after the server exits (spike/ce-279-detach/FINDINGS.md). If it survives, add detach to gate_run over MCP and amend FRAMEWORK §8.0.2.
