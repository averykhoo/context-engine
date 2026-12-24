FROZEN: copied from .scratch/ce-237-related/ce278-verify.md on 2026-12-24, cut for a public repo.

# CE-278 independent verification (claude-opus-5-5, 2026-12-09, session 2026-12-09b)

Scope: the uncommitted builder diff (13 files) for `record amend --speaker owner`, checked against DEC-420 (ASK-65 option 1), DEC-377 and CE-278.
Method: the builder's files went to `.scratch/ce-237-related/ce278-verify-backup/` (plus `builder.diff`). Every sabotage and probe ran in a throwaway `git clone` in `$TEMP/ce278-verify`, with the builder files copied over it and `PYTHONPATH=<clone>/src`. `context_engine.__file__` was confirmed to load from the clone. Each run used a fresh `PYTHONPYCACHEPREFIX`. Nothing in the live tree was touched. I did not run the full gate.

## Checks

| check | result | evidence |
|---|---|---|
| Entry shape matches DEC-420 option 1 | PASS | `store.py::amended` keeps `- **<key> (<agent actor>):**` and writes `okf.spoken_lead(who)` = `owner's words (by owner): `. `Store.amend` logs `speaker` on the `amend` op line. Test `test_an_owner_spoken_amendment_keeps_the_recorder_gets_a_lead_and_is_not_held_back` asserts the exact line. |
| Speaker validated, no typed lead | PASS | `working.py::Engine.amend` accepts only `owner` or `human:<id>` (`G.CONFIRM_BY_RE`). It refuses text that already opens with the lead. CLI `--speaker` returns exit 2 for a bad value. |
| An agent cannot forge the lead by hand | PASS (new entries) | `guards.py::spoken_entries` (G-D10) needs one `amend` op line per entry with the same id, session, actor and speaker. Probes: a forged lead on an agent entry is red. A CRLF file with a forged lead is red. A lead copied to another record is red. A lead under a second `## Amendments` heading is red. A double space after the header is not exempt, so it is held back. |
| `accept --owners` does not hold back a spoken entry | PASS | `decisions.py::hand_amendments` exempts `okf.SPOKEN_LEAD_RE`. The test asserts that A is ACCEPTED and B is held. |
| The close digest lists every `--speaker` entry | PASS | `working.py::Engine.session_close` runs `count_spoken`. It refuses a summary that does not quote the words and writes the `spoken: N: ids` receipt (`ledger.py::RECEIPTS`). Helper: `_spoken_this_session`. |
| FRAMEWORK §6.2 and §6.5 wording | PASS (one minor gap, F3) | §6.2 item 1 and §6.5 (`accept --owners`) are amended, and G-D10 gained the spoken-entry sentence. |
| Both manual-mode.md copies byte-equal | PASS | `cmp docs/runbooks/manual-mode.md src/context_engine/kit/docs/runbooks/manual-mode.md` gives exit 0. |
| Lint on the clone with the builder diff | PASS | `python -m context_engine lint` gives exit 0, `lint: clean`. |
| The 5 new tests, baseline | PASS | 5 passed, exit 0. |

## Sabotages I re-ran (7; all red for the right reason, each restored and checked with cmp against the backup)
Log: `.scratch/ce-237-related/ce278-verify-run/sab.log`. Scripts: `run.sh` and `sab.sh` in the same folder.
1. Removed the `SPOKEN_LEAD_RE` exemption in `decisions.py::hand_amendments`. Red: `test_an_owner_spoken_amendment_..._not_held_back` (hand_amendments was not empty).
2. Removed `spoken_entries(e)` from `guards.py::lint`. Red: `test_lint_fails_an_owner_words_lead_with_no_op_line` (0 == 1).
3. Removed the `count_spoken()` call in `session_close`. Red: `test_the_close_quotes_every_owner_spoken_amendment_made_this_session` (DID NOT RAISE).
4. Removed the speaker validation in `Engine.amend` (`if False:`). Red: `test_a_human_speaker_..._refused_writing_nothing` and `test_the_cli_takes_speaker`.
5. (new, mine) `spoken_entries` no longer consumes an op line (`used[k] += 1` changed to `pass`). Red: `test_lint_fails_...` (1 == 2: the copied entry no longer caught).
6. (new, mine) The digest never asks for the quote (`if False]`). Red: `test_the_close_quotes_...` (DID NOT RAISE).
7. Dropped `speaker` from the op line in `store.py`. Red: 3 tests (KeyError `speaker`, G-D10 on a valid entry, close DID NOT RAISE).

## Findings (none blocks the spec as DEC-420 words it; the coordinator decides)
- **F1 (moderate, a gap in the new mechanism):** lint checks the lead but not the words under it. An agent can hand-edit the words of a legitimate `owner's words (by owner):` entry, or add an indented continuation line ("Agent decision: ..."). `hand_amendments` still returns `[]`, so `accept --owners` treats that text as owner-covered, and lint stays green. Probes P1 and P2 confirmed both. The digest reads the words back only at the same session's close, so an edit made in a later session is never seen. `waived:` entries avoid this because their op line carries `text`. Suggested follow-up: put the words, or their sha, on the `amend` op line and have `spoken_entries` compare them.
- **F2 (pre-existing, DEC-377, outside the CE-278 diff):** a hand-written entry whose header actor is `owner` (`- **k (owner):** ...`) is exempted by `OWNERS_OWN_RE` in `hand_amendments`, and no guard asks for its op line (probe P3: exempt, lint green). This forge is easier than forging the lead, so the new G-D10 check alone does not close the forging route. It is worth a task: the same op-line check for owner-actor amendment headers.
- **F3 (minor, docs):** the FRAMEWORK §5.6 digest bullet list does not mention owner-spoken amendments, and the §6.3 receipt list does not name `spoken:`. The `accepted`, `granted` and `decided` receipts are also missing from §6.3, so that part was already incomplete before this diff. §6.2 does say "the close digest quotes it".
- **F4 (residual, by design):** `--speaker owner` is the caller's word, like `confirm --by owner`. The only check is the close-digest quote. A session that is abandoned rather than closed never shows it.

## Restoration
The live tree was never modified. `git diff` after the work is byte-equal to `ce278-verify-backup/builder.diff` (cmp gives exit 0), and `git status` shows the same 13 builder files. The temp clone is deleted. I committed nothing, wrote no records and ran no engine write op.

VERDICT: PASS (with findings F1 to F4; F1 and F2 are recommended follow-ups, not blockers under DEC-420's wording)
