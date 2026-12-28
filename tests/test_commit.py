"""The engine commits its writes by path (FRAMEWORK §5.5 rule 4, CE-45): every op log line HEAD
lacks, with the files those lines name (only the committing session's lines by default, CE-125;
`sweep` takes all), so a clean checkout of any commit passes lint on its own, and nothing
another session staged or left untracked goes into the commit. When it commits is the
`[engine] commit` policy (DEC-36, CE-55): at milestones by default, after every write, or only a
pause. The session's own commits take lines the same way (`context-engine commit`).

The sweep's own tests run under `every-write`, where each write commits, so each pins one case;
the policy's tests below them run under the default."""

import copy
import dataclasses
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import time
import types
from pathlib import Path

import pytest

from context_engine import commit as C
from context_engine import cli, mcp, ops
from context_engine.config import load
from context_engine.errors import Refusal
from context_engine.lock import FileLock
from context_engine.working import Engine

from test_working import ACTOR, CONFIG, FRAMEWORK, LEDGER, NOTE, TODAY
from conftest import ASK_BODY, _toml, sign_commits

CLAUDE = "Claude <noreply@anthropic.com>"  # the Co-Authored-By value of ACTOR, `claude-code/test` (CE-197)
EVERY = {**CONFIG, "engine": {**CONFIG["engine"], "commit": "every-write"}}  # the sweep's tests: each write commits


def git(root, *args, check=True):
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
    if check and p.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {p.stderr}")
    return p.stdout


def _write_target(root: Path, config: dict = EVERY) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "context.toml").write_text(_toml(config), encoding="utf-8")
    (root / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (root / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    (root / "CLAUDE.md").write_text(f"# contract\n\nframework: {FRAMEWORK}\n", encoding="utf-8")


def _init(root: Path, commit: bool = True) -> None:
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    git(root, "config", "core.autocrlf", "false")
    if commit:
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "base")


@pytest.fixture(scope="module")
def _template(tmp_path_factory):
    root = tmp_path_factory.mktemp("template") / "repo"
    _write_target(root)
    _init(root)
    return root


@pytest.fixture
def repo(tmp_path, _template):
    """A target repo under git with one base commit: a copy of one made once per module, which
    saves six git processes a test."""
    root = tmp_path / "repo"
    shutil.copytree(_template, root)
    return root


def eng(root, **config) -> Engine:
    cfg = load(root)
    return Engine(root, config=dataclasses.replace(cfg, **config) if config else cfg, today=lambda: TODAY)


def run(root, name, c, /, **kw):
    """An operation as the CLI and the MCP server run it (``Op.call``)."""
    o = ops.OPS[name]
    return o.call(o.target(root), c, **kw)


def start(root) -> ops.Caller:
    c = ops.Caller(actor=ACTOR)
    run(root, "session_start", c)
    return c


def head(root) -> str:
    return git(root, "rev-parse", "--short", "HEAD").strip()


def files_at(root, rev="HEAD") -> list[str]:
    return sorted(git(root, "show", "--name-only", "--format=", rev).split())


def count(root) -> int:
    return int(git(root, "rev-list", "--count", "HEAD"))


# -- what a commit carries -------------------------------------------------------------------


def test_a_mid_session_commit_passes_lint_on_its_own(repo, tmp_path):
    """The defect CE-45 fixes: the session commits its work by path, and a clean checkout of
    that commit must pass G-W7 without the op log lines still sitting in the shared tree."""
    c = start(repo)
    run(repo, "task_new", c, title="Build the parser")
    run(repo, "session_close", c, rows="CE-1 (filed)", summary=["filed"], guards="gate 3 passed", read="board")
    c = start(repo)
    run(repo, "task_touch", c, id="CE-1")
    (repo / "parser.py").write_text("x = 1\n", encoding="utf-8")
    git(repo, "add", "parser.py")
    task_file = next((repo / "tasks").glob("CE-1-*.md")).relative_to(repo).as_posix()
    git(repo, "add", task_file)  # a no-op when the engine committed it; else the old procedure's add
    # the per-task commit a session makes by path: its code and the board item, never `-A`
    git(repo, "commit", "-q", "-o", "parser.py", task_file, "-m", "CE-1: the parser", "-m", f"Session: {c.session}")
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(repo), str(clone))
    assert [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard == "G-W7"] == []
    assert git(repo, "status", "--porcelain").strip() == ""  # nothing of the engine's left dirty


def test_a_write_commits_its_record_with_its_op_line_and_nothing_else(repo):
    c = start(repo)
    (repo / "HANDOFF.md").write_text("# HANDOFF\n\n## Banner (2026-10-07b)\n\n- staged by someone else\n", encoding="utf-8")
    git(repo, "add", "HANDOFF.md")  # another session's staged edit: must stay staged, uncommitted
    (repo / "wip.py").write_text("y = 2\n", encoding="utf-8")  # untracked work: must stay untracked
    _, line = run(repo, "task_new", c, title="Build the parser")
    task_file = next((repo / "tasks").glob("CE-1-*.md")).relative_to(repo).as_posix()
    assert line.endswith(f"; committed {head(repo)}"), line
    assert files_at(repo) == sorted(["ops.jsonl", task_file])
    status = git(repo, "status", "--porcelain")
    assert "M  HANDOFF.md" in status and "?? wip.py" in status
    msg = git(repo, "log", "-1", "--format=%B")
    assert msg.splitlines()[0] == "Record CE-1: Build the parser"
    trailers = subprocess.run(["git", "interpret-trailers", "--parse"], cwd=repo, input=msg, capture_output=True, text=True, check=True).stdout
    assert trailers.splitlines() == [f"Session: {c.session}", f"Co-Authored-By: {CLAUDE}"]  # an agent actor's commit names it (CE-197)


def test_a_library_call_commits_too(repo):
    """Not only the CLI and MCP path: any write through the store commits when its lock is let go."""
    e = eng(repo)
    key = e.session_start(actor=ACTOR)
    before = count(repo)
    rec = e.new("task", "Straight from the library", session=key, actor=ACTOR)
    assert count(repo) == before + 1 and e.store.last_commit.sha == head(repo)
    assert files_at(repo) == sorted(["ops.jsonl", rec.path.relative_to(repo).as_posix()])


def test_one_operation_that_writes_twice_makes_one_commit(repo):
    """`ask answer` writes a decision, then closes the question: one operation, one commit."""
    c = start(repo)
    run(repo, "ask_new", c, title="Red or blue?", body=ASK_BODY)
    before = count(repo)
    _, line = run(repo, "ask_answer", c, id="ASK-1", words="blue", title="Blue it is")
    assert count(repo) == before + 1, line
    names = files_at(repo)
    assert "ops.jsonl" in names and any(n.startswith("decisions/DEC-1") for n in names) and any(n.startswith("tasks/ASK-1") for n in names)
    assert git(repo, "log", "-1", "--format=%s").strip() == "Record DEC-1, answering ASK-1: Blue it is"


@pytest.mark.criterion("AC-120")
def test_ask_new_answered_is_one_operation_and_one_commit(repo):
    """CE-111: `ask new --answered` files the question, writes the decision and closes the
    question: one milestone, so one commit carrying all three writes."""
    c = start(repo)
    before = count(repo)
    _, line = run(repo, "ask_new", c, title="Red or blue?", answered="blue", decision_title="Blue it is")
    assert count(repo) == before + 1, line
    names = files_at(repo)
    assert "ops.jsonl" in names and any(n.startswith("decisions/DEC-1") for n in names) and any(n.startswith("tasks/ASK-1") for n in names)
    assert git(repo, "log", "-1", "--format=%s").strip() == "Record DEC-1, answering ASK-1: Blue it is"


def test_an_operation_that_writes_twice_and_is_no_milestone_makes_one_commit(repo):
    """`record stamp` of two ids is two writes, each under its own lock, and no milestone (no
    batch of its own): the one commit is `Op.call`'s batch, which the milestone `ask answer`
    above no longer shows, its own batch covering it (CE-66)."""
    for n in (1, 2):
        (repo / "decisions").mkdir(exist_ok=True)
        (repo / "decisions" / f"DEC-{n}-by-hand.md").write_text(
            f"---\ntype: Decision\nid: DEC-{n}\ntitle: By hand {n}\nactor: owner\ndecided: 2026-10-08\n"
            f"session: 2026-10-08a\ndecision_status: BUILT\n---\n\nWords {n}.\n", encoding="utf-8")
    git(repo, "add", "decisions")
    git(repo, "commit", "-q", "-m", "two decisions by hand")
    c = start(repo)
    before = count(repo)
    _, line = run(repo, "record_stamp", c, ids=["DEC-1", "DEC-2"])
    assert count(repo) == before + 1, line
    names = files_at(repo)
    assert "decisions/DEC-1-by-hand.md" in names and "decisions/DEC-2-by-hand.md" in names, names


def test_the_session_ledger_is_committed_at_start_and_close(repo):
    c = start(repo)
    assert files_at(repo) == ["ledger.md", "ops.jsonl"]
    run(repo, "session_close", c, rows="none", summary=["nothing"], guards="gate 3 passed", read="board")
    assert files_at(repo) == ["ledger.md", "ops.jsonl"]
    assert git(repo, "log", "-1", "--format=%s").strip() == f"Close {c.session}: nothing"
    assert git(repo, "status", "--porcelain").strip() == ""


def test_the_mcp_tool_commits_as_the_cli_does(repo):
    state = ops.Caller(actor=ACTOR)
    mcp.make_tool(ops.OPS["session_start"], repo, state)()
    line = mcp.make_tool(ops.OPS["task_new"], repo, state)(title="Over MCP")
    assert line.endswith(f"; committed {head(repo)}"), line
    assert any(n.startswith("tasks/CE-1") for n in files_at(repo))


def test_a_root_below_the_top_of_the_work_tree_commits_its_own_paths(tmp_path):
    top = tmp_path / "mono"
    _write_target(top / "svc")
    _init(top)
    c = start(top / "svc")
    _, line = run(top / "svc", "task_new", c, title="In a subdirectory")
    assert "; committed" in line, line
    names = files_at(top)
    assert "svc/ops.jsonl" in names and any(n.startswith("svc/tasks/CE-1") for n in names)


def test_a_fresh_repo_commits_once_its_config_is_committed_or_staged(tmp_path):
    """A clean checkout of an engine commit that lacks context.toml would not lint: until the kit
    is committed (or staged) the engine says so instead of committing."""
    root = tmp_path / "fresh"
    _write_target(root)
    _init(root, commit=False)
    c = ops.Caller(actor=ACTOR)
    _, line = run(root, "session_start", c)
    assert "not committed: context.toml is not committed in this repo" in line and "procedures § Bootstrap" in line, line
    git(root, "add", "context.toml", "CLAUDE.md", "HANDOFF.md")  # the bootstrap's kit commit, staged
    _, line = run(root, "task_new", c, title="First")
    assert "; committed" in line, line
    task_file = next((root / "tasks").glob("CE-1-*.md")).relative_to(root).as_posix()
    assert files_at(root) == sorted(["ledger.md", "ops.jsonl", task_file])  # --only: the staged kit stays staged
    assert "A  context.toml" in git(root, "status", "--porcelain")


def test_a_target_inside_an_unrelated_repo_never_commits_into_it(tmp_path):
    outer = tmp_path / "outer"
    outer.mkdir()
    (outer / "README.md").write_text("outer\n", encoding="utf-8")
    _init(outer)
    _write_target(outer / "inner")
    before = head(outer)
    _, line = run(outer / "inner", "session_start", ops.Caller(actor=ACTOR))
    assert "not committed: context.toml is not committed in this repo (this target is inner inside a larger repo)" in line, line
    assert head(outer) == before


# -- when it does not commit -------------------------------------------------------------------


def test_a_target_that_is_not_a_git_repo_is_written_and_says_nothing(tmp_path):
    root = tmp_path / "plain"
    _write_target(root)
    assert not any((p / ".git").exists() for p in (root, *root.parents))
    c = start(root)
    code, line = run(root, "task_new", c, title="No git here")
    assert code == 0 and "; committed" not in line and "not committed" not in line, line
    assert next((root / "tasks").glob("CE-1-*.md")).exists()


@pytest.mark.parametrize("off", ["off", False])  # False: CE-45's spelling, still read
def test_commit_off_leaves_every_commit_but_a_pauses_to_the_session(repo, off):
    (repo / "context.toml").write_text(_toml({**CONFIG, "engine": {**CONFIG["engine"], "commit": off}}), encoding="utf-8")
    git(repo, "commit", "-q", "-am", "commit = off")
    before = count(repo)
    c = start(repo)
    _, line = run(repo, "task_new", c, title="Not committed")
    assert count(repo) == before and "; committed" not in line and "not committed" not in line
    _, line = run(repo, "task_close", c, id="CE-1", msg="done")  # a milestone, but the policy is off
    assert count(repo) == before and "; committed" not in line, line
    _, line = run(repo, "pause_open", c, in_flight="half done", resume="finish it")
    assert count(repo) == before + 1 and "; committed" in line  # AC-14: a pause commits regardless
    assert git(repo, "status", "--porcelain").strip() == ""  # and carries what the others left


@pytest.mark.parametrize("marker,what", [(m, w) for m, w in C.IN_PROGRESS])
def test_an_operation_in_progress_in_git_skips_the_commit_and_says_so(repo, marker, what):
    gitdir = Path(git(repo, "rev-parse", "--absolute-git-dir").strip())
    c = start(repo)
    before = head(repo)
    p = gitdir / marker
    p.mkdir() if marker.startswith("rebase") else p.write_text("0" * 40 + "\n", encoding="utf-8")
    _, line = run(repo, "task_new", c, title="During it")
    assert f"; not committed: {what} is in progress" in line and "git commit -o ops.jsonl" in line, line
    assert head(repo) == before
    assert next((repo / "tasks").glob("CE-1-*.md")).exists()  # the write itself stands


def test_a_real_merge_conflict_skips_the_commit(repo):
    (repo / "code.py").write_text("a = 0\n", encoding="utf-8")
    git(repo, "add", "code.py")
    git(repo, "commit", "-q", "-m", "code")
    git(repo, "checkout", "-q", "-b", "other")
    (repo / "code.py").write_text("a = 1\n", encoding="utf-8")
    git(repo, "commit", "-q", "-am", "one")
    git(repo, "checkout", "-q", "main")
    (repo / "code.py").write_text("a = 2\n", encoding="utf-8")
    git(repo, "commit", "-q", "-am", "two")
    assert git(repo, "merge", "other", check=False) is not None
    c = start(repo)
    _, line = run(repo, "task_new", c, title="Mid-merge")
    assert "; not committed: a merge is in progress" in line, line
    assert git(repo, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).strip()  # the merge is untouched


def test_a_detached_head_skips_the_commit(repo):
    git(repo, "checkout", "-q", "--detach")
    c = start(repo)
    assert "not committed: HEAD is detached" in run(repo, "task_new", c, title="Detached")[1]


def _hook(repo, body: str, name: str = "pre-commit") -> None:
    hooks = Path(git(repo, "rev-parse", "--absolute-git-dir").strip()) / "hooks"
    hooks.mkdir(exist_ok=True)
    path = hooks / name
    path.write_bytes(("#!/bin/sh\n" + body + "\n").encode())
    path.chmod(0o755)


def test_hooks_run_and_a_refusing_hook_leaves_the_write_uncommitted(repo):
    _hook(repo, 'echo "hook says no" >&2\nexit 1')
    c = start(repo)  # refused too
    before = head(repo)
    _, line = run(repo, "task_new", c, title="Hooked")
    assert "not committed: `git commit` failed (hook says no)" in line, line
    assert head(repo) == before
    # its `git add` is taken back: a later plain `git commit` cannot carry the record without its line
    assert re.search(r"^\?\? tasks/", git(repo, "status", "--porcelain", "--untracked-files=all"), re.MULTILINE)
    _hook(repo, 'touch hook-ran\nexit 0')
    _, line = run(repo, "task_new", c, title="Hook passes")
    assert "; committed" in line and (repo / "hook-ran").exists()  # never `--no-verify`
    names = files_at(repo)
    assert any(n.startswith("tasks/CE-1") for n in names) and any(n.startswith("tasks/CE-2") for n in names)  # the refused one rode along


def test_a_held_index_lock_is_waited_for(repo, monkeypatch):
    """Deterministic: the lock goes away at the first retry's wait, so only a retry commits."""
    c = start(repo)
    lock = Path(git(repo, "rev-parse", "--absolute-git-dir").strip()) / "index.lock"
    lock.write_text("", encoding="utf-8")
    waits = []
    # the engine's own `time`, not the module: on Linux `subprocess` waits for git with `time.sleep`,
    # and a patched module unlinks git's own live lock mid-write (CE-67)
    monkeypatch.setattr(C, "time", types.SimpleNamespace(**{**vars(time), "sleep": lambda s: (waits.append(s), lock.unlink(missing_ok=True))}))
    _, line = run(repo, "task_new", c, title="Waited")
    assert "; committed" in line and waits, (line, waits)


# A hook that sleeps far past GIT_TIMEOUT: "returns on time" means well before the hook ends (a
# pipe held open by its child would wait the full sleep), whatever the CPU load (CE-338).
_HOOK_SLEEP = 40


def test_a_timed_out_git_returns_on_time_and_names_the_lock_it_left(repo, monkeypatch):
    """The output goes to files, not pipes: a hook's child holding a pipe would keep a Windows
    `subprocess.run` waiting long past its timeout, and the engine lock with it."""
    c = start(repo)
    _hook(repo, f"sleep {_HOOK_SLEEP}")
    monkeypatch.setattr(C, "GIT_TIMEOUT", 2)
    t = time.monotonic()
    _, line = run(repo, "task_new", c, title="Slow hook")
    assert time.monotonic() - t < _HOOK_SLEEP - 5, line  # CE-338: back long before the hook ends, not a tight stopwatch
    assert "not committed: git took over 2s (a hook?)" in line, line


def test_a_post_commit_hook_timeout_after_head_moved_is_a_commit_with_a_warning(repo, monkeypatch):
    """CE-127: HEAD moved to the commit before a slow post-commit hook made git time out. That is
    a commit: the reply says so, and the new record's `git add` is not taken back (that left the
    index without a file HEAD has, so a plain commit would delete it)."""
    c = start(repo)
    _hook(repo, f"sleep {_HOOK_SLEEP}", name="post-commit")
    monkeypatch.setattr(C, "GIT_TIMEOUT", 2)
    before = head(repo)
    t = time.monotonic()
    _, line = run(repo, "task_new", c, title="Slow post-commit hook")
    assert time.monotonic() - t < _HOOK_SLEEP - 5, line  # CE-338
    assert head(repo) != before and f"; committed {head(repo)}" in line, line
    assert "WARNING: git took over 2s after the commit landed (a post-commit hook?)" in line, line
    assert any(n.startswith("tasks/CE-1") for n in files_at(repo))
    assert git(repo, "status", "--porcelain", "--untracked-files=all").strip() == ""  # the index is HEAD's


@pytest.mark.criterion("AC-78")
def test_a_post_commit_hook_timeout_after_a_partial_commit_resets_the_index(repo, monkeypatch):
    """CE-127 on the partial path (CE-125): the real index's reset runs after git's commit, so a
    timeout there skipped it and the index kept the old op log and lacked the new file."""
    a, b, key, theirs = _two(repo)
    _hook(repo, "sleep 6", name="post-commit")
    monkeypatch.setattr(C, "GIT_TIMEOUT", 2)
    (repo / "a.py").write_text("a = 1\n", encoding="utf-8")
    _, line = run(repo, "commit", a, paths=["a.py"], message="CE-9: a")
    assert line.startswith(f"committed {head(repo)}") and "WARNING: git took over 2s after the commit landed" in line, line
    assert "a.py" in files_at(repo) and f"left uncommitted: 2 op lines of {key}" in line, line
    status = git(repo, "status", "--porcelain", "--untracked-files=all").splitlines()
    assert sorted(status) == sorted([" M ops.jsonl", " M ledger.md", f"?? {theirs}"]), status  # nothing staged: the index is HEAD's


def test_a_timeout_counts_as_landed_only_for_this_commit_on_the_head_before(repo, tmp_path):
    """`_landed` names HEAD only when its parent is the HEAD before and its message is this
    one: HEAD unmoved, or moved by another commit, is a timeout before the commit."""
    g = C._Git(repo)
    before = C._rev(g, "HEAD")
    msg = tmp_path / "message"
    msg.write_bytes(b"CE-9: mine\n\nSession: 2026-10-22b\n")
    assert C._landed(g, before, msg) == ""  # HEAD did not move
    git(repo, "commit", "-q", "--allow-empty", "-F", str(msg))
    assert C._landed(g, before, msg) == head(repo)
    git(repo, "commit", "-q", "--allow-empty", "-F", str(msg))
    assert C._landed(g, before, msg) == ""  # the same message, but its parent is not the HEAD before
    git(repo, "reset", "-q", "--hard", before)
    git(repo, "commit", "-q", "--allow-empty", "-m", "someone else")
    assert C._landed(g, before, msg) == ""  # another message


@pytest.mark.parametrize("var", ["GIT_DIR", "GIT_INDEX_FILE"])
def test_git_environment_variables_skip_the_commit_loudly(repo, tmp_path, monkeypatch, var):
    """Inside a git hook git sets these; a commit would go to that repo or index, not this tree."""
    c = start(repo)
    before = head(repo)
    monkeypatch.setenv(var, str(tmp_path / "elsewhere"))
    _, line = run(repo, "task_new", c, title="From a hook")
    monkeypatch.delenv(var)
    assert f"; not committed: {var} is set (inside a git hook?)" in line, line
    assert head(repo) == before


def test_a_repo_git_refuses_says_so(repo, monkeypatch):
    c = start(repo)
    monkeypatch.setenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")  # what a `safe.directory` refusal looks like
    _, line = run(repo, "task_new", c, title="Not mine")
    monkeypatch.delenv("GIT_TEST_ASSUME_DIFFERENT_OWNER")
    assert "; not committed: git refuses this repo (" in line and "dubious ownership" in line, line


def test_an_op_log_missing_lines_head_has_is_not_committed(repo):
    c = start(repo)
    run(repo, "task_new", c, title="One")
    log = repo / "ops.jsonl"
    log.write_text(log.read_text(encoding="utf-8").splitlines(keepends=True)[0], encoding="utf-8")  # cut by hand
    before = head(repo)
    _, line = run(repo, "task_new", c, title="Two")
    assert "; not committed: ops.jsonl lacks 1 line HEAD has" in line, line
    assert head(repo) == before


def test_a_line_naming_a_file_git_never_saw_and_a_bad_line_do_not_block_the_commit(repo):
    c = start(repo)
    with open(repo / "ops.jsonl", "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"session": c.session, "op": "new", "id": "CE-90", "path": "tasks/CE-90-gone.md", "fields": []}) + "\n")
        f.write("not json\n")
    _, line = run(repo, "task_new", c, title="After them")
    assert "; committed" in line, line
    assert "not json" in git(repo, "show", "HEAD:ops.jsonl")


def test_a_refusal_after_a_write_says_what_became_of_the_write(repo):
    c = start(repo)

    def writes_then_refuses(e, c):
        e.baton_add("stamp it", "ran out of time", session=c.session, actor=c.actor)
        raise Refusal("something after the write", "retry")

    o = ops.Op("probe", writes_then_refuses, True)
    with pytest.raises(Refusal, match=r"retry \(what it wrote before the refusal was committed [0-9a-f]{7,}\)"):
        o.call(o.target(repo), c)
    assert any(n.startswith("working/BTN-1") for n in files_at(repo))


def test_an_operation_holds_the_lock_from_its_first_write_to_its_commit(repo):
    """So no other session's write lands between an operation's writes, and no other session's
    commit carries half of it."""
    e = eng(repo)
    key = e.session_start(actor=ACTOR)
    lockfile = repo / e.store.config.lockfile
    with e.store.batch():
        e.new("task", "First write", session=key, actor=ACTOR)
        with pytest.raises(Refusal, match="was held"):
            with FileLock(lockfile, timeout=0.2):
                pass
        e.new("task", "Second write", session=key, actor=ACTOR)
    assert len([n for n in files_at(repo) if n.startswith("tasks/")]) == 2


def test_thousands_of_named_paths_fit_no_command_line(repo):
    """Paths go to git through a file: Windows caps a command line at 32k characters."""
    c = start(repo)
    (repo / "notes").mkdir(exist_ok=True)  # not a record directory: the commit lints none of them
    with open(repo / "ops.jsonl", "a", encoding="utf-8", newline="\n") as f:
        for n in range(700):  # 700 paths of 57 characters: 39k, over the cap
            rel = f"notes/leftover-{n:04d}-with-a-name-long-enough-to-matter.txt"
            (repo / rel).write_text("x\n", encoding="utf-8")
            f.write(json.dumps({"session": "2026-10-01a", "op": "set", "id": f"X-{n}", "path": rel, "fields": []}) + "\n")
    _, line = run(repo, "commit", c, message="Adopt a dead session's lines", sweep=True)
    assert line.startswith("committed ") and "including op lines that 2026-10-01a left uncommitted" in line, line
    assert len(files_at(repo)) == 701


def test_a_pause_that_cannot_be_committed_refuses_and_keeps_its_record(repo):
    """AC-14: a pause is committed at once, or the session is told to do it by hand."""
    c = start(repo)
    git(repo, "checkout", "-q", "--detach")
    with pytest.raises(Refusal, match=r"the pause record was written but not committed \(HEAD is detached"):
        run(repo, "pause_open", c, in_flight="half done", resume="finish it")
    assert next((repo / "working").glob("PAU-1-*.md")).exists()


def test_an_ignored_op_log_is_never_committed_and_says_so(repo):
    (repo / ".gitignore").write_text("ops.jsonl\n", encoding="utf-8")
    git(repo, "add", ".gitignore")
    git(repo, "commit", "-q", "-m", "ignore the op log")
    before = count(repo)
    c = start(repo)
    _, line = run(repo, "task_new", c, title="Kept out")
    assert count(repo) == before and "; not committed: ops.jsonl is gitignored" in line, line


def test_an_ignored_record_is_named_as_left_out(repo):
    (repo / ".gitignore").write_text("tasks/\n", encoding="utf-8")
    git(repo, "add", ".gitignore")
    git(repo, "commit", "-q", "-m", "ignore the board")
    c = start(repo)
    _, line = run(repo, "task_new", c, title="Hidden")
    assert re.search(r"; committed [0-9a-f]{7,} \(left out as gitignored: tasks/CE-1-hidden\.md\)$", line), line
    assert files_at(repo) == ["ops.jsonl"]


# -- the pieces ---------------------------------------------------------------------------------


def test_new_lines_is_a_multiset_difference_blind_to_line_endings():
    assert C.new_lines("a\r\nb\nb\nc\n", "a\nb\n") == ["b", "c"]
    assert C.new_lines("a\n", "a\r\n") == []
    assert C.new_lines("x\n\n", "") == ["x"]


def test_the_title_stays_short_and_names_the_rest():
    lines = [{"session": "2026-10-08a", "op": "touch", "id": f"CE-{n}"} for n in range(30)]
    title = C.message(lines, "2026-10-08a", None).splitlines()[0]
    assert len(title) <= C.TITLE_MAX and title.startswith("Records: touch CE-0, touch CE-1") and title.endswith("more)")


# -- the policy: commit at milestones (DEC-36, CE-55) ---------------------------------------------

STORY = {"type": "Story", "prefix": "US", "dir": "stories", "mode": "append-only", "required": ["title", "actor", "date", "story_status"],
         "enums": {"story_status": ["live", "unspecified", "unconfirmed", "retired"]}, "types": {"date": "date"}}
MILESTONE_CONFIG = copy.deepcopy(CONFIG)  # no `commit` key: the default policy
MILESTONE_CONFIG["kinds"]["story"] = STORY
MILESTONE_CONFIG["kinds"]["decision"]["enums"]["decision_status"] += ["SUPERSEDED", "ACCEPTED"]
MILESTONE_CONFIG["guards"] = {**CONFIG["guards"], "stories": "story"}
MILESTONE_CONFIG["working"] = {**CONFIG["working"], "baton_max_age": 0}  # 0: expiry has work at once
# DEC-36's milestones, less the owner-words writes, which wait (WAITS, CE-363): a task's close, a hand-off (baton, pause) and the
# session's own close or pause; and the banner, which a clean close writes after the session's
# close (CE-55's call: DEC-36 names it in neither list). Every other write stays uncommitted until the next commit.
MILESTONES = {"task_close",
              "baton_add", "pause_open", "session_close", "session_pause", "session_abandon", "banner_set", "hk_close"}
# Owner words and decisions: every line of the call is marked to wait, and the reply says so (CE-363).
WAITS = {"ask_answer", "ask_comment", "ask_decide", "record_new", "record_amend", "record_retire", "record_confirm", "decision_supersede"}
OWNER = {"actor": "owner", "story_status": "live"}


@pytest.fixture
def mrepo(tmp_path):
    root = tmp_path / "repo"
    _write_target(root, MILESTONE_CONFIG)
    _init(root)
    return root


def trailers(root, rev="HEAD") -> list[str]:
    msg = git(root, "log", "-1", "--format=%B", rev)
    # bytes, not text: text mode on Windows sends `\r\n`, and git then unfolds no continuation line (CE-67)
    p = subprocess.run(["git", "interpret-trailers", "--parse"], cwd=root, input=msg.encode("utf-8"), capture_output=True, check=True)
    return p.stdout.decode("utf-8").splitlines()


@pytest.mark.criterion("AC-76")
def test_the_milestones_are_dec_36s_and_every_other_write_rides_along(mrepo):
    """Every write operation, walked once under the default policy: exactly DEC-36's milestones
    commit, the session's end carrying every write before it, and a new write operation must be placed here."""
    committed, waited, walked = set(), set(), []
    c = ops.Caller(actor=ACTOR)

    def lines() -> int:
        return len((mrepo / "ops.jsonl").read_text(encoding="utf-8").splitlines()) if (mrepo / "ops.jsonl").exists() else 0

    def w(op, /, **kw):
        before, logged = count(mrepo), lines()
        _, line = run(mrepo, op, c, **kw)
        walked.append(op)
        wrote = [json.loads(ln).get("waits") for ln in (mrepo / "ops.jsonl").read_text(encoding="utf-8").splitlines()[logged:]]
        assert wrote in ([True] * len(wrote), [None] * len(wrote)), (op, "every line of a call waits, or none")
        if wrote[0]:
            waited.add(op)
            assert line.endswith(C.WAITS) and count(mrepo) == before, (op, line)
            return line
        assert lines() > logged, (op, "wrote nothing, so the walk cannot place it")
        if count(mrepo) != before:
            committed.add(op)
            assert re.search(rf"; committed {head(mrepo)}( \(.*\))?$", line), (op, line)
            left = [ln for ln in git(mrepo, "status", "--porcelain").splitlines() if ln[3:] not in ("a.py", "b.py", "log.md")]
            if op in ("session_close", "session_pause", "pause_open"):
                assert left == [], (op, "the session's end carries every write before it")
            else:  # CE-343: its own call's lines, and those that wait
                assert C.waiting(mrepo, "ops.jsonl") == [], (op, "it takes the words that wait")
                at_head = git(mrepo, "show", "HEAD:ops.jsonl").splitlines()
                assert all(ln in at_head for ln in (mrepo / "ops.jsonl").read_text(encoding="utf-8").splitlines()[logged:]), (op, "it takes its own lines")
        else:
            assert "committed" not in line, (op, line)  # riding along says nothing
        return line

    w("session_start")
    w("session_touch")  # a live session that only reads says so (CE-6): not a milestone
    w("task_new", title="One", pri="NOW")
    w("task_new", title="Two")
    w("session_tasks", ids=["CE-1", "CE-2"])  # not a milestone: its line rides along (CE-112)
    w("task_set", id="CE-2", fields={"brief": "b"})
    w("task_promote", id="CE-2", pri="NEXT")
    w("task_dep", id="CE-2", add=["CE-1"])
    w("task_comment", id="CE-2", text="a note")
    w("task_touch", id="CE-2")
    w("task_section", id="CE-2", name="Traps", text="- one")
    w("task_close", id="CE-2", msg="done")
    w("task_reopen", id="CE-2", msg="not yet")
    run(mrepo, "commit", c, message="Board")  # CE-1 must be at HEAD before a commit can finish it
    git(mrepo, "commit", "-q", "--allow-empty", "-m", "finished by hand", "-m", "Closes: CE-1")
    w("hk_close", id="CE-1", commit=git(mrepo, "rev-parse", "HEAD").strip())  # housekeeping's close is a task close (CE-6)
    git(mrepo, "commit", "-q", "--allow-empty", "-m", "CE-2: a step by hand", "-m", "Session: x")
    w("hk_comment", id="CE-2", commit=git(mrepo, "rev-parse", "HEAD").strip())  # a mechanical comment (CE-6): not a milestone
    w("id_reserve", kind="task", count=2)  # not a milestone: its lines ride along (CE-105)
    (mrepo / "notes.md").write_text("# Notes\n\nACTIVE-PLAN until the trial ends.\n", encoding="utf-8")
    w("doc_freeze", path="notes.md")
    (mrepo / "old.md").write_text("# Old\n\nLIVING.\n", encoding="utf-8")
    git(mrepo, "add", "old.md")
    git(mrepo, "commit", "-q", "-m", "old.md, to archive")
    w("doc_archive", path="old.md", to="archive")
    w("ask_new", title="Which way?", body=ASK_BODY)
    w("ask_raised", ids=["ASK-1"])
    w("ask_later", id="ASK-1")
    w("ask_comment", id="ASK-1", words="not yet: A, maybe")  # CE-208: the owner's partial answer is a milestone
    w("ask_answer", id="ASK-1", words="this way", title="This way")
    w("record_new", kind="decision", title="Kept", body="Owner words.", fields={"actor": "owner", "decision_status": "BUILT"})
    w("record_amend", id="DEC-2", text="widened", speaker="owner")  # DEC-2 is the owner's own: an agent amends it only with the owner's words (CE-286), which the close digest quotes
    w("record_correct", id="DEC-2", after="Owner", text="sic")
    w("decision_link", id="DEC-2", target="CE-1")
    w("decision_unlink", id="DEC-2", target="CE-1")  # not a milestone (CE-329)
    for f in ("a.py", "b.py"):
        (mrepo / f).write_text("def f():\n    pass\n", encoding="utf-8")
    w("decision_link", id="DEC-2", target="a.py::f")
    w("decision_relink", id="DEC-2", old="a.py::f", new="b.py::f")
    w("decision_set", id="DEC-2", fields={"tags": "a, b"})
    w("record_new", kind="decision", title="A call", body="The agent's own call.", fields={"actor": ACTOR})  # born PROVISIONAL (CE-187)
    w("decision_accept", ids=["DEC-3"], gap=True)  # a review, as `decision set` is a status change: not a milestone (CE-187)
    w("decision_unaccept", ids=["DEC-3"])  # takes the review back: not a milestone either (CE-282)
    w("decision_supersede", old="DEC-1", new="DEC-2")
    w("record_new", kind="story", title="A story", body="the owner's words", fields=OWNER)
    w("record_new", kind="story", title="Again", body="the owner's words", fields=OWNER)
    w("record_retire", id="US-1", why="recorded again", by="agent", superseded_by="US-2")
    w("record_new", kind="story", title="Rebuilt", body="the agent's reading", fields={"actor": "agent (x, reconstructed from notes)", "story_status": "unconfirmed"})
    w("record_confirm", id="US-3", words="yes, that is it")
    crit = copy.deepcopy(MILESTONE_CONFIG)  # a criteria file from here on: set earlier, G-T1 would red the stories' milestones
    crit["working"]["criteria"] = "criteria.md"
    (mrepo / "context.toml").write_text(_toml(crit), encoding="utf-8")
    (mrepo / "criteria.md").write_text("# Criteria\n\n| id | criterion | from | status |\n|---|---|---|---|\n", encoding="utf-8")
    git(mrepo, "add", "context.toml", "criteria.md")
    git(mrepo, "commit", "-q", "-m", "a criteria file, to draft into")
    w("criterion_new", text="It holds", source="US-2")  # not a milestone: agent-drafted, it rides along (CE-42)
    w("criterion_set", id="AC-1", text="It still holds")
    crit["working"]["register"] = "register.md"  # a register to retire an entry of (CE-196)
    (mrepo / "context.toml").write_text(_toml(crit), encoding="utf-8")
    (mrepo / "register.md").write_text("# Residual-risk register\n\n## RISK-1: r\n\n- **affects:** a\n- **why not eliminated:** w\n- **control:** individual: c\n- **from:** CE-1, session x\n", encoding="utf-8")
    git(mrepo, "add", "context.toml", "register.md")
    git(mrepo, "commit", "-q", "-m", "a register, to retire an entry of")
    w("register_retire", id="RISK-1", why="a duplicate")  # not a milestone: it rides along (DEC-257)
    w("baton_add", step="a step", why="no time")
    w("baton_done", id="BTN-1", evidence="did it")
    w("pause_open", in_flight="half done", resume="finish it")
    w("pause_resume", id="PAU-1")
    w("baton_add", step="left open", why="for the expiry")
    w("hk_expire_batons")
    w("baton_add", step="left for the run", why="for hk run")
    w("hk_run", phase="close")  # it expires the baton: no milestone among its writes, so they ride along (CE-6)
    sha = run(mrepo, "banner_show", c)[1].split()[3]
    w("banner_set", text="- Where things stand.", seen=sha)
    w("ask_new", title="Derivable?", body=ASK_BODY, pri="LATER")
    decided = w("ask_decide", id="ASK-2", why="It follows from DEC-2.", title="Follow it", sources=["DEC-2"], opinion="Agreed.", opinion_by="claude-code/fable")  # CE-218: it records a decision and closes the question
    agent_dec = re.search(r"decided by the agent as (DEC-\d+)", decided).group(1)
    w("ask_new", title="And this?", body=ASK_BODY, pri="LATER")
    w("session_close", rows="CE-1, CE-2", summary=["built it", f"ASK-2 decided by the agent as {agent_dec} (overturn: ask answer ASK-2)", "1 accepted silently by the arbiter (DEC-3)", 'DEC-2 owner words: "widened"'], guards="gate 3 passed", read="board", asked="ASK-3")  # no `ask raised`
    w("session_start")
    w("hk_stamp_asked")  # last_asked from that receipt (CE-6): not a milestone
    w("pause_open", in_flight="half done", resume="finish it")  # CE-293: a pause needs its record first
    w("session_pause", rows="none", deferred="everything")
    git(mrepo, "commit", "-q", "--allow-empty", "-m", "by hand, for no session")
    dead = ops.Caller(actor=ACTOR)
    run(mrepo, "session_start", dead)
    w("session_start")
    w("session_abandon", key=dead.session, force=True)
    w("hk_reconcile")  # the commit is in the abandoned session's range (CE-322): not a milestone
    (mrepo / "log.md").write_text("### DEC-91 -- Old *(owner, 2026-01-01)*\n\nwords\n", encoding="utf-8")
    w("decision_import", path="log.md")
    row = {"id": "CE-50", "fields": {"title": "Legacy", "pri": "LATER", "state": "open", "created": "2026-08-05", "moved": "2026-08-05a"}}
    (mrepo / "board.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    w("task_import", path="board.jsonl")  # not a milestone, as decision import is not (CE-178)
    hand = "---\ntype: Decision\nid: DEC-90\ntitle: By hand\nactor: owner\ndecided: 2026-10-08\nsession: 2026-10-08a\ndecision_status: BUILT\n---\n\nwords\n"
    (mrepo / "decisions" / "DEC-90-by-hand.md").write_text(hand, encoding="utf-8")
    w("record_stamp", ids=["DEC-90"])
    red = hand.replace("DEC-90", "DEC-89").replace("words\n", "words, citing DEC-77, which no record has.\n")
    (mrepo / "decisions" / "DEC-89-by-hand.md").write_text(red, encoding="utf-8")
    w("record_stamp", ids=["DEC-89"])
    w("record_waive", id="DEC-89", guard="G-D3", text="DEC-77", reason="another repo's id")  # CE-239: not a milestone, it rides along
    assert committed == MILESTONES and waited == WAITS
    writes = {o.name for o in ops.OPS.values() if o.write}
    assert writes - set(walked) == {"init", "commit", "record_migrate", "msg_screen"}  # init commits nothing; msg_screen writes no op line (test_msg); commit is the session's own (below); record_migrate needs a list-valued record: tests/test_migrate.py


@pytest.mark.criterion("AC-77")
def test_a_task_close_commits_with_closes_its_body_and_its_items_lines(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Build the parser")
    run(mrepo, "task_comment", c, id="CE-1", text="half way")
    sabotage = "Sabotage: dropped the check -> test_parser red\nSabotage: cut the cap -> test_cap red"
    _, line = run(mrepo, "task_close", c, id="CE-1", msg="done in abc1234", body=sabotage)
    assert f"; committed {head(mrepo)} (left uncommitted: 1 op line of this session on other files" in line, line
    msg = git(mrepo, "log", "-1", "--format=%B")
    assert msg.splitlines()[0] == "CE-1: close; done in abc1234", msg
    assert "Ops: close CE-1, new CE-1, comment CE-1\n" in msg, msg
    assert sabotage in msg
    assert trailers(mrepo) == ["Closes: CE-1", f"Session: {c.session}", f"Co-Authored-By: {CLAUDE}"], msg
    assert git(mrepo, "status", "--porcelain").splitlines() == [" M ledger.md", " M ops.jsonl"]  # the session.start line waits for the close (CE-343)


def _crit_repo(root):
    """A criteria file and a register beside the board, so a close and other work share or miss a file."""
    crit = copy.deepcopy(MILESTONE_CONFIG)
    crit["working"].update(criteria="criteria.md", register="register.md")
    (root / "context.toml").write_text(_toml(crit), encoding="utf-8")
    (root / "criteria.md").write_text("# Criteria\n\n| id | criterion | from | status |\n|---|---|---|---|\n| AC-1 | It holds | US-1 | planned |\n", encoding="utf-8")
    (root / "register.md").write_text("# Residual-risk register\n" + "".join(
        f"\n## RISK-{n}: r{n}\n\n- **affects:** a\n- **why not eliminated:** w\n- **control:** individual: c\n- **from:** CE-1, session x\n" for n in (1, 2)), encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "criteria and a register")
    return _opened(root)


@pytest.mark.criterion("AC-311")
def test_a_task_close_leaves_another_tasks_records_and_the_session_close_takes_them(mrepo):
    """CE-343: a close takes its own call's lines, never a criterion or a board edit of other work."""
    c = _crit_repo(mrepo)
    run(mrepo, "task_new", c, title="Done work")
    run(mrepo, "task_new", c, title="Work in flight")
    run(mrepo, "criterion_set", c, id="AC-1", text="It still holds")
    _, line = run(mrepo, "task_close", c, id="CE-1", msg="done")
    files = files_at(mrepo)
    assert "criteria.md" not in files and not any("CE-2" in f for f in files) and any("CE-1" in f for f in files), files
    assert "left uncommitted: 2 op lines of this session on other files" in line, line
    run(mrepo, "session_close", c, rows="CE-1", summary=["built"], guards="gate 3 passed", read="board")
    assert "criteria.md" in files_at(mrepo) and git(mrepo, "status", "--porcelain") == ""


@pytest.mark.criterion("AC-311")
def test_a_close_that_writes_a_shared_file_takes_every_line_on_it(mrepo, tmp_path):
    """CE-343: a file goes whole, so the lines of other work on a file the close writes go with it, or G-W7 is red at HEAD."""
    c = _crit_repo(mrepo)
    run(mrepo, "register_retire", c, id="RISK-1", why="a duplicate")
    run(mrepo, "task_new", c, title="Risky work")
    store = eng(mrepo).store
    with store.milestone():  # a close that files a residual writes the register beside its item
        store.log("register.add", "CE-1", mrepo / "register.md", c.session, ACTOR, ["residual"])
    at_head = [json.loads(ln) for ln in git(mrepo, "show", "HEAD:ops.jsonl").splitlines()]
    assert [o["op"] for o in at_head[-2:]] == ["register.retire", "register.add"], at_head
    assert "register.md" in files_at(mrepo) and not any("CE-1" in f for f in files_at(mrepo))
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(mrepo), str(clone))
    assert [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard == "G-W7"] == []


@pytest.mark.criterion("AC-311")
def test_a_batch_of_closes_goes_in_whole_and_leaves_other_work(mrepo):
    """CE-343: one commit point takes every line its batch logged, and nothing the batch before it did."""
    c = _crit_repo(mrepo)
    e = eng(mrepo)  # one engine throughout: each write before the batch was its own commit point
    for t in ("One", "Two", "Three"):
        e.new("task", t, session=c.session, actor=ACTOR)
    with e.store.batch():
        for rid in ("CE-1", "CE-2"):
            e.close(rid, "done", session=c.session, actor=ACTOR)
    files = files_at(mrepo)
    assert [n for n in (1, 2, 3) if any(f"CE-{n}-" in f for f in files)] == [1, 2], files


@pytest.mark.criterion("AC-126")
def test_a_verdict_against_a_pre_registered_kill_bar_lands_in_the_log_the_reply_and_the_close_commit(mrepo):
    """CE-108 (adhoc AAR entry 7): the bar written before the run sits in the item's `## Kill bar`,
    and the close's verdict is linked to it where an audit reads: the Log, the reply, the commit."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Run the trial")
    run(mrepo, "task_section", c, id="CE-1", name="Kill bar", text="KILL if same-vs-host AUC < 0.7 for every tier")
    _, line = run(mrepo, "task_close", c, id="CE-1", msg="trial run", verdict="KILL:  best AUC 0.629 (results.md § 3)")
    assert line.startswith("CE-1: closed (trial run); verdict KILL against its kill bar"), line
    msg = git(mrepo, "log", "-1", "--format=%B")
    assert "Verdict: KILL: best AUC 0.629 (results.md § 3) (against CE-1's ## Kill bar)" in msg, msg
    assert trailers(mrepo) == ["Closes: CE-1", f"Session: {c.session}", f"Co-Authored-By: {CLAUDE}"], msg
    body = (mrepo / "tasks").glob("CE-1-*.md").__next__().read_text(encoding="utf-8")
    assert f"closed: trial run\n  verdict against the kill bar: KILL: best AUC 0.629 (results.md § 3)\n" in body, body


@pytest.mark.criterion("AC-77")
def test_a_long_close_message_is_cut_in_the_title_and_kept_whole_in_the_body(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Long")
    words = "done in abc1234, with the parser, the lexer, the printer and the docs all reviewed twice over"
    run(mrepo, "task_close", c, id="CE-1", msg=words)
    msg = git(mrepo, "log", "-1", "--format=%B")
    title = msg.splitlines()[0]
    assert len(title) <= C.TITLE_MAX and title.startswith("CE-1: close; done in abc1234, with") and title.endswith("..."), title
    assert words in msg


@pytest.mark.criterion("AC-311")
@pytest.mark.criterion("AC-77")
def test_a_close_refused_after_its_write_commits_the_write_without_closes(mrepo, monkeypatch):
    """`Closes:` is set after the close's write: a close that refuses partway still commits what
    it wrote (the op log at HEAD must not lag), but never claims the item closed."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Half")
    real = Engine._board_set

    def writes_then_refuses(self, *a, **kw):
        real(self, *a, **kw)
        raise Refusal("after the write", "retry")

    monkeypatch.setattr(Engine, "_board_set", writes_then_refuses)
    before = count(mrepo)
    with pytest.raises(Refusal, match=r"what it wrote before the refusal was committed"):
        run(mrepo, "task_close", c, id="CE-1", msg="done")
    assert count(mrepo) == before + 1
    assert not [t for t in trailers(mrepo) if t.startswith("Closes:")], trailers(mrepo)
    assert git(mrepo, "log", "-1", "--format=%s").startswith("Records: close CE-1")


@pytest.mark.criterion("AC-77")
def test_a_milestones_settings_are_spent_by_its_own_commit_or_refusal(mrepo):
    """One Engine for every call, as a library user holds it (the CLI and MCP make one per call):
    a close's title, `Closes:` and milestone mark never reach a later write's commit."""
    e = eng(mrepo)
    key = e.session_start(actor=ACTOR)
    e.new("task", "One", session=key, actor=ACTOR)
    e.close("CE-1", "done", session=key, actor=ACTOR, body="Sabotage: x -> y red")
    before = count(mrepo)
    e.new("task", "Two", session=key, actor=ACTOR)  # stays uncommitted: no commit, and nothing of the close's
    with pytest.raises(Refusal, match="already closed"):
        e.close("CE-1", "again", session=key, actor=ACTOR)  # its milestone mark is spent by its own lock exit
    e.new("task", "Three", session=key, actor=ACTOR)
    assert count(mrepo) == before
    e.baton_add("a step", "no time", session=key, actor=ACTOR)
    msg = git(mrepo, "log", "-1", "--format=%B")
    assert msg.startswith("Baton BTN-1: a step\n") and "Closes:" not in msg and "Sabotage:" not in msg, msg


@pytest.mark.criterion("AC-76")
@pytest.mark.parametrize("value,policy", [(True, "milestones"), (False, "off"), ("every-write", "every-write"), ("milestones", "milestones"), ("off", "off")])
def test_the_policy_reads_its_three_values_and_ce_45s_bools(tmp_path, value, policy):
    _write_target(tmp_path, {**CONFIG, "engine": {**CONFIG["engine"], "commit": value}})
    assert load(tmp_path).commit == policy
    _write_target(tmp_path, CONFIG)
    assert load(tmp_path).commit == "milestones"  # the default


@pytest.mark.criterion("AC-76")
def test_an_unknown_policy_refuses_naming_the_three(tmp_path):
    _write_target(tmp_path, {**CONFIG, "engine": {**CONFIG["engine"], "commit": "sometimes"}})
    with pytest.raises(Refusal, match=r'`commit` is .sometimes.*"milestones", "every-write", "off"'):
        load(tmp_path)


def test_an_upgraded_repo_saying_commit_true_commits_at_milestones(mrepo):
    """CE-45's kit wrote `commit = true` into every repo it set up: that repo now commits at
    milestones, as a new one does."""
    cfg = copy.deepcopy(MILESTONE_CONFIG)
    cfg["engine"]["commit"] = True
    (mrepo / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    git(mrepo, "commit", "-q", "-am", "commit = true")
    before = count(mrepo)
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Rides")
    assert count(mrepo) == before
    run(mrepo, "task_close", c, id="CE-1", msg="done")
    assert count(mrepo) == before + 1


# -- the session's own commit (`context-engine commit`) ------------------------------------------


@pytest.mark.criterion("AC-78")
def test_the_session_commit_carries_its_paths_with_the_op_log_and_the_records_it_names(mrepo, tmp_path):
    """The defect a milestone policy would bring back: the session commits its code mid-task
    while board writes stay uncommitted until the next commit; a commit of a record without its line fails
    lint on a clean checkout. `commit` takes the lines naming the paths it carries, so every commit lints
    on its own; the session's other lines stay out, named in the reply (CE-335)."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Build the parser")
    run(mrepo, "task_comment", c, id="CE-1", text="half way")
    (mrepo / "parser.py").write_text("x = 1\n", encoding="utf-8")  # new: added by the commit
    (mrepo / "CLAUDE.md").write_text("# contract\n\nframework: " + FRAMEWORK + "\n\nmore\n", encoding="utf-8")
    (mrepo / "HANDOFF.md").write_text("# HANDOFF\n\n## Banner (2026-10-07b)\n\n- staged by someone else\n", encoding="utf-8")
    git(mrepo, "add", "HANDOFF.md")  # another session's staged edit: stays staged
    (mrepo / "wip.py").write_text("y = 2\n", encoding="utf-8")  # untracked and not named: stays untracked
    task_file = next((mrepo / "tasks").glob("CE-1-*.md")).relative_to(mrepo).as_posix()
    _, line = run(mrepo, "commit", c, paths=["parser.py", "CLAUDE.md", task_file], message="CE-1: the parser\n\nSabotage: x -> test_y red")
    assert line.startswith(f"committed {head(mrepo)}: 4 paths (left uncommitted: 1 op line of this session on other files; `context-engine commit -m` with no paths"), line
    assert files_at(mrepo) == sorted(["CLAUDE.md", "parser.py", "ops.jsonl", task_file])  # the session.start line and its ledger.md wait
    msg = git(mrepo, "log", "-1", "--format=%B")
    assert msg.startswith(f"CE-1: the parser\n\nOps: new CE-1, comment CE-1\n\nSabotage: x -> test_y red\n\nSession: {c.session}\nCo-Authored-By: {CLAUDE}\n"), msg
    # a last paragraph of Sabotage lines holds no closing trailer, so it stays body (CE-197)
    assert trailers(mrepo) == [f"Session: {c.session}", f"Co-Authored-By: {CLAUDE}"], msg
    status = git(mrepo, "status", "--porcelain")
    assert status.splitlines() == ["M  HANDOFF.md", " M ledger.md", " M ops.jsonl", "?? wip.py"], status
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(mrepo), str(clone))
    assert [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard == "G-W7"] == []


@pytest.mark.criterion("AC-78")
def test_the_session_commit_keeps_its_trailer_block_and_adds_session_to_it(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Carried")
    task_file = next((mrepo / "tasks").glob("CE-1-*.md")).relative_to(mrepo).as_posix()
    (mrepo / "a.py").write_text("a = 1\n", encoding="utf-8")
    run(mrepo, "commit", c, paths=["a.py", task_file], message="CE-1: a\n\nCo-Authored-By: Someone <s@example.com>\n")
    assert trailers(mrepo) == ["Co-Authored-By: Someone <s@example.com>", f"Session: {c.session}", f"Co-Authored-By: {CLAUDE}"]  # another address: both
    msg = git(mrepo, "log", "-1", "--format=%B")
    assert msg.index("Ops: new CE-1") < msg.index("Co-Authored-By")  # what the engine adds goes before the trailers
    (mrepo / "a.py").write_text("a = 2\n", encoding="utf-8")
    run(mrepo, "commit", c, paths=["a.py"], message=f"CE-1: again\n\nSession: {c.session}\n\nCo-Authored-By: Someone <s@example.com>")
    assert f"Session: {c.session}" in trailers(mrepo)  # a Session line outside the last paragraph is no trailer to git
    (mrepo / "a.py").write_text("a = 3\n", encoding="utf-8")
    run(mrepo, "commit", c, paths=["a.py"], message=f"CE-1: three\n\nSession: {c.session}\nCloses: CE-1")
    assert git(mrepo, "log", "-1", "--format=%B").count("Session:") == 1  # the session's own trailer stands
    (mrepo / "a.py").write_text("a = 4\n", encoding="utf-8")
    run(mrepo, "commit", c, paths=["a.py"], message="CE-1: four\n\nSession: 2026-01-01a was the old key, in prose\n\nCloses: CE-1\n  continued")
    assert trailers(mrepo) == ["Closes: CE-1 continued", f"Session: {c.session}", f"Co-Authored-By: {CLAUDE}"], trailers(mrepo)  # the prose line is no trailer
    (mrepo / "a.py").write_text("a = 5\n", encoding="utf-8")
    run(mrepo, "commit", c, paths=["a.py"], message="CE-1: five\n\nSession: 2026-01-01a was the old key,\nso say it in prose")  # prose, not a trailer
    assert trailers(mrepo) == [f"Session: {c.session}", f"Co-Authored-By: {CLAUDE}"], trailers(mrepo)


def test_the_session_commit_with_no_paths_commits_the_op_log_and_what_it_names(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Board only")
    _, line = run(mrepo, "commit", c, message="Board: file CE-1")
    assert line.startswith("committed ") and git(mrepo, "status", "--porcelain").strip() == "", line


@pytest.mark.criterion("AC-78")
def test_the_session_commit_takes_directories_and_absolute_paths(mrepo):
    c = start(mrepo)
    (mrepo / "src" / "deep").mkdir(parents=True)
    (mrepo / "src" / "old.py").write_text("old = 1\n", encoding="utf-8")
    git(mrepo, "add", "src/old.py")
    git(mrepo, "commit", "-q", "-m", "old")
    (mrepo / "src" / "old.py").write_text("old = 2\n", encoding="utf-8")  # a tracked change
    (mrepo / "src" / "new.py").write_text("new = 1\n", encoding="utf-8")  # and new files beside it, never added
    (mrepo / "src" / "deep" / "newer.py").write_text("newer = 1\n", encoding="utf-8")
    (mrepo / "README.md").write_text("readme\n", encoding="utf-8")
    _, line = run(mrepo, "commit", c, paths=["src", str(mrepo / "README.md")], message="CE-1: both")
    assert {"src/old.py", "src/new.py", "src/deep/newer.py", "README.md"} <= set(files_at(mrepo))
    assert line.startswith(f"committed {head(mrepo)}: {len(files_at(mrepo))} paths"), line  # what git committed
    assert git(mrepo, "status", "--porcelain").splitlines() == [" M ledger.md", " M ops.jsonl"]  # only the session's own lines wait (CE-335)


@pytest.mark.criterion("AC-78")
@pytest.mark.parametrize("policy", ["milestones", "every-write", "off"])
def test_the_session_commit_sweeps_whatever_the_policy(tmp_path, policy):
    root = tmp_path / "repo"
    _write_target(root, {**MILESTONE_CONFIG, "engine": {**MILESTONE_CONFIG["engine"], "commit": policy}})
    _init(root)
    c = start(root)
    run(root, "task_new", c, title="Rides, or not")
    (root / "a.py").write_text("a = 1\n", encoding="utf-8")
    _, line = run(root, "commit", c, paths=["a.py"], message="CE-1: a")
    assert line.startswith(f"committed {head(root)}") and "a.py" in files_at(root), line
    assert (policy == "every-write") == ("left uncommitted" not in line), line  # every-write committed the task already
    if policy != "every-write":
        _, line = run(root, "commit", c, message="Board: the rest")  # no paths: the session's own lines, whatever the policy
        assert line.startswith(f"committed {head(root)}") and any(f.startswith("tasks/") for f in files_at(root)), line
    assert git(root, "status", "--porcelain").strip() == ""  # nothing of the engine's left behind


@pytest.mark.criterion("AC-76")
def test_a_milestone_never_commits_a_record_whose_frontmatter_does_not_parse(mrepo, tmp_path):
    """A half-done hand edit to a record riding along: the next milestone that takes its op line
    would carry it as it stands and its clean checkout would not lint. It stops instead, naming
    the file; the edit finished, the next milestone carries it. Another session's milestone
    leaves the record out with its line (CE-125; CE-133: here HEAD has no op log yet)."""
    a = start(mrepo)
    run(mrepo, "record_new", a, kind="decision", title="Being edited", body="Owner words.", fields={"actor": "owner", "decision_status": "BUILT"})  # it waits, so a's next milestone takes it (CE-363)
    task = next((mrepo / "decisions").glob("DEC-1-*.md"))
    good = task.read_bytes()
    task.write_bytes(good.replace(b"id: DEC-1", b"id: DEC-1\nlabels: [half"))  # mid-edit, by hand
    b = start(mrepo)
    _, line = run(mrepo, "baton_add", b, step="b's step", why="no time")
    assert "; committed" in line and f"left uncommitted: 2 op lines of {a.session}" in line, line
    assert f"decisions/{task.name}" not in files_at(mrepo)
    before = count(mrepo)
    _, line = run(mrepo, "baton_add", a, step="a step", why="no time")
    assert count(mrepo) == before and f"not committed: decisions/{task.name} does not parse" in line, line
    task.write_bytes(good)  # the edit is finished (here: undone)
    _, line = run(mrepo, "baton_add", a, step="another", why="no time")
    assert "; committed" in line and f"decisions/{task.name}" in files_at(mrepo), line


@pytest.mark.criterion("AC-78")
@pytest.mark.parametrize("paths,message,why", [
    (["a.py"], "", "a commit with no message"),
    (["a.py"], "CE-1: x\n\nSession: 2026-01-01a", "names 2026-01-01a, not this session"),
    (["."], "CE-1: x", "is the whole repo"),
    ([":/"], "CE-1: x", "pathspec magic"),
    (["a.py", "ignored.log"], "CE-1: x", "ignored.log is gitignored"),
    ([], "CE-1: x", "nothing to commit"),
    (["a.py", "missing.py"], "CE-1: x", "did not match"),  # a.py is added, then the add is taken back
    (["../outside.py"], "CE-1: x", "outside this repo's root"),
    ([".gitignore"], "CE-1: x", "nothing to commit: no path given has a change"),
], ids=["no-message", "other-session", "whole-repo", "magic", "ignored", "nothing", "missing", "outside", "unchanged"])
def test_the_session_commit_refuses_what_it_cannot_commit_and_commits_nothing(mrepo, paths, message, why):
    (mrepo / ".gitignore").write_text("*.log\n", encoding="utf-8")
    git(mrepo, "add", ".gitignore")
    git(mrepo, "commit", "-q", "-m", "ignore logs")
    (mrepo / "ignored.log").write_text("x\n", encoding="utf-8")
    (mrepo / "a.py").write_text("a = 1\n", encoding="utf-8")
    c = ops.Caller("2026-10-13a", ACTOR)
    before = count(mrepo)
    with pytest.raises(Refusal, match=re.escape(why)):
        run(mrepo, "commit", c, paths=paths, message=message)
    assert count(mrepo) == before
    assert "?? a.py" in git(mrepo, "status", "--porcelain")  # an add is taken back


@pytest.mark.criterion("AC-78")
def test_the_session_commit_outside_git_refuses(tmp_path):
    root = tmp_path / "plain"
    _write_target(root, MILESTONE_CONFIG)
    (root / "a.py").write_text("a = 1\n", encoding="utf-8")
    with pytest.raises(Refusal, match="not inside a git work tree"):
        run(root, "commit", ops.Caller("2026-10-13a", ACTOR), paths=["a.py"], message="CE-1: a")


@pytest.mark.criterion("AC-78")
def test_the_session_commit_through_the_cli_and_the_mcp_tool(mrepo, capsys):
    from context_engine.cli import main

    c = start(mrepo)
    (mrepo / "a.py").write_text("a = 1\n", encoding="utf-8")
    (mrepo / "msg.txt").write_bytes("﻿CE-1: from a file\r\n\r\nits body\r\n".encode())  # PowerShell 5.1: a BOM, CRLF
    argv = ["--root", str(mrepo), "--session", c.session, "--actor", ACTOR]
    assert main([*argv, "commit", "a.py", "-F", str(mrepo / "msg.txt")]) == 0
    assert capsys.readouterr().out.strip().startswith(f"committed {head(mrepo)}")
    assert git(mrepo, "log", "-1", "--format=%B").startswith("CE-1: from a file\n\nits body\n")
    (mrepo / "a.py").write_text("a = 2\n", encoding="utf-8")
    assert main([*argv, "commit", "a.py", "-m", "CE-1: two", "-m", "para"]) == 0
    assert git(mrepo, "log", "-1", "--format=%B").startswith("CE-1: two\n\npara\n")
    assert main([*argv, "commit", "a.py", "-m", "CE-1: nothing changed"]) == 2
    assert "not committed" in capsys.readouterr().err
    (mrepo / "utf16.txt").write_bytes("CE-1: saved by Out-File\r\n".encode("utf-16"))  # PowerShell 5.1's default
    assert main([*argv, "commit", "a.py", "-F", str(mrepo / "utf16.txt")]) == 2
    assert "utf16.txt is not UTF-8" in capsys.readouterr().err
    (mrepo / "a.py").write_text("a = 3\n", encoding="utf-8")
    state = ops.Caller(c.session, ACTOR)
    line = mcp.make_tool(ops.OPS["commit"], mrepo, state)(paths=["a.py"], message="CE-1: over MCP")
    assert line.startswith(f"committed {head(mrepo)}: 1 path"), line  # the session's own lines wait, named after it
    run(mrepo, "task_new", c, title="Closed from the CLI")
    (mrepo / "lines.md").write_bytes("\ufeffSabotage: a -> test_b red\r\n".encode())
    assert main([*argv, "task", "close", "CE-1", "-m", "done", "--body-file", str(mrepo / "lines.md")]) == 0
    assert "\n\nSabotage: a -> test_b red\n\nCloses: CE-1\n" in git(mrepo, "log", "-1", "--format=%B")


def test_a_new_repo_commits_its_kit_through_the_session_commit(tmp_path):
    """Bootstrap: a session that started before the kit was committed commits the kit with
    `commit`, its op lines riding along; the kit's own `context.toml` is in that commit."""
    root = tmp_path / "fresh"
    _write_target(root, MILESTONE_CONFIG)
    _init(root, commit=False)
    c = start(root)
    _, line = run(root, "commit", c, paths=["context.toml", "CLAUDE.md", "HANDOFF.md"], message="Adopt the framework")
    assert line.startswith("committed "), line
    assert files_at(root) == ["CLAUDE.md", "HANDOFF.md", "context.toml", "ledger.md", "ops.jsonl"]


# -- whose op lines a commit takes (CE-125) ---------------------------------------------------


def _two(root):
    """Session A through the ops, and B as a library engine that commits nothing on its own:
    B's lines stay uncommitted, as a live session's between its milestones or a dead one's."""
    a = start(root)
    b = eng(root, commit="off")
    key = b.session_start(actor=ACTOR)
    rec = b.new("task", "B's half-done work", session=key, actor=ACTOR)
    return a, b, key, rec.path.relative_to(root).as_posix()


@pytest.mark.criterion("AC-78")
def test_a_commit_leaves_another_sessions_lines_out_and_names_them(repo, tmp_path):
    """Adhoc AAR entry 22: a dead or concurrent session's op lines rode into the next session's
    commit. Now they stay in the tree, uncommitted, and the reply says whose and how many."""
    a, b, key, theirs = _two(repo)
    working_before = (repo / "ops.jsonl").read_bytes()
    (repo / "a.py").write_text("a = 1\n", encoding="utf-8")
    _, line = run(repo, "commit", a, paths=["a.py"], message="CE-9: a")
    assert line.startswith(f"committed {head(repo)}"), line
    assert f"left uncommitted: 2 op lines of {key}" in line and "--sweep" in line, line  # its session.start and its new
    assert theirs not in files_at(repo) and "ledger.md" not in files_at(repo)
    at_head = git(repo, "show", "HEAD:ops.jsonl")
    assert key not in at_head and f'"session": "{a.session}"' in at_head
    assert (repo / "ops.jsonl").read_bytes() == working_before  # the working op log is never rewritten
    status = git(repo, "status", "--porcelain", "--untracked-files=all").splitlines()
    assert sorted(status) == sorted([" M ops.jsonl", " M ledger.md", f"?? {theirs}"]), status  # a.py's index entry is HEAD's: nothing staged
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(repo), str(clone))
    assert [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard == "G-W7"] == []
    # B commits its own later: nothing is left behind, so the op log goes in whole and converges
    _, line = run(repo, "commit", ops.Caller(actor=ACTOR, session=key), message="CE-9: B's")
    assert "left uncommitted" not in line and theirs in files_at(repo), line
    assert git(repo, "show", "HEAD:ops.jsonl").encode() == (repo / "ops.jsonl").read_bytes()
    assert git(repo, "status", "--porcelain").strip() == ""


def _line(session: str, op: str, rid: str, path: str, **more) -> str:
    return json.dumps({"at": "2026-10-08T10:00:00+08:00", "session": session, "actor": ACTOR, "op": op,
                       "id": rid, "path": path, "fields": [], "mechanical": False, **more})


@pytest.mark.criterion("AC-78")
def test_select_never_takes_another_sessions_id_reserve_line(repo):
    """CE-165: an `id.reserve` line names no file (`path: ""`), so another session's is never
    carried by a commit, whatever paths it takes; only its own session's commit, or a sweep, takes it."""
    a, b = "2026-10-08a", "2026-10-08b"
    mine_res, their_res = _line(a, "id.reserve", "CE-7", ""), _line(b, "id.reserve", "CE-8", "")
    mine_new, their_set = _line(a, "new", "CE-1", "tasks/CE-1-x.md"), _line(b, "set", "CE-1", "tasks/CE-1-x.md")
    lines = [mine_res, their_res, mine_new, their_set]
    assert C.select(lines, a) == ([mine_res, mine_new, their_set], [their_res])
    assert C.select(lines, a, given=("tasks",)) == ([mine_new, their_set], [mine_res, their_res])  # a path commit takes lines naming a path (CE-335)
    assert C.select([their_res], a, given=("tasks/CE-1-x.md",)) == ([], [their_res])
    blank = _line(b, "id.reserve", "CE-8", "", paths=[""])  # an empty `paths` entry names no file either
    assert C.select([mine_res, blank], a) == ([mine_res], [blank])
    assert C.select(lines, a, sweep=True) == (lines, [])  # only a sweep takes another session's


@pytest.mark.criterion("AC-78")
def test_a_commit_never_carries_another_sessions_id_reserve(repo):
    """CE-165: both sessions reserve; A's commit carries its own `id.reserve` line and none of B's."""
    a, b, key, theirs = _two(repo)
    run(repo, "id_reserve", a, kind="task")
    b.reserve("task", session=key, actor=ACTOR)
    (repo / "a.py").write_text("a = 1\n", encoding="utf-8")
    _, line = run(repo, "commit", a, paths=["a.py"], message="CE-9: a")
    at_head = [json.loads(ln) for ln in git(repo, "show", "HEAD:ops.jsonl").splitlines() if ln.strip()]
    assert [o["session"] for o in at_head if o["op"] == "id.reserve"] == [a.session], at_head
    assert key not in {o["session"] for o in at_head}
    assert f"left uncommitted: 3 op lines of {key}" in line, line  # its session.start, its new and its id.reserve


@pytest.mark.criterion("AC-78")
def test_a_line_of_another_session_on_a_file_the_commit_carries_goes_in_with_it(repo, tmp_path):
    """The file holds that write, so its line must go too, or G-W7 fails on a clean checkout."""
    a, b, key, theirs = _two(repo)
    rid = theirs.split("/")[1].split("-")[0] + "-" + theirs.split("/")[1].split("-")[1]
    _, line = run(repo, "task_comment", a, id=rid, text="A comments on B's item")  # A's line names B's file; it commits (every-write)
    assert f"; committed {head(repo)}" in line and theirs in files_at(repo) and f"including op lines that {key} left uncommitted" in line, line
    assert f"left uncommitted: 1 op line of {key}" in line, line  # its session.start, on the ledger
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(repo), str(clone))
    assert [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard == "G-W7"] == []


@pytest.mark.criterion("AC-78")
def test_sweep_takes_every_line_as_ce_45_did(repo):
    a, b, key, theirs = _two(repo)
    _, line = run(repo, "commit", a, message="Adopt a dead session's lines", sweep=True)
    assert theirs in files_at(repo) and "ledger.md" in files_at(repo) and "left uncommitted:" not in line, line
    assert f"left uncommitted by session {key}" in git(repo, "log", "-1", "--format=%B")
    assert git(repo, "status", "--porcelain").strip() == ""


@pytest.mark.criterion("AC-78")
def test_a_sweep_never_commits_a_record_whose_frontmatter_does_not_parse(repo):
    """CE-134: the milestone's refusal (CE-133) holds on `commit --sweep` too. A dead session's
    record left mid-edit by hand would ride in with its op line, and a clean checkout of the
    commit would not lint. The session commit refuses before git runs (its lint cannot read the
    record), and the commit under it refuses on its own, naming the file; once the edit is
    finished, the sweep carries it."""
    a, b, key, theirs = _two(repo)
    rec = repo / theirs
    good = rec.read_bytes()
    rec.write_bytes(good.replace(b"pri: LATER", b"pri: LATER\nlabels: [half"))  # mid-edit, by hand
    before = count(repo)
    with pytest.raises(Refusal, match=rf"lint fails on what this commit carries: schema {re.escape(theirs)}: does not parse: frontmatter is not valid YAML"):
        run(repo, "commit", a, message="Adopt a dead session's lines", sweep=True)  # lint's failure, naming the file (CE-161)
    out = eng(repo).store.commit_paths("Adopt a dead session's lines", [], a.session, sweep=True)  # the commit `commit` runs after its lint
    assert not out.sha and f"{theirs} does not parse (frontmatter is not valid YAML" in out.note, out
    assert count(repo) == before and theirs not in git(repo, "ls-files")
    rec.write_bytes(good)  # the edit is finished (here: undone)
    _, line = run(repo, "commit", a, message="Adopt a dead session's lines", sweep=True)
    assert line.startswith(f"committed {head(repo)}") and theirs in files_at(repo), line


UNPARSEABLE = {  # a hand edit in progress, four ways, and (a regex) what the refusals say of it
    "yaml": (lambda b: b.replace(b"pri: LATER", b"pri: LATER\nlabels: [half"), r"frontmatter is not valid YAML"),
    "fence": (lambda b: b.replace(b"\n---\n", b"\n", 1), r"frontmatter has no closing `---` line"),
    "not-utf8": (lambda b: b + b"\n\xff half-pasted\n", r"is not UTF-8 \(invalid start byte at byte"),
    "fm-not-utf8": (lambda b: b.replace(b"pri: LATER", b"pri: LATER\nnote: \xff"), r"(frontmatter )?is not UTF-8 \(invalid start byte at byte"),
}


@pytest.mark.criterion("AC-78")
@pytest.mark.parametrize("how", sorted(UNPARSEABLE))
def test_a_record_that_does_not_parse_is_a_lint_failure_and_stops_no_commit_that_leaves_it_out(repo, how):
    """CE-161: a hand edit is legal (G-5) and caught by lint, not by a crash. A record left
    mid-edit is a `schema` failure naming its file, in `lint` and `lint --working`, and a read
    outside lint that meets it refuses naming the file. A commit that does not carry it goes in
    (it once refused, from lint raising, naming no file); one that carries it refuses (above)."""
    a, b, key, theirs = _two(repo)
    rec = repo / theirs
    good = rec.read_bytes()
    breaks, says = UNPARSEABLE[how]
    rec.write_bytes(breaks(good))
    for working in (False, True):
        named = [f for f in eng(repo).lint(working=working) if f.path == theirs and f.guard == "schema"]
        assert len(named) == 1 and re.match(rf"does not parse: {says}", named[0].message), (working, named)
        assert str(repo) not in named[0].message, named  # the file is the failure's path, said once
    rid = re.match(r"tasks/([A-Z]+-\d+)-", theirs)[1]
    for op, kw in [("task_show", {"id": rid}), *([("task_list", {})] if how != "not-utf8" else [])]:  # a list reads no body (AC-13)
        with pytest.raises(Refusal, match=rf"{re.escape(theirs)} does not parse: {says}"):
            run(repo, op, a, **kw)
    (repo / "a.py").write_text("a = 1\n", encoding="utf-8")
    _, line = run(repo, "commit", a, paths=["a.py"], message="CE-9: a")
    assert line.startswith(f"committed {head(repo)}") and f"left uncommitted: 2 op lines of {key}" in line, line
    assert "a.py" in files_at(repo) and theirs not in git(repo, "ls-files")
    assert rec.read_bytes() == breaks(good)  # the hand edit is the owner's: untouched


BODY_READERS = {  # a board record whose frontmatter parses, made into one a guard reads the body of (fix round 1)
    "open-question": lambda b, key, rec: b.ask_new("Red or blue?", session=key, actor=ACTOR, body=ASK_BODY).path,  # G-W4
    "reviewed-now": lambda b, key, rec: _edit(rec, b"pri: LATER", b"pri: NOW\nreview: yes"),  # G-W12
    "reviewed-closed": lambda b, key, rec: _edit(rec, b"state: open", b"state: closed\nreview: yes"),  # G-W13
}


def _edit(rec: Path, old: bytes, new: bytes) -> Path:
    rec.write_bytes(rec.read_bytes().replace(old, new, 1))
    return rec


@pytest.mark.criterion("AC-78")
@pytest.mark.parametrize("how", sorted(BODY_READERS))
def test_a_record_whose_body_does_not_parse_is_passed_over_by_the_guards_that_read_bodies(repo, how):
    """CE-161: "does not parse" is the whole file's. A board record's head parses, so `heads`
    yields it, but G-W4 (an open question's body) and G-W12/G-W13 (a reviewed item's) read its
    body, which is not UTF-8: lint raised there, naming no file, and refused every commit. Now
    every guard passes over it and the schema failure names it, in `lint` and `lint --working`."""
    a, b, key, theirs = _two(repo)
    path = BODY_READERS[how](b, key, repo / theirs)
    rel = path.relative_to(repo).as_posix()
    good = path.read_bytes()
    path.write_bytes(good + b"\n\xff half-pasted\n")
    e = eng(repo)  # one engine throughout, as the MCP server keeps one
    for working in (False, True):
        named = [f for f in e.lint(working=working) if f.path == rel]
        assert [f.guard for f in named if f.guard == "schema"] == ["schema"], (working, named)
        assert re.match(r"does not parse: is not UTF-8 \(invalid start byte at byte", next(f for f in named if f.guard == "schema").message), named
    path.write_bytes(good)  # fixed: the guards read it again (what was passed over is not remembered past a lint)
    again = [f.guard for f in e.lint(working=True) if f.path == rel]
    assert again == {"reviewed-now": ["G-W12"], "reviewed-closed": ["G-W4"], "open-question": []}[how], again  # no design review; `status` not deprecated
    path.write_bytes(good + b"\n\xff half-pasted\n")
    (repo / "a.py").write_text("a = 1\n", encoding="utf-8")
    _, line = run(repo, "commit", a, paths=["a.py"], message="CE-9: a")
    assert line.startswith(f"committed {head(repo)}") and "a.py" in files_at(repo), line
    assert rel not in git(repo, "ls-files")


@pytest.mark.criterion("AC-78")
def test_a_commit_with_only_another_sessions_lines_and_no_path_says_so(repo):
    a, b, key, theirs = _two(repo)
    before = count(repo)
    with pytest.raises(Refusal, match=rf"every uncommitted line in ops.jsonl is another session's.*2 op lines of {key}"):
        run(repo, "commit", a, message="nothing of mine")
    assert count(repo) == before


def test_a_milestone_leaves_another_sessions_lines_out_too(repo):
    """The adhoc case was an engine commit (`a24d18d`), not the session's own: the default is the same."""
    a, b, key, theirs = _two(repo)
    _, line = run(repo, "task_new", a, title="Mine")
    assert f"; committed {head(repo)}" in line and f"left uncommitted: 2 op lines of {key}" in line, line
    assert theirs not in files_at(repo)
    at_head = git(repo, "show", "HEAD:ops.jsonl")
    assert key not in at_head and '"op": "new", "id": "CE-2"' in at_head  # a partial op log: A's line, not B's


def test_a_failed_partial_commit_leaves_the_index_and_the_op_log_as_they_were(repo):
    a, b, key, theirs = _two(repo)
    _hook(repo, 'echo "hook says no" >&2\nexit 1')
    (repo / "a.py").write_text("a = 1\n", encoding="utf-8")
    before = ((repo / "ops.jsonl").read_bytes(), git(repo, "status", "--porcelain"), head(repo))
    with pytest.raises(Refusal, match=r"`git commit` failed \(hook says no\)"):
        run(repo, "commit", a, paths=["a.py"], message="CE-9: a")
    assert ((repo / "ops.jsonl").read_bytes(), git(repo, "status", "--porcelain"), head(repo)) == before
    _hook(repo, 'touch hook-ran\nexit 0')
    _, line = run(repo, "commit", a, paths=["a.py"], message="CE-9: a")
    assert "left uncommitted" in line and (repo / "hook-ran").exists(), line  # the partial commit runs hooks too


def test_select_takes_own_lines_lines_on_carried_paths_and_unreadable_ones():
    mine = json.dumps({"session": "2026-10-22b", "op": "new", "id": "CE-1", "path": "tasks/CE-1.md"})
    shared = json.dumps({"session": "2026-10-22a", "op": "comment", "id": "CE-1", "path": "tasks/CE-1.md"})
    under = json.dumps({"session": "2026-10-22a", "op": "set", "id": "CE-2", "path": "src/x.md"})
    elsewhere = json.dumps({"session": "2026-10-22a", "op": "set", "id": "CE-3", "path": "tasks/CE-3.md"})
    lines = [shared, mine, "not json", under, elsewhere]
    assert C.select(lines, "2026-10-22b", given=("src",)) == ([under], [shared, mine, "not json", elsewhere])  # CE-335: a path commit takes only lines naming a carried path
    assert C.select(lines, "2026-10-22b", given=("tasks/CE-1.md",)) == ([shared, mine], [ "not json", under, elsewhere])
    assert C.select(lines, "2026-10-22b") == ([shared, mine, "not json"], [under, elsewhere])
    assert C.select(lines, "2026-10-22b", sweep=True) == (lines, [])


@pytest.mark.criterion("AC-271")
def test_select_with_paths_takes_only_the_lines_naming_a_carried_path():
    """CE-335: a path commit takes lines naming a given path (a file, or under a given directory),
    whoever's session or lane, then the lines naming a path those name, to a fixed point; its own
    lines elsewhere and an unparseable line stay out. With no path: the split of CE-125."""
    a, b = "2026-12-20a", "2026-12-20b"
    on_given = _line(b, "comment", "CE-1", "tasks/CE-1-x.md")
    other_lane = _line(a, "comment", "CE-1", "tasks/CE-1-x.md", lane="CE-9")
    pulls = _line(b, "accept", "DEC-1", "decisions/DEC-1.md", paths=["src/x.py", "decisions/DEC-3.md"])
    third = _line(a, "set", "DEC-3", "decisions/DEC-3.md")
    mine_elsewhere = _line(a, "new", "CE-2", "tasks/CE-2-y.md")
    reserve = _line(a, "id.reserve", "CE-7", "")
    broken = "not json"
    lines = [mine_elsewhere, third, on_given, reserve, other_lane, pulls, broken]
    taken, left = C.select(lines, a, given=("tasks/CE-1-x.md", "src"))
    assert taken == [third, on_given, other_lane, pulls] and left == [mine_elsewhere, reserve, broken]
    assert C.select(lines, a) == ([mine_elsewhere, third, reserve, pulls, broken], [on_given, other_lane])
    assert C.select(lines, a, sweep=True) == (lines, [])
    assert C.select([mine_elsewhere, broken], a, given=("src",)) == ([], [mine_elsewhere, broken])


@pytest.mark.criterion("AC-271")
def test_a_path_commit_leaves_a_workflows_records_out(mrepo, tmp_path):
    """CE-335: one session writes two tasks' records during a run; the commit of one task's code and
    record leaves the other's out, with its line, and the reply names the lines left. A clone of the
    commit lints G-W7 clean; the next commit with no paths takes the rest."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Task one")
    run(mrepo, "task_new", c, title="Task two")
    run(mrepo, "task_comment", c, id="CE-2", text="written by a workflow's agent")
    (mrepo / "parser.py").write_text("x = 1\n", encoding="utf-8")
    one = next((mrepo / "tasks").glob("CE-1-*.md")).relative_to(mrepo).as_posix()
    two = next((mrepo / "tasks").glob("CE-2-*.md")).relative_to(mrepo).as_posix()
    _, line = run(mrepo, "commit", c, paths=["parser.py", one], message="CE-1: the parser")
    assert "parser.py" in files_at(mrepo) and one in files_at(mrepo) and "ops.jsonl" in files_at(mrepo) and two not in files_at(mrepo), files_at(mrepo)
    assert "left uncommitted: 3 op lines of this session on other files" in line, line
    at_head = git(mrepo, "show", "HEAD:ops.jsonl")
    assert '"CE-1"' in at_head and '"CE-2"' not in at_head
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(mrepo), str(clone))
    assert [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard == "G-W7"] == []
    _, line = run(mrepo, "commit", c, message="Board: the rest")
    assert two in files_at(mrepo) and "left uncommitted" not in line, line
    assert git(mrepo, "show", "HEAD:ops.jsonl").encode() == (mrepo / "ops.jsonl").read_bytes()


@pytest.mark.criterion("AC-271")
def test_a_code_only_commit_carries_no_op_log(mrepo):
    """CE-335: with op lines pending and HEAD holding an op log, a commit of code alone is just that
    code: the op log is not in it, and nothing of it is staged."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Already committed")
    run(mrepo, "commit", c, message="Board: one")
    run(mrepo, "task_new", c, title="Pending")
    (mrepo / "parser.py").write_text("x = 1\n", encoding="utf-8")
    run(mrepo, "commit", c, paths=["parser.py"], message="CE-1: the parser")
    assert files_at(mrepo) == ["parser.py"], files_at(mrepo)
    assert git(mrepo, "diff", "--cached", "--name-only").strip() == ""
    assert " M ops.jsonl" in git(mrepo, "status", "--porcelain")


def test_select_leaves_an_unparseable_line_that_names_another_session_with_it():
    """CE-128: a line cut short or hand-broken still names its session in its text; it is that
    session's, so it stays out with its lines. One naming this session, or none, goes in."""
    theirs = '{"at": "2026-10-22T10:00:00+08:00", "session": "2026-10-22a", "op": "new", "id": "CE-4", "pa'
    mine = '{"session": "2026-10-22b", "op": "set", "id": "CE-5"'
    lines = [theirs, mine, "not json"]
    assert C.select(lines, "2026-10-22b") == ([mine, "not json"], [theirs])
    assert C.select(lines, "2026-10-22b", sweep=True) == (lines, [])
    assert [C.session_of(x) for x in lines] == ["2026-10-22a", "2026-10-22b", None]
    assert C._whose([theirs]) == (("2026-10-22a", 1),)
    assert C.unparseable([theirs, json.dumps({"session": "x"}), "[1]"]) == [theirs, "[1]"]


@pytest.mark.criterion("AC-78")
def test_another_sessions_unparseable_line_stays_out_of_the_commit(repo, tmp_path):
    """CE-128: another session's broken op line rode into every commit, so the op log at HEAD
    failed G-W7 and the CE-63 lint before `context-engine commit` refused every commit that took
    an op line. Now it stays in the tree, named as that session's, and HEAD's op log parses."""
    a = start(repo)
    broken = '{"at": "2026-10-07T10:00:00+08:00", "session": "2026-10-07z", "op": "new", "id": "CE-40", "pa'
    with open(repo / "ops.jsonl", "a", encoding="utf-8", newline="\n") as f:
        f.write(broken + "\n")
    assert C.unparseable(C.taken_lines(repo, "ops.jsonl", a.session)) == []  # what the commit lint can rely on
    assert C.unparseable(C.taken_lines(repo, "ops.jsonl", a.session, sweep=True)) == [broken]
    _, line = run(repo, "task_new", a, title="Mine")
    assert f"; committed {head(repo)}" in line and "left uncommitted: 1 op line of 2026-10-07z" in line, line
    assert broken not in git(repo, "show", "HEAD:ops.jsonl") and broken in (repo / "ops.jsonl").read_text(encoding="utf-8")
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(repo), str(clone))
    assert [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard == "G-W7"] == []


@pytest.mark.criterion("AC-78")
@pytest.mark.parametrize("at_head", ["absent", "empty"])
def test_a_head_without_op_lines_still_leaves_another_sessions_lines_out(repo, tmp_path, at_head):
    """CE-133: only a repo with no commit yet takes every line, since a partial op log is built on
    HEAD. A HEAD whose op log is missing (a repo adopting the kit, its start commit refused) or
    empty is built on as well: taken_lines, pending and the commit itself take the same lines."""
    if at_head == "empty":
        (repo / "ops.jsonl").write_bytes(b"")
        git(repo, "add", "ops.jsonl")
        git(repo, "commit", "-q", "-m", "an empty op log")
    a, b = eng(repo, commit="off"), eng(repo, commit="off")
    mine = a.session_start(actor=ACTOR)
    a.new("task", "A's work", session=mine, actor=ACTOR)
    theirs = b.session_start(actor=ACTOR)
    rec = b.new("task", "B's half-done work", session=theirs, actor=ACTOR)
    their_file = rec.path.relative_to(repo).as_posix()
    taken = C.taken_lines(repo, "ops.jsonl", mine)
    assert taken and not [ln for ln in taken if their_file in ln], taken
    assert their_file not in C.carried_paths(repo, "ops.jsonl", mine)
    assert their_file not in C.pending(repo, "ops.jsonl", mine)
    assert their_file in C.taken_lines(repo, "ops.jsonl", mine, sweep=True)[-1]
    _, line = run(repo, "commit", ops.Caller(actor=ACTOR, session=mine), message="CE-9: A's")
    assert line.startswith(f"committed {head(repo)}") and f"left uncommitted: 1 op line of {theirs}" in line, line
    assert their_file not in files_at(repo) and their_file not in git(repo, "show", "HEAD:ops.jsonl")
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(repo), str(clone))
    assert [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard == "G-W7"] == []


def test_a_pause_lists_another_sessions_paths_as_uncommitted(repo):
    """Its own commit leaves another session's lines out, so the files they name stay
    uncommitted, and the pause record says so (INV-45's list, with `pending(session)`)."""
    a, b, key, theirs = _two(repo)
    run(repo, "pause_open", a, in_flight="half done", resume="finish it")
    rec = next(Engine(repo, today=lambda: TODAY).store.records("pause"))
    assert theirs in rec.doc.get("uncommitted") and "ledger.md" in rec.doc.get("uncommitted"), rec.doc.get("uncommitted")
    assert theirs not in files_at(repo)


def test_a_partial_commit_in_a_root_below_the_top_of_the_work_tree(tmp_path):
    """The partial op log's index entry is a path from the top of the work tree."""
    top = tmp_path / "mono"
    _write_target(top / "svc")
    _init(top)
    a, b, key, theirs = _two(top / "svc")
    _, line = run(top / "svc", "task_new", a, title="Mine, in a subdirectory")
    assert "; committed" in line and "left uncommitted" in line, line
    names = files_at(top)
    assert "svc/ops.jsonl" in names and "ops.jsonl" not in names and f"svc/{theirs}" not in names, names
    assert key not in git(top, "show", "HEAD:svc/ops.jsonl")
    assert git(top, "status", "--porcelain", "--", "ops.jsonl").strip() == ""


def test_a_partial_commit_whose_index_update_fails_says_so(repo):
    """Committed, but a post-commit hook holds git's index lock, so the real index keeps the old
    entries and a plain commit would undo the work: the reply warns and names the command."""
    a, b, key, theirs = _two(repo)
    _hook(repo, 'touch "$(git rev-parse --git-common-dir)/index.lock"\nexit 0', name="post-commit")
    (repo / "a.py").write_text("a = 1\n", encoding="utf-8")
    _, line = run(repo, "commit", a, paths=["a.py"], message="CE-9: a")
    assert line.startswith(f"committed {head(repo)}") and "WARNING: the index was not updated" in line and "git reset -q HEAD -- ops.jsonl a.py" in line, line


# -- the session commit lints what it carries (CE-63) ------------------------------------------


@pytest.mark.criterion("AC-78")
def test_the_session_commit_refuses_a_path_lint_fails_and_commits_the_rest(mrepo):
    """Adhoc AAR entry 18: a close-docs commit went in with lint red, since `commit` ran no
    check. It now runs lint and refuses when a failure sits on a path it would carry, a given
    path or one its op lines name; a failure elsewhere is not this commit's."""
    c = start(mrepo)
    note = mrepo / "HANDOFF.md"
    note.write_text(note.read_text(encoding="utf-8") + "\n## Banner (2026-10-07a)\n\n- stacked\n", encoding="utf-8")  # G-D8
    before = count(mrepo)
    with pytest.raises(Refusal, match=r"lint fails on what this commit carries: G-D8 HANDOFF\.md: 2 banner headings.*keep the newest"):
        run(mrepo, "commit", c, paths=["HANDOFF.md"], message="Note: by hand")
    assert count(mrepo) == before
    (mrepo / "a.py").write_text("a = 1\n", encoding="utf-8")
    _, line = run(mrepo, "commit", c, paths=["a.py"], message="CE-1: a")  # HANDOFF.md is not carried
    assert line.startswith(f"committed {head(mrepo)}"), line


@pytest.mark.criterion("AC-78")
def test_the_session_commit_lints_the_records_its_op_lines_name(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Hand-edited")
    rec = next((mrepo / "tasks").glob("CE-1-*.md"))
    rec.write_text(rec.read_text(encoding="utf-8").replace(f"moved: {c.session}", "moved: 2026-10-07a"), encoding="utf-8")  # G-W7
    before = count(mrepo)
    with pytest.raises(Refusal, match=rf"lint fails on what this commit carries: G-W7 {re.escape(rec.relative_to(mrepo).as_posix())}"):
        run(mrepo, "commit", c, message="Board: file CE-1")
    assert count(mrepo) == before


@pytest.mark.criterion("AC-78")
def test_the_session_commit_is_not_refused_for_another_sessions_unparseable_op_line(mrepo):
    """CE-128: another session's broken op line stays out of the commit, so the op log at HEAD
    parses; the lint before `context-engine commit` refused on G-W7's parse failure for the
    working op log all the same. Now it refuses only for a broken line the commit would take,
    and names it."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Mine")
    run(mrepo, "commit", c, message="Board: file CE-1")  # the op log is at HEAD
    run(mrepo, "task_new", c, title="Mine too")
    broken = '{"at": "2026-10-07T10:00:00+08:00", "session": "2026-10-07z", "op": "new", "id": "CE-40", "pa'
    log = mrepo / "ops.jsonl"
    with open(log, "a", encoding="utf-8", newline="\n") as f:
        f.write(broken + "\n")
    assert any(f.guard == "G-W7" and "do not parse as JSON" in f.message for f in eng(mrepo).lint())  # lint in the gate still reports it
    _, line = run(mrepo, "commit", c, message="Board: file CE-2")
    assert line.startswith(f"committed {head(mrepo)}") and "left uncommitted: 1 op line of 2026-10-07z" in line, line
    assert broken not in git(mrepo, "show", "HEAD:ops.jsonl") and broken in log.read_text(encoding="utf-8")
    run(mrepo, "task_new", c, title="Mine three")
    mine = broken.replace("2026-10-07z", c.session)
    with open(log, "a", encoding="utf-8", newline="\n") as f:
        f.write(mine + "\n")
    before = count(mrepo)
    with pytest.raises(Refusal, match=rf"lint fails on what this commit carries: G-W7 ops\.jsonl: 1 op line this commit would take does not parse as JSON \(line \d+: [^)]*{re.escape(c.session)}"):
        run(mrepo, "commit", c, message="Board: file CE-3")
    assert count(mrepo) == before


# -- the orientation note's banner goes alone (CE-175) ------------------------------------------


A_FACT = "- A's uncommitted fact, mid-edit."


def _opened(root) -> ops.Caller:
    """A session whose start is committed, so a banner commit leaves nothing of its own (CE-343)."""
    c = start(root)
    run(root, "commit", c, message="Open the session")
    return c


def _hand_edit(root: Path) -> None:
    """Session A's hand edit to the orientation note, outside the banner, not yet committed."""
    with open(root / "HANDOFF.md", "a", encoding="utf-8", newline="\n") as f:
        f.write(f"\n{A_FACT}\n")


def _banner(root: Path, c, text: str = "- B's banner.") -> str:
    sha = run(root, "banner_show", c)[1].split()[3]
    return run(root, "banner_set", c, text=text, seen=sha)[1]


@pytest.mark.criterion("AC-76")
def test_a_banner_commit_carries_the_banner_not_a_hand_edit_beside_it(mrepo):
    """CE-175, the repro: session B's banner set is a milestone, and its commit carried all of
    HANDOFF.md, session A's half-done hand edit with it. It now carries HEAD's note with the new
    banner in it; A's edit stays in the tree, and the reply says so."""
    b = _opened(mrepo)
    _hand_edit(mrepo)
    line = _banner(mrepo, b)
    assert re.search(rf"; committed {head(mrepo)} \(HANDOFF\.md: its banner only, so the hand edits beside it stay uncommitted", line), line
    at_head = git(mrepo, "show", "HEAD:HANDOFF.md")
    assert f"## Banner ({b.session})\n\n- B's banner.\n" in at_head and A_FACT not in at_head, at_head
    assert A_FACT in (mrepo / "HANDOFF.md").read_text(encoding="utf-8")
    assert git(mrepo, "status", "--porcelain") == " M HANDOFF.md\n"
    changed = [ln for ln in git(mrepo, "diff", "HEAD", "--", "HANDOFF.md").splitlines() if ln[:1] in "+-" and ln[:3] not in ("+++", "---")]
    assert [ln.rstrip("\r") for ln in changed] == ["+", f"+{A_FACT}"], changed  # nothing else differs


@pytest.mark.criterion("AC-78")
def test_a_given_orientation_note_goes_whole(mrepo):
    """CE-175: a path given to the session's own commit goes as the working file, whatever lines
    name it; so the hand edits a banner commit left behind are committed by path."""
    b = _opened(mrepo)
    _hand_edit(mrepo)
    _banner(mrepo, b)
    _, line = run(mrepo, "commit", b, paths=["HANDOFF.md"], message="Notes: A's fact")
    assert "banner only" not in line and A_FACT in git(mrepo, "show", "HEAD:HANDOFF.md"), line
    assert git(mrepo, "status", "--porcelain") == ""
    (mrepo / "context.toml").write_text(_toml({**MILESTONE_CONFIG, "engine": {**MILESTONE_CONFIG["engine"], "commit": "off"}}), encoding="utf-8")
    git(mrepo, "commit", "-q", "-m", "commit = off", "--", "context.toml")
    _hand_edit(mrepo)
    _banner(mrepo, b, "- B's banner, again.")  # commits nothing: its banner.set line is uncommitted when the note is given
    _, line = run(mrepo, "commit", b, paths=["HANDOFF.md"], message="Notes: the banner and A's second fact")
    assert "banner only" not in line and git(mrepo, "show", "HEAD:HANDOFF.md").count(A_FACT) == 2, line
    assert "- B's banner, again." in git(mrepo, "show", "HEAD:HANDOFF.md") and git(mrepo, "status", "--porcelain") == ""


def test_banner_only_grafts_the_working_banner_onto_heads_note():
    """CE-175's pure step: HEAD's note, its banner replaced by the working note's, in HEAD's own
    newline style; None when the working note has no banner."""
    assert C.banner_only("# H\n\n## Facts\n", "# H\n\n## Facts\n- x\n") is None
    crlf = "# H\r\n\r\n## Banner (2026-10-07b)\r\n\r\n- old\r\n\r\n## Facts\r\n\r\n- f\r\n"
    working = "# H\n\n## Banner (2026-11-08b)\n\n- new\n\n## Facts\n\n- f\n- hand\n"
    assert C.banner_only(crlf, working) == "# H\r\n\r\n## Banner (2026-11-08b)\r\n\r\n- new\r\n\r\n## Facts\r\n\r\n- f\r\n"
    assert C.banner_only("# H\n\n## Facts\n\n- f\n", working) == "# H\n\n## Banner (2026-11-08b)\n\n- new\n\n## Facts\n\n- f\n"  # the first banner


def test_an_unchanged_or_untracked_note_takes_the_plain_path(mrepo):
    """CE-175: with no hand edit the graft is the working note (a CRLF checkout of an LF note
    included), and when HEAD lacks the note there is nothing to graft onto: either way the whole
    file goes, as before, and the reply adds nothing."""
    b = _opened(mrepo)
    note = mrepo / "HANDOFF.md"
    lf = note.read_bytes().replace(b"\r\n", b"\n")  # `write_text` writes CRLF on Windows
    note.write_bytes(lf)
    if git(mrepo, "status", "--porcelain", "--", "HANDOFF.md"):  # on Linux the note is LF already
        git(mrepo, "commit", "-q", "-m", "an LF note", "--", "HANDOFF.md")
    note.write_bytes(lf.replace(b"\n", b"\r\n"))  # CRLF in the tree, LF at HEAD
    line = _banner(mrepo, b)
    assert line.endswith(f"; committed {head(mrepo)}") and git(mrepo, "status", "--porcelain") == "", line
    git(mrepo, "rm", "-q", "--cached", "HANDOFF.md")
    git(mrepo, "commit", "-q", "-m", "HANDOFF.md out of git")
    _hand_edit(mrepo)
    line = _banner(mrepo, b, "- B's banner, again.")
    assert line.endswith(f"; committed {head(mrepo)}") and A_FACT in git(mrepo, "show", "HEAD:HANDOFF.md"), line
    assert git(mrepo, "status", "--porcelain") == ""


def test_a_note_another_op_wrote_goes_whole(mrepo):
    """CE-175: the graft is only for a note nothing but banner.set lines name; a line of any other
    op naming it means that op's write is in the note, so the whole file goes."""
    b = start(mrepo)
    _hand_edit(mrepo)
    store = eng(mrepo).store
    store.log("note.edit", "HANDOFF", mrepo / "HANDOFF.md", b.session, ACTOR, ["facts"])  # another op that wrote the note
    line = _banner(mrepo, b)
    assert "banner only" not in line and A_FACT in git(mrepo, "show", "HEAD:HANDOFF.md"), line


@pytest.mark.criterion("AC-78")
def test_the_sessions_own_commit_grafts_a_banner_line_it_takes(mrepo):
    """CE-175 under `commit = "off"`: the banner set commits nothing, and the session's own commit
    with no paths takes its banner.set line, so it carries the note with its banner only."""
    (mrepo / "context.toml").write_text(_toml({**MILESTONE_CONFIG, "engine": {**MILESTONE_CONFIG["engine"], "commit": "off"}}), encoding="utf-8")
    git(mrepo, "commit", "-q", "-m", "commit = off", "--", "context.toml")
    b = start(mrepo)
    _hand_edit(mrepo)
    before = count(mrepo)
    _banner(mrepo, b)
    assert count(mrepo) == before
    _, line = run(mrepo, "commit", b, message="CE-1: banner")  # no paths: a given note would go whole
    assert re.search(r"^committed \w+: 3 paths \(HANDOFF\.md: its banner only, so the hand edits beside it stay uncommitted", line), line
    at_head = git(mrepo, "show", "HEAD:HANDOFF.md")
    assert "- B's banner." in at_head and A_FACT not in at_head, at_head
    assert git(mrepo, "status", "--porcelain") == " M HANDOFF.md\n"


def test_a_clean_close_with_a_banner_leaves_a_hand_edit_beside_it(mrepo):
    """CE-175 through `session close --banner`, the milestone a session does not choose."""
    b = start(mrepo)
    _hand_edit(mrepo)
    sha = run(mrepo, "banner_show", b)[1].split()[3]
    _, line = run(mrepo, "session_close", b, rows="none", summary=["nothing"], guards="gate 3 passed", read="board",
                  banner="- B's banner.", seen=sha)
    assert "HANDOFF.md: its banner only" in line, line
    at_head = git(mrepo, "show", "HEAD:HANDOFF.md")
    assert "- B's banner." in at_head and A_FACT not in at_head, at_head
    assert git(mrepo, "status", "--porcelain") == " M HANDOFF.md\n"


# -- a commit never changes a file its caller did not (CE-355) --------------------------------

PNG = b"\x89PNG\r\n\x1a\n\x00\x00\r\n\x00IEND"
CRLF = b"one\r\ntwo\r\n"
OTHER = '{"session": "other", "op": "x", "id": "Z-1", "path": "zz.md"}\n'  # left out, so the commit takes the temporary index


def _tree(root) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file() and not {".git", ".context"} & set(p.relative_to(root).parts)}


def _state(root):
    return git(root, "rev-parse", "HEAD"), git(root, "ls-files", "-s", "-v"), git(root, "status", "--porcelain"), _tree(root)


def _entry(root, path, at="index") -> tuple[str, bytes]:
    """The mode and bytes of ``path`` in the index or at HEAD."""
    mode = (git(root, "ls-files", "-s", "--", path) if at == "index" else git(root, "ls-tree", "HEAD", "--", path)).split()[0]
    p = subprocess.run(["git", "cat-file", "blob", f"{'HEAD' if at == 'HEAD' else ''}:{path}"], cwd=root, capture_output=True, check=True)
    return mode, p.stdout


def _seed(root, attrs: str = "", **files: bytes):
    """Commit ``files`` (``a_png`` is ``a.png``) as they are, then ``attrs``; the caller of a new session, whose lines are committed."""
    for name, data in files.items():
        (root / name.replace("_", ".")).write_bytes(data)
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "files")
    if attrs:
        (root / ".gitattributes").write_text(attrs + "\n", encoding="utf-8", newline="")
        git(root, "add", ".gitattributes")
        git(root, "commit", "-q", "--allow-empty", "-m", "attributes")
    c = start(root)
    git(root, "add", "ops.jsonl", "ledger.md")  # no line is left uncommitted, so a commit takes `git commit --only`
    git(root, "commit", "-q", "-m", "session")
    return c


def _commit(root, c, *paths) -> str:
    return eng(root).commit(list(paths), "work", session=c.session, actor=ACTOR)


def _refused(root, c, *paths) -> str:
    """The refusal of a commit of ``paths``, which leaves the index, HEAD and the tree as they were."""
    before = _state(root)
    with pytest.raises(Refusal) as e:
        _commit(root, c, *paths)
    assert _state(root) == before
    return str(e.value)


@pytest.mark.parametrize("attrs", ["* text=auto eol=lf", "* text eol=lf"])
@pytest.mark.parametrize("partial", [False, True])
def test_a_renamed_crlf_text_file_git_would_rewrite_refuses_and_both_remedies_work(mrepo, partial, attrs):
    c = _seed(mrepo, attrs, a_txt=CRLF, b_txt=CRLF, w_py=b"x = 1\n")
    if partial:
        with open(mrepo / "ops.jsonl", "a", encoding="utf-8", newline="") as f:
            f.write(OTHER)
    git(mrepo, "mv", "a.txt", "a 2.txt")
    git(mrepo, "mv", "b.txt", "b2.txt")
    (mrepo / "w.py").write_bytes(b"x = 2\n")
    why = _refused(mrepo, c, "a.txt", "a 2.txt", "b.txt", "b2.txt", "w.py")
    assert "a 2.txt (content), b2.txt (content)" in why and "w.py" not in why
    assert "git add --renormalize -- 'a 2.txt' b2.txt" in why and "plain `git commit`" in why
    git(mrepo, "add", "--renormalize", "--", "b2.txt")  # the remedy that takes git's line endings
    assert _commit(mrepo, c, "b.txt", "b2.txt").startswith("committed ")
    assert _entry(mrepo, "b2.txt", "HEAD") == ("100644", CRLF.replace(b"\r\n", b"\n"))
    git(mrepo, "commit", "-q", "-m", "the rename")  # the remedy that keeps the staged bytes, then the rest
    assert _entry(mrepo, "a 2.txt", "HEAD") == ("100644", CRLF)
    assert _commit(mrepo, c, "w.py").startswith("committed ")
    assert git(mrepo, "diff", "--cached", "--name-only") == "" and _entry(mrepo, "a 2.txt", "HEAD")[1] == CRLF


@pytest.mark.parametrize("partial", [False, True])
def test_a_staged_executable_bit_git_would_drop_refuses_and_a_plain_commit_keeps_it(mrepo, partial):
    c = _seed(mrepo, s_sh=b"echo\n")
    git(mrepo, "update-index", "--chmod=+x", "s.sh")
    git(mrepo, "commit", "-q", "-m", "executable")
    git(mrepo, "config", "core.filemode", "false")  # as on Windows: the disk's bit is not read
    (mrepo / "s.sh").chmod(0o644)
    if partial:
        with open(mrepo / "ops.jsonl", "a", encoding="utf-8", newline="") as f:
            f.write(OTHER)
    git(mrepo, "mv", "s.sh", "t.sh")
    assert "t.sh (mode 100755 to 100644)" in _refused(mrepo, c, "s.sh", "t.sh")
    git(mrepo, "commit", "-q", "-m", "the rename")
    assert _entry(mrepo, "t.sh", "HEAD") == ("100755", b"echo\n")
    (mrepo / "t.sh").write_bytes(b"echo 2\n")
    assert _commit(mrepo, c, "t.sh").startswith("committed ")
    assert _entry(mrepo, "t.sh", "HEAD") == ("100755", b"echo 2\n")


@pytest.mark.parametrize("how", ["renamed", "new"])
def test_an_edit_after_staging_does_not_let_git_drop_an_executable_bit_it_never_reads(mrepo, how):
    c = _seed(mrepo, s_sh=b"echo\n")
    git(mrepo, "config", "core.filemode", "false")
    if how == "renamed":
        git(mrepo, "update-index", "--chmod=+x", "s.sh")
        git(mrepo, "commit", "-q", "-m", "executable")
        git(mrepo, "mv", "s.sh", "t.sh")
    else:
        (mrepo / "t.sh").write_bytes(b"echo\n")
        git(mrepo, "add", "--chmod=+x", "t.sh")
    (mrepo / "t.sh").write_bytes(b"echo 2\n")
    (mrepo / "t.sh").chmod(0o644)
    paths = ["s.sh", "t.sh"] if how == "renamed" else ["t.sh"]
    why = _refused(mrepo, c, *paths)
    assert "t.sh (mode 100755 to 100644)" in why and "`git add` any edited since" in why
    git(mrepo, "add", "t.sh")  # the remedy, as written
    git(mrepo, "commit", "-q", "-m", "by hand")
    assert _entry(mrepo, "t.sh", "HEAD") == ("100755", b"echo 2\n")


@pytest.mark.parametrize("fix", ["* text=auto eol=lf", "* text eol=lf\n*.png binary"])
@pytest.mark.parametrize("how", ["new", "staged", "edited", "renamed", "late-nul"])
def test_a_binary_whose_line_endings_git_would_change_refuses_until_gitattributes_is_fixed(mrepo, how, fix):
    c = _seed(mrepo, "* text eol=lf" if how in ("new", "staged", "late-nul") else "", a_png=b"\x89PNG\n\x00")
    data, paths = PNG, ["n.png"]
    if how == "late-nul":  # past the first 8000 bytes, where a diff stops looking
        data = b"text\r\n" * 2000 + b"\x00"
    if how == "renamed":
        c = _seed(mrepo, "* text eol=lf", a_png=PNG)
        git(mrepo, "mv", "a.png", "n.png")
        paths = ["a.png", "n.png"]
    elif how == "edited":
        c = _seed(mrepo, "* text eol=lf", n_png=PNG + b"1")
        (mrepo / "n.png").write_bytes(data)
    else:
        (mrepo / "n.png").write_bytes(data)
    if how == "staged":
        os.utime(mrepo / "n.png", (1, 1))  # older than the index: git trusts the stat, so a plain `git add` would skip it
        git(mrepo, "add", "n.png")  # git's own add damaged the staged copy already
    why = _refused(mrepo, c, *paths)
    assert "binary files: n.png;" in why and "fix .gitattributes" in why
    assert ("git add --renormalize -- n.png" in why) == (how in ("staged", "edited"))
    (mrepo / ".gitattributes").write_text(fix + "\n", encoding="utf-8", newline="")
    if "--renormalize" in why:
        git(mrepo, "add", "--renormalize", "--", "n.png")
    assert _commit(mrepo, c, ".gitattributes", *paths).startswith("committed ")
    assert _entry(mrepo, "n.png", "HEAD") == ("100644", data)


def test_one_refusal_names_the_binary_and_the_text_file(mrepo):
    c = _seed(mrepo, "* text eol=lf", a_png=PNG, a_txt=CRLF)
    git(mrepo, "mv", "a.png", "b.png")
    git(mrepo, "mv", "a.txt", "b.txt")
    why = _refused(mrepo, c, "a.png", "b.png", "a.txt", "b.txt")
    assert "binary files: b.png;" in why and "b.txt (content)" in why
    assert "fix .gitattributes" in why and "git add --renormalize -- b.txt" in why


def test_a_binary_checked_out_with_converted_line_endings_is_no_change(mrepo):
    """HEAD's blob again is what the commit would record, whatever the tree's bytes are."""
    c = _seed(mrepo, "* text eol=lf", n_png=PNG.replace(b"\r\n", b"\n"), w_py=b"x = 1\n")
    (mrepo / "n.png").write_bytes(PNG)
    (mrepo / "w.py").write_bytes(b"x = 2\n")
    assert _commit(mrepo, c, "n.png", "w.py").startswith("committed ")
    assert files_at(mrepo) == ["ops.jsonl", "w.py"] or files_at(mrepo) == ["w.py"]


@pytest.mark.parametrize("attrs", ["", "* text eol=lf"])
def test_ordinary_changes_commit_as_before(mrepo, attrs):
    """Edits, an add then a chmod or another edit, a deletion, a new file, a link, a directory and a submodule."""
    c = _seed(mrepo, attrs, crlf_txt=CRLF, gone_txt=b"x\n", run_sh=b"echo\n")
    (mrepo / "crlf.txt").write_bytes(CRLF + b"three\r\n")
    (mrepo / "gone.txt").unlink()
    (mrepo / "d").mkdir()
    (mrepo / "d" / "[1] n.txt").write_bytes(b"new\n")
    (mrepo / "two.txt").write_bytes(b"staged\n")
    (mrepo / "run2.sh").write_bytes(b"echo\n")
    (mrepo / "brief.txt").write_bytes(b"added, then removed\n")
    git(mrepo, "add", "two.txt", "run2.sh", "brief.txt")
    (mrepo / "brief.txt").unlink()
    (mrepo / "two.txt").write_bytes(b"edited after\n")
    sub = mrepo / "sub"
    sub.mkdir()
    _init(sub, commit=False)
    git(sub, "commit", "-q", "--allow-empty", "-m", "s")
    git(mrepo, "add", "sub")
    paths = ["crlf.txt", "gone.txt", "d", "two.txt", "run2.sh", "brief.txt", "sub"]
    posix = os.name == "posix"
    if posix:
        (mrepo / "run2.sh").chmod(0o755)
        (mrepo / "d" / "ln").symlink_to("../two.txt")
    assert _commit(mrepo, c, *paths).startswith("committed ")
    assert _entry(mrepo, "crlf.txt", "HEAD")[1] == (CRLF + b"three\r\n").replace(b"\r\n", b"\n" if attrs else b"\r\n")
    assert _entry(mrepo, "two.txt", "HEAD")[1] == b"edited after\n"
    at = {ln.split("\t")[1]: ln.split()[0] for ln in git(mrepo, "ls-tree", "-r", "HEAD").splitlines()}
    assert "gone.txt" not in at and "brief.txt" not in at
    assert at["d/[1] n.txt"] == "100644" and at["sub"] == "160000"
    if posix:
        assert at["run2.sh"] == "100755" and at["d/ln"] == "120000"
    assert git(mrepo, "diff", "--cached", "--name-only") == ""


def test_unedited_files_git_would_record_as_they_are_never_stop_a_directory(mrepo):
    """The check starts from HEAD, as `git commit --only` does: a CRLF file HEAD has stays CRLF under
    `text=auto`, and a mode HEAD has is kept when the disk's is not read. A skip-worktree file is passed over."""
    d = mrepo / "d"
    d.mkdir()
    for name, data in (("crlf.txt", CRLF), ("s.sh", b"echo\n"), ("w.py", b"x = 1\n"), ("skip.png", b"\x89PNG\x00")):
        (d / name).write_bytes(data)
    git(mrepo, "add", "d")
    git(mrepo, "update-index", "--chmod=+x", "d/s.sh")
    git(mrepo, "commit", "-q", "-m", "d")
    git(mrepo, "config", "core.filemode", "false")
    c = _seed(mrepo, "* text=auto eol=lf\nd/skip.png text")
    git(mrepo, "update-index", "--skip-worktree", "d/skip.png")
    (d / "skip.png").write_bytes(PNG)
    (d / "w.py").write_bytes(b"x = 2\n")
    assert _commit(mrepo, c, "d").startswith("committed ")
    assert files_at(mrepo) == ["d/w.py"]


def test_a_file_git_calls_unmodified_refuses_when_new_attributes_would_change_its_blob(mrepo):
    """Its bytes on disk are not the staged blob's, so only git's own word says nobody edited it."""
    (mrepo / ".gitattributes").write_text("* text eol=crlf\n", encoding="utf-8", newline="")
    (mrepo / "a.txt").write_bytes(CRLF)
    os.utime(mrepo / "a.txt", (1, 1))  # older than the index, so git trusts the stat
    git(mrepo, "add", "a.txt")
    c = start(mrepo)
    (mrepo / ".gitattributes").write_text("* -text\n", encoding="utf-8", newline="")
    assert "a.txt (content)" in _refused(mrepo, c, "a.txt")
    git(mrepo, "add", "--renormalize", "--", "a.txt")
    assert _commit(mrepo, c, "a.txt").startswith("committed ")


def test_a_milestone_whose_record_git_would_rewrite_keeps_the_write_and_says_so(mrepo):
    c = _seed(mrepo, "* text=auto eol=lf")
    run(mrepo, "record_new", c, kind="decision", title="Kept", body="Owner words.", fields={"actor": "owner", "decision_status": "BUILT"})  # it waits, so the banner's commit takes it (CE-363)
    rec = next((mrepo / "decisions").glob("DEC-1-*.md"))
    rel = rec.relative_to(mrepo).as_posix()
    rec.write_bytes(rec.read_bytes().replace(b"\n", b"\r\n"))
    git(mrepo, "update-index", "--add", "--cacheinfo",
        f"100644,{git(mrepo, 'hash-object', '-w', '--no-filters', rel).strip()},{rel}")
    before = git(mrepo, "rev-parse", "HEAD"), git(mrepo, "ls-files", "-s")
    line = _banner(mrepo, c)
    assert f"; not committed: git would record these otherwise than they are staged, though nobody changed that: {rel} (content)" in line
    assert (git(mrepo, "rev-parse", "HEAD"), git(mrepo, "ls-files", "-s")) == before
    git(mrepo, "add", "--renormalize", "--", rel)
    assert _commit(mrepo, c).startswith("committed ")
    assert rel in files_at(mrepo) and b"\r\n" not in _entry(mrepo, rel, "HEAD")[1]
    assert [str(f) for f in Engine(mrepo, today=lambda: TODAY).lint() if f.guard == "G-W7"] == []


def test_a_check_git_cannot_finish_refuses_and_leaves_the_work(mrepo):
    c = _seed(mrepo, "* text eol=lf")
    git(mrepo, "config", "core.safecrlf", "true")  # git then refuses to convert at all
    (mrepo / "n.txt").write_bytes(CRLF)
    why = _refused(mrepo, c, "n.txt")
    assert "`git update-index` failed in a check of what the commit would record (fatal: CRLF would be replaced by LF in n.txt)" in why


def test_the_check_runs_no_hook_and_a_fixed_number_of_git_calls(mrepo, monkeypatch):
    c = _seed(mrepo)
    _hook(mrepo, "echo x >> .git/index-hook-ran\nexit 0", "post-index-change")
    for i in range(30):
        (mrepo / f"n{i}.txt").write_bytes(b"x\n")
    calls, real = [], C._Git.run
    monkeypatch.setattr(C._Git, "run", lambda self, *a, **k: (calls.append(a), real(self, *a, **k))[1])
    root = eng(mrepo).root
    with tempfile.TemporaryDirectory() as tmp:
        assert C._unasked(C._Git(root), root, Path(tmp), ["."], [f"n{i}.txt" for i in range(30)], "HEAD") == ("", "")
    assert len(calls) == 4
    assert not (mrepo / ".git" / "index-hook-ran").exists()


# -- a commit another process lands meanwhile is never undone (CE-364) -------------------------


def _shared(root):
    """Session A about to commit ``a.py`` by the temporary index (B's lines stay out); ``other.txt`` is at HEAD, ``staged.txt`` is staged."""
    for name in ("other.txt", "a.py"):
        (root / name).write_text("1\n", encoding="utf-8")
    git(root, "add", "other.txt", "a.py")
    git(root, "commit", "-q", "-m", "files")
    a, *_ = _two(root)
    (root / "a.py").write_text("2\n", encoding="utf-8")
    (root / "staged.txt").write_text("s\n", encoding="utf-8")
    git(root, "add", "staged.txt")
    return a


def _land(root, path="other.txt", text="2\n", title="theirs"):
    """Another process's plain commit of ``path``, by path."""
    (root / path).write_text(text, encoding="utf-8")
    git(root, "commit", "-q", "-m", title, "-o", path)


def _around(monkeypatch, step, before=None, after=None):
    """Run ``before`` and ``after`` around the commit's first git command ``step`` (a ``show`` of HEAD by name is read before it)."""
    real, todo = C._Git.run, [True]

    def fake(self, *args, **kw):
        mine = args[0] == step and not args[1].startswith("HEAD:") and bool(todo) and bool(todo.pop())
        if mine and before:
            before()
        try:
            return real(self, *args, **kw)
        finally:
            if mine and after:
                after()

    monkeypatch.setattr(C._Git, "run", fake)


def _undisturbed(root) -> tuple:
    """What a refused commit leaves alone; ``other.txt`` is the other process's own."""
    index = [ln for ln in git(root, "ls-files", "-s").splitlines() if not ln.endswith("\tother.txt")]
    return index, {k: v for k, v in _tree(root).items() if k != "other.txt"}


@pytest.mark.parametrize("when", ["after HEAD's op log is read", "after the index is built", "in a pre-commit hook"])
def test_a_commit_that_lands_during_a_partial_commit_is_kept_and_ours_refused_before_it_lands(repo, monkeypatch, when):
    a = _shared(repo)
    before = _undisturbed(repo)
    with monkeypatch.context() as m:
        if when == "in a pre-commit hook":  # git refuses the moved HEAD; the engine must not try again on the old index
            _hook(repo, '[ -e .git/landed ] && exit 0\ntouch .git/landed\nunset GIT_INDEX_FILE\necho 2 >other.txt\ngit commit -q -m theirs -o other.txt')
        else:
            _around(m, "show" if "op log" in when else "read-tree", after=lambda: _land(repo))
        with pytest.raises(Refusal, match="another commit landed while this one was being made.*nothing was committed: run it again"):
            _commit(repo, a, "a.py")
    assert git(repo, "log", "-1", "--format=%s").strip() == "theirs" and git(repo, "show", "HEAD:other.txt") == "2\n"
    assert _undisturbed(repo) == before
    assert "work" not in git(repo, "reflog")  # never landed, so no post-commit hook saw it
    assert _commit(repo, a, "a.py").startswith(f"committed {head(repo)}")
    assert (git(repo, "show", "HEAD:other.txt"), git(repo, "show", "HEAD:a.py")) == ("2\n", "2\n")
    assert git(repo, "diff", "--cached", "--name-only").split() == ["staged.txt"]


@pytest.mark.parametrize("path", ["other.txt", "a.py"])
@pytest.mark.parametrize("slow", [False, True])
def test_a_commit_that_landed_on_an_unseen_one_is_taken_back(repo, monkeypatch, path, slow):
    """The other commit lands after the last look at HEAD, so ours lands on it and undoes it; a slow post-commit hook hides neither."""
    a = _shared(repo)
    if slow:
        _hook(repo, f"[ -e .git/slow ] && sleep {_HOOK_SLEEP}\nexit 0", "post-commit")
        monkeypatch.setattr(C, "GIT_TIMEOUT", 2)
    seen = []

    def theirs():
        _land(repo, path, "3\n")
        (repo / ".git" / "slow").touch()
        seen.append((git(repo, "rev-parse", "HEAD"), _undisturbed(repo), git(repo, "ls-files", "-s")))

    with monkeypatch.context() as m:
        _around(m, "commit", before=theirs)
        with pytest.raises(Refusal, match="another commit landed"):
            _commit(repo, a, "a.py")
    assert (git(repo, "rev-parse", "HEAD"), _undisturbed(repo), git(repo, "ls-files", "-s")) == seen[0]
    assert ": work" in git(repo, "reflog")  # it did land
    assert git(repo, "show", f"HEAD:{path}") == "3\n"


def test_a_commit_that_cannot_be_taken_back_names_what_it_undid(repo, monkeypatch):
    a = _shared(repo)
    (repo / "third.txt").write_text("1\n", encoding="utf-8")
    git(repo, "add", "third.txt")
    _around(monkeypatch, "commit", before=lambda: _land(repo), after=lambda: _land(repo, "third.txt", title="on top"))
    line = _commit(repo, a, "a.py")
    ours, unseen = git(repo, "rev-parse", "--short", "HEAD~1").strip(), git(repo, "rev-parse", "HEAD~2")[:12]
    assert line.startswith(f"committed {ours}:") and f"WARNING: it landed on {unseen}, a commit made meanwhile, and could not be taken back" in line, line
    assert f"undid that commit's work in: other.txt; compare each with `git diff {unseen} -- <path>`" in line, line
    assert git(repo, "log", "-1", "--format=%s").strip() == "on top" and (repo / "other.txt").read_text(encoding="utf-8") == "2\n"


def test_a_commit_that_lands_on_a_branch_switched_to_meanwhile_says_so(repo, monkeypatch):
    a = _shared(repo)
    _around(monkeypatch, "commit", before=lambda: git(repo, "symbolic-ref", "HEAD", "refs/heads/new"))
    line = _commit(repo, a, "a.py")
    assert line.startswith(f"committed {git(repo, 'rev-parse', '--short', 'new').strip()}:") and "it did not land on the commit it was built on (HEAD was switched" in line, line


@pytest.mark.parametrize("holder", ["refs/heads/main", "refs/tags/built", "refs/remotes/origin/main"])
def test_a_commit_taken_back_that_a_ref_still_holds_is_refused_and_the_ref_named(repo, monkeypatch, tmp_path, holder):
    """A branch made on ours, or a post-commit hook's tag or push: HEAD's branch no longer has it, so the reply is no commit."""
    a = _shared(repo)
    git(tmp_path, "init", "-q", "--bare", "remote")
    git(repo, "remote", "add", "origin", str(tmp_path / "remote"))
    if "heads" not in holder:
        _hook(repo, '[ -e .git/once ] || exit 0\nrm .git/once\n' + ("git tag built" if "tags" in holder else "git push -q origin main"), "post-commit")

    def before():
        _land(repo)
        (repo / ".git" / "once").touch()

    _around(monkeypatch, "commit", before=before, after=lambda: "heads" in holder and git(repo, "checkout", "-q", "-b", "new"))
    with pytest.raises(Refusal) as e:
        _commit(repo, a, "a.py")
    ours, theirs = git(repo, "rev-parse", holder)[:12], git(repo, "rev-parse", "HEAD")[:12]
    assert f"nothing was committed; {ours} is off this branch, but {holder} still holds it (a hook's tag or push?), and it undoes {theirs}'s work in other.txt: run it again" in str(e.value)
    assert "could not be taken back" not in str(e.value) and git(repo, "log", "-1", "--format=%s").strip() == "theirs"


def _side(root, name):
    """A branch with one commit: a binary of its own, and for ``side`` a change of ``other.txt``'s only line."""
    git(root, "checkout", "-q", "-b", name)
    (root / f"{name}.bin").write_bytes(PNG + name.encode())
    if name == "side":
        (root / "other.txt").write_text("side\n", encoding="utf-8")
    git(root, "add", f"{name}.bin", "other.txt")
    git(root, "commit", "-q", "-m", name, "-o", f"{name}.bin", "other.txt")
    git(root, "checkout", "-q", "main")


@pytest.mark.parametrize("gone", [False, True])
@pytest.mark.parametrize("how", ["clean", "conflict", "fast-forwardable", "octopus", "octopus over HEAD"])
def test_a_merge_our_commit_ended_is_named_and_the_warning_recovers_it(repo, monkeypatch, how, gone):
    """git may leave HEAD out of the parents (octopus over HEAD), so the first parent is no commit to go back to."""
    a = _shared(repo)
    git(repo, "commit", "-q", "-m", "staged", "-o", "staged.txt")
    sides = ["side", "side2"] if "octopus" in how else ["side"]
    for name in sides:
        _side(repo, name)
    if how in ("clean", "conflict", "octopus"):  # else HEAD is an ancestor of every side
        _land(repo, "other.txt" if how == "conflict" else "staged.txt", "main\n", title="diverged")
    base = git(repo, "rev-parse", "HEAD").strip()
    with monkeypatch.context() as m:
        _around(m, "commit", before=lambda: git(repo, "merge", "-q", "--no-commit", *(["--no-ff"] if how == "fast-forwardable" else []), *sides, check=False))
        line = _commit(repo, a, "a.py")
    merged = [git(repo, "rev-parse", s).strip() for s in sides]
    assert git(repo, "log", "-1", "--format=%P").split() == ([] if how == "octopus over HEAD" else [base]) + merged
    assert line.startswith(f"committed {head(repo)}:") and line.count("WARNING") == 1, line
    assert f"a merge begun at the same moment was ended by this commit without its content, and git now counts {', '.join(m[:12] for m in merged)} as merged" in line, line
    assert not (repo / ".git" / "MERGE_HEAD").exists() and git(repo, "cat-file", "-t", f"HEAD:{sides[0]}.bin", check=False) == ""
    if gone:  # the tree was cleaned: the commands bring the content back
        git(repo, "checkout", "-q", "-f", "HEAD", "--", "other.txt")
        git(repo, "rm", "-q", "-f", *(f"{s}.bin" for s in sides))
        commands = re.findall(r"`(git diff --binary \S+) \| (git apply --3way)`", line)
        assert len(commands) == len(sides)
        for diff, apply in commands:
            patch = subprocess.run(diff.split(), cwd=repo, check=True, capture_output=True).stdout
            assert subprocess.run(apply.split(), cwd=repo, input=patch, capture_output=True).returncode == (how == "conflict")
    if how == "conflict":
        assert "UU other.txt" in git(repo, "status", "--porcelain")
        (repo / "other.txt").write_text("resolved\n", encoding="utf-8")
        git(repo, "add", "other.txt")
    git(repo, "commit", "-q", "-m", "the merge's changes")
    for name in sides:
        assert _entry(repo, f"{name}.bin", "HEAD")[1] == PNG + name.encode()
    assert git(repo, "show", "HEAD:other.txt") == {"conflict": "resolved\n"}.get(how, "side\n") and git(repo, "show", "HEAD:a.py") == "2\n"


@pytest.mark.parametrize("state", ["prepared", "committed"])
def test_a_take_back_that_times_out_says_what_head_says(repo, monkeypatch, state):
    """A reference-transaction hook outlasts git's time before the branch moves back, or after."""
    a = _shared(repo)
    _hook(repo, f'[ "$1" = {state} ] && [ -e .git/landed ] && sleep {_HOOK_SLEEP}\nexit 0', "reference-transaction")
    monkeypatch.setattr(C, "GIT_TIMEOUT", 2)
    with monkeypatch.context() as m:
        _around(m, "commit", before=lambda: _land(repo), after=(repo / ".git" / "landed").touch)
        if state == "committed":
            with pytest.raises(Refusal, match="so nothing was committed: run it again"):
                _commit(repo, a, "a.py")
        else:
            line = _commit(repo, a, "a.py")
            assert line.startswith(f"committed {head(repo)}:") and "could not be taken back, so it undid that commit's work in: other.txt;" in line, line
    assert git(repo, "log", "-1", "--format=%s").strip() == ("theirs" if state == "committed" else "work")


def test_a_short_hash_and_a_hook_that_rewrites_the_message_do_not_hide_our_commit(repo):
    a = _shared(repo)
    git(repo, "config", "core.abbrev", "4")
    _hook(repo, 'echo rewritten >"$1"', "commit-msg")
    line = _commit(repo, a, "a.py")
    ours = git(repo, "rev-parse", "--short", "HEAD").strip()
    assert len(ours) == 4 and line.startswith(f"committed {ours}:") and "WARNING" not in line, line


@pytest.mark.parametrize("rewritten", [False, True])
def test_our_commit_is_found_by_its_message_when_git_names_none(repo, monkeypatch, rewritten):
    """Never HEAD instead: that may be anyone's by then."""
    a = _shared(repo)
    if rewritten:
        _hook(repo, 'echo rewritten >"$1"', "commit-msg")
    real = C._Git.run

    def silent(self, *args, **kw):
        p = real(self, *args, **kw)
        if args[0] == "commit":
            p.stdout = ""
            _land(repo)
        return p

    monkeypatch.setattr(C._Git, "run", silent)
    line = _commit(repo, a, "a.py")
    assert git(repo, "log", "-1", "--format=%s", "HEAD~1").strip() == ("rewritten" if rewritten else "work")
    if rewritten:
        assert "WARNING: git did not say which commit it made" in line, line
    else:
        assert line.startswith(f"committed {git(repo, 'rev-parse', '--short', 'HEAD~1').strip()}:") and "WARNING" not in line, line


@pytest.mark.parametrize("slow", [False, True])
def test_a_later_commit_that_undoes_ours_is_named_and_one_that_does_not_is_not(repo, monkeypatch, slow):
    """Until the real index is reset, a plain commit by anyone carries our paths as they were."""
    a = _shared(repo)
    if slow:  # the later commit comes from the hook, which then outlasts git's time
        _hook(repo, f"[ -e .git/once ] && exit 0\ntouch .git/once\nunset GIT_INDEX_FILE\ngit commit -q -m later\nsleep {_HOOK_SLEEP}", "post-commit")
        monkeypatch.setattr(C, "GIT_TIMEOUT", 3)
    with monkeypatch.context() as m:
        if not slow:
            _around(m, "commit", after=lambda: git(repo, "commit", "-q", "-m", "later"))
        line = _commit(repo, a, "a.py")
    assert line.startswith(f"committed {git(repo, 'rev-parse', '--short', 'HEAD~1').strip()}:"), line
    assert ("git took over 3s after the commit landed" in line) == slow, line
    assert f"HEAD has moved on to {git(repo, 'rev-parse', 'HEAD')[:12]}, which holds these otherwise than this commit: a.py;" in line, line
    if slow:
        return
    (repo / "other.txt").write_text("2\n", encoding="utf-8")
    (repo / "staged.txt").write_text("2\n", encoding="utf-8")
    _around(monkeypatch, "commit", after=lambda: git(repo, "commit", "-q", "-m", "two files", "-o", "other.txt", "staged.txt"))
    line = _commit(repo, a, "a.py")  # the remedy
    assert line.startswith(f"committed {git(repo, 'rev-parse', '--short', 'HEAD~1').strip()}:") and "WARNING" not in line, line
    assert "a.py" in files_at(repo, "HEAD~1") and ": 1 path " in line, line  # counts its own files, not the later commit's


def test_a_milestone_keeps_its_write_and_a_pause_refuses_when_another_commit_lands(repo, monkeypatch):
    a = _shared(repo)
    with monkeypatch.context() as m:
        _around(m, "read-tree", after=lambda: _land(repo))
        _, line = run(repo, "task_new", a, title="Mine")
    assert "; not committed: another commit landed while" in line and "run it again, or commit by hand" in line, line
    assert git(repo, "status", "--porcelain", "--", "tasks").count("??") >= 1
    with monkeypatch.context() as m:
        _around(m, "read-tree", after=lambda: _land(repo, text="3\n"))
        with pytest.raises(Refusal, match=r"the pause record was written but not committed \(another commit landed"):
            run(repo, "pause_open", a, in_flight="half done", resume="finish it")
    _, line = run(repo, "task_new", a, title="Next")
    assert "; committed" in line and git(repo, "show", "HEAD:other.txt") == "3\n", line
    assert {"tasks/CE-2-mine.md", "tasks/CE-3-next.md"} < set(files_at(repo)) and any(f.startswith("working/PAU-1") for f in files_at(repo))


@pytest.mark.parametrize("branch", ["main", "a]b", "x-abcdef1]y", "abcdef12"])
def test_gits_reply_names_our_commit_whatever_the_branch(branch):
    assert C.SHA_RE.search(f"[{branch} 1234567] title [main 7654321] x\n 1 file changed").group(1) == "1234567"


def test_a_partial_commit_is_built_from_one_reading_of_head(mrepo, monkeypatch):
    """The index, the op log and the orientation note all come from the commit HEAD was read as, whatever HEAD does meanwhile."""
    a, *_ = _two(mrepo)
    _hand_edit(mrepo)
    base, calls, real = git(mrepo, "rev-parse", "HEAD").strip(), [], subprocess.run
    spy = lambda args, *a, **k: (calls.append(list(args)), real(args, *a, **k))[1]
    monkeypatch.setattr(C, "subprocess", types.SimpleNamespace(**{**vars(subprocess), "run": spy}))
    line = _banner(mrepo, a)
    assert "; committed" in line and "its banner only" in line, line
    built = calls[:next(i for i, c in enumerate(calls) if c[1] == "commit")]
    assert [c[2] for c in built if c[1] in ("show", "read-tree")] == [f"{base}:./ops.jsonl", f"{base}:./HANDOFF.md", base]


# -- a commit that put older versions back is named afterwards (CE-371) ------------------------

UNDID = "## Commits that undid others' work"


def _undid(root, c) -> str:
    """Orient's part on commits that undid others' work, or "" when there is none."""
    said = eng(root).orient(c.session)
    return said.split(UNDID, 1)[1].split("\n## ", 1)[0] if UNDID in said else ""


def _stale(root, base: str) -> str:
    """A plain commit of an index read at ``base``, as one begun before the index was reset makes; the tree is not touched."""
    env = {**os.environ, "GIT_INDEX_FILE": str(root / ".git" / "stale-index")}
    for args in (("read-tree", base), ("commit", "-q", "-m", "stale")):
        subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)
    git(root, "reset", "-q")
    return head(root)


@pytest.mark.criterion("AC-315")
@pytest.mark.parametrize("after", ["again", "meant"])
def test_a_plain_commit_that_undid_ours_after_the_reply_is_named_by_orient_until_the_work_is_back(repo, tmp_path, after):
    """Real processes: a plain commit started from our post-commit hook reads the index before it is reset, and lands after we answered."""
    a = _shared(repo)
    wait = "n=0; while [ ! -e .git/{} ] && [ $n -lt 600 ]; do sleep 0.05; n=$((n+1)); done"
    _hook(repo, "[ -e .git/once ] && exit 0\ntouch .git/once\n"
                "( unset GIT_INDEX_FILE GIT_DIR GIT_PREFIX; git commit -q -m plain >.git/plain.log 2>&1 ) &\n" + wait.format("started"), "post-commit")
    _hook(repo, 'grep -q plain "$1" || exit 0\ntouch .git/started\n' + wait.format("go"), "commit-msg")
    line = _commit(repo, a, "a.py")
    ours = head(repo)
    assert line.startswith(f"committed {ours}:") and "WARNING" not in line, line
    (repo / ".git" / "go").touch()
    end = time.time() + 20
    while git(repo, "log", "-1", "--format=%s").strip() != "plain" or (repo / ".git" / "index.lock").exists():
        assert time.time() < end, (repo / ".git" / "plain.log").read_text()
        time.sleep(0.05)
    assert git(repo, "show", "HEAD:a.py") == "1\n" and (repo / "a.py").read_text() == "2\n"
    part = _undid(repo, a)
    assert f"- {head(repo)} plain put back older versions of a.py," in part and "`context-engine commit a.py -m" in part, part
    if after == "again":
        _commit(repo, a, "a.py")
        assert git(repo, "show", "HEAD:a.py") == "2\n"
        clone = tmp_path / "clone"
        git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(repo), str(clone))
        assert [str(f) for f in eng(clone).lint() if f.guard in ("G-W7", "G-D3")] == []
    else:
        (repo / "a.py").write_text("1\n", encoding="utf-8")
    assert _undid(repo, a) == ""


@pytest.mark.criterion("AC-315")
@pytest.mark.parametrize("how", ["git revert", "an old version by hand", "git revert of an engine write", "git rm --cached and an ignore line", "a new version staged and never written"])
def test_a_deliberate_revert_is_never_named(repo, how):
    c = start(repo)
    for text in ("1\n", "2\n"):
        (repo / "a.py").write_text(text, encoding="utf-8")
        git(repo, "add", "a.py")
        git(repo, "commit", "-q", "-m", text.strip())
    if how == "git revert":
        git(repo, "revert", "--no-edit", "HEAD")
    elif how == "an old version by hand":
        (repo / "a.py").write_text("1\n", encoding="utf-8")
        git(repo, "commit", "-q", "-m", "back", "-o", "a.py")
    elif how == "git revert of an engine write":
        run(repo, "task_new", c, title="Undone on purpose")
        git(repo, "revert", "--no-edit", "HEAD")
    elif how == "a new version staged and never written":  # the tree still holds what it replaced, but nothing was put back
        (repo / "a.py").write_text("3\n", encoding="utf-8")
        git(repo, "add", "a.py")
        (repo / "a.py").write_text("2\n", encoding="utf-8")
        git(repo, "commit", "-q", "-m", "three")
    else:
        git(repo, "rm", "-q", "--cached", "a.py")
        (repo / ".git" / "info").mkdir(exist_ok=True)
        (repo / ".git" / "info" / "exclude").write_text("a.py\n", encoding="utf-8")
        git(repo, "commit", "-q", "-m", "out of git")
    assert _undid(repo, c) == ""
    (repo / "later.txt").write_text("3\n", encoding="utf-8")
    assert _undid(repo, c) == ""


@pytest.mark.criterion("AC-315")
def test_a_banner_a_stale_commit_undid_is_named(mrepo):
    """The orientation note is committed as HEAD's plus the banner, so no commit holds the file the tree has."""
    b = _opened(mrepo)
    _hand_edit(mrepo)
    base = git(mrepo, "rev-parse", "HEAD").strip()
    _banner(mrepo, b)
    stale = _stale(mrepo, base)
    part = _undid(mrepo, b)
    assert f"- {stale} stale put back older versions of HANDOFF.md," in part, part


@pytest.mark.criterion("AC-315")
def test_a_record_a_stale_commit_undid_is_named_though_it_was_edited_since(mrepo):
    c = _opened(mrepo)
    run(mrepo, "task_new", c, title="Mine")
    run(mrepo, "commit", c, message="new")
    base = git(mrepo, "rev-parse", "HEAD").strip()
    run(mrepo, "task_comment", c, id="CE-1", text="first")
    run(mrepo, "commit", c, message="first")
    stale = _stale(mrepo, base)
    run(mrepo, "task_comment", c, id="CE-1", text="second")
    part = _undid(mrepo, c)
    assert f"- {stale} stale put back older versions of tasks/CE-1-mine.md," in part, part


@pytest.mark.criterion("AC-315")
def test_a_file_the_undone_commit_added_or_removed_is_named_below_the_top_of_the_work_tree(tmp_path):
    top = tmp_path / "top"
    root = top / "sub"
    _write_target(root)
    (root / "gone file.py").write_text("r\n", encoding="utf-8")
    _init(top)
    base = git(top, "rev-parse", "HEAD").strip()
    (root / "new.py").write_text("n\n", encoding="utf-8")
    git(root, "rm", "-q", "gone file.py")
    git(root, "add", "new.py")
    git(root, "commit", "-q", "-m", "work")
    stale = _stale(top, base)
    assert C.undone(root, "ops.jsonl") == [(stale, "stale", ["gone file.py", "new.py"])]
    assert "`git diff HEAD -- 'gone file.py' new.py`" in eng(root).undone_lines()[0]


@pytest.mark.criterion("AC-315")
def test_a_file_only_removed_by_the_undone_commit_is_named(repo):
    """Alone, so nothing else in the stale commit makes it certain (CE-384)."""
    (repo / "gone.py").write_text("r\n", encoding="utf-8")
    git(repo, "add", "gone.py")
    git(repo, "commit", "-q", "-m", "a file")
    base = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "rm", "-q", "gone.py")
    git(repo, "commit", "-q", "-m", "work")
    stale = _stale(repo, base)
    assert C.undone(repo, "ops.jsonl") == [(stale, "stale", ["gone.py"])]


@pytest.mark.criterion("AC-315")
def test_a_merge_that_brings_an_older_version_is_never_named(repo):
    """CE-384: whoever merged chose that side; the commit of one parent on it is not on the first-parent line."""
    for text in ("1\n", "2\n"):
        (repo / "a.py").write_text(text, encoding="utf-8")
        git(repo, "add", "a.py")
        git(repo, "commit", "-q", "-m", text.strip())
    git(repo, "checkout", "-q", "-b", "side")
    git(repo, "revert", "--no-edit", "HEAD")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "side")
    (repo / "a.py").write_text("2\n", encoding="utf-8")
    assert C.undone(repo, "ops.jsonl") == []


@pytest.mark.criterion("AC-315")
def test_a_commit_subject_may_hold_a_control_byte(repo):
    """CE-383: a separator byte in a subject made orient fail, or hid the commit below it."""
    c = start(repo)
    for text in ("1\n", "2\n"):
        (repo / "a.py").write_text(text, encoding="utf-8")
        git(repo, "add", "a.py")
        git(repo, "commit", "-q", "-m", text.strip())
    env = {**os.environ, "GIT_INDEX_FILE": str(repo / ".git" / "stale-index")}
    for args in (("read-tree", "HEAD^"), ("commit", "-q", "-F", "-")):
        subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True, input=b"stale\x01one\x1ftwo\n")
    git(repo, "reset", "-q")
    assert C.undone(repo, "ops.jsonl") == [(head(repo), "stale one two", ["a.py"])]
    assert f"- {head(repo)} stale one two put back older versions of a.py," in _undid(repo, c)


@pytest.mark.criterion("AC-315")
def test_a_signed_commit_is_named_where_git_shows_signatures(repo):
    """CE-383: with `log.showSignature` git writes the check's result ahead of the commit's own fields."""
    c = start(repo)
    for text in ("1\n", "2\n"):
        (repo / "a.py").write_text(text, encoding="utf-8")
        git(repo, "add", "a.py")
        git(repo, "commit", "-q", "-m", text.strip())
    _stale(repo, git(repo, "rev-parse", "HEAD^").strip())
    head_part, _, rest = git(repo, "cat-file", "commit", "HEAD").partition("\n\n")
    signed = f"{head_part}\ngpgsig -----BEGIN SSH SIGNATURE-----\n x\n -----END SSH SIGNATURE-----\n\n{rest}"
    made = subprocess.run(["git", "hash-object", "-t", "commit", "-w", "--stdin"], cwd=repo, check=True, capture_output=True, input=signed.encode())
    git(repo, "update-ref", "HEAD", made.stdout.decode().strip())
    for key, value in (("log.showSignature", "true"), ("gpg.format", "ssh")):
        git(repo, "config", key, value)
    assert git(repo, "log", "-1", "--format=%s").strip() != "stale"  # the premise: git does write it
    assert C.undone(repo, "ops.jsonl") == [(head(repo), "stale", ["a.py"])]
    assert f"- {head(repo)} stale put back older versions of a.py," in _undid(repo, c)


@pytest.mark.criterion("AC-315")
def test_our_own_signed_commit_is_known_where_git_shows_signatures(repo, tmp_path_factory):
    """CE-383: the look for our commit after a timeout, and the paths the reply names."""
    sign_commits(repo, tmp_path_factory.mktemp("gpg") / "gpg")
    c, g = start(repo), C._Git(repo)
    (repo / "a.py").write_text("1\n", encoding="utf-8")
    git(repo, "add", "a.py")
    out = eng(repo).store.commit_paths("CE-9: a", ["a.py"], c.session)
    assert (out.sha, out.paths) == (head(repo), ("a.py",)), out
    before, msg = C._rev(g, "HEAD"), tmp_path_factory.mktemp("msg") / "message"
    msg.write_bytes(b"CE-9: mine\n\nSession: 2026-10-22b\n")
    git(repo, "commit", "-q", "--allow-empty", "-F", str(msg))
    assert C._landed(g, before, msg) == C._own_commit(g, before, msg) == head(repo)


@pytest.mark.criterion("AC-316")
def test_a_signed_commit_that_ended_a_revert_names_no_other_author(repo, monkeypatch, tmp_path_factory):
    a, args = _to_conflict(repo, "revert", whole=True)
    sign_commits(repo, tmp_path_factory.mktemp("gpg") / "gpg")
    with monkeypatch.context() as m:
        _around(m, "commit", before=lambda: git(repo, *args, check=False))
        line = _commit(repo, a, "a.py")
    assert "its conflicts are still in c.txt (" in line and "that commit's author" not in line, line


# -- a cherry-pick or revert begun while we commit is refused, or named (CE-372) ----------------

SIDE_AUTHOR = "Someone <someone@example.com>"


def _to_conflict(repo, op: str, whole: bool = False):
    """``_shared`` with nothing staged, and the git command ``op`` that conflicts in ``c.txt``. ``whole``:
    no other session's line is left out, so the commit is a ``git commit --only``."""
    def put(text, *how):
        (repo / "c.txt").write_text(text, encoding="utf-8")
        git(repo, "add", "c.txt")
        git(repo, "commit", "-q", "-m", text.strip(), *how)

    put("1\n")
    if op == "cherry-pick":
        git(repo, "checkout", "-q", "-b", "side")
        put("side\n", "--author", SIDE_AUTHOR)
        git(repo, "checkout", "-q", "main")
        put("2\n")
        args = ["cherry-pick", "side"]
    else:
        put("2\n", "--author", SIDE_AUTHOR)
        second = head(repo)
        put("3\n")
        args = ["revert", "--no-edit", second]
    if whole:
        code = repo / "a.py"
        code.write_text("1\n", encoding="utf-8")
        git(repo, "add", "a.py")
        git(repo, "commit", "-q", "-m", "files")
        a = start(repo)
        code.write_text("2\n", encoding="utf-8")
        return a, args
    a = _shared(repo)
    git(repo, "reset", "-q", "--", "staged.txt")
    return a, args


@pytest.mark.criterion("AC-316")
@pytest.mark.parametrize("op", ["cherry-pick", "revert"])
def test_a_cherry_pick_or_revert_begun_before_our_commit_refuses_it(repo, monkeypatch, op):
    a, args = _to_conflict(repo, op)
    before = head(repo)
    with monkeypatch.context() as m:
        _around(m, "read-tree", after=lambda: git(repo, *args, check=False))
        with pytest.raises(Refusal, match=f"a {op} began while this commit was being made, so nothing was committed"):
            _commit(repo, a, "a.py")
    marker = repo / ".git" / f"{op.upper().replace('-', '_')}_HEAD"
    assert head(repo) == before and marker.exists() and "UU c.txt" in git(repo, "status", "--porcelain")
    git(repo, op, "--abort")
    assert _commit(repo, a, "a.py").startswith(f"committed {head(repo)}:") and head(repo) != before


@pytest.mark.criterion("AC-316")
@pytest.mark.parametrize("paths", [("a.py",), ("a.py", "c.txt")])
@pytest.mark.parametrize("when", ["before git commit", "in a pre-commit hook"])
@pytest.mark.parametrize("op", ["cherry-pick", "revert"])
def test_a_cherry_pick_or_revert_our_commit_ended_is_named(repo, monkeypatch, op, when, paths):
    """Also where the conflict is on a path we commit, which the index reset then clears."""
    a, args = _to_conflict(repo, op)
    before = head(repo)
    with monkeypatch.context() as m:
        if when == "before git commit":
            _around(m, "commit", before=lambda: git(repo, *args, check=False))
        else:
            _hook(repo, f"[ -e .git/once ] && exit 0\ntouch .git/once\n( unset GIT_INDEX_FILE GIT_DIR GIT_PREFIX; git {' '.join(args)} ) >.git/op.log 2>&1\nexit 0")
        line = _commit(repo, a, *paths)
    assert head(repo) != before and line.startswith(f"committed {head(repo)}:") and line.count("WARNING") == 1, line
    assert not (repo / ".git" / f"{op.upper().replace('-', '_')}_HEAD").exists()
    assert "its conflicts are still in c.txt (" in line, line
    theirs = op == "cherry-pick" and when == "before git commit"
    assert (f"this commit carries that commit's author, {SIDE_AUTHOR}" in line) == theirs, line
    assert ("that commit's author" in line) == theirs, line
    (repo / "c.txt").write_text("resolved\n", encoding="utf-8")
    git(repo, "add", "c.txt")
    git(repo, "commit", "-q", "-m", "resolved")
    assert git(repo, "show", "HEAD:c.txt") == "resolved\n" and git(repo, "show", "HEAD:a.py") == "2\n"


@pytest.mark.criterion("AC-316")
@pytest.mark.parametrize("op", ["cherry-pick", "revert"])
def test_a_cherry_pick_or_revert_begun_before_a_whole_commit_refuses_it(repo, monkeypatch, op):
    """CE-383: `git commit --only`, which itself refuses in a cherry-pick and silently ends a revert."""
    a, args = _to_conflict(repo, op, whole=True)
    (repo / "new.py").write_text("n\n", encoding="utf-8")
    before = head(repo)
    with monkeypatch.context() as m:
        _around(m, "status", before=lambda: git(repo, *args, check=False))
        with pytest.raises(Refusal, match=f"a {op} began while this commit was being made, so nothing was committed: when it is done, run it again, or commit by hand"):
            _commit(repo, a, "a.py", "new.py")
    marker = repo / ".git" / f"{op.upper().replace('-', '_')}_HEAD"
    status = git(repo, "status", "--porcelain")
    assert head(repo) == before and marker.exists() and "UU c.txt" in status and "?? new.py" in status, status
    git(repo, op, "--abort")
    assert _commit(repo, a, "a.py", "new.py").startswith(f"committed {head(repo)}:") and head(repo) != before


@pytest.mark.criterion("AC-316")
def test_a_revert_a_whole_commit_ended_is_named(repo, monkeypatch):
    """Begun after the last look: git ends it, so the reply says which files still hold its conflicts."""
    a, args = _to_conflict(repo, "revert", whole=True)
    before = head(repo)
    with monkeypatch.context() as m:
        _around(m, "commit", before=lambda: git(repo, *args, check=False))
        line = _commit(repo, a, "a.py")
    assert head(repo) != before and line.startswith(f"committed {head(repo)}:") and line.count("WARNING") == 1, line
    assert not (repo / ".git" / "REVERT_HEAD").exists() and "its conflicts are still in c.txt (" in line, line


@pytest.mark.criterion("AC-316")
@pytest.mark.parametrize("op", ["cherry-pick", "revert"])
def test_one_begun_after_a_whole_commit_landed_goes_on_and_is_no_warning(repo, monkeypatch, op):
    """Its conflicts are new, but git still knows of it: our commit did not end it (CE-383)."""
    a, args = _to_conflict(repo, op, whole=True)
    with monkeypatch.context() as m:
        _around(m, "commit", after=lambda: git(repo, *args, check=False))
        line = _commit(repo, a, "a.py")
    assert (repo / ".git" / f"{op.upper().replace('-', '_')}_HEAD").exists() and "UU c.txt" in git(repo, "status", "--porcelain")
    assert line.startswith(f"committed {head(repo)}:") and "WARNING" not in line, line


@pytest.mark.criterion("AC-316")
@pytest.mark.parametrize("op", ["cherry-pick", "revert"])
def test_one_begun_after_a_partial_commit_landed_goes_on_and_is_no_warning(repo, monkeypatch, op):
    """As above by the temporary index; git starts one only once the other process resets the stale index."""
    a, args = _to_conflict(repo, op)
    with monkeypatch.context() as m:
        _around(m, "commit", after=lambda: (git(repo, "reset", "-q"), git(repo, *args, check=False)))
        line = _commit(repo, a, "a.py")
    assert (repo / ".git" / f"{op.upper().replace('-', '_')}_HEAD").exists() and "UU c.txt" in git(repo, "status", "--porcelain")
    assert line.startswith(f"committed {head(repo)}:") and "WARNING" not in line, line


@pytest.mark.criterion("AC-316")
@pytest.mark.parametrize("whole", [False, True])
def test_conflicts_that_were_there_before_our_commit_are_no_warning(repo, whole):
    a, _ = _to_conflict(repo, "revert", whole)
    (repo / "c.txt").write_text("stashed\n", encoding="utf-8")
    git(repo, "stash", "push", "-q", "--", "c.txt")
    (repo / "c.txt").write_text("moved\n", encoding="utf-8")
    git(repo, "commit", "-q", "-m", "moved", "-o", "c.txt")
    git(repo, "stash", "pop", "-q", check=False)
    assert "UU c.txt" in git(repo, "status", "--porcelain")
    line = _commit(repo, a, "a.py")
    assert line.startswith(f"committed {head(repo)}:") and "WARNING" not in line, line


@pytest.mark.criterion("AC-317")
def test_a_new_tasks_body_may_cite_the_id_it_gets_after_a_deletion(repo):
    """CE-377: the citation check names the id the store hands out, though a newer record's file is gone."""
    c = start(repo)
    run(repo, "task_new", c, title="One")
    run(repo, "task_new", c, title="Two")
    next((repo / "tasks").glob("CE-2-*.md")).unlink()
    run(repo, "task_new", c, title="Three", body="CE-3 does this.")
    assert list((repo / "tasks").glob("CE-3-*.md"))


# -- a close given the work's paths makes one commit of both (CE-375) --------------------------


def _work(root) -> None:
    """A code file changed and one not yet in git."""
    (root / "a.py").write_text("x = 1\n", encoding="utf-8")
    (root / "test_a.py").write_text("def test_a(): ...\n", encoding="utf-8")


@pytest.mark.criterion("AC-318")
@pytest.mark.parametrize("case", ["alone", "another session's lines left", "from a lane"])
def test_a_close_with_paths_is_one_commit_of_the_work_and_the_close(mrepo, tmp_path, case):
    c = start(mrepo)
    if case == "from a lane":
        c.lane = "CE-1"
    run(mrepo, "task_new", c, title="Build")
    theirs = ""
    if case == "another session's lines left":
        d = start(mrepo)
        run(mrepo, "task_new", d, title="Theirs")
        theirs = "tasks/CE-2-theirs.md"
    run(mrepo, "record_new", c, kind="decision", title="Order", body="CE-1 first.", fields={"actor": "owner", "decision_status": "BUILT"})
    _work(mrepo)
    n = count(mrepo)
    _, line = run(mrepo, "task_close", c, id="CE-1", msg="the parser", paths=["a.py", "test_a.py"])
    assert count(mrepo) == n + 1 and f"; committed {head(mrepo)}" in line, line
    msg = git(mrepo, "log", "-1", "--format=%B")
    assert msg.splitlines()[0] == "CE-1: the parser", msg
    assert trailers(mrepo) == ["Closes: CE-1", f"Session: {c.session}", f"Co-Authored-By: {CLAUDE}"], msg
    files = files_at(mrepo)
    assert {"a.py", "test_a.py", "ops.jsonl", "tasks/CE-1-build.md"} <= set(files) and any("DEC-1" in f for f in files), files
    assert theirs not in files and git(mrepo, "status", "--porcelain", "--", "a.py", "test_a.py", "tasks/CE-1-build.md") == ""
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(mrepo), str(clone))
    assert [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard in ("G-W7", "G-D3")] == []


REFUSED = {
    "an unchanged path": "no path given has a change",
    "an ignored path": "is gitignored",
    "a record lint fails": "lint fails on what this commit carries",
    "a merge in progress": "a merge is in progress",
    "a detached HEAD": "HEAD is detached",
    "a binary git would change": "would change the bytes of binary files",
    "a closed item": "CE-1 is already closed",
    "a path outside the root": "is outside this repo's root",
    "no git work tree": "is not inside a git work tree",
    "no path": "--paths with no path",
}


@pytest.mark.criterion("AC-318")
@pytest.mark.parametrize("case", REFUSED)
def test_a_close_with_paths_refuses_before_it_writes(mrepo, case):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Build")
    _work(mrepo)
    paths = ["a.py"]
    if case == "an unchanged path":
        paths = ["context.toml"]
    elif case == "an ignored path":
        (mrepo / ".git" / "info").mkdir(exist_ok=True)
        (mrepo / ".git" / "info" / "exclude").write_text("a.py\n", encoding="utf-8")
    elif case == "a record lint fails":
        run(mrepo, "task_new", c, title="Other")
        run(mrepo, "commit", c, message="Board")
        f = mrepo / "tasks" / "CE-2-other.md"
        f.write_text(f.read_text(encoding="utf-8").replace("pri: LATER", "pri: SOON"), encoding="utf-8")
        paths = ["a.py", "tasks/CE-2-other.md"]
    elif case == "a merge in progress":
        (mrepo / ".git" / "MERGE_HEAD").write_text(git(mrepo, "rev-parse", "HEAD"), encoding="utf-8")
    elif case == "a detached HEAD":
        git(mrepo, "checkout", "-q", "--detach")
    elif case == "a binary git would change":
        (mrepo / ".gitattributes").write_bytes(b"* text\n")
        (mrepo / "a.bin").write_bytes(b"\x00\x01\r\n\x02")
        paths = ["a.bin"]
    elif case == "a closed item":
        run(mrepo, "task_close", c, id="CE-1", msg="done")
    elif case == "a path outside the root":
        paths = ["../out.py"]
    elif case == "no git work tree":
        shutil.move(mrepo / ".git", mrepo.parent / "git-gone")
    elif case == "no path":
        paths = []
    git_there = (mrepo / ".git").exists()
    before = _state(mrepo) if git_there else _tree(mrepo)
    with pytest.raises(Refusal) as r:
        run(mrepo, "task_close", c, id="CE-1", msg="done", paths=paths)
    assert r.value.message.startswith("CE-1 is not closed: ") and REFUSED[case] in str(r.value), r.value
    assert "nothing was written" in r.value.remedy, r.value
    assert (_state(mrepo) if git_there else _tree(mrepo)) == before


@pytest.mark.criterion("AC-318")
def test_a_close_whose_commit_a_hook_refuses_says_how_to_finish(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Build")
    _work(mrepo)
    _hook(mrepo, "exit 1")
    n = count(mrepo)
    _, line = run(mrepo, "task_close", c, id="CE-1", msg="the parser", paths=["a.py", "test_a.py"])
    assert count(mrepo) == n and "; finish the close, which is written but not committed, with `context-engine commit " in line, line
    assert "by hand" not in line and line.count("`context-engine commit ") == 1, line  # one remedy (CE-385)
    said = shlex.split(line.split("`context-engine commit ", 1)[1].split("`", 1)[0])
    at = said.index("-m")
    (mrepo / ".git" / "hooks" / "pre-commit").unlink()
    run(mrepo, "commit", c, paths=said[:at], message="\n\n".join(said[at + 1::2]))
    assert count(mrepo) == n + 1 and git(mrepo, "log", "-1", "--format=%s").strip() == "CE-1: the parser"
    assert trailers(mrepo)[:2] == ["Closes: CE-1", f"Session: {c.session}"]
    assert {"a.py", "test_a.py", "tasks/CE-1-build.md"} <= set(files_at(mrepo))
    assert git(mrepo, "status", "--porcelain", "--", "a.py", "test_a.py", "tasks") == ""


@pytest.mark.criterion("AC-318")
@pytest.mark.parametrize("partial", [False, True])
def test_a_close_a_revert_stops_is_not_told_to_run_again(mrepo, monkeypatch, partial):
    """A close already written cannot be run again, so the command that commits it takes that remedy's place (CE-385)."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Build")
    if partial:
        run(mrepo, "task_new", start(mrepo), title="Theirs")
    _work(mrepo)
    marker = mrepo / ".git" / "REVERT_HEAD"
    with monkeypatch.context() as m:
        _around(m, "read-tree" if partial else "add", after=lambda: (mrepo / "ops.jsonl").read_text(encoding="utf-8").count('"close"') and marker.write_text(git(mrepo, "rev-parse", "HEAD"), encoding="utf-8"))
        _, line = run(mrepo, "task_close", c, id="CE-1", msg="done", paths=["a.py", "test_a.py"])
    assert "a revert began while this commit was being made, so nothing was committed: when it is done, finish the close, which is written but not committed, with `context-engine commit " in line, line
    assert "run it again" not in line and "by hand" not in line, line


@pytest.mark.criterion("AC-318")
@pytest.mark.parametrize("how", ["a note with no remedy", "an exception"])
def test_a_close_whose_commit_fails_in_any_other_way_says_how_to_finish(mrepo, monkeypatch, how):
    """CE-385: once, whichever way the commit after the close fails."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Build")
    _work(mrepo)
    real = C.commit

    def commit(*args, **kw):
        if not kw.get("finish"):  # the check before the close is written
            return real(*args, **kw)
        if how == "an exception":
            raise OSError("disk full")
        return C.Outcome(note="a.py is gitignored")

    with monkeypatch.context() as m:
        m.setattr(C, "commit", commit)
        _, line = run(mrepo, "task_close", c, id="CE-1", msg="done", paths=["a.py", "test_a.py"])
    note = "the commit raised OSError: disk full" if how == "an exception" else "a.py is gitignored"
    assert f"not committed: {note}; finish the close, which is written but not committed, with `context-engine commit " in line, line
    assert line.count("finish the close") == 1 and "by hand" not in line, line


@pytest.mark.criterion("AC-318")
@pytest.mark.parametrize("which", ["the item", "the register"])
def test_a_close_with_paths_checks_the_files_the_close_itself_writes(mrepo, which):
    """CE-384: a staged mode git would drop refuses the commit, so it must refuse before the close is written."""
    c = _crit_repo(mrepo)
    run(mrepo, "task_new", c, title="Build")
    run(mrepo, "commit", c, message="Board")
    git(mrepo, "config", "core.filemode", "false")
    rel = "tasks/CE-1-build.md" if which == "the item" else "register.md"
    git(mrepo, "update-index", "--chmod=+x", rel)
    _work(mrepo)
    before = _state(mrepo)
    with pytest.raises(Refusal, match=f"CE-1 is not closed: the commit would be refused: .*{re.escape(rel)}"):
        run(mrepo, "task_close", c, id="CE-1", msg="done", paths=["a.py"], residual=["r | rung: collective | why: w | control: c | affects: a"])
    assert _state(mrepo) == before


@pytest.mark.criterion("AC-318")
@pytest.mark.parametrize("policy", ["off", "every-write"])
def test_a_close_with_paths_commits_under_every_policy(mrepo, policy):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Build")
    run(mrepo, "commit", c, message="Board")
    f = mrepo / "context.toml"
    f.write_text(f.read_text(encoding="utf-8").replace("[engine]\n", f'[engine]\ncommit = "{policy}"\n', 1), encoding="utf-8")
    git(mrepo, "commit", "-q", "-m", "policy", "context.toml")
    _work(mrepo)
    n = count(mrepo)
    _, line = run(mrepo, "task_close", c, id="CE-1", msg="done", paths=["a.py"])
    assert count(mrepo) == n + 1 and {"a.py", "tasks/CE-1-build.md"} <= set(files_at(mrepo)), line


@pytest.mark.parametrize("front", ["cli", "mcp"])
def test_the_cli_and_mcp_both_give_a_close_its_paths(mrepo, monkeypatch, capsys, front):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Build")
    _work(mrepo)
    if front == "cli":
        monkeypatch.setenv("CE_ACTOR", ACTOR)
        monkeypatch.setenv("CE_SESSION", c.session)
        assert cli.main(["--root", str(mrepo), "task", "close", "CE-1", "-m", "done", "--paths", "a.py", "test_a.py"]) == 0, capsys.readouterr()
    else:
        state = ops.Caller(actor=ACTOR, session=c.session)
        mcp.make_tool(ops.OPS["task_close"], mrepo, state)(id="CE-1", msg="done", paths=["a.py", "test_a.py"])
    assert git(mrepo, "log", "-1", "--format=%s").strip() == "CE-1: done" and {"a.py", "test_a.py"} <= set(files_at(mrepo))


@pytest.mark.criterion("AC-318")
def test_a_close_with_paths_refused_after_its_write_commits_the_write_alone(mrepo, monkeypatch):
    """The paths and `Closes:` join only a close that was written whole."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Half")
    _work(mrepo)
    real = Engine._board_set

    def writes_then_refuses(self, *a, **kw):
        real(self, *a, **kw)
        raise Refusal("after the write", "retry")

    monkeypatch.setattr(Engine, "_board_set", writes_then_refuses)
    with pytest.raises(Refusal, match="what it wrote before the refusal was committed"):
        run(mrepo, "task_close", c, id="CE-1", msg="done", paths=["a.py"])
    assert "a.py" not in files_at(mrepo) and not [t for t in trailers(mrepo) if t.startswith("Closes:")]
