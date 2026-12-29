---
type: Task
id: CE-400
title: Suggest a branch named after the task at session start, and say when the current one is old
brief: orient warns on a merged or another task's branch and gives the new name; it never switches or deletes
pri: NEXT
state: closed
deps: []
goals: [G-1]
source: session 2026-12-28a
created: 2026-12-29
moved: 2026-12-29a
updated: 2026-12-29a
status: deprecated
closed: 2026-12-29a
---

The owner (DEC-518) asked whether the engine can automate the branch rule when an agent starts a task, or at least tell agents at session start.

Shape to plan from: `orient` and `session start` read the current branch and say one line, only when there is something to say:

- a branch already merged into the main branch, or whose id names a closed or another task than the one being worked: start a new one, with the command and a suggested name from the task's id and title;
- merged branches still there: which ones can be deleted.

It suggests and never switches or deletes: sessions may share a working tree, a switch moves every session in it, and a cloud session's branch name is assigned to it. No network call: remote branches as of the last fetch.

Done when: each line is shown in its case and not otherwise, seen red; quiet on the main branch, on a name the harness assigned and in a repo with no commits; the by-hand step is in the runbook.

## Log

- 2026-12-29a (claude-code/opus-5.6): closed: Orient and session tasks say when the current branch's task is closed, is another task's, or is behind main, with the command; orient lists merged branches to delete. session start prints nothing: no task is named yet (DEC-521)
  residual risk: none
