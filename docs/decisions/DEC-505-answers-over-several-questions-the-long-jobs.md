---
type: Decision
id: DEC-505
title: Answers over several questions, the long-jobs and rollback texts, and the third wave's leftovers
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-209, CE-376, CE-220, CE-291]
refs: [DEC-499, DEC-501, DEC-409]
decided: 2026-12-25
session: 2026-12-25a
body_sha: sha256:b54fd99dabbcebf8bcd0a56a2cf70dfeb68e6c1fd6f70b639a2579031fcbac0e
---

**Decision:** the calls of CE-209, CE-376, CE-220 and CE-291.

- `ask answer` takes several ids as one comma list with one `--title` each, all or nothing; a batch takes no grant, delegated ruling or agent-decided question. An accepted Recommendation is copied under its own heading, outside the owner's quote.
- The test-interpreter check covers only the commands a run uses and refuses a named program that is not there; this narrows CE-316. Whether the file is gitignored stays unchecked.
- The close's banner refusals join the one numbered list; `task set` title and brief and the `task reopen` message are read for scratch citations, which changes DEC-501; pause texts stay unread.
- A rollback's plan lives in `.scratch/rollback-<key>/plan.md` and the baton names the directory. An uncommitted edit is undone only where the session's own transcript shows it is its own.
