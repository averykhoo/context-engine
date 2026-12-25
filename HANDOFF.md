# HANDOFF

LIVING. Orientation note (FRAMEWORK §5.1). The banner holds durable lines only, replaced when one changes;
no session history here (that is `docs/ledger/session-log.md`). The banner carries exactly one session key.

## Banner (2026-12-25a)

- **This repo builds the whole framework** (`docs/framework/FRAMEWORK.md`) to deploy across the owner's repos (DEC-10); the
  record engine (§8.0) runs this repo's own records, and the repo dogfoods the framework as it is built (DEC-35).
- **This banner holds durable lines only** (DEC-163): orient generates the board, the asks, the open sessions, the
  push state and the last close's digest. A close keeps the banner unless one of these lines changes.
- **Token stats:** before a cloud session ends (its logs go with the container), run `tools/token_days.py` and append the rows
  to "Daily log" in the owner's private Google sheet "Claude Code token stats" (CE-380's Log); no numbers in this public repo.
- **Records site:** https://averykhoo.github.io/context-engine/, built by `.github/workflows/pages.yml` (`site build`, DEC-159).
- **The MCP server runs stale code after an engine change:** use the CLI, and ask the owner to restart Claude Code.
- **Lesson (2026-11-02a..2026-12-01b):** a task runs as one workflow: an opus planner, a sonnet builder, an independent
  opus verifier, fix rounds until PASS, then the push and a CI watcher; under DEC-173's size floor the coordinator edits
  directly. Models come from each agent definition's `model:` (DEC-369): worker, builder, lead and reader sonnet,
  verifier opus until measured, watcher haiku. A planner's non-empty `## Open calls` goes to one capped fable reader; a
  builder fix after 2 FAILs runs on opus; log each as a task comment starting `escalated:`.
- **The top-level session coordinates (DEC-44, DEC-60):** every task above the size floor goes through subagents that persist
  to files; checks and verification go to agents; the top level keeps owner words, the final call on a verifier's report, and
  trivial bookkeeping.
- **Every push: lint and the fast checks, then `ci/<sha>` with a CI watcher; CI is the whole gate (`[gate.ci]`, DEC-464).**
- **The engine commits at milestones (DEC-36);** commit your own work with `context-engine commit <paths> -m`;
  close a task after its work is committed (`task close` carries `Closes:`).
- **Trailers (DEC-171, DEC-172):** every engine commit writes `Session:` and `Co-Authored-By:` (named from
  `CE_ACTOR`'s model; `--co-author`/`--model` or `CE_CO_AUTHOR` override) in one last paragraph; do not add them by hand.
- **Procedures: `docs/runbooks/procedures.md`**, by hand in `manual-mode.md`; when the engine errors, do it by hand (US-11).
- **CRLF:** merge with `git -c core.autocrlf=false`; kit copies must stay LF and byte-equal.
- **Owner rules:** `fable` only when asked (DEC-18); every process has a by-hand fallback (DEC-20). **The repo is PUBLIC:
  push a branch without asking (DEC-470); ask before `main`, a tag or a release, on a green gate** (DEC-22). Close
  eagerly, in the turn the last task finishes; after the owner replies, start the next session with
  `session start --continues <key>` (DEC-31, DEC-163; --continues is DEC-166).

## Open batons and pause records

None.

## Next session: start here

1. `CLAUDE.md` (loads automatically): environment, gate, rules, and the procedures as `context-engine` commands.
2. The `SessionStart` hook prints `context-engine orient` (the banner, batons, open sessions, the
   NEXT tier, questions to raise and the top item, under 6000 bytes); then `context-engine session
   start`, in the order `docs/runbooks/procedures.md` gives. Raise any question it lists in chat,
   one line each, then `context-engine ask raised <ids>`.
3. `context-engine task show <id>` for the top item orient names. The board is `context-engine task
   list`; this orientation note keeps no copy.
4. Read the rest of this orientation note only if needed, and say which in your ledger entry's `read:` line.

## Facts not derivable from the code (dated)

- **2026-10-08d, the CLI:** run it as `<interpreter> -m context_engine ...`; the script (named `context-engine`
  since 2026-10-09a, DEC-15; `ce` before) lands in the env's `Scripts/`, which is not on PATH. Set `CE_ACTOR=claude-code/<model-id>` and
  `CE_SESSION=<key>` for a session's writes.
- **2026-10-08d, `tools/sabotage_ce1.py` no longer runs:** CE-2 rewrote `Store.set`, so its AC-9
  row's pattern stops matching (by design). Its 13 red results stand as CE-1's evidence; G-T5 (CE-34, split
  out of CE-14) replaces both tables.
- **2026-10-08f, git checks committed files out with CRLF here** (autocrlf). The engine keeps
  each file's endings, but a script that string-matches source must normalise first, as
  `tools/sabotage_ce8.py` does; `tools/sabotage_ce2.py` was written before this caused trouble.

- **2026-10-08, heredocs in the Bash tool here can halve backslashes** (`"\n"` arrived as a
  newline in two Python heredocs): write probe scripts with the Write tool, as files.
- **2026-10-08, environment:** env `context-engine` has Python 3.12.15, `mcp` 2.3.0 (SDK 2.x:
  `MCPServer`, not `FastMCP`), `ruamel.yaml` 0.19.1, `pytest` 9.1.1; the package is installed
  editable. Claude Code on this machine is 2.1.280.
- **GitHub:** `averykhoo/context-engine` is PUBLIC (was private on 2026-10-08; owner, 2026-10-10); `main` tracks `origin/main`.
  `gh` is not logged in: source the token per command as global `CLAUDE.md § CI pipelines` shows.
- **2026-10-08, trial repos:** adhoc had a clean tree, 47 commits in 14 days, `CLAUDE.md`
  16,196 B, `HANDOFF.md` 28,407 B, `docs/decisions.md` 52,624 B (D-1 to D-33). intervals had 24
  uncommitted files from a live session and a 2.0.0 release pending (DEC-6).
- **2026-10-08, Remote Control spawn mode defaults to `same-dir`** (owner screenshot): spawned
  sessions share the checkout unless `--spawn=worktree` is chosen. This confirms FRAMEWORK §5.5's
  premise that a shared checkout is the normal case.
- **OKF spec** read at commit `0b87c52c6ef999286c745e19998fdfcd03d5dbee` (FRAMEWORK §9.3.1).
