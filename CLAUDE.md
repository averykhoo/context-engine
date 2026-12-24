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

Engine mode since 2026-10-08f (CE-8); manual mode is the fallback (US-11).

This repo builds the record engine specified in `docs/framework/FRAMEWORK.md` (§8.0), and runs
that framework on itself **through the engine** (`context-engine`). What is true now and what is next live in
`HANDOFF.md`; this file holds only what is durable.

## Where things live

The routing table is `[[routes]]` in `context.toml`; print it with `context-engine routes`. Lint (G-R1) fails
if a routed path disappears. Record kinds, their directories and schemas are `[kinds.*]` in the
same file. In short: the spec is `docs/framework/FRAMEWORK.md`; owner words are `docs/words/` and
decisions (`docs/decisions/`), both append-only; stories (`docs/stories/`) are agents' statements
that cite them; the board is `tasks/`;
the ledger and op log are `docs/ledger/`; `docs/runbooks/procedures.md` gives every
procedure's steps in order and `docs/runbooks/manual-mode/` does every `context-engine`
operation by hand; both are copies of the kit's (`src/context_engine/kit/docs/runbooks/`), kept
byte-equal by the gate.

**Id prefixes** (zero collisions on 2026-10-08, DEC-7): tasks `CE-n`, decisions `DEC-n`,
owner's words `SAID-n`, stories `US-n`, criteria `AC-n`, owner questions `ASK-n`, residual-risk register entries
`INV-n` (DEC-27), batons `BTN-n`, pause records `PAU-n`, goals `G-n`. Never reuse or renumber an id.
OKF reserves `status`: use `state`, `decision_status`, `story_status`, `charter_status`.

## Environment

- Interpreter: `C:/Users/user/anaconda3/envs/context-engine/python.exe` (Python 3.12).
- Install for development: `<interpreter> -m pip install -e ".[dev]"`.
- **The engine runs from its own env and is pointed at a repo; it is never installed into a
  target repo's environment** (DEC-1).
- **`context-engine` below means `<interpreter> -m context_engine`** (the `context-engine` script is not on PATH). Set
  `CE_ACTOR=claude-code/<model-id>` and `CE_SESSION=<key>` in every command: shell state does
  not persist between tool calls.
- **The plugin** (`plugin/`, DEC-360) is installed here at local scope: it brings the orient hook,
  the `worker` hook and the MCP server (`mcp__plugin_context-engine_engine__<group>_<verb>`;
  call `session_start(actor=...)` first). Add no second orient hook or `claude mcp add` server
  beside it. If it is missing, use the CLI and ask the owner to run `claude plugin install
  context-engine@context-engine --scope local` and restart (CE-261, kit README § Claude Code plugin).

## Gate

`<interpreter> -m pytest -q` from the repo root; it runs `context-engine lint` on this repo's records too (AC-23). Run it
as `context-engine gate run` (CE-78: `[gate]` in `context.toml`), which records the result against the `code` scope's
content id. A commit touching `src/` or `tests/` needs `gate run --tests <changed tests>` green (plus the readers,
minutes; DEC-428, CE-306) or a whole run; the whole gate runs at a batch's end and when a change outgrows
its tests. After a hand edit outside the scope, `gate run --readers`; `tests/conftest.py` fails tests that read them.
`[gate.ci]` makes CI (`.github/workflows/gate.yml`) the whole gate here, never a workflow's existence (DEC-458, CE-339):
on a `ci/**` push, Linux and Windows, Python 3.12 (the `requires-python` floor), `pip install -e ".[dev]"`, 4 chunks
(`tools/ci_chunks.py`), `lint`, one `gate` job; `tests/test_ci.py` pins it to this section and `pyproject.toml`. **To
push:** HEAD to `ci/<sha>` with a CI watcher (DEC-464: no local whole run); once `gate status --require code+push --rev
<sha>` is green (it reads CI), `git push origin <sha>:main` (fast-forward), then delete the branch. A red CI run is a
red gate. Without `[gate.ci]` (limited minutes) CI is a partial check: a whole `gate run` is the push gate, then
`tools/linux_gate.py <sha>` by hand (DEC-20). A gate longer than an agent runs `--detach` (fan-out.md § Long gates).

## Sabotage rule (owner mandate, DEC-11)

**No test or guard is believed until it has been seen to fail.** For every new test, guard or
refusal: break what it protects (edit the code, corrupt the fixture, drop the check), run it and
watch it go red for the right reason, then restore. Record it in the commit message as
`Sabotage: <what was broken> -> <test> red`. A criterion moves to `tested` only after its
claiming test was sabotaged. When G-T5 (mutation per criterion, CE-34) exists, it does this
mechanically and this hand step becomes its fallback.

**Run every scripted sabotage with a fresh bytecode cache** (`PYTHONPYCACHEPREFIX=<new temp
dir>`, as `tools/sabotage_ce2.py` does). Python trusts a `.pyc` whose source has the same size
and the same mtime second, so a same-length sabotage written right after a restore runs the
old code and passes: a false green, seen 2026-10-08d.

## Procedures (FRAMEWORK §6, through `context-engine`)

**Session start:** as the contract says, in the order `docs/runbooks/procedures.md` gives: the hook
prints orient, a session that already holds a key keeps it, otherwise `context-engine session start`.

**Every procedure's steps, in order, are in `docs/runbooks/procedures.md`, and only there**:
intake, clean close, pause, resume, push and CI, bootstrap, reconciling foreign commits,
housekeeping. Each step gives its `context-engine` command, its by-hand step in
`docs/runbooks/manual-mode/`, and why it is done. **When `context-engine` errors or refuses
something it should allow, do that step by hand from the runbooks, then fix the engine**
(common.md § When the engine and this runbook disagree). A refusal with a sensible remedy is
not an error: follow the remedy.

This repo's values for those steps:
- `<gate>` is `<interpreter> -m pytest -q` (§ Gate above); lint runs inside it.
- Owner intent (procedures § Intake): `context-engine record new words "<title>" --file <words.md>
  --set actor=owner --set date=<today>`, then `record new story "<title>" --body "<statement>"
  --set "actor=agent (<you>)" --set date=<today> --set story_status=live --set goals=[G..] --set words=[SAID-n]`;
  `record new decision "<title>" --file <words.md> --set actor=owner`
  (born ACCEPTED, CE-187), or `context-engine ask answer ASK-n --file <words.md> --title
  "<decision title>"`. Write owner words to a file with the Write tool (heredocs mangle backslashes here).
- Clean close: `context-engine task list` is the board; HANDOFF keeps no copy. `session close`
  takes one `--summary` per line of the digest, at most 7. **Push a branch without asking (DEC-470);
  ask before `main`, a tag or a release, on a green gate** (DEC-22), after the close (US-25). Every push: a CI watcher.

## Rules

- **Never run `context-engine init` here** (it holds the kit's sources). Close eagerly, without asking (DEC-31).
- **Coordinator** (DEC-16, DEC-44, DEC-60; contract § Rules): every task above the size floor (FRAMEWORK §6.6,
  DEC-173) to an ultracode subagent; checks and verification to agents.
  Tiers (DEC-45, DEC-326, DEC-369): least haiku (watchers, polls); reading sonnet, the default (task owner,
  census, a diff review under the floor, code an opus planner pinned); most opus (planner, verifier, adversarial
  review, every fix after the 2nd FAIL). Each plugin agent names its model. A planner's non-empty `## Open calls`
  go to one capped fable reader, logged `escalated: planner->fable`.
- Commit by path through `context-engine commit <paths> -m ...` (a plain `git commit -o` only for paths no uncommitted op
  line names, and for a `code` path only on a green `gate status --require code`); never `git add -A`, never `git stash`.
- **Commits** (DEC-22): commit whenever progress is made, on a green gate unless a really huge
  change cannot be split. One task per commit, its id leading the title (`CE-n: what changed`);
  a commit serving no task has a plain title. Small tasks may be done together: gate green over
  all, then one commit per task by path (a shared file goes with whichever task
  fits best). Every agent commit ends in one trailer paragraph, `Session: <key>` and `Co-Authored-By:`
  with no blank line between (CE-64). `Closes: CE-n` goes on `task close`'s commit, after the work's (CE-45).
- Re-run `git status` and `git log -3` right before editing HANDOFF or the ledger and before
  committing: sessions here may run concurrently.
- Frozen provenance is never edited (`context-engine routes`).
- Never hand-edit what an operation owns: `body_sha`, `type`, `id`, a board item's `state`,
  `status`, `pri`, `deps`, `moved`, `updated`; a words record's or decision's text above
  `## Amendments`. Lint catches most of it; the rest is in the runbook's "What every write does".
- `spike/` holds probes, kept as evidence; their findings are in the spec.
- Cite code as `file::symbol`, never by line number; grep that a symbol exists before citing it.
- **No `fable` subagents** unless the owner asks or it is really necessary; never fan out with
  it; when necessary, minimize its cost (DEC-18, FRAMEWORK §6.6).
- **Keep `FRAMEWORK.md` current as we build** (DEC-19, §6.12): change in place; archive to
  `FRAMEWORK-v<version>.md` only what the future must reference. Every programmatic process has
  a by-hand fallback in a runbook (DEC-20, P16).
- **After-action review** (US-12, §6.12) is an open idea, not built: if a session has a note on
  what worked or could improve, put it in the ledger `summary:` for now.
