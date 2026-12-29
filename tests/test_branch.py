"""What orient and `session tasks` say of local branches (CE-400, AC-341, DEC-518): local git repos only."""

import dataclasses
import itertools
import re
import subprocess

import pytest

from context_engine import ledger as L
from context_engine.working import _branch_id, _branch_name

from test_working import ACTOR, eng, kw, started  # noqa: F401  (eng is a fixture)

PREFIXES = ["CE", "ASK"]
LONG = "Suggest a branch named after the task at session start"


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True, encoding="utf-8").stdout


def init(eng):
    """A repo on `main` with one commit; the fixture's records stay untracked, so no switch touches them."""
    git(eng.root, "init", "-q")
    git(eng.root, "symbolic-ref", "HEAD", "refs/heads/main")
    for key, value in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
        git(eng.root, "config", key, value)
    commit(eng)


MESSAGES = itertools.count()


def commit(eng):
    git(eng.root, "commit", "-q", "--allow-empty", "-m", f"c{next(MESSAGES)}")  # never the same commit twice in one second


def switch(eng, name):
    git(eng.root, "switch", "-q", name)


def branch(eng, *names):
    for name in names:
        git(eng.root, "branch", name)


def task(eng, key, title="A task", pri="LATER", closed=False):
    return eng.new("task", title, pri=pri, extra={"state": "closed"} if closed else None, **kw(key)).id


def name_tasks(eng, key, *ids):
    return eng.session_tasks(list(ids), session=key, actor=ACTOR)


@pytest.fixture
def three(eng):  # noqa: F811
    """A repo on `main`, a session, and three tasks: one closed, two open."""
    eng.w = dataclasses.replace(eng.w, orient_max_bytes=20000)  # the part is shown whole, whatever else the fixture owes
    key = started(eng)
    done = task(eng, key, "Old thing", closed=True)
    first = task(eng, key, LONG)
    second = task(eng, key, "Another thing")
    init(eng)
    return eng, key, done.lower(), first, second


SWITCH = "start new work on its own branch, `git switch --no-track -c "


@pytest.mark.parametrize(
    "name, rid",
    [("ce-1-a", "CE-1"), ("CE-1", "CE-1"), ("me/x/ce-1_x", "CE-1"), ("ask-2-x", "ASK-2"), ("ce-3.v2", "CE-3"),
     ("ce-12b", None), ("x-ce-1", None), ("claude/ce-1-a", None), ("ci/ce-1", None), ("ce-1;x", None),
     ("ce-1-$(x)", None), ("a`b/ce-1", None), ("-x/ce-1", None), ("develop", None), ("release-0.6", None)],
)
def test_only_a_plain_name_leading_with_a_board_id_has_an_id(name, rid):
    assert _branch_id(name, PREFIXES) == rid


def test_the_suggested_name_is_cut_at_a_word_and_holds_only_safe_characters():
    assert _branch_name("CE-400", LONG) == "ce-400-suggest-a-branch-named-after-the"
    assert _branch_name("CE-4", "修复 — ждать") == "ce-4"
    assert _branch_name("CE-4", "x; rm -rf ~ `y` $(z) & 'q' | \"r\" > s") == "ce-4-x-rm-rf-y-z-q-r-s"


@pytest.mark.criterion("AC-341")
def test_a_closed_tasks_branch_is_called_out_with_the_command(three):
    eng, key, done, first, second = three
    branch(eng, f"{done}-a", f"{first.lower()}-b")
    switch(eng, f"{done}-a")
    name_tasks(eng, key, first)
    assert eng.branch_lines(key, current_only=True) == [
        f"- `{done}-a` names {done.upper()}, which is closed: {SWITCH}{_branch_name(first, LONG)} main`"]
    switch(eng, f"{first.lower()}-b")
    assert eng.branch_lines(key, current_only=True) == []


@pytest.mark.criterion("AC-341")
def test_the_suggestion_without_a_named_task_is_the_now_task_else_a_placeholder(three):
    eng, key, done, first, second = three
    branch(eng, f"{done}-a")
    switch(eng, f"{done}-a")
    assert eng.branch_lines(None, current_only=True)[0].endswith(f"{SWITCH}<task-id>-<short-name> main`")
    now = task(eng, key, "Top of the board", pri="NOW")
    assert eng.branch_lines(None, current_only=True)[0].endswith(f"{SWITCH}{now.lower()}-top-of-the-board main`")


@pytest.mark.criterion("AC-341")
def test_a_name_already_taken_is_switched_to(three):
    eng, key, done, first, second = three
    taken = _branch_name(first, LONG).upper()
    branch(eng, f"{done}-a", taken)
    switch(eng, f"{done}-a")
    name_tasks(eng, key, first)
    assert eng.branch_lines(key, current_only=True)[0].endswith(f"start new work on its own branch, `git switch {taken}`")


@pytest.mark.criterion("AC-341")
def test_a_taken_name_another_worktree_has_gives_no_command(three, tmp_path_factory):
    eng, key, done, first, second = three
    taken = _branch_name(first, LONG)
    branch(eng, f"{done}-a", taken)
    switch(eng, f"{done}-a")
    git(eng.root, "worktree", "add", "-q", str(tmp_path_factory.mktemp("wt") / "w"), taken)
    name_tasks(eng, key, first)
    assert eng.branch_lines(key, current_only=True) == [
        f"- `{done}-a` names {done.upper()}, which is closed: start new work on its own branch, "
        f"`{taken}`, which another worktree has checked out: work there (`git worktree list`)"]


def run_printed(eng, line):
    """Run the printed `git switch` as an agent would, split into words, with no shell."""
    git(eng.root, *re.search(r"`git (switch [^`]+)`", line)[1].split())


def moved_ledger(eng):
    """The records committed, then a session's entry recorded on `main` after every branch was cut."""
    text = (eng.root / "ledger.md").read_text(encoding="utf-8")
    assert "\n## " in text
    git(eng.root, "switch", "-q", "main")
    (eng.root / "ledger.md").write_text(text.replace("\n## ", "\n## 2026-10-08z · kind: open\n\n- **opened:** on main\n\n---\n\n## ", 1), encoding="utf-8")
    git(eng.root, "commit", "-q", "-a", "-m", "a session on main")


@pytest.fixture
def tracked(three):
    """`three` with its records committed, on a branch of the closed task and one of an open task."""
    eng, key, done, first, second = three
    (eng.root / ".gitattributes").write_text(f"* -text\n{eng.store.config.oplog} merge=union\n", encoding="utf-8")
    git(eng.root, "add", "-A")
    git(eng.root, "commit", "-q", "-m", "records")
    return three


@pytest.mark.criterion("AC-341")
@pytest.mark.parametrize("on", ["closed", "behind", "taken"])
def test_the_printed_command_runs_with_the_ledger_uncommitted_and_moved_on_main(tracked, on):
    eng, key, done, first, second = tracked
    old = f"{first.lower()}-x" if on == "behind" else f"{done}-a"
    new = f"{old}-2" if on == "behind" else _branch_name(first, LONG)
    branch(eng, old)
    moved_ledger(eng)
    if on == "taken":
        branch(eng, new)
    switch(eng, old)
    assert "--merge" not in eng.branch_lines(None, current_only=True)[0]  # a clean tree needs none
    line = name_tasks(eng, key, first).split("\n")[1]
    assert line.endswith("where it marks a conflict, keep both sides, then `git add` the file)")
    assert f"`git switch --merge {'' if on == 'taken' else '--no-track -c '}{new}" in line
    run_printed(eng, line)
    assert git(eng.root, "branch", "--show-current").strip() == new
    assert git(eng.root, "rev-parse", "HEAD") == git(eng.root, "rev-parse", "main")
    ledger = (eng.root / "ledger.md").read_text(encoding="utf-8")
    assert f"- **tasks:** {first}" in ledger and "on main" in ledger  # both sides are there


@pytest.mark.criterion("AC-341")
def test_an_uncommitted_file_the_main_branch_has_alike_needs_no_merge(tracked):
    eng, key, done, first, second = tracked
    branch(eng, f"{done}-a")
    commit(eng)  # `main` moves, and no file with it
    switch(eng, f"{done}-a")
    line = name_tasks(eng, key, first).split("\n")[1]
    assert line.endswith(f"{SWITCH}{_branch_name(first, LONG)} main`")
    run_printed(eng, line)


@pytest.mark.criterion("AC-341")
def test_a_name_git_would_refuse_or_misread_is_not_printed(three):
    eng, key, done, first, second = three
    name = _branch_name(first, LONG)
    branch(eng, f"{done}-a", f"{name}/x", f"{name}-2")  # a folder has the name, a branch the next one
    git(eng.root, "tag", "main")
    commit(eng)
    switch(eng, f"{done}-a")
    line = name_tasks(eng, key, first).split("\n")[1]
    assert line.endswith(f"{SWITCH}{name}-3 heads/main`")
    run_printed(eng, line)
    assert git(eng.root, "rev-parse", "HEAD") == git(eng.root, "rev-parse", "refs/heads/main")


@pytest.mark.criterion("AC-341")
def test_the_first_open_named_task_is_the_one_suggested(three):
    eng, key, done, first, second = three
    branch(eng, f"{done}-a")
    switch(eng, f"{done}-a")
    assert name_tasks(eng, key, second, first).endswith(f"{SWITCH}{_branch_name(second, 'Another thing')} main`")


@pytest.mark.criterion("AC-341")
def test_a_closed_named_task_does_not_count_as_open(three):
    eng, key, done, first, second = three
    other = task(eng, key, "Also old", closed=True)
    branch(eng, f"{done}-a", f"{second.lower()}-x")
    switch(eng, f"{done}-a")
    reply = name_tasks(eng, key, done.upper(), other)
    assert "do the clean close now (close eagerly); after it:\n- `" in reply  # the close first, then the next branch
    assert eng.branch_lines(key, current_only=True) == [
        f"- `{done}-a` names {done.upper()}, which is closed: {SWITCH}<task-id>-<short-name> main`"]
    switch(eng, f"{second.lower()}-x")
    assert eng.branch_lines(key, current_only=True) == []  # no open named task to be "not one of"
    switch(eng, f"{done}-a")
    name_tasks(eng, key, first)
    assert eng.branch_lines(key, current_only=True) == []  # the batch is still open
    fresh = started(eng)
    name_tasks(eng, fresh, other, first)
    assert eng.branch_lines(fresh, current_only=True)[0].endswith(f"{SWITCH}{_branch_name(first, LONG)} main`")


@pytest.mark.criterion("AC-341")
def test_an_id_with_no_record_says_nothing(three):
    eng, key, done, first, second = three
    branch(eng, "ce-999-x")
    switch(eng, "ce-999-x")
    name_tasks(eng, key, first)
    assert eng.branch_lines(key, current_only=True) == []  # not "not a task of this session"
    switch(eng, "main")
    commit(eng)
    switch(eng, "ce-999-x")
    assert eng.branch_lines(None, current_only=True) == []  # behind, and no line to merge


@pytest.mark.criterion("AC-341")
def test_only_a_task_is_suggested_from_now(three):
    eng, key, done, first, second = three
    eng.new("question", "Which way", pri="NOW", **kw(key))
    branch(eng, f"{done}-a")
    switch(eng, f"{done}-a")
    assert eng.branch_lines(None, current_only=True)[0].endswith(f"{SWITCH}<task-id>-<short-name> main`")


@pytest.mark.criterion("AC-341")
@pytest.mark.parametrize("ref, base", [("refs/heads/master", "master"), ("refs/remotes/origin/master", "origin/master")])
def test_master_is_a_main_branch(three, ref, base):
    eng, key, done, first, second = three
    name = f"{first.lower()}-x"
    branch(eng, name)
    commit(eng)  # `main` moves past the branch
    git(eng.root, "update-ref", ref, "HEAD")
    switch(eng, name)
    if ref == "refs/heads/master":
        git(eng.root, "branch", "-q", "-D", "main")
    else:
        git(eng.root, "update-ref", "refs/heads/main", "HEAD")  # `origin/master` is read before `main`
    assert eng.branch_lines(key) == [f"- `{name}` holds nothing {base} lacks and is behind it: `git merge --ff-only {base}` before new work"]


@pytest.mark.criterion("AC-341")
def test_a_branch_serving_a_batch_is_quiet_while_another_named_task_is_open(three):
    eng, key, done, first, second = three
    branch(eng, f"{done}-a")
    switch(eng, f"{done}-a")
    name_tasks(eng, key, done.upper(), first)
    assert eng.branch_lines(key, current_only=True) == []


@pytest.mark.criterion("AC-341")
def test_another_tasks_branch_is_called_out_to_the_session_that_named_one(three):
    eng, key, done, first, second = three
    other = f"{second.lower()}-x"
    branch(eng, other)
    switch(eng, other)
    task(eng, key, "Elsewhere on the board", pri="NOW")
    assert "## Branch" not in eng.orient()
    assert "## Branch" not in eng.orient(key)
    line = f"- `{other}` names {second}, not a task of this session: {SWITCH}{_branch_name(first, LONG)} main`"
    assert name_tasks(eng, key, first).split("\n")[1:] == [line]
    assert f"## Branch\n{line}\n" in eng.orient(key)
    assert "## Branch" not in eng.orient()
    assert "not a task of this session" not in name_tasks(eng, key, second)


@pytest.mark.criterion("AC-341")
def test_behind_the_main_branch_with_nothing_of_its_own(three):
    eng, key, done, first, second = three
    name = f"{first.lower()}-x"
    branch(eng, name)
    switch(eng, name)
    assert eng.branch_lines(key) == []  # at main's tip
    switch(eng, "main")
    commit(eng)
    switch(eng, name)
    assert eng.branch_lines(key) == [f"- `{name}` holds nothing main lacks and is behind it: `git merge --ff-only main` before new work"]
    commit(eng)  # a commit of its own
    assert eng.branch_lines(key) == []


@pytest.mark.criterion("AC-341")
def test_only_merged_branches_of_closed_tasks_no_worktree_has_are_listed(eng, tmp_path_factory):  # noqa: F811
    key = started(eng)
    done = [task(eng, key, f"Old {i}", closed=True).lower() for i in range(9)]
    live = task(eng, key, "Live").lower()
    init(eng)
    unmerged, current, held = f"{done[6]}-unmerged", f"{done[7]}-current", f"{done[8]}-held"
    branch(eng, current, held, f"{live}-open", "develop", f"claude/{done[0]}-h", f"{done[0]};x", "ce-999-unknown")
    git(eng.root, "switch", "-q", "-c", unmerged)
    commit(eng)
    switch(eng, current)
    git(eng.root, "worktree", "add", "-q", str(tmp_path_factory.mktemp("wt") / "w"), held)
    assert eng.branch_lines(key)[1:] == []  # nothing is deletable yet: the one line is the current branch's
    branch(eng, *[f"{rid}-a" for rid in done[:3]])
    assert eng.branch_lines(key)[1:] == [f"- merged, their tasks closed: `git branch -d {done[0]}-a {done[1]}-a {done[2]}-a`"]
    branch(eng, *[f"{rid}-a" for rid in done[3:5]])
    assert eng.branch_lines(key)[1:] == [f"- merged, their tasks closed: `git branch -d {done[0]}-a {done[1]}-a {done[2]}-a` (+2 more)"]
    assert len(eng.branch_lines(key, current_only=True)) == 1


@pytest.mark.criterion("AC-341")
def test_quiet_without_git_or_commits_on_main_and_on_an_assigned_name(eng):  # noqa: F811
    key = started(eng)
    done = task(eng, key, "Old", closed=True).lower()
    assert eng.branch_lines(key) == []  # no git
    git(eng.root, "init", "-q")
    git(eng.root, "symbolic-ref", "HEAD", f"refs/heads/{done}-a")
    assert eng.branch_lines(key) == []  # no commits
    for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
        git(eng.root, "config", k, v)
    commit(eng)
    assert eng.branch_lines(key) == []  # no main branch to compare with
    branch(eng, "main", f"claude/{done}-x", f"ci/{done}")
    for name in ("main", f"claude/{done}-x", f"ci/{done}"):
        switch(eng, name)
        assert eng.branch_lines(key, current_only=True) == [], name


@pytest.mark.criterion("AC-341")
def test_a_detached_head_names_no_current_branch(three):
    eng, key, done, first, second = three
    branch(eng, f"{done}-a")
    switch(eng, f"{done}-a")
    git(eng.root, "switch", "-q", "--detach")
    assert eng.branch_lines(key, current_only=True) == []
    assert eng.branch_lines(key) == [f"- merged, their tasks closed: `git branch -d {done}-a`"]


@pytest.mark.criterion("AC-341")
def test_the_remote_main_branch_is_used_before_the_local_one(three):
    eng, key, done, first, second = three
    name = f"{first.lower()}-x"
    branch(eng, name)
    switch(eng, name)
    commit(eng)
    git(eng.root, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(eng.root, "reset", "-q", "--hard", "main")  # local `main` stays behind `origin/main`
    assert eng.branch_lines(key) == [f"- `{name}` holds nothing origin/main lacks and is behind it: `git merge --ff-only origin/main` before new work"]
    git(eng.root, "update-ref", "refs/remotes/origin/trunk", "refs/remotes/origin/main")
    git(eng.root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    assert "git merge --ff-only origin/trunk`" in eng.branch_lines(key)[0]


@pytest.mark.criterion("AC-341")
def test_a_main_branch_name_unsafe_in_a_command_is_never_printed(three):
    eng, key, done, first, second = three
    branch(eng, f"{done}-a")
    switch(eng, f"{done}-a")
    git(eng.root, "update-ref", "refs/remotes/origin/a;b", "HEAD")
    git(eng.root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/a;b")
    assert eng.branch_lines(key) == []


@pytest.mark.criterion("AC-341")
def test_it_changes_nothing_and_a_failing_git_gives_no_part(three, monkeypatch):
    eng, key, done, first, second = three
    branch(eng, f"{done}-a", f"{done}-b")
    switch(eng, f"{done}-a")

    def state():
        return git(eng.root, "for-each-ref"), git(eng.root, "symbolic-ref", "HEAD"), git(eng.root, "status", "--porcelain", "-uall")

    name_tasks(eng, key, first)
    before = state()
    assert len(eng.branch_lines(key)) == 2
    assert "## Branch" in eng.orient(key)
    assert state() == before

    real = L._git

    def boom(root, *args):
        if args[0] == "for-each-ref":
            raise RuntimeError("git broke")
        return real(root, *args)

    monkeypatch.setattr(L, "_git", boom)
    assert "## Branch" not in eng.orient(key)
    assert "\n" not in name_tasks(eng, key, first)
