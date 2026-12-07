FROZEN: evidence, session 2026-12-07b. A copy of .scratch/2026-12-07b/fable-sequencing.md: fable brainstorm on close, push and release sequencing for ASK-63, at the owner's request; not yet a decision.

# Fable: sequencing the close, push and release (2026-12-07b)

Read first-hand: US-25 with amendments, ASK-63, DEC-413, `release.md`, procedures § Clean close and
§ Push and CI, `context.toml` `[gate]`, parts of `src/context_engine/gate.py`, the Zanzibar case study.
7 tool calls. Anything else is marked UNVERIFIED.

## Verdict

The proposal's shape is right, but (1) does not stand without (2), and (2) is aimed at the wrong
key. Three facts decide it:

- `gate.py::push_covering` matches a push check on `commit == sha` only, and
  `gate.py::_run_push_check` writes its row with `"scopes": {}`. So every record commit, a close
  included, puts the whole Linux gate back on the table. "Code scope still covered" does not help:
  that is the local key, and it already survives a close.
- `gate.py::readers_scope` keys the readers on `**`, so every engine write stales all of them
  (about 780 of 2400 tests here, per the `context.toml` comment), not only the ones that read records.
- This repo already enforces "a check's key covers what it reads" (`src/context_engine/scope_guard.py`,
  used by `tests/conftest.py` per `context.toml`). Zanzibar's failure was a key that disagreed with a
  test's real inputs, not the reading itself.

## 1. Alternative sequencings

| # | Sequencing | Breaks | Gate runs | Verdict |
|---|---|---|---|---|
| A | **Release as its own session** (the proposal): session N closes and pushes; session N+1 records the green verdict, tags N's pushed commit (never HEAD, which holds N+1's open stub), publishes, trials, writes evidence, closes, pushes main. | `release.md` orders a tag push as "ask, close, gate, push, watch": must be reworded. The last push owes a CI verdict to a third session, without end. Another session's code commit landing during the trial makes the last push a code push. | 2 full Linux gates today; 1 with B1 below | FEASIBLE WITH CHANGE: B1, plus the owed-verdict rule for a records-only push |
| B | **Release records owed like the CI verdict**: N pushes commit and tag; trial and verifier run with no session; the next session records them. | Hours of agent work on no ledger; evidence sits in `.scratch/` past "the same hour"; board items wait. The tag would also go out before CI is green on its commit, which `release.md` forbids. | 0 extra | FEASIBLE WITH CHANGE (an orient "release trial owed" line), only as the fallback when the release session dies |
| C | **Session spans the push** in an "awaiting" state. | US-25 amendment 2026-12-05a, directly. Written so pullers see it closed, it is today's `CI verdict owed`. | 0 extra | NOT FEASIBLE |
| D | **Pre-stamped close, amended by the next session.** | Append-only ledger and its `body_sha`. `session close --ci` already puts the verdict in the next entry. | n/a | NOT FEASIBLE, and not needed |
| E | **Records on their own branch, ref or git notes.** | Record and code stop sharing a commit (`Closes:`, `context-engine commit`, the `Session:` trailer credit); notes are not fetched by default; a second worktree on a shared tree; the by-hand runbook. | 0 on record writes | NOT FEASIBLE now: it rewrites the store |
| F | **Squash the close into the work commit.** | Milestone commits; needs an amend on a shared tree. Saves nothing: close-first already gates once, on the final HEAD. | same | NOT FEASIBLE |
| G | **Staging ref first**: push HEAD to `ci/<session>`; CI runs there; on green, tag that commit, publish, trial, evidence, close with the real verdict; then fast-forward main under B1. | Reopens the flow US-25 and CE-267 settled; the CI trigger needs the staging ref (a CI config change); the session stays open through CI; the tag is public before its commit is on main. | 1 Linux gate | FEASIBLE WITH CHANGE: owner call. The only option with no owed verdict and a one-session release |
| H | **A with no final push**: the release close rides the next ordinary push. | The unpushed close US-25 began with; evidence stays local until then. | 0 extra | FEASIBLE, owner preference |
| I | **CI writes its own verdict** as a bot commit. | A foreign commit on every run, a CI loop, a write token in CI. | 0 | NOT FEASIBLE. The read-only form is B4 |

## 2. Other things that would help

- **B1. Key the push check on code content, not only the sha.** Store the `code` scope id in the push
  row; a later HEAD with the same id is covered once lint and the record readers are green.
  Payoff: every records-only push, whoever made the commits, costs seconds; it degrades to the full
  gate by itself when code moved. Cost: small, in `gate.py::_run_push_check` and
  `gate.py::push_covering`, plus a sabotage. Risk: a record that is red on Linux only; CI still catches it.
- **B2. Split the readers by what they read** (records or prose), with `[gate.parts]` or two reader
  keys. Payoff: a close stales about 9 tests, not about 780. Cost: medium. This repo has no
  `[gate.parts]` today. This is CE-273's open call 2 (UNVERIFIED beyond the `context.toml` comment).
- **B3. The rule, reworded.** Not "tests do not read engine records", which this repo's own readers
  break rightly. Instead: every check's freshness key covers what it reads, enforced by the scope
  guard, offered to target repos; record-shape checks go in lint; a repo scan over all markdown
  excludes the record directories or is keyed as a reader. Payoff: the 40-minute tile failure becomes
  a failure at write time. Cost: kit prose, and packaging the guard for foreign suites (UNVERIFIED how portable).
- **B4. An optional `[ci]` status command** that `session close` runs to fill `--ci` itself. Payoff:
  the 2026-11-30a amendment ("the agent shouldn't need to think about it"). Cost: a network read in
  the engine; the by-hand fallback stays.
- **B5. A records-only push owes no new verdict** when its code scope id equals one already recorded
  green. Needs B1's id inside the `--ci` receipt. Ends A's endless tail.
- **B6. A repo-declared record check run at write time**, so `session close` refuses an entry the
  repo's own scan would redden. Cost: medium. Zanzibar's TK-324 does the repo-side half.

## 3. Ranking

1. **A + B1 + B5 + B3.** The proposal, with (2) rebuilt: key on content, run lint and the record
   readers rather than "no test tier", and drop the blanket no-read rule.
2. **G + B1**, if the owner would trade the settled close-first flow for no owed verdicts.
3. **A + H**, as the zero-engine-change stopgap until B1 ships.

Where I disagree with the proposal:
- (2) checks "code scope still covered", which a close never loses. The blocker is the commit-keyed
  push check.
- "No test tier re-run" would skip the lint and round-trip readers, which are this repo's record check.
- "Records-only" must be judged from HEAD's code id against a passed row, not from what this session
  wrote, or another session's code commit rides a release's last push ungated.
- (1) must say the tag goes on the verified commit, not HEAD, and must settle the owed-verdict tail.

## 4. Open calls for the owner

- ASK-63: is a release its own session (A), or one session through a staging ref (G)?
- May a tag be pushed while a session is open, when the tagged commit is an older, pushed, CI-green one?
- Does a records-only push owe a CI verdict, or does it inherit the code's (B5)?
- After a release session closes: push at once, or let the close ride the next push (H)?
- Is a Linux-only red on a records-only commit, caught by CI and not before the push, acceptable (B1)?
- May the engine read CI status over the network (B4)?
- Is the framework rule "the key covers the inputs" (B3), or the stricter "repo tests never read records"?
