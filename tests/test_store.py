"""The record store: ids under a lock, write-time refusal, the op log, append-only bodies."""

import json
import os
import sys
import threading
import time

import pytest

from context_engine import lock as lock_mod
from context_engine import okf
from context_engine.errors import Refusal
from context_engine.lock import FileLock

from conftest import ACTOR, SESSION

KW = {"session": SESSION, "actor": ACTOR}


def new_task(repo, title="A task", **extra):
    return repo.new("task", {"title": title, "pri": "LATER", "state": "open", **extra}, "Body.", **KW)


def oplog(repo):
    path = repo.root / "ops.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


# -- AC-3: type -------------------------------------------------------------------------


@pytest.mark.criterion("AC-3")
def test_every_written_record_has_its_kinds_type(repo):
    rec = new_task(repo)
    assert okf.parse(rec.path.read_text(encoding="utf-8")).get("type") == "Task"


@pytest.mark.criterion("AC-3")
def test_an_md_without_type_in_a_bundle_directory_fails_lint(repo):
    new_task(repo)
    (repo.root / "tasks" / "README.md").write_text("# Tasks\n", encoding="utf-8")
    (repo.root / "tasks" / "notes.md").write_text("---\ntitle: no type\n---\n", encoding="utf-8")
    (repo.root / "tasks" / "index.md").write_text("---\nfoo: x\n---\n- a\n", encoding="utf-8")
    failures = {(f.guard, f.path) for f in repo.lint()}
    assert ("G-D11", "tasks/README.md") in failures
    assert ("G-D11", "tasks/notes.md") in failures
    assert ("G-D11", "tasks/index.md") in failures


@pytest.mark.criterion("AC-229")
def test_a_bundle_root_index_takes_the_okf_bundle_keys_and_a_subdirectory_index_takes_none(repo):
    new_task(repo)
    meta = '---\nokf_version: "0.3"\ntitle: x\ndescription: y\nlicense: MIT\nx-mine: 1\n---\n- a\n'
    (repo.root / "tasks" / "index.md").write_text(meta, encoding="utf-8")
    assert [f for f in repo.lint() if f.guard == "G-D11"] == []
    sub = repo.root / "tasks" / "sub"
    sub.mkdir()
    (sub / "index.md").write_text('---\ntitle: x\n---\n- a\n', encoding="utf-8")
    assert [(f.guard, f.path) for f in repo.lint() if f.guard == "G-D11"] == [("G-D11", "tasks/sub/index.md")]
    (sub / "index.md").write_text("- a\n", encoding="utf-8")
    (repo.root / "tasks" / "index.md").write_text('---\nowner: x\n---\n', encoding="utf-8")
    reds = [f for f in repo.lint() if f.guard == "G-D11"]
    assert len(reds) == 1 and "owner" in reds[0].message and "§8.1" in reds[0].message


@pytest.mark.criterion("AC-3")
def test_a_typed_readme_and_a_plain_index_pass_lint(repo):
    new_task(repo)
    (repo.root / "tasks" / "README.md").write_text("---\ntype: Readme\n---\n# Tasks\n", encoding="utf-8")
    (repo.root / "tasks" / "index.md").write_text("- [CE-1](CE-1-a-task.md)\n", encoding="utf-8")
    assert repo.lint() == []


# -- AC-4: ids --------------------------------------------------------------------------


@pytest.mark.criterion("AC-4")
def test_ids_count_closed_and_legacy_records_and_are_never_reused(repo):
    closed = repo.root / "tasks" / "closed"
    closed.mkdir(parents=True)
    (closed / "CE-7-old.md").write_text("---\ntype: Task\nid: CE-7\ntitle: old\npri: LATER\nstate: closed\n---\n", encoding="utf-8")
    (repo.root / "tasks" / "CE-2-open.md").write_text("---\ntype: Task\nid: CE-2\ntitle: open\npri: NEXT\nstate: open\n---\n", encoding="utf-8")
    assert new_task(repo).id == "CE-8"
    assert new_task(repo).id == "CE-9"


@pytest.mark.criterion("AC-4")
def test_concurrent_allocations_never_return_the_same_id(repo, workers):
    workers(repo.root, [["new", "10", f"w{i}"] for i in range(4)])
    ids = sorted(int(r.id.split("-")[1]) for r in repo.records("task"))
    assert ids == list(range(1, 41))
    assert len(oplog(repo)) == 40


def test_a_waiter_is_refused_only_when_the_lock_stops_changing_hands(tmp_path):
    """CE-87: the lock is not fair, so under back-to-back writes a waiter can lose every race for
    longer than the timeout while no holder keeps the lock that long. Each holder writes a fresh
    token on taking it; a holder that keeps writing them stands in for a lock changing hands
    with no gap a waiter could win, and the waiter waits on. One that stops is stuck: refused."""
    path = tmp_path / "engine.lock"
    for _ in range(2):  # every taking of the lock leaves a new token
        before = path.read_bytes() if path.exists() else b""
        with FileLock(path):
            pass
        assert path.read_bytes() != before
    held, done = threading.Event(), threading.Event()

    def hold(hand_overs: int):
        with FileLock(path) as lk:
            held.set()
            for _ in range(hand_overs):
                time.sleep(0.1)
                lock_mod._new_token(lk._fd)
            time.sleep(0.1 if hand_overs else 1.6)
        done.set()

    t = threading.Thread(target=hold, args=(15,))
    t.start()
    held.wait()
    start = time.monotonic()
    with FileLock(path, timeout=1.0):
        waited = time.monotonic() - start
    t.join()
    assert waited > 1.0  # past the timeout, and not refused

    held.clear()
    done.clear()
    t = threading.Thread(target=hold, args=(0,))
    t.start()
    held.wait()
    with pytest.raises(Refusal, match="was held for over"):
        with FileLock(path, timeout=0.5):
            pass
    assert not done.is_set()  # refused while the holder still held it
    t.join()


# -- AC-5: write-time refusal -----------------------------------------------------------


@pytest.mark.criterion("AC-5")
def test_a_new_record_that_breaks_its_schema_is_refused_and_nothing_is_written(repo):
    with pytest.raises(Refusal) as e:
        repo.new("task", {"title": "x", "pri": "URGENT", "state": "open"}, **KW)
    assert "NOW, NEXT, LATER, SOMEDAY" in e.value.remedy
    assert not (repo.root / "tasks").exists() or not list((repo.root / "tasks").glob("*.md"))
    assert oplog(repo) == []


@pytest.mark.criterion("AC-5")
def test_a_change_that_breaks_the_schema_is_refused_before_any_byte_changes(repo):
    rec = new_task(repo)
    before = rec.path.read_bytes()
    log_before = oplog(repo)
    for bad in ({"state": "done"}, {"title": ""}, {"status": "closed"}):
        with pytest.raises(Refusal) as e:
            repo.set(rec.id, bad, **KW)
        assert e.value.remedy
    with pytest.raises(Refusal):
        repo.set(rec.id, {}, unset=("pri",), **KW)
    assert rec.path.read_bytes() == before
    assert oplog(repo) == log_before


@pytest.mark.criterion("AC-5")
def test_engine_owned_keys_cannot_be_set(repo):
    rec = new_task(repo)
    for key in ("id", "type", "body_sha"):
        with pytest.raises(Refusal):
            repo.set(rec.id, {key: "x"}, **KW)
    with pytest.raises(Refusal):
        repo.new("task", {"id": "CE-99", "title": "x", "pri": "NOW", "state": "open"}, **KW)


# -- AC-6: operation log ----------------------------------------------------------------


@pytest.mark.criterion("AC-6")
def test_every_write_logs_session_actor_and_whether_it_was_mechanical(repo):
    rec = new_task(repo)
    repo.set(rec.id, {"pri": "NEXT"}, session=SESSION, actor="process:housekeep", mechanical=True)
    log = oplog(repo)
    assert [(e["op"], e["id"], e["session"], e["actor"], e["mechanical"]) for e in log] == [
        ("new", "CE-1", SESSION, ACTOR, False),
        ("set", "CE-1", SESSION, "process:housekeep", True),
    ]
    assert log[1]["fields"] == ["pri"]
    assert log[1]["path"] == "tasks/CE-1-a-task.md"


@pytest.mark.criterion("AC-6")
@pytest.mark.parametrize("session,actor", [("", ACTOR), ("today", ACTOR), (SESSION, ""), (SESSION, "owner")])
def test_a_write_without_a_session_key_or_an_okf_actor_is_refused(repo, session, actor):
    with pytest.raises(Refusal):
        repo.new("task", {"title": "x", "pri": "NOW", "state": "open"}, session=session, actor=actor)
    assert oplog(repo) == []


# -- AC-7: line endings at the store level ----------------------------------------------


@pytest.mark.criterion("AC-7")
def test_a_crlf_record_stays_crlf_and_its_stamp_matches_the_lf_copy(repo):
    text = "---\ntype: Decision\nid: DEC-1\ntitle: t\ndecision_status: BUILT\n---\n\nOwner words.\n"
    d = repo.root / "docs" / "decisions"
    d.mkdir(parents=True)
    (d / "DEC-1-t.md").write_bytes(text.replace("\n", "\r\n").encode())
    repo.stamp("DEC-1", **KW)
    raw = (d / "DEC-1-t.md").read_bytes()
    assert b"\n" not in raw.replace(b"\r\n", b"")
    assert okf.parse(raw.decode()).get("body_sha") == okf.body_sha("\nOwner words.\n")
    assert repo.lint() == []


# -- AC-8: append-only bodies -----------------------------------------------------------


def new_decision(repo):
    return repo.new("decision", {"title": "Use a lock", "decision_status": "BUILT"}, "Owner: *\"use a lock\"*.", **KW)


@pytest.mark.criterion("AC-8")
def test_editing_an_append_only_body_fails_lint_and_amend_passes(repo):
    rec = new_decision(repo)
    assert repo.lint() == []
    repo.amend(rec.id, "Later: the lock is per tree.", **KW)
    repo.amend(rec.id, "Two lines\nof amendment.", **KW)
    assert repo.lint() == []
    text = rec.path.read_text(encoding="utf-8")
    assert "## Amendments" in text and "Later: the lock is per tree." in text
    rec.path.write_text(text.replace("use a lock", "use two locks"), encoding="utf-8")
    assert [(f.guard, f.path) for f in repo.lint()] == [("G-D10", "docs/decisions/DEC-1-use-a-lock.md")]


@pytest.mark.criterion("AC-8")
def test_amend_refuses_a_record_whose_body_was_already_changed(repo):
    rec = new_decision(repo)
    rec.path.write_text(rec.path.read_text(encoding="utf-8").replace("use a lock", "use none"), encoding="utf-8")
    with pytest.raises(Refusal) as e:
        repo.amend(rec.id, "note", **KW)
    assert "git" in e.value.remedy


@pytest.mark.criterion("AC-8")
def test_an_unstamped_append_only_record_fails_lint_until_stamped(repo):
    d = repo.root / "docs" / "decisions"
    d.mkdir(parents=True)
    (d / "DEC-4-x.md").write_text("---\ntype: Decision\nid: DEC-4\ntitle: x\ndecision_status: BUILT\n---\n\nWords.\n", encoding="utf-8")
    assert [f.guard for f in repo.lint()] == ["G-D10"]
    repo.stamp("DEC-4", **KW)
    assert repo.lint() == []
    with pytest.raises(Refusal):
        repo.stamp("DEC-4", **KW)


def test_amend_is_only_for_append_only_records(repo):
    rec = new_task(repo)
    with pytest.raises(Refusal):
        repo.amend(rec.id, "x", **KW)


# -- AC-9: concurrent writers -----------------------------------------------------------


@pytest.mark.criterion("AC-9")
def test_two_processes_writing_different_records_both_succeed(repo, workers):
    a, b = new_task(repo, "a"), new_task(repo, "b")
    workers(repo.root, [["set", "15", "a", a.id], ["set", "15", "b", b.id]])
    assert repo.get(a.id).doc.get("note_a") == 14
    assert repo.get(b.id).doc.get("note_b") == 14


@pytest.mark.criterion("AC-9")
def test_two_processes_writing_the_same_record_lose_nothing(repo, workers):
    rec = new_decision(repo)
    workers(repo.root, [["amend", "15", "a", rec.id], ["amend", "15", "b", rec.id], ["set", "15", "c", rec.id]])
    text = rec.path.read_text(encoding="utf-8")
    for tag in "ab":
        for i in range(15):
            assert f"{tag} {i}\n" in text, f"lost amendment {tag} {i}"
    assert repo.get(rec.id).doc.get("note_c") == 14
    assert repo.lint() == []
    assert len(oplog(repo)) == 1 + 45


# -- CE-88: allocation reads ids without parsing YAML ------------------------------------


def test_ids_in_use_reads_id_keys_from_the_frontmatter_without_parsing_yaml(repo, monkeypatch):
    tasks = repo.root / "tasks"
    tasks.mkdir(parents=True, exist_ok=True)
    (tasks / "stray.md").write_text("---\ntype: Task\nid: CE-12\ntitle: misnamed\n---\n", encoding="utf-8")
    (tasks / "quoted.md").write_text("---\ntype: Task\nid: \"CE-14\"  # a comment\ntitle: q\n---\n", encoding="utf-8")
    (tasks / "crlf.md").write_bytes(b"---\r\ntype: Task\r\nid: 'CE-15'\r\n---\r\n")
    (tasks / "broken.md").write_text("---\nid: CE-16\ntitle: [unclosed\n---\n", encoding="utf-8")
    (tasks / "nested.md").write_text("---\ntype: Task\nmeta:\n  id: CE-40\n---\n", encoding="utf-8")
    (tasks / "inbody.md").write_text("---\ntype: Task\ntitle: b\n---\nid: CE-41\n", encoding="utf-8")
    (tasks / "nofm.md").write_text("id: CE-42\n", encoding="utf-8")

    def no_yaml(*a, **k):
        raise AssertionError("ids_in_use parsed YAML under the lock (CE-88)")

    monkeypatch.setattr(okf, "_load", no_yaml)
    kind = repo.config.kind("task")
    assert repo.ids_in_use(kind) == {12, 14, 15, 16}


@pytest.mark.criterion("AC-317")
@pytest.mark.parametrize("how", ["decision", "task", "reserve"])
def test_a_deleted_newest_record_never_gives_its_id_away(repo, how):
    """CE-377: the op log shows the id created, so it stays taken while the file is gone."""
    kind, prefix, fields = ("decision", "DEC", {"title": "One", "decision_status": "BUILT"}) if how == "decision" else ("task", "CE", {"title": "One", "pri": "LATER", "state": "open"})
    repo.new(kind, fields, "Body.", **KW)
    second = repo.new(kind, fields, "Body.", **KW)
    kept = second.path.read_bytes()
    second.path.unlink()
    got = repo.reserve(kind, 2, **KW) if how == "reserve" else [repo.new(kind, fields, "Body.", **KW).id]
    assert got == ([f"{prefix}-3", f"{prefix}-4"] if how == "reserve" else [f"{prefix}-3"])
    second.path.write_bytes(kept)
    assert [f for f in repo.lint() if f.guard == "G-D2"] == []


@pytest.mark.criterion("AC-319")
def test_new_and_set_skips_a_reserved_id_and_numbers_two_new_ones_in_a_row(repo):
    old, other = new_task(repo, "one"), new_task(repo, "two")
    repo.reserve("task", 1, **KW)

    def link(rid, rec):
        return {"pri": "NEXT"}, lambda body: f"{body}\nsee {rid}\n"

    fields = {"pri": "LATER", "state": "open"}
    made = repo.new_and_set("task", [({"title": "a", **fields}, "A.", old.id, link), ({"title": "b", **fields}, "B.", other.id, link)], op="ask.answer", **KW)
    assert [r.id for r in made] == ["CE-4", "CE-5"]
    assert "see CE-4" in repo.get(old.id).doc.body and "see CE-5" in repo.get(other.id).doc.body
    assert [(o["op"], o["id"]) for o in oplog(repo)][-4:] == [("new", "CE-4"), ("ask.answer", old.id), ("new", "CE-5"), ("ask.answer", other.id)]


def test_new_and_set_skips_the_id_of_a_deleted_record(repo):
    """CE-377, CE-209: an answer recorded in a batch never takes an id the op log shows used."""
    old, gone = new_task(repo, "one"), new_task(repo, "two")
    gone.path.unlink()
    made = repo.new_and_set("task", [({"title": "a", "pri": "LATER", "state": "open"}, "A.", old.id, lambda rid, rec: ({"pri": "NEXT"}, lambda body: body))], op="ask.answer", **KW)
    assert [r.id for r in made] == ["CE-3"]


def test_new_and_set_writes_nothing_when_the_changed_record_would_break_its_schema(repo):
    """CE-384: the changed record is checked as well as the new one, before the first write."""
    old = new_task(repo, "one")
    files = lambda: {p: p.read_bytes() for p in repo.root.rglob("*") if p.is_file() and ".context" not in p.parts}  # noqa: E731
    before = files()
    link = lambda rid, rec: ({"pri": "SOON"}, lambda body: body)  # noqa: E731
    with pytest.raises(Refusal, match="SOON"):
        repo.new_and_set("task", [({"title": "a", "pri": "LATER", "state": "open"}, "A.", old.id, link)], op="ask.answer", **KW)
    assert files() == before


@pytest.mark.criterion("AC-317")
def test_a_deleted_imported_records_id_stays_taken(repo):
    """CE-384: an import's op line holds an id as a new record's does."""
    new_task(repo, "one")
    made = repo.create_many("task", [("CE-7", {"title": "kept number", "pri": "LATER", "state": "open"}, "Body.")], op="import", **KW)
    made[0].path.unlink()
    assert "CE-7" in repo.created_ids() and repo.next_number(repo.config.kind("task")) == 8


# -- a write keeps the file's mode ------------------------------------------------------


@pytest.mark.skipif(sys.platform == "win32", reason="Windows keeps no such mode")
@pytest.mark.parametrize("mode", [0o600, 0o664])
def test_a_write_and_its_undo_keep_the_files_mode(repo, monkeypatch, mode):
    """A record or a note may be the owner's own file, made private or shared by hand."""
    umask = os.umask(0o022)
    try:
        a, b = new_task(repo), new_task(repo, "Another")
        assert a.path.stat().st_mode & 0o777 == 0o644  # a new file takes the umask's
        a.path.chmod(mode)
        repo.write_text(a.path, a.path.read_text(encoding="utf-8") + "more\n")
        assert a.path.stat().st_mode & 0o777 == mode and a.path.read_text(encoding="utf-8").endswith("more\n")

        was, real = a.path.read_bytes(), repo._write

        def write(path, doc):
            if path == b.path:
                a.path.chmod(mode)
                raise OSError("disk full")
            real(path, doc)

        monkeypatch.setattr(repo, "_write", write)
        with pytest.raises(OSError, match="disk full"):
            repo._write_all([a, b], lambda rec: None)
        assert a.path.read_bytes() == was and a.path.stat().st_mode & 0o777 == mode
    finally:
        os.umask(umask)
