---
type: Task
id: CE-410
title: Recommend in the kit that every repo's gate scope leaves records and prose out
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-31c
created: 2026-12-31
moved: 2026-12-31c
updated: 2026-12-31c
---

Say plainly in the kit that every repo's required gate scope leaves records and prose out, so a docs edit, a task or a close needs `context-engine lint` alone, never the repo's own typecheck, linter or tests (owner, 2026-12-31).

The scoped gate already allows it and the template carries the scope commented out, but nothing said a scope covering every file was the wrong choice. The texts: the template's `[gate]` comments, the kit README (the upgrade step "Whatever the pin" and § 5), the gate runbook, FRAMEWORK §8.5 G-V1, the release notes.

## Traps

An exclusion fails open: prose a test reads goes in `readers`, and prose the gate's own command reads stays in the scope.

## Read first

## Log
