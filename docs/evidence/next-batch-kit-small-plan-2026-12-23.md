# Small kit, plugin and test fixes: CE-347, CE-299, CE-246, CE-337, CE-281 (plan)

FROZEN 2026-12-27 (session 2026-12-27d): CE-347, CE-299, CE-246, CE-337, CE-281, CE-344, CE-330,
CE-242, CE-349, CE-340 closed; below, the plan as it stood

ACTIVE-PLAN until its tasks close; written 2026-12-23, not started (DEC-472).

Planner: opus, 2026-12-22d, read at `main` 51e51b1e. For one sonnet builder, in one worktree cut from `main`
AFTER the CE-344, CE-330, CE-242, CE-349 and CE-340 lanes are merged. All five are still needed: none was done
in passing. Build in the order above, one commit per task (`CE-n: ...`), each with its `Sabotage:` lines.

Rules for every task:
- The env's editable install points at the main checkout: set `PYTHONPATH=<worktree>/src` for every run.
- Do not write records (tasks, decisions, `docs/criteria.md`) in the worktree. The lead does those in the main
  checkout with engine ops; each task lists them under "Lead".
- After editing `docs/runbooks/manual-mode/*.md`, run `<interpreter> tools/stitch_manual_mode.py`. It writes
  `docs/runbooks/manual-mode.md` and the kit copies; never hand-edit those. On a merge conflict there, re-run it.
- `docs/runbooks/procedures.md` is copied byte for byte to `src/context_engine/kit/docs/runbooks/procedures.md`.
- Text in `src/context_engine/kit/`, `plugin/` and `FRAMEWORK.md` carries no `CE-n`, `DEC-n`, `US-n`, `AC-n` or
  `INV-n` (`tests/test_kit.py::leaks`).
- Sabotage with a fresh `PYTHONPYCACHEPREFIX`; see red; restore.
- Before each commit: `gate run --tests <the test files named below>`, naming every changed test file
  (`tests/conftest.py` too: `gate.py::_unnamed` refuses the commit otherwise). CI is the whole gate.

Where the lanes meet this plan:

| file | other lane | what to do |
|---|---|---|
| `tests/conftest.py` | CE-340 | see CE-347: a separate block, no shared line |
| `docs/framework/FRAMEWORK.md` § 6.6, § 6.11, § 10 | CE-330 | CE-281's edits are phrase-sized; find the phrases by grep, not by position |
| `procedures.md` | CE-330, CE-349 (Intake only) | CE-281 edits one row of § Housekeeping; CE-299 edits none |
| kit `README.md` | CE-242 (§ 4, before step 1), CE-349 | CE-337 edits § 4 step 2; CE-246 § Hook; CE-281 § Claude Code plugin |
| `RELEASE-NOTES.md`, top of the newest version | all | one bullet per task, no upgrade stamp |
| `src/context_engine/bootstrap.py` | CE-330 (kit version markers); CE-242 only imports names from it | CE-246 touches other functions |

---

## CE-347: the caller's environment never reaches a test

**Still needed.** `conftest.py::_no_machine_git_config` unsets only `CE_CO_AUTHOR`. `cli.py` takes `--session`,
`--actor` and `--agent` defaults from the environment, and `ops.py::Op.call` refuses `session_start` for any lane.
Three test files already unset some of these by hand, which is the symptom.

**Behaviour.** When `tests/conftest.py` is imported it removes the four variables that say who the caller is:
`CE_SESSION`, `CE_ACTOR`, `CE_AGENT`, `CE_CO_AUTHOR`. Every fixture of any scope and every child process is then clean.

**Rejected.**
- Clearing every `CE_*`: `CE_GATE_PART` and `CE_SCOPE_GUARD` steer `scope_guard.py::_install`, and
  CE-340 may add a variable of its own. A blanket clear would break those silently.
- An autouse fixture: it runs after session- and module-scoped fixtures, so those would still see the caller.
- Clearing in `gate.py`: a bare `pytest` would still fail.

**Change.**
1. `tests/conftest.py`: `import os`; directly after the constant `WORKER`:

       # Who is running the tests is not the tests' business (CE-347): a lead's CE_AGENT makes session_start refuse.
       # By name, never by prefix: CE_GATE_PART and CE_SCOPE_GUARD are the scope guard's.
       CALLER_ENV = ("CE_SESSION", "CE_ACTOR", "CE_AGENT", "CE_CO_AUTHOR")
       for _v in CALLER_ENV:
           os.environ.pop(_v, None)

   Delete the now redundant `monkeypatch.delenv("CE_CO_AUTHOR", ...)` line in `_no_machine_git_config`.
   Leave the `delenv` calls in `test_lanes.py`, `test_mcp.py` and `test_housekeeping.py` alone: harmless.
2. `tests/test_portability.py`, after `test_git_in_a_test_reads_no_system_or_global_config`:
   `test_the_callers_identity_never_reaches_a_test(monkeypatch)`. With monkeypatch set the four to `"x"`,
   `CE_GATE_PART` to `"p"` and `CE_SCOPE_GUARD` to `"off"`; call
   `runpy.run_path(str(Path(__file__).with_name("conftest.py")))`; assert the four are absent from `os.environ` and the
   other two are unchanged. (Tried 2026-12-23: running conftest this way works, in 0.01 s.)

**With CE-340.** CE-340 may change the `scope_guard` import line or add a hook in conftest. This block stands apart
from both, so keep both sides in a merge. If CE-340 adds an environment variable, do not add it to `CALLER_ENV`. If it
picks readers by changed file, a conftest change should count as changing every test: check that, do not assume it.

**Sabotage.** Drop `"CE_AGENT"` from the tuple -> red. Replace the loop with one that clears every `CE_` name -> red on
`CE_GATE_PART`. **By hand:** `CE_AGENT=CE-347 <python> -m pytest -q tests/test_mcp.py` fails before, passes after.

**Tests to name:** `tests/conftest.py tests/test_portability.py tests/test_mcp.py tests/test_lanes.py`.
**Docs, lead:** none.

---

## CE-299: the skills quote close-then-push, and a test pins the order

**Still needed.** CE-267 (closed) put the order in `procedures.md`. Neither skill quotes it, and no test pins it:
`test_method_runbooks.py::test_a_release_is_its_own_session_that_tags_an_older_pushed_green_commit` covers only the
release exception.

**Change.**
1. `plugin/skills/clean-close/SKILL.md`, new last list item:

       - When the owner asks for a push, the close comes first and the push carries it ... the digest says
         `push requested; CI verdict owed`, never `pushed`

2. `plugin/skills/push-and-ci/SKILL.md`: new item after "Ask the owner; ...":

       - Run § Clean close first: the push is of the close commit. ... The one exception is a release's tag

   and in the frontmatter `description`, "the owner's permission, the gate green" becomes "the owner's permission,
   the clean close first, the gate green".
3. `tests/test_plugin.py`, after `test_every_line_a_skill_adds_is_quoted_word_for_word_from_its_sections`:
   `test_the_close_comes_before_the_push_in_procedures_and_in_both_skills`. It reads the KIT copy only (in the code
   scope, so no `readers` entry is needed; `test_kit.py::test_the_kit_runbooks_are_this_repos_runbooks` ties the
   repo's copy to it):
   - `push = _section_text(KIT / "docs/runbooks/procedures.md", "Push and CI")`;
     `at = push.index("Run § Clean close first")`;
     `pushes = [m.start() for m in re.finditer("`git push", push)]`; assert `pushes` and `at < min(pushes)`;
   - assert "the close comes first and the push carries it" is in `_flat(_section_text(..., "Clean close"))`;
   - assert some item of `_bullets(...)` of clean-close contains "the close comes first and the push carries it", and
     one of push-and-ci contains "Run § Clean close first".

The existing word-for-word test checks the quotes. If CE-330 rewords those runbook lines, requote from the merged text.

**Rejected:** pinning every row's order (a harmless reorder would go red); pinning FRAMEWORK § 6.8 (prose, and it would
make the test a reader).

**Sabotage.** Move the "Run § Clean close first" row below the "Push, and note" row in the kit copy -> new test red.
Delete each skill's new item -> red (twice). Change one word of a new item -> the word-for-word test red.

**Tests to name:** `tests/test_plugin.py`. **Docs, lead:** no other doc.

---

## CE-246: `init` makes git ignore `.claude/worktrees/`

**Still needed, and wider than filed.** `bootstrap.py::_ensure_ignore` writes `settings.local.json` only, and only when
init writes the hook. The recommended install is now the plugin with `init --skip-settings`, which writes no
`.claude/.gitignore` at all, so adding a word to that one string would miss most adopters. The task's trap says to
append "as the current entry is handled", but today an existing file is never edited, only warned about.

**Behaviour (PROVISIONAL).** Every `init` run makes sure `.claude/worktrees/` is ignored:
- already ignored by the root `.gitignore` or `.claude/.gitignore`: nothing;
- `.claude/.gitignore` about to be written by this run: it gets both lines;
- the file exists: `worktrees/` is appended once, in the file's line endings, keeping every byte before it;
- the file is absent: it is created holding `worktrees/`, except when this run already warns that the file is absent
  (hook present, nothing ignoring it). That warning asks for the file; the next run appends.

No question first, as for the root `.gitignore` and `.gitattributes` lines (DEC-41, DEC-95). An upgrade's `init` run
brings the line to existing adopters.

**Rejected:** the new-file string alone (above); appending to the root `.gitignore` (the line is about `.claude/`, and
the exact-content tests of `ENGINE_IGNORE` would all move); a warning instead (every adopter nagged on every run).

**Change, `src/context_engine/bootstrap.py`.**
1. `WORKTREES_IGNORE = "worktrees/\n"` beside `SETTINGS_IGNORE`; add `SETTINGS_IGNORE` to `APPENDED`.
2. `_ignored(root, name="settings.local.json", directory=False)`: use `name` for the three literals
   (`.claude/<name>` in the root loop, `<name>` twice); after computing each `pat`, `if directory: pat = pat.rstrip("/")`.
   The `.claude` directory test stays as it is. Extend the docstring by one sentence.
3. New function after `_ensure_ignore`:

       def _plan_worktrees_ignore(root, writes, skipped, seen, labels, warnings) -> None:
           """Claude Code keeps its worktrees in ``.claude/worktrees/``, whole checkouts git would list as untracked:
           ``.claude/.gitignore`` ignores them, created or appended to on any run, the hook written or not (CE-246)."""
           if _ignored(root, "worktrees", directory=True):
               return
           if SETTINGS_IGNORE in writes:
               writes[SETTINGS_IGNORE] += WORKTREES_IGNORE
               return
           path = root / SETTINGS_IGNORE
           if path.parent.exists() and not path.parent.is_dir():
               return
           if not path.exists():
               if not any(w.startswith(f"{SETTINGS_IGNORE} is absent") for w in warnings):  # that warning asks for the file
                   writes[SETTINGS_IGNORE] = WORKTREES_IGNORE
               return
           try:
               old = path.read_bytes().decode("utf-8")
           except UnicodeDecodeError:
               return
           nl = "\r\n" if "\r\n" in old else "\n"
           writes[SETTINGS_IGNORE] = old + ("" if not old or old.endswith("\n") else nl) + WORKTREES_IGNORE.replace("\n", nl)
           seen[SETTINGS_IGNORE] = old
           labels[SETTINGS_IGNORE] = f"{SETTINGS_IGNORE} (worktrees/ appended)"
           if SETTINGS_IGNORE in skipped:
               skipped.remove(SETTINGS_IGNORE)

   Annotate it as `_plan_engine_ignore` is. Call it in `plan` right after `_plan_engine_ignore(...)`.
4. `_write`: add `SETTINGS_IGNORE: "worktrees/"` to the `what` dictionary.
5. One clause in the module docstring where it lists what init appends.

**Existing tests that change on purpose, `tests/test_kit.py`:**
- `test_init_writes_the_bootloader_the_contract_and_the_hook`: content is `settings.local.json\nworktrees/\n`.
- `test_a_rerun_finds_its_own_hook_and_a_gitignore_that_misses_the_settings_file_is_named`: bytes become
  `agents.local/\nworktrees/\n`; the `does not ignore settings.local.json` warning stays.
- `test_an_existing_settings_file_without_the_hook_refuses_showing_the_change_and_writes_nothing`: after
  `skip_settings=True` the ignore file holds only `worktrees/\n` (no `settings.local.json` line).
- `test_a_merge_writes_the_missing_gitignore_and_every_rerun_repeats_a_gitignore_that_misses_the_line`: the first
  content has both lines; `agents.local/\n` becomes `agents.local/\nworktrees/\n` and is appended once over the three
  runs; its message "never edited" becomes "gets worktrees/ once and keeps every byte". The absent-file part stands.
- `tests/test_plugin.py::test_skip_settings_writes_no_hook_when_there_is_no_settings_file`: no settings file, and the
  ignore file holds `worktrees/\n`.

If another assertion fails, check it against the four behaviour lines before changing it.

**New tests, `tests/test_kit.py`, marked `AC-57`.**
- `test_init_ignores_claude_codes_worktrees_and_leaves_a_repo_that_does`, parametrized (root `.gitignore`,
  `.claude/.gitignore`, already ignored). The left column was run through a copy of the changed `_ignored` on 2026-12-23
  and gave these answers; git's own answers were not obtained (the laptop was too loaded):

  | root | `.claude/.gitignore` | ignored |
  |---|---|---|
  | none | none | no |
  | `.claude/`; `/.claude`; `.claude/*` + `!.claude/settings.json` | none | yes |
  | `.claude/worktrees/`; `/.claude/worktrees`; `worktrees/`; `**/worktrees/` | none | yes |
  | `.claude/worktrees/*` | none | no (a harmless extra line) |
  | none | `worktrees/`; `/worktrees`; `*` + `!.gitignore` | yes |
  | none | `settings.local.json`; `# worktrees/`; `worktrees/` + `!worktrees/` | no |

  Run `init --skip-settings`. When ignored, the ignore file is unchanged (or still absent). In every row
  `_check_ignore(root, ".claude/worktrees/a/f")` is true afterwards, and a second run creates 0.
- `test_the_worktrees_line_keeps_line_endings_and_every_byte`: `b"a/\r\nb/"` -> `b"a/\r\nb/\r\nworktrees/\r\n"`;
  `b""` -> `b"worktrees/\n"`; a non-UTF-8 file is unchanged; `.claude` as a plain file does not crash `--skip-settings`.
- `test_an_appended_claude_gitignore_stays_hard_linked`: make `.claude` first, then
  `_appended_in_place(tmp_path, B.SETTINGS_IGNORE, b"agents.local/\n", "worktrees/\n")`.

**Sabotage.** Remove the call in `plan` -> the parametrized test red. Drop `directory=True` -> the
`.claude/worktrees/` row red. Always use `"\n"` -> the CRLF case red. Take `SETTINGS_IGNORE` out of `APPENDED` -> the
hard-link test red. Drop the `is absent` condition -> the rerun test red.

**Docs.** `docs/runbooks/manual-mode/init.md` step 4: `.claude/.gitignore` holds `settings.local.json` and `worktrees/`;
add "On every run, if nothing ignores `.claude/worktrees/` (Claude Code's worktrees), add the line `worktrees/` to
`.claude/.gitignore`, creating it if absent." Then stitch. Kit `README.md` § Hook and § 2a: the same in one sentence each.
Release-note bullet: "`init` makes git ignore Claude Code's worktrees ... No upgrade step: the `init` an upgrade runs adds it."

**Tests to name:** `tests/test_kit.py tests/test_plugin.py`; also run `tests/test_manual_mode.py tests/test_runbook.py
tests/test_release_notes.py`, and CE-242's `tests/test_upgrade.py`.
**Lead:** `criterion set AC-57`: after "plus `.claude/.gitignore` ignoring it" add ", and on every run a
`.claude/.gitignore` line ignoring `.claude/worktrees/` unless something ignores it already".

---

## CE-337: a command that re-makes `manual-mode.md` in an adopting repo

**Still needed, in a smaller form.** `tools/stitch_manual_mode.py` exists only in the engine repo. The kit README tells
an adopter to edit the operation's file and then replace the stitched file with the kit's, which loses their edit there.

**Behaviour (PROVISIONAL).** `<engine-python> -m context_engine.manual`, run from the repo's root, writes
`docs/runbooks/manual-mode.md` from `docs/runbooks/manual-mode/` and prints one line. It is a module command like
`python -m context_engine.mcp`, not an engine operation.

**Rejected:** a full operation, as the title asks (`ops.py`, `cli.py`, an MCP tool every session carries, a by-hand
page, a FRAMEWORK § 8.0.2 entry: about five times the change for a rarely used convenience); doing it in `init` (which never
overwrites a file); a lint check of the stitch (it would turn red in every adopter with an edit). If the owner later wants
it as an operation, the function below is what it would call.

**Change.**
1. `src/context_engine/manual.py`: `import sys`; amend the docstring ("Pure" is now true of all but `main`); add at the end:

       def main(argv: list[str]) -> int:
           """Write the stitched runbook of the repo in the current directory from its per-operation files (CE-337)."""
           src, out = Path(DIR), Path(STITCHED)
           if argv:
               print("usage: <engine-python> -m context_engine.manual (no arguments), from the repo's root", file=sys.stderr)
               return 2
           try:
               data = stitch(src).encode("utf-8")
               linked = {m.group(1) for ln in (src / SKELETON).read_text(encoding="utf-8").split("\n") if (m := LINK_LINE.match(ln))}
           except (OSError, ValueError) as e:
               print(f"{STITCHED} left as it was: {e}; run it from the repo's root, and `context-engine init` writes a missing file", file=sys.stderr)
               return 2
           stray = sorted(p.name for p in src.glob("*.md") if p.name != SKELETON and p.name not in linked)
           if stray:
               print(f"{STITCHED} left as it was: {DIR}/{SKELETON} links no {', '.join(stray)}; add a line `- [<title>](<file>)` where it belongs", file=sys.stderr)
               return 2
           if out.is_file() and out.read_bytes() == data:
               print(f"{STITCHED} is already the stitch of {DIR}/")
               return 0
           out.write_bytes(data)
           print(f"wrote {STITCHED} from {DIR}/")
           return 0


       if __name__ == "__main__":
           sys.exit(main(sys.argv[1:]))

2. `tests/test_manual_mode.py`, marked `AC-266`: copy the kit's `DIR` to `tmp_path / manual.DIR`, `monkeypatch.chdir(tmp_path)`.
   - `test_an_adopters_edit_reaches_the_stitched_runbook`: add a sentence to `task-close.md`; `main([])` returns 0; the
     output file holds the sentence and equals `manual.stitch(...)`; a second run prints "already".
   - `test_the_stitch_command_refuses_and_leaves_the_file`, parametrized: an unlinked `my-op.md`; a file with CRLF; a linked
     file deleted; an empty directory; an argument `--help`. Each returns 2, and an existing `manual-mode.md` holding
     `mine` is unchanged.

**Docs.**
- `docs/runbooks/manual-mode/README.md`, after "Edit those files, never this one: ...": "In a repo that adopted the kit, make it
  again with `<engine-python> -m context_engine.manual` from the root. By hand: copy this directory's README.md and put
  in place of each line that is only a link to a file here that file's text without its first two lines; point links one
  directory up." Then stitch. The added lines must not themselves match `manual.py::LINK_LINE`.
- Kit `README.md` § 4 step 2: "and the stitched file is replaced with the kit's" becomes "and the stitched file is made
  again with `<engine-python> -m context_engine.manual`". Leave the "Steps by pin" list as it is.
- Release-note bullet, no upgrade step.
- `tools/stitch_manual_mode.py` stays: it also mirrors into the kit.

**Sabotage.** Skip `out.write_bytes` -> first test red. Drop the `stray` block -> `[unlinked]` red. Drop `ValueError` from the
`except` -> `[crlf]` red; drop `OSError` -> `[deleted]` red. Drop the `argv` check -> `[argument]` red.

**Tests to name:** `tests/test_manual_mode.py`; also run `tests/test_kit.py tests/test_runbook.py tests/test_release_notes.py`.
**Lead:** the close comment says it shipped as a module command, not an operation, and why.

---

## CE-281: the plugin ships the housekeeper

**Still needed.** DEC-397 filed it; `plugin/agents/` holds six types and no housekeeper. DEC-306 is still PROVISIONAL.

**Do this first (the lead, not the builder: it needs the Agent tool and the MCP server).** FRAMEWORK § 6.6 says a type's
tool list is trusted only after a real task has run on it, and the register (INV-235) says this agent had never run
against a live server. The ledger later records it skipped because the server was not registered. I found no record of a
live run. Start one Agent call on `housekeeper` with the open session's key.
Pass: `hk_run` answers, and the agent recognises any `tier 1:` lines. If the tools do not resolve, stop: do not ship it,
and comment the result on CE-281. The run may write true `hk_comment` lines, which is its job.

**Behaviour.** The plugin lists `context-engine:housekeeper`: model haiku, tools only `hk_run` and `hk_comment` from the plugin's
server. This repo keeps a byte-equal copy, as for the other six. Without the agent, the session judges the `tier 1:` lines
with the CLI.

**Settled (PROVISIONAL).**
- No ToolSearch in its list: it needs both definitions at once and has only two. DEC-302 also pins `hk_` tools only.
- `hook.py::ROLE_TYPES` does not name it: it is not a type for a general workflow agent.
- Rejected: putting it in the kit (DEC-97 keeps the kit harness-neutral); giving it Bash for the CLI (breaks "only `hk_`").

**Change.**
1. New `plugin/agents/housekeeper.md`: `.claude/agents/housekeeper.md` with two edits, then copied back over it byte for byte:
   - step 2's line shape becomes `` `- not done: <short sha> <id>: tier 1: the title names <id> ...` ``, as
     `working.py::Engine.hk_run` prints it (fixes INV-232);
   - after "If the title only mentions the item in passing, skip it, ...": "A commit titled `engine: ...` is the engine's own
     bookkeeping: skip it." (INV-233.)
   It holds no repo id today.
2. `tests/test_roster.py`:
   - `HOUSEKEEPER = REPO / "plugin" / "agents" / "housekeeper.md"`; rename
     `test_this_repos_housekeeping_agent_names_only_hk_tools` to `test_the_plugins_housekeeping_agent_names_only_hk_tools`,
     update its docstring, and add: `"- not done: <short sha> <id>: tier 1:"` is in the text, and
     `'f"  - not done: {n}"'` is in `Path(working.__file__).read_text(...)`, so the prompt and the printed line move together;
   - in `test_the_plugins_worker_leaves_out_only_the_bridges_tools_and_this_repos_copy_is_its_bytes`, add `"housekeeper.md"` to
     the expected list and to its message and docstring;
   - in `test_every_plugin_agent_names_no_repo_id_and_this_repo_keeps_its_bytes`, `1 + len(ROLE_TYPES)` becomes `2 + len(ROLE_TYPES)`.
   - Do not add it to `ROLE_TYPES`: that test requires ToolSearch and bans MCP tools.
   - Grep `context.toml` for the old test name; it was not in `readers` on 2026-12-23.
3. `tests/test_plugin.py::test_the_agent_hook_passes_every_other_type_through`: add `"context-engine:housekeeper"` to its list.

**Docs.**
- `docs/framework/FRAMEWORK.md` § 6.6: "ships six: the default subagent type and the five role types, below" becomes "ships seven:
  the default subagent type, the five role types (below) and the housekeeping agent (§6.11)". "None lists an MCP tool"
  becomes "None of the five lists an MCP tool". After the parenthesis on the tool-search tool add: "The housekeeping
  agent lists only its two `hk_` tools and needs both at once, so it does without."
- § 6.11, after the tier table: "The engine's Claude Code plugin ships the tier-1 agent as `context-engine:housekeeper`." Its "By hand"
  paragraph already covers a session without it.
- § 10's tree comment on `.claude/agents/`: drop "the hk agent"; say it comes with the plugin.
- `docs/runbooks/procedures.md` § Housekeeping, the "Commits since the last session that name a board item" row: "for the session or
  the repo's tier-1 housekeeping agent (FRAMEWORK §6.11) to judge (`hk comment <id> --commit <sha> --text ...`)" becomes "to
  judge: start `context-engine:housekeeper` (the plugin's, through the MCP server; FRAMEWORK §6.11) with your session key, or
  without it judge each yourself and write `context-engine hk comment <id> --commit <sha> --text \"...\"`" (no backslashes in the
  file). Copy to the kit. This is the CLI fallback the task asks for.
- Kit `README.md` § Claude Code plugin: a bullet after the role types: the housekeeping agent, its two tools, haiku, give it
  the session key. In "Without the plugin, by hand": where the server is registered by hand, the two names in its `tools`
  line become `mcp__context-engine__hk_run` and `mcp__context-engine__hk_comment`. § Skills, workflows and agents: add it to the list.
- Release-note bullet, no upgrade step: it comes with the plugin, not the engine pin.

**Sabotage (only under `plugin/` and `src/`; `.claude/agents/` holds live types).** Add `Bash` to its `tools` -> the renamed test red.
Remove `hk_comment` -> red. Change the line shape in the prompt -> red. Change one byte of the plugin copy -> the byte-copy
test red. Delete the plugin file -> the worker test's list red.

**Tests to name:** `tests/test_roster.py tests/test_plugin.py`; also run `tests/test_kit.py tests/test_runbook.py
tests/test_release_notes.py`, then `gate run --readers` (FRAMEWORK and the runbooks changed).
**Lead:** record a PROVISIONAL decision "The plugin ships the housekeeping agent", then `decision supersede` DEC-306 by it
(never accept DEC-306); `criterion set` AC-203 (the plugin's file, not `.claude/agents/`), AC-213 (the plugin's agents are the
worker, the five role types and the housekeeper) and AC-218 (the same count); retire INV-232, and INV-235 if the live run
passed; ask the owner to update the plugin and restart before `context-engine:housekeeper` resolves here.

---

## Not checked

- No test suite was run and no git answer was obtained for CE-246's table; the new test asks git itself.
- The CE-330 and CE-340 plans were empty when this was written, so their conflicts are inferred from their tasks.
  Whether naming `tests/conftest.py` in `--tests` runs cleanly rests on CE-339's build note.
- The code blocks above were not run as a whole; only the conftest import and `_ignored`'s matching were.

## Open calls

Nothing. CE-337's smaller form and CE-246's append to an existing file are cheap to undo and marked PROVISIONAL.
CE-281's live run is a check the lead makes, not a question for the owner.
