---
type: Task
id: CE-388
title: 'Batch leftovers: a slow workflow hook on unclosed calls, a crash on nested settings, and three untested rules'
brief: Small; none loses work
pri: NEXT
state: closed
deps: []
goals: [G-6]
source: session 2026-12-25b
created: 2026-12-26
moved: 2026-12-27d
updated: 2026-12-27d
status: deprecated
closed: 2026-12-27d
---

Small gaps two verifiers left on 2026-12-26; none loses work, all are older than that batch.

- `hook.py::untyped_agent_calls` is quadratic on thousands of unclosed `agent(`: past the hook's 30 s limit the workflow would start unchecked.
- `init --merge-settings` on a very deeply nested settings file raises RecursionError from `bootstrap.py::merged_settings` instead of refusing; nothing is written.
- No test goes red when these are broken: the two newline rules of `hook.py::_regex_ends`; the whose-commit check of `working.py::_session_scope_files`; `not _in_progress` in `commit.py::_commit_partial`.

Done when: each is fixed or has a test seen red.

## Traps

- Check each against the code first: later commits may have closed it.

## Read first

- DEC-508, DEC-509

## Log

- 2026-12-27a (claude-code/opus-5.6): rerank: to NEXT 5 (G-2): checked 2026-12-27: the slow hook and the settings crash reproduce, and breaking each of the three untested rules left the related tests green.
- 2026-12-27d (claude-code/opus-5.6): closed: both faults fixed, three rules tested; orient survives a deeply nested settings file too
  residual risk: none
