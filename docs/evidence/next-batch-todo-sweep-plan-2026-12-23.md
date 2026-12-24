# CE-341 and CE-319: one task list at adoption, and the files adoption retires (plan)

FROZEN 2026-12-24 (session 2026-12-24b): CE-341, CE-319, CE-344, CE-330, CE-242, CE-349, CE-340
closed; below, the plan as it stood

ACTIVE-PLAN until its tasks close; written 2026-12-23, not started (DEC-472).

Planner: opus, 2026-12-22d, read at `main` 51e51b1e. One sonnet builder, one worktree cut from `main` after
the CE-344, CE-330, CE-242, CE-349 and CE-340 lanes merge. Two commits: CE-341, then CE-319.

**Still needed: both.** Neither `src/`, `plugin/` nor `docs/runbooks/` has a rule for either. Kit README § 3 step 4
carries board items over, but never says where to look or to clear the source. It retires only the decision log
(step 3), and says nothing of finding references to a retired file, or of a history doc.

Rules for the builder:
- Set `PYTHONPATH=<worktree>/src` for every run (the env's editable install points at the main checkout).
- Write no records in the worktree (tasks, decisions, `docs/criteria.md`); see "Lead" below.
- `src/context_engine/kit/`, `plugin/` and `FRAMEWORK.md` carry no `CE-n`, `DEC-n`, `US-n`, `AC-n`, `INV-n`
  (`tests/test_kit.py::leaks`). In the texts below, `<id>` is literal.
- Do not read or touch any other repo, nor the owner's real harness memory.

## Commit 1: CE-341

### Behaviour

1. **Guidance.** Adoption gets a sweep: where to look, file it, then clear the source.
2. **Lint G-W15**, off until `[guards] todos` lists paths. In those paths a task-shaped line is red unless it
   names an open board item, baton or pause of this repo, by id or by old id (alias):
   - code (any file but `.md`): `TODO`, `FIXME` or `XXX` straight after a comment leader;
   - `.md`: the same marker leading a line or list item, followed by `:` or `(`;
   - `.md`: a top-level list item under a heading that starts `Still owed`, `Owed`, `TODO`, `To do`, `Backlog` or
     `Roadmap` (any case), unless it starts `none` or `nothing`. The id may be on the item's wrapped lines.

   The guard is also the inventory of the tracked files: set `todos`, run lint, work the list.

### Calls settled (all PROVISIONAL, cheap to undo)

- A line naming only **closed** items is red. DEC-459's amendment wants the id "so we know it's tracked", and a
  closed task tracks nothing. So closing a task whose comment remains turns lint red until the comment goes.
- **Off by default**, so no adopter goes red on upgrade. Rejected: always on for `HANDOFF.md`. One adopted repo
  is recorded as keeping `## Still owed` there (`docs/evidence/ce167-zanzibar-cutover-2026-11-03.md`).
- **Lint, not housekeeping:** `hk run` carries out recorded intent; which task a TODO means is a judgement.
- Rejected: a sweep command (lint already lists the lines, and the other sources need reading); flagging `- [ ]`
  (release checklists use it); `HACK`; the engine reading memory or `.scratch/` (outside the repo, or ignored).
- Rejected: a marker anywhere in a comment (`# the TODO list`): false reds. Marker first is the convention.
- `session close --owed` lines still need no id: `docs/evidence/engine-feedback-2026-11-17.md` F27 left that an idea.

### Code

`src/context_engine/config.py`
- `config.py::LINT_IDS`: add `"G-W15"` after `"G-W14"`.
- `config.py::Guards`: after `numbers` and `count_nouns`, add
  `todos: tuple[str, ...] = ()  # G-W15: files and directories where a task-shaped line must name an open board item; empty is off`
  (`GUARDS_TYPES` is derived from the class.)

`src/context_engine/guards.py`: a new section after `guards.py::banner_cites`. A prototype of this code ran on
2026-12-23 over this repo's `src`, `tests`, `tools`, `plugin`, `HANDOFF.md`, `CLAUDE.md`, `README.md`, `docs/engine.md`,
`docs/framework/FRAMEWORK.md`, `docs/runbooks` and `docs/evidence`: 0 hits, 2.2 s on a loaded laptop. It gave the expected answer
on most of the inputs in the test table below. The code as printed here was then run on the five paths this repo will list: 0 hits,
finished batons read as closed, and a missing path reported. The closed-item, baton, ignored-file and NUL cases were not run.

```python
# -- G-W15 a task-shaped line outside the board names its task ----------------------------

_TODO = r"(?P<mark>TODO|FIXME|XXX)\b"
# code: the marker straight after a comment leader (or a block comment's `*`)
TODO_CODE_RE = re.compile(rf"(?:#|//|/\*|<!--|--|;|%|\"\"\"|'''|^\s*\*)[\s*!#/\-]*{_TODO}")
# markdown: the marker leading a line, a list item or an HTML comment, then `:` or `(`
TODO_MD_RE = re.compile(rf"(?:^|<!--)[\s>*+\-\d.)\[\]]*{_TODO}\**\s*[:(]")
OWED_HEAD_RE = re.compile(r"^(?:still owed|owed|to[- ]?dos?|backlog|roadmap)\b", re.IGNORECASE)
TOP_ITEM_RE = re.compile(r"^ ?(?:[-*+]|\d+[.)])\s+(?P<text>.*)")
NOTHING_RE = re.compile(r"^\W*(?:none|nothing)\b", re.IGNORECASE)
OLD_ID = r"[A-Za-z]+-?[0-9]+[a-z]?"  # an id, or an alias shaped like one (`T-12`, `Q8`); a bare rank (`7`, `1h`) is not read
TODO_REMEDY = ("file it (`task new`) and name its id on the line (`TODO(<id>): ...`), or delete the line if the work is "
               "done or dropped: the board is the one task list")


def owed_items(text: str) -> Iterator[tuple[int, str]]:
    """(line, text with its wrapped lines) of each top-level list item under a heading that names owed work."""
    level, item = 0, None
    for n, line in prose(text, history=True):
        if h := HEADING_RE.match(line):
            if item:
                yield item
            item = None
            if not (level and len(h[1]) > level):  # a deeper heading stays inside the owed section
                level = len(h[1]) if OWED_HEAD_RE.match(_plain(h[2])) else 0
        elif level:
            if m := TOP_ITEM_RE.match(line):
                if item:
                    yield item
                item = (n, m["text"])
            elif item and line.strip():
                item = (item[0], f"{item[1]} {line.strip()}")
    if item:
        yield item


def task_lines(rel: str, text: str) -> Iterator[tuple[int, str, str]]:
    """(line, what it is, its text) for each task-shaped line of a file."""
    if not rel.endswith(".md"):
        for n, line in enumerate(text.split("\n"), 1):
            if m := TODO_CODE_RE.search(line):
                yield n, f"a {m['mark']} comment", line
        return
    seen = set()
    for n, item in owed_items(text):
        seen.add(n)
        if not NOTHING_RE.match(item):
            yield n, "an owed item", item
    for n, line in prose(text, history=True):
        if n not in seen and (m := TODO_MD_RE.search(line)):
            yield n, f"a {m['mark']} line", line


def _carried_ids(e: Engine) -> dict[str, bool]:
    """Every board item, baton and pause id, and each alias shaped like an id -> whether it is open.
    Read from `state`: a finished baton or pause carries no `status: deprecated`."""
    st = e.store
    ids: dict[str, bool] = {}
    for name in {k for k in (*e.w.board, e.w.baton, e.w.pause) if k}:
        kind = st.config.kind(name)
        for p in st._files(kind):
            if rid := st._id_of(kind, p):
                try:
                    ids[rid] = okf.read_head(p).get("state") == "open"
                except Exception:
                    continue  # the schema check reports an unreadable record
    own = set(ids)
    for a, rids in st.alias_map().items():
        hit = [r for r in rids if r in own]
        if hit and a not in own and re.fullmatch(OLD_ID, a):
            ids[a] = any(ids[r] for r in hit)
    return ids


def untracked_todos(e: Engine) -> list[Failure]:
    """G-W15: <the rule above; off while `[guards] todos` is empty; then "Not checked:" as below>"""
    paths = e.store.config.guards.todos
    if not paths:
        return []
    out = [Failure("G-W15", CONFIG_NAME, f"[guards] todos names {p}, which does not exist", "fix the path, or drop it from [guards] todos")
           for p in paths if not (e.root / p).exists()]
    try:
        listed = GATE.files(e.root)
    except Refusal:
        return out
    ids: dict[str, bool] | None = None
    for rel in listed:
        if not _under(rel, paths) or not (e.root / rel).is_file():
            continue
        text = _text(e.root / rel)
        if "\0" in text:
            continue  # binary
        for n, what, line in task_lines(rel, text):
            if ids is None:
                ids = _carried_ids(e)
            named = [i for i in dict.fromkeys(re.findall(rf"(?<![\w-]){OLD_ID}(?![\w-])", line)) if i in ids]
            if not any(ids[i] for i in named):
                why = f"names only {', '.join(named)}, closed" if named else "names no task"
                out.append(Failure("G-W15", rel, f"line {n}: {what} {why}", TODO_REMEDY))
    return out
```

The docstring's `Not checked:` a directory outside git (files come from git's list); ignored files; a marker inside a
comment's sentence, on a bare docstring line or in lower case; `- [ ]` boxes; owed work in paragraphs or under
other headings; whether the named task is the right one; a rank or slug alias; another repo's id that matches a
local one. A code string that holds a comment leader and a marker is read as a comment.

- `guards.py::lint`: add `+ untracked_todos(e)` after `note_layers(e)`.
- Module docstring of `src/context_engine/guards.py`: one line saying G-W15 reads `[guards] todos`.

`src/context_engine/kit/context.toml.template`, in `[guards]` after `count_nouns` (`tests/test_kit.py` requires every key there):

```toml
todos = []                   # G-W15: files and directories where a task-shaped line (a marker comment such as TODO, a list item under "Still owed") must name an open board item; set it once adoption has swept the task lists, e.g. ["src", "tests", "HANDOFF.md"]; leave out the ledger and other append-only files
```

`context.toml` (this repo), `[guards]`: `todos = ["src", "tests", "tools", "plugin", "HANDOFF.md"]`. Then run lint: it
must be clean on the merged tree. A hit there is a real untracked line: report it to the lead, do not narrow the list.

### Docs

1. **`src/context_engine/kit/README.md` § 3**, at its end, after step 4's text and before `## 4. Upgrade`:

   > **One task list.** In the first session, every task the repo has recorded or remembered goes on the board, and its
   > source stops listing it (FRAMEWORK §11.4).
   > 1. Look in every place a task can be:
   >    - the handoff note: open items, `Still owed` lines, next steps;
   >    - task files (`git ls-files | grep -iE 'todo|roadmap|backlog'`) and unticked boxes (`git grep -nE '^ *[-*] \[ \]'`);
   >    - other docs and notes, the old decision log's open points among them;
   >    - the agent harness's memory for this repo (Claude Code: the `memory/` directory in this repo's folder under `~/.claude/projects/`);
   >    - plans in `.scratch/`;
   >    - the issue tracker, if the repo uses one;
   >    - code: `git grep -nE '\b(TODO|FIXME|XXX)\b'`.
   > 2. Save the list as a FROZEN evidence doc, one line per item: where it was, its words, and the id it got, or why it
   >    got none (done, a duplicate of `<id>`, or dropped with the owner's word). Look on the board first: one task is often in several places.
   > 3. File each as step 4 above says, its old id kept as an alias, and commit the board before clearing anything.
   > 4. Clear each source: delete the line, or leave a pointer naming the id. Ask the owner before changing what git
   >    cannot restore: harness memory, `.scratch/`, an issue tracker. A frozen or append-only file is not edited.
   > 5. A code comment may stay where it explains the code beside it, and names its task: `TODO(<id>): ...`.
   > 6. Set `[guards] todos` in `context.toml` to the code directories and `HANDOFF.md`, and run lint: G-W15 lists each
   >    line that still names no open task, and keeps a second list from growing back.

2. **`docs/runbooks/procedures.md` § Bootstrap**, one new row right after the "An existing repo, in that first session" row:
   - §: `—`. Do: "An existing repo: every task it has recorded or remembered goes on the board, and its source stops
     listing it: the handoff note's owed lines, task files, notes, the harness's memory, `.scratch/` plans, the issue tracker, code
     comments (one may stay, naming its task: `TODO(<id>): ...`). Commit the board before clearing a source, and ask the owner
     before changing what git cannot restore. Then set `[guards] todos`, so lint (G-W15) names what is left (kit README § 3, One task list)"
   - Engine: `context-engine task new "<title>"`; `context-engine task import <file>`; `context-engine lint`
   - By hand: links to the files `task-new.md`, `task-import.md` and `lint-g-w.md` in `docs/runbooks/manual-mode/`, in the style of the rows around it
   - Why: "a task left in a second list is done twice, or never, and nobody can tell which list is true"

   Copy the file byte for byte to `src/context_engine/kit/docs/runbooks/procedures.md` (LF).
3. **`docs/runbooks/manual-mode/lint-g-w.md`**: a **G-W15** bullet after G-W14, giving the rule, that it is off while `[guards] todos` is
   empty, the by-hand check (`git grep -nE '(#|//|/\*|<!--) *(TODO|FIXME|XXX)\b' -- <paths>`, then each owed heading's items),
   and its *Why*. Then run `tools/stitch_manual_mode.py`. Never hand-edit the stitched `manual-mode.md` or the kit copies.
4. **`docs/framework/FRAMEWORK.md`**: § 11.4, a bullet after "A legacy board migrates by `task.import`":
   "**One task list.** Every task recorded or remembered anywhere (the handoff note, task files, notes, the harness's memory, scratch plans, an
   issue tracker, code comments) is filed on the board and cleared from its source, in the session that imports the board. A code comment may
   stay, at the agent's discretion, if it names its task's id. G-W15 checks the paths the repo lists." § 8.4, a **G-W15** item after
   G-W14: the rule, "off while `[guards] todos` is empty", and the main `Not checked` points.
5. **`plugin/skills/adopt/SKILL.md`**: one bullet, quoted word for word from the README text (`tests/test_plugin.py` checks), wrapped lines indented two spaces:
   "every task the repo has recorded or remembered goes on the board, and its source stops listing it ... commit the board before clearing anything"
6. **`docs/framework/RELEASE-NOTES.md`**, top of the newest version, one bullet: "**Adoption leaves one task list.**" with what changed,
   the new `[guards] todos` key and G-W15, off by default, FRAMEWORK §8.4 and §11.4; DEC-459, CE-341. No upgrade stamp yet (see Lead).

`contract.md` and `bootloader.md` do not change (that would turn every adopter's G-D0 red). No new operation, so no CLI or MCP change.

### Tests: `tests/test_todos.py` (new)

Model the fixture on `tests/test_banner_cites.py::make`: CE-1 closed, CE-2 open, CE-3 open with
`aliases: ["T-7"]`. The guard needs git: `git init` in the temp dir (copy `tests/test_kit.py::_git`), and set
`guards.todos`. Build every marker as `T = "TO" + "DO"`, `F = "FIX" + "ME"`, `X = "X" * 3`: `tests` is on this repo's own list.

| test | inputs -> expected |
|---|---|
| `test_a_marker_comment_that_names_no_task_is_red` | `x = 1  # TODO: a`, ` * FIXME b` (.c), `// XXX` (.js), `<!-- TODO: c -->` (.html), `-- TODO d` (.sql) -> one G-W15 each, with its line |
| `test_an_open_item_or_its_old_id_clears_the_line` | `# TODO(CE-2): a`, `# TODO T-7: b` -> none |
| `test_a_line_naming_only_a_closed_item_is_red` | `# TODO(CE-1): a` -> "names only CE-1, closed"; `# TODO CE-1, CE-2` -> none; an unknown `CE-99` -> "names no task" |
| `test_words_that_are_not_a_marker_comment_pass` | `S = "TODO"`, `TODO = 1`, `f = "XXXXX"`, `# the TODO list`, `# TODOs` -> none |
| `test_an_owed_list_item_names_its_task` | md: `## Still owed`, `- a` wrapped onto `  b CE-2` (none), `- c` with nested `  - d` (one red, at `c`), `- none` (none), then `## Next` with `- z` (none) |
| `test_a_deeper_heading_stays_in_the_owed_section` | `# TODO`, `1. x`, `### sub`, `- y`, `# Z`, `- q` -> x and y red, q not |
| `test_a_markdown_marker_line` | `- TODO: x`, `- [ ] TODO(me) x`, `**TODO:** x` red; `Keep a TODO short`, a backticked `TODO: x`, `TODO.md is retired`, a fenced `TODO: x`, a `*HISTORY —*` line -> none |
| `test_a_baton_carries_an_owed_item` | an open baton's id -> none; the same baton with `state: done` -> red |
| `test_only_listed_files_git_does_not_ignore_are_read` | a marker in an unlisted file, in an ignored file under a listed directory, in a file with a NUL byte -> none; a missing listed path -> one failure on `context.toml` |
| `test_it_is_off_by_default_and_with_guards_off` | `todos = []` -> none; `off = ["G-W15"]` through `Engine.lint()` -> none; the control with neither -> red through `Engine.lint()` |
| `test_the_kit_tells_an_existing_repo_to_sweep_every_task_list` | the kit README from `**One task list.**` to `## 4.` names `Still owed`, `roadmap`, `memory/`, `.scratch/`, `issue tracker`, `FIXME`, `[guards] todos`, `G-W15` and "commit the board before clearing anything"; the kit's `procedures.md` § Bootstrap holds `[guards] todos`. Compare with whitespace flattened |

Read the kit's copies, never `docs/runbooks/` or `docs/framework/`: those lie outside the `code` scope, and the scope guard would fail the test.

### Sabotage (fresh `PYTHONPYCACHEPREFIX`; see red; restore; record each in the commit message)

| break | red |
|---|---|
| `untracked_todos` returns `[]` | marker-comment, closed-item and owed-item tests |
| `any(ids[i] for i in named)` -> `named` | closed-item test |
| `_carried_ids`: drop the alias loop | old-id test |
| `TODO_CODE_RE` -> a bare `\bTODO\b` search | not-a-marker test |
| `TODO_MD_RE`: drop the final `[:(]` | markdown-marker test (`TODO.md is retired`) |
| `owed_items`: drop the wrapped-line branch | owed-item test |
| `owed_items`: every heading resets `level` | deeper-heading test |
| `NOTHING_RE` check dropped | owed-item test |
| `_carried_ids`: read `not _deprecated(...)` instead of `state` | baton test (the done half) |
| `GATE.files` -> `rglob`; then drop the NUL check | listed-files test (each) |
| drop `+ untracked_todos(e)` from `lint` | off-by-default test's control |
| delete README sweep step 6 | kit test |

## Commit 2: CE-319

The source feedback sits in another repo, which is off limits; the task's own two lines are enough. The steps were tried on
2026-12-23 in a throwaway repo: `init`, a route and a `[guards] history` entry naming one **file**, `doc freeze` on it,
`doc archive TODO.md`. The new route, the freeze and the archive left no lint failure (the one left was the kit's gate placeholder).

**Behaviour:** docs only, no code. Rejected: an engine command that rewrites references (which one is a live instruction
and which is history is a judgement); deleting the retired file (the archive's redirect table answers the old path).

1. **Kit README § 3**, after "One task list.":

   > **Files the adoption retires** (a task file, the old decision log, an old session log):
   > 1. Find what still points at each: `git grep -nF '<file name>'`. Repoint every living doc, agent instruction, script and CI
   >    step that reads it or says to append to it. Leave history, commit messages and frozen docs as they are.
   > 2. An emptied task file is archived whole, not cleared line by line: `context-engine doc archive TODO.md --why "its items are on
   >    the board"`. The archive's redirect table answers the old path.
   > 3. A file kept as history (an old session log) stays where it is: `context-engine doc freeze <file> --note "<what it was>"`,
   >    then a `[[routes]]` entry with its own `component`, its `path`, `mode = "FROZEN"` and no caps, and its path under
   >    `[guards] history`. A file whose opening lines may not be edited gets a `liveness_given` entry instead of the freeze. Nothing is
   >    imported from an old session log: the new ledger starts at adoption.
   > 4. Run lint: a route or a checked link to a moved file is red (G-R1, G-D3).

   In the sweep's step 4, end the last sentence "is not edited: retire it (below)."
2. **`docs/runbooks/procedures.md` § Bootstrap**, a row after commit 1's. Do: "An existing repo: retire each file the board, the decisions or the
   ledger replaces: repoint what still reads it or says to append to it, archive an emptied task file whole, and freeze and route a
   file kept as history (kit README § 3, Files the adoption retires)". Engine: `context-engine doc archive <file> --why "<why>"`;
   `context-engine doc freeze <file> --note "<what it was>"`. By hand: links to `doc-archive.md` and `doc-freeze.md` in `docs/runbooks/manual-mode/`.
   Why: "an instruction that still says to append to a retired file splits the record again". Copy to the kit byte for byte.
3. **`docs/framework/FRAMEWORK.md` § 11.4**, one sentence at the end of the "One task list" bullet: "A file the records replace is retired: living
   references to it are repointed, then it is archived (§7.3), or frozen and routed as history."
4. **`plugin/skills/adopt/SKILL.md`**, one bullet: "Find what still points at each: ... Repoint every living doc, agent instruction, script and CI
   step that reads it or says to append to it."
5. Release notes: extend commit 1's bullet by one sentence, adding CE-319.

**Test**, in the same file: `test_the_kit_says_how_to_retire_a_file_and_route_a_history_doc`. The README passage holds `git grep -nF`,
`doc archive`, `doc freeze`, `[[routes]]`, `mode = "FROZEN"` and `[guards] history`; the kit's `procedures.md` § Bootstrap holds `doc archive` and
`doc freeze`. Sabotage: delete README item 3 -> red; delete the kit procedures row -> red.

## Checks, before each commit

`gate run --tests tests/test_todos.py tests/test_kit.py tests/test_plugin.py tests/test_guards.py tests/test_runbook.py
tests/test_manual_mode.py tests/test_release_notes.py tests/test_coverage_status.py`, then `lint`. CI is the whole gate.
G-D12 stays red in the worktree until its CE-341 task file names G-W15 (see Lead); it is the only red allowed.

## Conflicts with other lanes

| lane | shared | what to do |
|---|---|---|
| CE-349 | `guards.py`, `config.py::LINT_IDS` (it adds G-I5), kit README, `procedures.md` § Intake | keep both sides; this plan's rows are in § Bootstrap |
| CE-330 | `FRAMEWORK.md`, `procedures.md`, release notes | find places by heading; the bullet goes under the newest version |
| CE-242 | kit README § 4 | this plan edits § 3 only |
| CE-340 | `context.toml`, which readers run | lint now reads every path in `todos`; if CE-340 declares what the lint reader reads, add them |
| CE-344, CE-352, CE-339 | nothing in the same functions | none |
| the other plans in this directory | `guards.py`, kit README, `procedures.md` | build in sequence. `G-W15` was unclaimed here on 2026-12-23; take the next free number if one landed first |

## Lead (records, main checkout)

- **Before the builder branches:** comment on CE-341 naming `G-W15`. G-D12 is red for a guard no board item names.
- Optional criterion, source DEC-459: "Lint names each task-shaped line in the paths `[guards] todos` lists that names no open board item, and
  the kit's adoption steps file every recorded task on the board and clear its source". Then mark the tests with it.
- **Already-adopted repos** (CE-341's Log leaves this open): once commit 1 is on `main` under its final sha, add
  `**Upgrade (at <sha>):** optional: do the kit README § 3 sweep once, then set [guards] todos` to the release-note bullet, and that sha with its
  date to kit README § 4's optional steps (`tests/test_release_notes.py` checks both). Each repo then sweeps at its next upgrade.
  It waits for the sha because a rebase would change it.
- CE-249's Log item on scripts that read a frozen ledger is partly covered by "Files the adoption retires" item 1. Comment on it; do not close it.

## Open calls

Nothing.
