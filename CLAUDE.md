# context-engine: contract

<!-- context-engine kit 0.7 begin -->
framework: 0.7

This repo runs the context-engineering framework through `context-engine`. Its rules are the file
imported on the next line, which the framework owns: an upgrade replaces it whole, so it is never
edited here, and this repo's own rules go in this file, outside these markers. If those rules are
not in your context, read that file; if it is missing, run the engine's lint
(`<engine-python> -m context_engine lint`), which names the fix.

@docs/framework/contract.md
<!-- context-engine kit 0.7 end -->

This repo builds the record engine specified in `docs/framework/FRAMEWORK.md` (§8.0), and runs that framework on
itself **through the engine** since 2026-10-08f (CE-8); manual mode is the fallback (US-11). This file holds only what is
durable, and as little as possible of what the imported contract says: this repo's own values and rules, and where it
narrows them.

## Where things live

The map is `[[routes]]` in `context.toml`; lint (G-R1) fails if a routed path disappears. In short: the spec is
`docs/framework/FRAMEWORK.md`; owner words are `docs/words/` and decisions `docs/decisions/`, both append-only; stories
(`docs/stories/`) are agents' statements that cite them; the board is `tasks/`; the ledger and op log are `docs/ledger/`;
`docs/runbooks/procedures.md` and `docs/runbooks/manual-mode/` (every operation by hand) are copies of the kit's
(`src/context_engine/kit/docs/runbooks/`), kept byte-equal by the gate.

**Id prefixes** (zero collisions on 2026-10-08, DEC-7): tasks `CE-n`, decisions `DEC-n`, owner's words `SAID-n`, stories
`US-n`, criteria `AC-n`, owner questions `ASK-n`, residual-risk register entries `INV-n` (DEC-27), batons `BTN-n`, pause
records `PAU-n`, goals `G-n`. OKF reserves `status`: use `state`, `decision_status`, `story_status`, `charter_status`.

## Environment

- Interpreter (`<interpreter>` here, `<engine-python>` in the contract):
  `C:/Users/user/anaconda3/envs/context-engine/python.exe` on the owner's PC (Python 3.12),
  `~/.venvs/context-engine/bin/python` in a cloud session. The `context-engine` script is not on PATH.
- Install for development: `<interpreter> -m pip install -e ".[dev]"`.
- **The engine is pointed at a repo, never installed into a target repo's environment** (DEC-1).
- `CE_ACTOR` is `claude-code/<model-id>`.
- **The plugin** is this repo's own `plugin/`, installed at local scope (DEC-360, CE-261). Add no second orient hook.

## Gate

`<interpreter> -m pytest -q` from the repo root (the procedures' `<gate>`); it runs `context-engine lint` on this repo's
records too (AC-23). Run it as `context-engine gate run` (CE-78). A commit touching the `code` scope (every file
`[gate.scopes.code]` does not exclude: `plugin/`, `tools/` and `context.toml` too) needs `gate run --tests <changed
tests>` green (minutes; DEC-428, CE-306) or a whole run. `tests/conftest.py` fails any test but the
`readers` that reads a file outside the `code` scope (`[gate]` in `context.toml`).

`[gate.ci]` makes CI (`.github/workflows/gate.yml`) the whole gate here (DEC-458, CE-339): on a `ci/**` push, Linux and
Windows, Python 3.12 (the `requires-python` floor), `pip install -e ".[dev]"`, 4 chunks (`tools/ci_chunks.py`), `lint`,
`plugin`, a `gate` job; `tests/test_ci.py` pins it to this section and `pyproject.toml`. A red CI run is a red gate.
**To push:** HEAD to `ci/<sha>` with a CI watcher (DEC-464: no local whole run); once `gate status --require code+push
--rev <sha>` is green (it reads CI) and the owner has said yes to `main` (DEC-22), `git push origin <sha>:main`
(fast-forward), then delete the branch. Without `[gate.ci]`, a whole `gate run` is the push gate, then
`tools/linux_gate.py <sha>` by hand (DEC-20). A gate longer than an agent runs `--detach` (fan-out.md § Long gates).

## Sabotage rule (owner mandate, DEC-11)

**No test or guard is believed until it has been seen to fail.** For every new test, guard or refusal, follow
`docs/runbooks/sabotage.md`: break what it protects, watch it go red for the right reason, restore, and record it in the
commit message as `Sabotage: <what was broken> -> <test> red`. A criterion moves to `tested` only after its claiming test
was sabotaged. Once G-T5 (mutation per criterion, CE-34) exists, this hand step is its fallback.

**Run every scripted sabotage with a fresh bytecode cache** (`PYTHONPYCACHEPREFIX=<new temp dir>`, as
`tools/sabotage_ce2.py` does), or a stale `.pyc` can pass it: a false green (that runbook's § Traps).

## Procedures (FRAMEWORK §6, through `context-engine`)

The steps are in `docs/runbooks/procedures.md`, and only there. **When the engine errors or refuses what it should
allow, do that step by hand, then fix the engine**: this repo's own engine trouble is a board task, never an issue.
This repo's values:

- Owner intent (procedures § Intake): `context-engine record new words "<title>" --file <words.md>
  --set actor=owner --set date=<today>`, then `record new story "<title>" --body "<statement>"
  --set "actor=agent (<you>)" --set date=<today> --set story_status=live --set goals=[G..] --set words=[SAID-n]`;
  `record new decision "<title>" --file <words.md> --set actor=owner`, or `context-engine ask answer ASK-n
  --file <words.md> --title "<decision title>"`. Write the words file with the Write tool (heredocs mangle backslashes here).
- Session start, after housekeeping: read new GitHub issues as `docs/feedback-issues.md` says.
- Clean close: HANDOFF keeps no copy of the board. `session close` takes one `--summary` per line of the digest, at
  most 7. A push to `main` comes after the close (US-25).

## Rules

- **Never run `context-engine init` here** (it holds the kit's sources).
- **Subagent tiers** (DEC-45, DEC-326, DEC-369): least haiku (watchers, polls); reading sonnet, the default (task owner,
  census, a diff review under the size floor, DEC-173, code an opus planner pinned); most opus (planner, verifier,
  adversarial review, every fix after the 2nd FAIL). Each plugin agent names its model. A planner's non-empty
  `## Open calls` go to one capped fable reader, logged `escalated: planner->fable`. When `fable` is really necessary,
  minimize its cost (DEC-18).
- **Commits** (DEC-22): commit whenever progress is made, on a green gate unless a really huge change cannot be split.
  One task per commit, its id leading the title (`CE-n: what changed`); a commit serving no task has a plain title.
  Small tasks may go together: gate green over all, then one commit per task by path (a shared file goes with whichever
  fits best). `Closes: CE-n` goes on `task close`'s commit, after the work's (CE-45). A plain `git commit -o` takes a
  `code` path only on a green `gate status --require code`.
- Re-run `git status` and `git log -3` right before editing HANDOFF or the ledger and before committing: sessions here
  may run concurrently.
- Frozen provenance is never edited (`context-engine routes`), nor a words record's or decision's text above
  `## Amendments`. Lint catches most hand edits of what an operation owns; the rest is in
  `docs/runbooks/manual-mode/common.md` § What every write does.
- A story is replaced in place, by hand: here this overrides the contract's rule on a story's text.
- `spike/` holds probes, kept as evidence; their findings are in `spike/FINDINGS.md`.
- Cite code as `file::symbol`, never by line number; grep that a symbol exists before citing it.
- **Keep `FRAMEWORK.md` current as we build** (DEC-19, §6.12): change in place; archive to `FRAMEWORK-v<version>.md` only
  what the future must reference. Every programmatic process has a by-hand fallback in a runbook (DEC-20, P16).
