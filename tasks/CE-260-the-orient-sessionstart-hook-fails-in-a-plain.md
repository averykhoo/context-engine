---
type: Task
id: CE-260
title: 'The orient SessionStart hook fails in a plain CLI launch: PowerShell needs the call operator'
pri: NEXT
state: closed
deps: []
goals: [G-4]
source: session 2026-11-26b
created: 2026-11-26
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

The SessionStart orient hook failed in every plain `claude -p` launch in CE-258: the CLI ran the hook in PowerShell, which cannot parse `"<python>" -m ...` without the call operator `&`. It succeeds in the bridge session. A failing hook is silent (contract § Session start), so a session started at the PC may run without orient.

## Traps

- Reproduce first in a plain CLI launch; the fix must work in both PowerShell and Git Bash (global CLAUDE.md § Two shells), and `context-engine init` writes this hook, so the fix is in the engine's template, with a test.

## Read first

- `docs/evidence/agent-startup-context-2026-11-26.md` (the hook finding)
- `.claude/settings.local.json`

## Log

- 2026-12-06b (claude-code/claude-opus-5-5): rerank: G-4, G-6: the orient hook fails silently in a plain CLI launch in every repo init writes it to
- 2026-12-10b (claude-code/claude-sonnet-5-5): escalated: planner->fable: plugin goes stale on Windows beside a legacy quoted shell-form hook (b, narrowed); init keeps legacy hook stale, no rewrite (a); reword AC-57/AC-145 via criterion set
- 2026-12-10b (claude-code/claude-sonnet-5-5): 443ef7e: init exec-form hook (bootstrap.py, tests/test_kit.py). Left uncommitted, not in this task's path list: plugin/scripts/ce-engine, tests/test_plugin.py, kit/README.md, REGISTER.md (INV-31), docs/criteria.md (AC-57/AC-145), docs/evidence/hook-shell-windows-2026-12-10.md. Task stays open until they land.
- 2026-12-10b (claude-code/opus-5.5): closed: 443ef7e init exec-form hook; 3db4e02 plugin judges exec-form hooks, legacy shell form stale on Windows (DEC-426); follow-up nit: bootstrap.py::_hook_state's not h.get('shell') condition has no test (verify-2)
  residual risk: none
