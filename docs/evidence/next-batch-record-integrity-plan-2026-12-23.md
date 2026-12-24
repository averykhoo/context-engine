# Plan: CE-345, CE-321, CE-329, CE-314 (record integrity)

FROZEN 2026-12-24 (session 2026-12-24b): CE-345, CE-321, CE-329, CE-314 closed; below, the plan as
it stood

ACTIVE-PLAN until its tasks close; written 2026-12-23, not started (DEC-472).

Read at `main` 51e51b1e, 2026-12-23. Four commits, in this order: CE-345 (`store.py`, one line of
`working.py`), CE-321, CE-329 (both touch `working.py::Engine.record_new`), CE-314 (criterion code). Nothing
was built or tested here; behaviour marked "probed" was run in a temp repo.

| Task | Verdict | Lines: source / tests / docs |
|---|---|---|
| CE-345 | build, small | 20 / 45 / 0 |
| CE-321 | build a narrower fix than its title: a refusal that gives the flag, not a default | 8 / 20 / 10 |
| CE-329 | build | 65 / 85 / 60, plus generated copies |
| CE-314 | build `--claimed-by` | 45 / 60 / 15, plus generated copies |

## For the builder

- Start from the merged result of the running lanes. Find every place by `file::symbol`; if a symbol is
  gone, `git log -S<symbol>` before inventing a replacement.
- `<py>` is `C:/Users/user/anaconda3/envs/context-engine/python.exe`. Set `PYTHONPYCACHEPREFIX` to a new
  temp dir for each sabotage run, restore after each, and record `Sabotage: <broken> -> <test> red` in the
  commit message.
- Runbook edits go in `docs/runbooks/manual-mode/<page>.md` only, then run `<py> tools/stitch_manual_mode.py`:
  it writes `docs/runbooks/manual-mode.md` and the kit copies under `src/context_engine/kit/docs/runbooks/`.
  It does not cover `docs/runbooks/procedures.md`: copy that by hand over
  `src/context_engine/kit/docs/runbooks/procedures.md` (they are byte-equal today).
- Criteria rows: use `criterion new` and `criterion set`, never a hand edit. Add the row as `planned`; set
  it `tested` once its claiming test was seen red. A fixture that writes a claim marker must assemble the
  word, as `tests/test_criteria_write.py::CRIT` does, or G-T2 reads it as a real claim.
- Release note lines go at the top of the newest section of `docs/framework/RELEASE-NOTES.md` (CE-330 may
  have opened 0.7).

## 1. CE-345: a raise in deferred work becomes a WARNING

**Still needed: yes, as hardening.** `store.py::Store.batch` ends with
`self.after_text = "".join(f() for f in after)`, unguarded. Probed: a `RuntimeError` or `KeyboardInterrupt`
there escapes `batch()`, after the commit. The text of earlier callables, the commit line
(`ops.py::Op.call`) and the missed-pause refusal below it are lost. The one callable deferred today,
`working.py::Engine._close_readers`, catches `Exception` itself. So what a user can hit now is Ctrl-C during
the readers' run: a traceback after a close that was in fact committed.

**Behaviour.** Each callable is guarded on its own. `Exception` or `KeyboardInterrupt` becomes a warning in
the text, and the operation returns normally. After a `KeyboardInterrupt` the remaining callables are
skipped. The missed-pause refusal is still raised.

**Change**
1. `src/context_engine/store.py`: a new method on `Store`, before `batch`:
   ```python
   def run_deferred(self, work: list[Callable[[], str]]) -> str:
       said = ""
       for f in work:
           try:
               said += f()
           except (Exception, KeyboardInterrupt) as exc:
               why = " ".join(f"{type(exc).__name__}: {exc}".split()).rstrip(": ")
               said += f"; WARNING: work left to the end of this operation did not finish ({why}): what the operation wrote stands"
               if isinstance(exc, KeyboardInterrupt):
                   break
       return said
   ```
   Give it a docstring naming CE-345 and the reasons: the writes are already made, and whitespace is
   collapsed because the text ends the reply's first line. In `Store.batch` write
   `self.after_text = self.run_deferred(after)`, and add one docstring sentence.
2. `src/context_engine/working.py::_close_readers_after`: the direct-call path becomes
   `return line + self.store.run_deferred([readers]) + nl + rest`. Leave the `except` inside
   `Engine._close_readers`: its remedy is more specific.

**Settled (PROVISIONAL)**
- Ctrl-C is swallowed and the exit code is 0: the operation is done, and only the reply is left to print.
- The warning says "what the operation wrote stands", not "committed": the commit policy may be `off`.
- `SystemExit` still propagates; nothing deferred raises it.

**Rejected:** guarding only in `Op.call` (a direct `batch()` user would still lose the missed-pause
refusal); catching `BaseException` (it hides `SystemExit`); a retry.

**Tests**, in `tests/test_close_readers.py`
- `test_a_deferred_raise_is_a_warning_and_the_rest_still_run`: defer `"; A"`, a callable raising
  `RuntimeError("boom\nline two")`, then `"; B"`. `after_text` holds `; A`, `RuntimeError: boom line two`
  and `; B`, and no newline. In the same test, a callable returning `None` gives a `TypeError` warning.
- `test_ctrl_c_in_the_readers_keeps_the_close_and_its_commit_line`: copy
  `test_a_readers_run_that_raises_is_a_warning_and_the_close_keeps_its_commit_line` with
  `raise KeyboardInterrupt`. Expect code 0, `KeyboardInterrupt` and `; committed ` in the reply, and a ledger
  entry of `kind == "close"`. In a second repo call `e.session_close(...)` directly: it returns with the warning.
- `test_ctrl_c_skips_the_remaining_deferred_work`: a callable after the interrupt never runs.
- `test_a_deferred_raise_does_not_hide_a_missed_pause_commit`: inside a batch set
  `store._missed = Outcome(note="no git")` (`context_engine.commit.Outcome`) and defer a raising callable.
  Expect a `Refusal` matching `written but not committed`.

**Sabotage**
- Put the bare `"".join(...)` back in `batch`: every test goes red.
- Call `readers()` directly in `_close_readers_after`: the direct-call half goes red.
- Drop `KeyboardInterrupt` from the tuple: the two Ctrl-C tests go red.
- Drop `break`: the skip test goes red.
- Drop the whitespace collapse: the no-newline assert goes red.

**Docs:** none. A by-hand close has no deferred work, and `manual-mode/session-close.md` step 9 already says
a red readers' run does not undo the close. **Criterion:** none; this is internal.

**Conflicts:** CE-339 and CE-340 may edit `Engine._close_readers` and its neighbours in `working.py`; this
touches only the last line of the decorator beside it. No lane is known to edit `store.py::Store.batch`.

## 2. CE-321: a missing actor is refused with the flag to pass

**The title asks for a default from CE_ACTOR. Build a better refusal instead (PROVISIONAL).** The evidence
against a default:
- The rule is written. `docs/runbooks/manual-mode/record-new.md` says `actor` "above all, must be given; if
  it is missing, stop" and "Who decided is never guessed". `tests/test_working.py` pins it with the comment
  "an actor is never guessed".
- The mistake cannot be corrected. An agent recording owner words and forgetting `--set actor=owner` would
  silently make them its own PROVISIONAL call. `actor` is fixed at creation
  (`working.py::DECISION_OWNED`), so only a superseding decision repairs it. A flag in the reply comes after
  the record is stamped.
- It is not a rare case: 194 of this repo's 469 decisions are the owner's (counted 2026-12-23).

What is wrong today is the message. Probed: ``decisions/D-1-t.md has no `actor` | set `actor`; it is
required for decision records``. It names no flag, though register entry INV-142 claims "the refusal on a
missing actor names the flag".

**Change:** in `src/context_engine/working.py::Engine.record_new`, right after the loop that fills the
required date and key fields and before `_stale_after_check`:
```python
if kind == self.w.decision and "actor" in k.required and fields.get("actor") in (None, ""):
    raise Refusal("the decision has no `actor`: who decided is never guessed",
                  f"the owner's own words or choice: `--set actor=owner`; your own call: `--set \"actor={committed_actor(actor)}\"`, born {D.PROVISIONAL} (over MCP, the `actor` key of `fields`)")
```
`committed_actor` is already used in that method. The caller's actor has passed `_check`, so it is not empty.

**Settled (PROVISIONAL):** decisions only. A story with no actor keeps G-I2's refusal
(`Engine._story_checks`), which already gives `--set actor=owner`.

**Rejected:** the default; a default only when the body quotes nobody (the engine cannot tell whose words
they are).

**Tests**, in `tests/test_decisions.py`: `test_a_decision_with_no_actor_is_refused_with_both_flags`
- `{}`, `{"actor": ""}` and `{"actor": "null"}` are each refused. The remedy holds `--set actor=owner` and
  `--set "actor=<the caller's actor as committed_actor gives it>"`. No file and no op line is written.
- Passing the second flag's value works, and the record is PROVISIONAL. `{"actor": "owner"}` still works.
- A decision kind with `required = ["title"]` is not refused.
- The existing assert in `tests/test_working.py` (``no `actor` ``) stays green.

**Sabotage**
- Delete the new `if`: the remedy assert goes red.
- Replace the refusal with `fields["actor"] = actor`: the refusal assert goes red.
- Drop `"actor" in k.required`: the `required = ["title"]` case goes red.

**Docs:** `record-new.md` step 2, after "if it is missing, stop", add: "(the engine names both spellings:
`actor=owner` for the owner's words, your own actor for your own call)". Then stitch.

**Records**
- Retire the register entry: `context-engine register retire INV-142 --why "the refusal now gives both flags (CE-321)"`.
- Record an agent decision, PROVISIONAL, `tasks=[CE-321]`: "`record new decision` never defaults its actor". Name it
  in the close digest, since it declines what the task title asked for.

**Conflicts:** CE-349 changes how owner words are recorded and probably edits `Engine.record_new` and
`record-new.md`. If it made decisions point at a words record, or refuse `actor: owner`, reword the first
half of the remedy to match.

## 3. CE-329: `tasks` takes board items only, and `decision unlink` removes a wrong one

**Still needed: yes.** Probed:
- `record new decision --set tasks=[CE-99, AC-7, foo]` is accepted.
- `decision link D-2 D-1 --rel tasks` and `decision link D-2 AC-7 --rel tasks` are accepted.
- Lint does not read it either: `guards.py::record_refs` says "the link fields are the operations' to check".

This repo is clean: 221 `tasks` values, 216 CE and 5 ASK, and each names a board file. So questions must stay
allowed. A wrong entry also blocks `decision accept --built` (`Engine._built_tasks_closed`), and today only a
hand edit removes it.

### Behaviour
- **Write check.** A `tasks` value names a record of a `[working] board` kind, directly or through an alias.
  Anything else is refused and nothing is written. `link` checks it for `--rel tasks`, `record new` for
  `--set tasks=`.
- **`decision unlink <id> <target>`** removes one entry from `tasks` and logs one `unlink` op line with fields
  `["tasks"]`. The body and `body_sha` are untouched. The target need not exist, since that is the case this is
  for. When the last entry goes, the key goes.

### Change
1. `src/context_engine/working.py`
   - `Engine._not_board(self, ref) -> bool`, next to `_link_rel`: False when `[working] board` is empty; else
     True unless `self.store.config.kind_for_id(ref).name` is in the board. A `Refusal` from `kind_for_id`
     means True.
   - `Engine.link`: once `rel` is known to be in `LINK_RELS`, before the existence checks:
     ```python
     if rel == "tasks" and self._not_board(target):
         raise Refusal(f"{target} is not a board item, and `tasks` links the work that carried a decision out",
                       "link a task or question id; for another record pass --rel refs (or creates, amends, retires), for code --rel code")
     ```
   - `Engine._task_links(self, value, session) -> list[str]`: for each of `D.as_list(value)`, take
     `rid, _ = self.store.resolve(ref, strict=False)` and refuse as above when `_not_board(rid)`. Unless `rid` is in
     `self._cite_allow(session)` (ids this session reserved, DEC-206), call `self.store.find(rid)`, which
     refuses a missing one. Return the ids deduplicated, in order.
   - `Engine.record_new`, after `_born_checks`:
     `if kind == self.w.decision and self.w.board and D.as_list(fields.get("tasks")): fields["tasks"] = self._task_links(fields["tasks"], session)`.
   - `Engine.unlink`, after `link`. Not a milestone, like `link`:
     ```python
     def unlink(self, rid: str, target: str, *, session: str, actor: str) -> str:
         self._check(session, actor)
         rid, was = self._decision(rid)
         target = target.strip()

         def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
             d = recs[rid].doc
             have = D.as_list(d.get("tasks"))
             gone = target if target in have else self._resolve_target(target)[0]
             if gone not in have:
                 field = next((f for f in D.LINK_FIELDS if gone in D.link_ids(d, f)), None)
                 if field:
                     raise Refusal(f"{rid} links {gone} in `{field}`, not `tasks`", "only a `tasks` link is removed; a `code:` link moves with `decision relink`, and any other link stays as history")
                 raise Refusal(f"{rid} has no `tasks` link {target!r}", f"name one of its `tasks` ({', '.join(have) or 'it has none'})")
             left = [v for v in have if v != gone]
             if not left and str(d.get(D.STATUS_KEY)) == D.BUILT and not D.owners_own(d):
                 raise Refusal(f"{gone} is the only task of {rid}, an agent's call marked {D.BUILT}, which rests on a closed task (DEC-388)", f"link the task that built it first: `decision link {rid} <task>`")
             if left:
                 d.set("tasks", left)
             else:
                 d.delete("tasks")
             return {rid: ["tasks"]}

         self.store.update([rid], mutate, session=session, actor=actor, op="unlink")
         return f"{rid}: tasks - {target}" + (f" ({was} is an alias of {rid})" if was else "")
     ```
   - `DECISION_OWNED`: give `tasks` its own entry: "add one with `decision link <id> <task>`; remove one linked
     by mistake with `decision unlink <id> <target>`". Exclude `tasks` from the link-field comprehension,
     whose text "no operation removes an id link" stays true for the others.
2. `src/context_engine/ops.py`: `decision_unlink(e: Engine, c: Caller, id: str, target: str)` with
   `@op(write=True)`, after `decision_link`, returning `0, e.unlink(id, target, **c.kw)`. Its docstring is the MCP
   description: what it removes, that the target need not exist, what is refused. In `decision_link`'s
   docstring add that `tasks` takes a board item only.
3. `src/context_engine/cli.py`: in `build`, `_sub(dc, "unlink", ...)` with `id` and `target`, after the `link`
   parser; in `CLI_OPS`, `("decision", "unlink"): "decision_unlink"`.
4. `tests/test_mcp.py::CALLS`: `"decision_unlink": (["DEC-1", "CE-1"], {"id": "DEC-1", "target": "CE-1"})`.
   `test_every_cli_subcommand_is_one_operation_and_every_operation_one_tool` is red without it.

### Settled (PROVISIONAL)
- The name is `decision unlink`, beside `link` and `relink`.
- It removes from `tasks` only. A wrong `relaxes` would need its backlink undone, and nobody asked.
- It works on a superseded decision, as `link` does; git and the op log keep the history.
- No new lint red for an old wrong entry: it would turn other repos red on upgrade over something harmless.

**Rejected:** `decision set --unset tasks` (it drops every link at once); a `--force` on `link`; checking `code`, `refs`
and the other link fields at `record new` (a separate gap: file a LATER task, do not build it here).

### Tests
In `tests/test_decisions.py`:
- `test_tasks_links_only_board_items`: `link` with `--rel tasks` refuses a decision id, a story id, `AC-7` and
  `ZZ-4`. `CE-99` keeps "no record CE-99". A task and a question are taken.
- `test_record_new_checks_the_tasks_it_is_given`:
  - `[CE-99]`, `[AC-7]`, `[foo]` and `[<good task>, foo]` are each refused, with no new file and no op line.
  - `[T, T]` is stored once; an alias is stored as its record's id; `""` stores no link.
  - An id reserved by this session passes; one reserved by another session is refused.
  - With `[working] board` empty, nothing is checked.
- `test_unlink_removes_one_tasks_entry`: add a stray `foo` beside `CE-1` in the file by hand (frontmatter is outside
  `body_sha`), then unlink `foo`. `tasks` is `[CE-1]`, `body_sha` is unchanged, the last op line is
  `("unlink", rid, ["tasks"])` and `store.lint()` is empty. Unlink `CE-1`: the key is gone, and `link` works again.
- `test_unlink_refuses_writing_nothing`: an absent target; a blank one; a target in `code:` or `refs` (the message
  names the field); a task id given as the decision; the last task of an agent's BUILT call. The owner's own
  BUILT decision is allowed.
- One CLI call, `main([..., "decision", "unlink", rid, tid])`, exits 0; repeated, it exits 2.

### Sabotage
- `_not_board` returns False: both write-check tests go red.
- Drop the `record_new` line: only the second test goes red.
- Drop the `_cite_allow` branch: the reserved-id case goes red.
- `left = []`: the first unlink assert goes red.
- Drop the BUILT check: the refusal test goes red.
- `op="link"`: the op-line assert goes red.

### Criterion
Claimed by all four tests:
`criterion new "<text>" --from US-7 --under "Decision records (CE-5)"`, with this text: "a decision's `tasks` names board
items only: `decision link` and `record new` refuse any other value, writing nothing; `decision unlink <id> <target>`
removes one entry, whether or not it names a record, logs `unlink`, leaves the body and `body_sha`
untouched, and refuses a link in another field and the last task of an agent's BUILT call".

### Docs
- New `docs/runbooks/manual-mode/decision-unlink.md`: line 1 copied from `decision-relink.md`
  (`manual.py::preamble` gives the same line), line 2 empty, the heading `### context-engine decision unlink`,
  the steps, and a **Why:** paragraph (`tests/test_manual_mode.py` checks the page's shape and place).
- `manual-mode/README.md`: `- [context-engine decision unlink](decision-unlink.md)` after `decision link`, with a
  blank line on each side.
- `manual-mode/write-oplog.md`, after the `decision relink` row:
  ```
  | decision unlink | `unlink` | the decision | `["tasks"]` |
  ```
- `manual-mode/decision-link.md`: `tasks` takes a board item only. `manual-mode/decision-set.md`: its link-field
  bullet says no operation removes an id link; add "except a `tasks` one (`decision unlink`)".
  `manual-mode/record-new.md` step 2: stop if a decision's `tasks` names anything else.
- `docs/runbooks/procedures.md`, the rollback procedure: step 3's row gains `context-engine decision unlink` and
  its by-hand link; in the list below it, a `link` in `tasks` is undone with `decision unlink` and any other
  `link` stays. Copy the file to the kit.
- `docs/framework/FRAMEWORK.md`: the `decision.link` bullet of §6.5, and the Intent and record row of §8.0.2.
  In §8.0.2 write it bare, `.unlink`, beside `.link`: G-D12 counts only full `noun.verb` names there, so no
  coverage map changes.
- `RELEASE-NOTES.md`: one line, no upgrade step.

**Conflicts**
- CE-349: `Engine.record_new` and `record-new.md`.
- CE-330: `FRAMEWORK.md`, `procedures.md`, the release notes and the stitched runbook. Re-run the stitch tool; never
  merge the stitched file by hand.
- CE-242: `cli.py::build`, `CLI_OPS` and `tests/test_mcp.py::CALLS`, if it adds a command. Keep both sides.
- CE-344 edits `Engine._owner_record`, which this does not touch.

## 4. CE-314: `criterion set --claimed-by <file>`

**Still needed: yes.** `guards.py::claim_sites` keeps only the first claim of each id, in file-name order.
`Engine.criterion_set` writes that file, with no way to choose or correct it. In this repo 16 of 227 claimed
criteria are claimed in more than one file, 3 at most (counted 2026-12-23). This repo's own tables have no
`claimed by` column; the kit's `docs/criteria.md` has one, so adopters see it.

### Behaviour
- `--claimed-by <file>` writes that file in the `Claimed by` cell. It must be one of the files that claim the
  id. It works alone, with no status change, on a row that is, or is becoming, `tested` or `manual`.
- Without it, a row becoming `tested` or `manual` gets the first claiming file, as now, with two changes: a cell
  that already names a claiming file is kept, and when several files claim the id the reply names the others.

### Change
1. `src/context_engine/guards.py`: move the scan into
   `claim_lines(e) -> tuple[dict[str, list[tuple[str, int]]], list[Failure]]`, which appends every match
   (`found.setdefault(m.group(1), []).append(...)`). `claim_sites` becomes
   `found, out = claim_lines(e)` and `return {cid: sites[0] for cid, sites in found.items()}, out`, so `claims` is
   unchanged.
2. `src/context_engine/working.py`
   - `Engine._criterion_checks` returns `(note, files)`: the claiming files, deduplicated in order, and `[]` where it
     returned None. It calls `G.claim_lines`. `Engine.criterion_new` uses `files[0]`.
   - `Engine.criterion_set` gains `claimed_by: str = ""`:
     - Before the lock: `claimed_by = self._cell(claimed_by.replace("\\", "/"), "claiming file") if claimed_by.strip() else ""`.
       Refuse "nothing to set" only when it is empty too, and name `--claimed-by` in that remedy.
     - The early "already says that" refusal applies only without `claimed_by`.
     - `now` is the new status, else the row's own, read as the method already reads it
       (stripped of backticks, `*` and spaces, lower case). Pass `status=now` to `_criterion_checks` when `claimed_by` is
       given, else `changes.get(st)` as today.
     - With `claimed_by`, refuse: a table with no `claimed by` column ("add the column by hand"); `now` not in `G.CLAIMED`
       ("pass --status tested or manual too"); a file not in `files` while `[guards] tests` is set, naming the
       files that do claim it. With `tests` unset it is taken, and the existing "claim not checked" note says so.
     - Set the cell when it differs from what the row holds. If `changes` is still empty, refuse "already says that".
     - Without `claimed_by`, when `files` is not empty and the column exists: leave the cell if it is in `files`,
       else write `files[0]`. With two or more files add
       `; also claimed in <others> (--claimed-by <file> chooses)` to the note, the others being every file but the cell's.
     - A row with fewer cells than its header has no such cell: treat it as differing and let
       `criteria.py::rewrite` refuse.
   - Update both docstrings.
3. `src/context_engine/ops.py::criterion_set`: the parameter `claimed_by: str = ""` and one docstring clause.
   `src/context_engine/cli.py::build`:
   `crs.add_argument("--claimed-by", default="", help="the claiming file to name in the row's claimed by cell, when several claim it")`.
4. `tests/test_mcp.py::CALLS["criterion_set"]`: add `"--claimed-by", "tests/test_a.py"` to the arguments and
   `"claimed_by": "tests/test_a.py"` to the parameters.

### Settled (PROVISIONAL)
- A path only, not `path::test`: the claim scan knows files and lines, so a test name could not be checked.
- No flag on `criterion new`: a new row is nearly always `planned`.
- No lint of the cell: it is a pointer for readers, and G-T2 checks the claim itself.

**Rejected:** listing every claiming file in the cell (long, and it changes every adopter's format); recomputing cells in
bulk (it would overwrite cells people wrote by hand).

### Tests
In `tests/test_criteria_write.py`, on the kit table of
`test_the_kits_empty_table_takes_the_first_row_and_its_claimed_by_cell_is_filled`, with a second file
`tests/test_b.py` that also claims AC-1:
- `status="tested"` alone writes `tests/test_a.py`, and the reply says `also claimed in tests/test_b.py`.
- `status="tested", claimed_by="tests/test_b.py"` writes `tests/test_b.py`.
- On that row, `claimed_by="tests/test_a.py"` alone changes only that cell: every other byte is equal, and the op
  line's fields are `["claimed by"]`. Repeated, it is refused with "already says that".
- With the cell at `tests/test_b.py`, `status="manual"` keeps it.
- `tests\test_b.py` is taken as `tests/test_b.py`.
- One file claiming the id twice counts once: no "also claimed" note.
- Refused, writing nothing: a file that does not claim it (the message names both that do); a `planned` row
  without a status; a table with no such column; a value holding `|`.
- With `[guards] tests = []`: taken, with the "claim not checked" note.

### Sabotage
- `claim_lines` keeps only the first site: the "also claimed" and the choose cases go red.
- Drop the membership check: the non-claiming file case goes red.
- Drop the keep rule: the `status="manual"` case goes red.
- Drop the backslash replacement: that case goes red.
- Apply the early "already says that" to every call: the flag-alone case goes red.
- Drop the deduplication: the twice-in-one-file case goes red.

### Criterion and docs
- `criterion new "<text>" --from "US-2, DEC-33" --under "Criterion write op (CE-42)"`, with this text: "`criterion set
  --claimed-by <file>` names which claiming file the `claimed by` cell holds, with or without a status change, and refuses,
  writing nothing, a file that does not claim the criterion, a row that is not `tested` or `manual`, and a table without
  the column; without it, a cell that names a claiming file is kept, and the reply names the other files that
  claim the row".
- `docs/runbooks/manual-mode/criterion-set.md` step 3: the choice, the keep rule, several claimants. Then stitch.
- `FRAMEWORK.md` §8.0.2, the Criteria row: `criterion.set(id, status, text, source, claimed_by)`.
- `RELEASE-NOTES.md`: one line, no upgrade step.

**Conflicts:** CE-349 and CE-340 edit `guards.py`, but nothing in their stated scope touches `claim_sites`. If CE-349 lets a
criterion's source be a words record, it changes `guards.py::source_problems` and the source half of
`_criterion_checks`; this changes the claim half. `cli.py` and `CALLS`: as for CE-329.

## Order and gate

One builder, in sequence: tasks 2 to 4 share `working.py`, and 3 and 4 share `ops.py`, `cli.py` and
`tests/test_mcp.py`. For each commit run `context-engine gate run --tests <changed tests>`; for 3 and 4 add
`tests/test_manual_mode.py tests/test_kit.py tests/test_mcp.py`. The whole gate is CI's. Stopping after any commit
leaves a complete tree.

## Not read

- The feedback entries in the zanzibar, python-peass and intervals repos that these tasks came from (DEC-468: those
  repos are busy). The tasks' own summaries were used, and CE-329's fault was reproduced here.
- The running lanes' own code. The conflicts above come from the lanes' stated scope. When this was written
  only CE-344 had a worktree, and it had no commits of its own yet.

## Open calls

None for the owner. One to name in the digest: CE-321 is built as a clearer refusal, not the default its title asks for,
because a wrong actor on a stamped decision cannot be corrected. Changing to the default later is a few lines.
