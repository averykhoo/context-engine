FROZEN: copied from .scratch/2026-12-18a/adopter-feedback.md on 2026-12-24, cut for a public repo.

# CE-193 adopter feedback census (2026-12-18, session 2026-12-18a, read-only)

Method: read CE-193's Log (last pick-up 2026-12-11b names the next start point per repo), read every
entry after those points, grepped tasks/ and docs/decisions/ for each, skimmed `git log --since=2026-12-04`
in each repo. Entries before each start point were taken in earlier pick-ups (counted COVERED by that pick-up).
No feedback file has uncommitted changes. Repos with context.toml: audio-workspace, adhoc-microphone-array,
graph-reachability-zanzibar-index, intervals, python-peass (no others).

## Counts (covered = taken by an earlier pick-up or an existing task; fixed; new)

| repo | entries | covered | fixed | new |
|---|---|---|---|---|
| audio-workspace | 18 | 18 (1-18 taken; 17 -> CE-310, 18 -> CE-311; 3 fixed by CE-44 per 2026-11-07e log) | 1 (entry 3) | 0 |
| adhoc | 5 | 4 (taken through 12-06) | 0 | 1 (2026-12-12 gate snapshot) |
| zanzibar | 6 | 6 (all taken; last pick-up covers 12-10 criterion-set entry) | 0 | 0 |
| intervals | 3 | 2 (12-07 background limit; 12-10 supersede -> CE-315) | 0 | 1 (2026-12-12 tasks= link) |
| python-peass | 2 | 2 (12-07 taken 12-11b; 12-12 already commented on CE-280 and CE-317, log 2026-12-12c) | 0 | 0 |

Next audio-workspace pick-up start: entry 19 (file ends at 18, nothing to take). CE-193's own Log lacks a
line for the 12-12c comments on CE-280/CE-317; add one when the next pick-up is logged.

## Per-entry status of the entries after the last pick-up (the only open ground)

- python-peass 2026-12-12 bullet 1 (orient "MCP server not seen" with plugin installed): ALREADY COVERED, CE-280 log 2026-12-12c.
- python-peass 2026-12-12 bullet 2 (actor-mismatch warning flips between two spellings): ALREADY COVERED, CE-317 log 2026-12-12c
  (note CE-317's title/brief is about "no model id"; the flip is a different defect hung on a comment: consider its own task, see N3).
- intervals 2026-12-10 supersede order: COVERED, CE-315 (open, LATER). The "no undo for a supersede" half: CE-215 (session rollback) is the nearest; not a supersede-undo.
- adhoc 2026-12-12 scoped gate cannot gate a commit under concurrent edits: NEW (no task mentions snapshot/worktree gate; CE-78/CE-211/CE-276 are adjacent, none cover it).
- intervals 2026-12-12 `record new decision --set tasks=X` accepts a non-board id, no unlink op: NEW (grep "tasks=" and unlink in tasks/ finds nothing; CE-35 decision relink and CE-32 decision set are the nearest and do not cover it).

## NEW items, ranked by how much they hurt

1. **Gate a snapshot, not the live tree: `gate run --paths` / `--snapshot` so `commit <subset>` can go green under concurrent lanes.**
   Hurt: with six lanes on one tree `commit <subset>` can never be green; a 2-3 h gate went INCONSISTENT; adhoc built
   a scratch tool ([left out: private repo file]) to work around it. Related: CE-78, CE-211, CE-257, CE-276, ASK-46.
   Evidence: adhoc-microphone-array/docs/context-engine-feedback.md, section "2026-12-12: the scoped gate cannot gate a commit while other sessions edit the tree"
   (workaround: [left out: private repo file]; code in gate.py::scope_id, check_commit).
2. **`record new decision --set tasks=` (and `decision link`) refuse an id that is not a board item; add a task-unlink op.**
   Hurt: a stray `tasks: [refused]` is permanent and lint stays clean, so a wrong link needs a hand edit of a stamped record.
   Evidence: intervals/docs/context-engine-feedback.md "2026-12-12 · `record new decision --set tasks=X`..." (D-133).
3. (N3, small) **Session-start actor-mismatch warning: prefer the signature with more op lines, or name both spellings.**
   Evidence: python-peass feedback 2026-12-12 bullet 2; currently only a comment on CE-317, whose scope is a different check.
4. (N4, small) **`decision supersede` undo op** (intervals had to restore two files from git; the wrong op line stays in ops.jsonl, intervals commit 44e1823).
   CE-315 covers only the refusal. Evidence: intervals feedback 2026-12-10 second paragraph. Maybe fold into CE-315 or CE-215.

## Friction from git logs never written as feedback (weak candidates, all COVERED by existing tasks)

- intervals b4e6495, d76cc1d (2026-12-11/12): a committed doc wrapped afterwards "(lint G-D1)", twice in two days: the line-width cap is seen only at lint, not at write. Covered: CE-231 (warn near G-D1 cap), CE-109.
- audio-workspace (2026-12-06): [left out: private repo commit message] (lint G-D3): a task citation went dead after a code change and was caught only by lint. Covered: CE-213 (write-time G-D3 twin).
- adhoc (2026-12-11): [left out: private repo commit message] (lint G-D4): a report landed in evidence unfrozen and lint went red. Nearest: CE-154/CE-156 (frozen/liveness); no exact task; low severity, mention only.
- audio-workspace 0c2c3b2d (2026-12-09): `record correct D-522` after a write under a guessed session key: that is entry 17, CE-310.
- intervals 44e1823: wrong-order supersede: that is the 12-10 entry, CE-315.
- adhoc (2026-12-17): a `session.abandon` with a baton, [left out: private repo commit message]: routine use of CE-124's abandon op; no friction evidence found in the commit.
- Large counts of "engine: session.close/banner.set" commits in adhoc (178) and audio-workspace (182) since 12-04: one engine commit per close; same shape as audio entry 10/CE-209 (already taken). Not a new item.
- adhoc: [left out: private repo file], a line-ending matter: not mentioned in any feedback file or engine-related commit; adhoc-local, ignored as instructed.
- zanzibar (44 engine commits) and python-peass (13): no friction markers beyond their feedback entries (zanzibar TK-328 investigation doc "records vs the gate's freshness keys", commit 3219e5d, is the 12-07 case-study entry already taken; its plan is "merged into TK-319" in zanzibar, check that the engine-side half is held by CE-257/CE-313).

## Caveats

- The "covered" calls for entries before each start point rest on CE-193's Log (mapping entries to tasks) and were not re-verified one by one.
- I did not open every task body for adhoc/zanzibar older entries; spot checks only (CE-280, CE-317, CE-315, CE-311, CE-310 read).
