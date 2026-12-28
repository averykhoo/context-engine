"""The scoped gate (FRAMEWORK §8.5 G-V1, CE-78): each gate run's result is recorded against a
content id of each scope's files, so the code gate re-runs only when its inputs changed, and
`context-engine commit` refuses a code path that no green run covers.

The traps pinned here are the ones graph-reachability-zanzibar-index paid for (its
scripts/gate_status.py): the id must survive `git add`, `git commit` and a committed deletion or
rename; it must see untracked files; it must never be invented; and the run ledger must be
gitignored, or it sits inside its own id."""

import dataclasses
import http.server
import json
import os
import re
import sys
import shutil
import subprocess
import threading

import pytest

from context_engine import ci as CI
from context_engine import gate as G
from context_engine.cli import main
from context_engine.config import load
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import _toml
from test_commit import _init, git
from test_working import ACTOR, CONFIG, FRAMEWORK, LEDGER, NOTE, TODAY

OK = ["{python}", "-c", "print('1 passed')"]
RED = ["{python}", "-c", "import sys; print('1 failed'); sys.exit(1)"]
EXCLUDE = ["tasks/**", "ledger.md", "ops.jsonl", "HANDOFF.md", "notes/**"]  # the records, as this repo's code scope leaves them out
SCOPES = {"code": {"exclude": EXCLUDE}, "all": {}}


def _config(command=OK, require="code", scopes=SCOPES, parts=None, push=None, ci=None) -> dict:
    gate = {"command": command, "scopes": scopes} if parts is None else {"parts": parts, "scopes": scopes}
    if push:
        gate["push"] = push
    if ci:
        gate["ci"] = ci
    if require:
        gate["require"] = require
    return {**CONFIG, "gate": gate}


def _target(root, config) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "context.toml").write_text(_toml(config), encoding="utf-8")
    (root / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (root / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    (root / "CLAUDE.md").write_text(f"# contract\n\nframework: {FRAMEWORK}\n", encoding="utf-8")
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "a.py").write_text("a = 1\n", encoding="utf-8")
    (root / "src" / "b.py").write_text("b = 1\n", encoding="utf-8")


@pytest.fixture(scope="module")
def _template(tmp_path_factory):
    root = tmp_path_factory.mktemp("gate-template") / "repo"
    _target(root, _config())
    _init(root)
    return root


@pytest.fixture
def repo(tmp_path, _template):
    root = tmp_path / "repo"
    shutil.copytree(_template, root)
    return root


def gate_of(root, **edits) -> G.Gate:
    if edits:
        (root / "context.toml").write_text(_toml(_config(**edits)), encoding="utf-8")
    return load(root).gate


def code_id(root) -> str:
    g = gate_of(root)
    return G.scope_id(root, g.scopes["code"], G.listing(root, g))


# -- the id: content, not commits (zanzibar GS-1) -------------------------------------------


def test_the_id_survives_git_add_and_git_commit_and_moves_on_an_edit(repo):
    (repo / "src" / "c.py").write_text("c = 1\n", encoding="utf-8")  # untracked: still read
    before = code_id(repo)
    git(repo, "add", "src/c.py")
    assert code_id(repo) == before, "git add moved the id"
    git(repo, "commit", "-q", "-m", "c")
    assert code_id(repo) == before, "git commit moved the id"
    (repo / "src" / "c.py").write_text("c = 2\n", encoding="utf-8")
    assert code_id(repo) != before, "an edit to a file in scope left the id where it was"


def test_the_id_survives_a_commit_of_a_deletion_or_rename(repo):
    """zanzibar's 2026-09-05b defect: a pending deletion hashed differently from a committed one,
    so a green row went stale on the commit of a rename."""
    (repo / "src" / "b.py").unlink()  # pending: still in the index
    (repo / "src" / "a.py").rename(repo / "src" / "a2.py")  # pending: a in the index, a2 untracked
    pending = code_id(repo)
    git(repo, "add", "-A", "src")
    git(repo, "commit", "-q", "-m", "delete and rename")
    assert code_id(repo) == pending


def test_control_a_deletion_or_a_rename_does_move_the_id(repo):
    """The control for the pin above: skipping a deleted path must not hide the deletion."""
    start = code_id(repo)
    (repo / "src" / "b.py").unlink()
    deleted = code_id(repo)
    assert deleted != start
    (repo / "src" / "a.py").rename(repo / "src" / "a2.py")
    assert code_id(repo) not in (start, deleted)


def test_an_excluded_file_does_not_move_the_scope_id_and_does_move_the_whole_tree_s(repo):
    g = gate_of(repo)
    before = G.scope_ids(repo, g)
    (repo / "tasks").mkdir()
    (repo / "tasks" / "CE-9-x.md").write_text("---\ntitle: x\n---\n", encoding="utf-8")
    after = G.scope_ids(repo, g)
    assert after["code"] == before["code"] and after["all"] != before["all"]


def test_a_changed_scope_definition_matches_no_old_row(repo):
    before = code_id(repo)
    g = gate_of(repo, scopes={"code": {"exclude": [*EXCLUDE, "nothing/**"]}})
    assert G.scope_id(repo, g.scopes["code"]) != before


def test_the_id_is_never_invented(repo, tmp_path):
    g = gate_of(repo)
    with pytest.raises(Refusal, match="covers no file"):
        G.scope_id(repo, G.Scope("none", include=("nowhere/**",)))
    bare = tmp_path / "bare"
    bare.mkdir()
    (bare / "a.py").write_text("a\n", encoding="utf-8")
    with pytest.raises(Refusal, match="git"):
        G.scope_id(bare, g.scopes["code"])


@pytest.mark.parametrize(
    "glob,path,hit",
    [
        ("**", "a/b/c.py", True), ("tasks/**", "tasks/x.md", True), ("tasks/**", "tasks/closed/x.md", True),
        ("tasks/**", "tasksx/y.md", False), ("**/*.md", "README.md", True), ("**/*.md", "a/b.md", True),
        ("*.md", "a/b.md", False), ("*.md", "b.md", True), ("docs/?.md", "docs/a.md", True), ("docs/?.md", "docs/ab.md", False),
        ("HANDOFF.md", "HANDOFF.md", True), ("HANDOFF.md", "x/HANDOFF.md", False), ("a.b", "axb", False),
    ],
)
def test_globs_span_directories_only_with_two_stars(glob, path, hit):
    assert bool(G._glob(glob).fullmatch(path)) is hit


@pytest.mark.parametrize(
    "gate,match",
    [
        ({"comand": []}, r"\[gate\] has unknown key 'comand'"),
        ({"command": "pytest"}, r"`command` is 'pytest'"),
        ({"scopes": {"Code": {}}}, r"names a scope 'Code'"),
        ({"scopes": {"code": {"exclude": "tasks/**"}}}, r"`exclude` is 'tasks/\*\*'"),
        ({"scopes": {"code": {"exclud": []}}}, r"unknown key 'exclud'"),
        ({"scopes": {"code": {"exclude": ["../x"]}}}, r"not a path relative"),
        ({"command": ["x"], "require": "code"}, r"`require` names scope 'code', which is not declared"),
        ({"scopes": {"code": {}}, "require": "code"}, r"sets `require` but no `command`"),
        ({"ledger": "C:/runs.jsonl"}, r"not a path relative"),
        # [gate.parts] (CE-181)
        ({"command": ["x"], "parts": {"a": {"command": ["x"], "scope": "s"}}, "scopes": {"s": {}}}, r"either `command` or `parts`"),
        ({"parts": {"a": {"command": [], "scope": "s"}}, "scopes": {"s": {}}}, r"\[gate\.parts\.a\] `command` is \[\]"),
        ({"parts": {"a": {"command": ["x"]}}, "scopes": {"s": {}}}, r"\[gate\.parts\.a\] names no `scope`"),
        ({"parts": {"a": {"command": ["x"], "scope": "nope"}}, "scopes": {"s": {}}}, r"scope 'nope', which is not declared"),
        ({"parts": {"a": {"command": ["x"], "scope": "s", "timeout": 5}}, "scopes": {"s": {}}}, r"unknown key 'timeout'"),
        ({"parts": {"readers": {"command": ["x"], "scope": "s"}}, "scopes": {"s": {}}}, r"'readers', which is reserved"),
        ({"parts": {"all": {"command": ["x"], "scope": "s"}}, "scopes": {"s": {}}}, r"'all', which is reserved"),
        ({"parts": {"A": {"command": ["x"], "scope": "s"}}, "scopes": {"s": {}}}, r"names a part 'A'"),
        ({"parts": "x"}, r"`parts` is not a table"),
        ({"parts": {"a": {"command": ["x"], "scope": "s"}}, "scopes": {"s": {"readers": ["t::r"]}}}, r"`parts` and a scope with `readers`"),
    ],
)
def test_the_gate_table_refuses_what_it_does_not_know(gate, match):
    with pytest.raises(Refusal, match=match):
        G.from_dict(gate)


def test_a_gate_of_parts_parses_in_declared_order_with_require_and_no_command():
    g = G.from_dict({"parts": {"b": {"command": ["x"], "scope": "s"}, "a": {"command": ["{python}", "y"], "scope": "s"}}, "scopes": {"s": {}}, "require": "s"})
    assert [p.name for p in g.parts] == ["b", "a"] and g.parts[0].command == ("x",) and g.parts[0].scope == "s" and g.command == ()
    assert g.parts[1].argv() == [sys.executable, "y"]
    assert G.from_dict({"command": [], "parts": {"a": {"command": ["x"], "scope": "s"}}, "scopes": {"s": {}}}).parts, "an empty `command`, as the kit's template ships it, is no command"


# -- the run ledger --------------------------------------------------------------------------


def test_a_green_run_covers_its_scopes_until_a_file_in_scope_changes(repo):
    g = gate_of(repo)
    assert G.status(repo, g, require="code")[0] == 1
    code, line = G.run(repo, g, session="2026-10-14g", actor=ACTOR)
    assert code == 0 and line.startswith("gate PASSED in ") and "(1 passed)" in line, line
    (row,) = G.read_rows(repo / g.ledger)
    assert row["status"] == "PASSED" and row["session"] == "2026-10-14g" and set(row["scopes"]) == {"all", "code"}
    assert G.status(repo, g, require="code")[0] == 0
    (repo / "HANDOFF.md").write_text("# HANDOFF\n\nedited\n", encoding="utf-8")  # out of the code scope
    code, text = G.status(repo, g, require="code")
    assert code == 0 and "all: NOT covered" in text and "code: covered" in text, text
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    code, text = G.status(repo, g, require="code")
    assert code == 1 and "code: NOT covered" in text and "(no run on it)" in text, text


def test_a_red_run_after_a_green_one_on_the_same_files_uncovers_them(repo):
    """The command changes in the Gate, not in context.toml: a context.toml edit would move the
    code scope's id (it is in the scope) and test nothing about the rows."""
    g = gate_of(repo)
    assert G.run(repo, g)[0] == 0
    red = dataclasses.replace(g, command=tuple(RED))
    assert G.run(repo, red)[0] == 1
    assert G.status(repo, red, require="code")[0] == 1
    assert G.status(repo, g, require="code")[0] == 1, "the newest row on these files is red, whatever its command"


def test_a_row_counts_only_for_the_command_configured_now(repo):
    g = gate_of(repo)
    assert G.run(repo, g)[0] == 0
    assert G.status(repo, g, require="code")[0] == 0
    other = dataclasses.replace(g, command=("{python}", "-c", "pass"))  # the same files: only the command differs
    code, text = G.status(repo, other, require="code")
    assert code == 1 and "code: NOT covered" in text, text


def test_a_run_whose_files_change_while_it_runs_counts_for_nothing(repo):
    touch = ["{python}", "-c", "open('src/a.py', 'a').write(chr(35))"]  # no backslash: conftest's _toml does not escape one
    g = gate_of(repo, command=touch)
    code, line = G.run(repo, g)
    assert code == 1 and line.startswith("gate INCONSISTENT") and "code" in line, line
    (row,) = G.read_rows(repo / g.ledger)
    assert row["scopes"] == {} and row["moved"] == ["all", "code"]
    assert G.status(repo, g, require="code")[0] == 1


def test_a_run_records_each_scope_whose_files_did_not_move_while_it_ran(repo):
    """A change outside a scope during a run (another session's op-log line) moves only the ids
    that cover it: the run is recorded on the rest, and names the moved ones, so a concurrent
    engine write never voids the code scope's result (review of 2026-10-14g, F2)."""
    oplog = ["{python}", "-c", "open('ops.jsonl', 'a').write(chr(123) + chr(125) + chr(10)); print('1 passed')"]
    g = gate_of(repo, command=oplog)
    code, line = G.run(repo, g)
    assert code == 0 and line.startswith("gate PASSED") and "not recorded on all: their files changed while it ran" in line, line
    (row,) = G.read_rows(repo / g.ledger)
    assert row["status"] == "PASSED" and set(row["scopes"]) == {"code"} and row["moved"] == ["all"], row
    code, text = G.status(repo, g, require="code")
    assert code == 0 and "code: covered" in text and "all: NOT covered" in text, text


def test_the_run_ledger_is_gitignored_and_a_tracked_one_is_refused(repo):
    g = gate_of(repo)
    G.run(repo, g)
    assert (repo / ".context" / "gate" / ".gitignore").read_text(encoding="utf-8") == "*\n"
    assert git(repo, "status", "--porcelain", "--untracked-files=all", ".context") == ""
    (repo / "context.toml").write_text(_toml({**_config(), "gate": {**_config()["gate"], "ledger": "runs.jsonl"}}), encoding="utf-8")
    with pytest.raises(Refusal, match="runs.jsonl is tracked or not gitignored"):
        G.run(repo, load(repo).gate)


def test_a_git_that_cannot_run_is_named_not_read_as_an_unignored_ledger(repo, tmp_path, monkeypatch):
    g = gate_of(repo)
    G.run(repo, g)
    nowhere = tmp_path / "empty-path"
    nowhere.mkdir()
    monkeypatch.setenv("PATH", str(nowhere))  # a real condition: git is not found, nothing stdlib is patched
    with pytest.raises(Refusal, match="could not run") as e:
        G._ledger_path(repo, g)
    assert "tracked or not gitignored" not in str(e.value)


def test_no_command_is_refused_with_its_remedy(repo):
    with pytest.raises(Refusal, match=r"\[gate\] has no `command`"):
        G.run(repo, gate_of(repo, command=[], require=""))


# -- the commit refusal (P7) -----------------------------------------------------------------


def _engine(root) -> tuple[Engine, str]:
    e = Engine(root, today=lambda: TODAY)
    return e, e.session_start(actor=ACTOR)


def test_commit_refuses_a_code_path_no_green_run_covers_and_takes_a_records_path(repo):
    e, key = _engine(repo)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    with pytest.raises(Refusal, match=r"src/a.py is in gate scope 'code', which no green gate run covers") as r:
        e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR)
    assert "context-engine gate run" in r.value.remedy
    with pytest.raises(Refusal, match="src is in gate scope 'code'"):
        e.commit(["src"], "CE-1: code", session=key, actor=ACTOR)
    (repo / "HANDOFF.md").write_text(NOTE.format(key=key), encoding="utf-8")
    assert e.commit(["HANDOFF.md"], "records only", session=key, actor=ACTOR).startswith("committed ")
    assert G.run(repo, gate_of(repo))[0] == 0
    assert e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR).startswith("committed ")


def test_commit_refuses_a_deleted_code_path_too_and_checks_nothing_without_require(repo):
    e, key = _engine(repo)
    git(repo, "rm", "-q", "src/b.py")
    with pytest.raises(Refusal, match="src/b.py is in gate scope 'code'"):
        e.commit(["src/b.py"], "CE-1: delete", session=key, actor=ACTOR)
    gate_of(repo, require="")
    e = Engine(repo, today=lambda: TODAY)
    assert e.commit(["src/b.py", "context.toml"], "CE-1: delete", session=key, actor=ACTOR).startswith("committed ")


# -- the CLI ---------------------------------------------------------------------------------


def test_the_cli_runs_the_gate_and_requires_green(repo, capsys, monkeypatch):
    monkeypatch.chdir(repo)
    assert main(["gate", "status", "--require", "code"]) == 1
    assert "code: NOT covered" in capsys.readouterr().out
    assert main(["gate", "run"]) == 0
    assert capsys.readouterr().out.startswith("gate PASSED")
    assert main(["gate", "status", "--require", "code"]) == 0
    assert "require code: green" in capsys.readouterr().out
    assert main(["gate", "status", "--require", "nope"]) == 2
    assert "no gate scope named 'nope'" in capsys.readouterr().err
    p = subprocess.run(["git", "check-ignore", "-q", ".context/gate/runs.jsonl"], cwd=repo)
    assert p.returncode == 0
    rows = [json.loads(x) for x in (repo / ".context/gate/runs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["status"] for r in rows] == ["PASSED"]


def test_manual_mode_s_by_hand_id_is_the_engine_s(repo):
    """manual-mode § The scoped gate computes the id by hand (DEC-20): its recipe, followed with
    nothing but git and hashlib, gives the engine's id."""
    import hashlib

    (repo / "src" / "b.py").unlink()  # step 1: a listed file the tree lacks is skipped
    (repo / "notes").mkdir()
    (repo / "notes" / "n.md").write_text("excluded\n", encoding="utf-8")
    scope = gate_of(repo).scopes["code"]
    raw = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=repo, capture_output=True).stdout
    listed = sorted({p for p in raw.split(b"\0") if p})
    spec = json.dumps({"include": sorted(scope.include), "exclude": sorted(scope.exclude), "readers": sorted(scope.readers)}, sort_keys=True)
    h = hashlib.sha256(f"context-engine-gate/g1/code/{spec}".encode() + b"\0")
    for rel in listed:
        if not scope.matches(rel.decode()) or not (repo / rel.decode()).exists():
            continue
        data = (repo / rel.decode()).read_bytes()
        h.update(rel + b"\0" + f"{len(data)}:{hashlib.sha256(data).hexdigest()}".encode() + b"\0")
    assert G.scope_id(repo, scope) == f"g1/code:{h.hexdigest()[:16]}"


# -- the guard on the exclusions (scope_guard) -------------------------------------------------

GUARDED = '''
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def test_reads_code():
    assert (ROOT / "src" / "a.py").read_text()


def test_reads_a_record():
    assert (ROOT / "HANDOFF.md").read_text()


def test_lists_the_records():
    assert list((ROOT / "notes").iterdir())


def test_starts_a_process_in_the_repo():
    subprocess.run(["git", "status", "--short"], cwd=ROOT, capture_output=True)


def test_starts_a_process_elsewhere(tmp_path):
    subprocess.run(["git", "--version"], cwd=tmp_path, capture_output=True)


def test_the_reader():
    assert (ROOT / "notes" / "n.md").read_text()
'''


@pytest.mark.parametrize("guard", ["on", "off"])
def test_the_scope_guard_fails_a_test_that_reads_an_excluded_path_unless_it_is_a_reader(repo, guard):
    """The exclusions fail open, so a survey is not enough: the guard fails, in the suite itself,
    any test that opens or lists an excluded path or starts a process in the repo; a reader
    passes. With the guard off (the control), every one of them passes."""
    (repo / "notes").mkdir()
    (repo / "notes" / "n.md").write_text("a note\n", encoding="utf-8")
    scopes = {"code": {"exclude": EXCLUDE, "readers": ["test_guarded.py::test_the_reader"]}}
    gate_of(repo, scopes=scopes)
    (repo / "conftest.py").write_text("from context_engine.scope_guard import pytest_runtest_makereport, pytest_runtest_protocol  # noqa: F401\n", encoding="utf-8")
    (repo / "test_guarded.py").write_text(GUARDED, encoding="utf-8")
    env = {**os.environ, "CE_SCOPE_GUARD": guard}
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", "test_guarded.py"],
                       cwd=repo, capture_output=True, text=True, env=env, timeout=300)
    failed = sorted(set(re.findall(r"^FAILED test_guarded.py::(\w+)", p.stdout, re.MULTILINE)))
    if guard == "off":
        assert failed == [] and p.returncode == 0, p.stdout
        return
    assert p.returncode == 1 and failed == ["test_lists_the_records", "test_reads_a_record", "test_starts_a_process_in_the_repo"], p.stdout
    assert "opened HANDOFF.md" in p.stdout and "listed notes/" in p.stdout and "started a process in ./" in p.stdout, p.stdout


IMPORTS = '''
import importlib
import importlib.metadata
import os
import pkgutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LISTED = []
sys.addaudithook(lambda event, args: LISTED.append(args[0]) if event == "os.listdir" else None)


def refreshed(use):
    """Run `use` with the import system's caches stale; it did list the root."""
    importlib.invalidate_caches()
    LISTED.clear()
    use()
    assert any(os.path.abspath(p or ".") == str(ROOT) for p in LISTED if not isinstance(p, int)), LISTED


def test_imports_a_module():
    refreshed(lambda: importlib.import_module("plain"))


def test_asks_for_a_version():
    refreshed(lambda: importlib.metadata.version("pytest"))


def test_imports_a_module_that_lists_the_records():
    importlib.import_module("lister")


def test_imports_a_module_the_scope_excludes():
    importlib.import_module("notes.mod")


def test_lists_the_modules_of_the_records():
    assert list(pkgutil.iter_modules([str(ROOT / "notes")]))


def test_lists_the_root_after_an_import():
    refreshed(lambda: importlib.import_module("plain2"))
    os.listdir(ROOT)
'''


def test_the_scope_guard_blames_no_test_for_the_import_system_s_directory_cache(repo):
    """An import, or a version lookup, lists a `sys.path` directory whenever its cache is stale, which any test can
    meet by chance: no read of the test's (CE-396). A listing by the test, by the code an import runs or by
    `pkgutil`, and an excluded module's own file, are reads still."""
    (repo / "notes").mkdir()
    (repo / "notes" / "mod.py").write_text("", encoding="utf-8")
    for name in ("plain", "plain2"):
        (repo / f"{name}.py").write_text("", encoding="utf-8")
    (repo / "lister.py").write_text("import os\nos.listdir('notes')\n", encoding="utf-8")
    gate_of(repo)
    (repo / "conftest.py").write_text("from context_engine.scope_guard import pytest_runtest_makereport, pytest_runtest_protocol  # noqa: F401\n", encoding="utf-8")
    (repo / "test_imports.py").write_text(IMPORTS, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in (G.PART_ENV, "CE_SCOPE_GUARD")}
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", "test_imports.py"],
                       cwd=repo, capture_output=True, text=True, env=env, timeout=300)
    failed = sorted(set(re.findall(r"^FAILED test_imports.py::(\w+)", p.stdout, re.MULTILINE)))
    assert p.returncode == 1 and failed == ["test_imports_a_module_that_lists_the_records", "test_imports_a_module_the_scope_excludes",
                                            "test_lists_the_modules_of_the_records", "test_lists_the_root_after_an_import"], p.stdout
    assert "opened notes/mod.py" in p.stdout and "listed notes/" in p.stdout and "listed ./" in p.stdout, p.stdout


def test_readers_are_a_part_keyed_on_every_file_so_a_change_outside_the_scope_re_runs_only_them(repo):
    """A reader reads what its scope excludes, so a change there leaves the scope covered and its
    readers not: `gate status --require code+readers` says so, and `gate run --readers` re-runs
    just them (their names appended to the command)."""
    echo = ["{python}", "-c", "import sys; print(' '.join(sys.argv[1:]) or 'all')"]
    scopes = {"code": {"exclude": EXCLUDE, "readers": ["tests/test_r.py::test_reads"]}}
    g = gate_of(repo, command=echo, scopes=scopes)
    assert G.run(repo, g)[0] == 0
    assert G.status(repo, g, require="code+readers")[0] == 0
    (repo / "HANDOFF.md").write_text("# HANDOFF\n\nedited\n", encoding="utf-8")
    code, text = G.status(repo, g, require="code")
    assert code == 0 and "code: covered" in text and "require code: green" in text, text
    code, text = G.status(repo, g, require="code+readers")
    assert code == 1 and "code: covered" in text and "code+readers: NOT covered" in text and "gate run --readers" in text, text
    code, line = G.run(repo, g, readers=True)
    assert code == 0 and line.startswith("gate readers PASSED") and "(tests/test_r.py::test_reads)" in line, line
    rows = G.read_rows(repo / g.ledger)
    assert rows[-1]["part"] == "readers" and set(rows[-1]["scopes"]) == {"code+readers"} and rows[-1]["args"] == ["tests/test_r.py::test_reads"]
    assert G.status(repo, g, require="code+readers")[0] == 0
    (repo / "src" / "a.py").write_text("a = 3\n", encoding="utf-8")
    code, text = G.status(repo, g, require="code+readers")
    assert code == 1 and "require code+readers: red: run `context-engine gate run`" in text, "a readers run never covers the scope itself"
    with pytest.raises(Refusal, match="no gate scope named 'all\\+readers'"):
        G.status(repo, g, require="all+readers")
    with pytest.raises(Refusal, match="no gate scope names `readers`"):
        G.run(repo, gate_of(repo, scopes=SCOPES), readers=True)


def test_commit_checks_only_the_scope_so_an_engine_write_after_the_gate_run_does_not_refuse_it(repo):
    """The readers' id covers every file, the op log included, so every engine write moves it (this
    session's or a concurrent one's). The commit of a code path is checked on the scope alone: a
    green whole-gate run on exactly these code files still counts after an op-log line lands
    (review of 2026-10-14g, F1); a change to the code itself is still refused."""
    scopes = {"code": {"exclude": EXCLUDE, "readers": ["tests/test_r.py::test_reads"]}}
    g = gate_of(repo, scopes=scopes)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    assert G.run(repo, g)[0] == 0
    e, key = _engine(repo)  # an engine write: an op-log line moves the readers' id, not the scope's
    code, text = G.status(repo, g, require="code+readers")
    assert code == 1 and "code: covered" in text and "code+readers: NOT covered" in text, text
    assert e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR).startswith("committed ")
    (repo / "src" / "a.py").write_text("a = 3\n", encoding="utf-8")
    with pytest.raises(Refusal, match="src/a.py is in gate scope 'code', which no green gate run covers"):
        e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR)


def test_a_close_s_own_writes_leave_step_2_s_run_covering_the_code_and_a_code_change_does_not(repo):
    """Clean close step 7 (procedures.md, CE-92) checks `gate status --require <scope>` instead of
    a second test run: the close's writes after step 2 (the ledger entry, the banner) are records,
    outside the code scope, so step 2's run still covers it; a code change after step 2 moves the
    id, so status is red and step 7 runs the gate again for that code change (never for records
    alone: a commit of only records and prose needs lint and the readers, US-27). The readers read those records (HANDOFF.md,
    the op log), so the close's writes leave `<scope>+readers` red: step 7 re-runs them
    (`gate run --readers`), as the full second run once did (review of 2026-10-16a)."""
    g = gate_of(repo, scopes={"code": {"exclude": EXCLUDE, "readers": ["tests/test_r.py::test_reads"]}, "all": {}})
    e, key = _engine(repo)
    assert G.run(repo, g, session=key, actor=ACTOR)[0] == 0  # step 2's gate
    assert G.status(repo, g, require="code+readers")[0] == 0  # step 2's run covered the readers too
    e.session_close(key, actor=ACTOR, rows="`CE-1` (closed)", summary=["built it"], receipts={"guards": "whole: gate 3 passed", "read": "board only"})
    e.banner_set("- my banner", e.banner().sha, session=key, actor=ACTOR)  # step 3
    code, text = G.status(repo, g, require="code")
    assert code == 0 and "code: covered" in text and "all: NOT covered" in text, text  # all moved: the close did write
    code, text = G.status(repo, g, require="code+readers")
    assert code == 1 and "code+readers: NOT covered" in text and "gate run --readers" in text, text  # the readers must re-run
    assert G.run(repo, g, readers=True, session=key, actor=ACTOR)[0] == 0
    assert G.status(repo, g, require="code+readers")[0] == 0
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")  # a code change after step 2
    code, text = G.status(repo, g, require="code")
    assert code == 1 and "code: NOT covered" in text, text


# -- a gate split into parts ([gate.parts], CE-181) ------------------------------------------

PARTS = {"unit": {"command": OK, "scope": "code"}, "docs": {"command": OK, "scope": "all"}}  # one command each: only the name tells their rows apart


def _parts(root) -> list[str]:
    return [r["part"] for r in G.read_rows(root / ".context/gate/runs.jsonl")]


@pytest.mark.criterion("AC-61")
def test_a_scope_is_covered_only_when_every_part_passed_on_its_files(repo):
    g = gate_of(repo, parts=PARTS)
    assert G.status(repo, g, require="code")[0] == 1
    code, out = G.run(repo, g, parts=["unit"])
    assert code == 0 and out.startswith("gate part unit PASSED in ") and out.endswith("gate: 1 part run: 1 PASSED"), out
    code, text = G.status(repo, g, require="code")
    assert code == 1 and "code: NOT covered" in text and "(part docs: no run on it)" in text and "part unit:" not in text, text
    assert G.run(repo, g, parts=["docs"])[0] == 0
    for key in ("code", "all", "code+parts", "all+parts"):
        code, text = G.status(repo, g, require=key)
        assert code == 0 and f"require {key}: green" in text, text
    rows = G.read_rows(repo / g.ledger)
    assert [r["part"] for r in rows] == ["unit", "docs"] and all(set(r["scopes"]) == {"all", "code"} for r in rows), rows


@pytest.mark.criterion("AC-60")
def test_a_close_stales_only_the_parts_that_read_its_writes_and_stale_re_runs_just_them(repo):
    """CE-181 (b): the close's writes (the ledger entry, the banner, HANDOFF.md) are outside the
    code scope, so a part keyed on it stays fresh; a part keyed on every file goes stale, and
    `gate run --stale` re-runs that part alone. Nothing in the close or the banner changes."""
    g = gate_of(repo, parts=PARTS)
    e, key = _engine(repo)
    assert G.run(repo, g, session=key, actor=ACTOR)[0] == 0  # step 2's gate: every part
    assert G.status(repo, g, require="code+parts")[0] == 0
    e.session_close(key, actor=ACTOR, rows="`CE-1` (closed)", summary=["built it"], receipts={"guards": "whole: gate 3 passed", "read": "board only"})
    e.banner_set("- my banner", e.banner().sha, session=key, actor=ACTOR)  # step 3: HANDOFF.md
    code, text = G.status(repo, g, require="code")
    assert code == 0 and "code: covered" in text, text  # the code is covered: docs's row recorded the code id too
    assert "part unit (scope code): fresh on " in text and "part docs (scope all): STALE on " in text, text
    code, text = G.status(repo, g, require="code+parts")
    assert code == 1 and text.splitlines()[-1] == "require code+parts: red: run `context-engine gate run --stale` (parts docs)", text
    n = len(G.read_rows(repo / g.ledger))
    code, out = G.run(repo, g, stale=True, session=key, actor=ACTOR)
    assert code == 0 and out.startswith("gate part docs PASSED") and "gate part unit" not in out, out
    assert _parts(repo)[n:] == ["docs"]
    assert G.status(repo, g, require="code+parts")[0] == 0
    code, out = G.run(repo, g, stale=True)
    assert code == 0 and out == "gate: every part is fresh and covers code: nothing to run", out
    assert len(_parts(repo)) == n + 1, "a --stale run with nothing stale wrote a row"


@pytest.mark.criterion("AC-60")
def test_a_code_change_stales_every_part(repo):
    g = gate_of(repo, parts=PARTS)
    assert G.run(repo, g)[0] == 0
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    code, text = G.status(repo, g, require="code")
    assert code == 1 and "(part unit: no run on it; part docs: no run on it)" in text, text
    assert G.run(repo, g, stale=True)[0] == 0
    assert _parts(repo) == ["unit", "docs", "unit", "docs"]
    assert G.status(repo, g, require="code+parts")[0] == 0


def test_a_part_whose_scope_misses_the_require_scope_is_stale_until_it_covers_that_too(repo):
    """A part keyed on a scope narrower than `require` (docs/** only) stays fresh on its own files
    when the code changes, but no longer covers the code: --stale must run it, or the require
    scope could never go green again by `--stale` alone."""
    (repo / "docs").mkdir()
    (repo / "docs" / "d.md").write_text("d\n", encoding="utf-8")
    scopes = {"code": {"exclude": EXCLUDE}, "all": {}, "prose": {"include": ["docs/**"]}}
    g = gate_of(repo, scopes=scopes, parts={"unit": {"command": OK, "scope": "code"}, "prose": {"command": OK, "scope": "prose"}})
    assert G.run(repo, g)[0] == 0
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    code, text = G.status(repo, g, require="code")
    assert code == 1 and "part prose (scope prose): STALE: it passed on g1/prose:" in text, text
    assert [p.name for p in G.stale_parts(G.read_rows(repo / g.ledger), g, G.scope_ids(repo, g))] == ["unit", "prose"]
    assert G.run(repo, g, stale=True)[0] == 0
    assert G.status(repo, g, require="code+parts")[0] == 0


def test_a_part_row_counts_only_for_that_part_and_its_command_now(repo):
    g = gate_of(repo, parts=PARTS)
    assert G.run(repo, g, parts=["unit"])[0] == 0
    ok, missing = G.covered(G.read_rows(repo / g.ledger), g, "code", code_id(repo))
    assert not ok and missing == ["docs"], "unit's row, of the same command, counted for docs"
    unit, docs = g.parts
    other = dataclasses.replace(g, parts=(dataclasses.replace(unit, command=("{python}", "-c", "pass")), docs))
    code, text = G.status(repo, other, require="code")
    assert code == 1 and "part unit: its newest run on it ran another command" in text, text
    assert G.run(repo, g, parts=["docs"])[0] == 0 and G.status(repo, g, require="code")[0] == 0
    red = dataclasses.replace(g, parts=(dataclasses.replace(unit, command=tuple(RED)), docs))
    assert G.run(repo, red, parts=["unit"])[0] == 1
    code, text = G.status(repo, g, require="code")
    assert code == 1 and "part unit: its newest run on it FAILED" in text, "the newest row of unit on these files is red, whatever its command"


def test_a_failing_part_does_not_stop_the_others_and_each_row_is_kept(repo):
    g = gate_of(repo, parts={"a": {"command": RED, "scope": "code"}, "b": {"command": OK, "scope": "code"}})
    code, out = G.run(repo, g)
    assert code == 1 and out.splitlines()[0].startswith("gate part a FAILED") and out.splitlines()[-1] == "gate: 2 parts run: 1 PASSED; FAILED: a", out
    assert [(r["part"], r["status"]) for r in G.read_rows(repo / g.ledger)] == [("a", "FAILED"), ("b", "PASSED")]
    code, text = G.status(repo, g, require="code")
    assert code == 1 and "(part a: its newest run on it FAILED)" in text and "part b (scope code): fresh" in text, text


def test_a_part_whose_files_move_while_it_runs_is_inconsistent_alone(repo):
    touch = ["{python}", "-c", "open('src/a.py', 'a').write(chr(35))"]  # no backslash: conftest's _toml does not escape one
    g = gate_of(repo, parts={"touch": {"command": touch, "scope": "code"}, "ok": {"command": OK, "scope": "code"}})
    code, out = G.run(repo, g)
    assert code == 1 and out.splitlines()[0].startswith("gate part touch INCONSISTENT") and out.endswith("; INCONSISTENT: touch"), out
    assert "the run counts for nothing; run it again; log " in out.splitlines()[0], out
    first, second = G.read_rows(repo / g.ledger)
    assert first["scopes"] == {} and first["moved"] == ["all", "code"] and first["part"] == "touch"
    assert second["status"] == "PASSED" and second["scopes"]["code"] == code_id(repo), "the next part ran on the new files"
    code, text = G.status(repo, g, require="code")
    assert code == 1 and "(part touch: no run on it)" in text, text


def test_commit_refuses_a_code_path_until_every_part_passed_on_it_and_never_checks_freshness(repo):
    """The commit check is the require scope's coverage, as with one command: an op-log write
    after the run stales the part keyed on every file, and the commit still goes through; a code
    change is refused until every part passed on it."""
    g = gate_of(repo, parts=PARTS)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    assert G.run(repo, g)[0] == 0
    e, key = _engine(repo)  # an engine write: an op-log line moves `all`, so docs goes stale
    code, text = G.status(repo, g, require="code+parts")
    assert code == 1 and "code: covered" in text and "part docs (scope all): STALE" in text, text
    assert e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR).startswith("committed ")
    (repo / "src" / "a.py").write_text("a = 3\n", encoding="utf-8")
    assert G.run(repo, g, parts=["unit"])[0] == 0
    with pytest.raises(Refusal, match=r"src/a.py is in gate scope 'code', which no green gate run covers \(g1/code:\w+\); parts not passed on it: docs") as r:
        e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR)
    assert "context-engine gate run --stale" in r.value.remedy
    assert G.run(repo, g, stale=True)[0] == 0
    assert e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR).startswith("committed ")


@pytest.mark.criterion("AC-61")
def test_the_cli_runs_parts_and_requires_them(repo, capsys, monkeypatch):
    monkeypatch.chdir(repo)
    assert main(["gate", "run", "--stale"]) == 2 and "declares no parts" in capsys.readouterr().err  # one command: no parts
    assert main(["gate", "run", "--part", "x"]) == 2 and "declares no parts" in capsys.readouterr().err
    assert main(["gate", "status", "--require", "code+parts"]) == 2
    assert "no gate scope named 'code+parts'" in capsys.readouterr().err
    gate_of(repo, parts=PARTS)
    assert main(["gate", "run", "--part", "unit"]) == 0
    assert capsys.readouterr().out.startswith("gate part unit PASSED")
    assert main(["gate", "run", "--part", "nope"]) == 2
    assert "no gate part named 'nope'" in capsys.readouterr().err
    assert main(["gate", "run", "--stale"]) == 0
    assert capsys.readouterr().out.startswith("gate part docs PASSED")
    assert main(["gate", "status", "--require", "code+parts"]) == 0
    assert "require code+parts: green" in capsys.readouterr().out
    (repo / "HANDOFF.md").write_text("moved\n", encoding="utf-8")  # outside the code scope: code stays covered, but the docs part (scope all) is STALE
    assert main(["gate", "status", "--require", "code"]) == 0
    capsys.readouterr()
    assert main(["gate", "status", "--require", "code+parts"]) == 1
    out = capsys.readouterr().out
    assert "part docs (scope all): STALE" in out and "part unit (scope code): fresh" in out and "require code+parts: red" in out, out
    assert main(["gate", "run", "--stale"]) == 0
    capsys.readouterr()
    (repo / "src" / "a.py").write_text("a = 3\n", encoding="utf-8")  # a code change: every part is STALE again, and status says so
    assert main(["gate", "status", "--require", "code+parts"]) == 1
    out = capsys.readouterr().out
    assert "part unit (scope code): STALE" in out and "part docs (scope all): STALE" in out and "require code+parts: red" in out, out
    assert main(["gate", "run", "--stale"]) == 0
    capsys.readouterr()
    assert main(["gate", "run", "--part", "unit", "--part", "docs"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "gate: 2 parts run: 2 PASSED"
    assert main(["gate", "run", "--readers"]) == 2 and "take no `--readers`" in capsys.readouterr().err
    assert main(["gate", "run", "--part", "unit", "--stale"]) == 2 and "`--part` with `--stale`" in capsys.readouterr().err
    assert main(["gate", "status", "--require", "code+readers"]) == 2 and "no gate scope named 'code+readers'" in capsys.readouterr().err


PART_LEAN = '''
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def test_reads_a_record():
    assert (ROOT / "HANDOFF.md").read_text()


def test_starts_a_process_in_the_repo():
    subprocess.run(["git", "status", "--short"], cwd=ROOT, capture_output=True)
'''


@pytest.mark.criterion("AC-235")
def test_the_scope_guard_keys_on_the_running_part_s_scope_not_require_s(repo):
    """A part is fresh on its own scope's id, so the guard checks its tests against that scope:
    a part keyed on every file may read the records (parts take no `readers`, so require's scope
    would leave it no remedy), and a part keyed on the code may not, whatever `require` is. Run
    outside `gate run` (no CE_GATE_PART), the guard keys on require and says so."""
    pytest_ = ["{python}", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE"]
    parts = {"unit": {"command": pytest_ + ["test_unit.py"], "scope": "code"}, "lean": {"command": pytest_ + ["test_lean.py"], "scope": "all"}}
    g = gate_of(repo, parts=parts)  # require = code
    with open(repo / ".gitignore", "a", encoding="utf-8") as f:
        f.write("\n__pycache__/\n")  # the parts' own bytecode, or each run moves the ids it runs on
    (repo / "conftest.py").write_text("from context_engine.scope_guard import pytest_runtest_makereport, pytest_runtest_protocol  # noqa: F401\n", encoding="utf-8")
    (repo / "test_lean.py").write_text(PART_LEAN, encoding="utf-8")
    (repo / "test_unit.py").write_text("def test_code():\n    assert open('src/a.py').read()\n", encoding="utf-8")
    code, out = G.run(repo, g)
    assert code == 0 and out.splitlines()[-1] == "gate: 2 parts run: 2 PASSED", out
    (repo / "test_unit.py").write_text(PART_LEAN, encoding="utf-8")  # the code's part now reads a record
    code, out = G.run(repo, g, parts=["unit"])
    log = (repo / G.read_rows(repo / g.ledger)[-1]["log"]).read_text(encoding="utf-8", errors="replace")
    assert code == 1 and "in gate part 'unit'" in log and "opened HANDOFF.md" in log and "started a process in ./" in log, log
    assert "move the test to a part keyed on a scope that holds the path" in log and "`readers`, which" not in log, log
    env = {k: v for k, v in os.environ.items() if k not in (G.PART_ENV, "CE_SCOPE_GUARD")}
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", "test_lean.py"],
                       cwd=repo, capture_output=True, text=True, env=env, timeout=300)
    assert p.returncode == 1 and "run outside `context-engine gate run`" in p.stdout and "gate run --part <name>" in p.stdout, p.stdout


# -- US-27: a commit of prose and records needs no test run; a test is always code (CE-273) -----


def _with_tests_root(repo, **edits) -> Engine:
    """The fixture repo with `[guards] tests` set (as this repo's is), so G-V5 reads it."""
    cfg = _config(**edits)
    cfg["guards"] = {**CONFIG["guards"], "tests": ["tests"]}
    (repo / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests" / "test_x.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
    return Engine(repo, today=lambda: TODAY)


@pytest.mark.criterion("AC-232")
def test_g_v5_fails_a_required_scope_that_excludes_a_test_and_passes_one_that_keeps_them(repo):
    def reds(e) -> list[str]:
        return [f"{f.path}: {f.message}" for f in e.lint() if f.guard == "G-V5"]

    assert reds(_with_tests_root(repo)) == []  # the code scope keeps tests/
    e = _with_tests_root(repo, scopes={"code": {"exclude": EXCLUDE + ["tests/**"]}, "all": {}})
    assert reds(e) == ["context.toml: `[gate.scopes.code]` leaves out tests/test_x.py, a test: a commit changing it would need no gate run"]
    assert reds(_with_tests_root(repo, scopes={"code": {"exclude": EXCLUDE + ["tests/**"]}, "all": {}}, require="")) == []  # no refusal to protect
    e = _with_tests_root(repo, scopes={"code": {"exclude": EXCLUDE + ["tests/**"]}, "all": {}})
    assert [f.remedy for f in e.lint() if f.guard == "G-V5"][0].startswith("take it out of `exclude`")


@pytest.mark.criterion("AC-232")
def test_a_commit_adding_a_test_is_refused_until_the_gate_runs(repo):
    g = gate_of(repo)
    assert G.run(repo, g)[0] == 0
    e, key = _engine(repo)
    (repo / "tests").mkdir()
    (repo / "tests" / "test_new.py").write_text("def test_new():\n    pass\n", encoding="utf-8")
    with pytest.raises(Refusal, match=r"tests/test_new.py is in gate scope 'code', which no green gate run covers") as r:
        e.commit(["tests/test_new.py"], "CE-1: a test", session=key, actor=ACTOR)
    assert "context-engine gate run" in r.value.remedy
    assert G.run(repo, g)[0] == 0
    assert e.commit(["tests/test_new.py"], "CE-1: a test", session=key, actor=ACTOR).startswith("committed ")


@pytest.mark.criterion("AC-270")
def test_a_record_an_op_line_names_commits_under_a_scope_covering_it_while_code_is_dirty(repo):
    """With a required scope covering every file, a record an engine write named commits while
    uncovered code is dirty; the code, and a hand edit no op line names, are still refused (CE-211)."""
    g = gate_of(repo, require="all", scopes={"all": {}})
    e, key = _engine(repo)
    rec = e.new("task", "A task", pri="LATER", session=key, actor=ACTOR)
    rel = os.path.relpath(rec.path, repo).replace(os.sep, "/")
    (repo / "src" / "a.py").write_text("a = 99\n", encoding="utf-8")
    with pytest.raises(Refusal, match=re.escape(f"{rel} is in gate scope 'all'")):
        G.check_commit(repo, g, [rel])
    G.check_commit(repo, g, [rel], named={rel})
    assert e.commit([rel], "a record", session=key, actor=ACTOR).startswith("committed ")
    with pytest.raises(Refusal, match="src/a.py is in gate scope 'all'"):
        e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR)
    (repo / "HANDOFF.md").write_text("# hand edited\n", encoding="utf-8")
    with pytest.raises(Refusal, match="HANDOFF.md is in gate scope 'all'"):
        e.commit(["HANDOFF.md"], "a hand edit", session=key, actor=ACTOR)


@pytest.mark.criterion("AC-230")
def test_a_prose_and_records_only_commit_needs_no_gate_run(repo):
    """With prose and records outside the required scope, a commit of only them is not refused and
    runs nothing (no new row in the run ledger); a code path in the same tree still is."""
    scopes = {"code": {"exclude": EXCLUDE + ["docs/**"]}, "all": {}}
    g = gate_of(repo, scopes=scopes)
    assert G.run(repo, g)[0] == 0
    ledger = repo / ".context" / "gate" / "runs.jsonl"
    before = ledger.read_text(encoding="utf-8")
    e, key = _engine(repo)
    (repo / "docs").mkdir()
    (repo / "docs" / "guide.md").write_text("# Guide\n\nprose\n", encoding="utf-8")
    (repo / "tasks").mkdir(exist_ok=True)
    (repo / "tasks" / "T-1.md").write_text("---\ntype: Readme\n---\n\n# a task\n", encoding="utf-8")
    code, text = G.status(repo, g, require="code")
    assert code == 0 and "require code: green" in text, text  # the edits did not move the code id
    assert e.commit(["docs/guide.md", "tasks/T-1.md"], "prose and a record", session=key, actor=ACTOR).startswith("committed ")
    assert ledger.read_text(encoding="utf-8") == before, "a commit of prose and records ran or recorded a gate"
    (repo / "src" / "x.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(Refusal, match="src/x.py is in gate scope 'code'"):
        e.commit(["src/x.py"], "CE-1: code", session=key, actor=ACTOR)
    # the code is now NOT covered (src/x.py is uncommitted and new): prose and records still go through
    assert G.status(repo, g, require="code")[0] != 0
    (repo / "docs" / "guide2.md").write_text("# Guide 2\n\nmore prose\n", encoding="utf-8")
    assert e.commit(["docs/guide2.md"], "more prose", session=key, actor=ACTOR).startswith("committed ")
    assert ledger.read_text(encoding="utf-8") == before


def test_the_templates_commented_code_scope_parses_and_keeps_the_tests():
    """The kit template's commented example, uncommented, is a scope an adopter can use as is: it
    leaves the records out and keeps the tests in (G-V5, AC-232)."""
    import tomllib

    from context_engine import bootstrap as B

    lines = (B.KIT / "context.toml.template").read_text(encoding="utf-8").splitlines()
    start = lines.index("# [gate.scopes.code]")
    block = []
    for ln in lines[start:]:
        if not ln.startswith("# "):
            break
        block.append(ln[2:])
    raw = tomllib.loads("\n".join(block))
    g = G.from_dict({"command": OK, "require": "code", "scopes": raw["gate"]["scopes"]})
    code = g.scopes["code"]
    assert code.matches("tests/x.py") and code.matches("src/x.py")
    assert not code.matches("tasks/CE-1.md") and not code.matches("HANDOFF.md")
    # CE-323: the default `[working] register` is outside the scope, or a residual-filing `task close` stales the gate
    register = tomllib.loads((B.KIT / "context.toml.template").read_text(encoding="utf-8"))["working"]["register"]
    assert register == "docs/invariants.md" and not code.matches(register)


# -- G-V3: one gate run per working tree (CE-135) -------------------------------------------


def _holding(tmp_path) -> tuple[list[str], object, object]:
    """A gate command that writes `started`, then waits for `go` (30 s at most, so a broken
    test cannot hang the gate). The markers are outside the repo, so they move no scope id."""
    started, go, script = tmp_path / "held-started", tmp_path / "held-go", tmp_path / "held.py"
    script.write_text("import os, sys, time\n"
                      "open(sys.argv[1], 'w').close()\n"
                      "for _ in range(600):\n    if os.path.exists(sys.argv[2]): break\n    time.sleep(0.05)\n", encoding="utf-8")
    return ["{python}", script.as_posix(), started.as_posix(), go.as_posix()], started, go


def _wait_for(path) -> None:
    import time

    for _ in range(600):
        if path.exists():
            return
        time.sleep(0.05)
    raise AssertionError(f"{path} never appeared")


def _hold(root, g, started, go, **kw):
    """Start `G.run` on a thread; return it once its command is running. `release()` ends it."""
    import threading

    box = {}
    t = threading.Thread(target=lambda: box.update(out=G.run(root, g, **kw)))
    t.start()
    _wait_for(started)

    def release():
        go.write_text("", encoding="utf-8")
        t.join(60)
        assert not t.is_alive()
        return box["out"]

    return release


@pytest.mark.parametrize("shape", ["command", "parts"])
def test_a_second_gate_run_in_the_same_tree_is_refused_and_names_the_first(repo, tmp_path, shape):
    hold, started, go = _holding(tmp_path)
    g = gate_of(repo, command=hold) if shape == "command" else gate_of(repo, parts={"a": {"command": OK, "scope": "code"}, "b": {"command": hold, "scope": "code"}})
    release = _hold(repo, g, started, go, session="2026-12-05h", actor=ACTOR)
    try:
        with pytest.raises(Refusal, match=r"gate lock \(session 2026-12-05h, actor .*pid \d+") as err:
            G.run(repo, g, session="2026-12-05i", actor=ACTOR)
        assert "context-engine gate status" in err.value.remedy
        logs = sorted((repo / ".context" / "gate").glob("*.log"))
        assert len(logs) == (1 if shape == "command" else 2)  # the first run's own: the refused one wrote none
    finally:
        code, _ = release()
    assert code == 0
    rows = G.read_rows(repo / g.ledger)
    assert [r["session"] for r in rows] == ["2026-12-05h"] * (1 if shape == "command" else 2)
    g = gate_of(repo, command=OK) if shape == "command" else gate_of(repo, parts={"a": {"command": OK, "scope": "code"}})
    assert G.run(repo, g, session="2026-12-05j", actor=ACTOR)[0] == 0  # the lock was let go


def test_the_cli_refuses_a_gate_run_while_another_holds_the_tree(repo, tmp_path, capsys, monkeypatch):
    hold, started, go = _holding(tmp_path)
    g = gate_of(repo, command=hold)
    release = _hold(repo, g, started, go)
    monkeypatch.chdir(repo)
    try:
        assert main(["gate", "run"]) == 2
        err = capsys.readouterr().err
        assert "gate lock" in err and "gate status" in err, err
    finally:
        release()


def test_a_gate_run_in_another_working_tree_is_not_held_by_this_one(repo, tmp_path):
    hold, started, go = _holding(tmp_path)
    g = gate_of(repo, command=hold)
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "tree")
    other = tmp_path / "other"
    git(repo, "worktree", "add", str(other), "-b", "other")
    release = _hold(repo, g, started, go)
    try:
        (other / ".context").mkdir(exist_ok=True)  # untracked: a worktree has its own
        code, line = G.run(other, gate_of(other, command=OK))
        assert code == 0 and line.startswith("gate PASSED"), line
    finally:
        release()


def test_a_gate_lock_whose_holder_died_lets_the_next_run_in(repo):
    g = gate_of(repo)
    lock = repo / ".context" / "gate" / G.RUN_LOCK
    lock.parent.mkdir(parents=True, exist_ok=True)
    (lock.parent / ".gitignore").write_text("*" + chr(10), encoding="utf-8")  # as `gate run` leaves a ledger directory
    code = ("import sys, time\n"
            "from context_engine.lock import RunLock\n"
            "RunLock(sys.argv[1], 'a dead run').__enter__()\n"
            "print('locked', flush=True)\n"
            "time.sleep(60)\n")
    p = subprocess.Popen([sys.executable, "-c", code, str(lock)], stdout=subprocess.PIPE, text=True)
    try:
        assert p.stdout.readline().strip() == "locked"
        with pytest.raises(Refusal, match="a dead run"):
            G.run(repo, g)
    finally:
        p.kill()
        p.wait()
    assert lock.exists()  # the file stays; the lock does not
    assert G.run(repo, g)[0] == 0


def test_the_gate_lock_is_in_no_scope_id(repo, tmp_path):
    hold, started, go = _holding(tmp_path)
    g = gate_of(repo, command=hold)
    before = code_id(repo)
    release = _hold(repo, g, started, go)
    try:
        assert (repo / ".context" / "gate" / G.RUN_LOCK).exists()
        assert code_id(repo) == before
    finally:
        code, line = release()
    assert code == 0 and "PASSED" in line, line  # a lock inside the id would have made it INCONSISTENT or moved


# -- push checks and the detached run (CE-279, US-29) ---------------------------------------


def _seen(tmp_path):
    """A push check that appends the {rev} it was given to a file outside the repo (no scope id moves)."""
    out = tmp_path / "seen.txt"
    return out, ["{python}", "-c", "import sys; open(sys.argv[1], 'a').write(sys.argv[2] + chr(10))", out.as_posix(), "{rev}"]


def _committed(root, **edits) -> G.Gate:
    """Write the gate config and commit it: a push needs a clean `require` scope."""
    g = gate_of(root, **edits)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "config")
    return g


def _head(root) -> str:
    return git(root, "rev-parse", "HEAD").strip()


@pytest.mark.criterion("AC-240")
@pytest.mark.parametrize(
    "push,match",
    [
        ({"Linux": {"command": ["x"]}}, r"names a check 'Linux'"),
        ({"all": {"command": ["x"]}}, r"names a check 'all'"),
        ({"a": {"command": ["x"]}}, r"which a part or a single-command row already uses"),
        ({"x": {"command": []}}, r"\[gate\.push\.x\] `command` is \[\]"),
        ({"x": {"command": ["x"], "scope": "code"}}, r"unknown key 'scope'"),
        ({"x": "y"}, r"\[gate\.push\.x\] is not a table"),
        ("x", r"`push` is not a table"),
    ],
)
def test_push_checks_parse_and_refuse_bad_tables(push, match):
    raw = {"parts": {"a": {"command": ["x"], "scope": "s"}}, "scopes": {"s": {}}, "push": push}
    with pytest.raises(Refusal, match=match):
        G.from_dict(raw)
    good = G.from_dict({"command": ["x"], "scopes": {"s": {}}, "push": {"linux": {"command": ["{python}", "t.py", "{rev}"]}}})
    assert good.push == (G.PushCheck("linux", ("{python}", "t.py", "{rev}")),)
    assert good.push[0].argv("abc")[1:] == ["t.py", "abc"]


@pytest.mark.criterion("AC-240")
@pytest.mark.criterion("AC-244")
def test_a_push_row_never_covers_a_scope(repo, tmp_path):
    g = _committed(repo, push={"linux": {"command": OK}})
    ledger = G._ledger_path(repo, g)
    row, _ = G._run_push_check(repo, ledger, g.push[0], _head(repo), None, None, "r1", G._head_content(repo, g, _head(repo)))
    assert row["status"] == G.PASSED and row["scopes"] == {} and row["kind"] == "push"
    assert row["content"] == {"code": G.scope_ids(repo, g)["code"]}  # CE-300: held apart from scopes
    code, text = G.status(repo, g, "code")
    assert code == 1 and "code: NOT covered" in text and "push linux: passed on commit" in text
    with pytest.raises(Refusal, match="no green gate run covers"):
        G.check_commit(repo, g, ["src/a.py"])


def _push_rows_of(repo, g):
    return [r for r in G.read_rows(repo / g.ledger) if r.get("kind") == "push"]


def _commit_file(repo, path, text):
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text, encoding="utf-8")
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", f"edit {path}")


@pytest.mark.criterion("AC-244")
def test_a_records_only_commit_after_a_passed_push_check_skips_it_on_the_code_content(repo, tmp_path):
    out, cmd = _seen(tmp_path)
    g = _committed(repo, push={"seen": {"command": cmd}})
    assert G.run(repo, g, push=True)[0] == 0
    _commit_file(repo, "tasks/x.md", "a task\n")
    code, reply = G.run(repo, g, push=True)
    assert code == 0 and "same code content" in reply, reply
    assert len(out.read_text(encoding="utf-8").split()) == 1 and len(_push_rows_of(repo, g)) == 1
    code, text = G.status(repo, g, "code+push")
    assert code == 0 and "push seen: covered on commit" in text, text


@pytest.mark.criterion("AC-244")
def test_a_code_commit_re_runs_the_push_check(repo, tmp_path):
    out, cmd = _seen(tmp_path)
    g = _committed(repo, push={"seen": {"command": cmd}})
    assert G.run(repo, g, push=True)[0] == 0
    _commit_file(repo, "src/a.py", "a = 2\n")
    assert G.run(repo, g, push=True)[0] == 0
    rows = _push_rows_of(repo, g)
    assert len(out.read_text(encoding="utf-8").split()) == 2 and len(rows) == 2
    assert rows[0]["content"] != rows[1]["content"] and rows[1]["content"]


@pytest.mark.criterion("AC-244")
def test_a_push_check_run_after_head_moved_records_no_content(repo, tmp_path):
    out, cmd = _seen(tmp_path)
    moving = ["{python}", "-c", "import subprocess; open('src/b.py', 'w').write(__import__('sys').argv[1] + chr(10)); subprocess.run(['git', 'commit', '-aqm', 'moved'], check=True)", "{rev}"]
    g = _committed(repo, push={"moves-head": {"command": moving}, "seen": {"command": cmd}})
    before = _head(repo)
    code, reply = G.run(repo, g, push=True)
    rows = {r["part"]: r for r in _push_rows_of(repo, g)}
    assert code == 0, reply
    assert rows["moves-head"]["content"] != {} and rows["seen"]["commit"] == before and rows["seen"]["content"] == {}
    mid = _head(repo)
    assert mid != before
    assert G.run(repo, g, push=True)[0] == 0  # not covered by the old row: the new HEAD holds other code
    assert out.read_text(encoding="utf-8").split() == [before, mid]


@pytest.mark.criterion("AC-244")
def test_a_dirty_tree_matching_a_passed_content_does_not_cover_head(repo, tmp_path):
    out, cmd = _seen(tmp_path)
    g = _committed(repo, push={"seen": {"command": cmd}})
    assert G.run(repo, g, push=True)[0] == 0
    _commit_file(repo, "src/a.py", "a = 2\n")
    (repo / "src" / "a.py").write_text("a = 1\n", encoding="utf-8")  # the passed content, by hand, uncommitted
    code, text = G.status(repo, g, "code+push")
    assert code == 1 and "push seen: NOT passed" in text, text
    with pytest.raises(Refusal, match="uncommitted changes"):
        G.run(repo, g, push=True)


@pytest.mark.criterion("AC-244")
@pytest.mark.parametrize(
    "rows,content,covered",
    [
        ([("s1", "X", "passed", "c"), ("s2", "X", "failed", "c")], {"code": "X"}, False),
        ([("s1", "X", "failed", "c"), ("s2", "X", "passed", "c")], {"code": "X"}, True),
        ([("s1", "X", "passed", "other")], {"code": "X"}, False),
        ([("s3", None, "passed", "c")], {"code": "X"}, True),
        ([("s1", "X", "passed", "c")], {}, False),
        ([("s1", "Y", "passed", "c")], {"code": "X"}, False),
    ],
    ids=["newer-failed", "newer-passed", "other-command", "pre-ce300-row-on-its-own-sha", "no-content", "other-id"],
)
def test_the_newest_push_run_on_a_content_decides(rows, content, covered):
    check = G.PushCheck("linux", ("c",))
    built = [{"kind": "push", "part": "linux", "commit": c, "status": G.PASSED if st == "passed" else G.FAILED, "command": [cmd],
              **({"content": {"code": cid}} if cid else {})} for c, cid, st, cmd in rows]
    assert (G.push_covering(built, check, "s3", content) is not None) is covered


@pytest.mark.criterion("AC-240")
def test_run_push_runs_the_check_on_the_sha_it_resolved_once_and_records_that_commit(repo, tmp_path):
    out, cmd = _seen(tmp_path)
    moving = ["{python}", "-c", "import subprocess; subprocess.run(['git', 'commit', '--allow-empty', '-qm', 'moved'], check=True)", "{rev}"]
    g = _committed(repo, push={"seen": {"command": cmd}, "moves-head": {"command": moving}})
    before = _head(repo)
    code, reply = G.run(repo, g, push=True)
    assert code == 0, reply
    assert out.read_text(encoding="utf-8").split() == [before]
    rows = [r for r in G.read_rows(repo / g.ledger) if r.get("kind") == "push"]
    assert [r["commit"] for r in rows] == [before, before] and _head(repo) != before


@pytest.mark.criterion("AC-240")
def test_run_push_skips_a_covered_local_gate_and_a_check_already_passed_on_head(repo, tmp_path):
    out, cmd = _seen(tmp_path)
    g = _committed(repo, push={"seen": {"command": cmd}})
    assert G.run(repo, g, push=True)[0] == 0
    first = len(G.read_rows(repo / g.ledger))
    code, reply = G.run(repo, g, push=True)
    assert code == 0 and "not re-run" in reply and "already PASSED" in reply, reply
    assert len(G.read_rows(repo / g.ledger)) == first and len(out.read_text(encoding="utf-8").split()) == 1
    assert G.run(repo, g, push=True, fresh=True)[0] == 0  # --fresh: the literal "every push runs the whole gate"
    assert len(G.read_rows(repo / g.ledger)) == first + 2 and len(out.read_text(encoding="utf-8").split()) == 2


@pytest.mark.criterion("AC-240")
def test_run_push_after_an_engine_write_re_runs_only_the_readers_and_status_names_the_push_step(repo, tmp_path):
    """CE-267: an engine write (an op-log line, outside `code`) leaves the scope covered and the readers
    not. `--require code+push` then names `gate run --push` (not `--readers`: one step, no agent
    thinking), and that run executes the readers alone, never the whole command."""
    ran = tmp_path / "ran.txt"
    cmd = ["{python}", "-c", "import sys; open(sys.argv[1], 'a').write(' '.join(sys.argv[2:]) or 'all'); open(sys.argv[1], 'a').write(chr(10))", ran.as_posix()]
    out, seen = _seen(tmp_path)
    scopes = {"code": {"exclude": EXCLUDE, "readers": ["tests/test_r.py::test_reads"]}}
    g = _committed(repo, command=cmd, scopes=scopes, push={"seen": {"command": seen}})
    assert G.run(repo, g, push=True)[0] == 0
    assert ran.read_text(encoding="utf-8").split() == ["all"]
    _engine(repo)  # an engine write: not committed, which the push's dirty check allows (it checks `require` only)
    code, text = G.status(repo, g, "code+push")
    last = text.splitlines()[-1]
    assert code == 1 and "gate run --push" in last and "gate run --readers" not in last, text
    code, reply = G.run(repo, g, push=True)
    assert code == 0 and "gate readers PASSED" in reply and "already PASSED" in reply, reply
    assert ran.read_text(encoding="utf-8").split() == ["all", "tests/test_r.py::test_reads"]
    assert len(out.read_text(encoding="utf-8").split()) == 1
    assert G.status(repo, g, "code+push")[0] == 0


@pytest.mark.criterion("AC-240")
def test_require_plus_push_names_only_the_push_step_when_the_scope_is_not_covered(repo, tmp_path):
    """CE-267: a stale scope under `code+push` has one remedy, `gate run --push`: not the plain `gate run`
    too, and no stray `: ` where the reason was empty."""
    _, cmd = _seen(tmp_path)
    g = _committed(repo, push={"seen": {"command": cmd}})
    assert G.run(repo, g, push=True)[0] == 0
    (repo / "src" / "a.py").write_text("a = 3\n", encoding="utf-8")
    code, text = G.status(repo, g, "code+push")
    last = text.splitlines()[-1]
    assert code == 1 and last.startswith("require code+push: red: run `context-engine gate run --push`"), last
    assert "gate run`" not in last and ": :" not in last and last.count("run `") == 1, last


@pytest.mark.parametrize("case", ["green", "a-new-commit", "a-failed-check", "uncommitted"])
@pytest.mark.criterion("AC-240")
def test_require_plus_push_is_green_only_for_a_passed_check_on_head_and_a_clean_scope(repo, tmp_path, case):
    _, cmd = _seen(tmp_path)
    g = _committed(repo, push={"seen": {"command": RED if case == "a-failed-check" else cmd}})
    code, reply = G.run(repo, g, push=True)
    assert code == (1 if case == "a-failed-check" else 0), reply
    if case == "a-new-commit":
        _commit_file(repo, "src/a.py", "a = 3" + chr(10))  # a code change: a records-only commit would be covered (CE-300)
    if case == "uncommitted":
        (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    code, text = G.status(repo, g, "code+push")
    if case == "green":
        assert code == 0 and text.endswith("require code+push: green"), text
        return
    assert code == 1 and "require code+push: red" in text.splitlines()[-1], text
    assert {"a-new-commit": "NOT passed on commit", "a-failed-check": "its newest run on it FAILED", "uncommitted": "UNCOMMITTED"}[case] in text


@pytest.mark.criterion("AC-240")
def test_require_plus_push_names_what_is_missing_when_nothing_declares_a_push_check(repo):
    with pytest.raises(Refusal, match="declares no push check"):
        G.status(repo, gate_of(repo), "code+push")


@pytest.mark.criterion("AC-240")
def test_run_push_refuses_uncommitted_changes_in_the_require_scope_and_writes_nothing(repo, tmp_path):
    _, cmd = _seen(tmp_path)
    g = _committed(repo, push={"seen": {"command": cmd}})
    (repo / "src" / "new.py").write_text("n = 1\n", encoding="utf-8")  # untracked counts
    with pytest.raises(Refusal, match="uncommitted changes") as err:
        G.run(repo, g, push=True)
    assert "context-engine commit" in err.value.remedy
    assert G.read_rows(repo / g.ledger) == []


@pytest.mark.criterion("AC-240")
def test_plain_gate_run_never_runs_push_checks_and_push_flags_are_checked(repo, tmp_path):
    out, cmd = _seen(tmp_path)
    g = _committed(repo, push={"seen": {"command": cmd}})
    assert G.run(repo, g)[0] == 0
    assert not out.exists() and all(r.get("kind") != "push" for r in G.read_rows(repo / g.ledger))
    with pytest.raises(Refusal, match="`--fresh` without `--push`"):
        G.run(repo, g, fresh=True)
    with pytest.raises(Refusal, match="`--push` with `--readers`"):
        G.run(repo, g, push=True, stale=True)
    with pytest.raises(Refusal, match="declares no push check"):
        G.run(repo, gate_of(repo, push=None), push=True)


@pytest.mark.criterion("AC-240")
def test_a_gate_of_parts_runs_only_its_stale_parts_before_the_push_checks(repo, tmp_path):
    out, cmd = _seen(tmp_path)
    ran = tmp_path / "ran.txt"

    def mark(name):
        return ["{python}", "-c", "import sys; open(sys.argv[1], 'a').write(sys.argv[2] + chr(10))", ran.as_posix(), name]

    g = _committed(repo, command=None, parts={"a": {"command": mark("a"), "scope": "code"}, "b": {"command": mark("b"), "scope": "all"}},
                   push={"seen": {"command": cmd}}, scopes={"code": {"exclude": EXCLUDE}, "all": {}})
    assert G.run(repo, g, push=True)[0] == 0
    assert ran.read_text().split() == ["a", "b"]
    n = len(G.read_rows(repo / g.ledger))
    code, reply = G.run(repo, g, push=True)
    assert code == 0 and "not re-run" in reply and len(G.read_rows(repo / g.ledger)) == n
    assert G.status(repo, g, "code+push")[0] == 0
    (repo / "notes").mkdir(exist_ok=True)
    (repo / "notes" / "n.md").write_text("a record", encoding="utf-8")  # moves b's scope id, not a's
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "a note")
    ran.write_text("", encoding="utf-8")
    assert G.run(repo, g, push=True)[0] == 0
    assert ran.read_text().split() == ["b"]  # the stale part only, not every part


# -- the detached run -------------------------------------------------------------------------


def _kill_tree(pid: int) -> None:
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    else:
        import signal

        try:
            os.killpg(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def _detach(root, g, **kw) -> tuple[str, int]:
    code, reply = G.run(root, g, detach=True, session="2026-12-06c", actor=ACTOR, **kw)
    assert code == 0 and "started detached" in reply, reply
    m = re.search(r"run (\S+) \(pid (\d+)\)", reply)
    return m.group(1), int(m.group(2))


@pytest.mark.criterion("AC-241")
def test_a_detached_run_returns_at_once_holds_the_lock_until_it_ends_and_is_read_by_status_and_wait(repo, tmp_path):
    from context_engine import gate_detach as D

    hold, started, go = _holding(tmp_path)
    g = _committed(repo, command=hold)
    rid, pid = _detach(repo, g)
    try:
        _wait_for(started)
        ledger_dir = repo / ".context" / "gate"
        with pytest.raises(Refusal, match=rf"gate lock .*run {re.escape(rid)}"):
            G.run(repo, g)
        assert [(s["id"], k) for s, k in D.runs(ledger_dir)] == [(rid, "running")]
        assert f"detached run {rid}: RUNNING" in G.status(repo, g)[1]
        assert G.status(repo, g, "code")[0] == 1  # nothing finished: not green yet
        go.write_text("", encoding="utf-8")
        code, reply = D.wait(ledger_dir, rid, 60, poll=0.2)
    finally:
        _kill_tree(pid)
    assert code == 0 and reply.startswith("gate PASSED"), reply
    rows = G.read_rows(repo / g.ledger)
    assert [r["run"] for r in rows] == [rid] and rows[0]["session"] == "2026-12-06c"
    assert G.status(repo, g, "code")[0] == 0


@pytest.mark.criterion("AC-239")
def test_a_killed_detached_run_leaves_no_row_reads_abandoned_and_never_green(repo, tmp_path):
    from context_engine import gate_detach as D

    hold, started, go = _holding(tmp_path)  # `go` is never written: only the kill ends it
    g = _committed(repo, command=hold)
    rid, pid = _detach(repo, g)
    ledger_dir = repo / ".context" / "gate"
    try:
        _wait_for(started)
        assert [k for _, k in D.runs(ledger_dir)] == ["running"]
    finally:
        _kill_tree(pid)
    for _ in range(100):  # the OS lets the lock go when the process is gone
        if [k for _, k in D.runs(ledger_dir)] == ["abandoned"]:
            break
        import time

        time.sleep(0.1)
    assert [k for _, k in D.runs(ledger_dir)] == ["abandoned"]
    assert G.read_rows(repo / g.ledger) == []
    code, text = G.status(repo, g, "code")
    assert code == 1 and f"detached run {rid}: ABANDONED" in text
    with pytest.raises(Refusal, match="is abandoned"):
        D.wait(ledger_dir, rid, 5, poll=0.1)
    assert G.run(repo, gate_of(repo, command=OK))[0] == 0  # the lock is free for the next run


@pytest.mark.criterion("AC-241")
def test_a_detached_run_refused_by_a_held_lock_says_so_and_leaves_no_running_state(repo, tmp_path):
    from context_engine import gate_detach as D

    hold, started, go = _holding(tmp_path)
    g = _committed(repo, command=hold)
    release = _hold(repo, g, started, go, session="2026-12-06x", actor=ACTOR)
    try:
        with pytest.raises(Refusal, match=r"^refused: a gate run holds this tree's gate lock \(session 2026-12-06x"):  # the child's own refusal, not "did not start"
            G.run(repo, g, detach=True)
        assert [k for _, k in D.runs(repo / ".context" / "gate")] == ["refused"]
        assert "RUNNING" not in G.status(repo, g)[1]
    finally:
        release()


@pytest.mark.criterion("AC-241")
def test_a_running_file_whose_pid_lives_but_holds_no_lock_is_abandoned_and_a_run_that_just_finished_is_not(tmp_path):
    """A SIGKILLed child stays a zombie while its parent lives, and a pid can be reused: both pass `alive`, and the
    holder line outlives its holder. Only the lock itself says a run is running (B1, seen red on Linux)."""
    from context_engine import gate_detach as D
    from context_engine.lock import RunLock

    d = tmp_path / "gate"
    d.mkdir()
    st = {"id": "r1", "pid": os.getpid(), "state": "running"}  # a live pid
    D.write_state(d, "r1", st)
    (d / "run.lock").write_bytes(b"\x00" + b"session s, run r1")  # the holder line of a holder that is gone
    assert D.classify(d, st) == "abandoned"
    with RunLock(d / "run.lock", "session s, run r1"):
        assert D.classify(d, st) == "running"
    D.write_state(d, "r1", {**st, "state": "finished", "exit": 0, "reply": "ok"})  # it finished after `st` was read
    assert D.classify(d, st) == "finished"
    assert D.wait(d, "r1", 1, poll=0.1) == (0, "ok")


@pytest.mark.criterion("AC-241")
def test_wait_returns_the_exit_of_a_run_that_finished_between_its_read_and_its_probe(tmp_path, monkeypatch):
    from context_engine import gate_detach as D

    d = tmp_path / "gate"
    D.write_state(d, "r2", {"id": "r2", "pid": os.getpid(), "state": "running"})
    real = D.classify

    def classify(ledger_dir, st):  # the child finishes right after `wait` read "running"
        D.write_state(d, "r2", {**st, "state": "finished", "exit": 3, "reply": "red"})
        return real(ledger_dir, st)

    monkeypatch.setattr(D, "classify", classify)
    assert D.wait(d, "r2", 1, poll=0.1) == (3, "red")


@pytest.mark.criterion("AC-240")
def test_a_detached_push_with_uncommitted_changes_is_refused_by_the_caller_and_starts_nothing(repo):
    from context_engine import gate_detach as D

    g = _committed(repo, command=OK, push={"p": {"command": OK}})
    (repo / "dirty.txt").write_text("x", encoding="utf-8")
    with pytest.raises(Refusal, match="uncommitted changes"):
        G.run(repo, g, push=True, detach=True)
    assert D.runs(repo / ".context" / "gate") == []


@pytest.mark.criterion("AC-239")
def test_alive_never_kills_the_process_it_probes(tmp_path):
    from context_engine import gate_detach as D

    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], cwd=tmp_path)
    try:
        assert D.alive(p.pid) and D.alive(p.pid)
        import time

        time.sleep(0.5)  # TerminateProcess is asynchronous: give a kill time to show
        assert p.poll() is None and D.alive(p.pid)  # os.kill(pid, 0) is TerminateProcess on Windows
    finally:
        p.kill()
        p.wait()
    assert not D.alive(p.pid)


@pytest.mark.criterion("AC-241")
def test_gate_wait_returns_the_run_s_exit_and_reply_and_refuses_an_unknown_id(repo):
    from context_engine import gate_detach as D

    g = _committed(repo, command=RED)
    rid, pid = _detach(repo, g)
    try:
        code, reply = D.wait(repo / ".context" / "gate", rid, 60, poll=0.2)
    finally:
        _kill_tree(pid)
    assert code == 1 and "gate FAILED" in reply
    with pytest.raises(Refusal, match="no detached gate run 'nope'"):
        D.wait(repo / ".context" / "gate", "nope", 1)


# -- the targeted run (CE-306, DEC-428): a commit gate of minutes, never the push -------------------

ARGV = ["{python}", "-c", "import sys,pathlib; pathlib.Path('.context/gate/argv.txt').write_text(chr(10).join(sys.argv[1:]))"]  # outside every scope id


def _targeted(repo, **edits) -> tuple[Engine, str, G.Gate]:
    """The fixture repo with a tests root, an engine with a session, and its gate."""
    e = _with_tests_root(repo, **edits)
    return e, e.session_start(actor=ACTOR), gate_of(repo)


@pytest.mark.criterion("AC-250")
def test_a_tests_run_never_covers_the_scope_the_close_or_the_push(repo):
    _, _, g = _targeted(repo, push={"linux": {"command": OK}})
    code, line = G.run(repo, g, tests=["tests/test_x.py"])
    assert code == 0 and line.startswith("gate --tests PASSED"), line
    (row,) = G.read_rows(repo / g.ledger)
    assert row["kind"] == "tests" and row["part"] == "tests" and row["tests"] == ["tests/test_x.py"]
    assert "code" not in row["scopes"] and row["tested"] == {"code": code_id(repo)}
    assert G.status(repo, g, "code")[0] == 1
    assert G._local_covered(G.read_rows(repo / g.ledger), g, G.scope_ids(repo, g)) == "all"
    assert G.status(repo, g, "code+push")[0] == 1


@pytest.mark.criterion("AC-250")
def test_commit_takes_a_code_path_on_a_green_tests_run_on_its_current_id(repo):
    e, key, g = _targeted(repo)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    with pytest.raises(Refusal, match=r"src/a.py is in gate scope 'code', which no green gate run covers .*; no --tests run on it") as r:
        e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR)
    assert "gate run --tests" in r.value.remedy and "context-engine gate run`" in r.value.remedy
    assert G.run(repo, g, tests=["tests/test_x.py"])[0] == 0
    assert e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR).startswith("committed ")
    code, text = G.status(repo, g, "code")
    assert code == 1 and "code: a --tests run covers" in text and "(not the push)" in text and "tests tests/test_x.py" in text, text


@pytest.mark.criterion("AC-250")
def test_a_tests_run_goes_stale_when_any_code_file_changes_after_it(repo):
    e, key, g = _targeted(repo)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    (repo / "src" / "b.py").write_text("b = 2\n", encoding="utf-8")
    assert G.run(repo, g, tests=["tests/test_x.py"])[0] == 0
    assert e.commit(["src/a.py"], "CE-1: a", session=key, actor=ACTOR).startswith("committed ")
    assert e.commit(["src/b.py"], "CE-2: b", session=key, actor=ACTOR).startswith("committed ")  # one run, one commit per task: the id is content
    (repo / "src" / "a.py").write_text("a = 3\n", encoding="utf-8")
    assert G.run(repo, g, tests=["tests/test_x.py"])[0] == 0
    (repo / "src" / "b.py").write_text("b = 3\n", encoding="utf-8")  # any code file, committed or not
    with pytest.raises(Refusal, match="no --tests run on it"):
        e.commit(["src/a.py"], "CE-1: a", session=key, actor=ACTOR)
    assert G.run(repo, g, tests=["tests/test_x.py"])[0] == 0
    assert e.commit(["src/a.py"], "CE-1: a", session=key, actor=ACTOR).startswith("committed ")


@pytest.mark.criterion("AC-250")
def test_a_red_tests_run_after_a_green_one_on_the_same_files_uncovers_them(repo):
    flaky = ["{python}", "-c", "import sys,pathlib; sys.exit(1 if pathlib.Path('.context/gate/fail').exists() else 0)"]  # one command, red on demand
    _, _, g = _targeted(repo, command=flaky)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    assert G.run(repo, g, tests=["tests/test_x.py"])[0] == 0
    G.check_commit(repo, g, ["src/a.py"], ("tests",))  # taken
    (repo / ".context" / "gate" / "fail").write_text("", encoding="utf-8")
    assert G.run(repo, g, tests=["tests/test_x.py"])[0] == 1
    with pytest.raises(Refusal, match="its newest --tests run on it FAILED"):
        G.check_commit(repo, g, ["src/a.py"], ("tests",))
    assert "FAILED" in G.status(repo, g, "code")[1]
    (repo / ".context" / "gate" / "fail").unlink()
    assert G.run(repo, g, tests=["tests/test_x.py"])[0] == 0
    G.check_commit(repo, g, ["src/a.py"], ("tests",))
    other = dataclasses.replace(g, command=("{python}", "-c", "pass"))  # the same files: only the command differs
    with pytest.raises(Refusal, match="ran another command"):
        G.check_commit(repo, other, ["src/a.py"], ("tests",))


@pytest.mark.criterion("AC-250")
def test_a_commit_of_a_changed_test_file_needs_a_tests_run_that_names_it(repo):
    e, key, g = _targeted(repo)
    (repo / "tests" / "test_y.py").write_text("def test_y():\n    pass\n", encoding="utf-8")
    assert G.run(repo, g, tests=["tests/test_y.py"])[0] == 0
    with pytest.raises(Refusal, match=r"does not name the changed test file tests/test_x.py"):
        e.commit(["tests/test_x.py"], "CE-1: test", session=key, actor=ACTOR)
    assert G.run(repo, g, tests=["tests/test_x.py::test_x"])[0] == 0
    with pytest.raises(Refusal, match=r"does not name the changed test file tests/test_y.py"):
        e.commit(["tests"], "CE-1: tests", session=key, actor=ACTOR)  # a directory carries both
    assert e.commit(["tests/test_x.py"], "CE-1: test", session=key, actor=ACTOR).startswith("committed ")
    assert G.run(repo, g, tests=["tests"])[0] == 0  # a directory names every file under it
    assert e.commit(["tests"], "CE-1: tests", session=key, actor=ACTOR).startswith("committed ")
    git(repo, "rm", "-q", "tests/test_x.py")  # a deleted test cannot be run: nothing to name
    assert G.run(repo, g, tests=["tests/test_y.py"])[0] == 0
    assert e.commit(["tests/test_x.py"], "CE-1: drop", session=key, actor=ACTOR).startswith("committed ")


@pytest.mark.criterion("AC-250")
def test_a_tests_run_refuses_what_it_cannot_record_truly(repo):
    _, _, g = _targeted(repo)
    ok = ["tests/test_x.py"]

    def refused(match, gate=g, **kw):
        with pytest.raises(Refusal, match=match) as r:
            G.run(repo, gate, **{"tests": ok, **kw})
        assert r.value.remedy
        assert G.read_rows(repo / g.ledger) == [], "a refusal records nothing"

    for flag in ({"readers": True}, {"parts": ["a"]}, {"stale": True}, {"push": True}, {"fresh": True}):
        refused(r"`--tests` with `--readers`", **flag)
    refused("names no test", tests=[])
    refused("is an option", tests=["-k", "x"])
    refused("is not in the repo", tests=["tests/nope.py"])
    refused("is not a path relative", tests=["../x"])
    refused("is not a path relative", tests=["tests\\test_x.py"])
    refused("sets no `require`", gate=gate_of(repo, require=""))
    parts = gate_of(repo, parts={"a": {"command": OK, "scope": "code"}})
    refused(r"parts, which take no `--tests`", gate=parts)
    assert "--part" in pytest.raises(Refusal, G.run, repo, parts, tests=ok).value.remedy


@pytest.mark.criterion("AC-250")
def test_a_tests_run_appends_the_readers_and_counts_as_a_readers_run(repo):
    scopes = {"code": {"exclude": EXCLUDE, "readers": ["tests/test_x.py::test_x"]}, "all": {}}
    _, _, g = _targeted(repo, command=ARGV, scopes=scopes)
    (repo / "tests" / "test_y.py").write_text("def test_y():\n    pass\n", encoding="utf-8")
    assert G.run(repo, g, tests=["tests/test_y.py", "tests/test_x.py::test_x"])[0] == 0
    assert (repo / ".context" / "gate" / "argv.txt").read_text(encoding="utf-8").split() == ["tests/test_x.py::test_x", "tests/test_y.py"]
    (row,) = G.read_rows(repo / g.ledger)
    assert row["tests"] == ["tests/test_y.py", "tests/test_x.py::test_x"] and row["args"] == ["tests/test_x.py::test_x", "tests/test_y.py"]
    ids = G.scope_ids(repo, g)
    assert row["scopes"] == {"code+readers": ids["code+readers"]} and G.covering([row], g, "code+readers", ids["code+readers"])
    assert G.covering([row], g, "code", ids["code"]) is None


@pytest.mark.criterion("AC-250")
def test_a_tests_run_whose_code_moves_while_it_runs_counts_for_nothing(repo):
    touch = ["{python}", "-c", "open('src/a.py', 'a').write(chr(35))"]
    e, key, g = _targeted(repo, command=touch)
    code, line = G.run(repo, g, tests=["tests/test_x.py"])
    assert code == 1 and line.startswith("gate --tests INCONSISTENT"), line
    (row,) = G.read_rows(repo / g.ledger)
    assert row["tested"] == {} and row["status"] == "INCONSISTENT"
    with pytest.raises(Refusal, match="no --tests run on it"):
        e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR)
    oplog = ["{python}", "-c", "open('ops.jsonl', 'a').write(chr(123) + chr(125) + chr(10)); print('1 passed')"]  # moves the readers' id (every file), not `code`'s
    g = gate_of(repo, command=oplog, scopes={"code": {"exclude": EXCLUDE, "readers": ["tests/test_x.py::test_x"]}, "all": {}})
    assert G.run(repo, g, tests=["tests/test_x.py"])[0] == 0
    row = G.read_rows(repo / g.ledger)[-1]
    assert row["status"] == "PASSED" and row["tested"] == {"code": code_id(repo)} and row["moved"] == ["code+readers"] and row["scopes"] == {}, row


@pytest.mark.criterion("AC-250")
def test_the_cli_and_a_detached_run_pass_the_tests_through(repo, capsys, monkeypatch):
    _, _, g = _targeted(repo)
    monkeypatch.chdir(repo)
    assert main(["gate", "run", "--tests", "tests/test_x.py"]) == 0
    assert capsys.readouterr().out.startswith("gate --tests PASSED")
    assert main(["gate", "run", "--tests", "tests/test_x.py", "--readers"]) == 2
    seen = []
    monkeypatch.setattr(G.D, "spawn", lambda root, ledger_dir, argv, rid, *a, **kw: (seen.append(argv), (0, "started"))[1])
    assert G.run(repo, g, tests=["tests/test_x.py", "tests"], detach=True)[0] == 0
    (argv,) = seen
    assert argv[argv.index("gate"):argv.index("--run-id")] == ["gate", "run", "--tests", "tests/test_x.py", "tests"]


# -- pruning the detached run's files (CE-283) -------------------------------------------------


def _old_run(d, rid, state="finished", age=8 * 86400.0, **extra):
    """A detached run's state file and `.out`, both aged by `age` seconds."""
    import time
    from context_engine import gate_detach as D

    D.write_state(d, rid, {"id": rid, "state": state, **extra})
    out = d / f"{rid}.out"
    out.write_text("x", encoding="utf-8")
    for p in (D.state_path(d, rid), out):
        os.utime(p, (time.time() - age, time.time() - age))


def test_prune_deletes_old_finished_refused_and_abandoned_runs_beyond_the_newest_shown_and_never_a_running_one(tmp_path):
    from context_engine import gate_detach as D
    from context_engine.lock import RunLock

    d = tmp_path / "gate"
    d.mkdir()
    old = ["20260100T000000-bbb1"] + [f"20260101T0000{i:02d}-aaa{i}" for i in range(5)] + ["20260102T000000-bbb0"]
    _old_run(d, old[0], "running", pid=os.getpid())  # abandoned: it holds no lock
    for rid in old[1:6]:
        _old_run(d, rid)
    _old_run(d, old[6], "refused")
    young = "20260101T000002-eee0"
    _old_run(d, young, age=86400.0)
    live = "20260104T000000-ddd0"
    _old_run(d, live, "running", pid=os.getpid())
    with RunLock(d / "run.lock", f"session s, run {live}"):
        before = D.lines(d)
        gone = D.prune(d)
        after = D.lines(d)
    assert D.state_path(d, live).is_file() and (d / f"{live}.out").is_file()
    kept_new = sorted(old + [young])[-D.SHOWN:]
    expect = sorted(r for r in old + [young] if r not in kept_new and r != young)
    assert sorted(gone) == expect and old[0] in gone and young not in gone
    for rid in old + [young]:
        present = rid not in gone
        assert D.state_path(d, rid).exists() is present and (d / f"{rid}.out").exists() is present
    assert after == before


def test_prune_deletes_an_old_orphan_out_and_a_stale_tmp_and_keeps_a_young_orphan_and_a_foreign_file(tmp_path):
    import time
    from context_engine import gate_detach as D

    d = tmp_path / "gate"
    (d / D.DIR).mkdir(parents=True)
    old = time.time() - 8 * 86400
    files = {
        d / "20260101T000000-abcd.out": old,
        d / "20260102T000000-abce.out": time.time(),  # a child mid-start
        d / "notes.out": old,
        d / D.DIR / "x.tmp": old,
        d / D.DIR / "20260103T000000-abcf.tmp": time.time(),  # a child's write_state, before its os.replace
    }
    for p, t in files.items():
        p.write_text("x", encoding="utf-8")
        os.utime(p, (t, t))
    D.prune(d)
    assert [p.name for p in files if p.exists()] == ["20260102T000000-abce.out", "notes.out", "20260103T000000-abcf.tmp"]


def test_a_detached_start_prunes_old_runs_first(repo):
    from context_engine import gate_detach as D

    g = gate_of(repo, command=OK)
    ledger_dir = repo / ".context" / "gate"
    ids = [f"20260101T0000{i:02d}-aaa{i}" for i in range(4)]
    ledger_dir.mkdir(parents=True)
    (ledger_dir / ".gitignore").write_text("*\n", encoding="utf-8")
    for rid in ids:
        _old_run(ledger_dir, rid)
    rid, pid = _detach(repo, g)
    try:
        D.wait(ledger_dir, rid, 60, poll=0.2)
    finally:
        _kill_tree(pid)
    left = sorted(s["id"] for s, _ in D.runs(ledger_dir))
    assert left == sorted(ids[1:] + [rid]) and not (ledger_dir / f"{ids[0]}.out").exists()


def test_prune_never_raises_when_a_file_cannot_be_deleted(tmp_path, monkeypatch):
    from context_engine import gate_detach as D

    d = tmp_path / "gate"
    d.mkdir()
    ids = [f"20260101T0000{i:02d}-aaa{i}" for i in range(6)]
    for rid in ids:
        _old_run(d, rid)
    from pathlib import Path

    real = Path.unlink

    def unlink(self, *a, **k):
        if self.name == f"{ids[0]}.out":
            raise PermissionError("held")
        return real(self, *a, **k)

    monkeypatch.setattr(Path, "unlink", unlink)
    gone = D.prune(d)
    assert gone == ids[1:3] and (d / f"{ids[0]}.out").exists()


def test_prune_rechecks_a_run_before_deleting_it(tmp_path, monkeypatch):
    from context_engine import gate_detach as D

    d = tmp_path / "gate"
    d.mkdir()
    ids = [f"20260101T0000{i:02d}-aaa{i}" for i in range(5)]
    for rid in ids:
        _old_run(d, rid)
    real = D.classify
    seen: set = set()

    def classify(ledger_dir, st):  # abandoned on the first look, running when it is looked at again
        if st["id"] in seen:
            return "running"
        seen.add(st["id"])
        return real(ledger_dir, st)

    monkeypatch.setattr(D, "classify", classify)
    assert D.prune(d) == []
    assert all(D.state_path(d, r).is_file() for r in ids)


# -- CI as the whole gate: [gate.ci] (CE-339, DEC-458, DEC-464) --------------------------------

WF = ".github/workflows/gate.yml"
CI_CFG = {"workflow": WF, "repo": "o/r"}
REAL_GET = CI._get  # taken at import, before the conftest fixture stubs it


def _ci_run(sha, conclusion="success", status="completed", path=WF, rid=7, event="push"):
    return {"id": rid, "head_sha": sha, "path": path, "status": status, "conclusion": conclusion, "created_at": "2026-12-22T10:00:00Z", "run_attempt": 1, "event": event,
            "html_url": f"https://github.com/o/r/actions/runs/{rid}", "head_repository": {"full_name": "o/r"}}


def _ci_repo(repo, **edits) -> G.Gate:
    """A repo declaring [gate.ci], its workflow committed (a push needs a clean scope)."""
    (repo / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (repo / WF).write_text("name: gate\n", encoding="utf-8")
    return _committed(repo, ci=CI_CFG, **edits)


def _fake_ci(monkeypatch, runs_for):
    """CI answers ``runs_for(sha)`` for the sha in the query; returns the list of shas asked."""
    asked = []

    def get(url, headers):
        sha = url.split("head_sha=")[1].split("&")[0]
        asked.append(sha)
        return 200, {}, json.dumps({"workflow_runs": runs_for(sha)}).encode()

    monkeypatch.setattr(CI, "_get", get)
    return asked


@pytest.mark.criterion("AC-273")
def test_require_plus_push_with_ci_is_green_on_a_green_run_with_no_local_gate_run(repo, monkeypatch):
    g = _ci_repo(repo)
    assert not G.read_rows(repo / g.ledger)  # no local run of any kind
    _fake_ci(monkeypatch, lambda sha: [_ci_run(sha)])
    code, text = G.status(repo, g, "code+push")
    assert code == 0, text
    assert f"ci {WF}: green on commit {_head(repo)[:12]} (run 7," in text and text.endswith("require code+push: green")
    assert not G.read_rows(repo / g.ledger)


@pytest.mark.criterion("AC-273")
@pytest.mark.parametrize("runs,word,remedy", [
    (lambda sha: [], "NO RUN", "git push origin"),
    (lambda sha: [_ci_run(sha, status="in_progress", conclusion=None)], "RUNNING", "wait for the CI watcher"),
    (lambda sha: [_ci_run(sha, conclusion="failure")], "RED (failure)", "red gate"),
    (lambda sha: [_ci_run(sha, conclusion="cancelled")], "RED (cancelled)", "red gate"),
    (lambda sha: [_ci_run(sha, path=".github/workflows/pages.yml")], "NO RUN", "git push origin"),
    (lambda sha: [_ci_run(sha, conclusion="failure", event="pull_request")], "NO RUN", "git push origin"),
])
def test_require_plus_push_with_ci_is_red_for_every_verdict_but_green_and_names_the_step(repo, monkeypatch, runs, word, remedy):
    g = _ci_repo(repo)
    _fake_ci(monkeypatch, runs)
    code, text = G.status(repo, g, "code+push")
    assert code == 1 and word in text and remedy in text.splitlines()[-1] and ": red: " in text.splitlines()[-1], text


@pytest.mark.criterion("AC-273")
def test_require_plus_push_with_ci_is_red_when_ci_cannot_be_reached(repo, monkeypatch):
    g = _ci_repo(repo)

    def get(url, headers):
        raise OSError("offline")

    monkeypatch.setattr(CI, "_get", get)
    code, text = G.status(repo, g, "code+push")
    assert code == 1 and "UNKNOWN" in text and "never green" in text.splitlines()[-1]


@pytest.mark.criterion("AC-273")
def test_require_plus_push_with_ci_is_red_on_a_dirty_scope_and_after_head_moves_and_rev_checks_that_commit(repo, monkeypatch):
    g = _ci_repo(repo)
    ci_sha = _head(repo)
    asked = _fake_ci(monkeypatch, lambda sha: [_ci_run(sha)] if sha == ci_sha else [])
    assert G.status(repo, g, "code+push")[0] == 0
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")  # uncommitted code
    code, text = G.status(repo, g, "code+push")
    assert code == 1 and "UNCOMMITTED" in text
    assert G.status(repo, g, "code+push", rev=ci_sha)[0] == 0  # the commit is checked, not the tree
    git(repo, "checkout", "-q", "--", "src/a.py")
    _commit_file(repo, "src/b.py", "b = 2\n")  # HEAD moves: CI has no run on the new commit
    assert G.status(repo, g, "code+push")[0] == 1 and asked[-1] == _head(repo)
    code, text = G.status(repo, g, "code+push", rev=ci_sha)
    assert code == 0 and asked[-1] == ci_sha, text
    with pytest.raises(Refusal, match="--rev"):
        G.status(repo, g, "code", rev=ci_sha)


@pytest.mark.criterion("AC-273")
def test_require_plus_push_with_ci_still_needs_each_declared_push_check(repo, monkeypatch):
    g = _ci_repo(repo, push={"linux": {"command": OK}})
    _fake_ci(monkeypatch, lambda sha: [_ci_run(sha)])
    code, text = G.status(repo, g, "code+push")
    assert code == 1 and "push linux: NOT passed" in text and "gate run --push" in text.splitlines()[-1]
    assert G.run(repo, g, push=True)[0] == 0  # runs only the check
    assert G.status(repo, g, "code+push")[0] == 0
    assert not [r for r in G.read_rows(repo / g.ledger) if r.get("part") == "all"]


@pytest.mark.criterion("AC-273")
def test_plain_status_and_require_code_never_call_ci(repo):
    g = _ci_repo(repo)  # the conftest guard raises if anything reaches CI
    assert G.status(repo, g)[0] == 0
    assert G.status(repo, g, "code")[0] == 1  # not covered: and no network call
    with pytest.raises(Refusal, match=r"no push check and no \[gate.ci\]"):
        G.status(repo, gate_of(repo, ci=None), "code+push")


@pytest.mark.criterion("AC-273")
def test_a_workflow_file_without_gate_ci_is_never_read_as_the_whole_gate(repo):
    """Owner scope (2026-12-22): a private repo with few CI minutes runs a workflow for a few checks and keeps the whole
    gate local, so only `[gate.ci]` makes CI the whole gate. The conftest guard raises if anything reaches CI."""
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / WF).write_text("name: gate\n", encoding="utf-8")
    g = _committed(repo)  # a committed workflow, no [gate.ci]
    assert g.ci is None
    with pytest.raises(Refusal, match=r"no push check and no \[gate.ci\]"):
        G.status(repo, g, "code+push")
    g = _committed(repo, push={"linux": {"command": OK}})
    code, text = G.status(repo, g, "code+push")
    assert code == 1 and "require code+push: red" in text.splitlines()[-1] and "ci " not in text, text
    with pytest.raises(Refusal, match="--rev"):
        G.status(repo, g, "code+push", rev=_head(repo))  # --rev reads CI: not offered without [gate.ci]
    assert G.run(repo, g, push=True)[0] == 0  # the local whole gate, then the push check
    assert G.status(repo, g, "code+push")[0] == 0 and any(r.get("part") == "all" for r in G.read_rows(repo / g.ledger))


@pytest.mark.criterion("AC-273")
def test_run_push_with_ci_never_runs_the_local_gate_and_alone_is_refused(repo):
    g = _ci_repo(repo)
    with pytest.raises(Refusal, match=r"CI is this repo's push check"):
        G.run(repo, g, push=True)
    assert not G.read_rows(repo / g.ledger)
    g = _committed(repo, ci=CI_CFG, push={"linux": {"command": OK}})
    code, reply = G.run(repo, g, push=True)
    assert code == 0 and "CI is the whole gate" in reply, reply
    assert [r["part"] for r in G.read_rows(repo / g.ledger)] == ["linux"]


class _Handler(http.server.BaseHTTPRequestHandler):
    shas: list = []

    def do_GET(self):
        sha = self.path.split("head_sha=")[1].split("&")[0] if "head_sha=" in self.path else ""
        _Handler.shas.append(sha)
        body = json.dumps({"workflow_runs": [_ci_run(sha)] if sha == self.server.want else [_ci_run("f" * 40)]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.mark.criterion("AC-272")
def test_ci_verdict_reaches_status_over_a_real_http_server(repo, monkeypatch):
    g = _ci_repo(repo)
    srv = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    srv.want = _head(repo)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setattr(CI, "API", f"http://127.0.0.1:{srv.server_address[1]}")
        monkeypatch.setattr(CI, "_get", REAL_GET)
        code, text = G.status(repo, g, "code+push")
        assert code == 0, text
        assert _Handler.shas[-1] == srv.want
        srv.want = "0" * 40  # the server now holds runs of another commit only
        assert G.status(repo, g, "code+push")[0] == 1
    finally:
        srv.shutdown()
        srv.server_close()


# -- the per-clone test interpreter (CE-316) ----------------------------------------------------


def _name_test_python(root, text) -> None:
    (root / ".context-engine").mkdir(exist_ok=True)
    (root / ".context-engine" / "test-python").write_bytes(text.encode("utf-8") if isinstance(text, str) else text)


ON_TEST_PYTHON = [G.TEST_PYTHON, "-c", "print('1 passed')"]


def test_test_python_is_the_interpreter_this_clone_names(repo):
    words = [G.TEST_PYTHON, "-m", "x{test-python}"]
    assert G._test_python(repo, ["x", "-m"]) == ["x", "-m"]  # no placeholder: no file is needed
    for text, want in ((sys.executable, sys.executable), ("venv/bin/python\n", str(repo / "venv/bin/python")),
                       ("python3", "python3"), ("\ufeffpython3\r\n", "python3")):
        _name_test_python(repo, text)
        assert G._test_python(repo, words) == [want, "-m", "x{test-python}"], text
    _name_test_python(repo, sys.executable)
    g = gate_of(repo, command=ON_TEST_PYTHON)
    code, reply = G.run(repo, g)
    assert code == 0, reply
    assert G.read_rows(repo / g.ledger)[-1]["command"] == ON_TEST_PYTHON
    assert G.status(repo, g, "code")[0] == 0


def test_test_python_runs_a_part_and_a_push_check(repo):
    _name_test_python(repo, sys.executable)
    (repo / ".gitignore").write_text(".context-engine/\n", encoding="utf-8")
    g = _committed(repo, command=None, parts={"a": {"command": ON_TEST_PYTHON, "scope": "code"}}, push={"seen": {"command": ON_TEST_PYTHON}})
    code, reply = G.run(repo, g, push=True)
    assert code == 0, reply
    assert [(r["part"], r["status"]) for r in G.read_rows(repo / g.ledger)] == [("a", G.PASSED), ("seen", G.PASSED)]


@pytest.mark.parametrize("text", [None, "", "  \n", "a\nb\n", b"\xff\xfe\x00"])
@pytest.mark.parametrize("detach", [False, True])
def test_a_gate_without_its_test_python_is_refused_before_it_starts(repo, monkeypatch, text, detach):
    if text is not None:
        _name_test_python(repo, text)
    monkeypatch.setattr(G.D, "spawn", lambda *a, **kw: pytest.fail("a run was started"))
    for edits, push in (({"command": ON_TEST_PYTHON}, False),
                        ({"command": None, "parts": {"a": {"command": OK, "scope": "code"}}, "push": {"seen": {"command": ON_TEST_PYTHON}}}, True)):
        g = gate_of(repo, **edits)
        with pytest.raises(Refusal, match="does not name one interpreter"):
            G.run(repo, g, detach=detach, push=push)
    assert not (repo / ".context").exists()


def test_a_word_only_a_push_check_uses_refuses_no_local_run(repo):
    """CE-376: this clone names no test interpreter, and no local command asks for one."""
    g = gate_of(repo, push={"seen": {"command": ON_TEST_PYTHON}})
    assert G.run(repo, g)[0] == 0
    g = gate_of(repo, command=None, parts={"a": {"command": OK, "scope": "code"}}, push={"seen": {"command": ON_TEST_PYTHON}})
    for how in ({}, {"parts": ["a"]}, {"stale": True}):
        assert G.run(repo, g, **how)[0] == 0, how
    g = gate_of(repo, scopes={"code": {"exclude": EXCLUDE, "readers": ["test_r.py"]}}, push={"seen": {"command": ON_TEST_PYTHON}})
    assert G.run(repo, g, readers=True)[0] == 0


def test_only_the_parts_named_are_asked_for_their_interpreter(repo):
    g = gate_of(repo, command=None, parts={"a": {"command": OK, "scope": "code"}, "b": {"command": ON_TEST_PYTHON, "scope": "code"}})
    assert G.run(repo, g, parts=["a"])[0] == 0
    for how in ({"parts": ["b"]}, {}):
        with pytest.raises(Refusal, match="does not name one interpreter"):
            G.run(repo, g, **how)


@pytest.mark.parametrize("detach", [False, True])
@pytest.mark.parametrize("named", ["gone/bin/python", "no-such-interpreter-ce376"])
def test_a_test_interpreter_that_is_no_program_is_refused_before_the_run(repo, monkeypatch, named, detach):
    _name_test_python(repo, named)
    monkeypatch.setattr(G.D, "spawn", lambda *a, **kw: pytest.fail("a run was started"))
    with pytest.raises(Refusal, match="which is no program here"):
        G.run(repo, gate_of(repo, command=ON_TEST_PYTHON), detach=detach)
    assert not (repo / ".context").exists()


@pytest.mark.criterion("AC-318")
def test_a_close_with_paths_needs_the_gate_as_a_commit_does_and_writes_nothing_without_it(repo):
    """CE-375: refused before the item or the op log is touched; a green `--tests` run lets the one commit in."""
    e, key, g = _targeted(repo)
    item = e.new("task", "Code", session=key, actor=ACTOR).path
    e.commit([item.relative_to(repo).as_posix()], "CE-1: filed", session=key, actor=ACTOR)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    before = item.read_bytes(), (repo / "ops.jsonl").read_bytes()
    with pytest.raises(Refusal, match=r"CE-1 is not closed: src/a.py is in gate scope 'code'.*nothing was written"):
        e.close("CE-1", "done", session=key, actor=ACTOR, paths=["src/a.py"])
    assert (item.read_bytes(), (repo / "ops.jsonl").read_bytes()) == before
    assert G.run(repo, g, tests=["tests/test_x.py"])[0] == 0
    e.close("CE-1", "done", session=key, actor=ACTOR, paths=["src/a.py"])
    assert e.store.last_commit.sha, e.store.last_commit
    shown = subprocess.run(["git", "show", "--name-only", "--format=%s", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout.split("\n")
    assert shown[0] == "CE-1: done" and "src/a.py" in shown, shown
