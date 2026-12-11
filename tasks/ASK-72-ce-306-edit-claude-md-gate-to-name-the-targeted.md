---
type: Question
id: ASK-72
title: 'CE-306: edit CLAUDE.md § Gate to name the targeted commit route (--tests)?'
brief: Owner-only CLAUDE.md edit; engine side of CE-306 lands without it
pri: NEXT
state: closed
deps: []
source: session 2026-12-10b
created: 2026-12-10
moved: 2026-12-10b
updated: 2026-12-11a
last_asked: 2026-12-11a
status: deprecated
closed: 2026-12-11a
answered: {on: 2026-12-11, session: 2026-12-11a, decision: DEC-430}
---

**Context:** CE-306 carries out DEC-428 and its amendment ("I agree with the existence of a commit gate but 1 hour is a bit much"): `context-engine gate run --tests <ids>` records a targeted run (the changed code's tests plus the readers, minutes; 135-251 s measured for readers runs, against 931-6620 s for the whole gate, 2026-12-10), and `commit` accepts it for a code path. The engine, tests and runbooks land without CLAUDE.md, and `--require code` keeps meaning the whole gate, so the current CLAUDE.md § Gate stays true as written; it just does not mention the new route, so a session reading only CLAUDE.md would still run the whole gate before every commit. Only the owner edits CLAUDE.md (ASK-71 precedent). The proposed change touches only the lines after the command line of § Gate's first paragraph; the first backticked span stays `<interpreter> -m pytest -q` because tests/test_ci.py::test_the_workflow_installs_dev_and_runs_exactly_the_gate reads it. Plan and rulings: `.scratch/board-2026-12-10b/later-ce306/plan.md`, `.scratch/board-2026-12-10b/later-ce306/rulings.md`. The diff, in full:

```diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ ## Gate @@
 `<interpreter> -m pytest -q` from the repo root; it runs `context-engine lint` on this repo's records too (AC-23). Run it
 as `context-engine gate run` (CE-78: `[gate]` in `context.toml`), which records the result against the `code` scope's
-content id. Before a commit touching `src/` or `tests/`, `context-engine gate status --require code` says if
-the whole gate is left; after a hand edit to a file the scope excludes, `--require code+readers` (`gate run --readers`).
-`context-engine commit` refuses a code path until `code` is green; `tests/conftest.py` fails other tests that read them.
+content id. **A task's commit runs its tests, not the hour** (DEC-428, CE-306): before a commit touching `src/` or
+`tests/`, `context-engine gate run --tests <the changed code's test files or node ids>` (those tests and the readers,
+minutes, recorded); `context-engine commit` refuses a code path until a whole run or such a `--tests` run is green on
+the `code` scope's current id and names each changed test file. After a hand edit to a file the scope excludes,
+`--require code+readers` (`gate run --readers`); `tests/conftest.py` fails other tests that read them. The whole gate
+(`gate run --detach`, `gate wait`) runs at a batch's end (the clean close), before every push, and whenever the change
+has outgrown its tests (a `conftest.py`, a shared helper, many modules); `gate status --require code` says if it is left.
 Every push runs the whole gate, and so does CI (`.github/workflows/gate.yml`, CE-10): a clean checkout, Python 3.12 (the
```

**Options:**
- **A. Apply the diff to CLAUDE.md § Gate.** CLAUDE.md then names the targeted commit route and keeps the whole gate for the batch end, every push and a change that outgrew its tests.
- **B. Leave CLAUDE.md as is.** Nothing breaks: the runbooks and gate.md carry the method and CLAUDE.md still describes the whole gate truthfully. The gap is only an omission.

**Recommendation:** A, because CLAUDE.md is the first file a session reads and your complaint was the hour: without the edit, sessions that read only CLAUDE.md keep running the whole gate before every commit. B costs only that habit. After applying, run `gate run --tests tests/test_ci.py` to confirm the workflow test still reads the first backticked span.

## Log

- 2026-12-11a (claude-code/opus-5.5): answered by the owner: DEC-430
