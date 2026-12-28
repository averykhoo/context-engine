"""Working state: session keys and the ledger, the board, owner questions, batons and pauses,
the banner, orient() and the working-state guards (CE-2, AC-10 to AC-17)."""

import copy
import dataclasses
import datetime as dt
import json
import os
import re
import shlex
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from context_engine import __version__
from context_engine import bootstrap as K
from context_engine import ledger as L
from context_engine import guards as G
from context_engine import okf
from context_engine import ops
from context_engine import usage as U
from context_engine.cli import main
from context_engine.config import from_dict
from context_engine.errors import Refusal
from context_engine.guards import ask_options
from context_engine.working import Engine, status_paths

import test_usage as T
from conftest import ASK_BODY, _pause_record, _toml

ACTOR = "claude-code/test"
TODAY = dt.date(2026, 10, 8)
BOARD_TYPES = {"created": "date", "moved": "key", "updated": "key", "closed": "key", "deps": "list", "labels": "list", "last_asked": "key", "blocks": "list"}
STATES = {"state": ["open", "closed"], "pri": ["NOW", "NEXT", "LATER", "SOMEDAY"]}
CONFIG = {
    "engine": {"oplog": "ops.jsonl", "lockfile": ".context/engine.lock"},
    "kinds": {
        "task": {"type": "Task", "prefix": "CE", "dir": "tasks", "mode": "replaced", "required": ["title", "pri", "state", "created"], "enums": STATES, "types": BOARD_TYPES},
        "question": {"type": "Question", "prefix": "ASK", "dir": "tasks", "mode": "replaced", "required": ["title", "pri", "state", "created"], "enums": STATES, "types": BOARD_TYPES},
        "decision": {"type": "Decision", "prefix": "DEC", "dir": "decisions", "mode": "append-only", "required": ["title", "actor", "decided", "session", "decision_status"], "enums": {"decision_status": ["PROVISIONAL", "BUILT", "ACCEPTED", "SUPERSEDED"]}, "types": {"decided": "date", "session": "key"}},
        "baton": {"type": "Baton", "prefix": "BTN", "dir": "working", "mode": "stamped", "required": ["title", "session", "state"], "enums": {"state": ["open", "done", "expired"]}, "types": {"session": "key"}},
        "pause": {"type": "Pause", "prefix": "PAU", "dir": "working", "mode": "stamped", "required": ["title", "session", "state", "branch", "resume_step"], "enums": {"state": ["open", "done", "expired"]}, "types": {"session": "key", "uncommitted": "list"}},
    },
    "working": {
        "ledger": "ledger.md",
        "handoff": "HANDOFF.md",
        "board": ["task", "question"],
        "task": "task",
        "question": "question",
        "decision": "decision",
        "baton": "baton",
        "pause": "pause",
        "orient_max_bytes": 4000,
    },
    "guards": {"off": ["G-D9"]},  # a fixture's numbers are not tuned, so they carry no provenance
}
LEDGER = """# Session ledger

Newest first.

---

## 2026-10-07b · kind: close

- **rows:** CE-1 (created)
- **receipts:**
  - guards: gate 3 passed
  - read: board only
  - banner: set
- **summary** (the owner digest):
  - did things
- **Still owed:**
  - nothing

---

## 2026-10-07a · kind: close

- **rows:** none
- **receipts:**
  - guards: gate 3 passed
  - read: board only
- **summary** (the owner digest):
  - founding
- **Still owed:**
  - nothing
"""
NOTE = "# HANDOFF\n\n## Banner ({key})\n\n- The banner says where things stand.\n\n## Board\n\n| a | b |\n"
FRAMEWORK = ".".join(__version__.split(".")[:2])  # the framework version this engine implements (DEC-23)


@pytest.fixture
def eng(tmp_path):
    (tmp_path / "context.toml").write_text(_toml(CONFIG), encoding="utf-8")
    (tmp_path / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text(f"# contract\n\nframework: {FRAMEWORK}\n", encoding="utf-8")
    return Engine(tmp_path, today=lambda: TODAY)


def started(eng):
    return eng.session_start(actor=ACTOR)


def kw(key):
    return {"session": key, "actor": ACTOR}


def receipts(**extra):
    return {"guards": "gate 3 passed", "read": "board only", **extra}


def task(eng, key, title="A task", pri="LATER", **extra):
    return eng.new("task", title, pri=pri, **kw(key), **extra)


# -- session keys (AC-10) ---------------------------------------------------------------


@pytest.mark.parametrize(
    "newest, today, expect",
    [(None, "2026-10-08", "2026-10-08a"), ("2026-10-07c", "2026-10-08", "2026-10-08a"), ("2026-10-08c", "2026-10-08", "2026-10-08d"), ("2026-10-08z", "2026-10-08", "2026-10-08aa"), ("2026-10-09a", "2026-10-08", "2026-10-09b")],
)
def test_next_key_restarts_each_day_and_counts_letters_past_z(newest, today, expect):
    assert L.next_key(newest, dt.date.fromisoformat(today)) == expect


@pytest.mark.criterion("AC-10")
def test_start_mints_one_letter_past_the_newer_of_ledger_and_banner_and_writes_a_stub(eng):
    (eng.root / "HANDOFF.md").write_text(NOTE.format(key="2026-10-08b"), encoding="utf-8")  # banner ahead of the ledger
    key = started(eng)
    assert key == "2026-10-08c"
    led = eng.read_ledger()
    assert (led.entries[0].key, led.entries[0].kind) == ("2026-10-08c", "open")
    assert ACTOR in led.entries[0].field("opened")
    assert [e.key for e in led.entries[1:]] == ["2026-10-07b", "2026-10-07a"]  # older entries untouched
    assert started(eng) == "2026-10-08d"  # the stub itself reserves its key


@pytest.mark.criterion("AC-10")
def test_two_concurrent_starts_get_different_keys(eng, workers):
    workers(eng.root, [["start", "3", f"w{i}"] for i in range(4)])
    keys = [e.key for e in eng.read_ledger().entries if e.kind == "open"]
    assert len(keys) == 12 and len(set(keys)) == 12


# -- close and pause (AC-11) -------------------------------------------------------------


@pytest.mark.criterion("AC-11")
def test_close_finalises_the_stub_with_its_receipts(eng):
    key = started(eng)
    eng.session_close(key, actor=ACTOR, rows="`CE-1` (closed)", summary=["built it"], receipts=receipts(), owed=["a push"])
    entry = eng.read_ledger().get(key)
    assert entry.kind == "close"
    assert entry.field("rows") == "`CE-1` (closed)"
    assert entry.receipt("guards") == "gate 3 passed"
    assert entry.receipt("read") is None and entry.receipt("banner") is None, "CE-392: they left the entry"
    assert entry.field("used") == "not measured (no-session-id)"
    assert "  - a push" in entry.text
    assert len([e for e in eng.read_ledger().entries if e.key == key]) == 1
    with pytest.raises(Refusal, match="already `kind: close`"):
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())


@pytest.mark.criterion("AC-11")
@pytest.mark.parametrize(
    "change, match",
    [
        ({"receipts": {"read": "board only"}}, "no `guards` receipt"),
        ({"summary": [f"line {i}" for i in range(8)]}, "8 lines"),
        ({"summary": []}, "0 lines"),
        ({"rows": " ", "receipts": {}}, "no `guards` receipt"),
    ],
)
def test_close_refuses_a_malformed_receipt_and_leaves_the_stub(eng, change, match):
    key = started(eng)
    args = {"rows": "CE-1", "summary": ["did it"], "receipts": receipts(), **change}
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match=match):
        eng.session_close(key, actor=ACTOR, **args)
    assert (eng.root / "ledger.md").read_bytes() == before


@pytest.mark.criterion("AC-11")
def test_close_refuses_without_a_stub(eng):
    with pytest.raises(Refusal, match="no entry for 2026-10-08q"):
        eng.session_close("2026-10-08q", actor=ACTOR, rows="x", summary=["y"], receipts=receipts())


# -- a follow-up session (CE-84, DEC-45) ------------------------------------------------------


@pytest.mark.criterion("AC-123")
def test_a_follow_up_session_names_the_closed_one_and_never_reopens_it(eng, capsys):
    """CE-84: work found wanting after a close goes to a new session that says which one it
    follows: its stub, its close and orient name it, and the closed entry is never written to."""
    closed = eng.read_ledger().get("2026-10-07b").text
    base = ["--root", str(eng.root), "--actor", ACTOR]
    assert main([*base, "session", "start", "--follows", "2026-10-07b"]) == 0, capsys.readouterr().err
    out = capsys.readouterr().out
    key = out.split()[1]
    assert "follows 2026-10-07b" in out, out
    led = eng.read_ledger()
    assert led.get(key).kind == "open" and led.get(key).field("follows") == "2026-10-07b"
    assert led.get("2026-10-07b").kind == "close" and led.get("2026-10-07b").text == closed  # never reopened
    text = eng.orient(key)
    assert "## Follows 2026-10-07b: what it closed with" in text, text
    assert "- rows: CE-1 (created)\n- digest: did things\n- still owed: nothing" in text
    other = eng.session_start(actor=ACTOR)  # another session sees the follow-up for what it is
    assert f"- {key}, opened " in eng.orient(other) and "; follows 2026-10-07b" in eng.orient(other)
    assert "## Follows" not in eng.orient(other)
    eng.session_close(key, actor=ACTOR, rows="`CE-1` (fixed)", summary=["fixed what 2026-10-07b left"], receipts=receipts())
    entry = eng.read_ledger().get(key)
    assert entry.kind == "close" and entry.field("follows") == "2026-10-07b" and entry.field("rows") == "`CE-1` (fixed)"
    assert eng.read_ledger().get("2026-10-07b").text == closed
    _pause_record(eng, other)
    eng.session_pause(other, actor=ACTOR, rows="x", deferred="y")
    assert eng.read_ledger().get(other).field("follows") is None  # only a follow-up carries it


def test_a_write_under_a_closed_key_is_refused_and_names_the_open_session(eng):
    """CE-310: a write under a closed session's key would attribute records to a session that is
    over; the refusal names the caller's own open session, and writes nothing."""
    own = eng.session_start(actor=ACTOR)
    before = eng.read_ledger().render()
    with pytest.raises(Refusal, match="session 2026-10-07b is closed") as e:
        eng.new("task", "Never filed", pri="LATER", session="2026-10-07b", actor=ACTOR)  # accepted before CE-310
    assert f"your own open session is {own}" in e.value.remedy, e.value.remedy
    with pytest.raises(Refusal, match="is closed"):
        eng.session_touch(session="2026-10-07b", actor=ACTOR)
    assert eng.read_ledger().render() == before
    assert not [r for r in eng.store.heads("task") if r.doc.get("title") == "Never filed"]
    # the legit flows keep working: reads, the open session's own writes, a follow-up of the closed one
    assert eng.orient("2026-10-07b")
    eng.session_touch(session=own, actor=ACTOR)
    followup = eng.session_start(actor=ACTOR, follows="2026-10-07b")
    eng.session_close(followup, actor=ACTOR, rows="none", summary=["x"], receipts=receipts())
    eng.session_close(own, actor=ACTOR, rows="none", summary=["x"], receipts=receipts())
    with pytest.raises(Refusal, match="is closed") as e:
        eng.session_touch(session=followup, actor=ACTOR)
    assert "none of yours is open" in e.value.remedy and f"--follows {followup}" in e.value.remedy


def test_the_closed_key_remedy_never_calls_another_actors_session_yours(eng):
    """CE-310: only an exact match on the actor is "your own"; claude-code/test-5 is not claude-code/test."""
    other = eng.session_start(actor=ACTOR + "-5")
    with pytest.raises(Refusal, match="is closed") as e:
        eng.new("task", "Never filed", pri="LATER", session="2026-10-07b", actor=ACTOR)
    assert "your own open session" not in e.value.remedy and "none of yours is open" in e.value.remedy, e.value.remedy
    assert other in e.value.remedy and "another actor's" in e.value.remedy


def test_commit_works_under_the_just_closed_key_but_amend_and_correct_do_not(eng):
    """CE-310: the clean close commits (step 7) after `session close`; amend
    and correct are writes like any other and are refused under a closed key.
    The record is an owner decision, which amend and correct accept under an open
    key, so only the closed-key check can refuse them."""
    _repo(eng.root)
    key = started(eng)
    rid = eng.record_new("decision", "A call", "Words.", {"actor": "owner"}, **kw(key)).id
    eng.session_close(key, actor=ACTOR, rows="none", summary=["x"], receipts=receipts())
    (eng.root / "notes.md").write_text("note", encoding="utf-8")
    assert "committed" in eng.commit(["notes.md"], "notes", **kw(key))
    live = started(eng)
    with pytest.raises(Refusal, match="is closed"):
        eng.amend(rid, "late words", speaker="owner", **kw(key))
    with pytest.raises(Refusal, match="is closed"):
        eng.correct(rid, "Words", " [x]", **kw(key))
    eng.session_touch(session=live, actor=ACTOR)


@pytest.mark.criterion("AC-123")
def test_follows_lines_join_a_wrapped_digest_line():
    """CE-84: orient's follow-up part reads the closed entry's items whole, though the ledger
    wraps them at 100 columns."""
    long = "a digest line long enough that the ledger wraps it onto a second line, " * 2
    text = L.render_close("2026-10-07c", "CE-1 (fixed)", {"guards": "g", "read": "r"}, [long.strip(), "short"], ["owed " + long.strip()])
    assert "\n    " in text  # it did wrap
    entry = L.Entry("2026-10-07c", "close", text)
    assert L.items(entry, "summary") == [long.strip(), "short"] and L.items(entry, "Still owed") == ["owed " + long.strip()]


@pytest.mark.criterion("AC-123")
def test_a_paused_follow_up_keeps_its_follows_line(eng):
    key = eng.session_start(actor=ACTOR, follows="2026-10-07a")
    _pause_record(eng, key)
    eng.session_pause(key, actor=ACTOR, rows="x", deferred="y")
    assert eng.read_ledger().get(key).field("follows") == "2026-10-07a"


def test_session_pause_refuses_a_session_with_no_pause_record(eng):
    """CE-293: a pause with no open record of its own can be neither resumed nor closed nor followed,
    so it is refused before anything is written."""
    key = started(eng)
    other = started(eng)
    _pause_record(eng, other)  # another session's open record does not count
    resumed = _pause_record(eng, key)
    eng.pause_resume(resumed.id, **kw(other))  # nor does its own, once resumed
    assert eng.store.get(resumed.id).doc.get("state") != "open"
    before = ((eng.root / "ledger.md").read_bytes(), (eng.root / "ops.jsonl").read_bytes())
    with pytest.raises(Refusal, match="no open pause record of its own") as exc:
        eng.session_pause(key, actor=ACTOR, rows="x", deferred="y")
    assert "pause open" in exc.value.remedy
    assert ((eng.root / "ledger.md").read_bytes(), (eng.root / "ops.jsonl").read_bytes()) == before
    _pause_record(eng, key)
    eng.session_pause(key, actor=ACTOR, rows="x", deferred="y")
    assert eng.read_ledger().get(key).kind == "pause"


def _paused(e) -> str:
    key = e.session_start(actor=ACTOR)
    _pause_record(e, key)
    return e.session_pause(key, actor=ACTOR, rows="x", deferred="y")


def _abandoned(e) -> str:
    """A session abandoned by another one, its key returned (the `abandoned` case below)."""
    dead = e.session_start(actor=ACTOR)
    e.session_abandon(dead, force=True, **kw(e.session_start(actor=ACTOR)))
    return dead


@pytest.mark.criterion("AC-123")
@pytest.mark.parametrize("make, follows, says, remedy", [
    (lambda e: None, "2026-09-01a", "the ledger has no session 2026-09-01a to follow",
     "pass the key of a closed session, as its `## <key> · kind: close` heading in ledger.md shows it"),
    (lambda e: e.session_start(actor=ACTOR), "", "session {k} is `kind: open`, not closed, so there is nothing to follow up",
     "it is still open: work in it if it is yours, or wait for its close"),
    (_paused, "2026-10-08a",
     "session {k} is `kind: pause`, not closed, so there is nothing to follow up",
     "resume its pause record instead (`pause resume <id>`, orient lists it)"),
    (_abandoned, "", "session {k} is `kind: abandoned`, not closed, so there is nothing to follow up",
     "its unfinished work is in the baton it was abandoned with: do that baton"),
], ids=["missing", "open", "pause", "abandoned"])
def test_session_start_refuses_to_follow_a_session_that_is_not_closed(eng, make, follows, says, remedy):
    """CE-84: only a closed session is followed up; an open one is worked in, a paused one
    resumed, an abandoned one's baton done. The refusal writes nothing: no stub, no key minted.
    CE-165: each kind's reason and remedy, exactly."""
    made = make(eng)
    follows = follows or made
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal) as r:
        eng.session_start(actor=ACTOR, follows=follows)
    assert r.value.message == says.format(k=follows)
    assert r.value.remedy == remedy
    assert (eng.root / "ledger.md").read_bytes() == before


@pytest.mark.criterion("AC-185")
def test_a_session_that_continues_the_conversation_links_back_and_orient_reads_the_thread(eng, capsys):
    """CE-195, DEC-163: the owner replies after an eager close; the next session says which one
    it continues, so the back-and-forth reads as one thread, and the closed entry is never touched."""
    closed = eng.read_ledger().get("2026-10-07b").text
    base = ["--root", str(eng.root), "--actor", ACTOR]
    assert main([*base, "session", "start", "--continues", "2026-10-07b"]) == 0, capsys.readouterr().err
    out = capsys.readouterr().out
    key = out.split()[1]
    assert "; continues 2026-10-07b)" in out, out
    assert eng.read_ledger().get(key).field("continues") == "2026-10-07b" and eng.read_ledger().get(key).field("follows") is None
    eng.session_close(key, actor=ACTOR, rows="none", summary=["answered the reply"], receipts=receipts())
    assert eng.read_ledger().get(key).field("continues") == "2026-10-07b" and eng.read_ledger().get("2026-10-07b").text == closed
    nxt = eng.session_start(actor=ACTOR, continues=key)
    text = eng.orient(nxt)
    assert f"## Continues {key}: what it closed with\n- thread: 2026-10-07b > {key} > {nxt}\n- rows: none\n- digest: answered the reply\n- still owed: nothing\n" in text, text
    assert "## Last close" not in text  # the link already shows that close
    other = started(eng)
    seen = eng.orient(other)
    assert f"- {nxt}, opened " in seen and f"; continues {key}" in seen, seen
    assert f"## Last close {key}: what it closed with\n- thread: 2026-10-07b > {key}\n- rows: none\n" in seen, seen
    _pause_record(eng, nxt)
    eng.session_pause(nxt, actor=ACTOR, rows="x", deferred="y")
    assert eng.read_ledger().get(nxt).field("continues") == key  # a pause keeps the link
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match="a session links back to one closed session"):
        eng.session_start(actor=ACTOR, follows=key, continues=key)
    with pytest.raises(Refusal, match=re.escape(f"session {nxt} is `kind: pause`, not closed, so there is nothing to continue")):
        eng.session_start(actor=ACTOR, continues=nxt)
    with pytest.raises(Refusal, match="the ledger has no session 2026-09-01a to continue"):
        eng.session_start(actor=ACTOR, continues="2026-09-01a")
    assert (eng.root / "ledger.md").read_bytes() == before  # a refused start writes nothing
    with pytest.raises(SystemExit):
        main([*base, "session", "start", "--continues", key, "--follows", key])  # the CLI takes one link or none


@pytest.mark.criterion("AC-185")
def test_orient_shows_the_last_close_so_the_banner_need_not_repeat_it(eng):
    """CE-195, DEC-163: the newest close's rows, digest and still-owed lines are read from the
    ledger, by the hook's keyless orient too, instead of being copied into the banner."""
    part = "## Last close 2026-10-07b: what it closed with\n- rows: CE-1 (created)\n- digest: did things\n- still owed: nothing\n"
    assert part in eng.orient(None)
    key = started(eng)
    assert part in eng.orient(key)
    eng.session_close(key, actor=ACTOR, rows="`CE-1` (moved)", summary=["one", "two"], receipts=receipts(), owed=["an answer"])
    assert f"## Last close {key}: what it closed with\n- rows: `CE-1` (moved)\n- digest: one\n- digest: two\n- still owed: an answer\n" in eng.orient(None)


@pytest.mark.criterion("AC-185")
def test_a_banner_that_fit_orient_before_the_last_close_part_still_fits_whole(eng):
    """CE-195 (verify-1 D1): the banner holds durable lines only, so the `Last close` part, a copy
    of a ledger entry that is whole in the ledger, is served after it and cut first; served
    before it, it cut 19 durable owner rules out of adhoc's orient."""
    key = started(eng)
    digest = [f"step {i} " + "d" * 100 for i in range(7)]
    eng.session_close(key, actor=ACTOR, rows="none", summary=digest, receipts=receipts())
    out = eng.orient(None)
    part = out.split(f"## Last close {key}: what it closed with\n", 1)[1].split("\n## ", 1)[0]
    assert len(out.encode("utf-8")) <= eng.w.orient_max_bytes and "[cut at" not in out  # the fixture fits whole
    room = eng.w.orient_max_bytes - len(out.encode("utf-8")) + len(part.encode("utf-8")) - 200  # past the cap only with the whole part
    banner = "\n".join(f"- durable rule {i:02}: " + "r" * 40 for i in range(room // 60))
    (eng.root / "HANDOFF.md").write_text(NOTE.replace("- The banner says where things stand.", banner).format(key=key), encoding="utf-8")
    out = eng.orient(None)
    assert len(out.encode("utf-8")) <= eng.w.orient_max_bytes
    shown = out.split(f"## Banner ({key})\n", 1)[1].split("\n## ", 1)[0]
    assert shown == banner + "\n", "a banner that fits without the Last close part is shown whole"
    assert f"[cut at the orient cap; the rest: the `## {key}` entry in ledger.md]" in out, out
    assert out.count("[cut at") == 1, "only the Last close part is cut"
    assert f"- digest: {digest[0]}\n" in out, "the part keeps its leading lines"
    # a banner that leaves less than the part's heading and cut note free (adhoc's left 33 bytes):
    # the part gives way whole, and orient is what it was before the part existed
    cap, size = eng.w.orient_max_bytes, len(out.encode("utf-8"))
    section = f"\n## Last close {key}: what it closed with\n" + out.split(f"## Last close {key}: what it closed with\n", 1)[1].split("\n## ", 1)[0]
    want = cap - 10 - (size - len(section.encode("utf-8")) - len(banner.encode("utf-8")))  # orient without the part: 10 bytes short of the cap
    lines = [f"- durable rule {i:02}: " + "r" * 40 for i in range(want // 60)]
    lines[-1] += "r" * (want - len("\n".join(lines)))
    banner = "\n".join(lines)
    (eng.root / "HANDOFF.md").write_text(NOTE.replace("- The banner says where things stand.", banner).format(key=key), encoding="utf-8")
    out = eng.orient(None)
    assert len(out.encode("utf-8")) == cap - 10 and "[cut at" not in out, out
    assert out.split(f"## Banner ({key})\n", 1)[1].split("\n## ", 1)[0] == banner + "\n"
    assert "## Last close" not in out, "the past digest, whole in the ledger, gives way to the banner"


# -- the task set the owner named at intake (CE-112) ---------------------------------------------


@pytest.mark.criterion("AC-155")
def test_session_tasks_names_the_owners_tasks_in_the_stub_and_says_which_are_open(eng, capsys):
    """CE-112 (adhoc AAR entry 17b): "every task asked for is done" was judged from memory; the
    set is now named at intake in the stub, and the reply and orient say which are still open."""
    key = started(eng)
    one, two = task(eng, key, "One").id, task(eng, key, "Two").id
    assert eng.session_tasks([], **kw(key)).startswith(f"no tasks named for {key}")
    out = eng.session_tasks([one], **kw(key))
    assert out == f"{key} tasks: {one} (open); 1 of 1 still open ({one}): close the session when every one is closed", out
    eng.session_tasks([two, one], **kw(key))  # a union, first-named first, never a duplicate
    assert eng.read_ledger().get(key).field(L.TASKS) == f"{one}, {two}"
    assert eng.read_ledger().get(key).text.count(f"- **{L.TASKS}:**") == 1
    text = eng.orient(key)
    assert f"## Tasks the owner asked for: close when every one is closed\n- {one}: open\n- {two}: open\n- 2 of 2 still open" in text, text
    other = started(eng)
    assert "Tasks the owner asked for" not in eng.orient(other)  # only the session that named them
    eng.close(one, msg="done", **kw(key))
    eng.close(two, msg="done", **kw(key))
    assert eng.session_tasks([], **kw(key)).endswith("every named task is closed: do the clean close now (close eagerly)")
    assert "- every one is closed: do the clean close now" in eng.orient(key)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    assert main([*base, "session", "tasks"]) == 0, capsys.readouterr().err
    assert capsys.readouterr().out.startswith(f"{key} tasks: {one} (closed), {two} (closed);")


@pytest.mark.criterion("AC-155")
@pytest.mark.parametrize("ids, says", [
    (["CE-99"], "no record CE-99"),
    (["DEC-1"], "DEC-1 is a decision, not a board item"),
    (["XYZ-1"], "no record kind has ids like 'XYZ-1'"),
])
def test_session_tasks_refuses_an_id_that_is_no_board_item_and_writes_nothing(eng, ids, says):
    key = started(eng)
    task(eng, key, "One")
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match=re.escape(says)):
        eng.session_tasks(["CE-1", *ids], **kw(key))
    assert (eng.root / "ledger.md").read_bytes() == before


@pytest.mark.criterion("AC-155")
def test_session_tasks_refuses_a_board_id_its_line_would_not_read_back(tmp_path):
    """CE-112 review: the `tasks:` line is parsed with ID_RE (capital letters, hyphen, digits); a
    board prefix of another form would be written, then silently dropped by the close and G-W6.
    Config load refuses such a prefix since CE-56, so the engine is given the edited config: the
    write-time refusal stays the second line."""
    e = _odd_prefix_engine(tmp_path / "odd", "task", "Task")
    key = started(e)
    rid = task(e, key, "One").id
    assert rid == "Task-1"
    before = (e.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match=re.escape("Task-1 is not read back from a `tasks:` line")):
        e.session_tasks([rid], **kw(key))
    assert (e.root / "ledger.md").read_bytes() == before


@pytest.mark.criterion("AC-155")
def test_session_tasks_refuses_a_session_with_no_open_stub(eng):
    key = started(eng)
    task(eng, key, "One")
    eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    with pytest.raises(Refusal, match=f"session {key} is closed"):
        eng.session_tasks(["CE-1"], **kw(key))


@pytest.mark.criterion("AC-156")
def test_close_refuses_rows_that_do_not_say_how_a_named_task_ended(eng):
    """CE-112: a close names every task the owner asked for in its rows, done or not, and keeps
    the `tasks:` line; a pause keeps it too."""
    key = started(eng)
    one, two = task(eng, key, "One").id, task(eng, key, "Two").id
    eng.session_tasks([one, two], **kw(key))
    eng.close(one, msg="done", **kw(key))
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match=re.escape(f"the rows do not say how {two} ended, which the owner asked for")):
        eng.session_close(key, actor=ACTOR, rows=f"{one} (closed); CE-22 (new)", summary=["y"], receipts=receipts())
    assert (eng.root / "ledger.md").read_bytes() == before
    out = eng.session_close(key, actor=ACTOR, rows=f"{one} (closed); {two} (open: waits on the owner)", summary=["y"], receipts=receipts())
    assert f"; the owner's named tasks still open: {two} (the rows say how each ended; the digest should too); WARNING: G-W5 is red until NOW is refilled: " in out, out  # CE-191: the tasks sit at LATER
    entry = eng.read_ledger().get(key)
    assert entry.kind == "close" and entry.field(L.TASKS) == f"{one}, {two}"
    assert guards(eng, "G-W6") == []
    paused = started(eng)
    eng.session_tasks([one], **kw(paused))
    _pause_record(eng, paused)
    eng.session_pause(paused, actor=ACTOR, rows="x", deferred="y")
    assert eng.read_ledger().get(paused).field(L.TASKS) == one


@pytest.mark.criterion("AC-156")
def test_lint_g_w6_fails_a_newest_close_whose_rows_miss_a_named_task(eng):
    path = eng.root / "ledger.md"
    path.write_text(LEDGER.replace("- **rows:** CE-1 (created)\n", "- **tasks:** CE-1, CE-4\n- **rows:** CE-1 (created)\n", 1), encoding="utf-8")
    assert [f.message for f in guards(eng, "G-W6")] == [
        "the newest close (2026-10-07b) names CE-4 in its `tasks:` line (what the owner asked for) but not in its `rows:` line"]
    path.write_text(LEDGER.replace("- **rows:** CE-1 (created)\n", "- **tasks:** CE-1, CE-4\n- **rows:** CE-1 (created); CE-4 (open)\n", 1), encoding="utf-8")
    assert guards(eng, "G-W6") == []


@pytest.mark.criterion("AC-11")
def test_close_refuses_until_next_tier_questions_are_named_as_asked(eng):
    key = started(eng)
    q = eng.ask_new("Pick a colour?", body=ASK_BODY, pri="NEXT", **kw(key))
    with pytest.raises(Refusal, match=f"does not name {q.id}"):
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(asked="none"))
    eng.ask_raised([q.id], **kw(key))
    assert q.id in eng.read_ledger().get(key).field("asked")
    eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    assert eng.read_ledger().get(key).receipt("asked") == q.id  # carried from the stub


ADHOC = "none raised: {q} still to be raised in chat (the closer is a subagent and cannot reach the owner)"  # CE-266: adhoc-microphone-array's 2026-11-27c receipt


@pytest.mark.criterion("AC-11")
@pytest.mark.parametrize(
    "text, expect",
    [
        ("ASK-1, ASK-2", ["ASK-1", "ASK-2"]),
        ("ASK-43, ASK-42", ["ASK-43", "ASK-42"]),
        ("ASK-1 and ASK-2 raised in chat", ["ASK-1", "ASK-2"]),
        ("ASK-6 raised in chat", ["ASK-6"]),
        ("ASK-110 raised in the final reply (overdue; the owner was away)", ["ASK-110"]),
        ("ASK-1, ASK-2 raised; ASK-1 answered, ASK-2 still open", ["ASK-1", "ASK-2"]),
        ("ASK-1 raised; ASK-2 not raised", ["ASK-1"]),
        ("ASK-1, ASK-1", ["ASK-1"]),
        ("ASK-109 (context given), ASK-110", ["ASK-109", "ASK-110"]),  # audio-workspace 2026-11-08c
        ("ASK-48..ASK-53 raised in chat", ["ASK-48", "ASK-53"]),  # audio-workspace-demo 2026-10-20d
        ("ASK-97..ASK-106", ["ASK-97", "ASK-106"]),  # 2026-11-05a
        ("ASK-1 (raised), ASK-2 (context given) ASK-3", ["ASK-1", "ASK-2", "ASK-3"]),
        ("ASK-1 not raised", ["ASK-1"]),  # an opening id counts whatever follows it (the docstring says so)
        ("ASK-1 (note, one only) (second note), ASK-2", ["ASK-1"]),
        ("ASK-1 (unclosed, ASK-2", ["ASK-1"]),
        (ADHOC.format(q="ASK-30"), []),
        ("none", []),
        ("none open", []),
        ("none (INV prefix asked in chat, answered DEC-27)", []),
        ("raised ASK-5", []),
        ("not raised: ASK-5", []),
        ("", []),
        (None, []),
    ],
)
def test_asked_ids_reads_the_ids_a_receipt_opens_with(text, expect):
    """CE-266: an `asked` receipt names the question ids it opens with, up to the first other word."""
    assert L.asked_ids(text) == expect


@pytest.mark.criterion("AC-11")
def test_close_refuses_a_receipt_that_names_a_next_question_as_not_raised(eng):
    """CE-266: naming a NOW/NEXT question in a receipt that says it was not raised does not satisfy the close."""
    key = started(eng)
    q = eng.ask_new("Pick a colour?", body=ASK_BODY, pri="NEXT", **kw(key))
    before = eng.read_ledger().get(key)
    with pytest.raises(Refusal, match=f"does not name {q.id}") as exc:
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(asked=ADHOC.format(q=q.id)))
    assert "opens with" in exc.value.remedy, exc.value.remedy
    assert eng.read_ledger().get(key).kind == "open" == before.kind  # refused before any write
    eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(asked=f"{q.id} raised in chat"))
    assert eng.read_ledger().get(key).kind == "close"


@pytest.mark.criterion("AC-11")
def test_close_refuses_an_overdue_question_named_only_after_a_none(eng):
    """CE-266: G-W8 reads the receipt the same way, so a negated receipt does not clear an overdue question."""
    key = started(eng)
    q = eng.ask_new("Pick a colour?", body=ASK_BODY, pri="LATER", **kw(key))  # last_asked empty: overdue
    with pytest.raises(Refusal, match=rf"overdue owner questions {q.id} .*\(G-W8\)"):
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(asked=f"none raised: {q.id} (owner away)"))
    a = eng.ask_new("And this?", body=ASK_BODY, pri="NEXT", **kw(key))
    with pytest.raises(Refusal, match="G-W8") as exc:
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(asked=f"{a.id} raised; {q.id} not raised"))
    assert q.id in exc.value.message and a.id not in exc.value.message, exc.value.message
    eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(asked=f"{a.id}, {q.id} raised in chat"))
    assert eng.read_ledger().get(key).kind == "close"


@pytest.mark.criterion("AC-11")
def test_ask_raised_refuses_a_question_id_its_line_would_not_read_back_and_writes_nothing(tmp_path):
    """CE-152: the `asked:` line is read back with ID_RE, so an id of another form (`Ask-1`) would be
    written and then drop out of every check unseen; the refusal comes before any `last_asked` stamp.
    Config load refuses such a prefix since CE-56, so the engine is given the edited config."""
    e = _odd_prefix_engine(tmp_path / "odd", "question", "Ask")
    key = started(e)
    q = e.ask_new("Pick a colour?", body=ASK_BODY, pri="NEXT", **kw(key))
    assert q.id == "Ask-1"
    ledger, qfile = e.root / "ledger.md", q.path
    before = (ledger.read_bytes(), qfile.read_bytes())
    with pytest.raises(Refusal, match=re.escape("Ask-1 is not read back from an `asked:` line")):
        e.ask_raised([q.id], **kw(key))
    assert (ledger.read_bytes(), qfile.read_bytes()) == before


ASK_HEADINGS = """## Question

Which index layout?

## Context

The index is regenerated on every decision write, and it has grown past one screen.

## Options

- A. One flat table, newest first.

### B. A table per decision status

The PROVISIONAL rows come first, where the owner looks.

## Recommendation

B: the owner reads the PROVISIONAL rows first, and it needs no new key.

## Log
"""
ASK_PLAIN = """Context: a stale stub was abandoned by hand three times in one trial.

Options:
1. An engine op that housekeeping runs.
2. Keep it by hand.

Recommendation: none (needs human judgement): it is the owner's tolerance for a stub left open, not a fact to look up.

## Log
"""


def _ask(context="Two parsers disagree on CRLF.", options=("- A. Normalise on read.", "- B. Normalise on write."), rec="A, since every reader then sees one form."):
    return f"**Context:** {context}\n\n**Options:**\n\n" + "\n".join(options) + f"\n\n**Recommendation:** {rec}\n\n## Log\n"


# CE-158: bodies `ask_parts` misread before, each refused though it states all three parts
ASK_PLAIN_LOG = """Context: two parsers disagree on CRLF.
Log: the run printed both outputs side by side.

Options:
1. Normalise on read.
2. Normalise on write.

Recommendation: 1, since every reader then sees one form.

## Log
"""
ASK_MISREAD = [
    _ask(options=("**A:** Normalise on read.", "", "**B:** Normalise on write.")),  # options as bold labels
    _ask(options=("**A. Normalise on read.**", "**B. Normalise on write.**")),  # a whole option in bold
    _ask(context="\nLog: the run printed both outputs side by side."),  # a prose `Log:` line ended the body
    _ask(context="\nQuestion: which parser wins was first asked in `CE-12`, another repo's."),  # a prose `Question:` line took the context
    _ask(rec="\nA.\nBackground: every reader then sees one form, so nothing is normalised twice."),  # and the reasoning
    ASK_PLAIN_LOG,  # in a body of plain labels too
    _ask(options=("**Pick one**", "- A. Normalise on read.", "- B. Normalise on write.")),  # a bold intro above the list is no option
    _ask(options=("**Note:** both are rough.", "- A. Normalise on read.", "- B. Normalise on write.")),  # nor a bold note
    _ask(options=("**A:** Normalise on read.", "  - every parser then does", "**B:** Normalise on write.")),  # a bold option's sub-bullet
    _ask(options=("- <option>", "**A:** Normalise on read.", "**B:** Normalise on write.")),  # CE-201: a template's placeholder list item hides no bold options
]


@pytest.mark.criterion("AC-121")
@pytest.mark.parametrize("body", [ASK_BODY, ASK_HEADINGS, ASK_PLAIN, _ask(rec="none (too costly): telling them apart needs a week-long trial run"),
                                  _ask(options=("1) Normalise on read.", "2) Normalise on write.", "3) Leave it.")),
                                  _ask(options=("  - A. Normalise on read.", "  - B. Normalise on write.")),  # an indented list is still a list
                                  _ask(options=(), rec="none (needs context): no story says which parsers must agree on CRLF"),  # CE-237 (DEC-343): NEEDS CONTEXT lists no options
                                  *ASK_MISREAD])
def test_ask_new_files_a_question_with_context_options_and_a_reasoned_recommendation(eng, body):
    """CE-44 (DEC-34 and its amendment): every ask records its context, several options and a
    recommendation with its reasoning, or says which exemption leaves it without one; headings,
    bold labels and plain labels all count."""
    key = started(eng)
    q = eng.ask_new("Which way?", body=body, **kw(key))
    assert eng.store.read(q.path).body.strip() == body.strip()
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []


@pytest.mark.criterion("AC-121")
@pytest.mark.parametrize("body, says", [
    ("", "states no context"),  # the template only names the parts
    (_ask(context="<what led to it>"), "states no context"),
    ("**Options:**\n\n- A. one\n- B. two\n\n**Recommendation:** A, since it is the shorter way.\n", "states no context"),
    (_ask(options=("- A. Normalise on read.",)), "lists 1 option under"),
    (_ask(options=("Normalise on read, or on write.",)), "lists 0 options under"),
    (_ask(options=("- <option one>", "- <option two>")), "lists 0 options under"),
    (_ask(options=("**A:** <option one>", "**B:** <option two>")), "lists 0 options under"),
    (_ask(options=("- A. Normalise on read.", "  - which every parser then does",)), "lists 1 option under"),  # CE-158: a sub-bullet is no option
    (_ask(options=("1. Normalise on read.", "   - which every parser then does", "\t- and the writer too")), "lists 1 option under"),
    (_ask(options=("### A. Normalise on read", "", "- every parser then does", "- and the writer too")), "lists 1 option under"),  # a list under a `###` option is its text
    (_ask(options=("- A. Normalise on read.", "  **Why:** every parser then does it.")), "lists 1 option under"),  # a bold note under a list item is its text
    (_ask(options=("### A. Normalise on read", "**Pros:** cheap", "**Cons:** slow")), "lists 1 option under"),  # and under a `###` option
    (_ask(options=("**Note:** both are rough.", "- A. Normalise on read.")), "lists 1 option under"),  # a bold note beside one list item is no option
    (_ask(options=("**A:** Normalise on read.", "  **Why:** every parser then does it.")), "lists 1 option under"),  # a bold note under a bold option is its text
    (_ask(options=("- A. Normalise on read.", "  **Why:** every parser then does it.", "  - and the writer too")), "lists 1 option under"),  # and leaves the item's sub-bullets its own
    (_ask(options=("**A:** Normalise on read.", "**B:** Normalise on write.", "- Note: both are rough.")), "lists 1 option under"),  # CE-201: a list item beside bold options makes the list the options
    (_ask(options=(), rec="none (too costly): telling them apart needs a week-long trial run"), "lists 0 options under"),  # CE-237: only NEEDS CONTEXT may list none
    (_ask(options=(), rec="A, since every reader then sees one form."), "lists 0 options under"),
    (_ask(options=(), rec="none (too costly): the trial run needs context nobody has yet"), "lists 0 options under"),  # CE-237: "needs context" inside another exemption is no NEEDS CONTEXT
    (_ask(rec=""), "has no recommendation"),
    (_ask(rec="<the option, and why in a line>"), "has no recommendation"),
    (_ask(rec="A."), "without reasoning (1 word;"),
    (_ask(rec="none: not sure yet"), "recommends `none` without saying which exemption applies"),
])
def test_ask_new_refuses_a_question_lacking_a_part_and_writes_nothing(eng, body, says):
    """CE-44: `ask new` refuses, before any byte is written, a question whose body lacks its
    context, two or more options, or a recommendation with its reasoning; the remedy names the
    parts and the two exemptions."""
    key = started(eng)
    with pytest.raises(Refusal, match=re.escape(says)) as exc:
        eng.ask_new("Which way?", body=body, **kw(key))
    assert "**Context:**" in exc.value.remedy and "none (needs human judgement)" in exc.value.remedy and "--body-file" in exc.value.remedy
    assert "none (needs context)" in exc.value.remedy  # CE-237 (DEC-343)
    assert "`###` heading each" in exc.value.remedy  # CE-201: the remedy says what counts as an option
    assert list(eng.store.heads("question")) == []


@pytest.mark.criterion("AC-121")
def test_ask_options_reads_bold_lines_only_where_options_has_no_list_item_or_heading():
    """CE-201 (DEC-175 amended): list items and `###` headings are the options; bold-led lines
    are only where Options has neither, a placeholder-only item aside. Two shapes are pinned as
    read."""
    assert ask_options("- <option>\n**A:** read\n**B:** write\n") == ["read", "write"]
    assert ask_options("**A:** read\n  - x\n**B:** write\n") == ["read", "write"]  # control: indented detail is A's own
    assert ask_options("**A:** read\n- x\n- y\n") == ["x", "y"]  # shape 1: unindented bullets under a bold option are the options
    assert ask_options("**A:** read\n**B:** write\n- note: both rough\n") == ["note: both rough"]  # shape 2: a list item beside bold options wins


@pytest.mark.criterion("AC-121")
def test_ask_new_takes_its_body_from_a_file_and_refuses_none_through_the_cli(eng, capsys, tmp_path):
    """CE-44: through the CLI, the body comes with --body or --body-file; with neither, the
    refusal names what a question states."""
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    assert main([*base, "ask", "new", "Which way?"]) == 2
    err = capsys.readouterr().err
    assert "states no context" in err and "(and 2 more" in err and "--body-file" in err, err
    (tmp_path / "ask.md").write_text(ASK_PLAIN, encoding="utf-8")
    assert main([*base, "ask", "new", "Which way?", "--body-file", str(tmp_path / "ask.md")]) == 0, capsys.readouterr().err
    assert "Recommendation: none (needs human judgement)" in eng.store.read(next(eng.store.heads("question")).path).body


def test_task_new_takes_its_body_from_a_file_through_the_cli(eng, capsys, tmp_path):
    """CE-174: `task new --body-file` reads a body a command line cannot carry (CE-167: 181 KB),
    as `ask new` and `task close` do: a BOM is dropped, CRLF reads as LF, `--body` and
    `--body-file` together are a usage error, a missing or non-UTF-8 file is a refusal, and an
    empty file is no body (the default one), as `--body ""` is."""
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    count = lambda: len(list(eng.store.heads("task")))
    body = ('A "quoted" word, C:\\path\\x and a line\n--not-a-flag\n\n## Traps\n\n- one\n\n## Read first\n\n- two\n\n## Log\n\n- 2026-11-08 (x): filed\n' + "padding line of the long body\n" * 7000)
    assert len(body) >= 200_000
    p = tmp_path / "body.md"
    p.write_bytes(("\ufeff" + body.replace("\n", "\r\n")).encode("utf-8"))
    assert main([*base, "task", "new", "From a file", "--body-file", str(p)]) == 0, capsys.readouterr().err
    (item,) = eng.store.heads("task")
    got = eng.store.read(item.path).body
    assert got == "\n" + body.strip("\n") + "\n"
    assert "\r" not in got and "\ufeff" not in got
    capsys.readouterr()

    with pytest.raises(SystemExit) as both:  # both spellings: argparse's usage error, nothing filed
        main([*base, "task", "new", "Both", "--body", "x", "--body-file", str(p)])
    assert both.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err
    assert count() == 1

    assert main([*base, "task", "new", "Missing", "--body-file", str(tmp_path / "none.md")]) == 2
    assert "there is no file" in capsys.readouterr().err
    assert count() == 1

    (tmp_path / "u16.md").write_text("some words", encoding="utf-16")
    assert main([*base, "task", "new", "Wide", "--body-file", str(tmp_path / "u16.md")]) == 2
    assert "is not UTF-8" in capsys.readouterr().err
    assert count() == 1

    (tmp_path / "empty.md").write_text("\n  \n", encoding="utf-8")
    assert main([*base, "task", "new", "Empty file", "--body-file", str(tmp_path / "empty.md")]) == 0, capsys.readouterr().err
    (made,) = [t for t in eng.store.heads("task") if t.id != item.id]
    text = eng.store.read(made.path).body
    assert text.startswith("\nEmpty file.") and "## Traps" in text, text


@pytest.mark.criterion("AC-122")
def test_lint_g_w4_fails_an_open_question_lacking_a_part_and_passes_a_closed_one(eng):
    """CE-44: G-W4 re-checks an open question's stored body, so it catches one filed past `ask
    new` (`task new --kind question`) or emptied by a later hand edit; a closed question is history."""
    key = started(eng)
    good = eng.ask_new("Which way?", body=ASK_BODY, **kw(key))
    past = eng.new("question", "Filed past ask new", body="**Question:** which?\n\n## Log\n", **kw(key))
    assert [(f.path, f.message) for f in eng.lint() if f.guard == "G-W4"] == [
        (past.path.relative_to(eng.root).as_posix(), f"{past.id} is open but states no context: a `**Context:**` part saying what led to the question (and 2 more: lists 0 options under `**Options:**`, not two or more (one list item or `###` heading each, or one bold-led line each where it has neither); has no recommendation: a `**Recommendation:**` part with the option and why)")]
    text = good.path.read_text(encoding="utf-8")
    good.path.write_text(text.replace("- B. that way\n", ""), encoding="utf-8")  # a hand edit drops an option
    found = {f.path: f for f in eng.lint() if f.guard == "G-W4"}
    rel = good.path.relative_to(eng.root).as_posix()
    assert found[rel].message == f"{good.id} is open but lists 1 option under `**Options:**`, not two or more (one list item or `###` heading each, or one bold-led line each where it has neither)"
    assert f"task section {good.id}" in found[rel].remedy and "**Recommendation:**" in found[rel].remedy
    eng.ask_answer(good.id, "this way", title="This way", **kw(key))  # closed: its answer is a decision, the question history
    assert rel not in {f.path for f in eng.lint() if f.guard == "G-W4"}


@pytest.mark.criterion("AC-122")
def test_lint_g_w4_remedy_task_section_clears_a_missing_part(eng):
    """CE-158: G-W4's remedy, `task section <id> <part> "<text>"`, clears the failure it names:
    a missing section goes in above `## Log` (okf.py::set_section), where `ask_parts` reads,
    not after it, where it stops."""
    key = started(eng)
    q = eng.new("question", "Filed past ask new", body=_ask().split("**Recommendation:**")[0] + "## Log\n\n- 2026-10-08 (x): filed\n", **kw(key))
    found = [f for f in eng.lint() if f.guard == "G-W4"]
    assert [f.message for f in found] == [f"{q.id} is open but has no recommendation: a `**Recommendation:**` part with the option and why"]
    assert f'task section {q.id} <part> "<text>"' in found[0].remedy
    eng.section(q.id, "Recommendation", "A, since every reader then sees one form.", **kw(key))
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []
    body = eng.store.read(q.path).body
    assert body.index("## Recommendation") < body.index("## Log") and body.rstrip().endswith("- 2026-10-08 (x): filed"), body


def test_set_section_adds_a_missing_section_above_the_log_and_keeps_the_rest():
    """CE-158: a missing section goes in above `## Log`, so the Log stays the body's last section;
    with no Log, or for the Log itself, it goes at the end; a present section is replaced in place."""
    body = "Intro.\n\n## Traps\n\n- one\n\n## Log\n\n- a\n- b\n"
    assert okf.set_section(body, "Read first", "- x.py") == "Intro.\n\n## Traps\n\n- one\n\n## Read first\n\n- x.py\n\n## Log\n\n- a\n- b\n"
    assert okf.set_section(body, "Traps", "- two") == "Intro.\n\n## Traps\n\n- two\n\n## Log\n\n- a\n- b\n"
    assert okf.set_section("Intro.\n", "Traps", "- one") == "Intro.\n\n## Traps\n\n- one\n"
    assert okf.set_section("## Log\n", "Traps", "- one") == "## Traps\n\n- one\n\n## Log\n"
    assert okf.set_section("Intro.\n\n## Logs\n\n- a\n", "Traps", "- one") == "Intro.\n\n## Logs\n\n- a\n\n## Traps\n\n- one\n"  # `Logs` is not the Log
    assert okf.set_section("Intro.\n", "Log", "- a") == "Intro.\n\n## Log\n\n- a\n"


@pytest.mark.criterion("AC-121")
def test_ask_new_files_any_body_while_g_w4_is_off(eng):
    """CE-44: the refusal is G-W4's write-time twin, so a repo that switches G-W4 off is not
    refused what its lint would not fail."""
    cfg = copy.deepcopy(CONFIG)
    cfg["guards"]["off"] = [*cfg["guards"]["off"], "G-W4"]
    (eng.root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    eng = Engine(eng.root, today=lambda: TODAY)
    key = started(eng)
    q = eng.ask_new("Pick a colour?", **kw(key))
    assert "**Recommendation:**" in q.path.read_text(encoding="utf-8")  # the template still names the parts


@pytest.mark.criterion("AC-11")
def test_close_refuses_while_an_overdue_question_is_unraised(eng):
    key = started(eng)
    q = eng.ask_new("Old question?", body=ASK_BODY, pri="LATER", **kw(key))
    eng.store.set(q.id, {"last_asked": "2026-09-01a"}, **kw(key))  # 37 days ago
    with pytest.raises(Refusal, match="G-W8"):
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    eng.ask_later(q.id, **kw(key))  # "later" re-stamps but is not an answer
    assert eng.store.get(q.id).doc.get("state") == "open"
    eng.ask_raised([q.id], **kw(key))
    eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())


@pytest.mark.criterion("AC-11")
def test_a_question_is_overdue_after_enough_sessions_on_the_day_it_was_asked(eng):
    """The sessions half of the overdue rule (FRAMEWORK §5.3): every session here falls on one day, so
    the days half never applies, and only finished sessions count (CE-395)."""
    asked = started(eng)
    q = eng.ask_new("Which one?", body=ASK_BODY, pri="LATER", **kw(asked))
    eng.ask_raised([q.id], **kw(asked))
    n = eng.w.ask_overdue_sessions
    assert n > 1
    eng.session_close(asked, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    for _ in range(n - 1):
        key = started(eng)
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    last = started(eng)  # open, so it does not count yet
    assert not eng.overdue(eng.store.get(q.id), eng.read_ledger())
    eng.session_close(last, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    key = started(eng)
    assert eng.overdue(eng.store.get(q.id), eng.read_ledger())
    with pytest.raises(Refusal, match=rf"overdue owner questions {q.id} .*\(G-W8\)"):
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())


@pytest.mark.criterion("AC-11")
def test_pause_writes_a_pause_entry(eng):
    key = started(eng)
    _pause_record(eng, key)
    eng.session_pause(key, actor=ACTOR, rows="CE-2", deferred="the gate; the commit")
    entry = eng.read_ledger().get(key)
    assert entry.kind == "pause" and entry.field("deferred") == "the gate; the commit"


# -- the board (AC-12, AC-13) --------------------------------------------------------------


@pytest.mark.criterion("AC-12")
def test_close_sets_state_and_derives_status_in_place(eng):
    key = started(eng)
    rec = task(eng, key)
    path = rec.path
    eng.close(rec.id, "done in abc123", **kw(key))
    doc = okf.parse(path.read_text(encoding="utf-8"))
    assert (doc.get("state"), doc.get("status"), doc.get("closed")) == ("closed", "deprecated", key)
    assert sorted(p.name for p in (eng.root / "tasks").iterdir()) == [path.name]  # never moved
    assert f"{key} ({ACTOR}): closed: done in abc123" in okf.get_section(doc.body, "Log")
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []
    eng.reopen(rec.id, "not done after all", **kw(key))
    doc = okf.parse(path.read_text(encoding="utf-8"))
    assert (doc.get("state"), doc.get("status"), doc.get("closed")) == ("open", None, None)


def _board_fields(state="closed", **extra):
    return {"title": "Imported", "pri": "LATER", "state": state, "created": TODAY, **extra}


def _import(eng, key, kind, items):
    return eng.store.create_many(kind, [(rid, f, "Body.\n") for rid, f in items], session=key, actor=ACTOR, op="import")


def _written(eng, rid):
    (path,) = (eng.root / "tasks").glob(f"{rid}-*.md")
    return okf.parse(path.read_text(encoding="utf-8"))


def _oplog(eng):
    log = eng.root / "ops.jsonl"
    return [json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()] if log.exists() else []


@pytest.mark.criterion("AC-189")
@pytest.mark.parametrize("extra", [{}, {"status": None}, {"status": ""}], ids=["absent", "none", "blank"])
@pytest.mark.parametrize("kind, rid", [("task", "CE-7"), ("question", "ASK-7")])
def test_an_import_of_a_closed_board_item_derives_status_deprecated(eng, kind, rid, extra):
    """CE-179: a closed item created through the store (as a bulk import does) is G-W4-clean."""
    key = started(eng)
    fields = _board_fields(**extra)
    before = dict(fields)
    _import(eng, key, kind, [(rid, fields)])
    doc = _written(eng, rid)
    assert (doc.get("state"), doc.get("status")) == ("closed", "deprecated")
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []
    last = _oplog(eng)[-1]
    assert last["op"] == "import" and "status" in last["fields"]
    assert fields == before  # the caller's dict is not changed


@pytest.mark.criterion("AC-189")
def test_store_new_derives_status_for_a_closed_board_item(eng):
    key = started(eng)
    rec = eng.store.new("task", _board_fields(), "Body.\n", **kw(key))
    assert okf.parse(rec.path.read_text(encoding="utf-8")).get("status") == "deprecated"
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []


@pytest.mark.criterion("AC-189")
def test_an_import_keeps_the_status_its_state_agrees_with(eng):
    key = started(eng)
    _import(eng, key, "task", [("CE-7", _board_fields(status="deprecated")), ("CE-8", _board_fields("open")), ("CE-9", _board_fields("open", status="draft"))])
    assert _written(eng, "CE-7").get("status") == "deprecated"
    assert "status" not in _written(eng, "CE-8").data
    assert _written(eng, "CE-9").get("status") == "draft"
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []


@pytest.mark.criterion("AC-189")
@pytest.mark.parametrize("state, status", [("closed", "stable"), ("closed", "draft"), ("open", "deprecated")])
def test_an_import_whose_status_contradicts_its_state_is_refused_and_writes_nothing(eng, state, status):
    key = started(eng)
    n = len(_oplog(eng))
    with pytest.raises(Refusal, match="G-W4"):
        _import(eng, key, "task", [("CE-7", _board_fields()), ("CE-8", _board_fields(state, status=status))])
    assert not (eng.root / "tasks").exists() or list((eng.root / "tasks").glob("CE-*")) == []
    assert not any(o["op"] == "import" for o in _oplog(eng)[n:])


@pytest.mark.criterion("AC-189")
def test_with_g_w4_off_an_import_still_derives_but_refuses_no_contradiction(eng):
    cfg = copy.deepcopy(CONFIG)
    cfg["guards"]["off"] = [*cfg["guards"]["off"], "G-W4"]
    (eng.root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    eng = Engine(eng.root, today=lambda: TODAY)
    key = started(eng)
    _import(eng, key, "task", [("CE-7", _board_fields()), ("CE-8", _board_fields(status="stable"))])
    assert _written(eng, "CE-7").get("status") == "deprecated"
    assert _written(eng, "CE-8").get("status") == "stable"


@pytest.mark.criterion("AC-189")
def test_a_closed_record_of_a_kind_off_the_board_gets_no_status(eng):
    key = started(eng)
    fields = {"title": "Off the board", "actor": "owner", "decided": TODAY, "session": key, "decision_status": "BUILT", "state": "closed"}
    (rec,) = _import(eng, key, "decision", [("DEC-7", fields)])
    doc = okf.parse(rec.path.read_text(encoding="utf-8"))
    assert doc.get("state") == "closed" and "status" not in doc.data


# -- task import: a legacy board's history kept for G-W7 (CE-178) ------------------------------

LEGACY_CLOSED = {"id": "CE-7", "fields": {"title": "Old", "pri": "LATER", "state": "closed", "created": "2026-07-29", "moved": "2026-09-10b", "updated": "2026-09-16a", "closed": "2026-09-16a"}, "body": "Old body.\n"}
LEGACY_OPEN = {"id": "CE-8", "fields": {"title": "Open", "pri": "LATER", "state": "open", "created": "2026-08-05", "moved": "2026-08-16c", "updated": "2026-08-17a"}, "body": "B.\n"}


def _jsonl(eng, rows, name="board.jsonl", prefix="") -> str:
    """A JSON Lines file under the root, one row per line (a str row is written as it is)."""
    text = "".join((r if isinstance(r, str) else json.dumps(r)) + "\n" for r in rows)
    (eng.root / name).write_text(prefix + text, encoding="utf-8")
    return name


def _w7(eng):
    return [f for f in eng.lint() if f.guard == "G-W7"]


def _board_files(eng):
    return sorted(p.name for p in (eng.root / "tasks").glob("*.md")) if (eng.root / "tasks").exists() else []


@pytest.mark.criterion("AC-196")
def test_a_task_import_keeps_a_legacy_boards_history_and_g_w7_is_clean(eng):
    """E1: every value kept verbatim, the closed item deprecated (CE-179), each op line's `as`
    holding exactly the session-keyed values the record was written with."""
    key = started(eng)
    out = eng.import_board(_jsonl(eng, [LEGACY_CLOSED, LEGACY_OPEN]), **kw(key))
    assert out.startswith("imported 2 task records into tasks, history kept on 2 of them"), out
    old, new = _written(eng, "CE-7"), _written(eng, "CE-8")
    assert (old.get("moved"), old.get("updated"), old.get("closed"), old.get("created")) == ("2026-09-10b", "2026-09-16a", "2026-09-16a", dt.date(2026, 7, 29))
    assert old.get("status") == "deprecated" and old.body.strip() == "Old body."
    assert (new.get("moved"), new.get("updated")) == ("2026-08-16c", "2026-08-17a")
    lines = _oplog(eng)[-2:]
    assert [(o["op"], o["id"], o["session"]) for o in lines] == [("import", "CE-7", key), ("import", "CE-8", key)]
    assert lines[0]["as"] == {"moved": "2026-09-10b", "updated": "2026-09-16a", "closed": "2026-09-16a"}
    assert lines[1]["as"] == {"moved": "2026-08-16c", "updated": "2026-08-17a"}
    assert _w7(eng) == []
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []


@pytest.mark.criterion("AC-196")
def test_a_task_import_keeps_a_legacy_key_newer_than_the_op_logs_first_session(eng):
    """E2: the op log already runs, and the kept key is newer than its first session (an
    exemption by age would red it)."""
    key = started(eng)
    task(eng, key, title="Already here")
    row = {"id": "CE-9", "fields": {**LEGACY_OPEN["fields"], "moved": "2099-01-01a"}}
    eng.import_board(_jsonl(eng, [row]), **kw(key))
    assert _w7(eng) == []


@pytest.mark.criterion("AC-196")
def test_a_hand_edit_after_a_task_import_is_red_under_g_w7(eng):
    """E3: G-W7 compares the file with the value the import line kept."""
    key = started(eng)
    eng.import_board(_jsonl(eng, [LEGACY_CLOSED, LEGACY_OPEN]), **kw(key))
    (path,) = (eng.root / "tasks").glob("CE-7-*.md")
    path.write_text(path.read_text(encoding="utf-8").replace("moved: 2026-09-10b", "moved: 2026-09-11a"), encoding="utf-8")
    (fail,) = _w7(eng)
    assert "`moved: 2026-09-11a`" in fail.message and "stamped 2026-09-10b" in fail.message, fail.message


@pytest.mark.criterion("AC-196")
def test_an_operation_after_a_task_import_takes_its_keys_over(eng):
    """E4: a touch writes `moved` and `updated` as the session; G-W7 follows the newest line."""
    key = started(eng)
    eng.import_board(_jsonl(eng, [LEGACY_CLOSED, LEGACY_OPEN]), **kw(key))
    eng.touch("CE-8", **kw(key))
    assert _written(eng, "CE-8").get("moved") == key
    assert _w7(eng) == []


@pytest.mark.criterion("AC-196")
def test_a_task_import_refuses_a_plain_date_in_a_session_key_naming_its_line(eng):
    """E5: never converted; nothing written."""
    key = started(eng)
    n = len(_oplog(eng))
    row = {"id": "CE-9", "fields": {**LEGACY_OPEN["fields"], "moved": "2026-07-29"}}
    with pytest.raises(Refusal) as r:
        eng.import_board(_jsonl(eng, [LEGACY_OPEN, row]), **kw(key))
    assert "line 2 (CE-9): moved='2026-07-29' is not a session key" in r.value.message, r.value.message
    assert "legacy_moved" in r.value.remedy
    assert _board_files(eng) == [] and len(_oplog(eng)) == n


@pytest.mark.criterion("AC-196")
def test_a_task_import_is_all_or_nothing(eng):
    """E6: the second record lacks a required key, so the first is not written either."""
    key = started(eng)
    n = len(_oplog(eng))
    bad = {"id": "CE-9", "fields": {k: v for k, v in LEGACY_OPEN["fields"].items() if k != "created"}}
    with pytest.raises(Refusal, match="created"):
        eng.import_board(_jsonl(eng, [LEGACY_OPEN, bad]), **kw(key))
    assert _board_files(eng) == [] and len(_oplog(eng)) == n


@pytest.mark.criterion("AC-196")
def test_a_task_import_names_every_bad_line_in_one_refusal(eng):
    """E7: four bad lines, one refusal naming them all; no records, or only blank lines, are
    refused; a byte-order mark is read past."""
    key = started(eng)
    rows = ["{not json", "[1, 2]", {"id": "CE-9", "fields": {}, "extra": 1}, {"id": 7, "fields": {}}]
    with pytest.raises(Refusal) as r:
        eng.import_board(_jsonl(eng, rows), **kw(key))
    msg = r.value.message
    assert "4 lines" in msg, msg
    for part in ("line 1: does not parse as JSON", "line 2: not an object with id, fields and body", 'line 3: unknown key "extra"', "line 4: id is not a string"):
        assert part in msg, (part, msg)
    for text in ("", "\n  \n\n"):
        (eng.root / "empty.jsonl").write_text(text, encoding="utf-8")
        with pytest.raises(Refusal, match="holds no records"):
            eng.import_board("empty.jsonl", **kw(key))
    assert _board_files(eng) == []
    eng.import_board(_jsonl(eng, [LEGACY_OPEN], prefix="﻿"), **kw(key))
    assert _written(eng, "CE-8").get("moved") == "2026-08-16c"


@pytest.mark.criterion("AC-196")
def test_a_task_import_invents_nothing(eng):
    """E8: no moved, updated, source or body a record lacks, and no `as` when it holds no
    session-keyed value."""
    key = started(eng)
    row = {"id": "CE-9", "fields": {"title": "Bare", "pri": "LATER", "state": "open", "created": "2026-08-05"}}
    out = eng.import_board(_jsonl(eng, [row]), **kw(key))
    assert "history kept on 0 of them" in out, out
    doc = _written(eng, "CE-9")
    assert not {"moved", "updated", "source", "closed"} & set(doc.data), doc.data
    assert doc.body.strip() == ""
    assert "as" not in _oplog(eng)[-1]
    assert _w7(eng) == []


@pytest.mark.criterion("AC-196")
def test_a_question_import_keeps_last_asked(eng):
    """E9: --kind question."""
    key = started(eng)
    row = {"id": "ASK-7", "fields": {"title": "Q", "pri": "LATER", "state": "open", "created": "2026-08-05", "moved": "2026-08-05a", "last_asked": "2026-09-06a"}, "body": ASK_BODY}
    eng.import_board(_jsonl(eng, [row]), kind="question", **kw(key))
    assert _oplog(eng)[-1]["as"] == {"moved": "2026-08-05a", "last_asked": "2026-09-06a"}
    assert _w7(eng) == []


@pytest.mark.criterion("AC-196")
def test_a_task_import_of_a_kind_off_the_board_is_refused(eng):
    """E10."""
    key = started(eng)
    row = {"id": "DEC-7", "fields": {"title": "D", "actor": "owner", "decided": "2026-08-05", "session": "2026-08-05a", "decision_status": "BUILT"}}
    with pytest.raises(Refusal, match="'decision' is not a board kind"):
        eng.import_board(_jsonl(eng, [row]), kind="decision", **kw(key))


@pytest.mark.criterion("AC-196")
def test_only_an_import_keeps_history_on_its_op_line(eng):
    """E11: create_many without keep_history (task new --id, decision import) logs no `as`, so
    a chosen `moved` is red under G-W7."""
    key = started(eng)
    fields = {"title": "Chosen", "pri": "LATER", "state": "open", "created": TODAY, "moved": "2026-09-10b"}
    eng.store.create_many("task", [("CE-9", fields, "B.\n")], session=key, actor=ACTOR, op="new")
    assert "as" not in _oplog(eng)[-1]
    (fail,) = _w7(eng)
    assert "`moved: 2026-09-10b`" in fail.message, fail.message


@pytest.mark.criterion("AC-196")
def test_a_task_import_with_a_duplicate_id_writes_nothing(eng):
    """E12."""
    key = started(eng)
    n = len(_oplog(eng))
    with pytest.raises(Refusal):
        eng.import_board(_jsonl(eng, [LEGACY_OPEN, {**LEGACY_OPEN, "body": "again\n"}]), **kw(key))
    assert _board_files(eng) == [] and len(_oplog(eng)) == n


@pytest.mark.criterion("AC-196")
def test_task_import_runs_from_the_cli_and_as_an_mcp_tool(eng, capsys):
    """E13: the operation reaches both surfaces (ops.OPS gives the MCP tool for free)."""
    from context_engine import ops
    from context_engine.mcp import make_tool

    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    assert main([*base, "task", "import", _jsonl(eng, [LEGACY_CLOSED])]) == 0, capsys.readouterr().err
    assert "imported 1 task records" in capsys.readouterr().out
    out = make_tool(ops.OPS["task_import"], eng.root, ops.Caller(key, ACTOR))(path=_jsonl(eng, [LEGACY_OPEN], name="more.jsonl"))
    assert "imported 1 task records" in out, out
    assert _w7(eng) == []


@pytest.mark.criterion("AC-12")
@pytest.mark.parametrize("msg", ["", "   "])
def test_close_without_a_message_is_refused(eng, msg):
    key = started(eng)
    rec = task(eng, key)
    before = rec.path.read_bytes()
    with pytest.raises(Refusal, match="without a message"):
        eng.close(rec.id, msg, **kw(key))
    assert rec.path.read_bytes() == before


@pytest.mark.criterion("AC-126")
@pytest.mark.parametrize(
    "bar, verdict, match",
    [
        (None, "KILL: AUC 0.6", "has no `## Kill bar`, so there is no pre-registered bar"),
        ("", "PASS: AUC 0.8", "has no `## Kill bar`"),  # an empty section is no bar
        ("KILL if AUC < 0.7", "", "carries a pre-registered `## Kill bar`, and the close gives no verdict"),
        ("KILL if AUC < 0.7", "fired: AUC 0.6", "is not `<KILL|PASS|VOID>: <evidence>`"),
        ("KILL if AUC < 0.7", "KILL:  ", "is not `<KILL|PASS|VOID>: <evidence>`"),
    ],
)
def test_a_close_refuses_a_verdict_without_a_kill_bar_and_a_kill_bar_without_a_verdict(eng, bar, verdict, match):
    """CE-108: a bar written before the run is judged by the close, never skipped, and a verdict
    with no bar written beforehand judges nothing."""
    key = started(eng)
    rec = task(eng, key)
    if bar is not None:
        eng.section(rec.id, "Kill bar", bar, **kw(key))
    before = eng.store.find(rec.id).read_bytes()
    with pytest.raises(Refusal, match=re.escape(match)):
        eng.close(rec.id, "ran it", verdict=verdict, **kw(key))
    assert eng.store.find(rec.id).read_bytes() == before


@pytest.mark.criterion("AC-126")
@pytest.mark.parametrize("heading, verdict", [("Kill Bar", ""), ("KILL  BAR", ""), ("kill bar", "PASS: AUC 0.8")])
def test_a_kill_bar_under_a_miscased_heading_is_refused_not_skipped(eng, heading, verdict):
    """Review of CE-108: `## Kill Bar` was not seen, so the item closed with no verdict."""
    key = started(eng)
    rec = task(eng, key)
    eng.section(rec.id, heading, "KILL if AUC < 0.7", **kw(key))
    before = eng.store.find(rec.id).read_bytes()
    with pytest.raises(Refusal, match=re.escape(f"has a `## {heading}` heading, which is not `## Kill bar`")):
        eng.close(rec.id, "ran it", verdict=verdict, **kw(key))
    assert eng.store.find(rec.id).read_bytes() == before


@pytest.mark.criterion("AC-126")
def test_a_judged_kill_bar_is_not_rewritten_after_the_close(eng):
    key = started(eng)
    rec = task(eng, key)
    eng.section(rec.id, "Kill bar", "KILL if AUC < 0.7", **kw(key))
    assert eng.close(rec.id, "ran it", verdict="VOID: the measurement is invalid", **kw(key)).startswith(f"{rec.id}: closed (ran it); verdict VOID against its kill bar")
    with pytest.raises(Refusal, match="its `## Kill bar` was judged by its close's verdict"):
        eng.section(rec.id, "Kill bar", "KILL if AUC < 0.5", **kw(key))
    eng.section(rec.id, "Traps", "- none", **kw(key))  # other sections of a closed item are not held
    eng.reopen(rec.id, "run again", **kw(key))
    eng.section(rec.id, "Kill bar", "KILL if AUC < 0.5", **kw(key))  # reopened: a new bar for a new run


@pytest.mark.criterion("AC-55")
@pytest.mark.parametrize("next_", [2, 0])
def test_closing_the_only_now_item_closes_and_says_g_w5_is_red_with_the_promote_remedy(eng, next_):
    """CE-36: the close succeeds; its line says what G-W5 will say and names NEXT, or that NEXT is
    empty. It promotes nothing: the next NOW item is the owner's call."""
    key = started(eng)
    now = task(eng, key, "Now", pri="NOW")
    nxt = [task(eng, key, f"Next {i}", pri="NEXT").id for i in range(next_)]
    later = task(eng, key, "Later")
    out = eng.close(now.id, "done in abc123", **kw(key))
    assert eng.store.get(now.id).doc.get("state") == "closed"
    assert "\n" not in out  # a write's text is one line (AC-19)
    short = "NOW holds 0 (none); the cap is exactly 1"
    assert out.startswith(f"{now.id}: closed (done in abc123); G-W5 is red until NOW is refilled: {short}; ")
    assert "ask the owner which item to `task promote <id> NOW`" in out
    assert out.endswith(f"(NEXT holds {', '.join(nxt)})" if nxt else "(NEXT is empty; `task list` shows the rest)")
    assert [f.message for f in guards(eng, "G-W5")] == [short]  # the close and the guard agree
    assert [eng.store.get(i).doc.get("pri") for i in [*nxt, later.id]] == ["NEXT"] * next_ + ["LATER"]  # nothing promoted
    eng.promote((nxt or [later.id])[0], "NOW", **kw(key))
    assert guards(eng, "G-W5") == []


@pytest.mark.criterion("AC-55")
def test_a_close_that_leaves_g_w5_as_it_was_says_nothing_of_it(eng):
    """CE-36: no warning when NOW stays full, when nothing is left open, or when the closed item
    was not at NOW (an empty NOW then was not this close's doing). Each agrees with G-W5."""
    key = started(eng)
    now = task(eng, key, "Now", pri="NOW")
    nxt = task(eng, key, "Next", pri="NEXT")
    assert eng.close(nxt.id, "done", **kw(key)) == f"{nxt.id}: closed (done)"  # NOW still holds one
    assert guards(eng, "G-W5") == []
    assert eng.close(now.id, "done", **kw(key)) == f"{now.id}: closed (done)"  # nothing left open
    assert guards(eng, "G-W5") == []
    a, b = task(eng, key, "A"), task(eng, key, "B")
    assert eng.close(a.id, "done", **kw(key)) == f"{a.id}: closed (done)"  # NOW was already empty
    assert guards(eng, "G-W5")[0].message == "NOW holds 0 (none); the cap is exactly 1"


@pytest.mark.criterion("AC-55")
def test_cli_close_of_the_only_now_item_exits_zero_and_prints_the_warning(eng, capsys):
    key = started(eng)
    now = task(eng, key, "Now", pri="NOW")
    nxt = task(eng, key, "Next", pri="NEXT")
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    capsys.readouterr()
    assert main([*base, "task", "close", now.id, "-m", "done"]) == 0
    out = capsys.readouterr().out
    assert "G-W5 is red until NOW is refilled" in out and f"`task promote <id> NOW` (NEXT holds {nxt.id})" in out


@pytest.mark.criterion("AC-55")
def test_an_open_question_alone_does_not_require_a_now_item_but_an_open_task_does(eng):
    """CE-352: G-W5's NOW rule counts tasks, as `rerank_due` does: a board whose only open item is an
    owner question (waiting on the owner, not on a rank) may leave NOW empty, in lint and in the
    close warning alike; an open task still requires one."""
    key = started(eng)
    now = task(eng, key, "Now", pri="NOW")
    eng.ask_new("Which way?", body=ASK_BODY, pri="NEXT", **kw(key))
    out = eng.close(now.id, "done", **kw(key))
    assert out == f"{now.id}: closed (done)", out  # only the question is left open: no warning
    assert guards(eng, "G-W5") == []
    t = task(eng, key, "Later task")
    assert [f.message for f in guards(eng, "G-W5")] == ["NOW holds 0 (none); the cap is exactly 1"]  # an open task requires one
    assert "G-W5 is red" in eng._now_refill()
    eng.promote(t.id, "NOW", **kw(key))
    assert guards(eng, "G-W5") == []


@pytest.mark.criterion("AC-55")
def test_answering_an_owner_question_at_now_says_g_w5_is_red_like_a_close(eng):
    """CE-36: `ask answer` closes a board item too; a question at NOW leaves NOW short."""
    key = started(eng)
    q = eng.ask_new("Which way?", body=ASK_BODY, pri="NOW", **kw(key))
    nxt = task(eng, key, "Next", pri="NEXT")
    out = eng.ask_answer(q.id, "this way", title="This way", **kw(key))
    short = "NOW holds 0 (none); the cap is exactly 1"
    assert out == (f"{q.id}: answered as DEC-1, closed; unblocked none; G-W5 is red until NOW is refilled: {short}; "
                   f"ask the owner which item to `task promote <id> NOW` (NEXT holds {nxt.id})")
    assert [f.message for f in guards(eng, "G-W5")] == [short]
    q2 = eng.ask_new("Again?", body=ASK_BODY, pri="LATER", **kw(key))
    assert eng.ask_answer(q2.id, "no", title="No", **kw(key)) == f"{q2.id}: answered as DEC-2, closed; unblocked none"  # not at NOW: not its doing
    eng.promote(nxt.id, "NOW", **kw(key))
    assert guards(eng, "G-W5") == []


@pytest.mark.criterion("AC-55")
def test_demoting_the_now_item_says_g_w5_is_red_and_other_moves_say_nothing(eng):
    """CE-36: moving the NOW item down empties NOW as surely as closing it."""
    key = started(eng)
    now = task(eng, key, "Now", pri="NOW")
    nxt = task(eng, key, "Next", pri="NEXT")
    out = eng.promote(now.id, "LATER", **kw(key))
    assert out == (f"{now.id}: NOW -> LATER; G-W5 is red until NOW is refilled: NOW holds 0 (none); the cap is exactly 1; "
                   f"ask the owner which item to `task promote <id> NOW` (NEXT holds {nxt.id})")
    assert eng.promote(nxt.id, "NOW", **kw(key)) == f"{nxt.id}: NEXT -> NOW"
    assert eng.promote(now.id, "NEXT", **kw(key)) == f"{now.id}: LATER -> NEXT"
    assert guards(eng, "G-W5") == []


def _odd_prefix_engine(root, kind, prefix):
    """An engine whose `kind` has a prefix config load refuses (not capitals, CE-56): built from the
    loaded config with that one prefix replaced, to reach the write-time refusals behind it."""
    with pytest.raises(Refusal, match="not capital letters"):
        cfg = copy.deepcopy(CONFIG)
        cfg["kinds"][kind]["prefix"] = prefix
        _engine(root, cfg)
    loaded = from_dict(copy.deepcopy(CONFIG))
    kinds = {**loaded.kinds, kind: dataclasses.replace(loaded.kinds[kind], prefix=prefix)}
    return Engine(root, dataclasses.replace(loaded, kinds=kinds), today=lambda: TODAY)


def _engine(tmp_path, cfg):
    tmp_path.mkdir(exist_ok=True)
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (tmp_path / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text(f"# contract\n\nframework: {FRAMEWORK}\n", encoding="utf-8")
    return Engine(tmp_path, today=lambda: TODAY)


@pytest.mark.criterion("AC-55")
def test_the_close_says_nothing_of_g_w5_when_it_is_off_or_now_stays_at_or_over_its_cap(tmp_path):
    """CE-36: the warning speaks for G-W5, so it is quiet when G-W5 is off, and when NOW is still at
    or over its cap (refilling NOW is then not the remedy). Below a cap of 2 it speaks."""
    cfg = copy.deepcopy(CONFIG)
    cfg["guards"] = {"off": [*cfg.get("guards", {}).get("off", []), "G-W5"]}
    e = _engine(tmp_path / "off", cfg)
    key = started(e)
    now = task(e, key, "Now", pri="NOW")
    task(e, key, "Next", pri="NEXT")
    assert e.close(now.id, "done", **kw(key)) == f"{now.id}: closed (done)"
    assert guards(e, "G-W5") == []

    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["caps"] = {"NOW": 3}
    e = _engine(tmp_path / "over", cfg)
    key = started(e)
    ids = [task(e, key, f"N{i}", pri="NOW").id for i in range(3)]
    task(e, key, "Next", pri="NEXT")
    cfg["working"]["caps"] = {"NOW": 1}  # the owner lowers the cap: NOW is over it
    e = _engine(tmp_path / "over", cfg)
    assert e.close(ids[0], "done", **kw(key)) == f"{ids[0]}: closed (done)"  # still over: refilling is not the remedy
    assert [f.message for f in guards(e, "G-W5")] == [f"NOW holds 2 ({ids[1]}, {ids[2]}); the cap is exactly 1"]
    assert e.close(ids[1], "done", **kw(key)) == f"{ids[1]}: closed (done)"  # back at its cap
    assert guards(e, "G-W5") == []

    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["caps"] = {"NOW": 2}
    e = _engine(tmp_path / "two", cfg)
    key = started(e)
    a, b = task(e, key, "A", pri="NOW"), task(e, key, "B", pri="NOW")
    nxt = task(e, key, "Next", pri="NEXT")
    out = e.close(a.id, "done", **kw(key))  # below a cap of 2
    assert out.endswith(f"G-W5 is red until NOW is refilled: NOW holds 1 ({b.id}); the cap is exactly 2; "
                        f"ask the owner which item to `task promote <id> NOW` (NEXT holds {nxt.id})")
    e.promote(nxt.id, "NOW", **kw(key))  # the remedy it names works
    assert guards(e, "G-W5") == []


# -- a close that leaves NOW short warns, and never refuses (CE-191, DEC-162, AC-186) -----------------

WARN = "; WARNING: G-W5 is red until NOW is refilled: "
DIGEST = "; say so in the owner digest"


def _closed(key, banner="; banner kept 2026-10-07b"):
    return f"session {key} closed: ledger entry written (1-line summary){banner}; owner messages not checked: no-session-id"


@pytest.mark.criterion("AC-186")
@pytest.mark.parametrize("next_", [2, 0])
def test_a_session_close_that_leaves_now_empty_while_items_stay_open_warns_on_its_first_line(eng, next_):
    """CE-191: the close succeeds and writes its entry as it would; the reply's one line ends with
    G-W5's text and the promote remedy, for the digest. Nothing of it reaches the entry."""
    key = started(eng)
    now = task(eng, key, "Now", pri="NOW")
    nxt = [task(eng, key, f"Next {i}", pri="NEXT").id for i in range(next_)]
    later = task(eng, key, "Later")
    eng.close(now.id, "done", **kw(key))
    out = eng.session_close(key, actor=ACTOR, rows=f"{now.id} (closed)", summary=["y"], receipts=receipts())
    assert "\n" not in out  # AC-19: one line
    assert out.startswith(f"session {key} closed: ledger entry written (1-line summary)")
    where = f"NEXT holds {', '.join(nxt)}" if nxt else "NEXT is empty; `task list` shows the rest"
    short = "NOW holds 0 (none); the cap is exactly 1"
    assert out.endswith(f"{WARN}{short}; ask the owner which item to `task promote <id> NOW` ({where}){DIGEST}"), out
    entry = eng.read_ledger().get(key)
    assert entry.kind == "close" and "WARNING" not in entry.text and "G-W5" not in entry.text
    assert [f.message for f in guards(eng, "G-W5")] == [short]  # the warning and the guard agree
    assert [eng.store.get(i).doc.get("pri") for i in [*nxt, later.id]] == ["NEXT"] * next_ + ["LATER"]  # nothing promoted


@pytest.mark.criterion("AC-186")
def test_a_session_close_says_nothing_of_g_w5_when_it_is_green_off_or_over_its_cap(tmp_path):
    """CE-191: quiet, and the reply is exactly what it was before, when NOW holds an item, when
    nothing is open, when G-W5 is off, and when NOW is over its cap (refilling is not the remedy)."""
    e = _engine(tmp_path / "a", copy.deepcopy(CONFIG))
    key = started(e)
    task(e, key, "Now", pri="NOW")
    task(e, key, "Later")
    assert e.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts()) == _closed(key)  # (a) NOW holds one

    e = _engine(tmp_path / "b", copy.deepcopy(CONFIG))
    key = started(e)
    only = task(e, key, "Only")
    e.close(only.id, "done", **kw(key))
    assert e.session_close(key, actor=ACTOR, rows=f"{only.id} (closed)", summary=["y"], receipts=receipts()) == _closed(key)  # (b) nothing open
    assert guards(e, "G-W5") == []

    cfg = copy.deepcopy(CONFIG)
    cfg["guards"] = {"off": [*cfg["guards"]["off"], "G-W5"]}
    e = _engine(tmp_path / "c", cfg)
    key = started(e)
    task(e, key, "Later")
    assert e.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts()) == _closed(key)  # (c) G-W5 off

    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["caps"] = {"NOW": 3}
    e = _engine(tmp_path / "d", cfg)
    key = started(e)
    for i in range(3):
        task(e, key, f"N{i}", pri="NOW")
    cfg["working"]["caps"] = {"NOW": 1}  # the owner lowers the cap: NOW is over it (the stub stays)
    (tmp_path / "d" / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    e = Engine(tmp_path / "d", today=lambda: TODAY)
    assert e.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts()) == _closed(key)  # (d) over the cap
    assert guards(e, "G-W5")[0].message.startswith("NOW holds 3 (") and guards(e, "G-W5")[0].message.endswith("); the cap is exactly 1")

    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["caps"] = {"NOW": 2}
    e = _engine(tmp_path / "e", cfg)
    key = started(e)
    b = task(e, key, "B", pri="NOW")
    nxt = task(e, key, "Next", pri="NEXT")
    out = e.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())  # (e) below a cap of 2: speaks
    assert out.endswith(f"{WARN}NOW holds 1 ({b.id}); the cap is exactly 2; ask the owner which item to `task promote <id> NOW` (NEXT holds {nxt.id}){DIGEST}"), out


@pytest.mark.criterion("AC-186")
def test_a_session_close_warns_of_an_empty_now_whoever_emptied_it(eng):
    """CE-191: the close hands the board on, so it says what it hands on; NOW was never filled
    this session (two LATER items only), and the close still warns."""
    key = started(eng)
    task(eng, key, "One")
    task(eng, key, "Two")
    out = eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    assert out.endswith(f"{WARN}NOW holds 0 (none); the cap is exactly 1; ask the owner which item to `task promote <id> NOW` (NEXT is empty; `task list` shows the rest){DIGEST}"), out


@pytest.mark.criterion("AC-186")
def test_a_session_close_with_an_empty_now_is_refused_for_the_same_reasons_as_ever(eng):
    """CE-191: the warning never refuses and never softens a refusal: with NOW empty and items open
    a malformed close is refused with its own message, before any write."""
    key = started(eng)
    task(eng, key, "One")
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match="the summary has 8 lines"):
        eng.session_close(key, actor=ACTOR, rows="x", summary=[f"line {i}" for i in range(8)], receipts=receipts())
    with pytest.raises(Refusal, match="no gate result"):
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts={"guards": "gate green"})
    assert (eng.root / "ledger.md").read_bytes() == before


@pytest.mark.criterion("AC-186")
def test_a_session_close_in_a_repo_with_no_board_kinds_closes_and_says_nothing_of_g_w5(tmp_path):
    """CE-191 fix round 1: `_now_refill` reads the board, which refuses when [working] names no board
    kinds, and `session_close` asks it after the entry is written: the close must stay quiet, not
    refuse with the entry already on disk."""
    cfg = copy.deepcopy(CONFIG)
    del cfg["working"]["board"]
    e = _engine(tmp_path, cfg)
    key = started(e)
    out = e.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(), housekeeping=False)
    assert out == _closed(key), out
    assert e.read_ledger().get(key).kind == "close"


@pytest.mark.criterion("AC-186")
def test_a_session_close_passes_over_a_board_record_that_does_not_parse(tmp_path):
    """CE-191 fix round 2: `_now_refill` reads the board after the entry is written, and a board
    record that does not parse (a hand edit in progress, legal under G-5) would refuse there,
    with the entry already on disk. It is passed over, as lint's G-W5 passes over it: the close
    returns, quiet while NOW holds its item, and warning with lint's G-W5 text when it does not."""
    def unparse(rec):
        rec.path.write_bytes(rec.path.read_bytes().replace(b"\n---\n", b"\n", 1))  # drop the closing fence
        with pytest.raises(Refusal, match="does not parse"):
            list(e.board_heads())

    e = _engine(tmp_path / "a", copy.deepcopy(CONFIG))
    key = started(e)
    task(e, key, "Now", pri="NOW")
    unparse(task(e, key, "Later"))
    out = e.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(), housekeeping=False)
    assert out == _closed(key), out
    assert e.read_ledger().get(key).kind == "close"

    e = _engine(tmp_path / "b", copy.deepcopy(CONFIG))
    key = started(e)
    task(e, key, "Later")
    unparse(task(e, key, "Broken", pri="NOW"))
    out = e.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(), housekeeping=False)
    short = "NOW holds 0 (none); the cap is exactly 1"
    assert out.endswith(f"{WARN}{short}; ask the owner which item to `task promote <id> NOW` (NEXT is empty; `task list` shows the rest){DIGEST}"), out
    assert [f.message for f in guards(e, "G-W5")] == [short]  # lint's G-W5 passes over it the same way
    assert e.read_ledger().get(key).kind == "close"

    e = _engine(tmp_path / "c", copy.deepcopy(CONFIG))  # `_now_left` shares the read: a `close` that empties NOW returns too (CE-36)
    key = started(e)
    now = task(e, key, "Now", pri="NOW")
    unparse(task(e, key, "Later"))
    assert e.close(now.id, "done", **kw(key)) == f"{now.id}: closed (done)"


@pytest.mark.criterion("AC-186")
def test_cli_session_close_with_an_empty_now_exits_zero_and_prints_the_warning(eng, capsys):
    key = started(eng)
    nxt = task(eng, key, "Next", pri="NEXT")
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    capsys.readouterr()
    assert main([*base, "session", "close", "--rows", "x", "--summary", "y", "--guards", "gate 3 passed", "--read", "board only", "--no-housekeeping"]) == 0
    out = capsys.readouterr().out
    assert "WARNING: G-W5 is red until NOW is refilled" in out and f"`task promote <id> NOW` (NEXT holds {nxt.id})" in out and out.rstrip().endswith("say so in the owner digest"), out
    assert eng.read_ledger().get(key).kind == "close"


@pytest.mark.criterion("AC-12")
def test_state_and_status_disagreeing_fails_lint(eng):
    key = started(eng)
    rec = task(eng, key)
    eng.store.set(rec.id, {"state": "closed"}, **kw(key))  # a hand edit that skips `close`
    assert [f.path for f in eng.lint() if f.guard == "G-W4"] == [rec.path.relative_to(eng.root).as_posix()]


@pytest.mark.criterion("AC-13")
def test_list_filters_and_sorts_without_reading_bodies(eng):
    key = started(eng)
    a = task(eng, key, "Later one", pri="LATER")
    b = task(eng, key, "The now one", pri="NOW")
    c = task(eng, key, "Next one", pri="NEXT")
    d = task(eng, key, "Done one", pri="NEXT")
    eng.set(c.id, {"labels": "infra, docs"}, **kw(key))
    eng.close(d.id, "done", **kw(key))
    for rec in (a, b, c, d):  # a body no reader could decode: listing must never touch it
        rec.path.write_bytes(rec.path.read_bytes() + b"\n\xff\xfe not utf-8 \xff\n")
    lines = eng.list()
    assert [ln.split()[1] for ln in lines] == [b.id, c.id, a.id]
    assert all("\n" not in ln for ln in lines)
    assert [ln.split()[1] for ln in eng.list(pri="NEXT")] == [c.id]
    assert [ln.split()[1] for ln in eng.list(label="docs")] == [c.id]
    assert [ln.split()[1] for ln in eng.list(state="closed")] == [d.id]
    assert len(eng.list(state=None)) == 4


def test_cli_strings_are_coerced_by_the_declared_types(eng):
    key = started(eng)
    rec = task(eng, key)
    eng.set(rec.id, {"labels": "[a, b]", "due": "2026-10-09"}, **kw(key))
    eng.store.config.kind("task").types["due"] = "date"
    eng.set(rec.id, {"due": "2026-10-09"}, **kw(key))
    text = rec.path.read_text(encoding="utf-8")
    assert "labels: [a, b]\n" in text and "due: 2026-10-09\n" in text
    with pytest.raises(Refusal, match="not a date"):
        eng.set(rec.id, {"due": "tomorrow"}, **kw(key))
    with pytest.raises(Refusal, match="use promote"):
        eng.set(rec.id, {"pri": "NOW"}, **kw(key))


def test_promote_respects_the_tier_caps_and_dep_resolves_ids(eng):
    key = started(eng)
    a = task(eng, key, pri="NOW")
    b = task(eng, key)
    with pytest.raises(Refusal, match="NOW already holds 1") as exc:
        eng.promote(b.id, "NOW", **kw(key))
    assert "`task promote <id> LATER`" in exc.value.remedy  # CE-244
    eng.promote(a.id, "NEXT", **kw(key))
    eng.promote(b.id, "NOW", **kw(key))
    assert eng.store.get(b.id).doc.get("moved") == key
    eng.dep(b.id, add=[a.id], **kw(key))
    assert eng.store.get(b.id).doc.get("deps") == [a.id]
    with pytest.raises(Refusal, match="no record CE-99"):
        eng.dep(b.id, add=["CE-99"], **kw(key))


def test_comment_section_and_show_slice_the_body(eng):
    key = started(eng)
    rec = task(eng, key)
    for i in range(7):
        eng.comment(rec.id, f"note {i}", **kw(key))
    eng.section(rec.id, "Traps", "- mind the gap", **kw(key))
    out = eng.show(rec.id)
    assert "showing 5 of 7 log entries" in out and out.index("note 6") < out.index("note 2")
    assert "note 1" not in out
    assert eng.show(rec.id, section="Traps").endswith("- mind the gap\n")


def _g_d3_engine(root, off):
    (root / "context.toml").write_text(_toml({**CONFIG, "guards": {"off": ["G-D9", *off]}}), encoding="utf-8")
    return Engine(root, today=lambda: TODAY)


def test_task_new_refuses_a_body_citing_an_id_that_is_no_record(eng):
    """CE-213: the write-time twin of G-D3 for a board item: refused before any byte, so the next milestone cannot commit lint red."""
    key = started(eng)
    before = (eng.root / "ops.jsonl").read_bytes()
    with pytest.raises(Refusal, match="ASK-99") as exc:
        task(eng, key, body="Waits for ASK-99.\n\n## Log\n")
    assert "backticks" in exc.value.remedy and "Nothing was written" in exc.value.remedy
    assert (eng.root / "ops.jsonl").read_bytes() == before and not list(eng.store.records("task"))
    task(eng, key, "Quoted", body="Another repo's `ASK-99`.\n\n> and ASK-98 in a quote\n\n## Log\n")
    held = eng.store.reserve("task", 1, **kw(key))[0]
    task(eng, key, "Reserved", body=f"Waits for {held}.\n")
    [theirs] = eng.store.reserve("task", 1, session="2026-10-12e", actor=ACTOR)
    with pytest.raises(Refusal, match=theirs):
        task(eng, key, "Theirs", body=f"Waits for {theirs}.\n")
    off = _g_d3_engine(eng.root, ["G-D3"])
    task(off, key, "Off", body="Waits for ASK-99.\n")
    assert [f for f in off.lint() if f.guard == "G-D3"] == []  # off, so lint does not read it either


def test_task_new_lets_a_body_cite_its_own_auto_allocated_id(eng):
    """CE-213: lint passes a body naming the record it sits in, so the twin allows the id `store.new` will take, not only a given `--id`."""
    key = started(eng)
    first = task(eng, key, "First")
    pre, num = first.id.rsplit("-", 1)
    nxt = f"{pre}-{int(num) + 1}"
    second = task(eng, key, "Second", body=f"This is {nxt}.\n")
    assert second.id == nxt
    with pytest.raises(Refusal, match=f"{pre}-99"):
        task(eng, key, "Third", body=f"Not {pre}-99.\n")


def test_ask_new_refuses_the_same_citation(eng):
    key = started(eng)
    with pytest.raises(Refusal, match="ASK-99"):
        eng.ask_new("Q?", body=ASK_BODY.replace("the shorter way round.", "the shorter way round, see ASK-99."), **kw(key))
    assert not list(eng.store.records("question"))


def test_task_section_refuses_only_the_citation_it_adds(eng):
    key = started(eng)
    off = _g_d3_engine(eng.root, ["G-D3"])
    old = task(off, key, "Old red", body="Waits for ASK-99.\n\n## Traps\n\n## Log\n")
    shut = task(off, key, "Shut", body="Waits for ASK-98.\n\n## Traps\n\n## Log\n")
    off.close(shut.id, msg="done", **kw(key))
    on = Engine(_g_d3_engine(eng.root, []).root, today=lambda: TODAY)
    on.section(old.id, "Traps", "- nothing cited", **kw(key))  # the old red is lint's, not this write's
    with pytest.raises(Refusal, match="CE-99"):
        on.section(old.id, "Traps", "- needs CE-99", **kw(key))
    with pytest.raises(Refusal, match=re.escape("CE-1 § No such heading")):
        on.section(old.id, "Traps", "- see CE-1 § No such heading", **kw(key))
    on.section(shut.id, "Traps", "- needs CE-99", **kw(key))  # lint skips a closed item
    assert "needs CE-99" not in on.store.get(old.id).doc.body


def _links_engine(root, links=("tasks",), off=()):
    """G-D3 reading the board, beside a source file to cite and two files of one bare name."""
    (root / "context.toml").write_text(_toml({**CONFIG, "guards": {"off": ["G-D9", *off], "links": list(links)}}), encoding="utf-8")
    for rel, text in (("src/mod.py", "class Thing: ...\n"), ("a/dup.py", "Thing = 1\n"), ("b/dup.py", "Thing = 2\n")):
        (root / rel).parent.mkdir(exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    return Engine(root, today=lambda: TODAY)


@pytest.mark.criterion("AC-302")
@pytest.mark.parametrize("cite, why", [("`src/gone.py::Thing`", "does not exist"), ("`src/mod.py::Gone`", "has no `Gone`"), ("`dup.py::Thing`", "names 2 files")])
def test_task_new_refuses_a_file_symbol_lint_would_fail(eng, cite, why):
    key = started(eng)
    on = _links_engine(eng.root)
    before = _bytes(eng.root)
    with pytest.raises(Refusal, match=why) as exc:
        task(on, key, body=f"Change {cite}.\n\n## Log\n")
    assert "(new)" in exc.value.remedy and _bytes(eng.root) == before


@pytest.mark.criterion("AC-302")
def test_task_new_takes_a_good_one_a_new_one_and_a_fenced_one_and_lint_agrees(eng):
    key = started(eng)
    on = _links_engine(eng.root)
    task(on, key, body="`src/mod.py::Thing`, `src/mod.py::Later` (new), `src/later.py::x`(new).\n\n```\n`src/gone.py::x`\n```\n\n## Log\n\n- `src/gone.py::y`\n")
    assert [f for f in on.lint() if f.guard == "G-D3"] == []


@pytest.mark.criterion("AC-302")
@pytest.mark.parametrize("links, off", [(("docs",), ()), (("tasks",), ("G-D3",))])
def test_task_new_asks_nothing_of_a_file_symbol_where_lint_would_not_read_it(eng, links, off):
    key = started(eng)
    (eng.root / "docs").mkdir()
    task(_links_engine(eng.root, links, off), key, body="`src/gone.py::Thing`\n\n## Log\n")


@pytest.mark.criterion("AC-302")
def test_task_section_judges_only_what_it_adds_wherever_the_old_reds_move(eng):
    key = started(eng)
    off = _links_engine(eng.root, off=["G-D3"])
    old = task(off, key, "Old red", body="## Traps\n\n- one\n\n## Read first\n\nASK-99 and `src/gone.py::X`.\n\n## Log\n")
    on = _links_engine(eng.root)
    on.section(old.id, "Traps", "- one\n- two\n- three", **kw(key))  # the old reds move down
    with pytest.raises(Refusal, match="src/gone.py"):
        on.section(old.id, "Traps", "- `src/gone.py::X`", **kw(key))  # a second copy is this write's
    with pytest.raises(Refusal, match="ASK-99"):
        on.section(old.id, "Traps", "- ASK-99", **kw(key))
    with pytest.raises(Refusal, match="has no `Gone`"):
        on.section(old.id, "Traps", "- `src/mod.py::Gone`", **kw(key))
    on.section(old.id, "Traps", "- `src/mod.py::Gone` (new)", **kw(key))


def _bytes(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file() and p.suffix != ".lock" and ".git" not in p.parts}


@pytest.mark.criterion("AC-255")
def test_task_comment_refuses_an_id_that_is_no_record(eng):
    """CE-312: a Log entry is never edited, so the id is checked before it is written."""
    key = started(eng)
    rec = task(eng, key)
    before = _bytes(eng.root)
    with pytest.raises(Refusal, match=r"comment on CE-1 names ASK-99, which is no record"):
        eng.comment(rec.id, "the other repo's ASK-99 is untouched", **kw(key))
    assert _bytes(eng.root) == before
    eng.comment(rec.id, "the other repo's `ASK-99` is untouched\n> ASK-99 said the other", **kw(key))
    [mine] = eng.store.reserve("question", 1, session=key, actor=ACTOR)
    eng.comment(rec.id, f"will file {mine}", **kw(key))
    [theirs] = eng.store.reserve("question", 1, session=started(eng), actor=ACTOR)
    with pytest.raises(Refusal, match=rf"names {theirs},"):
        eng.comment(rec.id, f"will file {theirs}", **kw(key))


@pytest.mark.criterion("AC-255")
@pytest.mark.parametrize("text,token", [
    ("see CE-1CE-2 now", "CE-1CE-2"),
    ("see AC-9CE-1", "AC-9CE-1"),
    ("CE-1/CE-2, CE-1,CE-2 and CE-1..2", ""),
    ("CE-1-CE-2 and CE-1-slug", ""),
    ("UTF-8UTF-16 text", ""),
    ("CE-1`x`CE-2", ""),
])
def test_ids_run_together_are_refused_and_lint_red_at_rest(eng, text, token):
    key = started(eng)
    rec, _ = task(eng, key), task(eng, key, "Another")

    def g_d3():
        return [f.message for f in eng.lint() if f.guard == "G-D3"]

    if not token:
        eng.comment(rec.id, text, **kw(key))
        eng.new("task", "Third", body=text, **kw(key))
        assert g_d3() == []
        return
    said = f"runs ids together: {token}"
    with pytest.raises(Refusal, match=said):
        eng.comment(rec.id, text, **kw(key))
    with pytest.raises(Refusal, match=said):
        eng.new("task", "Third", body=text, **kw(key))
    path = eng.store.get(rec.id).path
    path.write_text(path.read_text(encoding="utf-8").replace("## Log", f"{text}\n\n## Log", 1), encoding="utf-8")
    assert any(m.startswith("line ") and said in m for m in g_d3()), g_d3()


@pytest.mark.criterion("AC-306")
@pytest.mark.parametrize("banner,seen,said", [("Durable.", "stale-hash", "the banner changed since you read it"), ("", "", "has not been written since orient generates")])
def test_a_close_names_the_banners_refusal_with_the_rest(eng, banner, seen, said):
    """CE-376: one refusal, not a second try for the banner."""
    key = started(eng)
    if not banner:  # no close has cut the banner: an old entry that says nothing of it
        (eng.root / "ledger.md").write_text((eng.root / "ledger.md").read_text(encoding="utf-8").replace("  - banner: set\n", ""), encoding="utf-8")
    before = _bytes(eng.root)
    with pytest.raises(Refusal) as r:
        eng.session_close(key, actor=ACTOR, summary=["built it"], receipts={}, banner=banner, seen=seen)
    assert "2 things are missing or wrong" in r.value.message and "no `guards` receipt" in r.value.message and said in r.value.message, r.value.message
    assert _bytes(eng.root) == before


@pytest.mark.criterion("AC-306")
def test_a_close_checks_its_questions_again_as_it_writes(eng, monkeypatch):
    """CE-376: what turned up after the first check still refuses the close, and the stub stays open."""
    key = started(eng)
    real = eng._no_scratch
    filed: list[str] = []

    def filing(texts):
        if not filed:
            filed.append("")
            filed[0] = eng.ask_new("Late?", body=ASK_BODY, pri="NEXT", **kw(key)).id
        real(texts)

    monkeypatch.setattr(eng, "_no_scratch", filing)
    with pytest.raises(Refusal, match="which sit at NOW or NEXT") as r:
        eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    assert filed[0] in r.value.message
    assert eng.read_ledger().get(key).kind == "open"


@pytest.mark.criterion("AC-255")
@pytest.mark.parametrize("field,named", [("rows", "close's rows"), ("summary", "close's summary line 2"), ("owed", "close's Still owed line 1")])
@pytest.mark.parametrize("bad,said", [("ASK-99", "names ASK-99"), ("CE-1CE-2", "runs ids together: CE-1CE-2")])
def test_session_close_refuses_an_unknown_or_run_together_id_before_any_write(eng, field, named, bad, said):
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-qm", "init"]):
        subprocess.run(["git", "-C", str(eng.root), "-c", "user.email=a@b", "-c", "user.name=a", *args], check=True, capture_output=True)
    key = started(eng)
    task(eng, key)
    eng.store.new("baton", {"title": "old", "session": "2026-10-06a", "state": "open"}, "body\n", **kw(key))  # housekeeping owes its expiry
    given = {"rows": "CE-1 (open)", "summary": ["built it", "and more"], "owed": []}
    given[field] = {"rows": f"CE-1 (open), {bad}", "summary": ["built it", f"see {bad}"], "owed": [f"check {bad}"]}[field]
    before = _bytes(eng.root)
    with pytest.raises(Refusal, match=f"{named} {said}"):
        eng.session_close(key, actor=ACTOR, receipts=receipts(), housekeeping=True, **given)
    assert _bytes(eng.root) == before
    given[field] = {"rows": f"CE-1 (open), `{bad}`", "summary": ["built it", f"see `{bad}`"], "owed": [f"check `{bad}`"]}[field]
    out = eng.session_close(key, actor=ACTOR, receipts=receipts(), housekeeping=True, **given)
    assert "baton expire: 1 operation" in out, out


@pytest.mark.criterion("AC-255")
@pytest.mark.parametrize("text,ok", [
    ("```\nASK-99\n```\nand then", True), ("~~~\nASK-99\n~~~", True), ("> ASK-99 said so\n\nand then", True),
    ("```\nout\n```\nsee ASK-99", False), ("> quoted\n\nsee ASK-99", False), ("---\nsee: ASK-99\n---", False),
])
def test_a_text_opening_with_a_fence_or_a_quote_is_read_past_it(eng, text, ok):
    key = started(eng)
    rec = task(eng, key)
    given = {"rows": "CE-1 (open)", "summary": ["built it"], "owed": []}
    if not ok:
        with pytest.raises(Refusal, match="comment on CE-1 names ASK-99"):
            eng.comment(rec.id, text, **kw(key))
        for field, value in (("rows", text), ("summary", [text])):
            with pytest.raises(Refusal, match="close's .* names ASK-99"):
                eng.session_close(key, actor=ACTOR, receipts=receipts(), **{**given, field: value})
        return
    eng.comment(rec.id, text, **kw(key))
    eng.session_close(key, actor=ACTOR, receipts=receipts(), **{**given, "summary": [text]})


@pytest.mark.criterion("AC-255")
def test_a_comment_citing_an_alias_is_written(eng):
    """An alias of a configured series is refused by the engine, so this one is planted, as from before the series was."""
    key = started(eng)
    rec = task(eng, key)
    path = eng.new("task", "Old", extra={"aliases": ["T-7"]}, **kw(key)).path
    path.write_text(path.read_text(encoding="utf-8").replace("T-7", "ASK-7"), encoding="utf-8")
    eng.comment(rec.id, "see ASK-7", **kw(key))
    assert "see ASK-7" in eng.store.get(rec.id).doc.body


def test_a_mechanical_comment_is_not_checked(eng):
    key = started(eng)
    rec = task(eng, key)
    eng.comment(rec.id, "a commit subject naming ASK-99 and CE-1CE-2", mechanical=True, **kw(key))
    assert "CE-1CE-2" in eng.store.get(rec.id).doc.body


def test_with_g_d3_off_no_id_is_refused(tmp_path):
    e = _g_d3_engine(tmp_path, off=("G-D3",))
    key = started(e)
    rec = task(e, key)
    bad = "ASK-99 and CE-1CE-2"
    e.comment(rec.id, bad, **kw(key))
    e.new("task", "Another", body=bad, **kw(key))
    e.session_close(key, actor=ACTOR, rows=f"CE-1 (open), {bad}", summary=[bad], owed=[bad], receipts=receipts(), banner="Durable.", seen="none")


def _ask_body(level):
    h = "#" * level
    return (f"{h} Question\n\nwhich way?\n\n{h} Context\n\na fixture's question.\n\n{h} Options\n\n- A. this way\n- B. that way\n\n"
            f"{h} Recommendation\n\nA, since it is the shorter way round.\n\n## Log\n")


OWNER_TEXT = "A, but not yet.\n\n## not a heading of yours\nsee ASK-99\n**Recommendation:** x"


def test_ask_comment_records_the_owners_words_verbatim_and_leaves_the_question_open(eng):
    """CE-208: the words sit byte-exact inside a blockquote, so none of their lines opens a part, ends the section or cites a record."""
    key = started(eng)
    q = eng.ask_new("Which way?", body=ASK_BODY, **kw(key))
    out = eng.ask_comment(q.id, "\r\n" + OWNER_TEXT.replace("\n", "\r\n") + "\r\n", **kw(key))
    rec = eng.store.get(q.id)
    section = okf.get_section(rec.doc.body, "Owner words")
    quote = "\n".join("  > " + ln if ln else "  >" for ln in OWNER_TEXT.split("\n"))
    assert section == f"- {key} (2026-10-08), the owner's words, verbatim (recorded by {ACTOR}):\n\n{quote}"
    assert rec.doc.get("state") == "open" and rec.doc.get("last_asked") == key  # re-stamped, as ask later does
    assert rec.doc.body.index("## Owner words") < rec.doc.body.index("## Log")
    sha = okf.body_sha(OWNER_TEXT).split(":", 1)[1][:12]
    assert f"owner words recorded under ## Owner words (sha256 {sha}); still open" in rec.doc.body and "still open" in out
    assert [f for f in eng.lint() if f.guard in ("G-D3", "G-W4")] == []
    eng.ask_comment(q.id, "and B for the second part", **kw(key))
    assert okf.get_section(eng.store.get(q.id).doc.body, "Owner words").count("the owner's words, verbatim") == 2
    assert json.loads((eng.root / "ops.jsonl").read_text(encoding="utf-8").splitlines()[-1])["op"] == "ask.comment"


@pytest.mark.parametrize("level", [2, 3])
def test_ask_comment_leaves_every_other_part_as_it_was(eng, level):
    key = started(eng)
    for body in (ASK_BODY, _ask_body(level)):
        q = eng.ask_new("Which way?", body=body, **kw(key))
        before, problems = G.ask_parts(eng.store.get(q.id).doc.body), G.ask_problems(eng.store.get(q.id).doc.body)
        eng.ask_comment(q.id, OWNER_TEXT, **kw(key))
        after = G.ask_parts(eng.store.get(q.id).doc.body)
        assert {k: v for k, v in after.items() if k != "owner words"} == before and "owner words" in after
        assert G.ask_problems(eng.store.get(q.id).doc.body) == problems


def test_ask_comment_refuses_a_question_whose_parts_are_level_one_headings(eng):
    key = started(eng)
    q = eng.ask_new("Which way?", body=_ask_body(1), **kw(key))
    before = (eng.root / "ops.jsonl").read_bytes()
    with pytest.raises(Refusal, match="would change the part") as exc:
        eng.ask_comment(q.id, OWNER_TEXT, **kw(key))
    assert "level 2" in exc.value.remedy and (eng.root / "ops.jsonl").read_bytes() == before
    assert "Owner words" not in eng.store.get(q.id).doc.body


def test_ask_comment_refuses_a_closed_question_a_task_and_empty_words(eng):
    key = started(eng)
    q = eng.ask_new("Which way?", body=ASK_BODY, **kw(key))
    t = task(eng, key)
    with pytest.raises(Refusal, match="no owner words"):
        eng.ask_comment(q.id, " \n ", **kw(key))
    with pytest.raises(Refusal, match="not an owner question"):
        eng.ask_comment(t.id, "w", **kw(key))
    eng.ask_answer(q.id, "A", title="A it is", **kw(key))
    with pytest.raises(Refusal, match="is not open") as exc:
        eng.ask_comment(q.id, "w", **kw(key))
    assert "record amend" in exc.value.remedy


def test_ask_comment_takes_its_words_one_way_through_the_cli(eng, capsys, tmp_path):
    key = started(eng)
    q = eng.ask_new("Which way?", body=ASK_BODY, **kw(key))
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    words = tmp_path / "words.md"
    words.write_text("A, but not yet\n\nsecond line\n", encoding="utf-8")
    assert main([*base, "ask", "comment", q.id, "--file", str(words)]) == 0, capsys.readouterr().err
    assert "  > second line" in okf.get_section(eng.store.get(q.id).doc.body, "Owner words")
    capsys.readouterr()
    assert main([*base, "ask", "comment", q.id, "inline words"]) == 0, capsys.readouterr().err
    n = okf.get_section(eng.store.get(q.id).doc.body, "Owner words").count("verbatim")
    assert main([*base, "ask", "comment", q.id, "both", "--file", str(words)]) == 2  # CE-73: the words one way
    assert main([*base, "ask", "comment", q.id]) == 2
    assert okf.get_section(eng.store.get(q.id).doc.body, "Owner words").count("verbatim") == n


def test_section_refuses_owner_words_on_a_question(eng):
    key = started(eng)
    q = eng.ask_new("Which way?", body=ASK_BODY, **kw(key))
    with pytest.raises(Refusal, match="only `ask comment` appends"):
        eng.section(q.id, "Owner words", "forged", **kw(key))
    t = task(eng, key)
    eng.section(t.id, "Owner words", "a task may hold the heading", **kw(key))


def test_ask_answer_cites_the_earlier_owner_words(eng):
    key = started(eng)
    plain = eng.ask_new("Plain?", body=ASK_BODY, **kw(key))
    eng.ask_answer(plain.id, "blue", title="Blue", **kw(key))
    first = next(eng.store.records("decision"))
    assert first.doc.body.lstrip("\n") == f'Owner, answering {plain.id}: *"blue"*\n'  # no comment, the old form byte for byte
    q = eng.ask_new("Which way?", body=ASK_BODY, **kw(key))
    eng.ask_comment(q.id, "A, but not yet", **kw(key))
    eng.ask_comment(q.id, "B is out", **kw(key))
    eng.ask_answer(q.id, "A now", title="A now", **kw(key))
    dec = [r for r in eng.store.records("decision") if r.doc.get("answers") == q.id][0]
    assert f"{q.id} § Owner words (2 entries, {key})." in dec.doc.body
    assert dec.doc.body.lstrip("\n").startswith(f'Owner, answering {q.id}: *"A now"*\n\nEarlier owner words')
    assert [f for f in eng.lint() if f.guard in ("G-D3", "G-I3")] == []
    r = eng.ask_new("Delegated?", body=ASK_BODY, **kw(key))
    eng.ask_comment(r.id, "you decide, mostly", **kw(key))
    eng.ask_answer(r.id, "you decide", title="Delegated", ruling="B", ruled_by=ACTOR, **kw(key))
    d2 = [x for x in eng.store.records("decision") if x.doc.get("answers") == r.id][0]
    assert f"{r.id} § Owner words" in d2.doc.body and d2.doc.body.index("§ Owner words") < d2.doc.body.index("## Ruling")
    assert [f for f in eng.lint() if f.guard in ("G-D3", "G-I3")] == []


def test_ask_answer_cites_earlier_words_after_a_multi_line_quote_never_inside_it(eng):
    """CE-208: owner words over several lines (`ask answer --file`) stay one whole quote; the
    engine's citation follows its closing `"*`, in both the plain and the delegated form."""
    key = started(eng)
    words = "line one of the answer\n\nline two of the answer"
    q = eng.ask_new("Which way?", body=ASK_BODY, **kw(key))
    eng.ask_comment(q.id, "A, but not yet", **kw(key))
    eng.ask_answer(q.id, words, title="Two lines", **kw(key))
    dec = [r for r in eng.store.records("decision") if r.doc.get("answers") == q.id][0]
    assert dec.doc.body.lstrip("\n").startswith(f'Owner, answering {q.id}: *"{words}"*\n\nEarlier owner words on {q.id}')
    r = eng.ask_new("Delegated?", body=ASK_BODY, **kw(key))
    eng.ask_comment(r.id, "you decide, mostly", **kw(key))
    eng.ask_answer(r.id, words, title="Delegated", ruling="B", ruled_by=ACTOR, **kw(key))
    d2 = [x for x in eng.store.records("decision") if x.doc.get("answers") == r.id][0]
    assert d2.doc.body.lstrip("\n").startswith(f'Owner, answering {r.id} by delegating the ruling to {ACTOR}: *"{words}"*\n\nEarlier owner words on {r.id}')
    assert d2.doc.body.index("§ Owner words") < d2.doc.body.index("## Ruling")
    assert [f for f in eng.lint() if f.guard in ("G-D3", "G-I3")] == []


def test_show_leaves_a_body_that_names_placeholder_unchanged(eng):
    """CE-212: `show` sets the shown Log directly, so a body naming PLACEHOLDER reads back whole."""
    key = started(eng)
    rec = task(eng, key)
    eng.section(rec.id, "Traps", "- `guards.py::ASK_PLACEHOLDER_RE` and the bare word PLACEHOLDER", **kw(key))
    for i in range(7):
        eng.comment(rec.id, f"note {i}", **kw(key))
    out = eng.show(rec.id)
    assert out.count("guards.py::ASK_PLACEHOLDER_RE") == 1 and out.count("the bare word PLACEHOLDER") == 1
    assert "showing 5 of 7 log entries" in out and out.index("note 6") < out.index("note 2")
    empty = task(eng, key, "Quiet")
    assert eng.show(empty.id).rstrip().endswith("## Log")


# -- owner questions -----------------------------------------------------------------------


def test_answer_records_the_owner_words_as_a_decision_and_unblocks(eng):
    key = started(eng)
    q = eng.ask_new("Red or blue?", body=ASK_BODY, **kw(key))
    t = task(eng, key, deps=[q.id])
    out = eng.ask_answer(q.id, "blue, obviously", title="Blue", **kw(key))
    dec = next(eng.store.records("decision"))
    assert dec.doc.get("actor") == "owner" and dec.doc.get("answers") == q.id
    assert '"blue, obviously"' in dec.doc.body
    assert eng.store.get(q.id).doc.get("state") == "closed"
    assert out.endswith(f"unblocked {t.id}")


# -- one reply over several questions (CE-209) ---------------------------------------------


def _asked(eng, key, n=3, **extra):
    return [eng.ask_new(f"Which way {i}?", body=ASK_BODY, **{"pri": "LATER", **extra}, **kw(key)) for i in range(n)]


def _ids_of(qs):
    return ",".join(q.id for q in qs)


def _decisions_by_answer(eng):
    return {r.doc.get("answers"): r for r in eng.store.records("decision")}


@pytest.mark.criterion("AC-319")
def test_one_reply_answers_several_questions_with_one_decision_each(eng):
    key = started(eng)
    a, b, c = _asked(eng, key)
    out = eng.ask_answer(f"{a.id}, {b.id},{c.id}", "okay to all", title=["First", "Second", "Third"], **kw(key))
    assert out == f"{a.id}, {b.id}, {c.id}: answered as DEC-1, DEC-2, DEC-3, closed; unblocked none"
    decs = _decisions_by_answer(eng)
    assert [decs[q.id].doc.get("title") for q in (a, b, c)] == ["First", "Second", "Third"]
    for q in (a, b, c):
        d = decs[q.id]
        assert d.doc.get("actor") == "owner"
        assert d.doc.body.lstrip("\n") == f'Owner, answering {q.id}: *"okay to all"*\n\nThe same reply answered {a.id}, {b.id} and {c.id}.\n'
        closed = eng.store.get(q.id).doc
        assert closed.get("state") == "closed" and closed.get("answered")["decision"] == d.id
    assert [f for f in eng.lint() if f.guard in ("G-D3", "G-I3", "G-D10", "G-W4", "G-W7")] == []


def _third(kind, eng, key):
    """A third id that cannot take the batch's answer."""
    if kind == "unknown":
        return "ASK-99"
    if kind == "a task":
        return task(eng, key, "Not a question").id
    q = _asked(eng, key, 1)[0]
    if kind == "closed":
        eng.ask_answer(q.id, "done already", title="Done", **kw(key))
    elif kind == "answered":
        eng.store.set(q.id, {"answered": {"on": TODAY, "session": key, "decision": "DEC-9"}}, **kw(key))
    else:
        _decide(eng, key, q.id, [_owner(eng, key).id])
    return q.id


@pytest.mark.criterion("AC-319")
@pytest.mark.parametrize("kind,said", [("closed", "is already closed"), ("answered", "was already answered"), ("a task", "is not an owner question"),
                                       ("unknown", "ASK-99"), ("agent", "was decided by an agent")])
def test_a_batch_with_one_bad_id_writes_nothing(eng, kind, said):
    key = started(eng)
    a, b = _asked(eng, key, 2)
    bad = _third(kind, eng, key)
    before = _bytes(eng.root)
    with pytest.raises(Refusal, match=said):
        eng.ask_answer(f"{a.id},{b.id},{bad}", "okay to all", title=["A", "B", "C"], **kw(key))
    assert _bytes(eng.root) == before


@pytest.mark.criterion("AC-319")
def test_a_batch_names_every_bad_id_in_one_refusal(eng):
    key = started(eng)
    a = _asked(eng, key, 1)[0]
    t = task(eng, key)
    with pytest.raises(Refusal) as r:
        eng.ask_answer(f"{a.id},{t.id},ASK-99", "okay to all", title=["A", "B", "C"], **kw(key))
    assert r.value.message.startswith("2 things are missing or wrong") and t.id in r.value.message and "ASK-99" in r.value.message


@pytest.mark.criterion("AC-319")
def test_a_write_that_fails_on_the_second_question_leaves_nothing(eng, monkeypatch):
    key = started(eng)
    a, b = _asked(eng, key, 2)
    before = _bytes(eng.root)
    real = eng.store._write

    def failing(path, doc):
        if path == b.path:
            raise OSError("disk full")
        real(path, doc)

    monkeypatch.setattr(eng.store, "_write", failing)
    with pytest.raises(OSError, match="disk full"):
        eng.ask_answer(f"{a.id},{b.id}", "okay to all", title=["A", "B"], **kw(key))
    assert _bytes(eng.root) == before


@pytest.mark.criterion("AC-319")
@pytest.mark.parametrize("ids,over,said", [
    ("{a},{b},{c}", {"title": ["A", "B"]}, "2 titles for 3 questions"),
    ("{a},{b}", {"title": "A"}, "1 title for 2 questions"),
    ("{a},{b},{a}", {"title": ["A", "B", "C"]}, "named twice"),
    ("{a},{b}", {"title": [], "grant": True}, "one question at a time"),
    ("{a},{b}", {"title": ["A", "B"], "ruling": "B", "ruled_by": ACTOR}, "one question at a time"),
    ("{a}", {"title": ["A", "B"]}, "2 titles for one question"),
])
def test_a_batch_that_is_put_wrongly_writes_nothing(eng, ids, over, said):
    key = started(eng)
    a, b, c = _asked(eng, key)
    before = _bytes(eng.root)
    with pytest.raises(Refusal, match=said):
        eng.ask_answer(ids.format(a=a.id, b=b.id, c=c.id), "okay", **over, **kw(key))
    assert _bytes(eng.root) == before


@pytest.mark.criterion("AC-319")
@pytest.mark.parametrize("way", ["argument", "file", "engine"])
def test_question_ids_are_the_owners_words_only_where_no_shell_split_them(eng, capsys, tmp_path, way):
    """An unquoted `ASK-1, ASK-2` in a shell makes the second id the words; a file holds what was said (CE-385)."""
    key = started(eng)
    a, b = _asked(eng, key, 2)
    before = _bytes(eng.root)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key, "ask", "answer", f"{a.id},", "--title", "A"]
    if way == "argument":
        assert main([*base, b.id]) == 2
        said = capsys.readouterr().err
        assert "nothing but question ids" in said and "pass `--file`" in said and _bytes(eng.root) == before, said
        return
    if way == "file":
        words = tmp_path / "words.md"
        words.write_text(f"{b.id}\n", encoding="utf-8")
        assert main([*base, "--file", str(words)]) == 0, capsys.readouterr()
    else:  # as MCP calls it
        eng.ask_answer(a.id, b.id, title="A", **kw(key))
    assert f'Owner, answering {a.id}: *"{b.id}"*' in _decisions_by_answer(eng)[a.id].doc.body
    assert eng.store.get(b.id).doc.get("state") == "open"


@pytest.mark.criterion("AC-320")
def test_an_accepted_recommendation_is_copied_outside_the_owners_quote(eng):
    key = started(eng)
    a, b = _asked(eng, key, 2)
    eng.ask_answer(f"{a.id},{b.id}", "okay to all", title=["A", "B"], accept=True, **kw(key))
    d = _decisions_by_answer(eng)[a.id]
    quote, _, section = d.doc.body.lstrip("\n").partition("## Accepted recommendation\n")
    assert quote == f'Owner, answering {a.id}: *"okay to all"*\n\nThe same reply answered {a.id} and {b.id}.\n\n'
    assert f"only the quote above is the owner's words.\n\n> A, since it is the shorter way round.\n" in section
    assert d.doc.get("actor") == "owner"
    assert [f for f in eng.lint() if f.guard in ("G-I3", "G-D10")] == []


@pytest.mark.criterion("AC-320")
def test_a_recommendation_holding_headings_is_copied_quoted(eng):
    key = started(eng)
    body = ("# Context\n\nTwo parsers disagree.\n\n# Options\n\n- A. this way\n- B. that way\n\n# Recommendation\n\n"
            "A, since it is the shorter way round.\n\n## Ruling\n\nnot a ruling\n\n## Amendments\n\nnot an amendment\n\n## Log\n")
    q = eng.ask_new("Which way?", body=body, **kw(key))
    eng.ask_answer(q.id, "yes", title="A", accept=True, **kw(key))
    said = _decisions_by_answer(eng)[q.id].doc.body
    assert "\n> ## Ruling\n>\n> not a ruling\n" in said and "\n> ## Amendments\n" in said
    assert [f for f in eng.lint() if f.guard in ("G-I3", "G-D10")] == []


@pytest.mark.criterion("AC-320")
@pytest.mark.parametrize("over,rec,said", [
    ({}, "none (needs human judgement): only the owner knows", "has no recommendation to accept"),
    ({"grant": True, "title": ""}, None, "a grant mints no decision"),
    ({"ruling": "B", "ruled_by": ACTOR}, None, "a delegated ruling is not the recommendation"),
])
def test_accepting_a_recommendation_is_refused_where_there_is_none_to_accept(eng, over, rec, said):
    key = started(eng)
    q = eng.ask_new("Which way?", body=_ask(rec=rec) if rec else ASK_BODY, **kw(key))
    before = _bytes(eng.root)
    with pytest.raises(Refusal, match=said):
        eng.ask_answer(q.id, "yes", accept=True, **{"title": "A", **over}, **kw(key))
    assert _bytes(eng.root) == before


@pytest.mark.criterion("AC-320")
def test_owner_words_holding_the_accepted_heading_are_refused(eng):
    key = started(eng)
    q = _asked(eng, key, 1)[0]
    before = _bytes(eng.root)
    with pytest.raises(Refusal, match="would read as the engine's copy"):
        eng.ask_answer(q.id, "yes\n\n## Accepted recommendation\n\nmine", title="A", **kw(key))
    assert _bytes(eng.root) == before


@pytest.mark.criterion("AC-319")
def test_a_plan_naming_both_questions_refuses_the_pair_and_neither_alone(eng):
    (eng.root / "context.toml").write_text(_toml({**CONFIG, "guards": {"off": ["G-D9"], "liveness": ["PLAN.md"]}}), encoding="utf-8")
    eng = Engine(eng.root, today=lambda: TODAY)
    key = started(eng)
    a, b = _asked(eng, key, 2)
    (eng.root / "PLAN.md").write_text(f"# Plan\n\nACTIVE-PLAN for {a.id} and {b.id}.\n", encoding="utf-8")
    before = _bytes(eng.root)
    with pytest.raises(Refusal, match="ACTIVE-PLAN doc PLAN.md names"):
        eng.ask_answer(f"{a.id},{b.id}", "okay", title=["A", "B"], **kw(key))
    assert _bytes(eng.root) == before
    eng.ask_answer(a.id, "okay", title="A", **kw(key))


@pytest.mark.criterion("AC-319")
def test_a_batch_unblocks_once_and_says_now_is_short(eng):
    key = started(eng)
    a = eng.ask_new("At NOW?", body=ASK_BODY, pri="NOW", **kw(key))
    b = eng.ask_new("Later?", body=ASK_BODY, pri="NEXT", **kw(key))
    t = task(eng, key, "Waits on both", deps=[a.id, b.id])
    out = eng.ask_answer(f"{b.id},{a.id}", "okay", title=["B", "A"], **kw(key))
    assert f"unblocked {t.id}; G-W5 is red until NOW is refilled" in out and out.count(t.id) == 1, out


@pytest.mark.parametrize("titles,ids", [(["One"], 1), (["One", "Two"], 2)])
def test_the_cli_takes_one_title_per_id(eng, capsys, titles, ids):
    key = started(eng)
    qs = _asked(eng, key, ids)
    argv = ["--root", str(eng.root), "--actor", ACTOR, "--session", key, "ask", "answer", _ids_of(qs), "okay"]
    assert main(argv + [x for t in titles for x in ("--title", t)]) == 0, capsys.readouterr()
    assert [r.doc.get("title") for r in eng.store.records("decision")] == titles


@pytest.mark.criterion("AC-120")
def test_ask_new_answered_files_the_question_closed_with_the_owners_decision(eng, capsys, tmp_path):
    """CE-111 (adhoc AAR entry 14): a question put through the chat tool, with no ask record,
    was answered there; `ask new --answered` records the question and the answer in one op, the
    decision being the one `ask answer` writes, so no decision is built by hand."""
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    for n in range(5):  # NEXT is full of questions; an answered question never holds a place in it
        eng.ask_new(f"Next {n}?", body=ASK_BODY, **kw(key))
    with pytest.raises(Refusal, match="NEXT already holds 5 of 5 owner questions"):
        eng.ask_new("Still open?", body=ASK_BODY, **kw(key))
    t = task(eng, key, title="Waits on the colour")
    words = tmp_path / "words.md"
    words.write_text('blue, "obviously"\n\nnot red\n', encoding="utf-8")
    argv = ["ask", "new", "Red or blue?", "--answered-file", str(words), "--decision-title", "Blue", "--blocks", t.id]
    assert main([*base, *argv]) == 0, capsys.readouterr().err
    out = capsys.readouterr().out
    q = eng.store.get(next(r for r in eng.store.heads("question") if r.doc.get("state") == "closed").id)
    assert out.startswith(f"{q.id}: filed as answered in chat, recorded as DEC-1") and f"unblocked {t.id}" in out, out
    assert q.doc.get("state") == "closed" and q.doc.get("status") == "deprecated" and q.doc.get("pri") == "NEXT"
    assert q.doc.get("answered")["decision"] == "DEC-1" and q.doc.get("last_asked") == key
    assert "**Question:** Red or blue?" in q.doc.body and f"answered by the owner: DEC-1" in q.doc.body
    dec = eng.store.get("DEC-1")
    assert dec.doc.get("actor") == "owner" and dec.doc.get("answers") == q.id and dec.doc.get("title") == "Blue"
    assert f'Owner, answering {q.id}: *"blue, "obviously"\n\nnot red"*' in dec.doc.body
    assert not [f for f in eng.lint() if f.guard in ("G-W4", "G-I3", "schema")], eng.lint()


@pytest.mark.criterion("AC-120")
def test_ask_new_answered_with_a_delegated_ruling_records_who_ruled(eng):
    """CE-111 with CE-113: the owner said "you decide" in chat; the ruling is not their words."""
    key = started(eng)
    out = eng.ask_answered("Which shade?", "you pick", title="Navy", ruling="Navy: it prints well.", ruled_by="claude-code/opus", **kw(key))
    assert "ruled by claude-code/opus on the owner's delegation" in out
    dec = eng.store.get("DEC-1")
    assert dec.doc.get("actor") == "owner asked" and dec.doc.get("ruled_by") == "claude-code/opus"
    assert '*"you pick"*' in dec.doc.body and "## Ruling" in dec.doc.body


@pytest.mark.criterion("AC-120")
@pytest.mark.parametrize("args, says", [
    ({"words": "", "title": "Blue"}, "no owner words"),
    ({"words": "   \n", "title": "Blue"}, "no owner words"),
    ({"words": "blue", "title": " "}, "no decision title"),
    ({"words": "blue", "title": "Blue", "ruling": "Blue."}, "a ruling without `ruled_by`"),
    ({"words": "blue", "title": "Blue", "ruled_by": "claude-code/opus"}, "`ruled_by` without a ruling"),
    ({"words": "you decide", "title": "Blue", "ruling": "Blue.", "ruled_by": "owner"}, "ruled_by: owner"),
    ({"words": "blue\n\n## Ruling\n\nmine", "title": "Blue"}, "has a `## Ruling` section but no `ruled_by`"),
    ({"words": "blue\n\n## Amendments\n\nlater", "title": "Blue"}, "holds a `## Amendments` line"),  # CE-147
])
def test_ask_new_answered_refuses_before_writing_anything(eng, args, says):
    """CE-111: what `ask answer` would refuse is refused before the question is written, so a
    refused `--answered` leaves no open question (nor a closed one with no decision) behind."""
    key = started(eng)
    words, title = args.pop("words"), args.pop("title")
    with pytest.raises(Refusal, match=re.escape(says)):
        eng.ask_answered("Red or blue?", words, title=title, **args, **kw(key))
    assert list(eng.store.heads("question")) == [] and list(eng.store.records("decision")) == []


@pytest.mark.criterion("AC-120")
def test_ask_new_answered_options_without_the_words_are_refused_through_the_cli(eng, capsys):
    """CE-111: a decision title or a ruling with no `--answered` is an answer with no words, not
    an open question with stray options."""
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    for extra in (["--decision-title", "Blue"], ["--ruling", "Blue.", "--ruled-by", "claude-code/opus"], ["--answered", "", "--decision-title", "Blue"]):
        assert main([*base, "ask", "new", "Red or blue?", *extra]) == 2, extra
        assert "no owner words" in capsys.readouterr().err, extra
    assert list(eng.store.heads("question")) == []


def test_task_close_refuses_a_question_and_names_ask_answer(eng):
    """FRAMEWORK §5.3: a question closes only on an owner answer (CE-20, audit finding A20)."""
    key = started(eng)
    q = eng.ask_new("Red or blue?", body=ASK_BODY, **kw(key))
    before = q.path.read_bytes()
    with pytest.raises(Refusal, match=f"{q.id} is an owner question") as exc:
        eng.close(q.id, "decided it myself", **kw(key))
    assert f"ask answer {q.id}" in exc.value.remedy
    assert q.path.read_bytes() == before  # nothing written
    out = eng.ask_answer(q.id, "blue", title="Blue", **kw(key))  # the one way it closes
    assert out.startswith(f"{q.id}: answered as DEC-")
    assert eng.store.get(q.id).doc.get("state") == "closed"


def test_task_reopen_refuses_an_answered_question_and_names_the_decision_ops(eng):
    """CE-31: an answered question never reopens; its answer is a decision, so the remedy is
    to amend or supersede that decision, or ask a new question. `answered:` is never cleared."""
    cfg = copy.deepcopy(CONFIG)  # this test supersedes a decision, as the remedy says
    cfg["kinds"]["decision"]["enums"]["decision_status"] = ["PROVISIONAL", "BUILT", "SUPERSEDED"]
    (eng.root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    eng = Engine(eng.root, today=lambda: TODAY)
    key = started(eng)
    q = eng.ask_new("Red or blue?", body=ASK_BODY, **kw(key))
    eng.ask_answer(q.id, "blue", title="Blue", **kw(key))
    dec = eng.store.get(q.id).doc.get("answered")["decision"]
    before = q.path.read_bytes()
    with pytest.raises(Refusal, match=f"{q.id} was answered by the owner") as exc:
        eng.reopen(q.id, "the owner changed their mind", **kw(key))
    for op in (f"record amend {dec}", f"decision supersede {dec}", "ask new"):
        assert op in exc.value.remedy
    assert q.path.read_bytes() == before  # nothing written, `answered:` kept
    # the remedy runs as written: each command it names is a real CLI command
    other = eng.ask_answer(eng.ask_new("Which shade?", body=ASK_BODY, **kw(key)).id, "navy", title="Navy", **kw(key)).split()[3].rstrip(",")
    (eng.root / "ask.md").write_text(ASK_BODY, encoding="utf-8")  # CE-44: a follow-up states its context, options and recommendation
    fill = {'"<words>"': '"navy, not blue"', '"<question>"': '"Which shade of blue?"', "<new DEC>": other, "<ask.md>": (eng.root / "ask.md").as_posix()}
    commands = re.findall(r"`((?:record amend|ask new|decision supersede) [^`]*)`", exc.value.remedy)
    assert len(commands) == 3
    for command in commands:
        for k, v in fill.items():
            command = command.replace(k, v)
        assert main(["--root", str(eng.root), "--session", key, "--actor", ACTOR, *shlex.split(command)]) == 0, command
    # after the supersede, the refusal names the decision that stands now, not the replaced one
    with pytest.raises(Refusal) as exc:
        eng.reopen(q.id, "again", **kw(key))
    assert f"was {dec}, superseded by {other}" in exc.value.remedy
    assert f"decision supersede {other}" in exc.value.remedy and f"decision supersede {dec}" not in exc.value.remedy


def test_ask_answer_refuses_an_open_question_that_already_carries_answered(eng):
    """CE-31: a by-hand reopen leaves a question open and answered (G-W4); a second `ask answer`
    would make two decisions answer it and hide that G-W4 failure."""
    key = started(eng)
    q = eng.ask_new("Red or blue?", body=ASK_BODY, **kw(key))
    eng.ask_answer(q.id, "blue", title="Blue", **kw(key))
    dec = eng.store.get(q.id).doc.get("answered")["decision"]
    eng.store.set(q.id, {"state": "open", "closed": None}, unset=("status",), **kw(key))  # a hand reopen
    before = q.path.read_bytes()
    decisions = sorted(p.name for p in (eng.root / "decisions").glob("*.md"))
    with pytest.raises(Refusal, match=rf"{q.id} was already answered by the owner \({dec}\)") as exc:
        eng.ask_answer(q.id, "red", title="Red", **kw(key))
    assert "restore `state: closed`" in exc.value.remedy and f"record amend {dec}" in exc.value.remedy
    assert q.path.read_bytes() == before  # `answered:` still names the first decision
    assert sorted(p.name for p in (eng.root / "decisions").glob("*.md")) == decisions  # no second decision


def test_task_set_cannot_clear_answered_to_get_round_the_reopen_refusal(eng):
    key = started(eng)
    q = eng.ask_new("Red or blue?", body=ASK_BODY, **kw(key))
    eng.ask_answer(q.id, "blue", title="Blue", **kw(key))
    for call in ({"raw": {"answered": ""}}, {"raw": {}, "unset": ("answered",)}):
        with pytest.raises(Refusal, match="`answered` is changed by an operation"):
            eng.set(q.id, call["raw"], unset=call.get("unset", ()), **kw(key))
    assert eng.store.get(q.id).doc.get("answered")


def test_task_reopen_still_repairs_a_question_closed_without_an_answer(eng):
    """A pre-CE-20 `task close ASK-n` (audit A20) left no `answered:`: reopening it is the repair."""
    key = started(eng)
    q = eng.ask_new("Red or blue?", body=ASK_BODY, **kw(key))
    eng.store.set(q.id, {"state": "closed", "status": "deprecated", "closed": key}, **kw(key))  # the old close
    assert eng.reopen(q.id, "closed without an answer (A20)", **kw(key)) == f"{q.id}: reopened"
    assert eng.store.get(q.id).doc.get("state") == "open"


def test_an_open_question_carrying_answered_fails_lint(eng):
    """G-W4 at rest (CE-31): a by-hand reopen of an answered question leaves it open and answered."""
    key = started(eng)
    q = eng.ask_new("Red or blue?", body=ASK_BODY, **kw(key))
    eng.ask_answer(q.id, "blue", title="Blue", **kw(key))
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []
    eng.store.set(q.id, {"state": "open", "closed": None}, unset=("status",), **kw(key))  # a hand reopen
    found = [f for f in eng.lint() if f.guard == "G-W4"]
    assert [f.path for f in found] == [q.path.relative_to(eng.root).as_posix()]
    assert "carries `answered:`" in found[0].message and "decision supersede" in found[0].remedy


# -- one-off grants (CE-190, DEC-162, DEC-247 to DEC-250) ---------------------------------


def _decisions(eng):
    return sorted(p.name for p in (eng.root / "decisions").glob("*.md")) if (eng.root / "decisions").exists() else []


def test_a_grant_records_the_owners_words_on_the_question_and_mints_no_decision(eng):
    """CE-190: `ask answer --grant` closes the question with the words verbatim under its own `##
    Grant`, hashed into `answered:`, writes a `granted:` line in the stub, and mints no decision."""
    key = started(eng)
    q = eng.ask_new("May I push?", body=ASK_BODY, **kw(key))
    t = task(eng, key, title="Waits on the push", deps=[q.id])
    out = eng.ask_answer(q.id, "yes, push it once the gate is green", grant=True, **kw(key))
    assert out.startswith(f"{q.id}: granted by the owner (a one-off permission") and f"unblocked {t.id}" in out, out
    assert out.endswith("quote the words in this session's close summary"), out
    assert list(eng.store.records("decision")) == [] and _decisions(eng) == []
    rec = eng.store.get(q.id)
    section = f'Owner, granting {q.id}: *"yes, push it once the gate is green"*'
    assert okf.get_section(rec.doc.body, "Grant") == section
    assert rec.doc.body.index("## Grant") < rec.doc.body.index("## Log")
    answered = rec.doc.get("answered")
    assert "decision" not in answered and answered["session"] == key and answered["on"] == TODAY
    assert answered["grant"].startswith("sha256:") and answered["grant"] == okf.body_sha(section)
    assert rec.doc.get("state") == "closed" and rec.doc.get("status") == "deprecated" and rec.doc.get("closed") == key
    assert "granted by the owner, a one-off permission: no decision" in rec.doc.body
    assert eng.read_ledger().get(key).field("granted") == q.id
    assert not [f for f in eng.lint() if f.guard in ("G-W4", "G-W7", "schema")], eng.lint()


@pytest.mark.parametrize("args, says", [
    ({"words": "yes", "title": "Push", "grant": True}, "a grant mints no decision"),
    ({"words": "yes", "ruling": "r", "ruled_by": "claude-code/x", "grant": True}, "a grant with a ruling"),
    ({"words": "yes", "ruled_by": "claude-code/x", "grant": True}, "a grant with a ruling"),
    ({"words": "  ", "grant": True}, "a grant with no owner words"),
    ({"words": "yes\n## Amendments\nno", "grant": True}, "`## ` heading line"),
    ({"words": "ok\n## Ruling\nx", "grant": True}, "`## ` heading line"),
    ({"words": "blue", "title": ""}, "with no decision title"),
    ({"words": "blue", "title": "  "}, "with no decision title"),
])
def test_a_grant_or_an_untitled_answer_is_refused_before_anything_is_written(eng, args, says):
    """CE-190 (DEC-249, DEC-250): each refusal leaves the question, the decisions and the ledger
    as they were."""
    key = started(eng)
    q = eng.ask_new("May I push?", body=ASK_BODY, **kw(key))
    before = (q.path.read_bytes(), _decisions(eng), (eng.root / "ledger.md").read_bytes(), (eng.root / "ops.jsonl").read_bytes())
    words = args.pop("words")
    with pytest.raises(Refusal, match=re.escape(says)) as exc:
        eng.ask_answer(q.id, words, **args, **kw(key))
    if not args.get("grant"):
        assert "--title" in exc.value.remedy and "--grant" in exc.value.remedy
    assert (q.path.read_bytes(), _decisions(eng), (eng.root / "ledger.md").read_bytes(), (eng.root / "ops.jsonl").read_bytes()) == before


def test_a_grant_is_refused_without_an_open_stub_or_a_ledger_and_on_an_answered_question(eng, tmp_path):
    """CE-190 (DEC-249): the `granted:` line needs an open stub; the existing refusals still hold."""
    key = started(eng)
    q = eng.ask_new("May I push?", body=ASK_BODY, **kw(key))
    with pytest.raises(Refusal, match="has no open ledger stub"):
        eng.ask_answer(q.id, "yes", grant=True, **kw("2026-10-08z"))
    eng.ask_answer(q.id, "yes", grant=True, **kw(key))
    with pytest.raises(Refusal, match="already closed"):
        eng.ask_answer(q.id, "yes again", grant=True, **kw(key))
    eng.store.set(q.id, {"state": "open", "closed": None}, unset=("status",), **kw(key))  # a hand reopen
    with pytest.raises(Refusal, match=rf"{q.id} was already answered by the owner \(a one-off grant\)"):
        eng.ask_answer(q.id, "yes again", grant=True, **kw(key))
    cfg = copy.deepcopy(CONFIG)
    del cfg["working"]["ledger"]
    bare = _engine(tmp_path / "bare", cfg)
    q2 = bare.ask_new("May I push?", body=ASK_BODY, **kw("2026-10-08a"))
    with pytest.raises(Refusal, match=r"\[working\] ledger names no ledger"):
        bare.ask_answer(q2.id, "yes", grant=True, **kw("2026-10-08a"))
    assert bare.store.get(q2.id).doc.get("state") == "open"


def test_the_close_carries_the_grants_and_refuses_a_summary_that_does_not_quote_them(eng):
    """CE-190 (DEC-248): two grants in one session give `granted: ASK-1, ASK-2`; the close needs
    each one's words in its summary, whitespace collapsed, and the engine writes no line itself."""
    key = started(eng)
    q1 = eng.ask_new("May I push?", body=ASK_BODY, **kw(key))
    q2 = eng.ask_new("May I tag?", body=ASK_BODY, **kw(key))
    eng.ask_answer(q1.id, "yes,\npush it", grant=True, **kw(key))
    eng.ask_answer(q2.id, "tag it", grant=True, **kw(key))
    assert eng.read_ledger().get(key).field("granted") == f"{q1.id}, {q2.id}"
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match="does not quote the owner's words of 2 one-off grants") as exc:
        eng.session_close(key, actor=ACTOR, rows="x", summary=["did it"], receipts=receipts())
    assert f'`{q1.id} granted: "yes, push it"`' in exc.value.remedy and f'`{q2.id} granted: "tag it"`' in exc.value.remedy
    with pytest.raises(Refusal, match="does not quote the owner's words of a one-off grant ") as exc:
        eng.session_close(key, actor=ACTOR, rows="x", summary=["did it", f'{q1.id} granted: "yes, push it"'], receipts=receipts())
    assert q2.id in exc.value.remedy and q1.id not in exc.value.remedy
    assert (eng.root / "ledger.md").read_bytes() == before
    eng.session_close(key, actor=ACTOR, rows="x", summary=[f'{q1.id} granted: "yes,  push   it"', f'{q2.id} granted: "tag it"'], receipts=receipts())
    entry = eng.read_ledger().get(key)
    assert entry.receipt("granted") == f"{q1.id}, {q2.id}"
    assert L.items(entry, "summary") == [f'{q1.id} granted: "yes,  push   it"', f'{q2.id} granted: "tag it"']  # as the closer wrote it


def test_a_hand_edit_of_a_grants_words_fails_lint_and_task_section_cannot_write_them(eng):
    """CE-190 (DEC-247): G-W4 checks the `## Grant` words against the hash in `answered:`."""
    key = started(eng)
    q = eng.ask_new("May I push?", body=ASK_BODY, **kw(key))
    eng.ask_answer(q.id, "yes, push it", grant=True, **kw(key))
    rel = q.path.relative_to(eng.root).as_posix()
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []
    with pytest.raises(Refusal, match="only `ask answer --grant` writes"):
        eng.section(q.id, "Grant", "x", **kw(key))
    text = q.path.read_text(encoding="utf-8")
    q.path.write_text(text.replace("yes, push it", "yes, push and tag it"), encoding="utf-8")  # a hand edit
    found = [f for f in eng.lint() if f.guard == "G-W4"]
    assert [f.path for f in found] == [rel] and "not the words its hash was taken of" in found[0].message, found
    assert "owner words are never edited" in found[0].remedy
    q.path.write_text(re.sub(r"## Grant\n\n.*?\n\n", "", text, flags=re.DOTALL), encoding="utf-8")  # the section deleted
    found = [f for f in eng.lint() if f.guard == "G-W4"]
    assert [f.path for f in found] == [rel] and "has no `## Grant` section" in found[0].message, found
    q.path.write_text(text, encoding="utf-8")
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []


def test_a_granted_question_never_reopens_and_its_remedies_name_no_decision(eng):
    """CE-190: the reopen refusal and G-W4's open-and-answered failure say "a one-off grant", and
    their remedy names `ask new`, never a `<DEC>` to amend or supersede."""
    key = started(eng)
    q = eng.ask_new("May I push?", body=ASK_BODY, **kw(key))
    eng.ask_answer(q.id, "yes, push it", grant=True, **kw(key))
    with pytest.raises(Refusal, match=f"{q.id} was answered by the owner") as exc:
        eng.reopen(q.id, "the owner changed their mind", **kw(key))
    assert "a one-off grant" in exc.value.remedy and "ask new" in exc.value.remedy and "## Grant" in exc.value.remedy
    assert "<DEC>" not in exc.value.remedy and "record amend" not in exc.value.remedy
    eng.store.set(q.id, {"state": "open", "closed": None}, unset=("status",), **kw(key))  # a hand reopen
    found = [f for f in eng.lint() if f.guard == "G-W4"]
    assert len(found) == 1 and "carries `answered:` (a one-off grant)" in found[0].message, found
    assert "<DEC>" not in found[0].remedy and "decision supersede" not in found[0].remedy


def test_the_cli_grants_through_ask_answer_and_ask_new_answered(eng, capsys, tmp_path):
    """CE-190: `ask answer --grant` needs no --title; `ask new --answered-file --grant` files the
    question closed with no decision; a grant with a decision title is refused."""
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    words = tmp_path / "w.md"
    words.write_text("yes, push it\n", encoding="utf-8")
    q = eng.ask_new("May I push?", body=ASK_BODY, **kw(key))
    assert main([*base, "ask", "answer", q.id, "--file", str(words), "--grant"]) == 0, capsys.readouterr().err
    assert capsys.readouterr().out.startswith(f"{q.id}: granted by the owner")
    assert main([*base, "ask", "new", "May I tag?", "--answered-file", str(words), "--grant"]) == 0, capsys.readouterr().err
    out = capsys.readouterr().out
    q2 = eng.store.get(max((r.id for r in eng.store.heads("question")), key=lambda i: int(i.split("-")[1])))
    assert q2.id != q.id and out.startswith(f"{q2.id}: filed as granted in chat (a one-off permission"), out
    assert q2.doc.get("state") == "closed" and "grant" in q2.doc.get("answered") and "--grant" in q2.doc.body
    assert _decisions(eng) == []
    assert main([*base, "ask", "new", "May I release?", "--answered-file", str(words), "--grant", "--decision-title", "T"]) == 2
    assert "a grant mints no decision" in capsys.readouterr().err
    (tmp_path / "ask.md").write_text(ASK_BODY, encoding="utf-8")
    heads = len(list(eng.store.heads("question")))
    assert main([*base, "ask", "new", "May I release?", "--body-file", str(tmp_path / "ask.md"), "--grant"]) == 2  # a grant with no words is no open question
    assert "no owner words" in capsys.readouterr().err and len(list(eng.store.heads("question"))) == heads
    assert main([*base, "ask", "answer", eng.ask_new("Red?", body=ASK_BODY, **kw(key)).id, "--file", str(words)]) == 2
    assert "no decision title" in capsys.readouterr().err
    assert eng.read_ledger().get(key).field("granted") == f"{q.id}, {q2.id}"


# -- batons and pauses (AC-14, AC-15) ------------------------------------------------------


def _git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout


@pytest.mark.criterion("AC-14")
def test_pause_open_records_branch_and_dirty_paths_from_git_and_commits_only_itself(eng):
    """Itself, its op log line and the writes riding along (DEC-36: the session start before it
    is no milestone, so its stub rides with the pause), and nothing else. Its list of
    uncommitted paths leaves out what its own commit carries (INV-45)."""
    root = eng.root
    _git(root, "init", "-q", "-b", "feature-x")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    key = started(eng)
    (root / "wip.py").write_text("x = 1\n", encoding="utf-8")
    (root / "HANDOFF.md").write_text("# changed\n", encoding="utf-8")
    _git(root, "add", "HANDOFF.md")  # staged by someone else: must not go into the commit
    out = eng.pause_open("half-built parser", "run the gate, then commit wip.py", evidence="docs/evidence/x.md", **kw(key))
    rec = next(eng.store.records("pause"))
    assert rec.doc.get("branch") == "feature-x"
    assert set(rec.doc.get("uncommitted")) == {"wip.py", "HANDOFF.md"}
    committed = _git(root, "show", "--name-only", "--format=", "HEAD").split()
    assert sorted(committed) == sorted([rec.path.relative_to(root).as_posix(), "ops.jsonl", "ledger.md"])
    status = _git(root, "status", "--porcelain")
    assert "wip.py" in status and "M  HANDOFF.md" in status
    assert rec.id in out and re.search(r"; committed [0-9a-f]{7,}$", out), out


@pytest.mark.criterion("AC-156")
def test_pause_resume_names_the_paused_sessions_open_tasks_this_session_has_not_named(eng):
    """CE-152: the reply names the paused session's tasks still open that the resumer has not named
    (not a closed one, not one already named), and applies nothing: the procedures step does."""
    paused = started(eng)
    one, two, three = (task(eng, paused, t).id for t in ("One", "Two", "Three"))
    eng.session_tasks([one, two, three], **kw(paused))
    eng.close(three, msg="done", **kw(paused))
    rec = _pause_record(eng, paused)
    eng.session_pause(paused, actor=ACTOR, rows="x", deferred="y")
    key = started(eng)
    eng.session_tasks([one], **kw(key))
    before = (eng.root / "ledger.md").read_bytes()
    out = eng.pause_resume(rec.id, **kw(key))
    assert out == f"{rec.id}: resumed by {key}; {paused} named tasks still open that this session does not: {two} (if you take up its request, `session tasks {two}`)"
    assert (eng.root / "ledger.md").read_bytes() == before
    assert eng.read_ledger().get(key).field(L.TASKS) == one


@pytest.mark.criterion("AC-156")
def test_pause_resume_says_nothing_more_when_the_paused_session_named_no_tasks(eng):
    """CE-152: no tasks line, a session resuming its own pause, a paused session with no ledger entry,
    and a paused session whose every task the resumer named or closed: the plain reply, no error."""
    paused = started(eng)
    rec = _pause_record(eng, paused)
    eng.session_pause(paused, actor=ACTOR, rows="x", deferred="y")
    key = started(eng)
    assert eng.pause_resume(rec.id, **kw(key)) == f"{rec.id}: resumed by {key}"  # no tasks line

    own = _pause_record(eng, key)
    assert eng.pause_resume(own.id, **kw(key)) == f"{own.id}: resumed by {key}"  # its own pause

    ghost = _pause_record(eng, "2026-10-01z")
    assert eng.read_ledger().get("2026-10-01z") is None
    assert eng.pause_resume(ghost.id, **kw(key)) == f"{ghost.id}: resumed by {key}"  # no entry

    other = started(eng)
    done = task(eng, other, "Done").id
    eng.session_tasks([done], **kw(other))
    eng.close(done, msg="done", **kw(other))
    last = _pause_record(eng, other)
    eng.session_pause(other, actor=ACTOR, rows="x", deferred="y")
    assert eng.pause_resume(last.id, **kw(key)) == f"{last.id}: resumed by {key}"  # every task closed


def test_pause_open_lists_paths_as_they_are_on_disk_not_as_git_quotes_them(eng):
    """`git status` without -z quotes a non-ASCII path (core.quotepath) and writes a rename as
    `old -> new`; the pause reads -z, so it lists a path by its real name, a rename's both ends,
    and never a quoted spelling the carried set cannot match (CE-66). A rename is listed by its
    new path only, as manual-mode § context-engine pause open says."""
    root = eng.root
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "core.quotepath", "true")  # git's default, whatever this machine sets
    (root / "old name.md").write_text("x\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    key = started(eng)
    (root / "café notes.md").write_text("é\n", encoding="utf-8")
    _git(root, "mv", "old name.md", "new name.md")
    eng.pause_open("half-built parser", "run the gate", **kw(key))
    rec = next(eng.store.records("pause"))
    assert set(rec.doc.get("uncommitted")) == {"café notes.md", "new name.md"}


def test_status_paths_reads_the_nul_separated_porcelain():
    """A rename's source is a field of its own, read and dropped, never taken for an entry (its
    `ld.md` would be a path); a path keeps its quotes and arrows (CE-66)."""
    z = 'R  new.md\0old.md\0?? a -> b.md\0 M "q".md\0C  copy.md\0orig.md\0'
    assert status_paths(z) == ["new.md", "a -> b.md", '"q".md', "copy.md"]


def test_the_pause_commit_ends_with_a_session_trailer(eng):
    """Every agent commit ends with `Session: <key>` (DEC-22, CE-22), the engine's own included."""
    root = eng.root
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    key = started(eng)
    eng.pause_open("half-built parser", "run the gate", **kw(key))
    message = _git(root, "log", "-1", "--format=%B")
    trailers = subprocess.run(["git", "interpret-trailers", "--parse"], cwd=root, input=message, check=True, capture_output=True, text=True).stdout
    assert trailers.splitlines() == [f"Session: {key}", "Co-Authored-By: Claude <noreply@anthropic.com>"], message  # CE-197


def test_the_runbook_pause_commit_carries_the_same_trailer():
    """manual-mode § pause open is the hand fallback of the same commit (CE-22): it must not drift."""
    from pathlib import Path

    section = (Path(__file__).resolve().parents[1] / "src" / "context_engine" / "kit" / "docs" / "runbooks" / "manual-mode" / "pause-open.md").read_text(encoding="utf-8")  # CE-325: its own file
    assert '--trailer "Session: <key>" --trailer "Co-Authored-By: <name> <email>"' in section  # one trailer paragraph (CE-197)


@pytest.mark.criterion("AC-15")
def test_a_baton_older_than_two_sessions_fails_lint_and_housekeeping_files_a_task(eng):
    k1 = started(eng)
    eng.baton_add("stamp the decisions", "ran out of time", **kw(k1))
    eng.session_close(k1, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    live = started(eng)  # a write names an open session (CE-310), so the expiry runs under this one
    for _ in range(2):  # it survives the next two sessions
        assert [f for f in eng.lint() if f.guard == "G-W3"] == []
        assert eng.expire_batons(session=live) == "expired 0: none"
        k = started(eng)
        eng.session_close(k, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    k3 = started(eng)
    g = [f for f in eng.lint() if f.guard == "G-W3"]
    assert len(g) == 1 and "BTN-1" in g[0].message
    out = eng.expire_batons(session=k3)
    assert out == "expired 1: BTN-1->CE-1"
    assert eng.store.get("BTN-1").doc.get("state") == "expired"
    made = eng.store.get("CE-1")
    assert made.doc.get("source") == "BTN-1" and made.doc.get("state") == "open"
    assert [f for f in eng.lint() if f.guard == "G-W3"] == []


WORDS150 = " ".join(f"word{i:02d}" for i in range(22))  # 153 characters, every word 6 long


def _cut_at_a_word(title, step, limit):
    assert len(title) <= limit and title.endswith("...")
    head = title[:-3]
    assert step.startswith(head) and step[len(head)] == " "  # the cut falls at a word end


def test_baton_and_pause_titles_cut_at_a_word_with_an_ellipsis(eng):
    """CE-244: a long step is cut at a word and says so, not through one (DEC-68: mechanical)."""
    root = eng.root
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    key = started(eng)
    eng.baton_add(WORDS150, "", **kw(key))
    _cut_at_a_word(eng.store.get("BTN-1").doc.get("title"), WORDS150, 100)
    eng.baton_add("a short step", "", **kw(key))
    assert eng.store.get("BTN-2").doc.get("title") == "a short step"
    eng.pause_open(WORDS150, "run the gate", **kw(key))
    _cut_at_a_word(next(eng.store.records("pause")).doc.get("title"), WORDS150, 100)


def test_an_expired_batons_task_title_is_cut_at_a_word(eng):
    k1 = started(eng)
    long_title = WORDS150  # a hand-written baton can hold a title the engine would have cut at 100
    eng.store.new("baton", {"title": long_title, "session": k1, "state": "open", "created": TODAY.isoformat(), "why": ""}, "step\n", session=k1, actor=ACTOR)
    eng.session_close(k1, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    for _ in range(2):
        k = started(eng)
        eng.session_close(k, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    k3 = started(eng)
    assert eng.expire_batons(session=k3) == "expired 1: BTN-1->CE-1"
    made = eng.store.get("CE-1").doc.get("title")
    assert made.startswith("Expired BTN-1: word00") and len(made) <= 120 and made.endswith("...")
    _cut_at_a_word(made, f"Expired BTN-1: {long_title}", 120)


def test_the_brief_refusal_says_how_much_to_cut(eng):
    """CE-244: `new` and `set` both name the excess and quote where the cap falls."""
    key = started(eng)
    brief = "".join(chr(97 + i % 26) for i in range(143))
    with pytest.raises(Refusal) as new_exc:
        task(eng, key, brief=brief)
    rec = task(eng, key)
    with pytest.raises(Refusal) as set_exc:
        eng.set(rec.id, {"brief": brief}, **kw(key))
    for exc in (new_exc, set_exc):
        assert "23 over the cap of 120" in exc.value.message
        assert "cut at least 23" in exc.value.remedy and f'"...{brief[90:120]}"' in exc.value.remedy and "constraint" in exc.value.remedy


def test_baton_done_needs_evidence(eng):
    key = started(eng)
    eng.baton_add("push", "", **kw(key))
    with pytest.raises(Refusal, match="without evidence"):
        eng.baton_done("BTN-1", " ", **kw(key))
    eng.baton_done("BTN-1", "pushed abc123", **kw(key))
    assert eng.store.get("BTN-1").doc.get("state") == "done"


# -- banner (AC-16) ----------------------------------------------------------------------


@pytest.mark.criterion("AC-16")
def test_banner_set_refuses_a_stale_hash_and_takes_a_fresh_one(eng):
    key = started(eng)
    seen = eng.banner().sha
    note = eng.root / "HANDOFF.md"
    note.write_text(note.read_text(encoding="utf-8").replace("where things stand", "where things stand now"), encoding="utf-8")
    before = note.read_bytes()
    with pytest.raises(Refusal, match="changed since you read it"):
        eng.banner_set("- my banner", seen, **kw(key))
    assert note.read_bytes() == before
    eng.banner_set("- my banner", eng.banner().sha, **kw(key))
    b = eng.banner()
    assert (b.key, b.text) == (key, "- my banner")
    assert note.read_text(encoding="utf-8").endswith("## Board\n\n| a | b |\n")


def test_banner_set_says_how_many_lines_went_and_warns_when_most_of_a_long_banner_goes(eng):
    """CE-76 (F32 of docs/evidence/adhoc-dryrun-2026-10-14.md): a one-line banner replaced 113 lines
    of durable facts and said only `banner replaced`."""
    key = started(eng)
    out = eng.banner_set("- one\n- two", eng.banner().sha, **kw(key))
    assert out.startswith(f"banner replaced (lines 1 -> 2), key {key}") and "WARNING" not in out
    long = "\n".join(f"- durable fact {i}" for i in range(12))
    eng.banner_set(long, eng.banner().sha, **kw(key))
    out = eng.banner_set("- what is true now", eng.banner().sha, **kw(key))
    assert out.startswith("banner replaced (lines 12 -> 1)")
    assert "WARNING: 11 of the old banner's 12 lines are gone from HANDOFF.md: move any durable fact" in out
    assert "orient cuts" not in out
    out = eng.banner_set("\n".join(f"- still durable {i}" for i in range(6)), eng.banner().sha, **kw(key))
    assert "WARNING" not in out, "6 of 12 is not most of it"


def test_banner_set_says_when_orient_will_cut_the_new_banner(eng):
    key = started(eng)
    out = eng.banner_set(BIG_BANNER, eng.banner().sha, **kw(key))
    assert out.endswith(f"; orient cuts this banner at its cap (4000 bytes, after the must-act parts): trim it, or the rest is read only with `banner show`")


def test_the_ledger_wraps_at_spaces_only_so_a_grep_finds_every_command_and_path():
    """CE-76 (F34): the guards receipt was wrapped as `context-` / `engine: clean`."""
    value = "gate green: 653 passed; " + "x" * 64 + " context-engine: clean; " + "y" * 60 + " docs/evidence/adhoc-dryrun-2026-10-14-a-path-longer-than-one-line-" + "z" * 40 + ".md"
    for text in (L.bullet("guards", value), L.sub_bullets("- **summary**", [value])):
        assert "context-engine: clean" in text and "adhoc-dryrun-2026-10-14-a-path-longer-than-one-line-" + "z" * 40 + ".md" in text, text
        assert len(text.splitlines()) > 1, "it still wraps"
    edge = "x" * 77 + " context-engine: clean"  # `- **guards:** ` + 77 + ` context-` is 100 characters: the old break
    assert L.bullet("guards", edge) == "- **guards:** " + "x" * 77 + "\n  context-engine: clean\n"


# -- orient (AC-17) ----------------------------------------------------------------------


def _busy_repo(eng, traps="- trap one"):
    other = started(eng)
    key = started(eng)
    eng.baton_add("their baton", "", **kw(other))
    eng.baton_add("my baton", "", **kw(key))
    top = task(eng, key, "The top item", pri="NOW", brief="never move a file")
    eng.section(top.id, "Traps", traps, **kw(key))
    eng.section(top.id, "Read first", "- docs/x.md", **kw(key))
    task(eng, key, "A next item", pri="NEXT")
    task(eng, key, "A later item", pri="LATER")
    q = eng.ask_new("Overdue question?", body=ASK_BODY, pri="LATER", **kw(key))
    eng.store.set(q.id, {"last_asked": "2026-09-01a"}, **kw(key))
    return key, other


@pytest.mark.criterion("AC-17")
def test_orient_carries_every_part_in_order_under_the_cap(eng):
    key, other = _busy_repo(eng)
    out = eng.orient(key)
    assert len(out.encode()) <= eng.w.orient_max_bytes
    order = ["## Banner (2026-10-07b)", "where things stand", "## Batons and pauses", "BTN-2", "BTN-1", "## Other open sessions: show the owner, one line each", f"- {other}, opened", "## Board: NOW and NEXT", "The top item", "A next item", "## Raise in chat", "Overdue question?", "## Top item: CE-1", "never move a file", "Traps:", "- trap one", "Read first:", "- docs/x.md"]
    positions = [out.index(s) for s in order]
    assert positions == sorted(positions)
    assert "A later item" not in out
    assert "BTN-2 from " + key + " (yours)" in out  # own batons first


@pytest.mark.criterion("AC-52")
def test_orient_tells_the_session_to_show_the_owner_every_other_open_session(eng):
    heading = "## Other open sessions: show the owner, one line each\n"
    alone = started(eng)
    section = eng.orient(alone).split(heading, 1)[1].split("\n## ", 1)[0]
    assert section.strip().splitlines()[0] == "none"  # said even when there are none
    other = started(eng)
    section = eng.orient(alone).split(heading, 1)[1].split("\n## ", 1)[0]
    assert f"- {other}, opened " in section
    assert f"- {alone}," not in section  # not the session's own stub


@pytest.mark.criterion("AC-52")
def test_orient_says_when_each_other_open_session_last_did_anything(eng):
    """CE-104 (adhoc AAR entry 1): a dead session must not look as live as a working one, so
    each other open session's line carries its newest op log line or `Session:`-trailered
    commit, whichever is later, not only when it opened."""
    heading = "## Other open sessions: show the owner, one line each\n"
    root = eng.root
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    alone, other = started(eng), started(eng)

    def line():
        section = eng.orient(alone).split(heading, 1)[1].split("\n## ", 1)[0]
        return next(ln for ln in section.splitlines() if ln.startswith(f"- {other},"))

    assert "; last active " in line() and line().endswith("(op session.start)"), line()
    log = root / "ops.jsonl"
    with open(log, "a", encoding="utf-8", newline="\n") as f:  # a later write of `other`'s, by its clock
        f.write(json.dumps({"at": "2030-01-01T23:59:00+08:00", "session": other, "actor": ACTOR, "op": "comment", "id": "CE-9", "path": "tasks/x.md", "fields": []}) + "\n")
        f.write(json.dumps({"at": "2030-01-02T00:00:00+08:00", "session": alone, "actor": ACTOR, "op": "comment", "id": "CE-9", "path": "tasks/x.md", "fields": []}) + "\n")
        # written after it but older: the newest instant wins, not the last line or the larger string
        f.write(json.dumps({"at": "2030-01-01T23:59:30+09:00", "session": other, "actor": ACTOR, "op": "touch", "id": "CE-9", "path": "tasks/x.md", "fields": []}) + "\n")
        f.write(json.dumps({"at": "2029-01-01T00:00:00", "session": other, "actor": ACTOR, "op": "touch", "id": "CE-9", "path": "tasks/x.md", "fields": []}) + "\n")  # naive: read as local
    assert line().endswith("; last active 2030-01-01T23:59:00+08:00 (op comment)"), line()  # its own line, not alone's newer one
    (root / "wip.txt").write_text("x\n", encoding="utf-8")
    _git(root, "add", "wip.txt")
    env = {**os.environ, "GIT_COMMITTER_DATE": "2031-01-01T00:00:00+08:00"}
    subprocess.run(["git", "commit", "-q", "-m", f"by hand\n\nSession: {alone}\nSession: {other}"], cwd=root, check=True, env=env)
    sha = _git(root, "rev-parse", "--short", "HEAD").strip()
    assert line().endswith(f"; last active 2031-01-01T00:00:00+08:00 (commit {sha})"), line()


@pytest.mark.criterion("AC-17")
def test_orient_never_exceeds_its_cap_and_says_where_the_rest_is(eng):
    huge = "\n".join(f"- trap {i}: " + "x" * 80 for i in range(200))
    key, _ = _busy_repo(eng, traps=huge)
    out = eng.orient(key)
    assert len(out.encode()) <= eng.w.orient_max_bytes
    assert "[cut at the orient cap; the rest: `context-engine task show CE-1`]" in out
    assert "NEXT    CE-2    A next item" in out, "the board is whole before the top item is served"
    for heading in ("## Banner", "## Batons", "## Other open", "## Board", "## Raise", "## Top item"):
        assert heading in out


# A banner of multi-byte lines (2-, 3- and 4-byte characters) bigger than the fixture's 4000-byte
# cap on its own, as adhoc's 6 KB banner was (docs/evidence/adhoc-dryrun-2026-10-14.md F29)
BIG_BANNER = "\n".join(f"- fact {i}: § — ü 🎧 " + "y" * 60 for i in range(80))


def _big_banner(eng, key="2026-10-07b"):
    (eng.root / "HANDOFF.md").write_text(NOTE.replace("- The banner says where things stand.", BIG_BANNER).format(key=key), encoding="utf-8")


@pytest.mark.criterion("AC-17")
def test_a_banner_past_the_cap_never_cuts_what_the_session_must_act_on(eng):
    """CE-75: the banner takes what is left after the batons, open sessions, questions and board."""
    key, other = _busy_repo(eng)
    steps = [f"carried step {i} " + "w" * 60 for i in range(5)]  # more than the banner's last cut line can leave over
    for step in steps:
        eng.baton_add(step, "", **kw(key))
    _big_banner(eng)
    out = eng.orient(key)
    assert len(out.encode("utf-8")) <= eng.w.orient_max_bytes
    for whole in (*[f": {s}\n" for s in steps], f"- BTN-2 from {key} (yours): my baton", f"- BTN-1 from {other}: their baton", f"- {other}, opened", "- ASK-1: Overdue question?", "NOW     CE-1    The top item", "NEXT    CE-2    A next item", "never move a file", "- trap one"):
        assert whole in out, whole
    banner = out.split("## Banner (2026-10-07b)\n", 1)[1].split("\n## ", 1)[0]
    assert banner.startswith("- fact 0: § — ü 🎧 ") and banner.endswith("[cut at the orient cap; the rest: `context-engine banner show`]\n")
    assert "[cut at" not in out.replace(banner, ""), "only the banner is cut"
    longest = max(len(line.encode("utf-8")) + 1 for line in BIG_BANNER.splitlines())
    assert eng.w.orient_max_bytes - len(out.encode("utf-8")) < longest, "the banner gets the bytes left, less part of one line"


@pytest.mark.criterion("AC-17")
def test_must_act_lists_past_the_cap_are_cut_between_items_and_name_a_command_that_lists_the_rest(eng):
    """CE-75: when the batons alone pass the cap, they are cut whole items at a time, the short
    must-act parts are still whole, and the note names `baton list`, which lists every one."""
    from context_engine import ops

    key, other = _busy_repo(eng)
    for i in range(60):
        eng.baton_add(f"carried step {i} " + "z" * 60, "", **kw(key))
    out = eng.orient(key)
    assert len(out.encode("utf-8")) <= eng.w.orient_max_bytes
    batons = out.split("## Batons and pauses: do these first\n", 1)[1].split("\n## ", 1)[0]
    assert batons.endswith("[cut at the orient cap; the rest: `context-engine baton list`]\n")
    assert batons.startswith(f"- BTN-2 from {key} (yours): my baton\n")
    for whole in (f"- {other}, opened", "- ASK-1: Overdue question?"):
        assert whole in out, whole
    code, listed = ops.OPS["baton_list"].call(eng, ops.Caller(key, ACTOR))
    assert code == 0 and len(listed.splitlines()) == 62 and listed.splitlines()[-1] == f"- BTN-1 from {other}: their baton"
    shown = [ln for ln in batons.splitlines() if ln.startswith("- BTN-")]
    assert shown == listed.splitlines()[: len(shown)] and len(shown) < 62


def test_a_cut_keeps_an_item_whole_with_its_indented_lines():
    """CE-75: a pause is never shown without its resume step: the cut falls between items."""
    from context_engine.working import Part, fit

    body = "- a\n  more a\n- b\n  " + "b" * 40
    out = fit("# h\n", [Part("T", body, "x")], 65)  # room for item a and the note, and for `- b` alone
    assert out == "# h\n\n## T\n- a\n  more a\n[cut at the orient cap; the rest: x]\n"


def test_spare_bytes_go_by_rank_then_smallest_first_whatever_the_display_order():
    """CE-75: a short must-act list is whole before a long one is cut, and the board (rank 1) is
    whole before the top item (rank 2) shown above it gets more than its note."""
    from context_engine.working import Part, _cut_note, fit

    top = "".join(f"- top item {i}\n" for i in range(5))
    long = "".join(f"- long item {i:02}\n" for i in range(10))
    short = "- s1 " + "x" * 20 + "\n- s2 " + "x" * 20 + "\n"  # 52 bytes: more than its 37-byte note
    board = "".join(f"- board item {i}\n" for i in range(3))
    parts = [Part("Top", top, "t", rank=2), Part("Long", long, "l"), Part("Short", short, "s"), Part("Board", board, "b", rank=1)]
    out = fit("# h\n", parts, 242)  # the floors (189) plus 15 for Short, 30 for two Long items, 8 for Board
    assert out == "# h\n" + "\n## Top\n" + _cut_note("t") + "\n## Long\n" + long[:30] + _cut_note("l") + "\n## Short\n" + short + "\n## Board\n" + board


def test_text_utf8_cannot_encode_is_replaced_so_orient_still_prints_what_it_counted():
    """CE-75: a lone surrogate in a record (YAML `"\\ud800"`) once crashed the count, and so the
    silent SessionStart hook; it prints as `?`, inside the cap."""
    from context_engine.working import Part, fit

    out = fit("# h\n", [Part("T \ud800", "- bad \udc00 text", "x")], 100)
    assert out == "# h\n\n## T ?\n- bad ? text\n" and len(out.encode("utf-8")) <= 100


def test_when_headings_and_notes_pass_the_cap_the_last_served_notes_go_first():
    """CE-75: the cap holds while the headings alone fit it; the banner's note goes before a baton's."""
    from context_engine.working import Part, fit

    parts = [Part("Banner", "b" * 200, "`context-engine banner show`", rank=3), Part("Batons", "- BTN-1 " + "z" * 200, "`context-engine baton list`", rank=0)]
    out = fit("# o\n", parts, 90)
    assert len(out.encode("utf-8")) <= 90
    assert out == "# o\n\n## Banner\n\n## Batons\n[cut at the orient cap; the rest: `context-engine baton list`]\n"


def test_baton_list_says_so_when_there_is_nothing_open(eng):
    from context_engine import ops

    key = started(eng)
    assert ops.OPS["baton_list"].call(eng, ops.Caller(key, ACTOR)) == (0, "no open batons or pauses")
    rid = eng.baton_add("one step", "Docker was down", **kw(key)).split(":")[0]
    assert ops.OPS["baton_list"].call(eng, ops.Caller(key, ACTOR)) == (0, f"- {rid} from {key} (yours): one step\n  why: Docker was down")


def test_a_pause_is_listed_before_any_other_sessions_baton(eng):
    """CE-75: a pause is work in flight on a branch; with many batons, it must not be the part cut."""
    from context_engine import ops

    _git(eng.root, "init", "-q", "-b", "feature-x")
    _git(eng.root, "config", "user.email", "t@example.com")
    _git(eng.root, "config", "user.name", "t")
    _git(eng.root, "add", "-A")
    _git(eng.root, "commit", "-q", "-m", "base")
    other = started(eng)
    for i in range(3):
        eng.baton_add(f"step {i}", "", **kw(other))
    eng.pause_open("half-built parser", "run the gate", **kw(other))
    _, listed = ops.OPS["baton_list"].call(eng, ops.Caller())
    assert listed.splitlines()[:2] == [f"- PAU-1 from {other}: half-built parser", "  resume: run the gate (branch feature-x)"]
    assert listed.splitlines()[2:] == [f"- BTN-{i} from {other}: step {i - 1}" for i in (1, 2, 3)]
    batons = eng.orient().split("## Batons and pauses: do these first\n", 1)[1]
    assert batons.startswith(f"- PAU-1 from {other}: half-built parser\n  resume: ")


def _orient_cli(eng, key, stdout):
    import sys

    real = sys.stdout
    sys.stdout = stdout
    try:
        assert main(["--root", str(eng.root), "--session", key, "orient"]) == 0
    finally:
        sys.stdout.flush()
        sys.stdout = real


@pytest.mark.criterion("AC-17")
def test_the_cli_writes_orient_as_counted_lf_and_utf8_even_on_a_crlf_console(eng):
    """CE-75 (F30): the cap counts UTF-8 bytes with LF, so stdout must write exactly those, even
    where the console would turn each LF into CRLF (Windows) or encode in cp1252."""
    import io

    key, _ = _busy_repo(eng)
    _big_banner(eng)
    want = eng.orient(key).encode("utf-8")
    buf = io.BytesIO()
    console = io.TextIOWrapper(buf, encoding="cp1252", newline="\r\n")  # held: collecting it closes buf
    _orient_cli(eng, key, console)
    got = buf.getvalue()
    assert b"\r" not in got and got == want
    assert len(got) <= eng.w.orient_max_bytes


@pytest.mark.criterion("AC-17")
def test_a_real_orient_subprocess_delivers_no_more_bytes_than_the_cap(eng):
    """CE-75 (F30): the bytes the SessionStart hook receives, from a real process's stdout."""
    import sys

    import os

    import context_engine

    key, _ = _busy_repo(eng)
    _big_banner(eng)
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env["PYTHONPATH"] = os.path.dirname(os.path.dirname(context_engine.__file__))  # the code under test, not another install
    r = subprocess.run([sys.executable, "-m", "context_engine", "--root", str(eng.root), "--session", key, "orient"], capture_output=True, timeout=120, env=env)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    assert r.stdout == eng.orient(key).encode("utf-8") and len(r.stdout) <= eng.w.orient_max_bytes


# -- the CLI ------------------------------------------------------------------------------


def test_cli_runs_a_session_end_to_end(eng, capsys):
    root = str(eng.root)
    assert main(["--root", root, "--actor", ACTOR, "session", "start"]) == 0
    key = capsys.readouterr().out.split()[1]
    base = ["--root", root, "--actor", ACTOR, "--session", key]
    assert main([*base, "task", "new", "Write the CLI", "--pri", "NOW", "--brief", "one function per op"]) == 0
    assert main([*base, "task", "close", "CE-1"]) == 2
    assert "without a message" in capsys.readouterr().err
    assert main([*base, "task", "close", "CE-1", "-m", "done"]) == 0
    assert main([*base, "session", "close", "--rows", "CE-1 (closed)", "--summary", "built the CLI", "--guards", "gate 3 passed", "--read", "board only"]) == 0
    assert eng.read_ledger().get(key).kind == "close"


def _unstamped(eng, n):
    d = eng.root / "decisions"
    d.mkdir(exist_ok=True)
    path = d / f"DEC-{n}-x.md"
    path.write_text(f"---\ntype: Decision\nid: DEC-{n}\ntitle: x\nactor: owner\ndecided: 2026-10-07\nsession: 2026-10-07a\ndecision_status: BUILT\n---\n\nWords {n}.\n", encoding="utf-8")
    return path


@pytest.mark.criterion("AC-22")
def test_record_stamp_is_all_or_nothing_and_amend_appends(eng, capsys):
    a, b = _unstamped(eng, 1), _unstamped(eng, 2)
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    t = task(eng, key)
    assert main([*base, "record", "stamp", "DEC-1", t.id]) == 2  # a task is not append-only
    assert "body_sha" not in a.read_text(encoding="utf-8")  # so DEC-1 was not stamped either
    assert main([*base, "record", "stamp", "DEC-1", "DEC-2"]) == 0
    assert "stamped 2: DEC-1, DEC-2" in capsys.readouterr().out
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []
    assert main([*base, "record", "stamp", "DEC-2"]) == 2  # a stamp is never replaced
    assert main([*base, "record", "amend", "DEC-1", "the owner widened it", "--speaker", "owner"]) == 0
    assert "## Amendments" in a.read_text(encoding="utf-8")
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []
    b.write_text(b.read_text(encoding="utf-8").replace("Words 2.", "Other words."), encoding="utf-8")
    assert main([*base, "record", "amend", "DEC-2", "x"]) == 2  # the body moved: restore, then amend


@pytest.mark.criterion("AC-25")
def test_record_new_writes_a_stamped_decision_and_fills_only_now_keys(eng, capsys, tmp_path):
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    words = tmp_path / "words.md"
    words.write_text("Owner: *\"keep it\nin one file\"*.\n", encoding="utf-8")
    assert main([*base, "record", "new", "decision", "One file", "--file", str(words), "--set", "actor=owner", "--set", "decision_status=BUILT"]) == 0
    assert "DEC-1: created and stamped" in capsys.readouterr().out
    rec = eng.store.get("DEC-1")
    assert (rec.doc.get("decided"), rec.doc.get("session"), rec.doc.get("actor")) == (dt.date.today(), key, "owner")  # main() builds its own engine on the real clock
    assert "keep it\nin one file" in rec.doc.body
    assert eng.lint() == []  # stamped when created
    assert main([*base, "record", "new", "decision", "No actor", "--body", "x", "--set", "decision_status=BUILT"]) == 2
    assert "no `actor`" in capsys.readouterr().err  # an actor is never guessed
    assert main([*base, "record", "new", "task", "Not here", "--body", "x"]) == 2
    assert "task new" in capsys.readouterr().err


def test_record_amend_and_ask_answer_take_the_owners_words_from_a_file(eng, capsys, tmp_path):
    """CE-73: intake writes owner words to a file, never a heredoc, so every intake command reads
    one: `record amend` and `ask answer` take --file as `record new` does, or the argument, never both."""
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    words = tmp_path / "words.md"
    words.write_bytes('\ufeffkeep "it" C:\\one\\file\n\nsecond paragraph\n'.encode("utf-8"))  # PowerShell 5.1's BOM, quotes, backslashes
    assert main([*base, "record", "new", "decision", "One file", "--body", "x", "--set", "actor=owner", "--set", "decision_status=BUILT"]) == 0
    assert main([*base, "record", "amend", "DEC-1", "--file", str(words), "--speaker", "owner"]) == 0
    body = eng.store.get("DEC-1").doc.body
    assert f"- **{key} ({ACTOR}):** owner's words (by owner): " + 'keep "it" C:\\one\\file\n\n  second paragraph\n' in body and "\ufeff" not in body, body
    assert main([*base, "record", "amend", "DEC-1", "by argument", "--speaker", "owner"]) == 0
    assert eng.store.get("DEC-1").doc.body.endswith(f"- **{key} ({ACTOR}):** owner's words (by owner): by argument\n")
    q = eng.ask_new("Which way?", body=ASK_BODY, **kw(key))
    assert main([*base, "ask", "answer", q.id, "--file", str(words), "--title", "This way"]) == 0
    assert f"{q.id}: answered as DEC-2" in capsys.readouterr().out
    assert 'keep "it" C:\\one\\file\n\nsecond paragraph' in eng.store.get("DEC-2").doc.body
    q2 = eng.ask_new("Again?", body=ASK_BODY, **kw(key))
    before = eng.store.get("DEC-1").doc.body
    for argv, says in ((["record", "amend", "DEC-1", "x", "--file", str(words)], "both as an argument and with --file"),
                       (["ask", "answer", q2.id, "x", "--file", str(words), "--title", "T"], "both as an argument and with --file"),
                       (["record", "amend", "DEC-1"], "neither as an argument nor with --file"),
                       (["ask", "answer", q2.id, "--title", "T"], "neither as an argument nor with --file")):
        assert main([*base, *argv]) == 2, argv
        assert says in capsys.readouterr().err, argv
    assert eng.store.get(q2.id).doc.get("state") == "open" and eng.store.get("DEC-1").doc.body == before
    assert main([*base, "record", "amend", "DEC-1", "--file", str(tmp_path / "gone.md")]) == 2
    assert "there is no file" in capsys.readouterr().err
    for extra in (["x", "y"], ["--bogus"]):  # anything else unrecognized is still a usage error, never the words
        with pytest.raises(SystemExit):
            main([*base, "record", "amend", "DEC-1", *extra])
    assert eng.store.get("DEC-1").doc.body == before


def test_owner_words_after_an_option_land_even_where_argparse_fills_the_positional_too_early(eng, capsys, monkeypatch):
    """CE-73: argparse before about 3.12.7 fills an optional positional with nothing when an option
    comes first, and calls the words unrecognized (`ask answer ASK-1 --title T "<words>"`). The
    words still land. Simulated here, since the gate's Python has the fix."""
    import argparse

    real = argparse.ArgumentParser.parse_known_args

    def old_argparse(self, args=None, namespace=None):
        ns, extra = real(self, args, namespace)
        for name in ("words", "text"):
            if getattr(ns, name, None) is not None and getattr(ns, "op", None) in ("answer", "amend"):
                extra, ns = [*extra, getattr(ns, name)], argparse.Namespace(**{**vars(ns), name: None})
        return ns, extra

    monkeypatch.setattr(argparse.ArgumentParser, "parse_known_args", old_argparse)
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    q = eng.ask_new("Which way?", body=ASK_BODY, **kw(key))
    assert main([*base, "ask", "answer", q.id, "--title", "This way", "this way, said after the title"]) == 0
    assert "this way, said after the title" in eng.store.get("DEC-1").doc.body
    assert main([*base, "record", "amend", "DEC-1", "amended", "--speaker", "owner"]) == 0
    assert eng.store.get("DEC-1").doc.body.endswith(f"- **{key} ({ACTOR}):** owner's words (by owner): amended\n")


# -- routing (G-R1) -----------------------------------------------------------------------


ROUTES = [
    {"component": "Ledger", "path": "ledger.md", "mode": "append-only"},
    {"component": "Stories", "path": "stories", "pattern": "US-n-<slug>.md", "mode": "append-only", "note": "owner's words"},
    {"component": "Scratch", "path": ".scratch", "mode": "throwaway", "optional": True},
]


def routed(tmp_path, routes):
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "routes": routes}), encoding="utf-8")
    (tmp_path / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    return Engine(tmp_path, today=lambda: TODAY)


@pytest.mark.criterion("AC-24")
def test_routes_print_and_a_missing_routed_path_fails_lint(tmp_path, capsys):
    eng = routed(tmp_path, ROUTES)
    (tmp_path / "stories").mkdir()
    assert main(["--root", str(tmp_path), "routes"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "Ledger: ledger.md (append-only)",
        "Stories: stories/US-n-<slug>.md (append-only); owner's words",
        "Scratch: .scratch (throwaway)",
    ]
    assert [f for f in eng.lint() if f.guard == "G-R1"] == []  # .scratch is optional
    (tmp_path / "stories").rmdir()
    assert [f.message for f in eng.lint() if f.guard == "G-R1"] == ["route 'Stories' points at stories, which does not exist"]


@pytest.mark.criterion("AC-24")
@pytest.mark.parametrize("route, says", [({"component": "X", "path": "x"}, "no `mode`"), ({**ROUTES[0], "dir": "x"}, "unknown key 'dir'")])
def test_a_malformed_route_is_refused_at_load(tmp_path, route, says):
    with pytest.raises(Refusal) as e:
        routed(tmp_path, [route])
    assert says in e.value.message


# -- G-D0: the contract's framework: pin against the installed engine (DEC-23) ---------------


GATE_STUB = "<this repo's own test command>"  # the kit's Gate placeholder, which G-D0 fails (CE-71)


def pinned(eng, text, version="0.7.0.dev0", name="CLAUDE.md"):
    (eng.root / name).write_text(text, encoding="utf-8", newline="")
    return [(f.path, f.message, f.remedy) for f in eng.lint_contract(version)]


@pytest.mark.criterion("AC-35")
@pytest.mark.parametrize("text", ["framework: 0.7\n", "# c\n\nframework: 0.7.*\n", "framework: 0.7 (engine mode since CE-8)\r\n", "framework:0.7"])
def test_a_framework_pin_equal_to_the_engines_major_minor_passes(eng, text):
    assert pinned(eng, text) == []
    assert pinned(eng, text, version="0.7.17") == []  # the engine's patch number is its own


@pytest.mark.criterion("AC-35")
@pytest.mark.parametrize("text, version, says, remedy", [
    ("framework: 0.4\n", "0.5.0.dev0", "`framework: 0.4` does not match the installed engine 0.5.0.dev0 (framework 0.5)", "otherwise run an engine 0.4.x"),
    ("framework: 1.5\n", "0.5.0", "`framework: 1.5` does not match the installed engine 0.5.0 (framework 0.5)", "set `framework: 0.5`"),
    ("framework: 0.5.*\n", "0.7.1", "`framework: 0.5.*` does not match the installed engine 0.7.1 (framework 0.7)", "follow the upgrade procedure"),
])
def test_a_framework_pin_with_another_major_minor_fails_lint_naming_the_remedy(eng, text, version, says, remedy):
    [(path, message, rem)] = pinned(eng, text, version)
    assert path == "CLAUDE.md" and message == says and remedy in rem


@pytest.mark.criterion("AC-35")
@pytest.mark.parametrize("text, says", [
    ("# contract\n\nno pin here\n", "has no `framework:` line"),
    ("  framework: 0.5\n", "has no `framework:` line"),  # only a line of its own is the pin
    ("framework: 0.5-draft\n", "`framework: 0.5-draft` is not a major.minor version"),
    ("framework: 0.5.3\n", "`framework: 0.5.3` is not a major.minor version"),
    ("framework: 0.7-beta\n", "`framework: 0.7-beta` is not a major.minor version"),  # the label is the kit contract's only
    ("framework: five\n", "`framework: five` is not a major.minor version"),
    ("framework:\n", "`framework: ` is not a major.minor version"),
])
def test_a_missing_or_garbled_framework_pin_fails_lint(eng, text, says):
    [(_, message, remedy)] = pinned(eng, text)
    assert message.startswith(says) and "framework: 0.7" in remedy


@pytest.mark.criterion("AC-35")
def test_every_pin_and_the_kit_block_marker_must_match(eng):
    stale = "framework: 0.7\n\n<!-- context-engine kit 0.5 begin -->\nframework: 0.5\n<!-- context-engine kit 0.5 end -->\n"
    got = pinned(eng, stale)
    assert [m for _, m, _ in got] == ["`framework: 0.5` does not match the installed engine 0.7.0.dev0 (framework 0.7)", "holds the kit 0.5 block, but the installed engine is framework 0.7"]
    assert "kit/bootloader.md" in got[1][2]
    current = "framework: 0.7\n\n" + (K.KIT / K.BOOTLOADER).read_text(encoding="utf-8").replace(GATE_STUB, "make test")
    copy_contract(eng)
    assert pinned(eng, current) == []
    assert [m for _, m, _ in pinned(eng, current.replace("0.7", "0.5"))] == ["`framework: 0.5` does not match the installed engine 0.7.0.dev0 (framework 0.7)"] * 2 + ["holds the kit 0.5 block, but the installed engine is framework 0.7"]


# -- G-D0's bootloader half (CE-38): the kit block and the contract it imports ----------------


def copy_contract(eng, text=None):
    p = eng.root / K.CONTRACT_DEST
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((K.KIT / K.CONTRACT).read_bytes() if text is None else text.encode())
    return p


def booted(crlf=False):
    text = "# Ours\n\nour own rule\n\n" + (K.KIT / K.BOOTLOADER).read_text(encoding="utf-8").replace(GATE_STUB, "make test")  # its Gate filled in (CE-71)
    return text.replace("\n", "\r\n") if crlf else text


@pytest.mark.criterion("AC-58")
@pytest.mark.parametrize("crlf", [False, True])
def test_a_bootloader_importing_the_engines_contract_passes(eng, crlf):
    copy_contract(eng, (K.KIT / K.CONTRACT).read_text(encoding="utf-8").replace("\n", "\r\n") if crlf else None)
    assert pinned(eng, booted(crlf)) == []  # a checkout with CRLF line endings is the same text


@pytest.mark.criterion("AC-58")
def test_a_missing_import_target_fails_g_d0(eng):
    [(path, message, remedy)] = pinned(eng, booted())
    assert path == "CLAUDE.md" and message == f"imports @{K.CONTRACT_DEST}, which does not exist, so the framework's rules are not loaded"
    assert "context-engine init" in remedy and K.CONTRACT_DEST in remedy


@pytest.mark.criterion("AC-58")
@pytest.mark.parametrize("edit", [lambda t: t.replace("Never reuse or renumber an id", "Never reuse an id"), lambda t: t + "\nour own rule\n", lambda t: t.replace("framework: 0.7", "framework: 0.8")])
def test_an_imported_contract_that_is_not_the_engines_fails_g_d0(eng, edit):
    copy_contract(eng, edit((K.KIT / K.CONTRACT).read_text(encoding="utf-8")))
    [(path, message, remedy)] = pinned(eng, booted())
    assert path == K.CONTRACT_DEST and message.startswith("is not the installed engine's kit/contract.md")
    assert "copy the engine's kit/contract.md over it" in remedy and "CLAUDE.md, outside the kit markers" in remedy


def kit_labelled(tmp_path, monkeypatch, value):
    """Point the engine at a copy of the kit whose contract says ``framework: <value>``."""
    kit = tmp_path / f"kit-{value}"
    shutil.copytree(K.KIT, kit)
    p = kit / K.CONTRACT
    text, n = re.subn(r"(?m)^framework:.*$", f"framework: {value}", p.read_text(encoding="utf-8"))
    assert n == 1
    p.write_text(text, encoding="utf-8", newline="\n")
    monkeypatch.setattr(K, "KIT", kit)


@pytest.mark.criterion("AC-297")
@pytest.mark.parametrize("kit, copy, says", [
    ("0.7-beta", "framework: 0.7", "its framework version is 0.7, the engine's is 0.7-beta: a beta, so the text may change again"),
    ("0.7", "framework: 0.7-beta", "its framework version is 0.7-beta, the engine's is 0.7: frozen"),
    ("0.7", "no version line", "its framework version is none, the engine's is 0.7: frozen"),
])
def test_a_stale_contract_copy_is_red_and_both_versions_are_named(eng, tmp_path, monkeypatch, kit, copy, says):
    kit_labelled(tmp_path, monkeypatch, kit)
    copy_contract(eng, f"# old\n\n{copy}\n")
    [(path, message, _)] = pinned(eng, booted())
    assert path == K.CONTRACT_DEST
    assert message == f"is not the installed engine's kit/contract.md, and the framework owns this file ({says})"


@pytest.mark.criterion("AC-297")
def test_the_freeze_asks_an_adopter_only_for_the_contract_copy(eng, tmp_path, monkeypatch):
    real = K.KIT
    kit_labelled(tmp_path, monkeypatch, "0.7-beta")
    copy_contract(eng)
    claude = booted()
    assert pinned(eng, claude) == []
    monkeypatch.setattr(K, "KIT", real)
    kit_labelled(tmp_path, monkeypatch, "0.7")
    assert [p for p, _, _ in pinned(eng, claude)] == [K.CONTRACT_DEST]
    copy_contract(eng)
    assert pinned(eng, claude) == []


@pytest.mark.criterion("AC-297")
def test_orient_names_a_beta_framework_and_is_silent_when_it_is_frozen(eng, tmp_path, monkeypatch):
    real = K.KIT
    kit_labelled(tmp_path, monkeypatch, "0.7-beta")
    out = eng.orient(None)
    assert "## Framework 0.7-beta: not frozen yet" in out and "Nothing to do now" in out
    monkeypatch.setattr(K, "KIT", real)
    kit_labelled(tmp_path, monkeypatch, "0.7")
    assert "not frozen yet" not in eng.orient(None)


@pytest.mark.criterion("AC-58")
def test_an_import_resolves_against_the_file_that_holds_it(eng):
    copy_contract(eng)
    (eng.root / "sub").mkdir()
    (eng.root / "context.toml").write_text(_toml({**CONFIG, "engine": {**CONFIG["engine"], "contract": "sub/CLAUDE.md"}}), encoding="utf-8")
    mapped = Engine(eng.root, today=lambda: TODAY)
    [(_, message, remedy)] = pinned(mapped, booted(), name="sub/CLAUDE.md")
    assert message.startswith(f"imports @{K.CONTRACT_DEST}, which does not exist"), "sub/docs/framework/contract.md, not the root's"
    assert remedy == f"copy the engine's kit/contract.md to sub/{K.CONTRACT_DEST}", "init writes only the root's copy, so it is not the remedy here"


@pytest.mark.criterion("AC-58")
@pytest.mark.parametrize("where", ["CLAUDE.md", K.CONTRACT_DEST])
def test_a_contract_that_is_not_utf8_is_a_red_and_orient_still_runs(eng, where):
    (eng.root / "CLAUDE.md").write_text(booted(), encoding="utf-8")
    p = copy_contract(eng)
    target = eng.root / where
    target.write_bytes(target.read_bytes() + b"\nr\xe9sum\xe9\n")
    [f] = [f for f in eng.lint() if f.guard == "G-D0"]
    assert f.path == where and ("is not UTF-8" in f.message if where == "CLAUDE.md" else f.message.startswith("is not the installed engine's kit/contract.md"))
    out = eng.orient()  # the hook's read: never a traceback
    assert out.split("\n## ", 2)[1].startswith("Contract: fix this first") and p.exists()


@pytest.mark.criterion("AC-58")
def test_the_inline_block_from_before_the_bootloader_fails_g_d0_naming_the_upgrade(eng):
    copy_contract(eng)
    inline = f"# Ours\n\n{K.BEGIN}\nframework: 0.7\n\n### Gate\n\n`make test`\n{K.END}\n"
    [(path, message, remedy)] = pinned(eng, inline)
    assert path == "CLAUDE.md" and message == "holds a kit 0.7 block that copies the framework's rules instead of importing them"
    assert "`## Gate`" in remedy and "kit/bootloader.md" in remedy and "kit README § Upgrade" in remedy


@pytest.mark.criterion("AC-58")
@pytest.mark.parametrize("edit, says", [
    (lambda t: t.replace("is never\nedited here", "may be\nedited here"), "the text between the kit 0.7 markers is not the engine's kit/bootloader.md block"),
    (lambda t: t.replace(f"{K.END}\n", ""), "has the kit 0.7 begin marker but no end marker after it"),
])
def test_a_hand_edited_bootloader_fails_g_d0(eng, edit, says):
    copy_contract(eng)
    text = edit(booted())
    assert text != booted()
    assert [m for _, m, _ in pinned(eng, text)] == [says]


@pytest.mark.criterion("AC-59")
def test_orient_leads_with_a_red_contract_and_says_nothing_when_it_is_green(eng):
    (eng.root / "CLAUDE.md").write_text(booted(), encoding="utf-8")
    out = eng.orient()
    first = out.split("\n## ", 2)[1]
    assert first.startswith("Contract: fix this first\n") and f"imports @{K.CONTRACT_DEST}, which does not exist" in first and "Remedy: run `context-engine init`" in first
    copy_contract(eng)
    assert "Contract" not in eng.orient()
    (eng.root / K.CONTRACT_DEST).unlink()
    (eng.root / "context.toml").write_text(_toml({**CONFIG, "guards": {"off": ["G-D9", "G-D0"]}}), encoding="utf-8")
    assert "Contract" not in Engine(eng.root, today=lambda: TODAY).orient(), "[guards] off G-D0 silences it here too"


@pytest.mark.criterion("AC-35")
def test_a_missing_contract_fails_lint_and_the_contract_can_be_mapped(eng, tmp_path):
    assert [f for f in eng.lint() if f.guard == "G-D0"] == []  # lint runs G-D0 against the installed engine
    (tmp_path / "CLAUDE.md").unlink()
    [f] = [f for f in eng.lint() if f.guard == "G-D0"]
    assert (f.path, f.message) == ("CLAUDE.md", "the contract CLAUDE.md does not exist") and "[engine]" in f.remedy
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "engine": {**CONFIG["engine"], "contract": "AGENTS.md"}}), encoding="utf-8")
    mapped = Engine(tmp_path, today=lambda: TODAY)
    assert pinned(mapped, "framework: 0.4\n", name="AGENTS.md")[0][:2] == ("AGENTS.md", "`framework: 0.4` does not match the installed engine 0.7.0.dev0 (framework 0.7)")


# -- the other working-state guards (G-W1, G-W2, G-W5, G-W6) -------------------------------


def guards(eng, name):
    return [f for f in eng.lint() if f.guard == name]


@pytest.mark.criterion("AC-333")
@pytest.mark.criterion("AC-185")
def test_a_banner_older_than_the_newest_close_fails_lint_unless_that_close_kept_it(eng):
    """CE-195, DEC-163: the banner holds durable lines, so a close that leaves it as it is says so
    (`banner: kept <key>`) and G-W1 passes; a close that says nothing of it, or kept another
    banner, is the old failure."""
    assert guards(eng, "G-W1") == []
    key = started(eng)
    out = eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    assert "; banner kept 2026-10-07b" in out
    log, path = eng.root / "ops.jsonl", eng.root / "ledger.md"
    assert eng._closes_data()[key]["banner"] == "kept 2026-10-07b"
    assert guards(eng, "G-W1") == []  # kept, by the op line: nothing durable changed, and nothing is owed
    log.write_text(log.read_text(encoding="utf-8").replace('"banner": "kept 2026-10-07b"', '"banner": null'), encoding="utf-8")
    bare = path.read_text(encoding="utf-8")
    kept = bare.replace("  - guards: gate 3 passed\n", "  - guards: gate 3 passed\n  - banner: kept 2026-10-07b\n", 1)
    path.write_text(kept, encoding="utf-8")
    assert guards(eng, "G-W1") == []  # kept, by the entry's own line: from before CE-392, or by hand
    path.write_text(bare, encoding="utf-8")  # a close that says nothing of the banner
    [f] = guards(eng, "G-W1")
    assert f.message == f"banner key 2026-10-07b is older than the newest close {key}, which does not say it kept this banner", f.message
    path.write_text(kept.replace("  - banner: kept 2026-10-07b\n", "  - banner: kept 2026-10-07a\n"), encoding="utf-8")
    [f] = guards(eng, "G-W1")
    assert f.message.endswith("; that close kept the banner of 2026-10-07a, not this one"), f.message
    path.write_text(kept.replace("  - banner: kept 2026-10-07b\n", "  - banner: kept 2026-10-07b but rewrote it\n"), encoding="utf-8")  # verify-1: a hand edit
    [f] = guards(eng, "G-W1")
    assert f.message.endswith("; its `banner:` receipt has words after the key, which `session close` never writes"), f.message
    eng.banner_set("- fresh", eng.banner().sha, **kw(key))
    assert guards(eng, "G-W1") == []


@pytest.mark.criterion("AC-185")
def test_a_banner_no_close_wrote_under_ce195_is_not_kept_until_one_writes_it(eng):
    """verify-2 D1: a banner from before CE-195 may still hold the NOW, NEXT and push lines orient
    now generates, so a close cannot keep it, and G-W1 does not accept `kept`, until a close has
    written it (`banner: set`); `banner set` before the close counts as that."""
    path = eng.root / "ledger.md"
    path.write_text(path.read_text(encoding="utf-8").replace("  - banner: set\n", ""), encoding="utf-8")  # a ledger from before CE-195
    first = started(eng)
    before = {p: p.read_bytes() for p in (path, eng.root / "HANDOFF.md")}
    with pytest.raises(Refusal, match=r"the banner \(2026-10-07b\) has not been written since orient generates") as e:
        eng.session_close(first, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    assert "--banner-file" in e.value.remedy
    assert {p: p.read_bytes() for p in before} == before  # refused before any write
    eng.banner_set("- durable only", eng.banner().sha, **kw(first))  # cut first, then close
    out = eng.session_close(first, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    assert eng._closes_data()[first]["banner"] == "set", out
    second = started(eng)
    eng.session_close(second, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    assert eng._closes_data()[second]["banner"] == f"kept {first}"
    assert guards(eng, "G-W1") == []  # written once under CE-195, so kept from then on
    log = eng.root / "ops.jsonl"
    log.write_text(log.read_text(encoding="utf-8").replace('"banner": "set"', '"banner": null'), encoding="utf-8")  # kept, but never written
    [f] = guards(eng, "G-W1")
    assert f.message == f"the newest close {second} kept banner {first}, but no close before it wrote the banner under CE-195 (`banner: set`), so it may hold lines orient now generates", f.message


def test_more_than_two_pauses_in_a_row_fail_lint(eng):
    for n in range(3):
        assert guards(eng, "G-W2") == []
        key = started(eng)
        _pause_record(eng, key)
        eng.session_pause(key, actor=ACTOR, rows="x", deferred="the gate")
    assert "3 consecutive pause entries" in guards(eng, "G-W2")[0].message


def test_the_newest_close_needs_its_receipts_at_rest(eng):
    assert guards(eng, "G-W6") == []
    path = eng.root / "ledger.md"
    path.write_text(LEDGER.replace("  - read: board only\n", "", 1), encoding="utf-8")
    assert guards(eng, "G-W6") == [], "CE-392: `read:` is no longer asked for"
    path.write_text(LEDGER.replace("  - guards: gate 3 passed\n", "", 1), encoding="utf-8")
    assert [f.message for f in guards(eng, "G-W6")] == ["the newest close (2026-10-07b) has no `guards:` receipt"]


@pytest.mark.criterion("AC-125")
def test_a_guards_receipt_without_a_gate_result_is_refused_and_fails_lint_at_rest(tmp_path):
    """CE-123 (adhoc AAR entry 36): a `guards:` receipt with no pass count leaves the gate's
    baseline unknown, so the close is refused and lint fails the newest close; a count, or a
    statement that the gate was not run, passes. On by default, with the kit's pattern (CE-192,
    DEC-162); `gate_receipt = ''` is off; a repo's own pattern replaces the default."""
    e = _engine(tmp_path / "on", CONFIG)  # no gate_receipt key: the engine's default
    (e.root / "ledger.md").write_text(LEDGER.replace("guards: gate 3 passed", "guards: gate green", 1), encoding="utf-8")
    [f] = guards(e, "G-W6")
    assert f.message.startswith("the newest close (2026-10-07b): the `guards` receipt has no gate result"), f.message
    assert "gate_receipt" in f.remedy and "''" in f.remedy
    key = started(e)
    before = (e.root / "ledger.md").read_bytes()
    # CE-165 (DEC-288, INV-86): `not run` counts only opening the receipt or said of the gate
    for bad in ("sabotage: drop the check -> red; lint clean", "gate green", "ok  example.com/x 0.1s",
                "lint not run", "lint: clean; tests not run", "gate green; lint not run",
                "sabotage: drop the check -> red; lint not run", "not running yet"):
        with pytest.raises(Refusal, match="has no gate result") as err:
            e.session_close(key, actor=ACTOR, rows="`CE-1`", summary=["did it"], receipts=receipts(guards=bad))
        assert "pass count" in err.value.remedy and "gate_receipt" in err.value.remedy
        assert (e.root / "ledger.md").read_bytes() == before
    e.session_close(key, actor=ACTOR, rows="`CE-1`", summary=["did it"], receipts=receipts(guards="gate PASSED 1112\n  passed; lint clean"))
    assert guards(e, "G-W6") == []
    key = started(e)
    e.session_close(key, actor=ACTOR, rows="`CE-1`", summary=["docs only"], receipts=receipts(guards="gate not run: docs only; lint clean"))
    assert guards(e, "G-W6") == []
    for good in ("not run: docs only", "Not run", "gate: not run (no code change); lint: clean",
                 "lint: clean; gate not run here (records only)", "the gate was not run (docs only)", "1112 passed; lint not run"):
        e.session_close(started(e), actor=ACTOR, rows="`CE-1`", summary=["docs only"], receipts=receipts(guards=good))
        assert guards(e, "G-W6") == [], good
    rest = _engine(tmp_path / "rest", CONFIG)  # at rest too: lint reads the newest close with the same pattern
    (rest.root / "ledger.md").write_text(LEDGER.replace("guards: gate 3 passed", "guards: lint not run", 1), encoding="utf-8")
    [f] = guards(rest, "G-W6")
    assert f.message.startswith("the newest close (2026-10-07b): the `guards` receipt has no gate result"), f.message

    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["gate_receipt"] = ""  # set to '' explicitly: off
    off = _engine(tmp_path / "off", cfg)
    (off.root / "ledger.md").write_text(LEDGER.replace("guards: gate 3 passed", "guards: gate green", 1), encoding="utf-8")
    assert guards(off, "G-W6") == []
    off.session_close(started(off), actor=ACTOR, rows="`CE-1`", summary=["did it"], receipts=receipts(guards="green"))
    assert guards(off, "G-W6") == []

    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["gate_receipt"] = "ok[ ]"  # a repo's own pattern (go test): conftest.py::_toml escapes no backslash
    own = _engine(tmp_path / "own", cfg)
    key = started(own)
    with pytest.raises(Refusal, match="has no gate result"):
        own.session_close(key, actor=ACTOR, rows="`CE-1`", summary=["did it"], receipts=receipts(guards="3 passed"))
    own.session_close(key, actor=ACTOR, rows="`CE-1`", summary=["did it"], receipts=receipts(guards="ok  example.com/x 0.1s"))
    assert guards(own, "G-W6") == []


@pytest.mark.criterion("AC-125")
def test_a_gate_receipt_that_is_not_a_regex_is_refused_at_load(tmp_path):
    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["gate_receipt"] = "([0-9]+ passed"
    with pytest.raises(Refusal, match="`gate_receipt` is not a regular expression"):
        _engine(tmp_path, cfg).lint()


def test_tier_caps_fail_lint(eng):
    key = started(eng)
    a = task(eng, key, pri="NOW")
    assert guards(eng, "G-W5") == []
    b = task(eng, key)
    eng.store.set(b.id, {"pri": "NOW"}, **kw(key))  # a hand edit past the cap
    assert "NOW holds 2" in guards(eng, "G-W5")[0].message
    eng.store.set(a.id, {"pri": "LATER"}, **kw(key))
    eng.store.set(b.id, {"pri": "LATER"}, **kw(key))
    assert "NOW holds 0" in guards(eng, "G-W5")[0].message  # NOW is exactly one


def test_an_empty_now_names_the_promote_step_and_an_overfull_one_the_re_rank(eng):
    """CE-70: a fresh board's first `task new` lands at LATER and turns G-W5 red; its remedy says
    one item goes to NOW, where `re-rank with promote` left a new user guessing."""
    key = started(eng)
    a = task(eng, key)
    [f] = guards(eng, "G-W5")
    assert f.message == "NOW holds 0 (none); the cap is exactly 1"
    assert f.remedy == "ask the owner which open item is worked on now, then `task promote <id> NOW`", f.remedy
    eng.store.set(a.id, {"pri": "NOW"}, **kw(key))
    b = task(eng, key)
    eng.store.set(b.id, {"pri": "NOW"}, **kw(key))  # a hand edit past the cap: demoting is the fix, not promoting
    assert guards(eng, "G-W5")[0].remedy == "re-rank with `promote`"


def test_an_empty_now_with_a_cap_of_two_asks_for_items(tmp_path):
    """CE-70: the G-W5 remedy names the cap when it is not one."""
    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["caps"] = {"NOW": 2}
    e = _engine(tmp_path, cfg)
    key = started(e)
    task(e, key)
    assert guards(e, "G-W5")[0].remedy == "ask the owner which open items are worked on now (NOW holds exactly 2), then `task promote <id> NOW`"


def test_a_value_of_the_wrong_declared_type_is_refused(eng):
    key = started(eng)
    rec = task(eng, key)
    with pytest.raises(Refusal, match="not a date"):
        eng.store.set(rec.id, {"created": "2026-10-08"}, **kw(key))  # a quoted string, not a date
    with pytest.raises(Refusal, match="not a key"):
        eng.store.set(rec.id, {"moved": "yesterday"}, **kw(key))


# -- orient flags next work that waits on parked work (CE-116) ------------------------------------


@pytest.mark.criterion("AC-91")
def test_orient_flags_next_work_whose_deps_are_parked(eng):
    """Adhoc AAR entry 28: the banner's next task waited on a SOMEDAY task and nothing said so."""
    heading = "## Next work waits on parked items: tell the owner\n"
    key = started(eng)
    parked = task(eng, key, "Parked", pri="SOMEDAY")
    later = task(eng, key, "Later work")
    nxt = task(eng, key, "Next work", pri="NEXT", deps=[parked.id], extra={"labels": ["epic"]})  # an epic may wait on a blocker below NEXT (CE-336)
    named = task(eng, key, "The banner's next", deps=[parked.id, later.id])  # LATER: flagged only as the banner's next
    quiet = task(eng, key, "Waits on work, not parked", pri="NEXT", deps=[later.id], extra={"labels": ["epic"]})
    section = eng.orient(key).split(heading, 1)[1].split("\n## ", 1)[0]
    assert section.splitlines() == [f"- {nxt.id} (NEXT) waits on {parked.id}, which is SOMEDAY (parked): drop the dep, promote it, or re-rank {nxt.id}"], section
    (eng.root / "HANDOFF.md").write_text(NOTE.replace("- The banner says where things stand.", f"- Next (owner): {named.id}.").format(key="2026-10-07b"), encoding="utf-8")
    section = eng.orient(key).split(heading, 1)[1].split("\n## ", 1)[0]
    assert f"- {named.id} (LATER, named next in the banner) waits on {parked.id}, which is SOMEDAY (parked): drop the dep, promote it, or re-rank {named.id}" in section.splitlines(), section
    assert quiet.id not in section and later.id + "," not in section
    eng.promote(parked.id, "LATER", **kw(key))
    assert heading not in eng.orient(key)


# -- orient: upstream and foreign commits (CE-114, CE-101) -----------------------------------------


def _section(out, heading):
    return out.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0] if f"## {heading}\n" in out else None


@pytest.mark.criterion("AC-93")
def test_orient_compares_head_with_upstream_and_flags_a_push_made_outside_a_session(eng, tmp_path_factory):
    """CE-114 (adhoc AAR entry 26): a push made while no session was open was recorded nowhere."""
    root = eng.root
    assert _section(eng.orient(None), "Upstream") is None  # no git, no upstream: nothing said
    _repo(root)
    assert _section(eng.orient(None), "Upstream") is None  # no upstream
    remote = tmp_path_factory.mktemp("remote") / "origin.git"
    _git(remote.parent, "init", "-q", "--bare", "-b", "main", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "-q", "-u", "origin", "main")  # no session open: the op log has none
    lines = _section(eng.orient(None), "Upstream").splitlines()
    assert lines[0] == "- HEAD is 0 commits ahead of origin/main and 0 behind (as of the last fetch)", lines
    assert lines[1].startswith("- the last push to origin/main, at ") and "came while no session was open: tell the owner" in lines[1], lines
    key = started(eng)  # open from here on
    _commit_as(root, key, "2026-10-08T00:00:00+08:00")
    assert _section(eng.orient(key), "Upstream").splitlines()[0] == "- HEAD is 1 commit ahead of origin/main and 0 behind (as of the last fetch)"
    _git(root, "push", "-q")
    up = _section(eng.orient(key), "Upstream").splitlines()  # pushed inside a session: the push state, which the banner no longer carries (CE-195)
    sha = _git(root, "rev-parse", "--short", "HEAD").strip()
    assert up[0] == "- HEAD is 0 commits ahead of origin/main and 0 behind (as of the last fetch)" and len(up) == 2, up
    assert up[1].startswith(f"- the last push to origin/main: {sha}, at ") and "no session" not in up[1], up
    eng.session_close(key, actor=ACTOR, rows="none", summary=["pushed"], receipts=receipts())
    dead, other = started(eng), started(eng)
    eng.session_abandon(dead, force=True, **kw(other))  # an abandoned stub's window ends there
    eng.session_close(other, actor=ACTOR, rows="none", summary=["abandoned one"], receipts=receipts())
    time.sleep(1.1)  # the reflog keeps whole seconds and a window includes its close: push after the close's second
    (root / "plain.txt").write_text("plain\n", encoding="utf-8")  # a commit with no `Session:` trailer: a close commit would be attributed (AC-221)
    _git(root, "add", "plain.txt")
    _git(root, "commit", "-q", "-m", "plain")
    _git(root, "push", "-q")
    assert "came while no session was open" in _section(eng.orient(None), "Upstream")


def _pushed_repo(eng, tmp_path_factory):
    """A repo whose ``main`` is on a bare ``origin``, with a session open and HEAD pushed."""
    root = eng.root
    _repo(root)
    remote = tmp_path_factory.mktemp("remote") / "origin.git"
    _git(remote.parent, "init", "-q", "--bare", "-b", "main", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    key = started(eng)
    _git(root, "push", "-q", "-u", "origin", "main")
    return root, key


def _close_line(eng, key):
    out = eng.session_close(key, actor=ACTOR, rows="none", summary=["done"], receipts=receipts())
    assert eng.read_ledger().get(key).kind == "close"
    assert "no remote" not in eng.read_ledger().get(key).text, "a warning, never part of the entry"
    return out.splitlines()[0]


@pytest.mark.criterion("AC-298")
def test_a_close_names_commits_on_no_remote(eng, tmp_path_factory):
    root, key = _pushed_repo(eng, tmp_path_factory)
    _commit_as(root, key, "2026-10-08T00:00:00+08:00")
    assert "; WARNING: 1 commit of HEAD is on no remote (as this clone last saw it)" in _close_line(eng, key)


@pytest.mark.criterion("AC-298")
@pytest.mark.parametrize("how", ["no git", "no remote", "pushed to a branch that is not main"])
def test_a_close_is_quiet_where_nothing_is_owed(eng, tmp_path_factory, how):
    if how == "no git":
        key = started(eng)
    elif how == "no remote":
        _repo(eng.root)
        key = started(eng)
    else:
        root, key = _pushed_repo(eng, tmp_path_factory)
        _commit_as(root, key, "2026-10-08T00:00:00+08:00")
        _git(root, "push", "-q", "origin", "HEAD:ci/x")
    assert "on no remote" not in _close_line(eng, key)


@pytest.mark.criterion("AC-298")
def test_the_unpushed_check_makes_no_network_call(eng, tmp_path_factory, monkeypatch):
    root, key = _pushed_repo(eng, tmp_path_factory)
    _git(root, "remote", "set-url", "origin", str(root / "no-such-remote.git"))
    _commit_as(root, key, "2026-10-08T00:00:00+08:00")
    real, asked = L._git, []
    monkeypatch.setattr(L, "_git", lambda where, *args: asked.append(args[0]) or real(where, *args))
    assert eng._unpushed().startswith("1 commit of HEAD is on no remote")
    assert asked == ["remote", "rev-list"], asked
    monkeypatch.setattr(L, "_git", real)
    assert "1 commit of HEAD is on no remote" in _close_line(eng, key)


def _push_line(eng):
    return next(x for x in _section(eng.orient(None), "Upstream").splitlines() if x.startswith("- the last push"))


@pytest.mark.criterion("AC-221")
def test_a_pushed_close_commit_is_attributed_to_its_session_not_flagged(eng, tmp_path_factory):
    """CE-267: the push that follows a close lands after the session's window, and was flagged as made
    while no session was open. A pushed commit whose last paragraph's `Session:` trailer names a
    closed session is that session's close commit: attributed. Anything else is still flagged."""
    root = eng.root
    _repo(root)
    remote = tmp_path_factory.mktemp("remote") / "origin.git"
    _git(remote.parent, "init", "-q", "--bare", "-b", "main", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "-q", "-u", "origin", "main")
    key = started(eng)
    _commit_as(root, key, "2026-10-08T00:00:00+08:00")
    eng.session_close(key, actor=ACTOR, rows="none", summary=["closed, then pushed"], receipts=receipts())
    time.sleep(1.1)  # the push falls after the close's second: outside the window
    _git(root, "push", "-q")
    line = _push_line(eng)
    assert line.endswith(f"(the close commit of {key})") and "came while" not in line, line
    time.sleep(1.1)
    (root / "plain.txt").write_text("plain\n", encoding="utf-8")
    _git(root, "add", "plain.txt")
    _git(root, "commit", "-q", "-m", "plain, no trailer")
    _git(root, "push", "-q")
    assert "came while no session was open" in _push_line(eng)  # no trailer: flagged, as before
    dead, other = started(eng), started(eng)
    eng.session_abandon(dead, force=True, **kw(other))
    eng.session_close(other, actor=ACTOR, rows="none", summary=["abandoned one"], receipts=receipts())
    time.sleep(1.1)
    _commit_as(root, dead, "2026-10-08T00:00:00+08:00", name="dead.txt")  # trailer names an abandoned session
    _git(root, "push", "-q")
    assert "came while no session was open" in _push_line(eng)  # only a closed session attributes
    time.sleep(1.1)
    _commit_as(root, "2099-01-01z", "2026-10-08T00:00:00+08:00", name="ghost.txt")  # a key the ledger never held
    _git(root, "push", "-q")
    assert "came while no session was open" in _push_line(eng)
    time.sleep(1.1)
    (root / "title.txt").write_text("t\n", encoding="utf-8")
    _git(root, "add", "title.txt")
    _git(root, "commit", "-q", "-m", f"Session: {key}\n\nthe key in the title and body is no trailer")
    _git(root, "push", "-q")
    assert "came while no session was open" in _push_line(eng)  # a trailer is read in the last paragraph only


@pytest.mark.criterion("AC-222")
def test_orient_owes_a_ci_verdict_on_the_last_push_until_a_close_records_it(eng, tmp_path_factory):
    """CE-267: the CI verdict on a pushed commit was told to the owner once and recorded nowhere. Orient
    lists it as owed until a close's `ci:` receipt names the commit; another commit's receipt clears nothing."""
    root = eng.root
    assert _section(eng.orient(None), "CI verdict owed") is None  # no git
    _repo(root)
    assert _section(eng.orient(None), "CI verdict owed") is None  # no upstream
    remote = tmp_path_factory.mktemp("remote") / "origin.git"
    _git(remote.parent, "init", "-q", "--bare", "-b", "main", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    base = _git(root, "rev-parse", "HEAD").strip()
    _git(root, "push", "-q", "-u", "origin", "main")
    key = started(eng)
    _commit_as(root, key, "2026-10-08T00:00:00+08:00")
    eng.session_close(key, actor=ACTOR, rows="none", summary=["closed, then pushed"], receipts=receipts())
    time.sleep(1.1)
    _git(root, "push", "-q")
    sha, full = (_git(root, "rev-parse", *a, "HEAD").strip() for a in (["--short"], []))
    owed = _section(eng.orient(None), "CI verdict owed")
    assert owed and f"CI verdict owed for {sha} " in owed and '--ci "' in owed and f"--follows {key}" in owed, owed
    other = started(eng)
    eng.session_close(other, actor=ACTOR, rows="none", summary=["named the base"], receipts=receipts(ci=f"{base[:7]}: green, run 0"))
    assert _section(eng.orient(None), "CI verdict owed")  # another real commit clears nothing
    third = started(eng)
    eng.session_close(third, actor=ACTOR, rows="none", summary=["recorded it"], receipts=receipts(ci=f"{sha}: green, run 1"))
    assert eng.read_ledger().get(third).receipt("ci") == f"{sha}: green, run 1"
    assert f"- ci: {sha}: green, run 1" in (root / "ledger.md").read_text(encoding="utf-8")
    assert _section(eng.orient(None), "CI verdict owed") is None
    time.sleep(1.1)
    (root / "later.txt").write_text("later" + chr(10), encoding="utf-8")
    _git(root, "add", "later.txt")
    _git(root, "commit", "-q", "-m", "later")
    _git(root, "push", "-q")
    assert "<the key of the session that pushed it, if one did>" in _section(eng.orient(None), "CI verdict owed")  # a newer push: owed again


@pytest.mark.criterion("AC-192")
def test_a_close_recording_a_push_made_outside_a_session_clears_orients_flag(eng, tmp_path_factory):
    """CE-176: orient told the agent to record a push made while no session was open in its close,
    but nothing a close wrote was read back. A `pushed:` receipt naming the commit clears it; one
    naming another commit does not, and a later unrecorded push is flagged again."""
    root = eng.root
    _repo(root)
    base = _git(root, "rev-parse", "--short", "HEAD").strip()
    (root / "tip.txt").write_text("tip\n", encoding="utf-8")
    _git(root, "add", "tip.txt")
    _git(root, "commit", "-q", "-m", "tip")
    sha, full = (_git(root, "rev-parse", *a, "HEAD").strip() for a in (["--short"], []))
    remote = tmp_path_factory.mktemp("remote") / "origin.git"
    _git(remote.parent, "init", "-q", "--bare", "-b", "main", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "-q", "-u", "origin", "main")  # no session open
    line = _push_line(eng)
    assert "came while no session was open: tell the owner" in line and f'--pushed "{sha}: ' in line, line
    time.sleep(1.1)  # the reflog keeps whole seconds and a window includes its start: open after the push's second
    other = started(eng)
    assert "came while no session was open" in _push_line(eng)  # open, but nothing recorded yet
    eng.session_close(other, actor=ACTOR, rows="none", summary=["named the base"], receipts=receipts(pushed=f"{base}: the base, not the tip"))
    assert "came while no session was open" in _push_line(eng)  # another real commit clears nothing
    key = started(eng)
    eng.session_close(key, actor=ACTOR, rows="none", summary=["recorded a push"], receipts=receipts(pushed=f"{full}:  main to origin,\n gate not run"))
    assert eng.read_ledger().get(key).receipt("pushed") == f"{full}: main to origin, gate not run"
    line = _push_line(eng)
    assert line.startswith(f"- the last push to origin/main: {sha}, at ") and line.endswith(f"(while no session was open; recorded in {key}'s close)"), line
    assert "came while" not in line
    short = started(eng)
    eng.session_close(short, actor=ACTOR, rows="none", summary=["recorded it short"], receipts=receipts(pushed=f"{sha}: main to origin, again"))
    assert _push_line(eng).endswith(f"(while no session was open; recorded in {short}'s close)")  # the newest close that names it
    time.sleep(1.1)  # the reflog keeps whole seconds and a window includes its close
    (root / "later.txt").write_text("later\n", encoding="utf-8")
    _git(root, "add", "later.txt")
    _git(root, "commit", "-q", "-m", "later")
    _git(root, "push", "-q")
    assert "came while no session was open" in _push_line(eng)  # the receipts name the old tip, not this one


@pytest.mark.criterion("AC-192")
def test_session_close_refuses_a_malformed_pushed_receipt_before_any_write(eng):
    """CE-176, DEC-238: `<hash>[, <hash>...]: <note>`, each hash naming a commit here."""
    root = eng.root
    key = started(eng)
    led = root / "ledger.md"

    def refused(value, match):
        before = led.read_bytes()
        with pytest.raises(Refusal) as e:
            eng.session_close(key, actor=ACTOR, rows="none", summary=["x"], receipts=receipts(pushed=value))
        assert match in e.value.message, (value, e.value.message)
        assert led.read_bytes() == before and eng.read_ledger().get(key).kind == "open"

    refused("abcdef1: x", "no commit here")  # no git at all
    _repo(root)
    sha = _git(root, "rev-parse", "--short", "HEAD").strip()
    refused("5c61449", "no note")
    refused(f"{sha}:   ", "no note")
    refused("444efcc..5c61449: range", "is not a commit hash")
    refused("abc: too short", "is not a commit hash")
    refused("defaced: words", "no commit here")
    eng.session_close(key, actor=ACTOR, rows="none", summary=["x"], receipts=receipts(pushed=f"{sha}, {sha}: twice, fine"))
    assert eng.read_ledger().get(key).receipt("pushed") == f"{sha}, {sha}: twice, fine"


@pytest.mark.criterion("AC-222")
def test_session_close_refuses_a_malformed_ci_receipt_before_any_write(eng):
    """CE-267: the `ci` receipt is `<hash>[, <hash>...]: green|red, <run>`, each hash naming a commit here."""
    root = eng.root
    key = started(eng)
    led = root / "ledger.md"

    def refused(value, match):
        before = led.read_bytes()
        with pytest.raises(Refusal) as e:
            eng.session_close(key, actor=ACTOR, rows="none", summary=["x"], receipts=receipts(ci=value))
        assert match in e.value.message, (value, e.value.message)
        assert led.read_bytes() == before and eng.read_ledger().get(key).kind == "open"

    refused("abcdef1: green, r", "the `ci` receipt names `abcdef1`, which is no commit here")  # no git at all
    _repo(root)
    sha = _git(root, "rev-parse", "--short", "HEAD").strip()
    refused("5c61449", "no note")
    refused(f"{sha}:   ", "no note")
    refused("444efcc..5c61449: green, range", "is not a commit hash")
    refused("abc: green, too short", "is not a commit hash")
    refused("defaced: green, words", "no commit here")
    refused(f"{sha}: amber, run 1", "opens with `amber`, not `green` or `red`")
    refused(f"{sha}: run 1", "not `green` or `red`")
    eng.session_close(key, actor=ACTOR, rows="none", summary=["x"], receipts=receipts(ci=f"{sha}:  Red,\n run 1"))
    assert eng.read_ledger().get(key).receipt("ci") == f"{sha}: Red, run 1"


@pytest.mark.criterion("AC-94")
def test_orient_lists_the_foreign_commits_this_session_and_abandoned_ones_reconcile(eng):
    """CE-101: `ledger.foreign_commits` was built (CE-65) but only the by-hand recipe used it."""
    root = eng.root
    _repo(root)

    def by_hand(name):
        (root / name).write_text("x\n", encoding="utf-8")
        _git(root, "add", name)
        _git(root, "commit", "-q", "-m", f"{name} made outside the engine")
        return _git(root, "rev-parse", "--short=7", "HEAD").strip()

    started(eng)
    one = by_hand("one.txt")
    first = started(eng)  # reconciles `one`
    two = by_hand("two.txt")
    me = started(eng)  # reconciles `two`
    assert _section(eng.orient(me), "Foreign commits to reconcile").splitlines() == [f"- {two} two.txt made outside the engine (t; this session's range)"]
    assert _section(eng.orient(first), "Foreign commits to reconcile").splitlines() == [f"- {one} one.txt made outside the engine (t; this session's range)"]
    eng.session_abandon(first, force=True, **kw(me))  # no one else will reconcile `one`
    assert _section(eng.orient(me), "Foreign commits to reconcile").splitlines() == [
        f"- {two} two.txt made outside the engine (t; this session's range)", f"- {one} one.txt made outside the engine (t; abandoned {first}'s range)"]


# -- one agent, one actor spelling (CE-122) -------------------------------------------------------


@pytest.mark.criterion("AC-89")
def test_session_start_warns_when_the_op_log_signs_this_agent_another_way(eng):
    """Adhoc AAR entry 35: one agent signed under three spellings, so a query for one missed the
    rest. `session start` names the spelling the op log already uses."""
    from context_engine import ops
    from context_engine.working import same_agent

    o = ops.OPS["session_start"]

    def start(actor):
        return o.call(eng, ops.Caller(None, actor))[1]

    assert "warning" not in start("claude-code/claude-opus-5-5")  # the first spelling (committed as `claude-code/opus-5.5`, DEC-324)
    assert "warning" not in start("claude-code/claude-opus-5-5")  # the same spelling again
    for same in ("claude-code/opus-5.5", "claude-code/Opus-5_5", "claude-code/claude-opus-5-5-20260101"):
        assert "warning" not in start(same), same  # the same committed form: no drift
    eng.session_start(actor="claude-code/claude-opus-5-5")  # a line in the old form, as history holds them (a direct call keeps its actor)
    assert eng.actor_spellings("claude-code/opus-5.5") == []  # history in the old form is not drift
    for other in ("claude-code/Opus", "claude-code/opus"):
        out = start(other)
        assert "\nwarning: the op log already signs this agent as `claude-code/opus-5.5` (" in out, out  # the committed form, most used first
        assert "unless this is another model, set CE_ACTOR to this model's id (it is committed as `claude-code/opus-5.5`" in out, out
    for unrelated in ("claude-code/claude-sonnet-5", "other-harness/claude-opus-5-5", "human:avery"):
        assert "warning" not in start(unrelated), unrelated
    assert same_agent("claude-code/opus", "claude-code/claude-opus-5-5") and not same_agent("claude-code/opus", "claude-code/opus2")
    assert not same_agent("claude-code/opus-55", "claude-code/opus-5-5")
    assert eng.actor_spellings("claude-code/opus")[0][0] == "claude-code/opus-5.5"  # most used first


def test_session_start_warning_names_every_spelling_tied_for_most_used(eng):
    """CE-317 (python-peass feedback 2026-12-12): with one op line each, the warning's signature flipped on
    sort order; the more-used spelling leads, and a tie names both."""
    from context_engine import ops

    o = ops.OPS["session_start"]
    eng.session_start(actor="claude-code/opus")
    eng.session_start(actor="claude-code/opus-5.5-fast")
    out = o.call(eng, ops.Caller(None, "claude-code/opus-5.5"))[1]
    assert "(it is committed as `claude-code/opus` or `claude-code/opus-5.5-fast`;" in out, out
    eng.session_start(actor="claude-code/opus-5.5-fast")  # now one spelling leads
    out = o.call(eng, ops.Caller(None, "claude-code/opus-5.5"))[1]
    assert "(it is committed as `claude-code/opus-5.5-fast`;" in out and "or `claude-code/opus`" not in out, out
    assert out.index("`claude-code/opus-5.5-fast` (") < out.index("`claude-code/opus` (")


@pytest.mark.parametrize("actor,warns", [
    ("claude-code/agent", True), ("claude-code/test", True), ("claude-code/agent2", True), ("claude-code/run-2026", True),
    ("codex/assistant", False), ("gemini/gemini-pro", False), ("cursor/auto", False),
    ("claude-code/claude-sonnet-5-5", False), ("claude-code/opus-5.5", False), ("claude-code/claude-opus-5-5", False),
    ("claude-code/fable", False), ("claude-code/opus", False), ("codex/gpt-5", False),
    ("human:avery", False), ("process:housekeep", False),
])
def test_session_start_warns_when_the_actor_names_no_model_id(eng, actor, warns, monkeypatch):
    """CE-317: a model-less actor (`claude-code/agent`) gets the bare `Claude` co-author; warn, never refuse.
    Real ids and the non-agent actors do not warn."""
    from context_engine import ops

    monkeypatch.delenv("CE_CO_AUTHOR", raising=False)
    code, out = ops.OPS["session_start"].call(eng, ops.Caller(None, actor))
    assert code == 0 and "opened" in out, out  # never a refusal
    assert ("names no model id" in out) is warns, out
    if warns:  # the consequence is what co_author returns, nothing else
        assert ("warning: the actor `%s` names no model id, so this session's commits carry the co-author `Claude <noreply@anthropic.com>`; "
                "set CE_ACTOR to `<harness>/<model id>` (e.g. `claude-code/claude-opus-5-5`) for this session's writes") % actor in out, out


def test_actor_lacks_model_id_leaves_role_names_alone(monkeypatch):
    from context_engine.working import actor_lacks_model_id

    monkeypatch.delenv("CE_CO_AUTHOR", raising=False)

    for role in ("owner", "hook", "engine", "human:x", "process:y"):
        assert not actor_lacks_model_id(role), role  # no model slot: not an agent's `<harness>/<model>`
    assert actor_lacks_model_id("claude-code/agent") and actor_lacks_model_id("claude-code/agent2")
    assert not actor_lacks_model_id("codex/assistant") and not actor_lacks_model_id("gemini/gemini-pro")


# -- abandoning a stale stub (CE-124, DEC-69 amending DEC-29) ------------------------------------


def _closes(eng, n):
    """``n`` sessions that open and close cleanly, after whatever came before."""
    for _ in range(n):
        k = started(eng)
        eng.session_close(k, actor=ACTOR, rows="none", summary=["nothing"], receipts=receipts())


@pytest.mark.criterion("AC-88")
def test_session_abandon_marks_a_stale_stub_and_files_a_baton_for_what_it_left(eng):
    dead = started(eng)
    task(eng, dead, "Half done")  # its uncommitted write: what it left in flight
    _closes(eng, 3)
    me = started(eng)
    assert [k for k, *_ in eng.stale_stubs(me)] == [dead]
    out = eng.session_abandon(stale=True, **kw(me))
    assert out.startswith(f"{dead}: abandoned (3 closes or pauses since its last activity") and "BTN-1 filed" in out, out
    entry = eng.read_ledger().get(dead)
    assert entry.kind == "abandoned" and f"## {dead} · kind: abandoned" in entry.text
    assert entry.field("opened") and entry.field("abandoned").startswith(f"{me}: never closed or paused")  # its lines kept
    baton = next(eng.store.records("baton"))
    assert baton.doc.get("session") == me and f"Settle what {dead} left in flight: 1 uncommitted op line naming tasks/CE-1-" in baton.doc.body, baton.doc.body
    assert eng.session_abandon(stale=True, **kw(me)).startswith("no stale stubs")
    section = eng.orient(me).split("## Other open sessions: show the owner, one line each\n", 1)[1].split("\n## ", 1)[0]
    assert dead not in section


@pytest.mark.criterion("AC-88")
def test_a_stub_short_of_the_window_or_ones_own_is_refused(eng):
    live = started(eng)
    _closes(eng, 2)
    me = started(eng)
    with pytest.raises(Refusal, match=rf"{live} is not stale: .* 2 closes or pauses came after \(the window is 3"):
        eng.session_abandon(live, **kw(me))
    with pytest.raises(Refusal, match="this session's own key"):
        eng.session_abandon(me, force=True, **kw(me))
    assert eng.session_abandon(stale=True, **kw(me)).startswith("no stale stubs")
    out = eng.session_abandon(live, force=True, **kw(me))  # the owner's word
    assert out.startswith(f"{live}: abandoned") and "nothing uncommitted" in out, out
    assert "on the owner's word" in eng.read_ledger().get(live).field("abandoned")
    with pytest.raises(Refusal, match="has no open stub"):
        eng.session_abandon(live, force=True, **kw(me))


@pytest.mark.criterion("AC-88")
def test_activity_resets_the_window(eng):
    """DEC-29: a live session resets the count by doing anything."""
    busy = started(eng)
    _closes(eng, 2)
    task(eng, busy, "Still working")  # newer than both closes
    _closes(eng, 2)
    me = started(eng)
    assert eng.stale_stubs(me) == []
    _closes(eng, 1)
    assert [k for k, *_ in eng.stale_stubs(me)] == [busy]


@pytest.mark.criterion("AC-88")
def test_a_commit_newer_than_the_closes_resets_the_window(eng, monkeypatch):
    """A session whose newest activity is a commit (no op line) is live since that commit."""
    quiet = started(eng)
    _closes(eng, 3)
    me = started(eng)
    assert [k for k, *_ in eng.stale_stubs(me)] == [quiet]
    monkeypatch.setattr(eng, "last_active", lambda keys: {k: ("2031-01-01T00:00:00+08:00", "commit abc1234") for k in keys})
    assert eng.stale_stubs(me) == []


def _repo(root):
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")


def _commit_as(root, key, when, name="wip.txt"):
    """A by-hand commit carrying the op log, trailered for ``key``, with committer and author date ``when``."""
    (root / name).write_text(f"{key}\n", encoding="utf-8")
    _git(root, "add", "-A")
    env = {**os.environ, "GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when}
    subprocess.run(["git", "commit", "-q", "-m", f"by hand\n\nSession: {key}"], cwd=root, check=True, env=env)


@pytest.mark.criterion("AC-88")
def test_a_commit_counts_by_its_op_log_position_not_its_date(eng):
    """CE-129: a commit's date can be wrong (a skewed clock, a rebase), so the closes after a
    session's newest commit are the ones its op log does not carry, whatever its date says."""
    _repo(eng.root)
    dead = started(eng)
    _commit_as(eng.root, dead, "2031-01-01T00:00:00+08:00")  # a clock years fast: newer than every close by date
    _closes(eng, 3)
    me = started(eng)
    assert [k for k, *_ in eng.stale_stubs(me)] == [dead], eng.staleness([dead])
    live = started(eng)
    _closes(eng, 3)
    _commit_as(eng.root, live, "2031-01-02T00:00:00+08:00", "more.txt")  # carries all three closes
    assert live not in [k for k, *_ in eng.stale_stubs(me)], eng.staleness([live])
    _closes(eng, 3)
    assert live in [k for k, *_ in eng.stale_stubs(me)], eng.staleness([live])


@pytest.mark.criterion("AC-88")
def test_the_abandon_baton_names_the_open_items_the_dead_session_took_up(eng):
    """CE-131: a session that committed everything still leaves the tasks it was working on;
    the baton names the open items it last wrote or moved, not only uncommitted op lines."""
    _repo(eng.root)
    first = started(eng)
    took, other, done = task(eng, first, "Taken up"), task(eng, first, "Not touched"), task(eng, first, "Finished")
    eng.session_close(first, actor=ACTOR, rows="none", summary=["filed"], receipts=receipts())
    dead = started(eng)
    eng.touch(took.id, **kw(dead))
    eng.touch(done.id, **kw(dead))
    eng.close(done.id, "done", **kw(dead))
    _commit_as(eng.root, dead, "2026-10-08T00:00:00+08:00")  # everything it wrote is committed
    _closes(eng, 3)
    me = started(eng)
    out = eng.session_abandon(dead, **kw(me))
    assert "BTN-1 filed" in out, out
    body = next(eng.store.records("baton")).doc.body
    assert f"Settle what {dead} left in flight: open item it last wrote or moved, {took.id}: check" in body, body
    assert "uncommitted" not in body and other.id not in body and done.id not in body, body


@pytest.mark.criterion("AC-88")
def test_a_stub_with_no_op_line_counts_from_when_it_opened(eng):
    """A stub written by hand without its op line is not stale for closes that came before it."""
    _closes(eng, 3)
    me = started(eng)
    path = eng.root / "ledger.md"
    led = L.parse_ledger(path.read_text(encoding="utf-8"))
    led.entries.insert(0, L.Entry("2026-10-09a", "open", L.render_open("2026-10-09a", "2031-01-01T00:00:00+08:00", ACTOR)))
    path.write_text(led.render(), encoding="utf-8")
    assert eng.staleness(["2026-10-09a"])["2026-10-09a"][0] == 0
    assert eng.stale_stubs(me) == []
    with pytest.raises(Refusal, match="--force with --stale"):
        eng.session_abandon(stale=True, force=True, **kw(me))


# -- the MCP mark: orient names the registration until a tool call reaches the engine (CE-177, DEC-155)

MCP_PART = "## MCP server not seen: the plugin is recommended\n"


@pytest.mark.criterion("AC-195")
def test_orient_names_the_mcp_registration_until_a_tool_call_marks_the_clone(eng):
    """E1, E2, E4: a fresh clone's orient recommends the plugin (CE-280); the mark is one line
    (UTC time, the engine interpreter), in the ignored lock dir, and clears it; it is written once."""
    import sys
    from pathlib import Path

    out = eng.orient(None)
    assert MCP_PART in out, out
    line = out.split(MCP_PART, 1)[1].split("\n", 1)[0]
    assert K.PLUGIN_INSTALL in line and "claude mcp add" not in line and "CLI carries every operation" in line, line
    eng.mark_mcp()
    mark = eng.root / ".context" / "mcp-seen"
    text = mark.read_text(encoding="utf-8")
    assert text.count("\n") == 1 and text.endswith(f" {Path(sys.executable).as_posix()}\n"), text
    assert re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ ", text), text
    assert (eng.root / ".context" / ".gitignore").read_text(encoding="utf-8") == "*\n"
    assert MCP_PART not in eng.orient(None)
    later = Engine(eng.root, now=lambda: dt.datetime(2030, 1, 1, tzinfo=dt.timezone.utc))
    later.mark_mcp()
    assert mark.read_text(encoding="utf-8") == text, "the mark is written once, never refreshed (DEC-259)"


@pytest.mark.criterion("AC-195")
def test_the_mcp_mark_recreates_its_ignored_dir(eng):
    """E3: with `.context/` gone, the mark brings it back with its `.gitignore`, so git sees nothing there."""
    import shutil

    eng.store.private_dir()
    shutil.rmtree(eng.root / ".context")
    _git(eng.root, "init", "-q", "-b", "main")
    eng.mark_mcp()
    assert (eng.root / ".context" / "mcp-seen").is_file()
    assert (eng.root / ".context" / ".gitignore").read_text(encoding="utf-8") == "*\n"
    status = _git(eng.root, "status", "--porcelain", "--untracked-files=all")
    assert not [ln for ln in status.splitlines() if ".context" in ln], status


@pytest.mark.criterion("AC-195")
def test_a_root_lockfile_leaves_no_mark_and_no_notice(tmp_path):
    """E5: a lockfile at the root has no untracked dir, so nothing is written there and orient says nothing."""
    cfg = copy.deepcopy(CONFIG)
    cfg["engine"]["lockfile"] = "engine.lock"
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (tmp_path / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    e = Engine(tmp_path, today=lambda: TODAY)
    before = sorted(p.name for p in tmp_path.iterdir())
    assert e.mcp_mark() is None
    e.mark_mcp()
    assert sorted(p.name for p in tmp_path.iterdir()) == before and not (tmp_path / "mcp-seen").exists()
    assert MCP_PART not in e.orient(None)


@pytest.mark.criterion("AC-195")
def test_the_mcp_mark_never_fails_a_call(eng, monkeypatch):
    """E6: a mark that cannot be written is swallowed (DEC-263): the call goes on, and orient still names the step."""
    import pathlib

    def refuse(self, *a, **k):
        raise PermissionError("read-only")

    monkeypatch.setattr(pathlib.Path, "write_text", refuse)
    eng.mark_mcp()
    monkeypatch.undo()
    assert not (eng.root / ".context" / "mcp-seen").exists()
    assert MCP_PART in eng.orient(None)


PLUGIN_PART = "## MCP server not seen: plugin enabled, not called yet\n"


@pytest.fixture(autouse=True)
def _own_claude_config(tmp_path_factory, monkeypatch):
    """The user's real Claude Code settings and install list must not decide a test (CE-280, CE-359)."""
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path_factory.mktemp("claude-home")))
    monkeypatch.delenv("CLAUDE_CODE_PLUGIN_CACHE_DIR", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_PLUGIN_SEED_DIR", raising=False)


def _settings(base, name, plugins):
    base.mkdir(parents=True, exist_ok=True)
    (base / name).write_text(json.dumps({"enabledPlugins": plugins}), encoding="utf-8")


@pytest.mark.criterion("AC-195")
@pytest.mark.parametrize("where", ["local", "project", "user"])
def test_orient_tells_an_enabled_plugin_from_an_unregistered_one(eng, where, monkeypatch):
    """CE-280: with the plugin enabled in any of the three settings files, orient says the server is
    not called yet, offers no install command and no `claude mcp add`; the first tool call clears it."""
    copy_contract(eng)
    assert PLUGIN_PART not in eng.orient(None) and MCP_PART in eng.orient(None)
    plugins = {"context-engine@context-engine": True}
    if where == "user":
        _settings(Path(os.environ["CLAUDE_CONFIG_DIR"]), "settings.json", plugins)
    else:
        _settings(eng.root / ".claude", "settings.local.json" if where == "local" else "settings.json", plugins)
    _install_list([_record("local", eng.root)])  # installed here, so no install command (CE-359)
    out = eng.orient(None)
    assert PLUGIN_PART in out and MCP_PART not in out, out
    body = out.split(PLUGIN_PART, 1)[1].split("\n", 1)[0]
    assert "claude mcp add" not in body and "plugin install" not in body and "CLI carries every operation" in body, body
    eng.mark_mcp()
    assert PLUGIN_PART not in eng.orient(None) and MCP_PART not in eng.orient(None)
    assert "claude mcp add" not in eng.orient(None)  # the contract names it only as a fallback: no orient note beside it (DEC-461)


@pytest.mark.criterion("AC-195")
def test_a_disabled_or_unreadable_plugin_setting_reads_as_not_registered(eng):
    """CE-280: `false` in the nearer file wins over `true` further out; a malformed file names nothing;
    another plugin's entry does not count."""
    _settings(Path(os.environ["CLAUDE_CONFIG_DIR"]), "settings.json", {"context-engine@context-engine": True})
    _settings(eng.root / ".claude", "settings.local.json", {"context-engine@context-engine": False})
    assert MCP_PART in eng.orient(None) and not eng.plugin_enabled()
    (eng.root / ".claude" / "settings.local.json").write_text("{not json", encoding="utf-8")
    assert eng.plugin_enabled(), "a malformed file names nothing: the user file decides"
    (eng.root / ".claude" / "settings.local.json").write_text("[" * 200_000 + "]" * 200_000, encoding="utf-8")
    assert eng.plugin_enabled(), "one nested too deeply to read names nothing either (CE-388)"
    _settings(eng.root / ".claude", "settings.local.json", {"other@market": True})
    (Path(os.environ["CLAUDE_CONFIG_DIR"]) / "settings.json").unlink()
    assert not eng.plugin_enabled() and MCP_PART in eng.orient(None)


# -- an enabled plugin nobody installed: orient says so, and stays quiet where it cannot tell (CE-359, DEC-475)

NOT_INSTALLED = "## Plugin enabled but not installed: tell the owner\n"
KEY = "context-engine@context-engine"


def _record(scope, project=None):
    rec = {"scope": scope, "installPath": "x", "version": "1"}
    if project is not None:
        rec["projectPath"] = str(project)
    return rec


def _install_list(records, doc=None, marketplace=None):
    """Claude Code's install list under the test's own config dir; ``doc`` replaces the whole file."""
    top = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "plugins"
    top.mkdir(parents=True, exist_ok=True)
    (top / "installed_plugins.json").write_text(json.dumps(doc if doc is not None else {"version": 2, "plugins": {KEY: records}}), encoding="utf-8")
    if marketplace:
        (top / "known_marketplaces.json").write_text(json.dumps({"context-engine": {"source": {"source": marketplace}}}), encoding="utf-8")


def _enable(eng, where="project", key=KEY):
    _settings(eng.root / ".claude", "settings.local.json" if where == "local" else "settings.json", {key: True})


@pytest.mark.criterion("AC-278")
@pytest.mark.parametrize("where", ["local", "project"])
def test_orient_tells_the_owner_an_enabled_plugin_has_no_install_for_this_repo(eng, where):
    """The install list has no entry for this repo: its own part, the command, no `MCP server not seen`
    part, still shown once the mark exists, and orient stays under its cap."""
    copy_contract(eng)
    _enable(eng, where)
    _install_list([_record("local", eng.root.parent / "another-project")])
    out = eng.orient(None)
    assert NOT_INSTALLED in out and MCP_PART not in out and PLUGIN_PART not in out, out
    body = out.split(NOT_INSTALLED, 1)[1].split("\n", 1)[0]
    assert f"`claude plugin install {KEY} --scope local`" in body and "bare names" in body and "claude mcp add" not in body, body
    eng.mark_mcp()
    assert NOT_INSTALLED in eng.orient(None)
    assert len(eng.orient(None).encode("utf-8")) <= eng.w.orient_max_bytes


@pytest.mark.criterion("AC-278")
@pytest.mark.parametrize("case", ["user", "managed", "local-here", "local-parent", "project-here", "worktree"])
def test_an_install_for_this_clone_keeps_orient_from_warning(eng, case, tmp_path):
    """A user or managed record, a local or project one at this root or a parent of it, or one for the
    main checkout of this worktree, counts as installed: no warning, and the MCP part reads as before."""
    copy_contract(eng)
    _enable(eng)
    root = eng.root
    if case == "worktree":
        main = tmp_path / "main-checkout"
        (main / ".git" / "worktrees" / "wt").mkdir(parents=True)
        (root / ".git").write_text(f"gitdir: {(main / '.git' / 'worktrees' / 'wt').as_posix()}\n", encoding="utf-8")
        records = [_record("local", main)]
    else:
        records = {"user": [_record("user")], "managed": [_record("managed")], "local-here": [_record("local", root)],
                   "local-parent": [_record("local", root.parent)], "project-here": [_record("project", root)]}[case]
    _install_list(records)
    assert eng._plugin_installed(KEY) is True and eng.plugin_missing() == []
    if case != "worktree":  # a `.git` file with no repo behind it is not a place to run orient
        out = eng.orient(None)
        assert NOT_INSTALLED not in out and PLUGIN_PART in out, out


@pytest.mark.criterion("AC-278")
@pytest.mark.parametrize("case", ["missing", "not-json", "a-list", "version-3", "unknown-scope", "no-projectpath", "synced", "seed-dir", "directory-marketplace", "file-marketplace", "backtick-key", "semicolon-key"])
def test_an_install_list_orient_cannot_read_gives_no_alarm(eng, case, monkeypatch):
    """Where installed cannot be told (no file, an odd file or key, `@synced`, a seed directory, a record
    of another scope, a local-path marketplace), orient does not claim the plugin is missing."""
    copy_contract(eng)
    key = {"backtick-key": "context-engine@m`x`", "semicolon-key": "context-engine@m;rm", "synced": "context-engine@synced"}.get(case, KEY)
    _enable(eng, key=key)
    other = _record("local", eng.root.parent / "another-project")
    top = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "plugins"
    if case == "not-json":
        top.mkdir(parents=True)
        (top / "installed_plugins.json").write_text("{nope", encoding="utf-8")
    elif case == "a-list":
        _install_list([], doc=[])
    elif case == "version-3":
        _install_list([other], doc={"version": 3, "plugins": {KEY: [other]}})
    elif case == "unknown-scope":
        _install_list([other, _record("enterprise-x")])
    elif case == "no-projectpath":
        _install_list([_record("local")])
    elif case in ("synced", "seed-dir", "backtick-key", "semicolon-key"):
        _install_list([other], doc={"version": 2, "plugins": {key: [other]}})
        if case == "seed-dir":
            monkeypatch.setenv("CLAUDE_CODE_PLUGIN_SEED_DIR", str(top))
    elif case != "missing":
        _install_list([other], marketplace=case.split("-")[0])
    assert eng.plugin_missing() == [] and NOT_INSTALLED not in eng.orient(None)
    assert eng.plugin_enabled()


@pytest.mark.criterion("AC-278")
def test_an_install_for_a_sibling_whose_name_starts_like_this_repo_does_not_count(eng):
    """A project record for `<root-name minus its last letter>` is another directory: the match is on whole path parts."""
    copy_contract(eng)
    _enable(eng)
    _install_list([_record("local", eng.root.parent / eng.root.name[:-1])])
    assert eng._plugin_installed(KEY) is False and NOT_INSTALLED in eng.orient(None)


@pytest.mark.criterion("AC-195")
def test_orient_offers_no_install_command_for_the_reserved_synced_origin(eng):
    """`@synced` is an origin, not a marketplace: the `not called yet` line names no command that cannot work."""
    copy_contract(eng)
    _enable(eng, key="context-engine@synced")
    body = eng.orient(None).split(PLUGIN_PART, 1)[1].split("\n", 1)[0]
    assert "plugin install" not in body, body


@pytest.mark.criterion("AC-195")
def test_orient_offers_the_install_command_only_where_installed_cannot_be_told(eng):
    """With no install list, the `not called yet` line gains a conditional install hint (CE-359); with a
    readable list that holds this repo it carries none (an install list that rules it out gets its own part)."""
    copy_contract(eng)
    _enable(eng)
    out = eng.orient(None)
    body = out.split(PLUGIN_PART, 1)[1].split("\n", 1)[0]
    assert f"if it was never installed on this machine, `claude plugin install {KEY} --scope local`" in body, body
    _install_list([_record("local", eng.root)])
    assert "plugin install" not in eng.orient(None).split(PLUGIN_PART, 1)[1].split("\n", 1)[0]


# -- ask decide: an agent closes a derivable question (CE-218, US-24, DEC-325, AC-206) ---------------

OPINION = "I agree: the owner's decision settles it.\nOption A follows."
WHY = "Blue follows from the owner's choice."


def _owner(eng, key, text="the owner chose blue"):
    return eng.record_new("decision", "Owner choice", text, {"actor": "owner"}, **kw(key))


def _decide(eng, key, qid, sources, why=WHY, **over):
    args = {"title": "Blue it is", "sources": sources, "opinion": OPINION, "opinion_by": "claude-code/claude-fable-5-5", "session": key, "actor": ACTOR, **over}
    return eng.ask_decide(qid, why, **args)


def _decided(eng, qid):
    return eng.store.get(qid).doc.get("agent_decided")["decision"]


def _snap(eng, q):
    return (q.path.read_bytes(), _decisions(eng), (eng.root / "ledger.md").read_bytes(), (eng.root / "ops.jsonl").read_bytes())


@pytest.mark.criterion("AC-206")
def test_ask_decide_closes_the_question_with_a_provisional_agent_decision_never_the_owners(eng):
    key = started(eng)
    src = _owner(eng, key)
    q = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    out = _decide(eng, key, q.id, [src.id])
    dec = eng.store.get(_decided(eng, q.id))
    assert dec.id != src.id
    assert out.startswith(f"{q.id}: decided by the agent as {dec.id} (PROVISIONAL), closed; unblocked")
    assert f"{q.id} decided by the agent as {dec.id} (overturn: ask answer {q.id})" in out
    assert dec.doc.get("actor") == "agent (test)" and dec.doc.get("decision_status") == "PROVISIONAL"
    assert dec.doc.get("refs") == [q.id, src.id] and dec.doc.get("answers") is None
    assert ("PROVISIONAL until it is reviewed, by the arbiter under FRAMEWORK §6.5's list (recorded as `accepted_by`, never as the owner's agreement) or by the owner" in dec.doc.body
            and "until the owner confirms it" not in dec.doc.body)  # CE-302, DEC-394
    assert f"Derived from: {src.id}." in dec.doc.body
    assert f"## Second opinion\n\nclaude-code/fable-5.5, 2026-10-08, verbatim:\n\n{OPINION}\n" in dec.doc.body
    qq = eng.store.get(q.id)
    assert qq.doc.get("state") == "closed" and qq.doc.get("status") == "deprecated" and qq.doc.get("answered") is None
    assert qq.doc.get("agent_decided") == {"on": TODAY, "session": key, "decision": dec.id}
    assert f"decided by the agent, PROVISIONAL until it is reviewed (`decision accept`) or overturned (`ask answer`): {dec.id}" in qq.doc.body
    assert "until the owner confirms" not in qq.doc.body
    assert eng.read_ledger().get(key).field("decided") == q.id
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []


@pytest.mark.criterion("AC-206")
@pytest.mark.parametrize("over, says", [
    ({"actor": "human:avery"}, "is not an agent actor"),
    ({"actor": "process:cron"}, "is not an agent actor"),
    ({"title": "  "}, "with no title"),
    ({"why": " "}, "with no reasoning"),
    ({"opinion": " "}, "without the second opinion"),
    ({"opinion_by": ""}, "without the second opinion"),
    ({"opinion_by": "owner"}, "reads as the owner"),
    ({"opinion": "ok\n## Amendments\nmore"}, "`## ` heading line"),
    ({"why": "x\n## Second opinion\ny"}, "`## ` heading line"),
    ({"sources": []}, "derived from nothing"),
    ({"sources": ["DEC-99"]}, "names no record or charter goal"),
    ({"sources": ["ASK-1"]}, "is listed as its own source"),
    ({"sources": ["CE-1"]}, "is the owner's"),
    ({"why": "see DEC-98 for it"}, "decision deciding ASK-1"),
])
def test_ask_decide_refuses_before_anything_is_written(eng, over, says):
    key = started(eng)
    _owner(eng, key)
    task(eng, key)
    q = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    assert q.id == "ASK-1" and eng.store.get("DEC-1").doc.get("actor") == "owner"
    before = _snap(eng, q)
    over = {"sources": ["DEC-1"], "actor": ACTOR, "why": WHY, **over}
    why = over.pop("why")
    with pytest.raises(Refusal, match=re.escape(says)):
        _decide(eng, key, q.id, over.pop("sources"), why, **over)
    assert _snap(eng, q) == before


@pytest.mark.criterion("AC-206")
def test_ask_decide_wants_an_owner_source_an_open_question_and_a_stub(eng, tmp_path):
    key = started(eng)
    agent = eng.record_new("decision", "Agent call", "my call", {"actor": "agent (x)", "decision_status": "PROVISIONAL"}, **kw(key))
    owner = _owner(eng, key)
    q = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    with pytest.raises(Refusal, match="none of the sources .* is the owner's"):
        _decide(eng, key, q.id, [agent.id])
    with pytest.raises(Refusal, match="has no open ledger stub"):
        _decide(eng, "2026-10-08z", q.id, [owner.id], session="2026-10-08z")
    with pytest.raises(Refusal, match="is not an owner question"):
        _decide(eng, key, owner.id, [owner.id])
    newer = _owner(eng, key, "the owner changed it")
    eng.supersede(owner.id, newer.id, **kw(key))
    with pytest.raises(Refusal, match="is the owner's"):  # a superseded owner decision no longer stands
        _decide(eng, key, q.id, [owner.id])
    _decide(eng, key, q.id, [newer.id, agent.id])  # one owner source among others is enough
    with pytest.raises(Refusal, match="is already closed"):
        _decide(eng, key, q.id, [newer.id])
    cfg = copy.deepcopy(CONFIG)
    del cfg["working"]["ledger"]
    bare = _engine(tmp_path / "bare", cfg)
    o2 = bare.record_new("decision", "Owner", "words", {"actor": "owner"}, **kw("2026-10-08a"))
    q3 = bare.ask_new("Which?", body=ASK_BODY, **kw("2026-10-08a"))
    with pytest.raises(Refusal, match=r"\[working\] ledger names no ledger"):
        bare.ask_decide(q3.id, "why", title="T", sources=[o2.id], opinion="o", opinion_by="fable", **kw("2026-10-08a"))


@pytest.mark.criterion("AC-206")
def test_a_deferred_owner_decision_settles_no_question_and_covers_no_accept_and_orient_pokes_the_owner(tmp_path):
    """CE-344 (DEC-460 call 4): a DEFERRED owner decision is no source for `ask decide` and no cover for
    `decision accept --covered-by`; each refusal names it and says to ask the owner to resolve it, and
    orient lists it until the owner has. Another owner source beside it still settles the question."""
    cfg = copy.deepcopy(CONFIG)
    cfg["kinds"]["decision"]["enums"] = {"decision_status": ["PROVISIONAL", "BUILT", "ACCEPTED", "DEFERRED", "SUPERSEDED", "REJECTED"]}
    e = _engine(tmp_path / "r", cfg)
    key = started(e)
    assert "Deferred decisions" not in e.orient(key)
    deferred = e.record_new("decision", "Maybe blue", "the owner leans blue, not yet", {"actor": "owner", "decision_status": "DEFERRED"}, **kw(key)).id
    standing = _owner(e, key)
    q1, q2 = (e.ask_new(f"Which colour {n}?", body=ASK_BODY, **kw(key)) for n in range(2))
    before = _snap(e, q1)
    with pytest.raises(Refusal, match=rf"{deferred} is the owner's decision but DEFERRED") as ex:
        _decide(e, key, q1.id, [deferred])
    assert "ask the owner to resolve it" in str(ex.value) and deferred in str(ex.value)
    assert f"decision supersede {deferred} <new>" in str(ex.value) and "cleared only" not in str(ex.value)  # the route for a yes
    assert _snap(e, q1) == before
    call = _call(e, key, "Agent call")
    with pytest.raises(Refusal, match=rf"--covered-by {deferred}` is the owner's decision but DEFERRED") as ex:
        _accept(e, key, [call], covered_by=deferred)
    assert "ask the owner to resolve it" in str(ex.value)
    _decide(e, key, q2.id, [deferred, standing.id])  # its opinion may be weighed beside a standing owner record
    _accept(e, key, [call], covered_by=standing.id)
    out = e.orient(key)
    assert f"## Deferred decisions: ask the owner to resolve them\n- {deferred}: Maybe blue" in out
    section = out.split("## Deferred decisions")[1]
    assert "`decision set`" in section and "decision supersede <id> <new>" in section  # the routes for a no and a yes


@pytest.mark.criterion("AC-206")
def test_ask_decide_takes_a_live_story_or_a_charter_goal_as_the_owners_source_and_no_other_story_or_rejected_decision(tmp_path):
    """The three owner sources (a live story, a standing owner decision, a charter goal) each tried alone."""
    cfg = copy.deepcopy(CONFIG)
    cfg["kinds"]["story"] = {"type": "Story", "prefix": "US", "dir": "stories", "mode": "append-only", "required": ["title"], "types": {"goals": "list"}}
    cfg["kinds"]["decision"]["enums"] = {"decision_status": ["PROVISIONAL", "BUILT", "ACCEPTED", "SUPERSEDED", "REJECTED"]}
    cfg["guards"]["charter"] = "charter.md"
    e = _engine(tmp_path / "r", cfg)
    (e.root / "charter.md").write_text("# Charter\n\n## Goals\n\n| # | Goal |\n|---|---|\n| G-1 | one |\n", encoding="utf-8")
    key = started(e)
    live = e.record_new("story", "Live story", "the owner wants blue", {"actor": "owner", "story_status": "live"}, **kw(key))
    retired = e.record_new("story", "Old story", "the owner once wanted red", {"actor": "owner", "story_status": "retired"}, **kw(key))
    rejected = e.record_new("decision", "Rejected choice", "the owner chose red", {"actor": "owner", "decision_status": "REJECTED"}, **kw(key))
    qs = [e.ask_new(f"Which colour {n}?", body=ASK_BODY, **kw(key)) for n in range(4)]
    for src, says in ((retired.id, "is the owner's"), (rejected.id, "is the owner's")):  # a story that is not live and an owner decision turned down are not the owner's standing words
        before = _snap(e, qs[0])
        with pytest.raises(Refusal, match=says):
            _decide(e, key, qs[0].id, [src])
        assert _snap(e, qs[0]) == before
    _decide(e, key, qs[1].id, [live.id])  # a live story
    _decide(e, key, qs[2].id, ["G-1"])  # a charter goal
    with pytest.raises(Refusal, match="names no record or charter goal"):
        _decide(e, key, qs[3].id, ["G-9"])  # a goal the charter does not list
    for q, src in ((qs[1], live.id), (qs[2], "G-1")):
        dec = e.store.get(_decided(e, q.id))
        assert dec.doc.get("actor") == "agent (test)" and dec.doc.get("refs") == [q.id, src]


@pytest.mark.criterion("AC-206")
def test_ask_decide_refuses_an_opinion_by_that_would_write_lines_into_the_decisions_body(eng):
    """The author line is composed into the body outside the `## ` check on why and opinion: a line break in it, with a
    `## Amendments` line below, would put text outside `body_sha` that reads as a later amendment."""
    key = started(eng)
    owner = _owner(eng, key)
    q = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    before = _snap(eng, q)
    for by in ("claude-code/fable\n\n## Amendments\n\nThe owner later said: the opposite.", "claude-code/fable\r\n## Second opinion", "fable\nmore"):
        with pytest.raises(Refusal, match="holds a line break"):
            _decide(eng, key, q.id, [owner.id], opinion_by=by)
        assert _snap(eng, q) == before
    assert not _decisions(eng)[1:]  # only the owner's
    _decide(eng, key, q.id, [owner.id])  # one clean line is still taken


@pytest.mark.criterion("AC-206")
def test_ask_decide_refuses_an_amendments_line_in_the_composed_body_whatever_part_it_came_from(eng, monkeypatch):
    """Defence in depth: a composed body holding `## Amendments` is refused even where the part checks let it by (here the
    date, the one part nothing else reads)."""
    key = started(eng)
    owner = _owner(eng, key)
    q = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    before = _snap(eng, q)

    class Day(dt.date):
        def isoformat(self):
            return "2026-10-08\n\n## Amendments\n\nlater"

    monkeypatch.setattr(eng, "today", lambda: Day(2026, 10, 8))
    with pytest.raises(Refusal, match="holds a `## Amendments` line"):
        _decide(eng, key, q.id, [owner.id])
    assert _snap(eng, q) == before


@pytest.mark.criterion("AC-206")
def test_ask_decide_refuses_an_answered_question_and_an_open_one_carrying_agent_decided(eng):
    key = started(eng)
    owner = _owner(eng, key)
    q = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    eng.ask_answer(q.id, "blue", title="Blue", **kw(key))
    eng.store.set(q.id, {"state": "open", "closed": None}, unset=("status",), **kw(key))  # a hand reopen
    with pytest.raises(Refusal, match=rf"{q.id} was already answered by the owner"):
        _decide(eng, key, q.id, [owner.id])
    q2 = eng.ask_new("Which size?", body=ASK_BODY, **kw(key))
    _decide(eng, key, q2.id, [owner.id])
    eng.store.set(q2.id, {"state": "open", "closed": None}, unset=("status",), **kw(key))  # a hand reopen
    with pytest.raises(Refusal, match="is open but carries `agent_decided:`"):
        _decide(eng, key, q2.id, [owner.id])


@pytest.mark.criterion("AC-206")
def test_the_close_names_every_decided_question_with_its_decision(eng):
    key = started(eng)
    owner = _owner(eng, key)
    q1 = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    q2 = eng.ask_new("Which size?", body=ASK_BODY, **kw(key))
    _decide(eng, key, q1.id, [owner.id])
    _decide(eng, key, q2.id, [owner.id])
    assert eng.read_ledger().get(key).field("decided") == f"{q1.id}, {q2.id}"
    d1, d2 = _decided(eng, q1.id), _decided(eng, q2.id)
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match="does not name 2 questions an agent decided") as exc:
        eng.session_close(key, actor=ACTOR, rows="x", summary=["did it"], receipts=receipts())
    assert f"`{q1.id} decided by the agent as {d1} (overturn: ask answer {q1.id})`" in exc.value.remedy and f"{q2.id} decided by the agent as {d2}" in exc.value.remedy
    with pytest.raises(Refusal, match="does not name a question an agent decided") as exc:  # a line naming the question but not its decision does not count
        eng.session_close(key, actor=ACTOR, rows="x", summary=[f"{q1.id} decided by the agent as {d1}", f"{q2.id} was decided"], receipts=receipts())
    assert q2.id in exc.value.remedy and q1.id not in exc.value.remedy
    assert (eng.root / "ledger.md").read_bytes() == before
    eng.session_close(key, actor=ACTOR, rows="x", summary=[f"{q1.id}  decided by the agent as {d1}; {q2.id} as {d2}", "more"], receipts=receipts())  # one line may name several pairs
    assert eng.read_ledger().get(key).receipt("decided") == f"{q1.id}, {q2.id}"


def _call(eng, key, title):
    return eng.record_new("decision", title, "The agent chose this.", {"actor": ACTOR}, **kw(key)).id


def _accept(eng, key, ids, actor="claude-code/fable", **flags):
    return eng.decision_accept(ids, session=key, actor=actor, **({"gap": True} if not flags else flags))


def test_the_silent_count_must_equal_the_number_not_end_in_it(eng):
    """CE-237 (DEC-391): `11 accepted silently` does not count one silent accept."""
    key = started(eng)
    a = _call(eng, key, "A")
    _accept(eng, key, [a])
    for bad in ("11 accepted silently", "2 accepted silently"):
        with pytest.raises(Refusal, match="does not count the 1 agent call accepted silently"):
            eng.session_close(key, actor=ACTOR, rows="x", summary=[bad], receipts=receipts())
    eng.session_close(key, actor=ACTOR, rows="x", summary=["1 accepted silently by the arbiter"], receipts=receipts())


def test_the_close_counts_what_a_reviewer_accepted_silently_and_names_the_flagged_ones(eng):
    """CE-237 (DEC-391): the `accepted:` receipt counts a non-owner's acceptances this session, flagged (an id in a
    summary line) or silent; the owner's own accepts do not count."""
    key = started(eng)
    a, b, c, mine = (_call(eng, key, t) for t in ("A", "B", "C", "Mine"))
    _accept(eng, key, [a, b, c])  # the arbiter, three calls
    eng.decision_accept([mine], session=key, actor="human:owner")  # the owner's own accept: not counted
    with pytest.raises(Refusal, match=r"does not count the 2 agent calls accepted silently this session \(") as exc:
        eng.session_close(key, actor=ACTOR, rows="x", summary=[f"{a} is a new surface, flagged"], receipts=receipts())
    assert f"`2 accepted silently by the arbiter ({b}..{c.split('-')[1]})`" in exc.value.remedy
    eng.session_close(key, actor=ACTOR, rows="x", summary=[f"{a} is a new surface, flagged", f"2 accepted silently by the arbiter ({b}, {c})"], receipts=receipts())
    assert eng.read_ledger().get(key).receipt("accepted") == "3 by claude-code/fable; 1 flagged in the summary, 2 silent"


def test_a_covered_by_accept_is_not_silent_but_a_gap_accept_still_is(eng):
    """CE-284: an accept `--covered-by` an owner record needs no silent line and is not in the `accepted:` receipt; `--gap` does."""
    key = started(eng)
    owner = _owner(eng, key).id
    a, b = _call(eng, key, "Covered"), _call(eng, key, "Gap")
    _accept(eng, key, [a], covered_by=owner)
    eng.session_close(key, actor=ACTOR, rows="x", summary=["nothing silent"], receipts=receipts())
    assert eng.read_ledger().get(key).receipt("accepted") is None
    key2 = started(eng)
    _accept(eng, key2, [b])  # gap
    with pytest.raises(Refusal, match="does not count the 1 agent call accepted silently"):
        eng.session_close(key2, actor=ACTOR, rows="x", summary=["nothing silent"], receipts=receipts())


def test_the_close_needs_no_count_when_every_accept_is_flagged_or_there_is_none(eng):
    key = started(eng)
    a = _call(eng, key, "A")
    _accept(eng, key, [a])
    eng.session_close(key, actor=ACTOR, rows="x", summary=[f"{a} accepted and flagged: it adds a name"], receipts=receipts())
    assert eng.read_ledger().get(key).receipt("accepted") == "1 by claude-code/fable; 1 flagged in the summary, 0 silent"
    key2 = started(eng)
    eng.session_close(key2, actor=ACTOR, rows="x", summary=["nothing accepted"], receipts=receipts())
    assert eng.read_ledger().get(key2).receipt("accepted") is None


def test_the_silent_count_line_does_not_flag_the_ids_it_names_and_only_this_sessions_accepts_count(eng):
    key = started(eng)
    old = _call(eng, key, "Old")
    _accept(eng, key, [old])
    eng.session_close(key, actor=ACTOR, rows="x", summary=["1 accepted silently by the arbiter"], receipts=receipts())  # last session's accept
    key2 = started(eng)
    a = _call(eng, key2, "A")
    _accept(eng, key2, [a])
    with pytest.raises(Refusal, match="does not count the 1 agent call accepted silently"):  # last session's phrase and accept do not count here
        eng.session_close(key2, actor=ACTOR, rows="x", summary=["done"], receipts=receipts())
    eng.session_close(key2, actor=ACTOR, rows="x", summary=[f"1 accepted silently by the arbiter ({a})"], receipts=receipts())
    assert eng.read_ledger().get(key2).receipt("accepted") == "1 by claude-code/fable; 0 flagged in the summary, 1 silent"


@pytest.mark.criterion("AC-206")
def test_ask_answer_overturns_an_agent_decision_and_task_reopen_refuses_it(eng):
    key = started(eng)
    owner = _owner(eng, key)
    q = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    _decide(eng, key, q.id, [owner.id])
    agent_dec = _decided(eng, q.id)
    with pytest.raises(Refusal, match=f"was decided by the agent as {agent_dec}, and a decided question never reopens") as exc:
        eng.reopen(q.id, "again", **kw(key))
    assert f"ask answer {q.id}" in exc.value.remedy and f"decision accept {agent_dec}" in exc.value.remedy
    with pytest.raises(Refusal, match="cannot overturn one"):
        eng.ask_answer(q.id, "no, red", grant=True, **kw(key))
    with pytest.raises(Refusal, match="no decision title"):
        eng.ask_answer(q.id, "no, red", **kw(key))
    out = eng.ask_answer(q.id, "no, red", title="Red", **kw(key))
    new = out.split(" as ")[1].split(",")[0]
    assert out == f"{q.id}: overturned by the owner as {new}, which supersedes {agent_dec}; still closed"
    qq = eng.store.get(q.id)
    assert qq.doc.get("state") == "closed" and qq.doc.get("answered")["decision"] == new and _decided(eng, q.id) == agent_dec
    old, nd = eng.store.get(agent_dec).doc, eng.store.get(new).doc
    assert old.get("decision_status") == "SUPERSEDED" and old.get("superseded_by") == eng.store.get(new).path.name and nd.get("supersedes") == [agent_dec]
    assert nd.get("actor") == "owner" and nd.get("answers") == q.id
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []
    with pytest.raises(Refusal, match="is already closed"):  # answered and decided: no second answer
        eng.ask_answer(q.id, "no, green", title="Green", **kw(key))


@pytest.mark.criterion("AC-206")
def test_lint_fails_an_agent_decided_question_that_is_open_or_names_an_owner_decision(eng):
    key = started(eng)
    owner = _owner(eng, key)
    q = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    _decide(eng, key, q.id, [owner.id])
    agent_dec = _decided(eng, q.id)
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []
    with pytest.raises(Refusal, match="`agent_decided` is changed by an operation"):
        eng.set(q.id, {"agent_decided": "x"}, **kw(key))
    eng.store.set(q.id, {"state": "open", "closed": None}, unset=("status",), **kw(key))  # a hand reopen
    found = [f for f in eng.lint() if f.guard == "G-W4"]
    assert len(found) == 1 and f"{q.id} is open but carries `agent_decided:` ({agent_dec})" in found[0].message, found
    eng.store.set(q.id, {"state": "closed", "closed": key, "status": "deprecated", "agent_decided": {"on": TODAY, "session": key, "decision": owner.id}}, **kw(key))
    found = [f for f in eng.lint() if f.guard == "G-W4"]
    assert any("an agent's decision is never the owner's" in f.message for f in found) and any("`refs` do not name the question" in f.message for f in found), found
    eng.store.set(q.id, {"agent_decided": {"on": TODAY, "session": key}}, **kw(key))
    assert any("names no decision" in f.message for f in eng.lint() if f.guard == "G-W4")


@pytest.mark.criterion("AC-206")
def test_the_cli_decides_through_ask_decide_with_from_and_opinion_files(eng, capsys, tmp_path):
    key = started(eng)
    owner = _owner(eng, key)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    why, opinion = tmp_path / "why.md", tmp_path / "opinion.md"
    why.write_text("Blue follows.\r\n", encoding="utf-8", newline="")
    opinion.write_text("Agreed.\n", encoding="utf-8")
    q = eng.ask_new("Which colour?", body=ASK_BODY, **kw(key))
    argv = [*base, "ask", "decide", q.id, "--file", str(why), "--title", "Blue", "--opinion-file", str(opinion), "--opinion-by", "claude-code/fable"]
    assert main([*argv, "--from", f"{owner.id}, DEC-99"]) == 2
    assert "DEC-99 names no record or charter goal" in capsys.readouterr().err  # `--from` is a list: the second source is read
    assert main([*argv, "--from", owner.id]) == 0, capsys.readouterr().err
    assert capsys.readouterr().out.startswith(f"{q.id}: decided by the agent as ")
    dec = eng.store.get(_decided(eng, q.id))
    assert "Blue follows." in dec.doc.body and "\r" not in dec.doc.body and "Agreed." in dec.doc.body
    q2 = eng.ask_new("Which size?", body=ASK_BODY, **kw(key))
    assert main([*base, "ask", "decide", q2.id, "--title", "T", "--from", owner.id, "--opinion", "o", "--opinion-by", "x"]) == 2  # neither the why nor --file
    assert "neither as an argument nor with --file" in capsys.readouterr().err


def test_the_close_quotes_every_owner_spoken_amendment_made_this_session(eng):
    """CE-278 (DEC-420): `record amend --speaker` is the caller's word that the words are the owner's, so the digest
    quotes each one (whitespace collapsed), a `spoken:` receipt names the records, and a summary without the quote is refused."""
    key = started(eng)
    d1 = eng.record_new("decision", "One", "Words.\n", {"actor": "owner"}, **kw(key)).id
    d2 = eng.record_new("decision", "Two", "Words.\n", {"actor": "owner"}, **kw(key)).id
    eng.amend(d1, "yes,\ndo it", speaker="owner", **kw(key))
    eng.store.amend(d2, "an agent's note", **kw(key))  # not spoken: not listed (an old agent amendment: Engine.amend refuses it now, CE-286)
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match="does not quote the owner's words of an amendment recorded `--speaker`") as exc:
        eng.session_close(key, actor=ACTOR, rows="x", summary=["did it"], receipts=receipts())
    assert f'`{d1} owner\'s words (by owner): "yes, do it"`' in exc.value.remedy and d2 not in exc.value.remedy
    assert (eng.root / "ledger.md").read_bytes() == before
    eng.session_close(key, actor=ACTOR, rows="x", summary=[f'{d1}: the owner said "yes,  do   it"'], receipts=receipts())
    assert eng.read_ledger().get(key).receipt("spoken") == f"1: {d1}"


# -- labels on board items (CE-311) -----------------------------------------------------


@pytest.mark.criterion("AC-303")
def test_task_new_stores_labels_cleaned_and_the_board_shows_them(eng, capsys):
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key]
    first = task(eng, key, "A blocker")
    assert main([*base, "task", "new", "The title", "--pri", "NEXT", "--label", " Bug ", "--label", "bug", "--label", "epic", "--deps", first.id]) == 0, capsys.readouterr().err
    rec = eng.store.get("CE-2")
    assert rec.doc.get("labels") == ["bug", "epic"]  # stripped, lowercased, once each
    line = next(x for x in eng.list() if "CE-2" in x)
    assert line.endswith("The title  [bug, epic]  [deps: CE-1]")
    assert line in eng.orient(key)
    assert "\nlabels: bug, epic\n" in eng.show(rec.id)
    assert [x for x in eng.list(label="BUG")] == [line]
    eng.set(first.id, {"labels": "Bug"}, **kw(key))  # written by hand in another case
    assert len(eng.list(label="bug")) == 2


@pytest.mark.criterion("AC-303")
@pytest.mark.parametrize("bad", ["a,b", "", "-x", "two words"])
def test_task_new_refuses_a_malformed_label_and_writes_nothing(eng, bad):
    key = started(eng)
    before = (eng.root / "ops.jsonl").read_bytes()
    with pytest.raises(Refusal, match="is not a label"):
        task(eng, key, labels=["bug", bad])
    assert not list(eng.store.heads("task")) and (eng.root / "ops.jsonl").read_bytes() == before


@pytest.mark.criterion("AC-303")
def test_an_epic_label_given_at_task_new_lets_a_blocked_item_into_next(eng):
    key = started(eng)
    parked = task(eng, key, "Parked")
    with pytest.raises(Refusal, match="waits on"):
        task(eng, key, "Waits", pri="NEXT", deps=[parked.id])
    assert task(eng, key, "Does the others", pri="NEXT", deps=[parked.id], labels=["Epic"]).doc.get("labels") == ["epic"]


# -- owner questions apart from the work (CE-243) ---------------------------------------


def ask(eng, key, title, pri="NEXT"):
    return eng.ask_new(title, body=ASK_BODY, pri=pri, **kw(key))


@pytest.mark.criterion("AC-304")
def test_next_counts_owner_questions_apart_from_other_items(eng):
    key = started(eng)
    for n in range(5):
        task(eng, key, title=f"Work {n}", pri="NEXT")
        ask(eng, key, f"Question {n}?")
    with pytest.raises(Refusal, match=r"NEXT already holds 5 of 5 \(") as work:
        task(eng, key, title="One too many", pri="NEXT")
    assert "owner question" not in work.value.message and "ASK-" not in work.value.message
    with pytest.raises(Refusal, match="NEXT already holds 5 of 5 owner questions") as asked:
        ask(eng, key, "One too many?")
    assert "raised only when it is overdue" in asked.value.remedy and "CE-" not in asked.value.message
    assert not [f for f in eng.lint() if f.guard == "G-W5" and f.message.startswith("NEXT")]


@pytest.mark.criterion("AC-304")
def test_promote_into_next_counts_the_promoted_items_own_kind(eng):
    key = started(eng)
    for n in range(5):
        task(eng, key, title=f"Work {n}", pri="NEXT")
    q = ask(eng, key, "Later?", pri="LATER")
    t = task(eng, key, title="Sixth")
    eng.promote(q.id, "NEXT", **kw(key))
    with pytest.raises(Refusal, match="NEXT already holds 5 of 5"):
        eng.promote(t.id, "NEXT", **kw(key))


@pytest.mark.criterion("AC-304")
def test_a_question_at_now_still_fills_now(eng):
    key = started(eng)
    ask(eng, key, "Now?", pri="NOW")
    with pytest.raises(Refusal, match="NOW already holds 1 of 1"):
        task(eng, key, pri="NOW")


@pytest.mark.criterion("AC-304")
def test_lint_g_w5_counts_next_questions_apart(eng):
    key = started(eng)
    for n in range(5):
        task(eng, key, title=f"Work {n}", pri="NEXT")
        ask(eng, key, f"Question {n}?")
    red = lambda: [f.message for f in eng.lint() if f.guard == "G-W5" and f.message.startswith("NEXT")]
    assert not red()
    sixth = ask(eng, key, "Sixth?", pri="LATER")
    path = eng.store.get(sixth.id).path
    path.write_text(path.read_text(encoding="utf-8").replace("pri: LATER", "pri: NEXT"), encoding="utf-8")
    (said,) = red()
    assert said.startswith("NEXT holds 6 owner questions (") and "CE-" not in said


@pytest.mark.criterion("AC-304")
def test_orient_shows_every_open_question_exactly_once(eng):
    key = started(eng)
    task(eng, key, title="The work", pri="NEXT")
    near = ask(eng, key, "Near?")
    stale = ask(eng, key, "Stale?", pri="LATER")
    fresh = ask(eng, key, "Fresh?", pri="SOMEDAY")
    eng.ask_raised([fresh.id], **kw(key))
    out = eng.orient(key)
    for q in (near, stale, fresh):
        assert len(re.findall(rf"{q.id}\b", out)) == 1, (q.id, out)
    assert f"(open, not due: do not raise now: {fresh.id} SOMEDAY)" in out
    assert "The work" in out
    assert any(near.id in x for x in eng.list()) and any(fresh.id in x for x in eng.list())  # the board keeps both


# -- clearer refusals (CE-358) ----------------------------------------------------------


@pytest.mark.criterion("AC-306")
def test_close_names_every_missing_piece_at_once_and_writes_nothing(eng):
    key = started(eng)
    granted = ask(eng, key, "May I?")
    eng.ask_answer(granted.id, "yes, this once", grant=True, **kw(key))
    asked = ask(eng, key, "Which?")
    before = (eng.root / "ledger.md").read_bytes()
    with pytest.raises(Refusal) as r:
        eng.session_close(key, actor=ACTOR, summary=[], receipts={"guards": "looks fine"})
    said = r.value.message
    assert said.startswith("4 things are missing or wrong: (1) "), said
    for piece in ("0 lines", "guards", f"does not name {asked.id}", "one-off grant"):
        assert piece in said, (piece, said)
    assert "(4) " in r.value.remedy
    assert (eng.root / "ledger.md").read_bytes() == before


@pytest.mark.criterion("AC-306")
def test_close_says_a_shared_remedy_once(eng):
    key = started(eng)
    lost = {"pushed": f"{'0' * 40}: x", "ci": f"{'0' * 40}: green, run 1"}  # neither names a commit here
    with pytest.raises(Refusal) as r:
        eng.session_close(key, actor=ACTOR, summary=["did it"], receipts=lost)
    assert "(2) the `pushed` receipt names" in r.value.message and "(3) the `ci` receipt names" in r.value.message, r.value.message
    assert r.value.remedy.count("check the hash with") == 1 and "(2) (3) check the hash" in r.value.remedy, r.value.remedy


@pytest.mark.criterion("AC-306")
def test_close_says_one_missing_piece_alone_and_names_a_question_once(eng):
    key = started(eng)
    with pytest.raises(Refusal) as one:
        eng.session_close(key, actor=ACTOR, summary=["did it"], receipts={})
    assert one.value.message == "the close has no `guards` receipt"
    q = ask(eng, key, "Which?")  # at NEXT and never asked, so overdue too
    with pytest.raises(Refusal) as r:
        eng.session_close(key, actor=ACTOR, rows="x", summary=["did it"], receipts=receipts())
    assert r.value.message == f"the `asked` receipt does not name {q.id}, which sit at NOW or NEXT"


def test_a_words_write_under_the_older_of_two_sessions_is_noted(eng):
    older = started(eng)
    q = ask(eng, older, "Which?")
    other = eng.session_start(actor="claude-code/another")
    say = lambda key, actor=ACTOR: ops.OPS["ask_comment"].call(eng, ops.Caller(key, actor), id=q.id, words="hm")[1]
    assert "NOTE" not in say(older)  # the newer stub is another actor's
    newer = eng.session_start(actor=ACTOR)
    assert f"; NOTE: recorded under {older}, but you also have a newer open session, {newer}: " in say(older)
    assert "NOTE" not in say(newer)
    assert "NOTE" not in ops.OPS["task_comment"].call(eng, ops.Caller(older, ACTOR), id=q.id, text="mine")[1]
    assert other < newer
    owner = ops.OPS["record_new"].call(eng, ops.Caller(older, ACTOR), kind="decision", title="Said", body="words", fields={"actor": "owner"})[1]
    agent = ops.OPS["record_new"].call(eng, ops.Caller(older, ACTOR), kind="decision", title="Mine", body="call", fields={"actor": "agent (x)", "decision_status": "PROVISIONAL"})[1]
    assert "NOTE" in owner and "NOTE" not in agent


# -- a record may not cite a scratch file (CE-370) --------------------------------------

SCRATCH = "see `.scratch/run/notes.md`"


def _files(eng):
    return {p.relative_to(eng.root).as_posix(): p.read_bytes() for p in sorted(eng.root.rglob("*")) if p.is_file() and ".git" not in p.parts and ".context" not in p.parts}


def _board_item(eng, key):
    return task(eng, key).id


SCRATCH_WRITES = {
    "task new title": lambda e, k, i: task(e, k, title=SCRATCH),
    "task new brief": lambda e, k, i: task(e, k, brief=SCRATCH),
    "task new body": lambda e, k, i: task(e, k, body=SCRATCH),
    "task set title": lambda e, k, i: e.set(i, {"title": SCRATCH}, **kw(k)),
    "task set brief": lambda e, k, i: e.set(i, {"brief": SCRATCH}, **kw(k)),
    "task reopen": lambda e, k, i: (e.close(i, "done", **kw(k)), e.reopen(i, SCRATCH, **kw(k))),
    "comment": lambda e, k, i: e.comment(i, SCRATCH, **kw(k)),
    "section": lambda e, k, i: e.section(i, "Traps", SCRATCH, **kw(k)),
    "close message": lambda e, k, i: e.close(i, SCRATCH, **kw(k)),
    "close verdict": lambda e, k, i: e.close(i, "done", verdict=f"PASS: {SCRATCH}", **kw(k)),
    "close residual": lambda e, k, i: e.close(i, "done", residuals=[f"r | rung: collective | why: {SCRATCH} | control: c | affects: a"], **kw(k)),
    "record new title": lambda e, k, i: e.record_new("decision", SCRATCH, "why", {"actor": "agent (x)"}, **kw(k)),
    "record new --set": lambda e, k, i: e.record_new("decision", "A call", "why", {"actor": "agent (x)", "reopen_if": SCRATCH}, **kw(k)),
    "record new body": lambda e, k, i: e.record_new("decision", "A call", SCRATCH, {"actor": "agent (x)"}, **kw(k)),
    "amend": lambda e, k, i: e.amend(e.record_new("decision", "A call", "why", {"actor": "agent (x)"}, **kw(k)).id, SCRATCH, **kw(k)),
    "ask decide": lambda e, k, i: _decide(e, k, ask(e, k, "Which?").id, [_owner(e, k).id], why=SCRATCH),
    "baton step": lambda e, k, i: e.baton_add(SCRATCH, "no time", **kw(k)),
    "baton why": lambda e, k, i: e.baton_add("a step", SCRATCH, **kw(k)),
    "pause evidence": lambda e, k, i: e.pause_open("half", "finish", evidence=SCRATCH, **kw(k)),
    "close rows": lambda e, k, i: e.session_close(k, actor=ACTOR, rows=SCRATCH, summary=["y"], receipts=receipts()),
    "close summary": lambda e, k, i: e.session_close(k, actor=ACTOR, rows="x", summary=[SCRATCH], receipts=receipts()),
    "close owed": lambda e, k, i: e.session_close(k, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(), owed=[SCRATCH]),
}


@pytest.mark.criterion("AC-307")
@pytest.mark.parametrize("name", SCRATCH_WRITES)
def test_a_write_citing_a_scratch_file_is_refused_and_writes_nothing(eng, monkeypatch, name):
    key = started(eng)
    item = _board_item(eng, key)
    setup: dict = {}
    real = eng._no_scratch

    def watched(texts):  # the files as they stand when the refusing call is made: only its write is judged
        setup["files"] = _files(eng)
        real(texts)

    monkeypatch.setattr(eng, "_no_scratch", watched)
    with pytest.raises(Refusal, match=r"cites a scratch file, \.scratch/run/notes\.md") as r:
        SCRATCH_WRITES[name](eng, key, item)
    assert "tracked evidence doc" in r.value.remedy
    assert _files(eng) == setup["files"]


@pytest.mark.criterion("AC-307")
def test_a_repo_directory_called_scratchpad_may_be_cited_once_git_tracks_it(eng):
    """CE-370: every clone holds a tracked file, whatever its directory is called."""
    key = started(eng)
    rid = _board_item(eng, key)
    said = "see `tools/scratchpad/util.py:3` and tools/scratchpad/new.py"
    _git(eng.root, "init", "-q")
    (eng.root / "tools" / "scratchpad").mkdir(parents=True)
    (eng.root / "tools" / "scratchpad" / "util.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(Refusal, match=r"cites a scratch file, tools/scratchpad/util\.py \(and 1 more\)"):
        eng.comment(rid, said, **kw(key))
    _git(eng.root, "add", "--", "tools/scratchpad/util.py")
    eng.comment(rid, said, **kw(key))
    for local in ("/tmp/scratchpad/util.py", f"{eng.root.as_posix()}/tools/scratchpad/util.py"):  # opens on this machine only
        with pytest.raises(Refusal, match=re.escape(f"cites a scratch file, {local}")):
            eng.comment(rid, f"see {local}", **kw(key))


@pytest.mark.criterion("AC-307")
def test_a_pause_may_name_a_scratch_file(eng):
    """CE-376: a pause describes this machine's own tree, where the file is."""
    for args in (["init", "-q"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["add", "-A"], ["commit", "-qm", "init"]):
        _git(eng.root, *args)
    key = started(eng)
    out = eng.pause_open(SCRATCH, SCRATCH, **kw(key))
    assert [r.doc.get("resume_step") for r in eng.store.records("pause")] == [SCRATCH], out


@pytest.mark.criterion("AC-307")
def test_owner_words_and_mechanical_writes_keep_a_scratch_path(eng):
    key = started(eng)
    q = ask(eng, key, "Which?")
    eng.ask_comment(q.id, SCRATCH, **kw(key))
    eng.ask_answer(q.id, SCRATCH, title="This", **kw(key))
    owner = eng.record_new("decision", "Owner", SCRATCH, {"actor": "owner"}, **kw(key))
    agent = eng.record_new("decision", "Agent", "why", {"actor": "agent (x)"}, **kw(key))
    eng.amend(agent.id, SCRATCH, speaker="owner", **kw(key))
    assert SCRATCH in eng.store.get(owner.id).doc.body and SCRATCH in eng.store.get(agent.id).doc.body
    eng.comment(q.id, SCRATCH, mechanical=True, **kw(key))


@pytest.mark.criterion("AC-307")
def test_a_section_may_keep_a_scratch_path_it_held_and_a_read_receipt_may_name_one(eng):
    key = started(eng)
    rid = _board_item(eng, key)
    path = eng.store.get(rid).path
    path.write_text(path.read_text(encoding="utf-8").replace("- none yet", "- .scratch/old/a.md", 1), encoding="utf-8")
    eng.section(rid, "Traps", "- .scratch/old/a.md\n- another", **kw(key))
    with pytest.raises(Refusal, match="scratch"):
        eng.section(rid, "Traps", "- .scratch/old/a.md\n- .scratch/new/b.md", **kw(key))
    eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(read=SCRATCH))


@pytest.mark.criterion("AC-307")
def test_an_old_baton_citing_a_scratch_file_still_expires_into_a_task(eng):
    k1 = started(eng)
    eng.store.new("baton", {"title": SCRATCH, "session": k1, "state": "open", "created": TODAY.isoformat(), "why": ""}, SCRATCH + "\n", session=k1, actor=ACTOR)
    for _ in range(3):
        k = started(eng)
        eng.session_close(k, actor=ACTOR, rows="x", summary=["y"], receipts=receipts())
    assert eng.expire_batons(session=started(eng)) == "expired 1: BTN-1->CE-1"


# -- the close's data on its op line (CE-392) ---------------------------------------------


@pytest.fixture
def claude(tmp_path_factory, monkeypatch):
    """An invented Claude Code home holding one transcript, `one`, with a line from before the session."""
    home = tmp_path_factory.mktemp("claude-home")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "one")
    T.write(home / "projects" / "p" / "one.jsonl", T.say(now(-600)))
    return home / "projects" / "p"


def now(offset: float = 0) -> float:
    return time.time() - T.START + offset


def spent(folder, sid, mid) -> None:
    """One call, made now, appended to Claude session ``sid``'s transcript."""
    with open(folder / f"{sid}.jsonl", "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(T.reply(now(), mid), separators=(",", ":")) + "\n")


def oplines(eng, op) -> list[dict]:
    return [d for d in map(json.loads, (eng.root / "ops.jsonl").read_text(encoding="utf-8").splitlines()) if d["op"] == op]


def close(eng, key, **extra):
    return eng.session_close(key, actor=ACTOR, rows="`CE-1` (closed); `CE-2` (new)", summary=["did it"], receipts=receipts(), **extra)


@pytest.mark.criterion("AC-329")
def test_a_close_writes_its_data_on_its_op_line_with_nothing_more_from_the_agent(eng, claude):
    earlier = started(eng)
    old = task(eng, earlier, "Old").id
    other = task(eng, earlier, "Untouched since").id
    close_it = {"rows": f"{old}, {other} (new)", "summary": ["filed"], "receipts": receipts()}
    eng.session_close(earlier, actor=ACTOR, **close_it)
    key = started(eng)
    eng.comment(old, "a note", **kw(key))
    made = task(eng, key, "Made and done").id
    eng.close(made, "done", **kw(key))
    left = task(eng, key, "Made and left").id
    spent(claude, "one", "m1")
    eng.session_close(key, actor=ACTOR, rows=f"{made} (closed); {left} (new); {old} (open)", summary=["did it"], receipts=receipts())
    line = oplines(eng, "session.close")[-1]
    data = line["close"]
    assert line["fields"] == ["kind"]
    assert list(data) == ["v", "engine", "engine_commit", "claude", "start", "end", "tasks", "gate", "ci", "banner", "stats"]
    assert data["v"] == 2 and data["engine"] == __version__ and data["claude"] == "2.1.358"
    assert data["tasks"] == {"new": [made, left], "closed": [made], "changed": [old]}
    assert data["gate"] is None and data["ci"] == [] and data["banner"] == "kept 2026-10-07b"
    assert data["stats"]["main"][T.OPUS]["calls"] == 1 and data["stats"]["partial"] is False
    assert L.close_data((eng.root / "ops.jsonl").read_text(encoding="utf-8"))[key] == data
    assert str(claude) not in json.dumps(line) and "one" not in json.dumps(data["stats"])


@pytest.mark.criterion("AC-329")
def test_a_pause_line_carries_the_same_data_and_is_no_close(eng, claude):
    key = started(eng)
    spent(claude, "one", "m1")
    _pause_record(eng, key)
    eng.session_pause(key, actor=ACTOR, rows="CE-1", deferred="the gate")
    data = oplines(eng, "session.pause")[-1]["close"]
    assert data["v"] == 2 and data["stats"]["main"][T.OPUS]["calls"] == 1
    assert key not in L.close_data((eng.root / "ops.jsonl").read_text(encoding="utf-8"))


@pytest.mark.criterion("AC-333")
def test_close_data_reads_a_later_version_and_skips_what_is_no_close():
    lines = [{"op": "session.close", "session": "a", "close": {"v": 3, "new": 1}}, {"op": "session.close", "session": "b"},
             {"op": "session.pause", "session": "c", "close": {"v": 2}, "note": "session.close"}]
    text = "\n".join(map(json.dumps, lines)) + '\n{"op": "session.close", torn\n'
    assert L.close_data(text) == {"a": {"v": 3, "new": 1}} and L.KNOWN == 2


@pytest.mark.criterion("AC-330")
def test_a_window_across_a_clear_counts_both_claude_sessions(eng, claude, monkeypatch, capsys):
    """Any command run with the session's key remembers the Claude session it ran in."""
    T.write(claude / "two.jsonl", T.say(now()))
    T.write(claude / "three.jsonl", T.say(now()))
    key = started(eng)
    spent(claude, "one", "m1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "two")
    assert main(["--root", str(eng.root), "--session", key, "orient"]) == 0, capsys.readouterr().err
    spent(claude, "two", "m2")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "three")
    spent(claude, "three", "m3")
    close(eng, key)
    stats = oplines(eng, "session.close")[-1]["close"]["stats"]
    assert stats["main"][T.OPUS]["calls"] == 3 and stats["transcripts"] == 3


@pytest.mark.criterion("AC-334")
def test_the_setting_turns_the_counts_off_and_nothing_else(eng, claude):
    cfg = {**CONFIG, "working": {**CONFIG["working"], "session_stats": False}}
    (eng.root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    eng = Engine(eng.root, today=lambda: TODAY)
    key = started(eng)
    spent(claude, "one", "m1")
    close(eng, key)
    data = oplines(eng, "session.close")[-1]["close"]
    assert data["stats"] == {"unmeasured": "off"} and data["claude"] is None and data["tasks"]["new"] == []
    assert not (eng.root / ".context" / "sessions").exists()


@pytest.mark.criterion("AC-331")
def test_a_machine_with_no_transcript_closes_as_not_measured(eng):
    key = started(eng)
    close(eng, key)
    assert oplines(eng, "session.close")[-1]["close"]["stats"] == {"unmeasured": "no-session-id"}


@pytest.mark.criterion("AC-331")
def test_a_close_whose_agents_transcripts_are_gone_says_not_measured_never_no_agents(eng, claude):
    key = started(eng)
    T.write(claude / "one.jsonl", T.say(now() - 3600), T.reply(now(), "m1", content=[T.tool("t1", "Workflow")]), T.launched(now(), "t1", runId="wf_1"))
    close(eng, key)
    stats = oplines(eng, "session.close")[-1]["close"]["stats"]
    assert stats["main"][T.OPUS]["calls"] == 1 and stats["agents"] is None and stats["fan_out"] is None and stats["partial"] is True
    said = eng.read_ledger().get(key).field("used")
    assert "agents not measured" in said and "no agents" not in said


@pytest.mark.criterion("AC-331")
def test_the_counts_are_read_before_the_closes_first_write_and_a_refused_close_writes_nothing(eng, claude, monkeypatch):
    key = started(eng)
    spent(claude, "one", "m1")
    paths = [eng.root / "ops.jsonl", eng.root / "ledger.md"]
    before = [p.read_bytes() for p in paths]
    with pytest.raises(Refusal):
        eng.session_close(key, actor=ACTOR, rows="x", summary=[], receipts=receipts(), housekeeping=True)
    assert [p.read_bytes() for p in paths] == before
    seen, real = [], U.session
    monkeypatch.setattr(U, "session", lambda *a: (seen.append([p.read_bytes() for p in paths]), real(*a))[1])
    monkeypatch.setattr(Engine, "hk_run", lambda self, phase, **kw: self.store.log("touch", "CE-1", paths[1], key, ACTOR, []) or "nothing")
    monkeypatch.setattr(L, "head_sha", lambda root: "0" * 40)
    eng.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(), housekeeping=True)
    assert seen == [before]


# -- the shorter entry: what the engine writes, and who still reads it (CE-392) ------------


@pytest.mark.criterion("AC-329")
def test_rows_left_out_are_written_from_the_op_lines_and_the_tasks_asked_for(eng):
    """`(closed)` is said only of an item this session closed: housekeeping reads it as evidence."""
    earlier = started(eng)
    kept, asked, shut = (task(eng, earlier, t).id for t in ("Kept", "Asked for", "Shut before"))
    eng.close(shut, "done", **kw(earlier))
    eng.session_close(earlier, actor=ACTOR, rows="none", summary=["filed"], receipts=receipts())
    key = started(eng)
    eng.session_tasks([asked], **kw(key))
    eng.comment(kept, "a note", **kw(key))
    eng.comment(shut, "a late note", **kw(key))
    made = task(eng, key, "Made and done").id
    eng.close(made, "done", **kw(key))
    left = task(eng, key, "Made and left").id
    eng.session_close(key, actor=ACTOR, summary=["did it"], receipts=receipts())
    rows = eng.read_ledger().get(key).field("rows")
    assert rows == f"{made} (closed); {left} (new); {asked} (open); {kept} (open); {shut} (changed)", rows
    assert guards(eng, "G-W6") == [], "every task asked for is in the rows"
    idle = started(eng)
    eng.session_close(idle, actor=ACTOR, summary=["nothing"], receipts=receipts())
    assert eng.read_ledger().get(idle).field("rows") == "none" and guards(eng, "G-W6") == []


@pytest.mark.criterion("AC-329")
def test_rows_the_engine_writes_say_what_the_closes_own_housekeeping_closed(eng, monkeypatch):
    earlier = started(eng)
    rid = task(eng, earlier).id
    eng.session_close(earlier, actor=ACTOR, rows="none", summary=["filed"], receipts=receipts())
    key = started(eng)
    eng.session_tasks([rid], **kw(key))
    monkeypatch.setattr(Engine, "hk_run", lambda self, phase, session, actor: self.close(rid, "evidence", session=session, actor=actor))
    monkeypatch.setattr(L, "head_sha", lambda root: "0" * 40)
    eng.session_close(key, actor=ACTOR, summary=["did it"], receipts=receipts(), housekeeping=True)
    assert eng.read_ledger().get(key).field("rows") == f"{rid} (closed)"
    assert eng._closes_data()[key]["tasks"]["closed"] == [rid]


@pytest.mark.criterion("AC-333")
def test_a_summary_line_that_opens_with_banner_is_not_the_closes_banner_receipt(eng):
    key = started(eng)
    eng.session_close(key, actor=ACTOR, summary=["banner: left alone"], receipts=receipts())
    assert L.banner_said(eng.read_ledger().get(key), eng._closes_data()) == ["kept", "2026-10-07b"]
    assert guards(eng, "G-W1") == []


@pytest.mark.criterion("AC-333")
def test_a_close_of_a_later_format_is_read_for_what_is_known_and_orient_says_so(eng):
    key = started(eng)
    eng.session_close(key, actor=ACTOR, summary=["did it"], receipts=receipts())
    assert "is format v" not in eng.orient()
    log = eng.root / "ops.jsonl"
    log.write_text(log.read_text(encoding="utf-8").replace('"close": {"v": 2,', '"close": {"v": 3, "later": [1],'), encoding="utf-8")
    assert eng._closes_data()[key]["v"] == 3, "the premise"
    assert guards(eng, "G-W1") == [], "`banner` is still read"
    assert eng.orient().count(f"- the close of {key} is format v3; this engine reads v2") == 1
    assert started(eng) > key, "nothing refuses"


@pytest.mark.criterion("AC-329")
def test_the_entry_says_what_was_used_and_is_shorter_than_the_old_one(eng, claude):
    key = started(eng)
    made = task(eng, key, "Made").id
    eng.close(made, "done", **kw(key))
    spent(claude, "one", "m1")
    eng.session_close(key, actor=ACTOR, summary=["did it"], receipts=receipts(read="orient, the board, docs/plan.md and the two files the task names"), owed=["a push"])
    entry = eng.read_ledger().get(key)
    assert entry.field("used") == "main 15 tokens in 1 call; no agents; context 10 to 10"
    old = entry.text.replace(f"- **used:** {entry.field('used')}\n", "").replace(
        "- **summary**", "  - read: orient, the board, docs/plan.md and the two files the task names\n  - banner: kept 2026-10-07b\n- **summary**")
    assert "read:" not in entry.text and "banner:" not in entry.text and len(entry.text) < len(old), entry.text


@pytest.mark.criterion("AC-329")
def test_a_usual_close_from_the_command_line_needs_only_its_summary_and_gate(eng, capsys):
    key = started(eng)
    base = ["--root", str(eng.root), "--actor", ACTOR, "--session", key, "session", "close", "--summary", "y", "--no-housekeeping"]
    assert main(base) == 2 and "no `guards` receipt" in capsys.readouterr().err, "no [gate] require here: the engine has no gate to read"
    assert main([*base, "--guards", "gate 3 passed", "--read", "an old runbook's flag"]) == 0, capsys.readouterr().err
    assert "old runbook" not in (eng.root / "ledger.md").read_text(encoding="utf-8")


@pytest.mark.criterion("AC-329")
def test_the_docs_name_every_key_a_close_writes(eng, claude):
    """FRAMEWORK §7.1 says what each count is for and the op-line page lists every key, so a key added in
    code alone is red. The runbooks no longer ask for a `read` receipt (CE-392)."""
    key = started(eng)
    T.agent(claude / "one.jsonl", "x", T.reply(now(), "a1"))
    spent(claude, "one", "m1")
    close(eng, key)
    data = oplines(eng, "session.close")[-1]["close"]
    stats = data["stats"]
    keys = {*data, *data["tasks"], "tier", "passed", "id", "last_green", "sha", "verdict", *stats, *stats["main"][T.OPUS], *(k for v in stats.values() if isinstance(v, dict) for k in v if k != T.OPUS), *stats["fan_out"]["by"][0]}
    assert {"cache_write_1h", "unfinished", "peak", "refused", "active", "partial"} <= keys, "the premise"
    docs = Path(__file__).resolve().parents[1] / "docs"
    page = (docs / "runbooks" / "manual-mode" / "write-oplog.md").read_text(encoding="utf-8")
    page = page[page.index("\n`close`, only on a `session.close`") : page.index("\n| Operation |")]
    assert sorted(k for k in keys if f"`{k}`" not in page) == []
    spec = (docs / "framework" / "FRAMEWORK.md").read_text(encoding="utf-8")
    spec = spec[spec.index("- **The close's data.**") : spec.index("### 7.2 ")]
    assert sorted(k for k in (*data, *stats, *stats["main"][T.OPUS], *stats["fan_out"]) if k not in ("by", "end") and f"`{k}`" not in spec) == []
    for name in ("procedures.md", "manual-mode/session-close.md"):
        text = (docs / "runbooks" / name).read_text(encoding="utf-8")
        assert "--read ..." not in text and "`read:`" not in text, name
