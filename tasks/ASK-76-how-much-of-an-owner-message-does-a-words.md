---
type: Question
id: ASK-76
title: How much of an owner message does a words record keep, in a public repo?
pri: NEXT
state: closed
deps: []
source: session 2026-12-22b
created: 2026-12-22
moved: 2026-12-22b
updated: 2026-12-22d
last_asked: 2026-12-22d
status: deprecated
closed: 2026-12-22d
answered: {on: 2026-12-22, session: 2026-12-22d, decision: DEC-465}
---

**Question:** How much of an owner message does a words record keep?

**Context:** DEC-462 makes owner words their own hashed, append-only record. This repo is public and its records are also published as a site, so what is recorded stays public in git history. Existing stories are already public, so migrating them exposes nothing new; this is about new messages.

**Why owner-only:** publishing the owner's words cannot be undone (P8).

**Options:**

- A. The whole message, cutting only secrets, personal details and other people's names, each cut marked `[...]`. Text pasted from elsewhere is kept apart and labelled.
- B. Only the passages that carry intent, with every cut marked. Less becomes public, but the agent decides what mattered.

**Recommendation:** A, because choosing which passages matter is already interpretation, which is what the split is meant to remove. The planner picked B; the second opinion picked A.

**Blocks:** the build of the words kind

## Log

- 2026-12-22d (claude-code/opus-5.6): answered by the owner: DEC-465
