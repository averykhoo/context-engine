---
type: Question
id: ASK-53
title: May the engine write the cross-repo owner-question index outside the repo, and in which repos?
brief: CE-28 is built with the key off by default; turning it on writes into the home directory
pri: LATER
state: closed
deps: []
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-05c
updated: 2026-12-05c
last_asked: 2026-12-05c
status: deprecated
closed: 2026-12-05c
answered: {on: 2026-12-05, session: 2026-12-05c, decision: DEC-385}
---

**Question:** May the engine write the cross-repo owner-question index outside the repo (`~/.claude/owner-questions.md` and `~/.claude/owner-questions.d/`) at every session start and close, and in which repos?

**Context:** CE-28 built FRAMEWORK §5.6's index. Each repo writes a JSON shard of its open owner questions and re-renders one markdown index; orient adds one line, "also N overdue questions in other repos", when another repo has an overdue one. The mechanism is behind `[working] question_index`, empty (off) by default, so the engine writes and reads nothing outside the repo unasked. Writing outside the repo is the owner's call (contract, Who decides), and the engine is an editable install, so a default-on key would start writing into the home directory from every adopting repo at its next session.

**Options:**

- A. Default off; each repo opts in with one `context.toml` line, this repo first: every outside write stays an explicit per-repo opt-in; the index lists only opted-in repos until each is edited.
- B. Default on at `~/.claude/owner-questions.md`, a repo opts out with `question_index = ""`: every adopting repo writes into the home directory at once, unreviewed.
- C. Leave the index unused and record §5.6's index as deliberately deferred (G-7 allows it): the cross-repo queue stays invisible.

**Recommendation:** A, with this repo's `context.toml` set to `~/.claude/owner-questions.md` on the owner's yes and each other repo's at its next upgrade, because it keeps every outside write an explicit opt-in and costs one config line per repo.

## Log

- 2026-12-05c (claude-code/claude-opus-5-5): answered by the owner: DEC-385
