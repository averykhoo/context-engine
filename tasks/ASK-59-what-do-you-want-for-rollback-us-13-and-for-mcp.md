---
type: Question
id: ASK-59
title: 'What do you want for rollback (US-13) and for MCP registration: required or optional? (3 provisional decisions, needs context)'
pri: LATER
state: closed
deps: []
source: session 2026-12-06b
created: 2026-12-06
moved: 2026-12-06b
updated: 2026-12-06g
last_asked: 2026-12-06g
status: deprecated
closed: 2026-12-06g
answered: {on: 2026-12-06, session: 2026-12-06g, decision: DEC-407}
---

**Context:** DEC-262 rests on DEC-155 calling MCP registration a required setup step, while the contract and FRAMEWORK section 11.1 keep the server optional; the records do not say which holds. DEC-322 and DEC-323 decide what rollback undoes and how it fits git, and US-13 says neither. Ids: DEC-262, DEC-322, DEC-323. They stay PROVISIONAL.

**Recommendation:** none (needs context): US-13's text on what rollback must undo and its fit with git, and one line saying whether MCP registration is required or optional.

## Log

- 2026-12-06c (claude-code/claude-opus-5-5): MCP half answered by DEC-395: the plugin (which bundles the MCP server) is strongly recommended, the CLI the fallback; the contract's 'To register it' paragraph goes at the next contract bump (DEC-394). Still open: rollback (DEC-322, DEC-323, US-13)
- 2026-12-06g (claude-code/claude-opus-5-5): answered by the owner: DEC-407
