# Rollback drill in a throwaway clone with two sessions (CE-290, 2026-12-27)

FROZEN 2026-12-27 (session 2026-12-27d). The drill CE-290 asked for: `docs/runbooks/procedures.md` § Rollback and close followed by hand, literally, by an opus agent. Agent findings, not owner words. The clone, its scripts and logs are not kept.

**Result:** the other session's work, all owner words and lint were intact at the end of all three runs. The runbook as it stood did not get there alone: followed literally it hit eight faults, one of which overwrites another writer's file, and the first correction of its crash paragraph was itself wrong (fault 9, found by a verifier). All are corrected in the runbook. Run 1 followed the old text; run 2 the first corrections, but skipped some of their steps (below); run 3 the final text, with those steps done.

## Setup

- A clone of this repo at `9471cf69`, its remote removed. Session A was rolled back; session B's work had to survive.
- **Simulated:** the owner's word to roll back, the owner's approval of the plan, the arbiter's ruling on each deletion, the owner words both sessions recorded, the owner's word to restate a superseded decision and to abandon the dead stub, and the raising of a question in chat. One agent played every session.
- **A small gate in the clone:** `testpaths` cut to the tests of `tools/`, the token counter and the record lint, and the readers cut to two, so a run took about 35 s. The gate steps were real `gate run` calls, but never this repo's whole gate.
- The crash was a stop between two commands in runs 1 and 2. In run 3 a script ran the steps and killed itself (`kill -9`) at each crash point, always between two commands, never in the middle of one.
- The clone gave A the key `2026-12-27d`, which the coordinator's real session also holds. One real commit of records therefore answered A's trailer query; it was sorted as kept.

## What the two sessions did

| Case | Session A | Session B | Outcome |
|---|---|---|---|
| Shared file, separate lines | two files, over three commits and two commits | one line in each | by hunk; B's lines kept |
| Shared file, same line | one commit of two files | reworded A's line | check refused; the whole commit left |
| Created file | a module and its test | none | deleted by the restore |
| Created file B builds on | a second module | a test that reads it | gate red; that commit put back and left |
| Rename | one script, with its row in a shared file | none | both paths restored |
| File with B's uncommitted edit | one commit | an uncommitted line | left |
| Uncommitted work | a hand edit, an untracked file | a staged edit, an untracked file, an uncommitted op line | A's undone; B's kept, the staged edit still staged; B's op line committed with the rollback (below) |

**Record undos,** one of each kind the runbook lists: `new` of a task, a question, an agent's decision, a criterion and a baton; `close`, `reopen`, `promote`, `set`, `dep`, `section`; `set`, `link`, `relink` and `supersede` of a decision; `amend`; `criterion.set`; `baton.done`; `banner.set`. `comment`, `touch`, `id.reserve`, a words record and an owner's decision were kept. Where B had written another field of the same record (a label, a tag, a criterion's source, a log comment), B's value survived. `hk run close` did not close the reopened task again on the undone commit's `Closes:` trailer.

## Faults found, and the correction

| # | Step | Fault, as seen | Correction in the runbook |
|---|---|---|---|
| 1 | 2, 3 | `git diff --quiet HEAD -- <path>` exits 0 for a path HEAD lacks. With another writer's untracked file at a rename's old name, the restore overwrote it without a word: **lost work** (seen in a separate probe) | `git status --porcelain --ignored -- <path>` beside it, in both steps (without `--ignored` it prints nothing for an ignored file, and the restore overwrote one) |
| 2 | 3 | After a crash, a half-undone file is no longer clean against HEAD, so the step's own check says "leave it", and nothing said which hunks were already reversed | plan lines marked `doing` and `done`, and a "Picked up after a crash" paragraph with a test for each case |
| 3 | 3 (pick-up) | A new session cannot use `session start --follows` while the dead session's stub is open: refused | the same paragraph: a plain `session start`, then `session abandon <key> --force` on the owner's word |
| 4 | 2, 3 | A hunk that does not apply was found only after the owner had approved the plan and the commit's other file had been restored; the step did not say to put that file back | the newest hunk is checked while planning; a failed check leaves the commit whole |
| 5 | 4 | "Put every file of that commit back to HEAD" also brought back the lines of other undone commits in a shared file, and the gate went red again | a shared file takes that commit's own patch, forward; where its check fails, the earlier commit it builds on goes back first and is left too (seen in a probe of two commits on one line, git only) |
| 6 | 4, 5 | Lint, run in the gate, was red because decisions A wrote linked code the rollback had deleted; those are undone only in step 5, so the literal reading was to leave a sound commit | that red is named, and its record undone at once |
| 7 | 5 | An agent's new decision with a `code:` link to deleted code stays red in lint once REJECTED, and no operation removes the link, so it blocks the final commit | supersede it with a decision that says it was rolled back |
| 8 | 5 | Rejecting an agent's decision that had superseded another leaves neither standing | the replacement is not rejected until the owner has the old one restated |
| 9 | 3 (pick-up) | The first correction of fault 2 called a restored file done "where it is gone". A rename's old name is gone before its restore too, so after a crash just before that restore the old file never came back, while the new name was already deleted (a verifier's probe) | the working copy is compared with both `<first>^` and HEAD, a missing file counting as a value; the same as HEAD is not begun |

Four smaller ones: a `promote` could not be undone because the other session had since filled the tier (the text now says to leave the item and name it in the close), and step 6 did not say how to name the records. The agent committed the files first and the records after, and the commit between them failed lint in a clean checkout; the text now asks for one commit that names both. The undo of a `reopen` gave no `--residual`, and the engine answered that the risk was not stated; the text now gives it. A record's undo is looked up in the op log only after the rollback baton's line, since the session's own earlier line can have the same operation and id.

## The second run

From a copy of the same starting state, by the first corrected text, with two crash points, each after the write and before its mark. It did **not** follow that text fully: step 3's checks were not run again before each file, the plan held only the commits left when the baton was filed and its lines were added as the work went, the record undos had no plan lines, and `decision unlink` was not run. So it did not test the correction of fault 1, and it could not show fault 9.

## The third run

From the same starting state, rebuilt from its commit with the uncommitted edits made again, by the final text. The whole plan was written before the baton, a line per file and per record, each marked `doing` and `done`. Step 3's checks ran before the first undo of every committed file; the uncommitted hand edit was only shown as a diff, and the untracked draft was simply removed. Session A started the rollback; a third session picked it up after the second crash, finished and closed it, and abandoned A's stub. A script ran the steps and applied the pick-up tests as the text gives them, so this run shows that the commands and tests work, not that a newcomer reads the prose the same way.

Three departures: the third session's close was at first refused for the form of its `guards` receipt, so A's stub was abandoned before that close, not after it; the lines for the commit put back in step 4 were added to the plan at step 4; and the decision that A's replacement had superseded was reported, not restated (run 1 restated it).

| Killed | What the pick-up saw | Judged |
|---|---|---|
| after a hunk was reversed, before its mark | the patch applies forward, not in reverse | done |
| before the restore of the rename's old name, its new name already deleted | working copy missing, `<first>^` has the file, HEAD lacks it | not begun; restored, equal to the old file |
| after a created file was deleted, before its mark | working copy missing, `<first>^` lacks it | done |
| before a record's undo | no op line after the baton | not begun; run |
| after a record's undo, before its mark | one op line after the baton (two in the whole log, the other the session's own) | done |

Nothing was undone twice, and the rollback commit passed lint in a clean clone.

**Fault 1, in place:** on two copies of the planned state, B wrote a file at the rename's old name after the plan was made, untracked in one and ignored in the other. The check before the restore saw it both times; the file was left with B's text, and the commit's other file, already deleted, was put back to HEAD. These two copies stop there.

**B's uncommitted op line did not stay uncommitted.** In runs 2 and 3 the rollback commit carried it, with B's comment in the task file it names, because A had undone a field of the same task: `context-engine commit` takes every waiting op line on a path it commits, and says so in the message. B's text survived, but under the rollback's commit.

## Checked at the end of each run

- Lint: clean. The small gate passed after the undo.
- Every words record, both owner decisions, and the files, task and baton only B had written were byte-equal to a copy taken before the rollback.
- B's lines in the shared files, B's fields and comments on shared records, B's staged edit and B's untracked file were there.

## Not checked

- Work that was pushed, tagged or released; a worktree session; a rollback of a closed session by a `--follows` session.
- Windows and `core.autocrlf` (`tests/test_rollback_recipe.py` covers the git commands under autocrlf, but not the ones added here).
- A file both sessions had edited uncommitted, and another writer's lines swept into A's commit by path: the open holes H1 and H2 of `docs/evidence/rollback-review-fable-2026-12-06.md`.
- An edit A had staged but not committed: the undo writes only the working copy, so the index would keep it.
- A hunk where both or neither direction applies, a crash inside step 4's putting back, and a crash in the middle of a write.
- Step 4's order for a commit that builds on an earlier undone one, inside a whole rollback.
- No test covers the added commands, and none of the runbook's new sentences is pinned by one.
- The uncommitted arm runs again once local history exists, as the task says.
