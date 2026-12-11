# ASK-73 build design (claude-fable-5-2, 2026-12-11b)

FROZEN 2026-12-11 (session 2026-12-11b). Agent design for CE-309 (DEC-435), transcribed from .scratch/2026-12-11b/ask73-design.md; not owner words.

Settled; no open calls. Read: working.py, gate.py, config.py, ledger.py, context.toml, procedures.md, gate.md. Nothing was run but greps and `task show`.

## Task

**Title:** `session close` checks a stated gate tier against the run ledger; orient shows the tier and the closes since the last whole-green.
**Brief:** ASK-73 option B (owner, 2026-12-11): a close needs what a commit needs, says which tier ran, and the push keeps the whole gate.

## 1. Receipt grammar

`--guards "<tier>: <result>[; <other clauses>]"`. The tier opens the receipt, lowercase:

| tier | result must | example |
|---|---|---|
| `whole` | match `[working] gate_receipt` | `whole: 2431 passed in 3310s; lint: ok` |
| `targeted` | match it | `targeted: 212 passed in 95s; lint: ok` |
| `red` | name the failing tests in its first clause (up to `;`) | `red: 2 failed, tests/test_x.py::test_a, ::test_b` |
| `partial` | say what was not run and why | `partial: not run on the current code, <why>` |
| `not run` | as today (`^\s*not run\b`) | `not run: records only; lint: ok` |

- New `ledger.py::TIER_RE` and `ledger.py::tier(receipt) -> str | None`. **`config.py::GATE_RECEIPT` and the kit template stay byte-identical** (AC-32's pin holds): the regex still says what a result line looks like, and is applied only to `whole`/`targeted`. Tiers are framework vocabulary, not repo config.
- Tiers are enforced when `gate_receipt` is non-empty and `[gate] require` is set; otherwise today's behaviour.
- The engine appends `; whole gate last green at <id> (commit <head12>, <started>)` to every such close. A receipt that already holds that phrase is refused.
- New `[working] whole_gate_every = 5` (0 is off) in `config.py::Working` and the kit template.

## 2. The check (`working.py::session_close`, after `_gate_receipt_problem`, before any write)

`here` is the `require` scope's id (`gate.py::scope_id`). **`code`, never `code+readers`**, for the reason `gate.py::check_commit` gives: every engine write, the close's own included, moves the readers' id. Readers stay step 7 (CE-298).

New `gate.py::tier_here(rows, gate, key, here)`:
- `whole` when `covered(...)[0]`;
- else `targeted` when `tests_covering(...)` (no parts);
- else `red` when the newest row naming `here` in `scopes` or `tested` is FAILED;
- else `none`.

The claim must equal it: `whole`=whole, `targeted`=targeted, `red`=red, `partial`=none. A mismatch is refused, and the remedy names the true tier and the command (`gate run --tests <tests>` or `gate run`).

`not run` is refused when a commit carrying `Session: <key>` (the `git log --grep` the session-evidence code in working.py already runs) touched a file in the scope. Remedy: run `--tests` and close `targeted`, or close `partial: not run, <why>`. So a session that changed code and ran no gate closes `partial`. Uncommitted scope files (`gate.py::_dirty_in`) only add a WARNING line to the reply: they may be another session's.

Update `tests_covering`'s docstring ("no ... close ... asks it") and `_gate_receipt_problem`'s "Not checked".

## 3. Red, partial, the count

- `red`/`partial`: refused unless (a) one `--owed` line contains the first clause, whitespace-collapsed, and (b) an open baton of this session has a title starting `whole gate`. Remedy prints `context-engine baton add "whole gate: <clause>" "<why>"`. The close writes no baton itself (no nested milestone).
- Count = close entries, newest first, with tier `targeted`/`red`/`partial`, stopping at a `whole` close or a tier-less one (legacy: closed under the whole-gate rule). `not run` is skipped. **Source: the session ledger's `guards:` lines**; the run ledger is gitignored and per checkout (gate.py module docstring).
- A `targeted` close that brings the count to `whole_gate_every` needs the same baton. The next session does it first: `gate run --detach`, close `whole`.
- Orient: `working.py::follows_lines` gains `- gate: closed <tier>; <n> code closes since the last whole-green close (<key>); whole gate last green at <id> (commit <sha>)`, so Follows, Continues and Last close all show it. The baton reaches the must-act section through `carried_lines`, unchanged.

## 4. Baseline fields

- **Blame:** new `gate.py::last_whole_green(rows, gate, key)`: the newest id `covered` holds green, with its row's `head` and `started`. On a `whole` close it is `here`. With none in the run ledger, carry the previous close's phrase; else `unknown`.
- **Test baseline:** gate.md § Test baselines reads the newest close whose receipt opens `whole:` (a tier-less older one counts). No engine reader exists.

## 5. Prose

- procedures § Clean close: step 2 (run `--tests` or the whole gate; write the tier; red/partial need the owed line and the baton); step 7 ("green means step 2's run still covers" becomes the tier wording).
- gate.md: the `--tests` row, § Test baselines, one blame line. It is 7964 of 8000 bytes: raise `max_bytes` in `context.toml` with a dated MEASURED provenance; edit the kit copy (byte-equal).
- FRAMEWORK §6.3 item 2 and §8.5 G-V1; `cli.py` `--guards` help; manual-mode § session close: tier from `gate status`, baseline copied from the previous close, count by `grep "  - guards:"`.
- **Waits for 0.7 (ASK-67):** `kit/contract.md` § Gate. Do not touch it (G-D0).

## 6. Order

Three tasks, in sequence, one agent at a time (all touch `session_close` and step 7):
1. **CE-297 first.** `[working] register` is `src/context_engine/REGISTER.md`, inside `code`: a task close with an INV entry moves the id after the `--tests` run, so every such session would be refused `targeted`.
2. This task.
3. **CE-298**, on the settled step 7. This puts a new task ahead of NOW: a rerank, cheap to undo.

## 7. Tests, each with a sabotage row

| refusal or behaviour | sabotage |
|---|---|
| tier-less receipt refused under `[gate] require` | drop the tier check |
| `whole` claimed on a targeted-only id | make `tier_here` return the claim |
| `targeted` claimed after the code id moved | compare against the row's id, not `here` |
| `not run` with a session commit in scope | return no commits |
| `red` without the owed line; without the baton | drop each check (two rows) |
| 5th targeted close without the baton | set the threshold test to `>` |
| count stops at `whole`, skips `not run` | count every close |
| engine-written baseline; carried when the run ledger is empty | write `unknown` always |
| refused close writes nothing | move the check after the first write |

Fresh `PYTHONPYCACHEPREFIX` per sabotage.

## 8. Acceptance criteria

1. With `[gate] require` set, `session close` refuses a `guards` receipt that does not open with `whole`, `targeted`, `red`, `partial` or `not run`.
2. It refuses a tier the run ledger does not bear out on the required scope's current id, and names the true tier.
3. It refuses `not run` when the session committed a file in that scope.
4. A `red` or `partial` close, and a `targeted` close reaching `whole_gate_every`, is refused without its `Still owed` line or its `whole gate` baton.
5. Every such close's receipt ends with the last whole-green id, written by the engine.
6. Orient shows the last close's tier, the count of code closes since the last whole-green close, and that id.

## Not checked by this design

- A hand-written tier-less close hides debt from the count (lint G-W6 stays as it is, so an upgrade is not born red). Register it as an INV entry.
- Whether `hk run close` inside the close writes a file in `code`; the builder checks before relying on §2.
- `procedures.md`'s byte cap.

## Open calls

None.
