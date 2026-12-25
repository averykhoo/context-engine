---
type: Decision
id: DEC-504
title: Lost or mixed commits are named or refused, and a task close can take its work
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-371, CE-372, CE-375, CE-377]
refs: [DEC-502]
decided: 2026-12-25
session: 2026-12-25a
body_sha: sha256:676e600d567489a507055623b54829c9fbebde67dd34a562493551f0fca5dec5
---

**Decision:** the calls of CE-371, CE-372, CE-375 and CE-377.

- A commit that put older versions back is detected afterwards from the state of the tree and named in orient, over HEAD's newest 200 first-parent commits; no lock and no stored mark.
- A cherry-pick or revert seen begun before an engine `git commit` is refused, and one it ended is warned of; nothing is restored.
- A commit of the whole lane may carry another session's cited record; a close or pause leaves out a cited file it cannot carry and says so. A hand removal or rename of a record is refused.
- `task close --paths` makes one commit titled `<id>: <message>` with `Closes:`, under every commit policy, with every check before any write; the two-step close stays the plain form, and two closes are never joined.
- Dropped: a cited record with broken YAML goes on holding back words and path commits, and the end-of-turn hook stays silent in a linked worktree with no engine.
