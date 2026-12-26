---
type: Decision
id: DEC-510
title: Only the reader type starts without CLAUDE.md and the contract (reading of SAID-50)
actor: claude-code/opus-5.6
date: '2026-12-26'
words: '[SAID-50]'
decided: 2026-12-26
session: 2026-12-26b
decision_status: PROVISIONAL
body_sha: sha256:7ade3939d466a9b4d77c20397ea3907baf95a77fd29781e82150d92abf68323f
---

SAID-50: the reader is a job scope that does not need the whole framework. Chosen: `omitClaudeMd: true` on the reader type alone; its prompt keeps the few rules that bind any reader and sends a plan, a ranking or a rules audit to read CLAUDE.md and the contract. The other role types keep both files. Rejected for now: the watcher (its prompt reads CI "as the instructions in your context say"), and a separate planner type.
