---
type: Task
id: CE-351
title: Engine-written commit subjects say little in a commit or pipeline list
brief: 'Owner: suboptimal, look into it later; pushes end on the close commit, so its subject titles the pipeline'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-22
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

The owner, 2026-12-22, with a screenshot of a GitLab pipelines page in an adopting repo:

> i know this is the correct commit message for a session close but it's not super helpful when looking at the pipelines, no need to investigate immediately though, just note it as suboptimal and we'll look into it later

The page titles each pipeline with the pushed commit's subject. The close is committed last and then pushed, so the rows read `engine: session.close 2026-12-22c` and `engine: session.close 2026-12-22b`, which say nothing about what the push contains.

Not investigated yet, at the owner's request.

## Traps

## Read first

## Log

- 2026-12-22d (claude-code/opus-5.6): Owner, 2026-12-22, second screenshot ("more commit messages from this repo"): the commit list of the same adopting repo (task prefix DCI). 9 of its 11 commits that day start `engine:` and mostly list operations and ids, not what was asked, answered or changed: "engine: new ASK-5, ask.answer ASK-5, ask.answer 2026-12-22c (+1 more)", "engine: new ASK-3, new DEC-4, ask.answer ASK-3 (+1 more)", "engine: session.abandon 2026-12-22a, new BATON-2 (+1 more)". So the scope is every engine-written subject, not only the close. Also odd: "ask.answer 2026-12-22c" names a session where a question id would be expected. The two that lead with a task id and a description ("DCI-14: browser request check for T3 (AC-6) and pinned spec-entry count (AC-5)") read well.
- 2026-12-22d (claude-code/opus-5.6): Owner, 2026-12-22: "you can message the `xt-10e7c603f78f-cuddly-clock` agent later to see what that engine did to produce that message, might be a bug". First step when this is picked up: ask that session (ListAgents, then SendMessage) which engine version and which commands produced "ask.answer 2026-12-22c" and "ask.answer 2026-12-22b". If the session is gone, read that repo's op log for those commits instead. If it is a bug, file it as its own task.
- 2026-12-22d (claude-code/opus-5.6): DEC-468 (owner): the other repos are busy, so do not message xt-10e7c603f78f-cuddly-clock until the owner says they are free.
- 2026-12-22d (claude-code/opus-5.6): Owner, 2026-12-22: "Cuddly clock has been renamed to dsai containers". So the session to ask is the one now named that (was xt-10e7c603f78f-cuddly-clock); take the exact spelling from ListAgents. Still not before the owner says the other repos are free (DEC-468).
- 2026-12-22d (claude-code/opus-5.6): The session (now Dsai container) answered 2026-12-23: engine 0.6.0.dev0. 'engine: session.close <key>' carries only the key: suggests adding the first --rows item or summary. 'engine: new ASK-7, ask.answer ASK-7, ask.answer <key> (+1 more)' lists op names, not meaning: suggests the record's title. The odd 'ask.answer <key>' part was not explained.
- 2026-12-24b (claude-code/sonnet-5.6): The odd subject 'ask.answer <session key>' is no data bug: working.py::Engine._stub_granted logs the stub's granted line as op ask.answer with the session key as its id. Subjects now skip that line unless it is the only one, and the log line stays. The step of asking the other repo's session is dropped (DEC-468).
- 2026-12-24b (claude-code/sonnet-5.6): closed: an engine commit's subject says what changed (adfe3892, DEC-502)
  residual risk: none
