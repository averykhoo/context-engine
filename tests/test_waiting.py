"""Owner words and decisions wait for a commit instead of making one each (CE-363, FRAMEWORK §5.5
rule 4): the session's next commit takes them, and so do the plugin's hook at the end of a turn,
any engine write once the oldest has waited `store.WAIT_MAX`, and the next `session start`. Until
then they are never silent, and never go in under another session's name."""

import copy
import datetime as dt
import json
import os
import shutil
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


@pytest.mark.criterion("AC-308")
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


@pytest.mark.criterion("AC-319")
def test_one_commit_takes_every_record_of_a_reply_over_several_questions(mrepo, tmp_path):
    c = start(mrepo)
    for t in ("Which way?", "Which colour?", "Which day?"):
        run(mrepo, "ask_new", c, title=t, body=ASK_BODY)
    n = count(mrepo)
    said = run(mrepo, "ask_answer", c, id="ASK-1,ASK-2,ASK-3", words="okay to all", title=["A", "B", "C"])[1]
    assert said.endswith(C.WAITS) and count(mrepo) == n
    run(mrepo, "commit", c, message="Answers")
    assert count(mrepo) == n + 1 and waiting(mrepo) == []
    assert sorted(f.split("-")[1] for f in files_at(mrepo) if f.startswith("decisions/")) == ["1", "2", "3"]
    assert lint_at(mrepo, tmp_path, "HEAD") == []


def test_a_task_close_takes_the_words_in_its_one_commit(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    words(mrepo, c, "One")
    n = count(mrepo)
    run(mrepo, "task_close", c, id="CE-1", msg="done", residual=["none"])
    assert count(mrepo) == n + 1 and "Closes: CE-1" in trailers(mrepo) and "new DEC-1" in [f"{o['op']} {o['id']}" for o in added(mrepo)]
    assert waiting(mrepo) == []


@pytest.mark.criterion("AC-308")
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


@pytest.mark.criterion("AC-308")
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


@pytest.mark.criterion("AC-309")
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


@pytest.mark.criterion("AC-309")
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


@pytest.mark.criterion("AC-314")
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


@pytest.mark.criterion("AC-309")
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


@pytest.mark.criterion("AC-313")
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


@pytest.mark.criterion("AC-313")
def test_a_commit_takes_the_section_its_words_cite(mrepo, tmp_path):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    run(mrepo, "commit", c, message="Board")
    run(mrepo, "task_section", c, id="CE-1", name="Plan", text="Do it.")
    run(mrepo, "record_new", c, kind="decision", title="By the plan", body="As CE-1 § Plan says.", fields=OWNER)
    flush(mrepo)
    assert any("CE-1-" in f for f in files_at(mrepo)) and lint_at(mrepo, tmp_path, "HEAD") == []


@pytest.mark.criterion("AC-313")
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


@pytest.mark.criterion("AC-308")
@pytest.mark.parametrize("minutes, taken", [(29, False), (31, True), (-5, True)])  # a line from the future: a clock that moved
def test_an_engine_write_commits_words_that_waited_too_long(mrepo, monkeypatch, minutes, taken):
    c = start(mrepo)
    n = count(mrepo)
    at = (dt.datetime.now().astimezone() - dt.timedelta(minutes=minutes)).isoformat(timespec="seconds")
    monkeypatch.setattr(ST, "_now", lambda: at)
    lines = [words(mrepo, c, "One"), run(mrepo, "task_new", c, title="Board")[1]]
    assert count(mrepo) == n + taken and waiting(mrepo) == ([] if taken else ["DEC-1"]), lines
    assert ("; committed owner words" in lines[0]) is taken and lines[0].endswith(C.WAITS) is not taken, lines


@pytest.mark.criterion("AC-308")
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


@pytest.mark.criterion("AC-308")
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


@pytest.mark.criterion("AC-308")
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


# -- a file deleted by hand: no commit carries its removal unasked -----------------------------


def rel(root, kind_dir: str, rid: str) -> str:
    return next((root / kind_dir).glob(f"{rid}-*.md")).relative_to(root).as_posix()


def holds(root, path: str, rev="HEAD") -> bool:
    return bool(git(root, "ls-tree", "--name-only", rev, path).strip())


def code(root, c, *paths, text="x = 1\n") -> str:
    (root / "a.py").write_text(text, encoding="utf-8")
    return run(root, "commit", c, paths=["a.py", *paths], message="CE-9: the code")[1]


@pytest.mark.criterion("AC-314")
@pytest.mark.parametrize("how", ["commit", "flush", "baton_add"])
def test_no_commit_deletes_an_amended_decision_whose_file_is_gone(mrepo, tmp_path, how):
    """The commit names it, leaves its line waiting and takes the rest; the remedy it gives ends the wait."""
    c = start(mrepo)
    words(mrepo, c, "One")
    flush(mrepo)
    run(mrepo, "record_amend", c, id="DEC-1", text="wider", speaker="owner")
    words(mrepo, c, "Two")
    gone = rel(mrepo, "decisions", "DEC-1")
    (mrepo / gone).unlink()
    if how == "commit":
        said = code(mrepo, c)
        assert "a.py" in files_at(mrepo), said
    elif how == "flush":
        said = flush(mrepo)
    else:
        said = run(mrepo, "baton_add", c, step="Run the gate", why="no time")[1]
    back = f"git checkout HEAD -- {gone}"
    assert f"{gone} is gone (deleted by hand?)" in said and f"`{back}`, then type back by hand" in said, said
    assert how != "flush" or "left uncommitted: DEC-2 (" in said, "only what went in is called committed"
    assert how == "flush" or "left uncommitted: 1 op line of this session" in said, "the start's line alone: a held one is not for `commit -m`"
    assert holds(mrepo, gone) and waiting(mrepo) == ["DEC-1"] and "new DEC-2" in [f"{o['op']} {o['id']}" for o in added(mrepo)]
    assert lint_at(mrepo, tmp_path, "HEAD") == []
    git(mrepo, *back.split()[1:])
    f = mrepo / gone
    f.write_text(f.read_text(encoding="utf-8") + f"\n## Amendments\n\n- **{c.session} ({ACTOR}):** owner's words (by owner): wider\n", encoding="utf-8", newline="\n")
    assert "WARNING" not in flush(mrepo) and waiting(mrepo) == [] and lint_at(mrepo, tmp_path, head(mrepo)) == []


@pytest.mark.criterion("AC-314")
@pytest.mark.parametrize("how", ["commit", "flush"])
@pytest.mark.parametrize("at_head", [True, False])
def test_a_deleted_task_holds_back_the_words_that_need_it_and_nothing_else(mrepo, tmp_path, how, at_head):
    """Cited by a section HEAD's copy lacks, or in no commit at all: the decision waits with it."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    if at_head:
        run(mrepo, "commit", c, message="Board")
        run(mrepo, "task_section", c, id="CE-1", name="Plan", text="Do it.")
    run(mrepo, "record_new", c, kind="decision", title="By the plan", body="As CE-1 § Plan says." if at_head else "CE-1 first.", fields=OWNER)
    run(mrepo, "record_new", c, kind="decision", title="On that", body="It follows DEC-1.", fields=OWNER)
    words(mrepo, c, "Apart")
    gone = rel(mrepo, "tasks", "CE-1")
    kept = (mrepo / gone).read_bytes()
    (mrepo / gone).unlink()
    said = code(mrepo, c) if how == "commit" else flush(mrepo)
    assert f"{gone} is gone (deleted by hand?), so its removal is not committed, nor is what needs it (decisions/DEC-1" in said and "decisions/DEC-2" in said, said
    assert waiting(mrepo) == ["DEC-1", "DEC-2"] and [o["id"] for o in added(mrepo)] == ["DEC-3"] and holds(mrepo, gone) is at_head
    assert lint_at(mrepo, tmp_path, "HEAD") == []
    if at_head:
        assert f"`git checkout HEAD -- {gone}`, then do again what its uncommitted op lines record (section CE-1)" in said, said
        git(mrepo, "checkout", "HEAD", "--", gone)
        run(mrepo, "task_section", c, id="CE-1", name="Plan", text="Do it.")
    else:
        assert f"no commit holds {gone}: put a copy back, or write it again at that path by hand" in said, said
        (mrepo / gone).write_bytes(kept)
    assert "WARNING" not in flush(mrepo) and waiting(mrepo) == [] and holds(mrepo, gone) and lint_at(mrepo, tmp_path, head(mrepo)) == []


@pytest.mark.criterion("AC-314")
def test_words_alone_that_need_a_deleted_file_make_no_commit_and_say_why(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    run(mrepo, "record_new", c, kind="decision", title="Order", body="CE-1 first.", fields=OWNER)
    (mrepo / rel(mrepo, "tasks", "CE-1")).unlink()
    n, said = count(mrepo), flush(mrepo)
    assert count(mrepo) == n and "go on waiting: DEC-1 (tasks/CE-1-work.md is gone" in said, said


@pytest.mark.criterion("AC-314")
@pytest.mark.parametrize("lost, other", [("DEC-1", "decisions/DEC-2-new.md"), ("DEC-2", "decisions/DEC-1-old.md")])
def test_both_halves_of_a_supersession_wait_when_one_is_gone(mrepo, lost, other):
    c = start(mrepo)
    words(mrepo, c, "Old")
    flush(mrepo)
    words(mrepo, c, "New")
    flush(mrepo)
    run(mrepo, "decision_supersede", c, old="DEC-1", new="DEC-2")
    gone = rel(mrepo, "decisions", lost)
    (mrepo / gone).unlink()
    n, said = count(mrepo), flush(mrepo)
    assert count(mrepo) == n and f"nor is what needs it ({other})" in said and holds(mrepo, gone), said


@pytest.mark.criterion("AC-314")
def test_a_path_asked_for_that_needs_a_deleted_file_is_refused(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    run(mrepo, "task_new", c, title="Next", body="After CE-1.")
    kept = rel(mrepo, "tasks", "CE-2")
    gone = mrepo / rel(mrepo, "tasks", "CE-1")
    text = gone.read_bytes()
    gone.unlink()
    n = count(mrepo)
    with pytest.raises(Refusal) as r:
        code(mrepo, c, kept)
    assert count(mrepo) == n and "tasks/CE-1-work.md is gone" in str(r.value) and "put a copy back" in str(r.value), r.value
    out = Store(mrepo).commit_paths("CE-2: next", [kept], c.session)  # below the lint: the commit itself refuses too
    assert not out.sha and out.note.startswith(f"{kept} cannot go in alone: tasks/CE-1-work.md is gone") and count(mrepo) == n, out
    gone.write_bytes(text)
    code(mrepo, c, kept)
    assert kept in files_at(mrepo) and "tasks/CE-1-work.md" in files_at(mrepo)


@pytest.mark.criterion("AC-314")
def test_a_record_that_shares_an_op_line_with_a_deleted_one_waits_with_it(mrepo):
    """One `decision accept` line stands for both: it cannot go in with half of what it wrote."""
    c = start(mrepo)
    for t in ("One", "Two"):
        run(mrepo, "record_new", c, kind="decision", title=t, body="A call.", fields={"actor": "agent"})
    flush(mrepo)
    run(mrepo, "decision_accept", ops.Caller(c.session, "human:owner"), ids=["DEC-1..2"])
    gone, kept = (rel(mrepo, "decisions", f"DEC-{n}") for n in (1, 2))
    (mrepo / gone).unlink()
    n, out = count(mrepo), Store(mrepo).commit_paths("DEC-2", [kept], c.session)
    assert not out.sha and out.note.startswith(f"{kept} cannot go in alone: {gone} is gone") and count(mrepo) == n and holds(mrepo, gone), out


@pytest.mark.criterion("AC-314")
def test_a_milestone_whose_own_record_needs_a_deleted_file_commits_nothing(mrepo):
    """Its title and trailers speak of that record, so the rest never goes in under them."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    words(mrepo, c, "Apart")
    (mrepo / rel(mrepo, "tasks", "CE-1")).unlink()
    n = count(mrepo)
    said = run(mrepo, "baton_add", c, step="Finish CE-1", why="no time")[1]
    assert count(mrepo) == n and "cannot go in alone: tasks/CE-1-work.md is gone" in said and waiting(mrepo) == ["DEC-1"], said


@pytest.mark.criterion("AC-314")
@pytest.mark.parametrize("logged", [True, False])
def test_a_commit_of_a_directory_leaves_the_records_deleted_below_it(mrepo, tmp_path, logged):
    c = start(mrepo)
    for t in ("One", "Two"):
        run(mrepo, "task_new", c, title=t)
    run(mrepo, "commit", c, message="Board")
    (mrepo / "tasks" / "notes.txt").write_text("kept\n", encoding="utf-8")
    (mrepo / "tasks" / "old.txt").write_text("x\n", encoding="utf-8")
    git(mrepo, "add", "tasks")
    git(mrepo, "commit", "-q", "-m", "a file no operation wrote")
    gone = rel(mrepo, "tasks", "CE-1")
    if logged:
        run(mrepo, "task_comment", c, id="CE-1", text="a note")
    run(mrepo, "task_comment", c, id="CE-2", text="a note")
    run(mrepo, "task_new", c, title="Three")
    (mrepo / gone).unlink()
    (mrepo / "tasks" / "old.txt").unlink()  # no record: naming its directory takes its removal, as git does
    (mrepo / "tasks" / "notes.txt").write_text("changed\n", encoding="utf-8")
    said = run(mrepo, "commit", c, paths=["tasks"], message="CE-2: the board")[1]
    assert f"{gone} is gone" in said and holds(mrepo, gone), said
    assert {"tasks/notes.txt", "tasks/old.txt", rel(mrepo, "tasks", "CE-2"), rel(mrepo, "tasks", "CE-3")} <= set(files_at(mrepo)) and not holds(mrepo, "tasks/old.txt")
    assert lint_at(mrepo, tmp_path, "HEAD") == []


@pytest.mark.criterion("AC-314")
@pytest.mark.parametrize("renamed", [False, True])
def test_a_directory_leaves_a_record_no_commit_holds_and_what_cites_it(mrepo, tmp_path, renamed):
    c = start(mrepo)
    for title, body in (("One", "text"), ("Two", "After CE-1."), ("Three", "text")):
        run(mrepo, "task_new", c, title=title, body=body)
    gone = mrepo / rel(mrepo, "tasks", "CE-1")
    if renamed:
        gone.rename(gone.with_name("CE-1-other.md"))
    else:
        gone.unlink()
    said = run(mrepo, "commit", c, paths=["tasks"], message="CE-3: the board")[1]
    assert "tasks/CE-1-one.md is gone" in said and "tasks/CE-2-two.md" in said and ("tasks/CE-1-other.md" in said) is renamed, said
    assert [f for f in files_at(mrepo) if "/" in f] == ["tasks/CE-3-three.md"] and lint_at(mrepo, tmp_path, "HEAD") == []


@pytest.mark.criterion("AC-314")
def test_a_removal_goes_in_only_when_the_caller_names_the_file(mrepo):
    """Lint refuses it all the same while an op line names the file (G-W7), with a remedy that works."""
    c = start(mrepo)
    words(mrepo, c, "One")
    flush(mrepo)
    run(mrepo, "record_amend", c, id="DEC-1", text="wider", speaker="owner")
    gone = rel(mrepo, "decisions", "DEC-1")
    (mrepo / gone).unlink()
    with pytest.raises(Refusal) as r:
        run(mrepo, "commit", c, paths=[gone], message="gone")
    assert "G-W7" in r.value.message and f"`git checkout HEAD -- {gone}`, then type back by hand" in r.value.remedy, r.value
    assert Store(mrepo).commit_paths("gone", [gone], c.session).sha and not holds(mrepo, gone)


@pytest.mark.criterion("AC-314")
@pytest.mark.parametrize("given", ["named", "directory"])
@pytest.mark.parametrize("how", ["remove", "rename"])
def test_a_hand_removal_or_rename_of_a_record_is_refused_with_no_waiting_line(mrepo, how, given):
    """CE-377: with every op line committed already, the commit used to go and leave HEAD red on G-W7."""
    c = start(mrepo)
    words(mrepo, c, "One")
    flush(mrepo)
    old = rel(mrepo, "decisions", "DEC-1")
    new = f"{old.rpartition('/')[0]}/DEC-1-other.md"
    git(mrepo, "mv", old, new) if how == "rename" else (mrepo / old).unlink()
    paths = [old.rpartition("/")[0]] if given == "directory" else [old, new] if how == "rename" else [old]
    base = head(mrepo)
    if (how, given) == ("remove", "directory"):  # the directory is committed without it, and the reply names it
        with pytest.raises(Refusal, match=f"{old} is gone"):
            run(mrepo, "commit", c, paths=paths, message="gone")
    else:
        with pytest.raises(Refusal) as r:
            run(mrepo, "commit", c, paths=paths, message="moved")
        assert "G-W7" in r.value.message and f"`git checkout HEAD -- {old}`" in r.value.remedy, r.value
    assert head(mrepo) == base
    git(mrepo, "checkout", "HEAD", "--", old)
    if how == "rename":
        git(mrepo, "rm", "-q", "-f", new)
    assert git(mrepo, "status", "--porcelain", "--", old, new) == ""


@pytest.mark.criterion("AC-314")
@pytest.mark.parametrize("how", ["path", "directory", "close"])
def test_the_file_an_operation_moves_away_still_goes(mrepo, how):
    """`doc archive` and the `.gitkeep` sweep remove files themselves: their removal is committed."""
    d = mrepo / "docs" / "evidence"
    d.mkdir(parents=True)
    (d / ".gitkeep").write_bytes(b"")
    (d / "old.md").write_text("LIVING.\n\n# Old\n\ntext\n", encoding="utf-8")
    git(mrepo, "add", "docs")
    git(mrepo, "commit", "-q", "-m", "docs")
    c = start(mrepo)
    run(mrepo, "doc_archive", c, path="docs/evidence/old.md", to="docs/archive", why="replaced")
    assert not (d / "old.md").exists()
    if how == "close":
        (d / "kept.txt").write_text("x\n", encoding="utf-8")
        git(mrepo, "add", "docs/evidence/kept.txt")
        git(mrepo, "commit", "-q", "-m", "kept", "--", "docs/evidence/kept.txt")
        run(mrepo, "session_close", c, rows="none", summary=["ok"], guards="gate 3 passed", read="board")
        assert not holds(mrepo, "docs/evidence/.gitkeep")
    else:
        moved = next(json.loads(ln)["path"] for ln in (mrepo / "ops.jsonl").read_text(encoding="utf-8").splitlines() if '"archived"' in ln)
        said = run(mrepo, "commit", c, paths=["docs"] if how == "directory" else ["docs/evidence/old.md", moved], message="Archive the old doc")[1]
        assert "is gone" not in said, said
    assert not holds(mrepo, "docs/evidence/old.md")


ENDS = {
    "session_close": {"rows": "none", "summary": ["ok"], "guards": "gate 3 passed", "read": "board"},
    "session_pause": {"rows": "none", "deferred": "the gate"},
    "pause_open": {"in_flight": "half", "resume": "finish"},
    "commit": {"message": "all of it"},
    "sweep": {"message": "all of it", "sweep": True},
    "every-write": {"title": "Board"},
}


@pytest.mark.criterion("AC-314")
@pytest.mark.parametrize("how", ENDS)
def test_a_commit_of_every_line_leaves_a_deleted_record_and_orient_keeps_it_in_sight(mrepo, tmp_path, how):
    """A close, a pause, a commit with no paths or `every-write`: done, with the file still at HEAD and the way back
    said, now and at the next orient, until it is taken."""
    c = start(mrepo)
    words(mrepo, c, "One")
    run(mrepo, "task_new", c, title="Work")
    run(mrepo, "task_new", c, title="Parser")  # the newest id's file stays
    run(mrepo, "commit", c, message="Board")
    if how == "every-write":
        f = mrepo / "context.toml"
        f.write_text(f.read_text(encoding="utf-8").replace("[engine]\n", '[engine]\ncommit = "off"\n', 1), encoding="utf-8")
        assert 'commit = "off"' in f.read_text(encoding="utf-8")
        git(mrepo, "commit", "-q", "-m", "policy", "context.toml")
    run(mrepo, "task_comment", c, id="CE-2", text="a note")
    if how != "session_pause":  # that one commits a pause first
        run(mrepo, "record_amend", c, id="DEC-1", text="wider", speaker="owner")
        run(mrepo, "task_section", c, id="CE-1", name="Plan", text="Do it.")
    if how == "every-write":
        f.write_text(f.read_text(encoding="utf-8").replace('"off"', '"every-write"'), encoding="utf-8")
        git(mrepo, "commit", "-q", "-m", "policy", "context.toml")
    if how == "session_pause":
        run(mrepo, "pause_open", c, **ENDS["pause_open"])
        run(mrepo, "record_amend", c, id="DEC-1", text="wider", speaker="owner")
        run(mrepo, "task_section", c, id="CE-1", name="Plan", text="Do it.")
    gone = [rel(mrepo, "decisions", "DEC-1"), rel(mrepo, "tasks", "CE-1")]
    for g in gone:
        (mrepo / g).unlink()
    n = count(mrepo)
    said = run(mrepo, {"sweep": "commit", "every-write": "task_new"}.get(how, how), c, **ENDS[how])[1]
    assert count(mrepo) == n + 1 and all(holds(mrepo, g) for g in gone), said
    assert f"{gone[0]}, {gone[1]} are gone (deleted by hand?)" in said and f"git checkout HEAD -- {gone[0]}" in said, said
    assert not {"DEC-1", "CE-1"} & {o["id"] for o in added(mrepo)} and lint_at(mrepo, tmp_path, "HEAD") == []
    if how == "pause_open":
        assert f"uncommitted: [{', '.join(gone)}]" in (mrepo / rel(mrepo, "working", "PAU-1")).read_text(encoding="utf-8")
    seen = Engine(mrepo).orient().split("## Files deleted by hand: their op lines are not committed\n", 1)[1].split("\n## ", 1)[0]
    assert all(g in seen for g in gone) and "type back by hand" in seen and "(section CE-1)" in seen, seen
    assert "then `context-engine commit <each file named here> -m" in seen, seen
    git(mrepo, "checkout", "HEAD", "--", *gone)
    f = mrepo / gone[0]
    f.write_text(f.read_text(encoding="utf-8") + f"\n## Amendments\n\n- **{c.session} ({ACTOR}):** owner's words (by owner): wider\n", encoding="utf-8", newline="\n")
    d = start(mrepo)
    run(mrepo, "task_section", d, id="CE-1", name="Plan", text="Do it.")
    run(mrepo, "commit", d, paths=gone, message="Back")
    assert lint_at(mrepo, tmp_path, head(mrepo)) == [] and "wider" in git(mrepo, "show", f"HEAD:{gone[0]}")
    assert "Files deleted by hand" not in Engine(mrepo).orient()


@pytest.mark.parametrize("how", ["pause_open", "every-write"])
def test_only_a_pause_goes_in_whatever_it_cites(mrepo, how):
    """A pause left uncommitted can be lost, so a red citation is the lesser harm; any other write waits with what it cites."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    run(mrepo, "task_new", c, title="Parser", body="After CE-1.")
    (mrepo / rel(mrepo, "tasks", "CE-1")).unlink()
    if how == "pause_open":
        said = run(mrepo, how, c, in_flight="CE-1, half done", resume="finish CE-1")[1]
        assert holds(mrepo, rel(mrepo, "working", "PAU-1")) and "tasks/CE-1-work.md is gone" in said, said
        assert "it cites what it leaves out (tasks/CE-1-work.md: gone, or a hand edit that does not parse)" in said, said
        assert "CE-1" not in {o["id"] for o in added(mrepo)}
        return
    f = mrepo / "context.toml"
    f.write_text(f.read_text(encoding="utf-8").replace("[engine]\n", '[engine]\ncommit = "every-write"\n', 1), encoding="utf-8")
    git(mrepo, "commit", "-q", "-m", "policy", "context.toml")
    n, said = count(mrepo), run(mrepo, "task_comment", c, id="CE-2", text="a note")[1]
    assert count(mrepo) == n and "tasks/CE-2-parser.md cannot go in alone: tasks/CE-1-work.md is gone" in said, said


def _cites_theirs(mrepo, how):
    """Session A's decision cites session B's uncommitted task; B also has a task nobody cites."""
    a, b = start(mrepo), start(mrepo)
    run(mrepo, "task_new", b, title="Theirs")
    run(mrepo, "task_new", b, title="Unrelated")
    run(mrepo, "record_new", a, kind="decision", title="Mine", body="CE-1 goes first.", fields=OWNER)
    if how == "session_pause":
        run(mrepo, "pause_open", a, **ENDS["pause_open"])
    return a, b


@pytest.mark.criterion("AC-313")
@pytest.mark.parametrize("how", ["session_close", "session_pause", "commit"])
def test_a_commit_of_the_whole_lane_takes_the_record_another_session_wrote_that_its_words_cite(mrepo, tmp_path, how):
    """CE-377: without it HEAD fails G-D3 and the reply said nothing."""
    a, b = _cites_theirs(mrepo, how)
    said = run(mrepo, how, a, **ENDS[how])[1]
    assert holds(mrepo, rel(mrepo, "tasks", "CE-1")) and holds(mrepo, rel(mrepo, "decisions", "DEC-1")), said
    assert not holds(mrepo, rel(mrepo, "tasks", "CE-2")) and b.session in said, said
    assert lint_at(mrepo, tmp_path, "HEAD") == [], said


@pytest.mark.parametrize("how", ["session_close", "commit"])
def test_words_that_cite_another_sessions_gone_record_wait_and_the_reply_names_it(mrepo, tmp_path, how):
    a, _ = _cites_theirs(mrepo, how)
    cited, mine = rel(mrepo, "tasks", "CE-1"), rel(mrepo, "decisions", "DEC-1")
    (mrepo / cited).unlink()
    said = run(mrepo, how, a, **ENDS[how])[1]
    assert f"{cited} is gone" in said and mine in said and not holds(mrepo, mine), said
    assert lint_at(mrepo, tmp_path, "HEAD") == []


@pytest.mark.criterion("AC-313")
def test_a_close_is_never_held_by_another_sessions_half_edited_record(mrepo):
    """A decision, which the close's housekeeping does not read as it does the board."""
    a, b = start(mrepo), start(mrepo)
    run(mrepo, "record_new", b, kind="decision", title="Theirs", body="Owner words: theirs.", fields=OWNER)
    run(mrepo, "record_new", a, kind="decision", title="Mine", body="DEC-1 goes first.", fields=OWNER)
    cited = rel(mrepo, "decisions", "DEC-1")
    f = mrepo / cited
    f.write_text(f.read_text(encoding="utf-8").replace("title: ", "title: [", 1), encoding="utf-8")
    with pytest.raises(Refusal, match=cited):
        run(mrepo, "commit", a, message="all of it")
    said = run(mrepo, "session_close", a, **ENDS["session_close"])[1]
    assert holds(mrepo, rel(mrepo, "decisions", "DEC-2")) and not holds(mrepo, cited), said
    assert f"WARNING: it cites what it leaves out ({cited}: gone, or a hand edit that does not parse)" in said, said


def test_sessions_whose_files_are_gone_never_use_up_the_tries_of_a_flush(mrepo):
    """``FLUSH_FAILS`` counts what git refused: a missing file stops nobody else's words."""
    stuck = [start(mrepo) for _ in range(ST.FLUSH_FAILS + 1)]
    for i, c in enumerate(stuck, 1):
        run(mrepo, "task_new", c, title=f"Work {'abcde'[i] * 9}")
        run(mrepo, "record_new", c, kind="decision", title=f"Order {i}", body=f"CE-{i} first.", fields=OWNER)
    for i in range(1, len(stuck) + 1):
        (mrepo / rel(mrepo, "tasks", f"CE-{i}")).unlink()
    words(mrepo, start(mrepo), "Good")
    said = flush(mrepo)
    assert waiting(mrepo) == ["DEC-1", "DEC-2", "DEC-3", "DEC-4"] and "more sessions" not in said, said


@pytest.mark.criterion("AC-314")
def test_only_the_newest_line_says_whether_an_operation_took_a_file_away(tmp_path):
    line = lambda op, *fields: json.dumps({"op": op, "id": "docs/x.md", "path": "docs/x.md", "fields": list(fields)})  # noqa: E731
    moved, wrote = line("doc.archive", "moved"), line("doc.freeze", "liveness")
    assert list(C._gone(tmp_path, [wrote, moved])) == [] and list(C._gone(tmp_path, [moved, wrote])) == ["docs/x.md"]
    assert list(C._gone(tmp_path, [line("doc.archive", "pruned")])) == ["docs/x.md"]


# -- the way back, followed to the letter, for every operation it can name ---------------------


@pytest.fixture(scope="module")
def _full(tmp_path_factory):
    """A milestone repo with stories too, holding one record of each kind at HEAD."""
    root = tmp_path_factory.mktemp("full") / "repo"
    config = copy.deepcopy(MILESTONE_CONFIG)
    config["kinds"]["story"]["types"] = {"date": "date", "goals": "list"}
    dec = config["kinds"]["decision"]
    dec["enums"]["decision_status"] += ["REJECTED", "DEFERRED"]
    dec["types"] = {**dec["types"], **dict.fromkeys(("refs", "relaxes", "narrowed_by", "tasks", "code", "supersedes", "tags"), "list")}
    config["guards"] = {**config["guards"], "charter": "charter.md", "stories": "story"}
    _write_target(root, config)
    (root / "charter.md").write_text("# Charter\n\n## Goals\n\n| # | Goal |\n|---|---|\n| G-1 | one |\n", encoding="utf-8")
    (root / "a.py").write_text("def f(): ...\n\n\ndef g(): ...\n", encoding="utf-8")
    _init(root)
    c = start(root)
    for t in ("Board", "Parser", "Closed"):
        run(root, "task_new", c, title=t, body="## Gone\n\ntext\n")
    for t in ("One", "Two"):
        run(root, "record_new", c, kind="decision", title=t, body="The call.", fields=OWNER)
    run(root, "record_new", c, kind="decision", title="Mine", body="A call, on DEC-1.", fields={"actor": "agent", "refs": "DEC-1", "tasks": "CE-2", "code": "a.py::f"})
    run(root, "record_new", c, kind="decision", title="Citing", body="As CE-1 § Gone says.", fields=OWNER)
    run(root, "record_new", c, kind="decision", title="Reviewed", body="A call.", fields={"actor": "agent"})
    run(root, "decision_accept", c, ids=["DEC-5"], gap=True)
    run(root, "record_new", c, kind="decision", title="Unstamped", body="A call.", fields={"actor": "agent"})
    run(root, "record_new", c, kind="story", title="Rebuilt", body="A wish.", fields={"actor": "agent (claude-x, reconstructed from the PRD)", "date": "2026-10-08", "story_status": "unconfirmed", "goals": "G-1"})
    run(root, "record_new", c, kind="story", title="Said", body="A wish.", fields={"actor": "owner", "date": "2026-10-08", "story_status": "live", "goals": "G-1"})
    run(root, "record_new", c, kind="story", title="Said again", body="A wish.", fields={"actor": "owner", "date": "2026-10-08", "story_status": "live", "goals": "G-1"})
    run(root, "task_close", c, id="CE-3", msg="done")
    for t in ("Which way?", "May I push?", "Which colour?"):
        run(root, "ask_new", c, title=t, body=ASK_BODY)
    run(root, "baton_add", c, step="Run it", why="no time")
    run(root, "pause_open", c, in_flight="half", resume="finish")
    f = root / rel(root, "tasks", "CE-1")  # so G-D3 fails DEC-4's citation, and there is a text to waive
    f.write_text(f.read_text(encoding="utf-8").replace("## Gone\n\ntext\n", ""), encoding="utf-8")
    f = root / rel(root, "decisions", "DEC-6")
    f.write_text("".join(ln for ln in f.read_text(encoding="utf-8").splitlines(True) if not ln.startswith("body_sha")), encoding="utf-8")
    git(root, "commit", "-q", "-a", "-m", "by hand")
    assert git(root, "status", "--porcelain").strip() == ""
    return root, c, red_at(root, tmp_path_factory.mktemp("clones"), "HEAD")


@pytest.fixture
def full(tmp_path, _full):
    """A copy of ``_full``, its session, and what lint finds in a clean checkout of it."""
    shutil.copytree(_full[0], tmp_path / "repo")
    return tmp_path / "repo", *_full[1:]


def red_at(root, tmp_path, rev: str) -> set[str]:
    clone = tmp_path / f"full-{len(list(tmp_path.iterdir()))}"
    git(tmp_path, "-c", "core.autocrlf=false", "clone", "-q", str(root), str(clone))
    git(clone, "checkout", "-q", rev)
    return {f"{f.guard} {f.path} {f.message}" for f in Engine(clone, today=lambda: TODAY).lint()}


def log_lines(root) -> list[str]:
    return (root / "ops.jsonl").read_text(encoding="utf-8").splitlines()


def commit_all(root, c) -> str:
    """What a commit with no paths says, of a commit or of there being nothing it can take, without the
    lint the operation runs first: each caller lints a clone of HEAD itself (CE-377)."""
    store = Store(root)
    store.lane = c.lane
    out = store.commit_paths("The rest", [], c.session, lane=c.lane)
    return " ".join(p for p in (f"committed {out.sha}" if out.sha else "", out.note, out.gone if out.sha else "", out.warn) if p)


GONE_OPS = [  # the operation, its arguments, the file deleted after it, how the reply puts its line back
    ("record_amend", {"id": "DEC-1", "text": "wider\n\nand longer", "speaker": "owner"}, "DEC-1", "words"),
    ("record_amend", {"id": "DEC-3", "text": "narrower"}, "DEC-3", "words"),
    ("record_amend", {"id": "DEC-1", "see": "DEC-3"}, "DEC-1", "words"),
    ("record_amend", {"id": "US-2", "text": "wider", "speaker": "owner"}, "US-2", "words"),
    ("record_correct", {"id": "DEC-1", "after": "The call", "text": "sic"}, "DEC-1", "again"),
    ("record_waive", {"id": "DEC-4", "guard": "G-D3", "text": "CE-1 § Gone", "reason": "it never had one"}, "DEC-4", "again"),
    ("record_confirm", {"id": "US-1", "words": "yes, that"}, "US-1", "hand"),
    ("record_retire", {"id": "US-2", "why": "no longer", "by": "owner"}, "US-2", "hand"),
    ("record_retire", {"id": "US-2", "why": "said again", "by": "owner", "superseded_by": "US-3"}, "US-2", "hand"),
    ("record_retire", {"id": "US-2", "why": "said again", "by": "owner", "superseded_by": "US-3"}, "US-3", "hand"),
    ("decision_set", {"id": "DEC-3", "fields": {"tags": "a, b"}}, "DEC-3", "again"),
    ("decision_accept", {"ids": ["DEC-3"], "gap": True}, "DEC-3", "again"),
    ("decision_link", {"id": "DEC-3", "target": "DEC-2", "rel": "relaxes"}, "DEC-3", "hand"),
    ("decision_link", {"id": "DEC-3", "target": "DEC-2", "rel": "relaxes"}, "DEC-2", "hand"),
    ("decision_link", {"id": "DEC-3", "target": "a.py::g"}, "DEC-3", "hand"),
    ("decision_unlink", {"id": "DEC-3", "target": "CE-2"}, "DEC-3", "again"),
    ("decision_relink", {"id": "DEC-3", "old": "a.py::f", "new": "a.py::g"}, "DEC-3", "again"),
    ("decision_unaccept", {"ids": ["DEC-5"]}, "DEC-5", "again"),
    ("record_stamp", {"ids": ["DEC-6"]}, "DEC-6", "again"),
    ("decision_supersede", {"old": "DEC-1", "new": "DEC-2"}, "DEC-1", "hand"),
    ("decision_supersede", {"old": "DEC-1", "new": "DEC-2"}, "DEC-2", "hand"),
    ("task_set", {"id": "CE-1", "fields": {"brief": "short"}}, "CE-1", "again"),
    ("task_promote", {"id": "CE-1", "pri": "NEXT"}, "CE-1", "again"),
    ("task_dep", {"id": "CE-1", "add": ["CE-2"]}, "CE-1", "again"),
    ("task_comment", {"id": "CE-1", "text": "a note"}, "CE-1", "again"),
    ("task_touch", {"id": "CE-1"}, "CE-1", "again"),
    ("task_section", {"id": "CE-1", "name": "Plan", "text": "Do it."}, "CE-1", "again"),
    ("task_close", {"id": "CE-1", "msg": "done"}, "CE-1", "again"),
    ("task_reopen", {"id": "CE-3", "msg": "not done"}, "CE-3", "again"),
    ("ask_later", {"id": "ASK-1"}, "ASK-1", "again"),
    ("ask_raised", {"ids": ["ASK-1"]}, "ASK-1", "again"),
    ("ask_comment", {"id": "ASK-1", "words": "hm, later"}, "ASK-1", "hand"),
    ("ask_answer", {"id": "ASK-1", "words": "this way", "title": "This way"}, "ASK-1", "hand"),
    ("ask_answer", {"id": "ASK-2", "words": "yes, once", "grant": True}, "ASK-2", "hand"),
    ("ask_decide", {"id": "ASK-3", "why": "cheap to undo", "title": "Blue", "sources": ["DEC-1"], "opinion": "agreed", "opinion_by": "claude-x"}, "ASK-3", "hand"),
    ("baton_done", {"id": "BTN-1", "evidence": "ran"}, "BTN-1", "again"),
    ("pause_resume", {"id": "PAU-1"}, "PAU-1", "again"),
]


@pytest.mark.criterion("AC-314")
@pytest.mark.parametrize("name, kw, rid, how", GONE_OPS, ids=[f"{n}-{r}-{i}" for i, (n, _, r, _) in enumerate(GONE_OPS)])
def test_the_way_back_the_reply_gives_ends_green(full, tmp_path, name, kw, rid, how):
    """Checkout, then exactly what the reply says of the lost line: a clean checkout is as green as had the
    file never been deleted. A change made by hand is the one the operation made, and logs nothing."""
    root, c, red = full
    (root / ".git" / "MERGE_HEAD").write_text(git(root, "rev-parse", "HEAD"), encoding="utf-8")  # a milestone's own commit waits too
    run(root, name, c, **kw)
    (root / ".git" / "MERGE_HEAD").unlink()
    gone, n = next(root.glob(f"*/{rid}-*.md")), len(log_lines(root))
    made, where, base = gone.read_bytes(), gone.relative_to(root).as_posix(), head(root)
    gone.unlink()
    said = commit_all(root, c)
    assert f"{where} is gone" in said and holds(root, where) and (head(root) == base or red_at(root, tmp_path, "HEAD") <= red), said
    git(root, "checkout", "HEAD", "--", where)
    assert ("then do again what its uncommitted" in said, "then type back by hand" in said, "logging nothing" in said) == (how == "again", how == "words", how == "hand"), said
    if how == "again":
        run(root, name, c, **kw)
    elif how == "words":
        assert "an entry's later lines are indented two spaces" in said, said
        entry = said.split("the words against it), `", 1)[1].split("`", 1)[0].replace("<the same words>", kw.get("text", "").replace("\n\n", "\n\n  "))
        text = gone.read_text(encoding="utf-8")
        gone.write_text(text + ("" if "## Amendments" in text else "\n## Amendments\n") + f"\n{entry}\n", encoding="utf-8", newline="\n")
        assert gone.read_bytes() == made
    else:
        gone.write_bytes(made)
    assert how == "again" or len(log_lines(root)) == n
    commit_all(root, c)
    assert git(root, "status", "--porcelain").strip() == "" and red_at(root, tmp_path, "HEAD") <= red


# -- what a commit's own lint reads --------------------------------------------------------------


def test_words_that_cite_a_task_head_holds_leave_its_uncommitted_lines(mrepo, tmp_path):
    """HEAD answers for the citation, so another half-done edit of the task stays out."""
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Work")
    run(mrepo, "commit", c, message="Board")
    run(mrepo, "task_comment", c, id="CE-1", text="a note")
    run(mrepo, "record_new", c, kind="decision", title="Order", body="CE-1 goes first.", fields=OWNER)
    flush(mrepo)
    assert [o["id"] for o in added(mrepo)] == ["DEC-1"] and not [f for f in files_at(mrepo) if f.startswith("tasks/")]
    assert lint_at(mrepo, tmp_path, "HEAD") == []


@pytest.mark.criterion("AC-313")
def test_a_commit_is_refused_for_a_red_record_it_takes_because_another_cites_it(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="Cited")
    run(mrepo, "task_new", c, title="Asked for", body="After CE-1.")
    cited = rel(mrepo, "tasks", "CE-1")
    f = mrepo / cited
    f.write_text(f.read_text(encoding="utf-8").replace("\n---\n", "\n---\n\nIt cites CE-77.\n", 1), encoding="utf-8")
    n = count(mrepo)
    with pytest.raises(Refusal, match=cited):
        run(mrepo, "commit", c, paths=[rel(mrepo, "tasks", "CE-2")], message="CE-2: filed")
    assert count(mrepo) == n


@pytest.mark.criterion("AC-312")
def test_a_flush_is_titled_by_the_words_and_not_by_the_task_they_cite(mrepo):
    c = start(mrepo)
    run(mrepo, "task_new", c, title="The cited task")
    run(mrepo, "record_new", c, kind="decision", title="The owner's order", body="CE-1 goes first.", fields=OWNER)
    flush(mrepo)
    title, body = git(mrepo, "log", "-1", "--format=%s").strip(), git(mrepo, "log", "-1", "--format=%b")
    assert title == "Record DEC-1: The owner's order" and "Ops: new DEC-1, new CE-1" in body, (title, body)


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


@pytest.mark.criterion("AC-309")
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
