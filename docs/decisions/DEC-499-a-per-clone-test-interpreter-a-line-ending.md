---
type: Decision
id: DEC-499
title: A per-clone test interpreter, a line-ending warning and the .gitkeep sweep
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-316, CE-318, CE-357]
refs: [DEC-94, DEC-270]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:d46e75c73f392857e7f253afffcb63714fb7ce5d28290c6c07148915d943aace
---

**Decision:** the small clone-and-housekeeping calls of CE-316, CE-318 and CE-357.

- The per-clone test interpreter is named in an untracked file, `.context-engine/test-python`, used as `{test-python}` in a gate command; not an environment variable. A clone without it is refused, with no fallback.
- The line-ending warning is in orient, only where a gate is set; it is not a lint and nothing writes the attribute.
- A templated directory's `.gitkeep` is removed at close only, once the directory holds another committed file; an untracked or non-empty one is left alone.
