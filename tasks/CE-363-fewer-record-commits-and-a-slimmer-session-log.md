---
type: Task
id: CE-363
title: 'Fewer record commits and a slimmer session log: batch them, and let plugin hooks do the routine steps'
brief: Owner said yes (DEC-481); planned with CE-343 and CE-351
pri: NOW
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

The owner asked whether the session open and close logs are worth their commits (SAID-39). Measured in session 2026-12-24b, over the 350 commits since 2026-12-10: 128 are `engine:` commits (about 70 of them a decision written or amended, 34 a session close), 63 are task closes. Opens make no commit of their own.

Put to the owner, not yet answered:

- commit records together at the end of a turn or with the next work commit, not one by one (changes DEC-36's milestones; they exist because a dead session once left owner words uncommitted for two days);
- fold the session close into the last task's commit where possible;
- cut the ledger entry to the digest, what is owed and the link to the session before; derive the rest from git and the op log;
- commit subjects that say what changed (CE-351);
- plugin hooks do the session start and the end-of-turn commit.

The state itself stays in git: a fresh cloud container gets nothing else.

Done when the owner has chosen, and the choice is built or this is dropped.

## Log

- 2026-12-24b (claude-code/opus-5.6): Owner said okay, 2026-12-24 (DEC-481), to going ahead with committing records together at the end of a turn or with the next work commit. Starts after CE-355 and CE-364, which change the same file. CE-351's titles go with it.
- 2026-12-24b (claude-code/sonnet-5.6): closed: record commits are batched, narrowed and titled, and the plugin's hook commits waiting words at a turn's end (cda4d290 to a7336284, DEC-502)
  residual risk: INV-300, INV-301, INV-302, INV-303
