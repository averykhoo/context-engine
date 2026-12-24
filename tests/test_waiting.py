"""Owner words and decisions wait for a commit instead of making one each (CE-363, FRAMEWORK §5.5
rule 4): the session's next commit takes them, and so do the plugin's hook at the end of a turn,
any engine write once the oldest has waited `store.WAIT_MAX`, and the next `session start`. Until
then they are never silent, and never go in under another session's name."""

import copy
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from context_engine import cli, ops
from context_engine import commit as C
from context_engine import lock as LOCK
from context_engine import store as ST
from context_engine.errors import Refusal
from context_engine.lock import FileLock
from context_engine.store import Store
from context_engine.working import Engine

from conftest import ASK_BODY, _toml
from test_commit import MILESTONE_CONFIG, _init, _write_target, count, files_at, git, head, mrepo, run, start, trailers  # noqa: F401
from test_working import ACTOR, TODAY

OWNER = {"actor": "owner", "decision_status": "BUILT"}


def words(root, c, title: str) -> str:
    return run(root, "record_new", c, kind="decision", title=title, body=f"Owner words: {title}.", fields=OWNER)[1]


def flush(root) -> str:
    """The end of a turn, as the plugin's hook runs it; what it says."""
    s = Store(root)
    s.flush_waiting()
    return s.flushed


def waiting(root) -> list[str]:
    return [o["id"] for o in C.waiting(root, "ops.jsonl")]


def added(root, rev="HEAD") -> list[dict]:
    """The op lines a commit added."""
    diff = git(root, "show", "--format=", "--unified=0", rev, "--", "ops.jsonl")
    return [json.loads(ln[1:]) for ln in diff.splitlines() if ln.startswith("+{")]


def lint_at(root, tmp_path, rev: str) -> list[str]:
    """Lint of a clean checkout of ``rev``."""
    clone = tmp_path / f"clone-{rev}"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(root), str(clone))
    git(clone, "checkout", "-q", rev)
    return [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard in ("G-W7", "G-D3", "G-D10")]


# -- the session's own next commit takes them -------------------------------------------------


def test_the_next_commit_of_a_path_takes_the_words_and_no_board_line(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Board")
    n = count(mrepo)
    for t in ("One", "Two", "Three"):
        assert words(mrepo, c, t).endswith(C.WAITS)
    assert count(mrepo) == n and waiting(mrepo) == ["DEC-1", "DEC-2", "DEC-3"]
    (mrepo / "a.py").write_text("x = 1\n", encoding="utf-8")
    run(mrepo, "commit", c, paths=["a.py"], message="CE-1: the code")
    assert count(mrepo) == n + 1 and waiting(mrepo) == []
    assert [f"{o['op']} {o['id']}" for o in added(mrepo)] == ["new DEC-1", "new DEC-2", "new DEC-3"]
    assert sorted(f.split("-")[0] for f in files_at(mrepo) if "/" in f) == ["decisions/DEC"] * 3
    assert "?? tasks/" in git(mrepo, "status", "--porcelain")


def test_a_task_close_takes_the_words_in_its_one_commit(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    words(mrepo, c, "One")
    n = count(mrepo)
    run(mrepo, "task_close", c, id="CE-1", msg="done", residual=["none"])
    assert count(mrepo) == n + 1 and "Closes: CE-1" in trailers(mrepo) and "new DEC-1" in [f"{o['op']} {o['id']}" for o in added(mrepo)]
    assert waiting(mrepo) == []


@pytest.mark.parametrize("end", ["close", "pause"])
def test_a_close_and_a_pause_leave_nothing_waiting(mrepo, end):
    c = start(mrepo)
    words(mrepo, c, "One")
    words(mrepo, ops.Caller(c.session, ACTOR, "CE-9"), "A lane's")
    assert len(waiting(mrepo)) == 2
    if end == "close":
        run(mrepo, "session_close", c, rows="none", summary=["ok"], guards="gate 3 passed", read="board")
    else:
        run(mrepo, "pause_open", c, in_flight="half", resume="finish")
    assert waiting(mrepo) == [] and git(mrepo, "status", "--porcelain").strip() == ""


def test_the_cli_alone_leaves_a_clean_tree_with_one_commit(mrepo, capsys):
    """No plugin and no hook: the reply names the commit that ends the wait, and that commit works."""
    base = ["--root", str(mrepo), "--actor", ACTOR]
    assert cli.main([*base, "session", "start"]) == 0
    key = capsys.readouterr().out.split()[1]
    base += ["--session", key]
    (mrepo / "w.md").write_text("the owner's words\n", encoding="utf-8")
    git(mrepo, "add", "w.md")
    git(mrepo, "commit", "-q", "-m", "the words file")
    n = count(mrepo)
    for t in ("One", "Two"):
        assert cli.main([*base, "record", "new", "decision", t, "--file", str(mrepo / "w.md"), "--set", "actor=owner", "--set", "decision_status=BUILT"]) == 0
        assert '`context-engine commit -m "<what>"`' in capsys.readouterr().out
    assert count(mrepo) == n
    assert cli.main([*base, "commit", "-m", "Owner words"]) == 0
    assert count(mrepo) == n + 1 and git(mrepo, "status", "--porcelain").strip() == "" and waiting(mrepo) == []


def test_every_line_of_a_call_waits_and_goes_in_together(mrepo):
    c = start(mrepo)
    run(mrepo, "ask_new", c, title="Push?", answered="yes, this once", grant=True)
    run(mrepo, "ask_new", c, title="Which way?", body=ASK_BODY)
    run(mrepo, "ask_answer", c, id="ASK-2", words="this way", title="This way")
    n = count(mrepo)
    flush(mrepo)
    assert count(mrepo) == n + 1 and waiting(mrepo) == []
    got = [f"{o['op']} {o['id']}" for o in added(mrepo)]
    assert f"ask.answer {c.session}" in got and {"new ASK-1", "ask.answer ASK-1", "new DEC-1", "ask.answer ASK-2"} <= set(got), got
    assert "ledger.md" in files_at(mrepo)  # the stub's `granted:` line


# -- the flush: each session's under its own key ------------------------------------------------


def test_a_flush_commits_each_session_and_lane_apart_under_its_own_key(mrepo, tmp_path):
    a, b = start(mrepo), start(mrepo)
    b.actor = "claude-code/claude-opus-5-5"
    lane = ops.Caller(a.session, "claude-code/claude-sonnet-5-5", "CE-9")
    run(mrepo, "commit", a, message="the stubs")
    run(mrepo, "task_new", a, title="A board edit")
    for who, t in ((a, "One"), (b, "Two"), (lane, "Three"), (a, "Four")):
        words(mrepo, who, t)
    n = count(mrepo)
    said = flush(mrepo)
    assert count(mrepo) == n + 3 and waiting(mrepo) == [], said
    seen = []
    for back in (2, 1, 0):
        rev = f"HEAD~{back}"
        lines = added(mrepo, rev)
        assert {(o["session"], o.get("lane")) for o in lines} == {(lines[0]["session"], lines[0].get("lane"))}
        assert f"Session: {lines[0]['session']}" in trailers(mrepo, rev)
        seen.append(([o["id"] for o in lines], [t for t in trailers(mrepo, rev) if t.startswith("Co-")][0].split(" <")[0]))
        assert lint_at(mrepo, tmp_path, git(mrepo, "rev-parse", rev).strip()) == []
    assert seen == [(["DEC-1", "DEC-4"], "Co-Authored-By: Claude"), (["DEC-2"], "Co-Authored-By: Claude Opus 5.5"), (["DEC-3"], "Co-Authored-By: Claude Sonnet 5.5")]
    assert f"committed owner words {a.session} left uncommitted: DEC-1, DEC-4 (" in said and f"{a.session} lane CE-9" in said, said
    assert "?? tasks/" in git(mrepo, "status", "--porcelain"), "a board line does not wait: it stays for the session's own commit"


def test_a_flush_takes_every_line_on_a_file_it_carries(mrepo, tmp_path):
    """A question's board line rides with the owner's words on the same file, or G-W7 is red at HEAD."""
    c = start(mrepo)
    run(mrepo, "ask_new", c, title="Which way?", body=ASK_BODY)
    run(mrepo, "ask_comment", c, id="ASK-1", words="not yet")
    flush(mrepo)
    assert [f"{o['op']} {o['id']}" for o in added(mrepo)] == ["new ASK-1", "ask.comment ASK-1"]
    assert lint_at(mrepo, tmp_path, "HEAD") == []
    for t in ("One", "Two"):
        run(mrepo, "record_new", c, kind="decision", title=t, body="The agent's own call.", fields={"actor": ACTOR})
    flush(mrepo)
    run(mrepo, "task_new", c, title="Board")
    run(mrepo, "decision_set", c, id="DEC-2", fields={"tags": "a"})
    run(mrepo, "decision_accept", c, ids=["DEC-1", "DEC-2"], gap=True)  # one line on both files
    run(mrepo, "record_amend", c, id="DEC-1", text="widened")
    flush(mrepo)
    assert [f"{o['op']} {o['id']}" for o in added(mrepo)] == ["set DEC-2", "accept DEC-1..2", "amend DEC-1"]


def test_a_flush_that_fails_says_so_and_keeps_the_words(mrepo):
    c = start(mrepo)
    words(mrepo, c, "One")
    hook = mrepo / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\necho 'no commits today' >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    n, said = count(mrepo), flush(mrepo)
    assert f"WARNING: owner words of {c.session} are not committed and go on waiting: DEC-1 (" in said and "no commits today" in said, said
    assert count(mrepo) == n and waiting(mrepo) == ["DEC-1"]
    hook.unlink()
    assert "; committed owner words" in flush(mrepo) and waiting(mrepo) == []


def test_a_flush_that_raises_says_so_and_goes_on_to_the_next_session(mrepo, monkeypatch):
    a, b = start(mrepo), start(mrepo)
    words(mrepo, a, "One")
    words(mrepo, b, "Two")
    real = C.commit
    monkeypatch.setattr(C, "commit", lambda root, log, key, **kw: 1 / 0 if key == a.session else real(root, log, key, **kw))
    said = flush(mrepo)
    assert "ZeroDivisionError" in said and waiting(mrepo) == ["DEC-1"], said


def test_a_flush_holds_the_engine_lock_while_it_commits(mrepo, monkeypatch):
    c = start(mrepo)
    words(mrepo, c, "One")
    s = Store(mrepo)
    real, held, lock = C.commit, [], s.root / s.config.lockfile

    def commit(*a, **kw):
        try:
            with FileLock(lock, timeout=0.05):
                held.append(False)
        except Refusal:
            held.append(True)
        return real(*a, **kw)

    monkeypatch.setattr(C, "commit", commit)
    flush(mrepo)
    assert held == [True] and waiting(mrepo) == []


@pytest.mark.parametrize("broken", ["no git", "refused"])
def test_words_git_cannot_answer_for_are_written_and_said_to_wait(mrepo, monkeypatch, broken):
    """A write is never lost to the look at what waits, and where git cannot say, the reply does."""
    c = start(mrepo)
    words(mrepo, c, "One")
    if broken == "no git":
        monkeypatch.setenv("PATH", "")
    else:
        monkeypatch.setenv("GIT_CONFIG_COUNT", "bad")
    line = words(mrepo, c, "Two")
    assert "; not committed: git " in line and "it waits in the working tree" in line and C.WAITS not in line, line
    said = flush(mrepo)
    assert "go on waiting: DEC-2 (" in said and ("git is not installed" in said or "git refuses this repo" in said), said


def test_a_flush_stops_trying_after_three_sessions_fail_and_counts_the_rest(mrepo, monkeypatch):
    who = [start(mrepo) for _ in range(5)]
    for i, c in enumerate(who):
        words(mrepo, c, f"Words {i}")
    tried = []
    monkeypatch.setattr(C, "commit", lambda root, log, key, **kw: tried.append(key) or C.Outcome(note="no"))
    said = flush(mrepo)
    assert tried == [c.session for c in who[:3]] and said.endswith("; those of 2 more sessions or lanes go on waiting"), said


def test_a_waiting_record_deleted_by_hand_is_named_and_neither_deleted_nor_claimed_at_head(mrepo):
    """Its line goes on waiting, the other words go in, and a record HEAD holds is not removed there."""
    c = start(mrepo)
    words(mrepo, c, "One")
    flush(mrepo)
    run(mrepo, "record_amend", c, id="DEC-1", text="wider", speaker="owner")
    words(mrepo, c, "Two")
    gone = next((mrepo / "decisions").glob("DEC-1-*.md"))
    gone.unlink()
    said = flush(mrepo)
    assert f"decisions/{gone.name} is gone (deleted by hand?)" in said and "committed owner words" in said, said
    assert waiting(mrepo) == ["DEC-1"] and [o["id"] for o in added(mrepo)] == ["DEC-2"]
    assert git(mrepo, "ls-tree", "--name-only", "HEAD", f"decisions/{gone.name}").strip()
    n = count(mrepo)
    assert "is gone" in flush(mrepo) and count(mrepo) == n  # alone, it makes no commit
    git(mrepo, "checkout", "--", f"decisions/{gone.name}")
    assert "is gone" not in flush(mrepo)


def test_a_flush_is_signed_by_the_newest_words_actor(mrepo):
    c = start(mrepo)
    words(mrepo, ops.Caller(c.session, "claude-code/claude-opus-5-5"), "One")
    words(mrepo, ops.Caller(c.session, "claude-code/claude-sonnet-5-1"), "Two")
    flush(mrepo)
    assert [t for t in trailers(mrepo) if t.startswith("Co-")] == ["Co-Authored-By: Claude Sonnet 5.1 <noreply@anthropic.com>"]


def test_a_refused_operation_says_what_it_flushed_first(mrepo):
    dead = start(mrepo)
    words(mrepo, dead, "One")
    with pytest.raises(Refusal) as r:
        run(mrepo, "session_start", ops.Caller(actor=ACTOR), follows="2020-01-01a")
    assert waiting(mrepo) == [] and f"(committed owner words {dead.session} left uncommitted: DEC-1 ({head(mrepo)}))" in r.value.remedy, r.value.remedy


# -- a clean checkout of any commit lints ----------------------------------------------------


@pytest.mark.parametrize("how", ["flush", "baton", "task_close", "commit a.py", "commit the item"])
def test_a_commit_takes_the_new_records_its_records_cite_and_no_more(mrepo, tmp_path, how):
    """A decision cites an item filed a moment ago, whose body cites another: without both, G-D3 is red on a clean checkout."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Deepest work")
    run(mrepo, "task_new", c, title="Cited by the words", body="It follows CE-1.\n\n## Log\n\n- CE-3 is only in the log")
    run(mrepo, "task_new", c, title="Nobody cites this")
    run(mrepo, "task_new", c, title="To close now")
    run(mrepo, "task_comment", c, id="CE-3", text="a note")
    text = "CE-2 goes first; `CE-3` is code.\n\n> CE-3 is a quotation"
    if how == "commit the item":
        run(mrepo, "task_new", c, title="The item", body=text)
        run(mrepo, "commit", c, paths=[next((mrepo / "tasks").glob("CE-5-*.md")).relative_to(mrepo).as_posix()], message="CE-5: filed")
    elif how == "baton":
        run(mrepo, "baton_add", c, step="Finish CE-2", why="no time")
    else:
        run(mrepo, "record_new", c, kind="decision", title="Order", body=text, fields=OWNER)
        if how == "flush":
            assert "WARNING" not in flush(mrepo)
        elif how == "task_close":
            run(mrepo, "task_close", c, id="CE-4", msg="done")
        else:
            (mrepo / "a.py").write_text("a = 1\n", encoding="utf-8")
            run(mrepo, "commit", c, paths=["a.py"], message="CE-9: a")
    at = {f.split("-")[1] for f in files_at(mrepo) if f.startswith("tasks/CE-")}
    assert {"1", "2"} <= at and "3" not in at and ("4" in at) is (how == "task_close"), files_at(mrepo)
    assert lint_at(mrepo, tmp_path, "HEAD") == []


def test_a_commit_takes_the_section_its_words_cite(mrepo, tmp_path):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    run(mrepo, "commit", c, message="Board")
    run(mrepo, "task_section", c, id="CE-1", name="Plan", text="Do it.")
    run(mrepo, "record_new", c, kind="decision", title="By the plan", body="As CE-1 § Plan says.", fields=OWNER)
    flush(mrepo)
    assert any("CE-1-" in f for f in files_at(mrepo)) and lint_at(mrepo, tmp_path, "HEAD") == []


@pytest.mark.parametrize("path", ["criteria.md", "a.py"])
def test_a_commit_of_a_criterion_takes_the_item_that_names_it_and_the_source_it_cites(tmp_path, path):
    """A `manual` row needs an open item naming it (G-T8, CE-206) and a source that exists: a clean checkout has both."""
    root = tmp_path / "repo"
    config = copy.deepcopy(MILESTONE_CONFIG)
    config["working"]["criteria"] = "criteria.md"
    _write_target(root, config)
    (root / "criteria.md").write_text("# Criteria\n\n| id | criterion | from | status |\n|---|---|---|---|\n| AC-1 | It runs | DEC-1 | manual |\n", encoding="utf-8")  # manual at HEAD already
    (root / "decisions").mkdir()
    (root / "a.py").write_text("a = 1\n", encoding="utf-8")
    _init(root)
    c, other = start(root), start(root)
    words(root, other, "Another session's source")
    for title, body in (("First this", "text"), ("Automate it", "Automates AC-2, after CE-1."), ("Of AC-1", "It names AC-1."), ("Parser", "Later work mentions AC-3 here.")):
        run(root, "task_new", c, title=title, body=body)
    run(root, "criterion_new", c, text="It holds", source="DEC-1", status="manual")
    run(root, "criterion_new", c, text="It will", source="DEC-1")
    (root / "a.py").write_text("a = 2\n", encoding="utf-8")
    run(root, "commit", c, paths=[path], message="CE-1: the criterion")
    if path == "a.py":  # it does not carry the row, so none of what the row needs
        assert not [f for f in files_at(root) if "/" in f or f == "criteria.md"]
        return
    assert [f.split("-")[1][0] for f in files_at(root) if "/" in f] == ["1", "1", "2"], files_at(root)
    clone = tmp_path / "clone"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(root), str(clone))
    red = [str(f) for f in Engine(clone, today=lambda: TODAY).lint() if f.guard != "G-W5"]  # no NOW item in this board
    assert len(red) == 1 and "AC-1 is manual" in red[0], "only what HEAD already failed"


# -- the session's end and housekeeping around waiting words ---------------------------------


def test_a_foreign_entry_rides_a_later_commit_and_never_a_narrowed_close(mrepo):
    """`hk reconcile` is no milestone (CE-322): a task's close leaves its ledger line, and the next commit of the ledger takes it."""
    start(mrepo)
    git(mrepo, "commit", "-q", "--allow-empty", "-m", "by hand")
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    words(mrepo, c, "One")
    assert "foreign entry for 1 commit" in run(mrepo, "hk_reconcile", c)[1]
    run(mrepo, "task_close", c, id="CE-1", msg="done")
    assert "ledger.md" not in files_at(mrepo) and "hk.reconcile" not in [o["op"] for o in added(mrepo)]
    assert run(mrepo, "hk_reconcile", c)[1] == "no foreign commits to reconcile"
    d = start(mrepo)
    run(mrepo, "session_abandon", d, key=c.session, force=True)
    assert "ledger.md" in files_at(mrepo) and "hk.reconcile" in [o["op"] for o in added(mrepo)]
    assert "Foreign commits" not in Engine(mrepo).orient(d.session)


def test_a_close_refused_for_many_reasons_leaves_the_words_waiting_and_then_takes_them_with_its_sweep(mrepo, tmp_path):
    """CE-358's combined refusal comes before any write; the close that follows carries the words and the
    `.gitkeep` it removed (CE-357), under its own title, and keeps the receipt of that write."""
    d = mrepo / "docs" / "evidence"
    d.mkdir(parents=True)
    (d / ".gitkeep").write_bytes(b"")
    (d / "kept.txt").write_text("x\n", encoding="utf-8")
    git(mrepo, "add", "docs")
    git(mrepo, "commit", "-q", "-m", "evidence")
    c = start(mrepo)
    words(mrepo, c, "One")
    before = (count(mrepo), (mrepo / "ops.jsonl").read_bytes())
    with pytest.raises(Refusal, match="3 things are missing or wrong"):
        run(mrepo, "session_close", c, rows="", summary=["ok"], guards="", read="")
    assert (count(mrepo), (mrepo / "ops.jsonl").read_bytes()) == before and waiting(mrepo) == ["DEC-1"] and (d / ".gitkeep").exists()
    run(mrepo, "session_close", c, rows="none", summary=["all of it"], guards="gate 3 passed", read="board")
    assert count(mrepo) == before[0] + 1 and git(mrepo, "log", "-1", "--format=%s").strip() == f"Close {c.session}: all of it"
    assert {"hk.gitkeep", "new", "session.close"} <= {o["op"] for o in added(mrepo)}
    assert git(mrepo, "status", "--porcelain").strip() == "" and "docs/evidence/.gitkeep" not in git(mrepo, "ls-files")
    assert "housekeeping: hk run close: 1 write, 1 op log line" in (mrepo / "ledger.md").read_text(encoding="utf-8")
    assert lint_at(mrepo, tmp_path, "HEAD") == []


def test_words_that_wait_are_never_listed_as_added_with_no_op_line(mrepo):
    """CE-234's list reads the working op log: a record a person committed ahead of its waiting line has one, and so has one `session start` flushed."""
    a = start(mrepo)
    words(mrepo, a, "Left by a dead session")
    b = start(mrepo)
    assert waiting(mrepo) == []
    words(mrepo, b, "Committed by hand")
    git(mrepo, "add", "decisions")
    git(mrepo, "commit", "-q", "-m", "by hand", "--", "decisions")
    assert waiting(mrepo) == ["DEC-2"]
    c = start(mrepo)
    out = run(mrepo, "hk_run", c, phase="start")[1]
    assert "- unlogged records: 0 operations" in out and "DEC-" not in out, out


# -- what waits is in sight ------------------------------------------------------------------


def test_orient_names_the_words_no_commit_holds_and_nothing_when_none_waits(mrepo, monkeypatch):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Board")
    assert "Owner words not committed" not in Engine(mrepo).orient()
    at = (dt.datetime.now().astimezone() - dt.timedelta(minutes=12)).isoformat(timespec="seconds")
    with monkeypatch.context() as m:
        m.setattr(ST, "_now", lambda: at)
        words(mrepo, c, "One")
    words(mrepo, c, "Two")
    text = Engine(mrepo).orient().split("## Owner words not committed yet\n", 1)[1].split("\n## ", 1)[0]
    assert text.startswith(f"- 2 not committed: DEC-1..2 ({c.session}), the oldest for 12 min; taken by the next commit of that session"), text
    assert "none of these can commit now" not in text
    git(mrepo, "checkout", "-q", "--detach")
    assert "- none of these can commit now: HEAD is detached" in Engine(mrepo).orient()
    git(mrepo, "checkout", "-q", "main")
    flush(mrepo)
    assert "Owner words not committed" not in Engine(mrepo).orient()


@pytest.mark.parametrize("state, why", [("detached", "HEAD is detached"), ("MERGE_HEAD", "a merge is in progress"), ("rebase-merge", "a rebase is in progress")])
def test_a_write_no_commit_can_take_now_says_why(mrepo, state, why):
    c = start(mrepo)
    if state == "detached":
        git(mrepo, "checkout", "-q", "--detach")
    elif state == "MERGE_HEAD":
        (mrepo / ".git" / state).write_text(git(mrepo, "rev-parse", "HEAD"), encoding="utf-8")
    else:
        (mrepo / ".git" / state).mkdir()
    line = words(mrepo, c, "One")
    assert f"; not committed: {why}" in line and "it waits in the working tree" in line and C.WAITS not in line, line


# -- the cap -------------------------------------------------------------------------------------


@pytest.mark.parametrize("minutes, taken", [(29, False), (31, True), (-5, True)])  # a line from the future: a clock that moved
def test_an_engine_write_commits_words_that_waited_too_long(mrepo, monkeypatch, minutes, taken):
    c = start(mrepo)
    n = count(mrepo)
    at = (dt.datetime.now().astimezone() - dt.timedelta(minutes=minutes)).isoformat(timespec="seconds")
    monkeypatch.setattr(ST, "_now", lambda: at)
    lines = [words(mrepo, c, "One"), run(mrepo, "task_new", c, title="Board")[1]]
    assert count(mrepo) == n + taken and waiting(mrepo) == ([] if taken else ["DEC-1"]), lines
    assert ("; committed owner words" in lines[0]) is taken and lines[0].endswith(C.WAITS) is not taken, lines


@pytest.mark.parametrize("how", ["task_new", "task_close", "commit"])
def test_any_sessions_write_commits_another_sessions_old_words(mrepo, monkeypatch, how):
    a, b = start(mrepo), start(mrepo)
    run(mrepo, "task_new", b, title="Work")
    words(mrepo, a, "One")
    log = mrepo / "ops.jsonl"
    old = (dt.datetime.now().astimezone() - dt.timedelta(minutes=31)).isoformat(timespec="seconds")
    log.write_text("".join(json.dumps({**json.loads(ln), "at": old}, ensure_ascii=False) + "\n" if '"waits"' in ln else ln + "\n"
                           for ln in log.read_text(encoding="utf-8").splitlines()), encoding="utf-8")
    kw = {"task_new": {"title": "More"}, "task_close": {"id": "CE-1", "msg": "done"}, "commit": {"message": "mine"}}[how]
    line = run(mrepo, how, b, **kw)[1]
    assert waiting(mrepo) == [] and f"committed owner words {a.session} left uncommitted: DEC-1 ({head(mrepo)})" in line, line
    assert f"Session: {a.session}" in trailers(mrepo) and {o["session"] for o in added(mrepo) if o["id"] == "DEC-1"} == {a.session}


def test_the_cap_goes_by_the_oldest_words_whatever_came_after(mrepo, monkeypatch):
    c = start(mrepo)
    now = dt.datetime.now().astimezone()
    for title, minutes in (("Old", 31), ("New", 0)):
        with monkeypatch.context() as m:
            m.setattr(ST, "_now", lambda minutes=minutes: (now - dt.timedelta(minutes=minutes)).isoformat(timespec="seconds"))
            m.setattr(ST, "WAIT_MAX", 10**9)  # neither write commits as it is made
            words(mrepo, c, title)
    assert waiting(mrepo) == ["DEC-1", "DEC-2"]
    run(mrepo, "task_new", c, title="Board")
    assert waiting(mrepo) == []


def test_an_impatient_waiter_gives_up_though_the_lock_changes_hands(tmp_path, monkeypatch):
    tokens = iter(range(300))  # a patient waiter runs out of them, at about 3 s
    monkeypatch.setattr(LOCK, "_try_lock", lambda fd: False)
    monkeypatch.setattr(LOCK, "_token", lambda fd: next(tokens))
    t = time.monotonic()
    with pytest.raises(LOCK.LockHeld):
        FileLock(tmp_path / "lock", timeout=0.2, patient=False).__enter__()
    assert time.monotonic() - t < 5


# -- session start -------------------------------------------------------------------------------


def test_session_start_commits_what_a_dead_session_left_and_starts_from_it(mrepo):
    dead = start(mrepo)
    words(mrepo, dead, "One")
    c = ops.Caller(actor=ACTOR)
    line = run(mrepo, "session_start", c)[1]
    assert waiting(mrepo) == [] and line.endswith(f"; committed owner words {dead.session} left uncommitted: DEC-1 ({head(mrepo)})"), line
    assert f"Session: {dead.session}" in trailers(mrepo)
    stub = Engine(mrepo).read_ledger().get(c.session)
    assert git(mrepo, "rev-parse", "HEAD").startswith(stub.field("start head").split()[0])


def test_session_start_in_a_merge_starts_and_says_the_words_still_wait(mrepo):
    dead = start(mrepo)
    words(mrepo, dead, "One")
    (mrepo / ".git" / "MERGE_HEAD").write_text(git(mrepo, "rev-parse", "HEAD"), encoding="utf-8")
    c = ops.Caller(actor=ACTOR)
    line = run(mrepo, "session_start", c)[1]
    assert c.session and line.count("go on waiting: DEC-1 (a merge is in progress") == 1, line
    assert waiting(mrepo) == ["DEC-1"]
    (mrepo / ".git" / "MERGE_HEAD").unlink()
    assert "committed owner words" in run(mrepo, "session_start", ops.Caller(actor=ACTOR))[1] and waiting(mrepo) == []


# -- what waiting never does -----------------------------------------------------------------------


def test_waiting_words_that_fail_lint_never_refuse_a_commit_of_code(mrepo):
    c = start(mrepo)
    words(mrepo, c, "One")
    f = next((mrepo / "decisions").glob("DEC-1-*.md"))
    f.write_text(f.read_text(encoding="utf-8").replace("Owner words: One.", "Changed after the stamp."), encoding="utf-8")
    assert [x for x in Engine(mrepo, today=lambda: TODAY).lint() if x.path.startswith("decisions/")]
    (mrepo / "a.py").write_text("x = 1\n", encoding="utf-8")
    run(mrepo, "commit", c, paths=["a.py"], message="CE-1: the code")
    assert "a.py" in files_at(mrepo) and waiting(mrepo) == []


@pytest.mark.parametrize("policy", ["off", "every-write"])
def test_the_other_policies_mark_and_say_nothing(tmp_path, policy):
    root = tmp_path / "repo"
    _write_target(root, {**MILESTONE_CONFIG, "engine": {**MILESTONE_CONFIG["engine"], "commit": policy}})
    _init(root)
    c = start(root)
    n, line = count(root), words(root, c, "One")
    assert "uncommitted" not in line and '"waits"' not in (root / "ops.jsonl").read_text(encoding="utf-8")
    assert flush(root) == "" and count(root) == n + (policy == "every-write"), line
    log = root / "ops.jsonl"
    log.write_text(log.read_text(encoding="utf-8") + json.dumps({"at": "2026-10-08T00:00:00+00:00", "session": c.session, "actor": ACTOR, "op": "set", "id": "DEC-1", "path": "decisions/DEC-1-one.md", "fields": [], "waits": True}) + "\n", encoding="utf-8")
    n = count(root)  # a line that waited under another policy: the repo's policy now decides
    assert waiting(root) == ["DEC-1"] and flush(root) == "" and count(root) == n


def test_a_repo_outside_git_says_nothing_and_one_with_no_commit_says_it_waits(tmp_path):
    for name, git_too in (("plain", False), ("fresh", True)):
        root = tmp_path / name
        _write_target(root, MILESTONE_CONFIG)
        if git_too:
            _init(root, commit=False)
        line = words(root, start(root), "One")
        assert line.endswith(C.WAITS) is git_too and flush(root) == "", line


def test_an_op_log_an_older_engine_wrote_still_commits(mrepo):
    """Lines with no `waits` key: no flush takes them, and the session's next commit does, as before."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Board")
    words(mrepo, c, "Old")
    log = mrepo / "ops.jsonl"
    log.write_text(log.read_text(encoding="utf-8").replace(', "waits": true', ""), encoding="utf-8")
    n = count(mrepo)
    assert flush(mrepo) == "" and count(mrepo) == n
    words(mrepo, c, "New")
    flush(mrepo)
    assert [o["id"] for o in added(mrepo)] == ["DEC-2"]
    run(mrepo, "commit", c, message="the rest")
    assert git(mrepo, "status", "--porcelain").strip() == "" and count(mrepo) == n + 2


# -- two sessions and a lane at once, in processes of their own -----------------------------------

WORKER = """
import hashlib, sys
from context_engine import ops
from context_engine.errors import Refusal
root, key, lane, n = sys.argv[1], sys.argv[2], sys.argv[3] or None, int(sys.argv[4])
def run(name, **kw):
    c = ops.Caller(key, "claude-code/test", lane)
    o = ops.OPS[name]
    return o.call(o.target(root), c, **kw)[1]
from context_engine.store import Store
me = key + (lane or "")
for i in range(n):
    run("record_new", kind="decision", title=f"{me} {i}", body="Owner words.", fields={"actor": "owner", "decision_status": "BUILT"})
    h = hashlib.sha256(f"{me}{i}".encode()).hexdigest()
    run("task_new", title=" ".join(h[k:k + 8] for k in range(0, 64, 8)))  # no two alike: a duplicate is refused
    if i % 3 == 0:
        Store(root).flush_waiting()
    if i % 3 == 1:
        open(f"{root}/{me}.py", "w").write(f"x = {i}\\n")
        try:
            run("commit", paths=[f"{me}.py"], message=f"CE-1: {me} {i}")
        except Refusal as r:
            print(r)
"""


def test_sessions_and_lanes_at_work_at_once_never_commit_each_others_lines(mrepo):
    a, b = start(mrepo), start(mrepo)
    run(mrepo, "commit", a, message="the stubs", sweep=True)
    base = git(mrepo, "rev-parse", "HEAD").strip()
    who = [(a.session, ""), (b.session, ""), (a.session, "CE-9")]
    env = {**os.environ, "PYTHONPATH": str(Path(C.__file__).parents[1])}
    ps = [subprocess.Popen([sys.executable, "-c", WORKER, str(mrepo), k, lane, "6"], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for k, lane in who]
    outs = [p.communicate(timeout=120)[0] for p in ps]
    assert [p.returncode for p in ps] == [0, 0, 0] and outs == ["", "", ""], outs
    flush(mrepo)
    assert waiting(mrepo) == []
    revs = git(mrepo, "rev-list", "--reverse", f"{base}..HEAD").split()
    seen = []
    for rev in revs:
        lines = added(mrepo, rev)
        owners = {(o["session"], o.get("lane", "")) for o in lines}
        assert len(owners) <= 1, (rev, owners)
        if owners:
            assert f"Session: {owners.copy().pop()[0]}" in trailers(mrepo, rev)
        named = {p for o in lines for p in C.op_paths(o)}
        assert named <= set(files_at(mrepo, rev)) and {f for f in files_at(mrepo, rev) if f.startswith("decisions/")} <= named, rev
        seen += [o["id"] for o in lines if o["op"] == "new" and o["id"].startswith("DEC-")]
    assert len(seen) == len(set(seen)) == 18, seen  # each decision went in, once
    log = [json.loads(ln) for ln in (mrepo / "ops.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len([o for o in log if o["op"] == "new"]) == 36
