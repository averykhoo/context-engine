---
type: Task
id: CE-387
title: The cloud environment runs the engine in any repo, and offers set-up where a repo has none
brief: "PROVISIONAL: the question is asked only in cloud sessions, once, at a session's start"
pri: LATER
state: closed
deps: []
goals: [G-1]
source: session 2026-12-25b
created: 2026-12-25
moved: 2026-12-25b
updated: 2026-12-25b
status: deprecated
closed: 2026-12-25b
---

The owner's words: SAID-47.

Done when:

- the environment's setup script finds every checkout with a context.toml, installs the engine at that repo's own pin (this repo: from its clone), and a failure in one never stops the session;
- in a repo without context.toml the plugin tells the agent, once at the session's start, to ask the owner whether to set it up; a yes goes to the bootstrap or adopt skill, a no means the engine is not used or raised again in that session;
- the script was run in a clean folder against copies of the owner's two cloud repos, and seen in a real new session.

## Traps

- A PC with the plugin at user scope must not be asked in every folder.
- A resume, /clear or compaction must not ask again.
- Never write into a repo the owner said no to.

## Read first

- plugin/scripts/ce-engine; tools/cloud_setup.sh; kit README § Cloud sessions; tests/test_plugin.py

## Log

- 2026-12-25b (claude-code/opus-5.6): compared with CE-356 (--not-dup): not a duplicate
- 2026-12-25b (claude-code/opus-5.6): built and independently verified (3 rounds: FAIL, PASS, PASS on the last delta): plugin/scripts/cloud-setup, run by the environment and by ce-engine in cloud sessions; 48 sabotages red; open calls in DEC-507. Left: main, the environment's setup script, and a real new cloud session
- 2026-12-25b (claude-code/opus-5.6): CI green on 2e2e4b6b (run 51822417773), after a red run on a4340693: Ubuntu 26.04's timeout killed only its child. The owner approved the environment's new setup script on its card and it is saved. Left: main, then a real new cloud session
- 2026-12-25b (claude-code/opus-5.6): 2e2e4b6b is on main, on the owner's yes. Left: a real new cloud session, which the owner is starting on the Zanzibar repo
- 2026-12-25b (claude-code/opus-5.6): closed: seen working in two real new cloud sessions on two other repos: engine at each repo's pin, plugin and its agent types loaded
  residual risk: none
