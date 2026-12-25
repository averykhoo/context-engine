"""The subjects of the commits the engine titles itself (CE-351): what changed, in words, at most
`commit.TITLE_MAX` characters, and never read as a task's own commit."""

import subprocess

import pytest

from context_engine import commit as C
from context_engine import subject as SUB
from context_engine.errors import Refusal
from context_engine.working import Engine

from test_commit import mrepo, run, start  # noqa: F401
from conftest import ASK_BODY

S = "2026-12-24b"


def op(name, rid, *fields):
    return {"session": S, "op": name, "id": rid, "path": "ledger.md" if rid[:2] == "20" else f"{rid}.md", "fields": list(fields)}


def said(*ops, titles=lambda p: f"About {p[:-3]}", **kw):
    return C.message(list(ops), S, None, title_of=titles, **kw)


REPLACED, SUCCESSOR = ("decision_status", "status", "superseded_by"), ("supersedes",)


@pytest.mark.criterion("AC-312")
@pytest.mark.parametrize("ops, want", [
    ([op("new", "DEC-481")], "Record DEC-481: About DEC-481"),
    ([op("amend", "DEC-470")], "Amend DEC-470: About DEC-470"),
    ([op("confirm", "US-3")], "Confirm US-3: About US-3"),
    ([op("retire", "US-26", "story_status", "body")], "Retire US-26: About US-26"),
    ([op("retire", "US-29", *SUCCESSOR), op("retire", "US-26", "story_status", "superseded_by")], "Retire US-26: About US-26"),
    ([op("supersede", "DEC-306", *REPLACED), op("supersede", "DEC-490", *SUCCESSOR)], "Supersede DEC-306 with DEC-490: About DEC-490"),
    ([op("supersede", "DEC-306", *REPLACED)], "Supersede DEC-306: About DEC-306"),
    ([op("new", "DEC-478"), op("ask.answer", "ASK-77")], "Record DEC-478, answering ASK-77: About DEC-478"),
    ([op("new", "ASK-77"), op("new", "DEC-478"), op("ask.answer", "ASK-77")], "Record DEC-478, answering ASK-77: About DEC-478"),
    ([op("new", "DEC-478"), op("ask.decide", "ASK-77"), op("ask.decide", S)], "Record DEC-478, deciding ASK-77: About DEC-478"),
    ([op("ask.answer", "ASK-7"), op("ask.answer", S, "granted")], "Answer ASK-7: About ASK-7"),
    ([op("new", "ASK-7"), op("ask.answer", "ASK-7"), op("ask.answer", S, "granted")], "Answer ASK-7: About ASK-7"),
    ([op("ask.comment", "ASK-69")], "Owner's words on ASK-69: About ASK-69"),
    ([op("new", f"DEC-{n}") for n in range(482, 491)], "Record DEC-482..490 (9): About DEC-482"),
    ([op("new", f"DEC-{n}") for n in range(400, 440, 3)], "Record DEC-400 (+13 more): About DEC-400"),
    ([op("new", "SAID-40"), op("new", "US-37"), op("new", "SAID-41")], "Record SAID-40..41, US-37 (3): About SAID-40"),
    ([op("new", "DEC-491"), op("amend", "DEC-470")], "Record DEC-491, amend DEC-470: About DEC-491"),
    ([op("new", "DEC-491"), op("amend", "DEC-491"), op("comment", "CE-1")], "Record DEC-491: About DEC-491"),
    ([op("touch", "CE-1"), op("comment", "CE-2")], "Records: touch CE-1, comment CE-2"),
])
def test_a_subject_says_what_changed(ops, want):
    msg = said(*ops)
    assert msg.splitlines()[0] == want, msg
    assert Engine.leading_ids(want) == []  # `CE-n: what changed` is a task's own commit
    if len({(o["op"], o["id"]) for o in ops}) > 1 and not want.startswith("Records:"):
        assert all(f"{o['op']} {o['id']}" in msg for o in ops) or "more)" in msg, msg  # what the title leaves out, `Ops:` names


@pytest.mark.criterion("AC-312")
@pytest.mark.parametrize("title", ["word " * 40, "x" * 200, "two\nlines\x1b[1m and a \ttab " + "and more " * 9])
def test_a_long_or_odd_title_stays_one_short_line(title):
    got = SUB.subject([op("new", "DEC-1")], lambda p: title, C.TITLE_MAX)
    assert got.startswith("Record DEC-1: ") and got.endswith("...") and len(got) <= C.TITLE_MAX and got.isprintable(), got


@pytest.mark.criterion("AC-312")
def test_the_subject_names_this_sessions_records_and_the_body_whose_else(mrepo):
    theirs = {**op("new", "DEC-8"), "session": "2026-12-24a"}
    msg = said(theirs, op("new", "DEC-9"))
    assert msg.startswith("Record DEC-9: About DEC-9\n") and "Also carries 1 op log line left uncommitted by session 2026-12-24a" in msg, msg


def flush(root):
    """What the plugin's hook does at the end of a turn (CE-363)."""
    Engine(root).store.flush_waiting()


def last(root, fmt="%s"):
    return subprocess.run(["git", "log", "-1", f"--format={fmt}"], cwd=root, capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def close(root, c, first="filed the parser task", **kw):
    return run(root, "session_close", c, **{"rows": "none", "summary": [first, "and more"], "guards": "gate 3 passed", "read": "board", **kw})


@pytest.mark.criterion("AC-312")
def test_the_engines_own_commits_are_titled_from_what_they_hold(mrepo):
    c = start(mrepo)
    run(mrepo, "record_new", c, kind="decision", title="Keep the parser", body="Owner words.", fields={"actor": "owner", "decision_status": "BUILT"})
    flush(mrepo)
    assert last(mrepo) == "Record DEC-1: Keep the parser"
    run(mrepo, "ask_new", c, title="May I push?", answered="yes, this once", grant=True)
    flush(mrepo)
    assert last(mrepo) == "Answer ASK-1: May I push?" and S[:2] not in last(mrepo), last(mrepo)
    run(mrepo, "baton_add", c, step="Run the gate", why="no time")
    assert last(mrepo) == "Baton BTN-1: Run the gate"
    run(mrepo, "banner_set", c, text="- Where things stand.\n- More.", seen=run(mrepo, "banner_show", c)[1].split()[3])
    assert last(mrepo) == "Banner: Where things stand."
    dead = start(mrepo)
    run(mrepo, "session_abandon", c, key=dead.session, force=True)
    assert last(mrepo) == f"Abandon {dead.session}"
    long = "built the parser, the lexer and the printer, and reviewed each of the three twice"
    close(mrepo, c, long, summary=[long, 'ASK-1 granted: "yes, this once"'])
    title, body = last(mrepo), last(mrepo, "%b")
    assert title.startswith(f"Close {c.session}: built the parser,") and title.endswith("...") and len(title) <= C.TITLE_MAX, title
    assert body.startswith(f"Ops: session.close {c.session}"), body  # `_ci_green_stop` finds the close's commit by it


@pytest.mark.criterion("AC-312")
def test_a_pause_is_titled_by_what_it_deferred(mrepo):
    c = start(mrepo)
    run(mrepo, "pause_open", c, in_flight="half done", resume="finish it")
    run(mrepo, "session_pause", c, rows="none", deferred="the gate")
    assert last(mrepo) == f"Pause {c.session}: the gate" and f"session.pause {c.session}" in last(mrepo, "%b")


@pytest.mark.criterion("AC-312")
def test_a_refused_close_titles_nothing_after_it(mrepo):
    c = start(mrepo)
    run(mrepo, "ask_new", c, title="Which way?", body=ASK_BODY)
    e = Engine(mrepo)
    with pytest.raises(Refusal, match="asked"):
        with e.store.batch():
            try:
                e.session_close(c.session, actor=c.actor, rows="none", summary=["never said"], receipts={"guards": "gate 3 passed", "read": "board"})
            finally:
                assert e.store.commit_title is None
    run(mrepo, "record_new", c, kind="decision", title="Kept", body="Owner words.", fields={"actor": "owner", "decision_status": "BUILT"})
    flush(mrepo)
    assert last(mrepo) == "Record DEC-1: Kept"


@pytest.mark.criterion("AC-312")
def test_a_title_that_cannot_be_read_falls_back_to_the_list(tmp_path):
    (tmp_path / "bad.md").write_text("---\nid: [\n---\n", encoding="utf-8")
    (tmp_path / "none.md").write_text("---\nid: DEC-1\n---\n", encoding="utf-8")
    assert [C._title(tmp_path / n) for n in ("bad.md", "none.md", "gone.md")] == ["", "", ""]
    msg = said(op("new", "DEC-1"), op("ask.answer", "ASK-1"), titles=lambda p: C._title(tmp_path / p))
    assert msg.splitlines()[0] == "Records: new DEC-1, ask.answer ASK-1" and "Ops:" not in msg, msg
