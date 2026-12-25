---
type: Task
id: CE-370
title: 'A record may not cite a scratch file as its evidence: caught as it is written'
brief: P10 is unenforced; other machines cannot open .scratch/
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

A record that others are meant to read cites a file under `.scratch/`, which is gitignored: it exists on one machine only, and a cloud session or another clone cannot open it. SAID-41; P10 (evidence goes into a tracked file the same hour) already says so, but no check holds it. Met 2026-12-24: open tasks CE-343, CE-308, CE-193, CE-303, CE-249, CE-220 and CE-235 cite such files, and a session on the owner's PC had to be started to fetch them.

Sketch (the agent's, PROVISIONAL): the operations that write a record (`task new`, `task comment`, `record new`, a close) refuse or warn on a citation of a `.scratch/` path and name the remedy: move the file to `docs/evidence/`, cut for a public repo, and cite that. Lint covers open items only, so the roughly 90 old, mostly closed records are left alone.

Done when a new citation of a scratch file is caught as it is written, seen red, the by-hand page says the same, and no open item cites a scratch file.

## Traps

- Naming the directory is legitimate (rules, sweeps, "delete .scratch/x"); a citation as evidence is not. Measure on this repo's records before choosing a refusal over a warning.
- The repo is public: moving a file means reading it whole first and cutting private details.
- Subagent reports in a session's own scratch folder outside the repo are the same trap under another path.

## Read first

- FRAMEWORK P10, `src/context_engine/guards.py::log_id_problems` (the same shape: a check on text as it is written), procedures § Pause step 1

## Log

- 2026-12-24b (claude-code/opus-5.6): Rescued 2026-12-24: the notes for CE-343, CE-308, CE-193, CE-303 and CE-249. Still only on the owner's PC: CE-220 (.scratch/adhoc-feedback-2026-11-10/audit.md), CE-235 (.scratch/ce-235/agent.md), CE-249's two verify.md files
- 2026-12-24b (claude-code/sonnet-5.6): Built (fb0bf6d9, 724da530; DEC-501) and the records half done: body citations in CE-249 and CE-303 repointed; CE-220, CE-235 and CE-249 say their remaining files are only on the owner's PC; other Log citations carry a comment naming the tracked copy. Stays open: CE-343's body still names its scratch path (not edited while CE-343 is being fixed; its comment names the tracked copy).
- 2026-12-24b (claude-code/sonnet-5.6): Left unchecked in the refusal: a path followed by a dash or wrapped in underscores; a dotted scratch directory is refused though it names no file; pause open's in-flight and resume step, session pause rows and deferred, task set title and brief, and the task reopen message are not read. For the close: a scratch path with no extension, or in another temporary folder, passes (residual).
- 2026-12-24b (claude-code/sonnet-5.6): The owner said on 2026-12-25 to leave the desktop session and its four scratch files where they are for now.
- 2026-12-24b (claude-code/sonnet-5.6): closed: a scratch-file citation is refused as it is written, and every open citation points to a tracked copy or says the file is only on the owner's PC (fb0bf6d9, 724da530, DEC-501)
  residual risk: INV-304
