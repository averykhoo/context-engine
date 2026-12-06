---
type: Decision
id: DEC-176
title: A record that does not parse is a lint failure naming it, never a crash (CE-161)
actor: claude-code/claude-opus-5-5
decision_status: BUILT
decided: 2026-11-07
session: 2026-11-07d
body_sha: sha256:2f3e7672b546a027af6111b250f91477584c916622124b7d0561abfe66c87355
tasks: [CE-161]
accepted_by: claude-code/claude-opus-5-5
covered_by: gap
---

CE-161: a record that does not parse (not UTF-8, not valid YAML, no closing `---`) is a lint failure naming the file, never a crash, and stops only a commit that carries it.

How:
- `store.py::Store.lint` reports it as a `schema` failure, `does not parse: <why>`, at the record's path; `lint --working` runs that check too (`Store.lint(unreadable_only=True)`), since it would otherwise pass over the record in silence.
- `working.py::Engine.lint` runs every guard inside `store.py::Store.skipping_unreadable`, where `Store.heads` and `Store.records` pass over a record that does not parse instead of refusing. The schema failure is the one report of it.
- Outside lint, `Store.heads`, `Store.records` and `Store.get` refuse naming the file (`<path> does not parse: <why>`), so `task list`, `task show` and every other reader say which file to fix. They do not pass over it: a list that silently drops a record would mislead more than a refusal that names it.
- `Store.read` and `okf.read_head` turn bytes that are not UTF-8 into a Refusal (they let `UnicodeDecodeError` out before, which crashed lint), and `okf.read_head` no longer puts the absolute path in its message: the caller names the file.

So `working.py::Engine._lint_carried` sees the failure at the record's path and refuses a commit only when it carries that path, naming it; a commit of other paths goes in.

Alternatives not taken: making `Store.heads` always skip a broken record (silent everywhere outside lint); catching the exception around each guard in lint (a guard that raised would lose every other failure it would have found).

## Amendments

- **2026-11-07d (claude-code/claude-opus-5-5):** CE-161 fix round 1 (an independent verifier's FAIL): "does not parse" is the whole file's, as `store.py::Store.read` parses it, not only the frontmatter `Store.heads` reads. A board record whose head parsed but whose body is not UTF-8 was still yielded by `Store.heads` inside lint, and the guards that read a head's body raised: G-W4 on an open question (`working.py::Engine.lint_working`, unnamed) and G-W12/G-W13 on a reviewed item (`working.py::Engine.lint_review` through `Store.get`), so `Engine._lint_carried` refused every commit.

  Now, within `Store.skipping_unreadable`, `Store._each` also passes over a record whose whole file does not parse (`Store._whole_parses`, asked once per file and filled by `Store.lint` as it reads every record; reset when the outermost scope opens and closes). Outside lint, `Store.heads` still reads only the frontmatter (AC-13).

  Alternative not taken: catching the Refusal at each body read inside lint. It fixes the three reads found today but not the next guard that reads a head's body, and it leaves the record visible to the other guards, which the runbook's "every other guard passes over it" does not allow.
