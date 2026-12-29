---
type: Task
id: CE-401
title: Give the kit's starter charter the milestone and rerank line the board re-rank needs
brief: an adopting repo has nowhere to write its next milestone until someone adds the section by hand
pri: NEXT
state: closed
deps: []
goals: [G-1]
source: session 2026-12-28a
created: 2026-12-29
moved: 2026-12-29a
updated: 2026-12-29a
labels: [bug]
status: deprecated
closed: 2026-12-29a
---

The kit's starter charter (`src/context_engine/kit/docs/charter.md`) has no `Next milestone` section and no `Last rerank:` line, though FRAMEWORK §3.1 lists both and the rerank (§6.14) ranks against the one and writes the other. A repo that adopts the kit meets this at its first rerank.

Also from the same check: `record new words` takes a quote (`--msg <id>#<n>`), though a words record is one whole message (§3.2); refuse it there, or say in §3.2 why it is allowed.

Done when: a freshly bootstrapped repo can run the rerank with no hand-made section, and lint holds the skeleton to it, seen red.

## Log

- 2026-12-29a (claude-code/opus-5.6): closed: The kit charter has Next milestone and Last rerank; a test holds the kit's skeleton to it, not a lint rule, which would turn every existing repo's charter red. A words record refuses a quote
  residual risk: none
