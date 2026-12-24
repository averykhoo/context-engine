---
type: Task
id: CE-364
title: A partial engine commit can silently undo a commit another session lands at the same moment
brief: Lost work, silent; in the engine today. After CE-355, before CE-343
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

`commit.py::_commit_partial`, the path that commits only some of the op log's lines, builds a temporary index from HEAD and then commits on whatever HEAD is by then. A commit another process lands in between is silently reverted, and the reply says "committed". Found by CE-355's verifier and confirmed at d7f78d28 by its builder, with git alone and through the engine (session 2026-12-24b).

The engine lock does not help: a plain `git commit` does not take it. Sessions and lanes that share a working tree are the ones exposed.

Reproduction, with git alone:

```sh
# git alone, the steps of _commit_partial: a commit another process lands between read-tree and commit is reverted
set -e; d=$(mktemp -d); cd $d; git init -q; git config user.email a@b; git config user.name a
echo 1 >mine; echo 1 >other; git add .; git commit -qm base; echo 2 >mine
GIT_INDEX_FILE=.git/tmpi git read-tree HEAD; GIT_INDEX_FILE=.git/tmpi git add mine
echo 2 >other; git commit -qm "another session" -o other
GIT_INDEX_FILE=.git/tmpi git commit -qm ours; git reset -q HEAD -- mine
git show --stat --format=%s HEAD; echo "other at HEAD: $(git show HEAD:other)"
```

Done when a commit that lands during a partial commit is never undone: the engine refuses, or rebuilds on the new HEAD, and a test that lands one in the window was seen red.

## Traps

- CE-355 tried replacing the whole commit step twice and failed twice, on hooks that run git elsewhere, on signals and on a stale index. Keep this to the partial path and to the smallest change (for one, comparing HEAD before and after, and undoing only our own commit by compare-and-swap).
- Hooks run during the commit, so the window can be seconds long.

## Read first

- `src/context_engine/commit.py`
- CE-343, which changes which op lines a milestone takes, and so how often this path runs

## Log

- 2026-12-24b (claude-code/opus-5.6): escalated: the builder's second fix round was cut back by the coordinator after a second FAIL: restoring a merge begun meanwhile could itself lose work, so the commit stays and the reply warns
- 2026-12-24b (claude-code/opus-5.6): closed: a partial engine commit never silently undoes a commit that lands meanwhile
  residual risk: none
