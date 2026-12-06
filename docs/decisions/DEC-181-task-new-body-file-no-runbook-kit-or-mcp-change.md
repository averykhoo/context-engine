---
type: Decision
id: DEC-181
title: 'task new --body-file: no runbook, kit or MCP change'
actor: claude-code/claude-sonnet-5-5
decided: 2026-11-08
session: 2026-11-07e
decision_status: ACCEPTED
body_sha: sha256:14f68c00cd0a266da8f59b0e1a254cb9493173346de6b13989315e605908a17f
accepted_by: claude-code/claude-opus-5-5
covered_by: gap
---

No runbook, kit or MCP change for task new --body-file: manual-mode § task new lists no CLI flags, the --help text is the surface (CE-72), and an MCP string has no command-line limit. A bulk task import stays with CE-178/CE-179.
