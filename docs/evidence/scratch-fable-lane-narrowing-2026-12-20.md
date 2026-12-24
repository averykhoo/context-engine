FROZEN: copied from .scratch/2026-12-20b/fable-lane-narrowing.md on 2026-12-24, cut for a public repo.

# Fable: should milestone commits narrow like CE-335 path commits?

2026-12-20, claude-fable-5-2, read-only (no tests or lint run; code and docs read at 3404ef9f plus the
dirty tree). FACT = read in the named code; INFERRED = follows from what was read, not run;
JUDGMENT = my call. PROVISIONAL, ruled_by fable; this revisits my own ruling 2 in
`.scratch/2026-12-20b/ce-211-335/plan.md` ("leave milestones as they are").

## Verdict

Narrow. A milestone should commit **the op lines its own call wrote, plus every uncommitted line
naming a path those lines name (the CE-335 fixed point)**. Session close, session pause and the
pause record stay whole (every lane), as the one place everything left behind is collected. The
earlier ruling was right for CE-335's scope but its premise ("nothing is lost by deciding later")
is now contradicted by the two live commits.

## 1. What whole-lane milestones guarantee today, and what narrowing does to each

| # | Guarantee | Where (FACT) | Under narrowing |
|---|---|---|---|
| a | A record is never committed without the line that wrote it, nor a line without its record (G-W7 on a clean checkout) | `commit.py` module docstring; `guards.py::tool_owned`, `guards.py::op_records` | **Kept.** It comes from "a carried file takes every line naming it", which the CE-335 branch of `commit.py::select` already does to a fixed point. It does not depend on taking the whole lane. |
| b | The op log at HEAD may hold a subset of the working file's lines; the working file is never rewritten | `commit.py` docstring ("HEAD's own lines plus the taken ones, in working order, built in a temporary index") | **Kept, already exercised** by CE-125 (other sessions), CE-126 (lanes) and CE-335 (paths). Narrowing adds no new mechanism, only more commits that use it. |
| c | A non-milestone write (task new/set/comment, `criterion.set`, baton done...) reaches HEAD at "the next milestone, whoever makes it" | `working.py::_milestone` docstring; FRAMEWORK §5.5 rule 4 | **Weakened.** It then reaches HEAD at: a later commit carrying its path, the agent's own `commit -m` with no paths, or the session's close/pause. The uncommitted window grows from "until the next owner-words write" to possibly the whole session. |
| d | A task close's commit carries the work's records | same | **Partly kept.** The close's lines name the task file (so every comment/section line on it goes) and whatever else the close writes (e.g. `register.append` on `src/context_engine/REGISTER.md`, seen in ops.jsonl for CE-335). A `criterion.set` for that task names only `docs/criteria.md`, which the close does not write, so it would wait. |
| e | Session close leaves nothing of the session behind | `working.py` session close sets `store.commit_every_lane = True` -> `commit.EVERY_LANE` in `store.py::Store._commit` | **Kept** if close stays whole (recommended). |
| f | Pause record always committed, every lane (INV-45) | `working.py` pause: `commit_always`, `commit_every_lane` | **Kept**, same condition. |
| g | A dead session's leftovers are found | `working.py` abandon path files a baton naming "N uncommitted op lines naming ..." and `commit --sweep` | **Kept**; it becomes more important, since more can be left. |
| h | Banner-only graft of the orientation note (CE-175) | `commit.py::_banner_grafts` returns no graft when `handoff in given` | **At risk from the obvious implementation** (see 3, footgun i). |

What whole-lane does **not** guarantee, though it looks as if it should: that every commit is
lint-clean on a clean checkout. FACT: `git show 3404ef9f -- docs/criteria.md` flips AC-223
`planned` -> `tested`, and `git grep AC-223 3404ef9f -- tests src` finds nothing (the claim is in
untracked `tests/test_close_readers.py` and dirty `working.py`). INFERRED from
`guards.py::claims` (G-T2: every `tested` criterion is claimed by a test): **HEAD is red on a clean
checkout right now**, and a push before CE-298's work commit lands would be red in CI. Not run;
one `lint` on a clean worktree of 3404ef9f would confirm. Whole-lane caused that; engine
milestone commits run no lint (FRAMEWORK §5.5 rule 4, "No gate runs before the engine's own
commits"), so nothing stopped it.

Also FACT: the designed fix for this, lanes (`CE_AGENT`, CE-126), is barely used: 13 of 3549 lines
in `docs/ledger/ops.jsonl` carry `lane`, and the AC-223 and CE-335-lead lines carry none, so the
engine saw them as the coordinator's own. Narrowing by call fixes the case without relying on
every lead remembering `CE_AGENT`.

## 2. Parallel footguns

**If milestones stay whole-lane (today):**
- An unrelated owner-words write publishes another agent's half-done records under its own title
  and its own `Co-Authored-By` (3404ef9f: an Opus-attributed commit carrying a Sonnet line). FACT.
- It can commit a state lint rejects (the AC-223 case above), with no check in the way. INFERRED.
- A verifier FAIL then needs a second write to walk the record back; HEAD history shows
  tested -> planned -> tested. JUDGMENT: cheap, but noisy, and wrong if pushed in between.
- How often it bites scales with how many agents write without a lane, which is nearly all. FACT.

**If milestones narrow:**
- *Half-committed ops.jsonl:* not a new risk (1b). There is no partial-hunk staging of the working
  file; HEAD's copy is built. Mid-file insertions into HEAD's op log already happen. FACT.
- *Hub files pull neighbours in.* `docs/criteria.md`, `REGISTER.md`, the ledger and the
  orientation note are each one file for many records, and files go whole (INV-42). A milestone
  that itself writes a hub file still carries every uncommitted line on it, including another
  agent's premature `criterion.set`. Narrowing makes this rare (only when the milestone writes the
  hub), not impossible. Owner-words writes do not touch criteria.md, so both live cases are fixed;
  a task close that appends to REGISTER.md would carry other agents' register lines. FACT for the
  mechanism; JUDGMENT that the residue is acceptable.
- *A record touched by two agents:* same rule, same answer: the file goes whole with all its
  lines, whoever wrote them, and the message names the others (`commit.py::_carried_by`). A
  half-edit by hand that still parses is committed as it stands (docstring, "Deliberately not
  handled"). Unchanged by narrowing.
- *A line left behind for a long time* is the real cost. Bounded by session close, pause, and the
  abandon baton, so never forever, but a `task new` or `criterion.set` can sit uncommitted for a
  whole long session in a tree several sessions share. Lines naming no path (if any) can only
  leave at close. JUDGMENT: acceptable if the reply keeps saying what was left
  (`commit.py::left_behind` already does) and task owners end with a no-path `commit -m`.
- *A close committed before its work's records:* a task close would reach HEAD with its
  `criterion.set tested` still uncommitted. I found no guard that reds a closed task whose
  criteria are not `tested` (grep of `guards.py`; G-T1/T2/T6 point the other way), so INFERRED
  lint-safe, but the `Closes:` commit no longer shows the criteria flip. If the owner wants it to,
  the close could seed its commit with the criteria file too (then hub pull-in applies).
- *Session close still sweeps every lane,* so a coordinator closing while a lead is mid-fix-round
  commits that lead's half-done lines exactly as today. Narrowing does not fix this; "do not close
  with agents running" stays a procedure rule.
- *More, smaller commits?* No: the same number of milestone commits, each smaller; the leftovers
  land in the close commit, which gets bigger and less descriptive (its `Ops:` line is capped,
  `commit.py::OPS_MAX`).

## 3. Recommendation

1. **Narrow every milestone except the session's end.** Scope = the lines written inside this
   operation's outermost batch (`store.py::Store.batch`; `ops.py::Op.call` already wraps each CLI
   and MCP call in one), then the CE-335 fixed point over the paths they name. Not per actor
   (actors are model names, shared by many agents) and not per task id (an op line carries a
   record id, not the task it serves: `criterion.set AC-223` names no CE-298). Lanes stay as they
   are, as a second, coarser filter for no-path commits. JUDGMENT.
2. **Stay whole (every lane):** `session close`, `session pause`, the pause record
   (`commit_every_lane`), and `commit --sweep`. `commit -m` with no paths stays "my lane's lines":
   it is the deliberate collect-my-leftovers command. JUDGMENT.
3. **Implementation footguns** (for the planner, not designed here):
   - (i) Do not pass the batch's paths as `given` to `commit.py::commit`: `given` also means
     "add to git as given, whole", and switches off the banner graft (`_banner_grafts`,
     `handoff in given`), which would break `banner.set` milestones (CE-175). It needs its own
     seed parameter into `select`.
   - (ii) `Store` today remembers only the session of the last write (`_wrote`, `_lead`), not the
     lines; it must collect the batch's lines or paths in `store.py::Store._log`.
   - (iii) "A milestone refused after a write still commits what it wrote" (`Store.milestone`
     docstring) must keep holding for the narrowed set.
   - (iv) `every-write` policy: each write then commits only itself; check that is wanted.
   - (v) Text to change together: `working.py::_milestone`, `store.py::Store.milestone`,
     `commit.py` docstring, FRAMEWORK §5.5 rule 4 "What a commit carries", `write-commit.md` and
     the kit copies, and the contract's commit sentence (0.7, with CE-330).
4. **Guards and tests that would catch a regression** (each sabotaged per DEC-11):
   - Two uncommitted lines in one session, no lane: `criterion.set` on criteria.md, then
     `record amend` of a decision. Assert the amend's commit holds the decision and its line only,
     criteria.md is still dirty, and the reply names one line left. Sabotage: restore whole-lane
     -> red. This is 3404ef9f as a test.
   - Same setup, then `session close`: nothing left uncommitted. Sabotage: narrow the close -> red.
   - A milestone that writes a hub file carries the other line on that file (G-W7 holds on a
     clean checkout of the commit). Sabotage: drop the fixed point -> red.
   - `banner.set` milestone still grafts the banner only. Sabotage: footgun (i) -> red.
   - Existing `test_the_session_commit_sweeps_whatever_the_policy[milestones]` and the milestone
     tests will need their expectations rewritten; that is the bulk of the cost.
5. **Cheap now, whatever is decided:** (a) confirm the red HEAD (lint on a clean worktree of
   3404ef9f) before any push, and land CE-298's work or walk AC-223 back first; (b) have leads
   set `CE_AGENT=<task id>`, which already keeps their lines out of the coordinator's milestones
   (`commit.py::select`, `lane_ok`) with no code change.

## Open calls

- Should a task close also carry its criteria flips (seed `docs/criteria.md`)? Yes: the `Closes:`
  commit shows the whole result, at the cost of hub pull-in on every close. No: closes stay
  narrow, flips land at session close. I lean no.
- Is a longer uncommitted window for non-milestone records acceptable to the owner, given several
  sessions share the tree? If not, the alternative is keeping whole-lane and enforcing lanes
  instead (refuse a subagent write with no `CE_AGENT`), which the engine cannot detect on its own.

## Summary for the owner (5 lines)

1. Yes, narrow: a milestone (record new/amend, task close, ask answer, baton...) should commit only the op lines its own call wrote plus any uncommitted line on the same files; session close, pause and `--sweep` stay take-everything.
2. Nothing structural breaks: record-with-its-op-line (G-W7) comes from "a file carries all its lines", not from taking the whole lane, and a partial ops.jsonl at HEAD is already how CE-125/126/335 commits work.
3. The cost: other writes (task new/comment, criterion.set) no longer ride on the next milestone, so they sit uncommitted until their own commit or the session close; and shared files (criteria.md, REGISTER.md) still pull in neighbours when the milestone itself writes them.
4. Whole-lane is doing harm now: 3404ef9f put AC-223 `tested` at HEAD while its only claiming test is uncommitted, so a clean checkout should fail lint G-T2 (inferred, not run); check before any push. Lanes would have prevented it but only 13 of 3549 op lines use one.
5. Not fixed by this: a session close while agents are still working sweeps their half-done lines; and the change rewrites the milestone tests and FRAMEWORK §5.5 rule 4, so it is a real task (4 regression tests named in the file), not a tweak.
