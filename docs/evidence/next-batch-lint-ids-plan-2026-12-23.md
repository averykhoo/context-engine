# Plan: CE-312 then CE-313 (id shapes at write time; records and the repo's gate)

FROZEN 2026-12-24 (session 2026-12-24b): CE-312, CE-313 closed; below, the plan as it stood

ACTIVE-PLAN until its tasks close; written 2026-12-23, not started (DEC-472).

Read-only survey of 2026-12-23, main at 51e51b1e. No suite was run, only two one-off measurements
(`measure.py`, `cost.py` beside this file). Build both in one lane, CE-312 first, one commit each,
from the merged result of the running lanes. Calls marked PROVISIONAL are the planner's.

## State of the board items

- **CE-312: build, narrower than its text.** CE-183 and CE-213 already refuse an unresolved id in
  `record new`, `record amend/correct/confirm/retire`, `ask answer`, `ask decide`, `ask new`,
  `task new` and `task section` (`working.py::Engine._cites_known`, `::Engine._entry_cites_known`,
  `::Engine.new`, `::Engine.section`; tests in `tests/test_decisions.py` and `tests/test_working.py`).
  Missing: (a) `task comment`; (b) `session close`; (c) ids run together, everywhere:
  `guards.py::id_series` needs an id to stand alone, so it skips `CE-1CE-2` in silence, in lint too.
- **CE-313: build, very small.** The engine side has landed: receipts checked at the close (CE-309,
  CE-339), readers re-run by the close (CE-298), the register out of the code scope (CE-297). CE-312
  supplies the id half. Left: the rule in words, and one test that claims AC-256.

Measured on this repo (940 records; inline code, fences, quotes and history notes skipped):

| where | unresolved ids | run together |
|---|---|---|
| record bodies | 0 | 0 |
| task Logs | 1 (`ASK-113`, another repo's) | 0 |
| session ledger | 4 (the same `ASK-113`) | 0 |

So the refusal would have fired on 5 mentions in this repo's history, all of one bare foreign id, and
the new lint half turns nothing red here. `guards.py::record_ids` reads file names only;
`store.py::Store.alias_map` opens every record. Together they took 4.6 to 6.4 s on the loaded
laptop, so a comment must not call `alias_map` unless an id failed to resolve.

The zanzibar feedback entry was NOT read (DEC-468); its exact slip is known only as "a run-together
id" (CE-307's Log). If it was an id glued to a word, or by a hyphen, this plan does not catch it.

## CE-312

### Behaviour

1. **Run together** = two or more ids with nothing between them, at least one of a configured series:
   `CE-1CE-2`, `DEC-12US-3`, `AC-9CE-1`. Refused by every write that runs G-D3's twin, and failed by
   lint G-D3 at rest. Message: `line n: runs ids together: CE-1CE-2 (put a space or a comma between
   them)`. At rest too, since US-31's words are "we should use lint to catch that earlier".
2. **`task comment`** refuses an unresolved or run-together id before any byte. A `mechanical`
   comment is not checked: `hk comment` quotes commit subjects, and housekeeping must not stop on one.
3. **`session close`** refuses the same in `rows`, each `summary` line and each `owed` line, before
   any write (housekeeping's included), naming the field.
4. All of it is off when `[guards] off` names G-D3. Ids this session reserved pass
   (`Engine._cite_allow`). Inline code, fences, blockquotes and `*HISTORY —*` lines are not read.

### Rejected

- Lint over the ledger and the Logs at rest: old lines are never edited, so the 5 foreign mentions
  would be red for good.
- `<id> § <heading>` checks in comments and closes: AC-255 asks for ids only.
- An id glued to a word (`DEC-12and`, `CE-12s`): could be a plural; 0 seen. Hyphen joins
  (`CE-1-CE-5`, `CE-183-record-new`) are ranges and slugs. PROVISIONAL.
- Checking `session pause`, `task close` messages and batons: AC-255 names four ops, and a pause
  must never be blocked. PROVISIONAL.
- Checking receipts: `guards` is gate output verbatim, `asked` has its own check, `read` is not
  digest. PROVISIONAL.
- A warning instead of a refusal: AC-255 says refused, and the remedy is free (nothing was written).

### Source changes

`src/context_engine/guards.py`

- Add beside `id_series`:
  ```python
  RUN_TOGETHER_RE = re.compile(r"(?<![\w-])[A-Z]+-[0-9]+(?:[A-Z]+-[0-9]+)+")  # `CE-1CE-2`
  ANY_ID_RE = re.compile(r"[A-Z]+-[0-9]+")

  def id_problems(line, known, aliases, series, allow=frozenset()) -> list[str]:
      """The ids of ``series`` in one prose line that name no record, and ids run together (at least
      one of ``series``); inline code is not read. Not checked: an id glued to a word or by a hyphen (CE-312)."""
      bad = [f"names {c}, which is no record (cited before it was allocated, or mistyped)"
             for c in dict.fromkeys(series.findall(SPAN_RE.sub("", line)))
             if c not in known and c not in aliases and c not in allow]
      # a space for each span: the text either side of inline code is not run together
      for tok in dict.fromkeys(RUN_TOGETHER_RE.findall(SPAN_RE.sub(" ", line))):
          if any(series.fullmatch(p) for p in ANY_ID_RE.findall(tok)):
              bad.append(f"runs ids together: {tok} (put a space or a comma between them)")
      return bad
  ```
- `cite_problems`: replace its `for cited in ...` loop with
  `bad += [f"line {n}: {p}" for p in id_problems(line, known, aliases, series, allow)]`. Keep `bare`
  for the `SECTION_REF_RE` loop. The "names X, which is no record (...)" wording must not change:
  tests match it. This one edit covers lint, `record new/amend/correct/confirm/retire`,
  `ask answer/decide/new`, `task new/section` and `record waive` (a waiver can sign off a
  run-together text; no extra code).
- Add after `added_refs`:
  ```python
  def log_id_problems(e, text, allow=frozenset()) -> list[str]:
      """``id_problems`` over a text about to become a log or ledger entry, which lint does not read
      at rest, taken as `- <text>` with later lines indented (CE-312). Section citations are not checked."""
      entry = "- " + "\n  ".join(text.strip().splitlines())
      lines = [line for _, line in prose(entry, history=True)]
      known, series = record_ids(e), id_series(e)

      def run(aliases):
          return list(dict.fromkeys(p for ln in lines for p in id_problems(ln, known, aliases, series, allow)))
      return run(e.store.alias_map()) if run(()) else []  # alias_map opens every record: only when an id failed
  ```
- Docstrings: `record_refs` and `cite_problems` gain the run-together sentence.

`src/context_engine/working.py`

- Beside `CITES_REMEDY`, `LOG_CITES_REMEDY`: "a log or ledger entry is never edited: separate ids run
  together; put an id of another repo in backticks, saying which repo (a whole quote of the owner may
  go in backticks too); cite an id of this repo only once it exists or this session reserved it (`id
  reserve`). Nothing was written".
- Beside `Engine._cites_refuse`, `Engine._log_ids_known(self, texts: list[tuple[str, str]], session: str) -> None`:
  return at once if G-D3 is off; for each `(what, text)`,
  `bad = G.log_id_problems(self, text, self._cite_allow(session))`; on any,
  `raise Refusal(f"the {what} {bad[0]}" + (f" (and {len(bad) - 1} more)" if len(bad) > 1 else ""), LOG_CITES_REMEDY)`.
- `Engine.comment`: after the empty check,
  `if not mechanical: self._log_ids_known([(f"comment on {rid}", text)], session)`.
  Rewrite its docstring: record ids are checked, `file::symbol` spans still are not (CE-307).
- `Engine.session_close`: directly after the line
  `check(self.read_ledger(), self._open_entry(self.read_ledger(), key))` and before
  `banner = banner.strip()`:
  ```python
  self._log_ids_known([("close's rows", rows),
                       *((f"close's summary line {i}", s) for i, s in enumerate(summary, 1)),
                       *((f"close's Still owed line {i}", s) for i, s in enumerate(owed or [], 1))], key)
  ```
  The place matters: every older refusal still speaks first, and nothing has been written yet. Add a
  docstring paragraph.
- No change in `ops.py`, `cli.py` or `mcp.py`.

### Edge cases (test inputs)

| input | expected |
|---|---|
| comment `see ASK-99` (no such record) | refused, names ASK-99 |
| comment with `ASK-99` in backticks; comment whose second line is `> ASK-99` | written |
| comment `CE-1CE-2`, both exist | refused, names `CE-1CE-2` |
| `CE-1/CE-2`, `CE-1,CE-2`, `CE-1..2`, `CE-1-CE-2`, `CE-1-slug`, `UTF-8UTF-16` (records CE-1, CE-2 exist) | written |
| CE-1, then a backticked `x`, then CE-2, no spaces | written (the span separates) |
| `AC-9CE-1` (first series not configured) | refused |
| comment citing an id reserved by this session / by another | written / refused |
| `mechanical=True` comment with ASK-99 | written |
| G-D3 off: comment, close and body with ASK-99 and `CE-1CE-2` | written |
| close with ASK-99 in rows; in summary line 2; in owed; each alone, `housekeeping=True` | refused, field named, every file byte-equal |
| close quoting a grant whose words hold a bare foreign id, the whole quote in backticks | closes |
| `record new` and `task new` body with `CE-1CE-2` | refused; the same text written by hand: lint G-D3 red with its line |

### Tests

- `tests/test_working.py`: turn
  `test_task_comment_with_a_bare_foreign_id_is_taken_and_lint_stays_green` into
  `test_task_comment_refuses_an_id_that_is_no_record`; add
  `test_ids_run_together_are_refused_and_lint_red_at_rest` (parametrised on the table),
  `test_session_close_refuses_an_unknown_or_run_together_id_before_any_write` (parametrised over the
  field) and `test_a_mechanical_comment_is_not_checked`. Mark the first three
  `@pytest.mark.criterion("AC-255")`. Reuse `_g_d3_engine`, `started`, `task`, `receipts`, `kw`.
- `tests/test_decisions.py`: one run-together case in
  `test_record_new_refuses_a_text_citing_an_id_no_record_has_before_anything_is_written`, and one
  `ask_answer` case beside it.
- **Fixture churn, expected:** many test closes say `rows="CE-1 (closed)"` where no CE-1 exists (at
  least `tests/test_close_tier.py::_close`, `tests/test_close_readers.py`, `tests/test_gate.py`,
  `tests/test_working.py`, perhaps `tests/test_kit.py` with `TK-1`). Only in tests that fail, put the
  id in backticks inside the string; `ID_RE` still finds it, so `Engine._unsaid_tasks` is unaffected.
  Where a test asserts the rows text, change both. About 25 lines (estimate from a grep, not a run).
  Do not weaken the check to spare them.

### Sabotage (a fresh `PYTHONPYCACHEPREFIX` each time)

| break | red |
|---|---|
| the `RUN_TOGETHER_RE` loop removed from `id_problems` | run-together test, its lint half too |
| `SPAN_RE.sub(" ", ...)` made `""` in that loop | the span-separated row |
| `any(series.fullmatch...)` made `True` | the `UTF-8UTF-16` row |
| the `_log_ids_known` call dropped from `comment` | comment test |
| `if not mechanical` dropped | mechanical test |
| each of rows, summary, owed dropped from the close's list in turn | that field's case |
| the close's call moved after housekeeping | the byte-equal assertion (the fixture must owe housekeeping, else this proves nothing) |
| the G-D3-off return dropped | the off case |

### Docs

- `docs/runbooks/manual-mode/` (the source; the tool writes the kit copies): `task-comment.md` (stop on an id no record or
  alias has, or ids run together, outside inline code, fences and quotes; a mechanical one is exempt),
  `session-close.md` step 3 (the same for rows, summary and Still owed), `record-new.md`,
  `task-new.md`, `task-section.md` (add "or ids run together"), `lint-g-d.md` G-D3 (at rest). Then run
  `tools/stitch_manual_mode.py`, which generates `docs/runbooks/manual-mode.md` and mirrors it and the
  directory into the kit; `--check` must then exit 0. Never edit the stitched file or the kit copies.
- `docs/framework/FRAMEWORK.md` §8.3 G-D3: ids run together are red; `task.comment` and
  `session.close` refuse both at write time, though lint never reads those texts.
- `docs/framework/RELEASE-NOTES.md`: one entry in the open section, not a contract change, with
  `**Upgrade (at <sha>):** run lint; a G-D3 "runs ids together" red in a stamped text is signed off
  with record waive, elsewhere fixed`. `<sha>` is the CE-312 commit, so stamp it in the next commit.
- `criterion set` AC-255 to tested, after the sabotage.
- Residual for the task's close: an owner quote that holds both backticks and a bare foreign id may
  be awkward to quote in a digest (each piece outside the backticks needs its own).

## CE-313

### Behaviour

No engine code. State the rule, and pin what the engine already does:

> The engine checks its own records: `context-engine lint` at rest, and refusals before each write
> (receipts, the gate tier, id shapes). A repo's own gate does not check them again: leave the record
> paths out of its code scope and its freshness keys. A test that must read records is a reader
> (`readers`), never a reason to stale the code gate.

### Rejected

- A new lint that finds repo tests reading records: `scope_guard.py` already fails such a test at run time.
- A setting for "record paths": `[kinds.*]` and `[gate.scopes]` hold them already.
- Contract wording: the 0.7 draft's § Gate already sends readers to gate.md, and CE-330 owns that
  text. PROVISIONAL.

### Changes

- `src/context_engine/kit/docs/runbooks/gate.md`, the scoped gate table, one row. Do: "Do not re-check
  the engine's records in the repo's own gate; leave their paths out of its scope and freshness keys,
  and name a test that must read them in `readers`". Why: "lint and the write-time refusals already
  check them, and every session writes records, so such a gate goes stale on each start and close".
  Byte-equal copy to `docs/runbooks/gate.md`. The file is at 10218 of 10800 bytes: keep the row under
  450; if CE-339 or CE-340 used the room, raise `max_bytes` in `context.toml` with dated provenance.
- `docs/framework/FRAMEWORK.md` §8.5 G-V1: the same rule in one sentence, by the reader sentence.
- `docs/framework/RELEASE-NOTES.md`: one entry, no upgrade step: a repo whose gate scans records for
  receipts or id shapes may drop that scan.
- `criterion set` AC-256 to tested.

### Test

`tests/test_close_readers.py::test_a_sessions_records_never_stale_the_code_gate`,
`@pytest.mark.criterion("AC-256")`, on `_repo(tmp_path, SCOPES)`, with `_engine`, `gate_of`,
`G.run`, `G.status`, `G.read_rows`:
1. `session_start`, then `G.run` green; count the run rows.
2. `e.new("task", ...)`, `e.comment(...)`, then `session_close` with a `whole:` receipt.
3. `G.status(root, g, require="code")[0] == 0`, and no row was added.
4. A second `session_start`: the status is still 0.
5. In that session a close with a tier the run ledger does not bear out (`red: x`) and one with
   `CE-1CE-2` in the summary are each refused.
6. Edit `src/a.py`: the status is now non-zero, so the test can fail.

Sabotage: drop from the scope's `exclude` the glob covering the ledger (or the tasks) in the fixture
-> step 3 or 4 red; drop CE-312's call from `session_close` -> step 5 red.

## Likely conflicts

| lane | shared place | what to do |
|---|---|---|
| CE-339 | `Engine.session_close`, `tests/test_close_tier.py`, gate.md, FRAMEWORK §8.5 | partly on main already; insert at the anchor line named above |
| CE-344, CE-352 | `working.py`, other symbols | textual only |
| CE-349 | `guards.py`, `record new`, a new record kind | `id_series` and `record_ids` read `[kinds.*]`, so a words kind is covered; check that its write path still calls `_cites_known`, and that its directory is in the code scope's `exclude` |
| CE-330 | FRAMEWORK, RELEASE-NOTES, runbooks | put the notes in whichever section is open after the merge |
| CE-242 | RELEASE-NOTES, kit runbooks | textual only |
| CE-340 | `readers`, gate.md, `tests/test_close_readers.py` | re-read gate.md's readers rows before writing CE-313's |
| CE-307 (not running) | `Engine.comment` | can later add the `file::symbol` half to `_log_ids_known` |

## Verify

`gate run --tests` with `tests/test_working.py tests/test_decisions.py tests/test_guards.py
tests/test_close_tier.py tests/test_close_readers.py tests/test_gate.py tests/test_kit.py
tests/test_manual_mode.py`, then lint; CI does the whole run. Another test file may hold a `rows=` that
now fails: CI names it; fix it as above.

## Open calls

None. The PROVISIONAL calls above are all cheap to undo.
