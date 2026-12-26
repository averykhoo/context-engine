---
type: Task
id: CE-378
title: CI runs claude plugin validate on the plugin at a pinned CLI version
brief: First confirm the command runs in CI without a login
pri: LATER
state: closed
deps: []
goals: [G-4]
source: session 2026-12-25a
created: 2026-12-25
moved: 2026-12-25b
updated: 2026-12-25b
status: deprecated
closed: 2026-12-25b
---

Our plugin tests check names and frontmatter, not whether Claude Code accepts the manifest. Spotify's portal-ai-plugins runs `claude plugin validate --strict` at a pinned CLI version in CI.

Done when: the gate workflow runs it on our plugin, and a deliberately broken manifest turns it red.

## Traps

- A new CLI version can turn the check red with no change here: pin it.

## Read first

- `.github/workflows/gate.yml`; `tests/test_plugin.py`

## Log

- 2026-12-25b (claude-code/opus-5.6): closed: the gate runs claude plugin validate --strict at a pinned version; its first run on GitHub is green (run 51933733836)
  residual risk: none
