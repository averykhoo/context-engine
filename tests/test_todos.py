"""G-W15 (CE-341, DEC-459): a task-shaped line in the paths `[guards] todos` lists names an open
board item (`guards.py::untracked_todos`), and the kit tells an adopting repo to sweep its task
lists. Every marker is built at run time: `tests` is on this repo's own list."""

import datetime as dt
import re
import shlex
import subprocess
from pathlib import Path

import pytest

from context_engine import bootstrap as B
from context_engine import config as C
from context_engine import guards as G
from context_engine.working import Engine

from conftest import _toml
from test_kit import _git
from test_working import CONFIG

KEY = "2026-10-07b"
ACTOR = "claude-code/test"
T, F, X = "TO" + "DO", "FIX" + "ME", "X" * 3


def make(tmp_path, todos=("src",), off=("G-D9",)) -> Engine:
    cfg = {**CONFIG, "guards": {"off": list(off), "todos": list(todos)}}
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (tmp_path / "src").mkdir(exist_ok=True)
    _git(tmp_path, "init", "-q")
    e = Engine(tmp_path)
    task = {"title": "t", "pri": "NEXT", "created": dt.date(2026, 10, 8)}
    e.store.new("task", {**task, "state": "closed"}, "body\n", session=KEY, actor=ACTOR)  # CE-1 closed
    e.store.new("task", {**task, "state": "open"}, "body\n", session=KEY, actor=ACTOR)  # CE-2 open
    e.store.new("task", {**task, "state": "open", "aliases": ["T-7"]}, "body\n", session=KEY, actor=ACTOR)  # CE-3 open
    return e


def put(tmp_path, rel: str, text: str) -> None:
    path = tmp_path / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def found(e: Engine) -> list[tuple[str, str]]:
    got = G.untracked_todos(e)
    assert all(f.guard == "G-W15" for f in got)
    return [(f.path, f.message) for f in got]


def lines(e: Engine) -> list[int]:
    return sorted(int(m.split(":")[0].removeprefix("line ")) for _, m in found(e))


@pytest.mark.criterion("AC-294")
def test_a_marker_comment_that_names_no_task_is_red(tmp_path):
    e = make(tmp_path)
    put(tmp_path, "src/a.py", f"x = 1  # {T}: a\n")
    put(tmp_path, "src/b.c", f"/*\n * {F} b\n */\n")
    put(tmp_path, "src/c.js", f"// {X}\n")
    put(tmp_path, "src/d.html", f"<!-- {T}: c -->\n")
    put(tmp_path, "src/e.sql", f"-- {T} d\n")
    assert found(e) == [
        ("src/a.py", f"line 1: a {T} comment names no task"),
        ("src/b.c", f"line 2: a {F} comment names no task"),
        ("src/c.js", f"line 1: a {X} comment names no task"),
        ("src/d.html", f"line 1: a {T} comment names no task"),
        ("src/e.sql", f"line 1: a {T} comment names no task"),
    ]


@pytest.mark.criterion("AC-294")
def test_an_open_item_or_its_old_id_clears_the_line(tmp_path):
    e = make(tmp_path)
    put(tmp_path, "src/a.py", f"# {T}(CE-2): a\n# {T} T-7: b\n")
    assert found(e) == []


@pytest.mark.criterion("AC-294")
def test_a_line_naming_only_a_closed_item_is_red(tmp_path):
    e = make(tmp_path)
    put(tmp_path, "src/a.py", f"# {T}(CE-1): a\n# {T} CE-1, CE-2\n# {T} CE-99\n")
    assert [m for _, m in found(e)] == [f"line 1: a {T} comment names only CE-1, closed", f"line 3: a {T} comment names no task"]


@pytest.mark.criterion("AC-294")
def test_words_that_are_not_a_marker_comment_pass(tmp_path):
    e = make(tmp_path)
    put(tmp_path, "src/a.py", f'S = "{T}"\n{T} = 1\nf = "XX{X}"\n# the {T} list\n# {T}s\n')
    assert found(e) == []


@pytest.mark.criterion("AC-294")
def test_an_owed_list_item_names_its_task(tmp_path):
    e = make(tmp_path, todos=("H.md",))
    put(tmp_path, "H.md", "## Still owed\n\n- a\n  b CE-2\n- c\n  - d\n- none\n\n## Next\n\n- z\n")
    assert found(e) == [("H.md", "line 5: an owed item names no task")]


@pytest.mark.criterion("AC-294")
def test_a_deeper_heading_stays_in_the_owed_section(tmp_path):
    e = make(tmp_path, todos=("H.md",))
    put(tmp_path, "H.md", f"# {T}\n\n1. x\n\n### sub\n\n- y\n\n# Z\n\n- q\n")
    assert lines(e) == [3, 7]


@pytest.mark.criterion("AC-294")
def test_a_markdown_marker_line(tmp_path):
    e = make(tmp_path, todos=("H.md",))
    put(tmp_path, "H.md", f"- {T}: x\n- [ ] {T}(me) x\n**{T}:** x\nKeep a {T} short\n`{T}: x`\n{T}.md is retired\n```\n{T}: x\n```\n*HISTORY —* {T}: x\n")
    assert lines(e) == [1, 2, 3]


@pytest.mark.criterion("AC-294")
@pytest.mark.parametrize("kind,ids,more", [("baton", "BTN", {}), ("pause", "PAU", {"branch": "main", "resume_step": "go on"})])
def test_a_baton_or_a_pause_carries_an_owed_item(tmp_path, kind, ids, more):
    e = make(tmp_path, todos=("H.md",))
    for state in ("open", "done"):
        e.store.new(kind, {"title": "b", "session": KEY, "state": state, **more}, "body\n", session=KEY, actor=ACTOR)
    put(tmp_path, "H.md", f"## Owed\n\n- x {ids}-1\n- y {ids}-2\n")
    assert found(e) == [("H.md", f"line 4: an owed item names only {ids}-2, closed")]


@pytest.mark.criterion("AC-294")
def test_percent_and_semicolon_lead_a_comment_only_in_their_languages(tmp_path):
    e = make(tmp_path)
    put(tmp_path, "src/a.py", f"y = 3 % {X}\nf(); {T}()\n")
    put(tmp_path, "src/b.tex", f"% {T} cite\nx ; {T}\n")
    put(tmp_path, "src/c.INI", f"; {F} key\ny % {T}\n")
    assert found(e) == [("src/b.tex", f"line 1: a {T} comment names no task"), ("src/c.INI", f"line 1: a {F} comment names no task")]


@pytest.mark.criterion("AC-294")
@pytest.mark.parametrize("whole", [".", "./"])
def test_a_dot_checks_the_whole_repo(tmp_path, whole):
    e = make(tmp_path, todos=(whole,))
    put(tmp_path, "a/b.py", f"# {T}: a\n")
    assert found(e) == [("a/b.py", f"line 1: a {T} comment names no task")]


@pytest.mark.criterion("AC-294")
def test_a_listed_path_with_nothing_to_check_is_red(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    e = make(root, todos=("a/../b", "out", "b"))
    put(root, "b/x.py", "x = 1\n")
    put(root, "a/x.py", "x = 1\n")
    put(root, ".gitignore", "out/\n")
    put(root, "out/x.py", f"# {T}: a\n")
    said = "which holds no file git lists, so nothing there is checked"
    assert found(e) == [("context.toml", f"[guards] todos names {p}, {said}") for p in ("a/../b", "out")]


@pytest.mark.criterion("AC-294")
def test_only_listed_files_git_does_not_ignore_are_read(tmp_path):
    e = make(tmp_path, todos=("src", "gone"))
    mark = f"# {T}: a\n"
    put(tmp_path, "other/a.py", mark)
    put(tmp_path, ".gitignore", "src/out.py\n")
    put(tmp_path, "src/out.py", mark)
    put(tmp_path, "src/blob.bin", mark + "\0\n")
    assert found(e) == [("context.toml", "[guards] todos names gone, which does not exist")]


@pytest.mark.criterion("AC-294")
def test_it_is_off_by_default_and_with_guards_off(tmp_path, monkeypatch):
    assert C.Guards().todos == ()
    mark = f"# {T}: a\n"
    reds = {}
    for name, todos, off in (("empty", (), ("G-D9",)), ("off", ("src",), ("G-D9", "G-W15")), ("on", ("src",), ("G-D9",))):
        root = tmp_path / name
        root.mkdir()
        e = make(root, todos=todos, off=off)
        put(root, "src/a.py", mark)
        reds[name] = [f for f in e.lint() if f.guard == "G-W15"]
    assert reds["empty"] == [] and reds["off"] == [] and len(reds["on"]) == 1


def _flat(text: str) -> str:
    return " ".join(text.split())


def _between(text: str, start: str, end: str) -> str:
    return _flat(text[text.index(start) : text.index(end, text.index(start))])


@pytest.mark.criterion("AC-294")
def test_the_kit_tells_an_existing_repo_to_sweep_every_task_list():
    readme = (B.KIT / "README.md").read_text(encoding="utf-8")
    sweep = _between(readme, "**One task list.**", "## 4. Upgrade")
    for wanted in ("Still owed", "roadmap", "memory/", ".scratch/", "issue tracker", "FIXME", "[guards] todos", "G-W15",
                   "commit the board before clearing anything", "not filed on the board, but go to the engine's issues"):
        assert wanted in sweep, wanted
    bootstrap = _between((B.KIT / "docs/runbooks/procedures.md").read_text(encoding="utf-8"), "## Bootstrap (§6.9)", "\n## ")
    assert "[guards] todos" in bootstrap and "not on the board" in bootstrap


def test_the_kit_says_how_to_retire_a_file_and_route_a_history_doc():
    readme = (B.KIT / "README.md").read_text(encoding="utf-8")
    retire = _between(readme, "**Files the adoption retires**", "## 4. Upgrade")
    for wanted in ("git grep -nF", "doc archive", "doc freeze", "[[routes]]", 'mode = "FROZEN"', "[guards] history"):
        assert wanted in retire, wanted
    bootstrap = _between((B.KIT / "docs/runbooks/procedures.md").read_text(encoding="utf-8"), "## Bootstrap (§6.9)", "\n## ")
    assert "doc archive" in bootstrap and "doc freeze" in bootstrap


@pytest.mark.criterion("AC-294")
def test_the_by_hand_grep_finds_what_the_guard_finds(tmp_path):
    page = (B.KIT / "docs/runbooks/manual-mode/lint-g-w.md").read_text(encoding="utf-8")
    command = re.search(r"`(git grep -nE [^\n]*?<paths>)`", page)[1]
    make(tmp_path)
    leaders = ["#", "//", "/*", "<!--", "--", '"' * 3, "'" * 3, "  *"]
    code = [f"{leader} {T} a" for leader in leaders] + [f's = "<{T}>"', f"# the <{T}> list"]
    text = "\n".join(code).replace("<", "").replace(">", "") + "\n"
    put(tmp_path, "src/a.py", text)
    _git(tmp_path, "add", "src")
    argv = shlex.split(command.replace("<paths>", "src"))
    out = subprocess.run(argv, cwd=tmp_path, capture_output=True, text=True, encoding="utf-8").stdout
    hit = [int(line.split(":")[1]) for line in out.splitlines()]
    assert hit == [n for n, _, _ in G.task_lines("a.py", text)]
    assert len(hit) == len(leaders)
