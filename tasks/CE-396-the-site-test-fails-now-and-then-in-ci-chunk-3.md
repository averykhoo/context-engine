---
type: Task
id: CE-396
title: The site test fails now and then in CI chunk 3 on a listing the scope guard blames on it
brief: A chance red blocks a push; the guard stays as strict
pri: LATER
state: closed
deps: []
goals: [G-7]
source: session 2026-12-28a
created: 2026-12-28
moved: 2026-12-28a
updated: 2026-12-28a
labels: [bug]
status: deprecated
closed: 2026-12-28a
---

tests/test_site.py::test_the_site_holds_every_record_and_every_link_resolves fails now and then inside CI chunk 3, though it passes alone: the scope guard (tests/conftest.py) says it listed `src/context_engine/`. Seen on unmodified dafa2cb5 on 2026-12-28.

Done when: the cause is shown, not guessed; the fix removes it; the guard still catches a real read, seen red.

## Traps

- Never skip or retry the test, nor list it as a reader to hide the red.

## Read first

- tests/conftest.py; tools/ci_chunks.py

## Log

- 2026-12-28a (claude-code/opus-5.6): closed: Fixed in 59851116: Python's import system listed the directory again after its mtime moved (chunk 3: a child server creating __pycache__), and the guard blamed the test importing next. Made to fail at will before the fix, never after; an independent verifier agreed. What moved the repo root's mtime in two test_kit reds is not known; the fix does not depend on it.
  residual risk: none
