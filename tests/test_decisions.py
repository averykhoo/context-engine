"""Decision records (CE-5, FRAMEWORK §6.5): bracketed corrections, supersede and link in both
directions, decision set (CE-32), relink (CE-35), find, show and why(), the decision listing
printed on demand and never stored (CE-185), and the single-file log importer (AC-38 to AC-42, AC-53, AC-54)."""

import collections
import datetime as dt
import json
import re

import pytest

from context_engine import decisions as D
from context_engine import guards as G
from context_engine import okf
from context_engine import ops as engine_ops
from context_engine.actors import committed_actor
from context_engine.cli import main
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import ASK_BODY, _toml

S, ACTOR = "2026-10-12d", "claude-code/test"
W = {"session": S, "actor": ACTOR}
STATUSES = ["BUILT", "PROVISIONAL", "DEFERRED", "SUPERSEDED", "REJECTED"]
LISTS = {k: "list" for k in ("tags", "supersedes", "superseded_by", "relaxes", "narrowed_by", "creates", "amends", "retires", "tasks", "code", "refs")}
LISTS["superseded_by"] = "path"  # OKF v0.3: one path (CE-269)
BOARD = {"enums": {"state": ["open", "closed"], "pri": ["NOW", "NEXT", "LATER", "SOMEDAY"]}, "types": {"created": "date", "moved": "key", "updated": "key", "closed": "key", "deps": "list", "last_asked": "key"}}
CONFIG = {
    "engine": {"oplog": "ops.jsonl", "lockfile": ".context/engine.lock", "bundles": ["decisions"]},
    "kinds": {
        "task": {"type": "Task", "prefix": "CE", "dir": "tasks", "mode": "replaced", "required": ["title", "pri", "state", "created"], **BOARD},
        "question": {"type": "Question", "prefix": "ASK", "dir": "tasks", "mode": "replaced", "required": ["title", "pri", "state", "created"], **BOARD},
        "decision": {"type": "Decision", "prefix": "D", "dir": "decisions", "mode": "append-only", "required": ["title", "actor", "decided", "session", "decision_status"], "enums": {"decision_status": STATUSES}, "types": {"decided": "date", "session": "key", **LISTS}},
        "story": {"type": "Story", "prefix": "US", "dir": "stories", "mode": "append-only", "required": ["title", "actor"]},
    },
    "working": {"board": ["task", "question"], "task": "task", "question": "question", "decision": "decision", "criteria": "criteria.md"},
}
WORDS = "The owner said: we meet on Monday at noon.\n\nA second paragraph, with a [bracket] already in it.\n"


@pytest.fixture
def eng(tmp_path):
    (tmp_path / "context.toml").write_text(_toml(CONFIG), encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "mod.py").write_text("class Store:\n    def lint(self):\n        pass\n", encoding="utf-8")
    (tmp_path / "criteria.md").write_text("| id | criterion | from | status |\n| --- | --- | --- | --- |\n| AC-7 | a criterion | US-1 | planned |\n\nAC-8 is named in prose, not a row.\n", encoding="utf-8")
    return Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))


def dec(e, title="A decision", body=WORDS, status="BUILT", **fields):
    return e.record_new("decision", title, body, {"actor": "owner", "decision_status": status, **fields}, **W).id


def ops(e):
    return [json.loads(ln) for ln in (e.root / "ops.jsonl").read_text(encoding="utf-8").splitlines()]


# -- corrections are bracketed insertions (DEC-13) -----------------------------------------------


@pytest.mark.criterion("AC-38")
def test_a_correction_inserts_brackets_and_stripping_them_gives_back_the_words_byte_for_byte(eng):
    rid = dec(eng)
    original = okf.canonical(eng.store.get(rid).doc.body)
    stamp = eng.store.get(rid).doc.get("body_sha")
    eng.amend(rid, "an amendment before any correction", speaker="owner", **W)
    eng.correct(rid, "on Monday", "sic: the owner meant Tuesday", **W)
    eng.correct(rid, "[sic: the", " owner's", **W)  # an insertion inside an earlier one
    eng.correct(rid, "noon.", "12:00", **W)
    doc = eng.store.get(rid).doc
    text = okf.canonical(doc.body)
    assert "on Monday[sic: the[ owner's] owner meant Tuesday] at noon.[12:00]" in text
    assert okf.strip_corrections(doc.body) == original  # the words as typed, exactly
    assert doc.get("body_sha") == stamp == okf.typed_sha(doc.body)  # never re-stamped: it pins the words as typed
    amendments = okf.get_section(doc.body, "Amendments")
    assert amendments.count("corrected: at ") == 3 and "an amendment before any correction" in amendments
    # the stamp is untouched, so the op log names the body alone (CE-60; manual-mode's op log table)
    assert [o["fields"] for o in ops(eng) if o["op"] == "correct"] == [["body"]] * 3
    assert eng.store.lint() == []


@pytest.mark.criterion("AC-38")
def test_a_correction_applies_to_every_append_only_kind(eng):
    sid = eng.record_new("story", "A story", "I want it on Monday.\n", {"actor": "owner"}, **W).id
    eng.correct(sid, "Monday", "sic", **W)
    assert "Monday[sic]." in eng.store.get(sid).doc.body


@pytest.mark.criterion("AC-38")
@pytest.mark.parametrize(
    "after, text, match",
    [
        ("Thursday", "x", "not in the text"),
        ("on", "x", "occurs"),  # "on" appears more than once
        ("Monday", "two\nlines", "one line"),
        ("", "x", "no anchor"),
        ("Monday", "  ", "empty correction"),
    ],
)
def test_a_correction_needs_one_unique_anchor_and_one_line_of_text(eng, after, text, match):
    rid = dec(eng)
    before = eng.store.get(rid).path.read_bytes()
    with pytest.raises(Refusal, match=match):
        eng.correct(rid, after, text, **W)
    assert eng.store.get(rid).path.read_bytes() == before


@pytest.mark.criterion("AC-38")
def test_a_correction_refuses_unstamped_changed_and_board_records(eng):
    rid = dec(eng)
    path = eng.store.get(rid).path
    path.write_text(path.read_text(encoding="utf-8").replace("noon", "dusk"), encoding="utf-8")
    with pytest.raises(Refusal, match="changed since it was stamped"):
        eng.correct(rid, "dusk", "x", **W)
    tid = eng.new("task", "A task", **W).id
    with pytest.raises(Refusal, match="replaced record"):
        eng.correct(tid, "A", "x", **W)


@pytest.mark.criterion("AC-38")
def test_lint_g_d10_fails_when_a_corrected_line_does_not_match_the_body(eng):
    rid = dec(eng)
    eng.correct(rid, "on Monday", "sic", **W)
    path = eng.store.get(rid).path
    text = path.read_text(encoding="utf-8")
    pos = int(re.search(r"corrected: at (\d+) ", text).group(1))
    assert eng.store.lint() == []
    path.write_text(text.replace(f"corrected: at {pos} ", f"corrected: at {pos - 4} "), encoding="utf-8")  # the log lies about where
    assert any(f.guard == "G-D10" and "corrected:" in f.message for f in eng.store.lint())


@pytest.mark.criterion("AC-38")
@pytest.mark.parametrize("edit", ["drop the corrected line", "drop the bracket", "stamp the bracketed text"])
def test_lint_g_d10_fails_a_correction_passed_off_as_the_words_as_typed(eng, edit):
    rid = dec(eng)
    eng.correct(rid, "on Monday", "not Monday: Friday", **W)
    path = eng.store.get(rid).path
    text = path.read_text(encoding="utf-8")
    assert eng.store.lint() == []
    if edit == "drop the corrected line":  # the bracket would read as typed, with nothing logging it
        text = "\n".join(ln for ln in text.splitlines() if "corrected: at" not in ln) + "\n"
    elif edit == "drop the bracket":  # the log names a bracket that is not there
        text = text.replace("Monday[not Monday: Friday] at", "Monday at")
    else:  # a hand stamp over the corrected text: undoing the log no longer gives the stamped words
        text = re.sub(r"body_sha: \S+", "body_sha: " + okf.body_sha(eng.store.get(rid).doc.body), text)
    path.write_text(text, encoding="utf-8")
    assert [f.guard for f in eng.store.lint()] == ["G-D10"]


# -- supersede and link: both directions under one lock ------------------------------------------


@pytest.mark.criterion("AC-39")
def test_supersede_writes_both_directions_and_derives_okf_status(eng):
    old, new = dec(eng, "Old way"), dec(eng, "New way")
    out = eng.supersede(old, new, **W)
    assert "\n" not in out
    o, n = eng.store.get(old).doc, eng.store.get(new).doc
    assert (o.get("decision_status"), o.get("status"), o.get("superseded_by")) == ("SUPERSEDED", "deprecated", eng.store.get(new).path.name)  # OKF v0.3: the file name
    assert n.get("supersedes") == [old] and n.get("decision_status") == "BUILT"
    assert [x["op"] for x in ops(eng) if x["op"] == "supersede"] == ["supersede", "supersede"]
    assert eng.store.lint() == []


@pytest.mark.criterion("AC-39")
def test_supersede_refuses_old_newer_than_new_and_names_the_swap(eng):
    """CE-315: `decision supersede OLD NEW` with the arguments swapped is refused whole, naming the right order."""
    old, new = dec(eng, "Old way"), dec(eng, "New way")
    before = [(x["op"], x.get("id")) for x in ops(eng)]
    with pytest.raises(Refusal, match=rf"{new} is newer than {old}") as exc:
        eng.supersede(new, old, **W)
    assert f"decision supersede {old} {new}" in exc.value.remedy and "CE-215" in exc.value.remedy
    assert [(x["op"], x.get("id")) for x in ops(eng)] == before  # nothing was written
    assert eng.store.get(new).doc.get("decision_status") == "BUILT" and eng.store.get(old).doc.get("superseded_by") is None
    assert eng.supersede(old, new, **W).startswith(f"{old}: SUPERSEDED by {new}")  # the right order still works


@pytest.mark.criterion("AC-39")
def test_supersede_order_compares_numbers_not_strings(eng):
    """CE-315: D-9 is older than D-10 (a plain string compare says the reverse)."""
    ids = [dec(eng, f"D{i}") for i in range(10)]
    nine, ten = ids[8], ids[9]
    assert (nine, ten) == ("D-9", "D-10")
    with pytest.raises(Refusal, match=rf"{ten} is newer than {nine}"):
        eng.supersede(ten, nine, **W)
    assert eng.supersede(nine, ten, **W).startswith(f"{nine}: SUPERSEDED by {ten}")


@pytest.mark.criterion("AC-39")
def test_supersede_refuses_itself_a_repeat_and_a_dead_replacement(eng):
    a, b, c = dec(eng, "A"), dec(eng, "B"), dec(eng, "C", status="REJECTED")
    with pytest.raises(Refusal, match="itself"):
        eng.supersede(a, a, **W)
    with pytest.raises(Refusal, match="REJECTED"):
        eng.supersede(a, c, **W)
    eng.supersede(a, b, **W)
    with pytest.raises(Refusal, match="already superseded"):
        eng.supersede(a, b, **W)
    with pytest.raises(Refusal, match="SUPERSEDED"):
        eng.supersede(b, a, **W)  # a superseded decision replaces nothing, so no cycle
    tid = eng.new("task", "T", **W).id
    with pytest.raises(Refusal, match="not a decision"):
        eng.supersede(a, tid, **W)


def _agents(e, title="An agent's call", **fields):
    return e.record_new("decision", title, "Use layout B.\n", {"actor": ACTOR, "decision_status": "PROVISIONAL", **fields}, **W).id


def _refused_unwritten(e, old, new):
    state = lambda: (ops(e), e.store.get(old).path.read_bytes(), e.store.get(new).path.read_bytes())  # noqa: E731
    before = state()
    with pytest.raises(Refusal, match="owner's own decision") as r:
        e.supersede(old, new, **W)
    assert state() == before
    return r.value.remedy


@pytest.mark.criterion("AC-39")
def test_an_agents_decision_never_supersedes_the_owners(eng):
    old = dec(eng)
    for new in (_agents(eng), _agents(eng, "One that cites them", refs=f"[{old}]")):
        assert "actor=owner" in _refused_unwritten(eng, old, new)


@pytest.mark.criterion("AC-39")
@pytest.mark.parametrize("replacement", ["owner", "delegated"])
def test_the_owners_newer_words_or_a_delegated_ruling_still_supersede_the_owners(eng, replacement):
    old = dec(eng)
    new = dec(eng, "Newer words") if replacement == "owner" else delegated(eng)
    assert eng.supersede(old, new, **W).startswith(f"{old}: SUPERSEDED by {new}")


@pytest.mark.criterion("AC-39")
def test_an_agents_call_is_still_superseded_by_an_agents(eng):
    old, new = _agents(eng), _agents(eng, "A later call")
    assert eng.supersede(old, new, **W).startswith(f"{old}: SUPERSEDED by {new}")


@pytest.mark.criterion("AC-39")
def test_a_malformed_ruling_does_not_supersede_the_owners(eng):
    old, new = dec(eng), delegated(eng)
    path = eng.store.get(new).path
    path.write_bytes(path.read_bytes().replace(b"actor: owner asked", b"actor: owner"))  # a hand edit: a ruling under the owner's own actor
    _refused_unwritten(eng, old, new)


@pytest.mark.criterion("AC-39")
def test_relaxes_writes_the_narrowed_by_backlink(eng):
    a, b = dec(eng, "Strict rule"), dec(eng, "A narrower rule")
    eng.link(b, a, "relaxes", **W)
    assert eng.store.get(b).doc.get("relaxes") == [a]
    assert eng.store.get(a).doc.get("narrowed_by") == [b]
    with pytest.raises(Refusal, match="decision supersede"):
        eng.link(b, a, **W)  # a decision target needs --rel


# -- CE-59: a multi-record write is all or nothing, so a retry completes it ------------------------


def _files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file() and ".context" not in p.parts}


def _fail_on(monkeypatch, prefix):
    """Make every write of a record file whose name starts with ``prefix`` fail, as Windows does
    when a reader holds the file; returns the function that lets writes through again."""
    from context_engine.store import Store

    real = Store._write

    def failing(self, path, d):
        if path.name.startswith(prefix):
            raise Refusal(f"could not replace {path.name}", "close whatever has the file open, then retry")
        return real(self, path, d)

    monkeypatch.setattr(Store, "_write", failing)
    return lambda: monkeypatch.setattr(Store, "_write", real)


@pytest.mark.parametrize("op", ["supersede", "relaxes", "import"])
def test_a_multi_record_write_whose_second_write_fails_changes_nothing_and_a_retry_completes_it(eng, monkeypatch, op):
    if op == "import":
        path = write_log(eng)
        run = lambda: eng.import_log(path, **W)  # noqa: E731
        second = "D-3-"  # D-4 is written first, in log order
    else:
        a, b = dec(eng, "Old way"), dec(eng, "New way")
        run = (lambda: eng.supersede(a, b, **W)) if op == "supersede" else (lambda: eng.link(b, a, "relaxes", **W))  # noqa: E731
        second = f"{b}-" if op == "supersede" else f"{a}-"
    before = _files(eng.root)
    restore = _fail_on(monkeypatch, second)
    with pytest.raises(Refusal, match="could not replace"):
        run()
    assert _files(eng.root) == before  # the first record's write is put back, and no op log line names it
    restore()
    run()  # the retry
    if op == "import":
        assert len(list((eng.root / "decisions").glob("D-*.md"))) == 6
    elif op == "supersede":
        assert eng.store.get(a).doc.get("superseded_by") == eng.store.get(b).path.name and eng.store.get(b).doc.get("supersedes") == [a]
    else:
        assert eng.store.get(b).doc.get("relaxes") == [a] and eng.store.get(a).doc.get("narrowed_by") == [b]
    assert eng.store.lint() == []


# -- decision set: a decision's own frontmatter (CE-32) ------------------------------------------


@pytest.mark.criterion("AC-53")
def test_decision_set_writes_a_decisions_own_keys_logs_set_and_the_listing_shows_it(eng):
    rid = dec(eng, "Provisional call", status="PROVISIONAL", actor=ACTOR)
    before = eng.store.get(rid).doc
    sha, body = before.get("body_sha"), before.body
    out = eng.decision_set(rid, {"decision_status": "REJECTED", "tags": "storage, index", "reopen_if": "plain files get slow"}, **W)
    assert out == f"{rid}: set decision_status, tags, reopen_if"
    d = eng.store.get(rid).doc
    assert (d.get("decision_status"), d.get("tags"), d.get("reopen_if")) == ("REJECTED", ["storage", "index"], "plain files get slow")
    assert (d.get("body_sha"), d.body) == (sha, body)  # the words and their stamp are untouched
    sets = [o for o in ops(eng) if o["op"] == "set"]
    assert [(o["id"], o["fields"], o["session"], o["actor"]) for o in sets] == [(rid, ["decision_status", "tags", "reopen_if"], S, ACTOR)]
    assert ops(eng)[-1]["op"] == "set"  # and nothing else: no index is stored (CE-185)
    text = eng.decision_index()
    assert "## PROVISIONAL" not in text and f"### storage\n\n- [{rid}]" in text
    assert eng.decision_set(rid, {}, unset=("reopen_if",), **W) == f"{rid}: set reopen_if"
    assert eng.store.get(rid).doc.get("reopen_if") is None
    assert eng.store.lint() == []  # schema and G-D10


@pytest.mark.criterion("AC-53")
@pytest.mark.parametrize(
    "key, match",
    [
        ("type", "owned by the engine"),
        ("id", "owned by the engine"),
        ("body_sha", "owned by the engine"),
        ("status", "decision supersede"),
        ("answers", "ask answer"),
        ("actor", "fixed when the record is created"),
        ("decided", "fixed when the record is created"),
        ("session", "fixed when the record is created"),
        ("attribution", "fixed when the record is created"),
        ("imported_from", "fixed when the record is created"),
        ("generated", "fixed when the record is created"),
        ("ruled_by", "fixed when the record is created"),  # CE-113: who ruled on the owner's delegation
        ("verified", "record amend"),
        ("supersedes", "decision supersede"),
        ("superseded_by", "decision supersede"),
        ("relaxes", "decision link"),
        ("narrowed_by", "--rel relaxes"),
        ("creates", "decision link"),
        ("amends", "decision link"),
        ("retires", "decision link"),
        ("tasks", "decision link"),
        ("code", "decision relink"),
        ("refs", "decision link"),
    ],
)
def test_decision_set_refuses_keys_another_operation_owns_or_creation_fixed(eng, key, match):
    rid = dec(eng)
    path = eng.store.get(rid).path
    before = path.read_bytes()
    for raw, unset in (({key: "x"}, ()), ({}, (key,))):
        with pytest.raises(Refusal) as got:
            eng.decision_set(rid, raw, unset=unset, **W)
        assert match in str(got.value)
    assert path.read_bytes() == before


@pytest.mark.criterion("AC-53")
def test_decision_set_never_marks_or_unmarks_superseded_and_names_the_operation_that_does(eng):
    a, b = dec(eng, "Old way"), dec(eng, "New way")
    with pytest.raises(Refusal, match=rf"use `decision supersede {a} <new>`"):
        eng.decision_set(a, {"decision_status": "SUPERSEDED"}, **W)
    assert eng.store.get(a).doc.get("decision_status") == "BUILT"
    # the remedy's command works as named, through the CLI
    assert main(["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "supersede", a, b]) == 0
    for raw, unset in (({"decision_status": "BUILT"}, ()), ({}, ("decision_status",))):
        with pytest.raises(Refusal, match=rf"{a} is SUPERSEDED by {b}"):
            eng.decision_set(a, raw, unset=unset, **W)
    assert eng.store.get(a).doc.get("decision_status") == "SUPERSEDED"
    eng.decision_set(a, {"tags": "history"}, **W)  # its own other keys still change
    assert eng.store.get(a).doc.get("tags") == ["history"]
    tid = eng.new("task", "T", **W).id
    sid = eng.record_new("story", "A story", "words", {"actor": "owner"}, **W).id
    for other in (tid, sid):
        with pytest.raises(Refusal, match="not a decision"):
            eng.decision_set(other, {"tags": "x"}, **W)
    with pytest.raises(Refusal, match="has decision_status 'MAYBE'"):
        eng.decision_set(b, {"decision_status": "MAYBE"}, **W)  # the kind's enum still holds


@pytest.mark.criterion("AC-53")
def test_decision_set_narrowed_by_remedy_is_a_command_that_writes_it(eng):
    a, b = dec(eng, "Broad rule"), dec(eng, "Narrower rule")
    with pytest.raises(Refusal, match=rf"run `decision link <other> <id> --rel relaxes`"):
        eng.decision_set(a, {"narrowed_by": b}, **W)
    # the remedy, followed through the CLI on the decision that narrows `a`, writes the backlink
    assert main(["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "link", b, a, "--rel", "relaxes"]) == 0
    assert eng.store.get(a).doc.get("narrowed_by") == [b]


@pytest.mark.criterion("AC-53")
def test_decision_set_allows_reopen_if_only_on_a_rejected_decision(eng):
    built = dec(eng, "Built call")
    path = eng.store.get(built).path
    before = path.read_bytes()
    with pytest.raises(Refusal, match=rf"`reopen_if` is for a REJECTED decision, and {built} would be BUILT"):
        eng.decision_set(built, {"reopen_if": "never"}, **W)
    assert path.read_bytes() == before
    rid = dec(eng, "Tried and dropped", status="PROVISIONAL", actor=ACTOR)
    eng.decision_set(rid, {"decision_status": "REJECTED", "reopen_if": "it gets slow"}, **W)  # together: allowed
    eng.decision_set(rid, {"tags": "storage"}, **W)  # a call that touches neither still writes
    before = path.read_bytes(), eng.store.get(rid).path.read_bytes()
    with pytest.raises(Refusal, match=r"--unset reopen_if"):
        eng.decision_set(rid, {"decision_status": "PROVISIONAL"}, **W)  # moving off REJECTED keeps a stale reopen_if
    assert (path.read_bytes(), eng.store.get(rid).path.read_bytes()) == before
    eng.decision_set(rid, {"decision_status": "PROVISIONAL"}, unset=("reopen_if",), **W)
    d = eng.store.get(rid).doc
    assert (d.get("decision_status"), d.get("reopen_if")) == ("PROVISIONAL", None)
    assert eng.store.lint() == []


ENDINGS = ["REJECTED", "DEFERRED"]


@pytest.mark.criterion("AC-53")
@pytest.mark.parametrize("actor", ["owner", "human:ann"])
@pytest.mark.parametrize("to", ENDINGS)
def test_decision_set_never_ends_the_owners_decision_without_their_words(eng, to, actor):
    rid = dec(eng, actor=actor)
    before = files(eng.root)
    with pytest.raises(Refusal, match=f"nothing recorded this session says the owner ended it, so it is not marked {to}") as e:
        eng.decision_set(rid, {"decision_status": to}, **W)
    assert "--speaker owner" in e.value.remedy and f"decision supersede {rid}" in e.value.remedy, e.value.remedy
    assert files(eng.root) == before


@pytest.mark.criterion("AC-53")
@pytest.mark.parametrize("to", ENDINGS)
def test_the_owners_words_recorded_first_let_decision_set_end_it(eng, to):
    rid = dec(eng)
    assert main(["--root", str(eng.root), "--session", S, "--actor", ACTOR, "record", "amend", rid, "drop that", "--speaker", "owner"]) == 0
    eng.decision_set(rid, {"decision_status": to}, **W)
    assert eng.store.get(rid).doc.get("decision_status") == to


@pytest.mark.criterion("AC-53")
def test_words_from_an_earlier_session_or_on_another_decision_do_not_end_it(eng):
    old, other = dec(eng, "Amended earlier"), dec(eng, "Amended now")
    eng.amend(old, "said before", speaker="owner", session="2026-10-12c", actor=ACTOR)
    eng.amend(other, "said about the other", speaker="owner", **W)
    with pytest.raises(Refusal, match="nothing recorded this session"):
        eng.decision_set(old, {"decision_status": "REJECTED"}, **W)


@pytest.mark.criterion("AC-53")
def test_what_is_not_the_agents_ending_of_the_owners_decision_still_works(eng):
    mine = dec(eng, "Owner's, ended by the owner")
    eng.decision_set(mine, {"decision_status": "REJECTED"}, session=S, actor="human:ann")
    call = dec(eng, "An agent's call", status="PROVISIONAL", actor=ACTOR)
    eng.decision_set(call, {"decision_status": "REJECTED"}, **W)
    eng.decision_set(mine, {"decision_status": "REJECTED", "reopen_if": "it gets slow"}, **W)  # already there
    assert eng.store.get(mine).doc.get("reopen_if") == "it gets slow"
    born = dec(eng, "Born deferred", status="DEFERRED")
    assert eng.store.get(born).doc.get("decision_status") == "DEFERRED"
    q = eng.new("question", "A question", pri="LATER", body=ASK_BODY, **W)
    eng.ask_answer(q.id, "Use plain files.\n", title="Plain files", **W)
    assert eng.store.get(q.id).doc.get("state") == "closed"


@pytest.mark.criterion("AC-53")
def test_an_import_is_still_corrected_in_its_own_session(eng):
    here = dec(eng, "Imported here", imported_from="log.md")
    later = dec(eng, "Imported, looked at later", imported_from="log.md")
    eng.decision_set(here, {"decision_status": "DEFERRED"}, **W)
    with pytest.raises(Refusal, match="nothing recorded this session"):
        eng.decision_set(later, {"decision_status": "DEFERRED"}, session="2026-10-12e", actor=ACTOR)
    given = dec(eng, "Imported with the log's own status", imported_from="log.md", status="PROVISIONAL")
    with pytest.raises(Refusal, match="nothing recorded this session"):  # only the import's default BUILT is corrected
        eng.decision_set(given, {"decision_status": "DEFERRED"}, **W)


@pytest.mark.criterion("AC-53")
def test_decision_set_runs_from_the_cli_with_set_and_unset(eng):
    rid = dec(eng, status="REJECTED")
    argv = ["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "set", rid]
    assert main([*argv, "--set", "reopen_if=it gets slow", "--set", "tags=[storage]"]) == 0
    assert (eng.store.get(rid).doc.get("reopen_if"), eng.store.get(rid).doc.get("tags")) == ("it gets slow", ["storage"])
    assert main([*argv, "--unset", "tags"]) == 0
    assert eng.store.get(rid).doc.get("tags") is None
    assert main([*argv, "--set", "actor=owner"]) == 2  # a refusal exits 2


# -- link, find, show and why() ------------------------------------------------------------------


# Links that name no code (CE-35): each resolves to something under the old check (the root, a
# directory, a file outside the repo, a whole file for an empty symbol, a Windows-only path).
NO_CODE = [
    ("", "names no file"),
    (".", "names no file"),
    ("src", "is a directory, not a file"),
    ("..", "not a path inside the repo"),
    ("../outside.py::f", "not a path inside the repo"),
    ("/src/mod.py", "not a path inside the repo"),
    ("src/mod.py::", "empty symbol part"),
    ("src/mod.py::Store.", "empty symbol part"),
    ("src\\mod.py::Store", r"written with `\\`"),
]


def outside(e):
    """Make `../outside.py::f` resolve from the engine root, so only the inside-the-repo rule refuses it."""
    (e.root.parent / "outside.py").write_text("def f():\n    pass\n", encoding="utf-8")


@pytest.mark.criterion("AC-47")
def test_lint_g_t3_fails_a_stored_code_link_that_names_no_code(eng):
    rid = dec(eng)
    outside(eng)

    def store(recs):
        recs[rid].doc.set("code", [t for t, _ in NO_CODE])
        return {rid: ["code"]}

    eng.store.update([rid], store, session=S, actor=ACTOR, op="link")  # a hand edit, as G-T3 would meet it
    msgs = [f.message for f in eng.lint() if f.guard == "G-T3"]
    assert len(msgs) == len(NO_CODE)
    for msg, (t, m) in zip(msgs, NO_CODE):
        assert msg.startswith(f"`code:` links `{t}`, but") and re.search(m, msg), msg


@pytest.mark.criterion("AC-47")
def test_lint_g_t3_fails_a_current_decisions_code_link_that_no_longer_resolves(eng):
    gone, rid = dec(eng, "Superseded"), dec(eng)  # the replaced decision is the older (CE-315)
    eng.link(rid, "src/mod.py::Store.lint", **W)
    eng.link(rid, "src/mod.py", **W)
    eng.link(gone, "src/mod.py::Store", **W)
    eng.supersede(gone, rid, **W)
    t3 = lambda: [f"{f.path}: {f.message}" for f in eng.lint() if f.guard == "G-T3"]
    assert t3() == []
    path = eng.store.find(rid).relative_to(eng.root).as_posix()
    (eng.root / "src" / "mod.py").write_text("class Store:\n    def check(self):\n        pass\n", encoding="utf-8")
    assert t3() == [f"{path}: `code:` links `src/mod.py::Store.lint`, but `src/mod.py` has no `lint`"]
    (eng.root / "src" / "mod.py").unlink()
    assert t3() == [  # the superseded decision's link to the same file is history, so it is not red
        f"{path}: `code:` links `src/mod.py::Store.lint`, but `src/mod.py` does not exist (case-exact)",
        f"{path}: `code:` links `src/mod.py`, but `src/mod.py` does not exist (case-exact)",
    ]


@pytest.mark.criterion("AC-40")
def test_link_infers_tasks_and_code_and_checks_the_target_exists(eng):
    rid, tid = dec(eng), eng.new("task", "T", **W).id
    outside(eng)
    sid = eng.record_new("story", "A story", "words", {"actor": "owner"}, **W).id
    eng.link(rid, tid, **W)
    eng.link(rid, "src/mod.py::Store.lint", **W)
    eng.link(rid, sid, "creates", **W)
    eng.link(rid, "AC-7", "amends", **W)  # a criterion: a table row of the [working] criteria file
    d = eng.store.get(rid).doc
    assert (d.get("tasks"), d.get("code"), d.get("creates"), d.get("amends")) == ([tid], ["src/mod.py::Store.lint"], [sid], ["AC-7"])
    for target, rel, match in [
        ("CE-99", "", "no record CE-99"),
        ("US-9", "retires", "no record US-9"),
        ("src/Mod.py", "", "case-exact"),
        ("src/mod.py::Missing", "", "has no `Missing`"),
        *[(t, "code", m) for t, m in NO_CODE],
        ("AC-3", "", "pass --rel"),
        ("AC-999", "creates", "not a record or a criterion in criteria.md"),
        ("AC-8", "amends", "not a record or a criterion"),  # named in prose, not a table row
        ("ZZ-404", "refs", "not a record or a criterion"),  # no record kind has this prefix
        ("D-404", "refs", "no record D-404"),
        (tid, "", "already has"),
        ("x", "supersedes", "not a link this operation writes"),
    ]:
        with pytest.raises(Refusal, match=match):
            eng.link(rid, target, rel, **W)


@pytest.mark.criterion("AC-54")
def test_relink_moves_a_code_link_in_place_and_logs_relink(eng):
    rid = dec(eng)
    eng.link(rid, "src/mod.py", **W)
    eng.link(rid, "src/mod.py::Store.lint", **W)
    eng.link(rid, "src/mod.py::Store", **W)
    sha = eng.store.get(rid).doc.get("body_sha")
    (eng.root / "src" / "store.py").write_text("class Store:\n    def check(self):\n        pass\n", encoding="utf-8")
    assert eng.relink(rid, "src/mod.py::Store.lint", "src/store.py::Store.check", **W) == f"{rid}: code src/mod.py::Store.lint -> src/store.py::Store.check"
    d = eng.store.get(rid).doc
    assert d.get("code") == ["src/mod.py", "src/store.py::Store.check", "src/mod.py::Store"]  # in place, order kept
    assert d.get("body_sha") == sha
    assert [(o["op"], o["id"], o["fields"], o["session"], o["actor"]) for o in ops(eng)[-1:]] == [("relink", rid, ["code"], S, ACTOR)]
    eng.relink(rid, "src/mod.py::Store", "src/store.py::Store.check", **W)  # onto a link it already has: kept once
    assert eng.store.get(rid).doc.get("code") == ["src/mod.py", "src/store.py::Store.check"]
    assert eng.store.lint() == []


@pytest.mark.criterion("AC-54")
def test_the_g_t3_remedy_for_a_moved_code_link_is_a_relink_that_turns_it_green(eng):
    rid = dec(eng)
    eng.link(rid, "src/mod.py::Store.lint", **W)
    (eng.root / "src" / "store.py").write_text("class Store:\n    def lint(self):\n        pass\n", encoding="utf-8")
    (eng.root / "src" / "mod.py").unlink()
    [red] = [f for f in eng.lint() if f.guard == "G-T3"]
    cmd = re.search(r"`decision relink ([^`]*)`", red.remedy).group(1).replace("<file::symbol>", "src/store.py::Store.lint").split()
    assert cmd[:2] == [rid, "src/mod.py::Store.lint"]
    assert "decision supersede" in red.remedy and "hand-edit" in red.remedy
    assert main(["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "relink", *cmd]) == 0
    assert [f for f in eng.lint() if f.guard == "G-T3"] == []


@pytest.mark.criterion("AC-54")
def test_relink_refuses_writing_nothing_unless_it_moves_an_existing_code_link_of_a_current_decision_to_code_that_exists(eng):
    rid, gone, new, other, tid = dec(eng), dec(eng, "Old"), dec(eng, "New"), dec(eng, "Also new"), eng.new("task", "T", **W).id
    outside(eng)
    eng.link(rid, "src/mod.py::Store", **W)
    eng.link(rid, tid, **W)
    eng.link(gone, "src/mod.py::Store", **W)
    eng.supersede(gone, new, **W)

    before = {i: eng.store.get(i).path.read_bytes() for i in (rid, gone)}
    n_ops = len(ops(eng))
    for who, old, target, match in [
        (rid, "src/mod.py::Store", "src/mod.py::Store", "the same"),
        (rid, "src/mod.py::Store", "src/Mod.py::Store", "case-exact"),
        (rid, "src/mod.py::Store", "src/mod.py::Missing", "has no `Missing`"),
        *[(rid, "src/mod.py::Store", t, m) for t, m in NO_CODE],
        (rid, "src/mod.py::Other", "src/mod.py::Store.lint", "has no `code:` link"),
        (rid, tid, "src/mod.py::Store.lint", f"in `tasks`, not `code`"),
        (gone, "src/mod.py::Store", "src/mod.py::Store.lint", f"superseded.*`decision link {new} src/mod.py::Store.lint`"),
        (tid, "src/mod.py::Store", "src/mod.py::Store.lint", "not a decision"),
    ]:
        with pytest.raises(Refusal, match=match):
            eng.relink(who, old, target, **W)
    assert {i: eng.store.get(i).path.read_bytes() for i in (rid, gone)} == before
    assert len(ops(eng)) == n_ops
    argv = ["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "relink", rid]
    assert main([*argv, "src/mod.py::Other", "src/mod.py::Store.lint"]) == 2  # a refusal exits 2


@pytest.mark.criterion("AC-40")
def test_link_refuses_a_criterion_id_when_no_criteria_file_is_set(tmp_path):
    cfg = {**CONFIG, "working": {k: v for k, v in CONFIG["working"].items() if k != "criteria"}}
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (tmp_path / "criteria.md").write_text("| id | criterion | from | status |\n|---|---|---|---|\n| AC-7 | a criterion | US-1 | planned |\n", encoding="utf-8")
    e = Engine(tmp_path)
    rid = dec(e)
    with pytest.raises(Refusal, match=r"no `\[working\] criteria` file"):
        e.link(rid, "AC-7", "amends", **W)
    assert e.store.get(rid).doc.get("amends") is None


@pytest.mark.criterion("AC-40")
def test_why_lists_exactly_the_decisions_that_link_a_target_with_the_field(eng):
    a, b, c = dec(eng, "Uses the lint"), dec(eng, "Uses the file"), dec(eng, "Unrelated")
    tid = eng.new("task", "T", **W).id
    eng.link(a, "src/mod.py::Store.lint", **W)
    eng.link(b, "src/mod.py", **W)
    eng.link(b, tid, **W)
    rows = eng.why("src/mod.py::Store.lint")
    assert [r.split()[0] for r in rows] == [a, b] and all(r.endswith("via code") for r in rows)
    assert [r.split()[0] for r in eng.why("src/mod.py")] == [a, b]  # a file covers its symbols
    assert [r.split()[0] for r in eng.why(tid)] == [b] and eng.why(tid)[0].endswith("via tasks")
    assert eng.why("CE-404") == [] and c not in " ".join(eng.why("src/mod.py"))


@pytest.mark.criterion("AC-40")
def test_find_filters_by_status_tag_link_and_text_and_show_gives_one_section(eng):
    a = dec(eng, "Alpha", tags="[records]")
    b = dec(eng, "Beta", body="Mentions the zebra.\n", status="PROVISIONAL", tags="[records, ops]")
    eng.amend(b, "widened later", speaker="owner", **W)
    ids = lambda rows: [r.split()[0] for r in rows]  # noqa: E731
    assert ids(eng.find(status="provisional")) == [b]
    assert ids(eng.find(tag="records")) == [a, b] and ids(eng.find(tag="ops")) == [b]
    assert ids(eng.find(text="ZEBRA")) == [b]
    eng.link(a, "src/mod.py", **W)
    assert ids(eng.find(links_to="src/mod.py::Store")) == [a]
    shown = eng.decision_show(b, "Amendments")
    assert shown.startswith(f"{b} · PROVISIONAL · Beta\n") and "widened later" in shown and "zebra" not in shown
    with pytest.raises(Refusal, match="no `## Nope`"):
        eng.decision_show(b, "Nope")


# -- the decision listing, printed on demand and never stored (CE-185) --------------------------


@pytest.mark.criterion("AC-41")
def test_the_listing_is_grouped_by_status_then_tag_and_no_decision_write_stores_an_index(eng):
    """`decision index` prints every decision from frontmatter, grouped by status in the kind's
    enum order, then by first tag with `untagged` last; no write (new, correct, supersede, an
    answer) stores an index file or logs an `index` line (CE-185, US-19)."""
    a = dec(eng, "Alpha", tags="[zeta, records]")
    b = dec(eng, "Beta", status="PROVISIONAL")
    c = dec(eng, "Gamma")
    eng.supersede(b, c, **W)
    eng.correct(a, "Monday", "sic", **W)
    q = eng.ask_new("Which?", body=ASK_BODY, **W)
    eng.ask_answer(q.id, "this one", title="Delta", **W)  # a decision made through another operation
    assert sorted(p.name for p in (eng.root / "decisions").iterdir()) == sorted(r.path.name for r in eng.store.heads("decision"))
    assert "index" not in {o["op"] for o in ops(eng)}
    text = eng.decision_index()
    assert text.startswith(D.INDEX_TITLE + "\n\n" + D.INDEX_NOTE)
    assert text.index("## BUILT") < text.index("## PROVISIONAL") < text.index("## SUPERSEDED")
    built = text[text.index("## BUILT") : text.index("## PROVISIONAL")]
    assert built.index("### zeta") < built.index("### untagged")  # by first tag; untagged last
    assert f"- [{b}](decisions/{b}-beta.md): Beta *(owner, 2026-10-12)*; superseded by {c}" in text  # links from the root
    assert "D-4" in text and "Delta" in text
    code, out = engine_ops.OPS["decision_index"].call(eng, engine_ops.Caller())
    assert (code, out) == (0, text.rstrip("\n")) and engine_ops.OPS["decision_index"].write is False
    assert eng.store.lint() == []


# -- the single-file log importer (FRAMEWORK §11.4) ----------------------------------------------

LOG = """# Decisions log

Newest first. Append-only.

## Built and rejected, or decided against evidence

| thing | standing verdict | written up under |
|---|---|---|
| `tool -x` for three papers | **rejected**: it interleaves the copies (2026-10-09) | D-3 |
| keeping two duplicates | **removed**: duplicates | D-1 |

## Entries

### D-4 -- the new way *(owner asked + agent, 2026-10-06)* -- **relaxes D-2**

> (owner, 2026-10-06: "start work on it")

- **What it is.** `mod.py::thing`.

### D-3 -- the gate is X *(agent, 2026-10-05)* -- **SUPERSEDED by D-4 (for X); the rest stands**

Body three.

#### a sub-heading inside an entry

More of three.

### D-2 — scope is narrow *(owner, brief added 2026-09-02)* -- **narrowed by D-4: allowed**

> "the owner's words"

### D-1 – the first *(owner, 2026-09-01; amended by evidence)*

Body one.

## Appendix

Not an entry.
"""


def write_log(eng, text=LOG):
    path = eng.root / "decisions-copy.md"
    path.write_text(text, encoding="utf-8")
    return path.name


@pytest.mark.criterion("AC-42")
def test_import_keeps_every_id_and_text_verbatim_stamped_with_links_both_ways(eng):
    out = eng.import_log(write_log(eng), **W)
    assert "\n" not in out and "4 entries (D-1..D-4, ids kept); 2 rejected rows as D-5..D-6; 3 heading notes" in out
    get = lambda i: eng.store.get(i).doc  # noqa: E731
    for rid, start in [("D-4", '> (owner, 2026-10-06: "start work on it")\n\n- **What it is.**'), ("D-3", "Body three.\n\n#### a sub-heading inside an entry\n\nMore of three."), ("D-1", "Body one.")]:
        assert okf.canonical(get(rid).body).startswith(start), rid
        assert okf.canonical(get(rid).body).strip("\n") in LOG  # a verbatim slice of the log
    assert okf.canonical(get("D-1").body) == "Body one.\n\n## Appendix\n\nNot an entry.\n"  # CE-98: the last entry runs to the end of the log, like every entry
    assert "not imported: lines 1-3 (before the first entry, from '# Decisions log'), line 12 (before the first entry, from '## Entries')" in out  # not the rejected table's lines: they are records
    d3, d4, d2, d1 = get("D-3"), get("D-4"), get("D-2"), get("D-1")
    assert (d3.get("decision_status"), d3.get("status"), d3.get("superseded_by")) == ("SUPERSEDED", "deprecated", eng.store.get("D-4").path.name)
    assert (d4.get("supersedes"), d4.get("relaxes"), d4.get("actor"), d4.get("decided")) == (["D-3"], ["D-2"], "owner asked + agent", dt.date(2026, 10, 6))
    assert d2.get("narrowed_by") == ["D-4"] and d2.get("attribution") == "owner, brief added 2026-09-02" and d2.get("title") == "scope is narrow"
    assert d1.get("attribution") == "owner, 2026-09-01; amended by evidence" and d1.get("decision_status") == "BUILT"
    assert "imported heading note: **SUPERSEDED by D-4 (for X); the rest stands**" in okf.get_section(d3.body, "Amendments")
    assert all(get(f"D-{n}").get("body_sha") == okf.body_sha(get(f"D-{n}").body) for n in range(1, 7))
    d5, d6 = get("D-5"), get("D-6")
    assert (d5.get("decision_status"), d5.get("decided"), d5.get("refs"), d5.get("actor")) == ("REJECTED", dt.date(2026, 10, 9), ["D-3"], "agent")
    assert "| `tool -x` for three papers | **rejected**: it interleaves the copies (2026-10-09) | D-3 |" in d5.body
    assert d6.get("decided") == dt.date(2026, 9, 1)  # no date in the row: the entry it names
    assert all(get(f"D-{n}").get("imported_from") == "decisions-copy.md" for n in range(1, 7))
    assert eng.store.lint() == []
    assert "## REJECTED" in eng.decision_index()


@pytest.mark.criterion("AC-42")
@pytest.mark.parametrize(
    "edit, match",
    [
        (("### D-1 – the first", "### X-2 – the first"), "entries D-2, X-2 would all become D-2"),
        (("### D-1 – the first", "### D-2 – the first"), "two entries D-2"),
        (("*(owner, 2026-09-01; amended by evidence)*", "(owner, 2026-09-01)"), "has no `\\*\\(actor, date\\)\\*`"),
        (("*(agent, 2026-10-05)*", "*(agent, yesterday)*"), "no YYYY-MM-DD date"),
        (("**relaxes D-2**", "**relaxes D-9**"), "links D-9"),
        (("| keeping two duplicates | **removed**: duplicates | D-1 |", "| keeping two | duplicates | **removed** | D-1 |"), "has 4 cells"),
        # CE-98: a heading the import cannot read refuses, naming its line; none folds into the entry above
        (("### D-1 – the first", "### D-1 FIX – the first"), "line 32: .* starts with D-1 but is not an entry heading"),
        (("### D-4 -- the new way", "### D-4a -- the new way"), "line 14: .* has the id D-4a, which has no number of its own"),
        (("*(agent, 2026-10-05)*", "*(2026-10-05)*"), "the heading of D-3 \\(line 20\\) has a date where the actor goes"),
        (("Body three.", "Body three.\n\n```python"), "line 24: a code fence '```python' is never closed"),
        (("More of three.", "More of three.\n\n## Amendments\n\n### D-1 FIX -- under D-3's amendments, so not D-1's"), "starts with D-1 but is not an entry heading"),
        (("More of three.", "More of three.\n\n### D-3 FIX -- its own id, but not under its own amendments"), "line 28: .* starts with D-3 but is not an entry heading"),
        (("*(agent, 2026-10-05)*", "*(, 2026-10-05)*"), "the heading of D-3 \\(line 20\\) names no actor"),
        (("*(agent, 2026-10-05)*", "*(agent, 2026-02-30)*"), "the heading of D-3 \\(line 20\\) has a date '2026-02-30' that is not a real day"),
        (("Body three.\n\n#### a sub-heading inside an entry\n\nMore of three.", "## Amendments\n\nOnly an amendment."), "D-3 \\(line 20\\) has no text under its heading"),
        # CE-98, 2026-10-19e: what the review found folding, cut or unstamped now refuses, naming its line
        (("*(agent, 2026-10-05)*", "*(made normative 2026-10-05)*"), "the heading of D-3 \\(line 20\\) has no comma between its actor and its date, so the actor would be 'made normative 2026-10-05'"),
        (("### D-3 -- the gate", " ### D-3 -- the gate"), "line 20: .* starts with D-3 but is not an entry heading"),
        (("### D-3 -- the gate", "###  D-3 -- the gate"), "line 20: .* starts with D-3 but is not an entry heading"),
        (("### D-3 -- the gate", "### **D-3** -- the gate"), "line 20: .* starts with D-3 but is not an entry heading"),
        (("### D-3 -- the gate", "### [D-3] -- the gate"), "line 20: .* starts with D-3 but is not an entry heading"),
        (("More of three.", "More of three.\n\n## Amendments\n\n- a fix\n\n## 3. More rules\n\nX must be Y."), "line 32: '## 3. More rules' comes after D-3's own `## Amendments` \\(line 28\\)"),
        (("More of three.", "More of three.\n\n```md\n## Amendments\n```"), "line 29: a `## Amendments` line inside a code fence or comment in D-3"),
        (("More of three.", "More of three.\n\n<!--\n## Amendments\n-->"), "line 29: a `## Amendments` line inside a code fence or comment in D-3"),
        (("Body three.", "Body three.\n\n<!-- a comment"), "line 24: an HTML comment '<!-- a comment' is never closed"),
        (("| keeping two duplicates | **removed**: duplicates | D-1 |", "| keeping two duplicates | **removed**: duplicates | D-1 |\n\n| other | table |\n|---|---|"), "line 12: a second table under `## Built and rejected"),
        (("More of three.", "More of three.\n\n## Amendments\n\n### D-3 -- FIX *(owner, 2026-10-06)*\n\nThe fix."), "line 30: .* is an entry heading for D-3 under D-3's own `## Amendments` \\(line 28\\)"),
        # CE-100: an entry-shaped heading at a level the import does not read refuses, naming its line
        (("#### a sub-heading inside an entry", "#### D-7 -- seven *(owner, 2026-07-24)*"), "line 24: .* is shaped like an entry heading for D-7 .* at level 4"),
        (("#### a sub-heading inside an entry", "###### **D-7** -- seven *(owner, 2026-07-24)*"), "line 24: .* entry heading for D-7 .* at level 6"),
        (("## Appendix", "## D-7 -- seven *(owner, 2026-07-24)*"), "line 36: .* is shaped like an entry heading for D-7 .* at level 2"),
        (("# Decisions log", "# D-7 -- seven *(owner, 2026-07-24)*"), "line 1: .* is shaped like an entry heading for D-7 .* at level 1"),
    ],
)
def test_import_is_all_or_nothing(eng, edit, match, tmp_path_factory):
    dec(eng, "Unrelated")  # D-1 exists already: the import refuses before writing anything
    before = sorted(p.name for p in (eng.root / "decisions").iterdir())
    with pytest.raises(Refusal, match="D-1 is already a record"):
        eng.import_log(write_log(eng), **W)
    assert sorted(p.name for p in (eng.root / "decisions").iterdir()) == before
    fresh = tmp_path_factory.mktemp("fresh")
    (fresh / "context.toml").write_text(_toml(CONFIG), encoding="utf-8")
    e = Engine(fresh)
    path = write_log(e, LOG.replace(*edit))
    with pytest.raises(Refusal, match=match):
        e.import_log(path, **W)
    assert not (fresh / "decisions").exists() and not (fresh / "ops.jsonl").exists()


def test_an_entry_shaped_heading_in_a_fence_or_comment_or_without_an_attribution_is_text(eng):
    text = LOG.replace("#### a sub-heading inside an entry", "#### D-7 is a sub-heading with no attribution\n\n```md\n#### D-8 -- in a fence *(owner, 2026-07-24)*\n```\n\n<!--\n## D-9 -- in a comment *(owner, 2026-07-24)*\n-->")
    eng.import_log(write_log(eng, text), **W)  # CE-100: none of these is shaped like an entry outside a fence or comment
    body = okf.canonical(eng.store.get("D-3").doc.body)
    assert "#### D-7 is a sub-heading" in body and "#### D-8 -- in a fence" in body and "## D-9 -- in a comment" in body


def test_the_dry_run_names_every_superseded_status_a_heading_note_set_before_it_is_final(deng):
    # CE-80: adhoc's D-27 note said SUPERSEDED where the owner meant narrowed; after the import no
    # operation undoes that, so the dry run names each one, by the note's entry, before the import
    text = LOG.replace("-- **relaxes D-2**", "-- **relaxes D-2; supersedes D-1**")
    dry = deng.import_log(write_log(deng, text), dry_run=True, **W)
    first = dry.splitlines()[0]
    assert "2 set SUPERSEDED from heading notes: D-3 (by D-4), D-1 (by D-4); no operation undoes that after the import" in first, first
    assert "reword that note in the copy (`narrowed by <id>`) before the import" in first
    assert "| D-3 | DEC-3 | SUPERSEDED (from a heading note: review before importing) |" in dry
    assert "| D-1 | DEC-1 | SUPERSEDED (from a heading note: review before importing) |" in dry
    assert "| D-2 | DEC-2 | BUILT | scope is narrow |" in dry  # narrowed, not replaced: not flagged
    # reworded in the copy as the note says, nothing is superseded and nothing is flagged
    calm = text.replace("**SUPERSEDED by D-4 (for X); the rest stands**", "**narrowed by D-4 (for X); the rest stands**").replace("; supersedes D-1**", "**")
    dry = deng.import_log(write_log(deng, calm), dry_run=True, **W)
    assert "SUPERSEDED" not in dry


@pytest.mark.criterion("AC-42")
def test_import_writes_nothing_when_a_later_record_breaks_the_schema(tmp_path):
    kinds = {**CONFIG["kinds"], "decision": {**CONFIG["kinds"]["decision"], "enums": {"decision_status": ["BUILT", "SUPERSEDED"]}}}
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "kinds": kinds}), encoding="utf-8")
    e = Engine(tmp_path)
    with pytest.raises(Refusal, match="decision_status 'REJECTED'"):
        e.import_log(write_log(e), **W)  # the entries are valid; the rejected rows, written last, are not
    assert not (tmp_path / "decisions").exists() and not (tmp_path / "ops.jsonl").exists()


@pytest.mark.criterion("AC-42")
def test_import_dry_run_writes_nothing_and_the_cli_runs_it(eng):
    path = write_log(eng)
    assert eng.import_log(path, dry_run=True, **W).startswith("dry run, nothing written: would import 4 entries")
    assert not (eng.root / "decisions").exists()
    files = lambda: sorted(p.relative_to(eng.root).as_posix() for p in eng.root.rglob("*"))  # noqa: E731
    before = files()
    assert main(["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "import", path, "--dry-run"]) == 0
    assert files() == before  # CE-98: not even the lock file the write ops' batch would create
    assert main(["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "import", path]) == 0
    assert len(list((eng.root / "decisions").glob("D-*.md"))) == 6


# -- CE-98: the import never loses text silently -------------------------------------------------

SHAPED = """# A log in groups

Intro, not an entry.

## 2026-10-02

### D-3 -- three *(owner, 2026-10-02)*

Body three.

## 1. An inner section

Inner text of three.

```bash
# a comment in a fence
### D-9 -- in a fence, so not an entry *(owner, 2026-01-01)*
```

```a span``` at a line's start opens no fence

<!--
### D-8 -- a draft in a comment, so not an entry *(owner, 2026-01-01)*
-->

## 2026-10-01

### D-2 -- two *(unrecorded, 2026-10-01)*

Body two.

## Amendments

### D-2 FIX (2026-10-03) -- folded under its parent's amendments

Fix text.

### D-1 -- one *(agent, 2026-09-30)*

Body one.

## 1. The last entry's own section

Its text.

## Amendments

### D-1 FIX -- under the last entry's own amendments

Fix of one.

## 2026-09
"""


@pytest.mark.criterion("AC-42")
def test_an_inner_heading_stays_in_its_entry_and_every_line_left_out_is_named(eng):
    parsed = D.parse_log(SHAPED)
    lines = SHAPED.split("\n")
    held = [lines[e.line - 1] for e in parsed.entries] + [ln for e in parsed.entries for ln in e.body.split("\n")]
    held += [ln for x in parsed.excluded for ln in lines[x.first - 1 : x.last]]
    assert sorted(ln for ln in held if ln.strip()) == sorted(ln for ln in lines if ln.strip())  # every line is somewhere
    out = eng.import_log(write_log(eng, SHAPED), **W)
    assert "\n" not in out and "1 with actor `unrecorded`" in out and "2 entries' own `## Amendments` kept" in out and "4 `#`/`## ` headings kept inside 3 entries" in out
    assert "not imported: lines 1-5 (before the first entry, from '# A log in groups'), 2 headings with no text of their own (lines 26, 52)" in out
    get = lambda i: eng.store.get(i).doc  # noqa: E731
    three = okf.canonical(get("D-3").body)
    assert three.startswith("Body three.\n\n## 1. An inner section\n\nInner text of three.\n\n```bash\n# a comment in a fence\n### D-9") and "2026-10-01" not in three
    assert "```a span``` at a line's start opens no fence\n\n<!--\n### D-8 -- a draft in a comment" in three
    d2 = get("D-2")
    assert okf.canonical(d2.body) == "Body two.\n" and d2.get("actor") == "unrecorded" and d2.get("decided") == dt.date(2026, 10, 1)
    assert "### D-2 FIX (2026-10-03)" in okf.get_section(d2.body, "Amendments") and "Fix text." in d2.body
    d1 = get("D-1")  # the last entry runs to the end of the log, like every entry: its own sections and `## Amendments` stay its
    assert okf.canonical(d1.body) == "Body one.\n\n## 1. The last entry's own section\n\nIts text.\n"
    assert "### D-1 FIX -- under the last entry's own amendments\n\nFix of one." in okf.get_section(d1.body, "Amendments") and "2026-09" not in d1.body
    assert {p.name.split("-")[1] for p in (eng.root / "decisions").glob("D-*.md")} == {"1", "2", "3"}  # no D-8 (in a comment), no D-9 (in a fence)
    assert eng.store.lint() == []


@pytest.mark.criterion("AC-42")
def test_a_rejected_table_inside_an_entry_stays_that_entrys_text(eng):
    text = "### D-2 -- two *(owner, 2026-10-02)*\n\nBody two.\n\n## 6. What was rejected\n\n| thing | verdict |\n|---|---|\n| x | **rejected** (2026-10-02) |\n\n### D-1 -- one *(owner, 2026-10-01)*\n\nBody one.\n"
    out = eng.import_log(write_log(eng, text), **W)
    assert out.startswith("imported 2 entries (D-1..D-2, ids kept); 1 `#`/`## ` headings kept inside 1 entries") and "rejected rows" not in out
    assert "## 6. What was rejected\n\n| thing | verdict |\n|---|---|\n| x | **rejected** (2026-10-02) |\n" in eng.store.get("D-2").doc.body


FENCED = """# Log

How to write a rejected table:

```md
## Rejected (example)

| thing | verdict |
|---|---|
| EXAMPLE | **rejected** (2026-01-01) |
```

### D-2 -- two *(owner, 2026-10-02)*

Body two.

### D-1 -- one *(owner, 2026-10-01)*

Body one.

## 6. What was rejected and why

| thing | verdict |
|---|---|
| y | **rejected** (2026-10-01) |

## 7. Consequences

Consequence text of one.
"""


@pytest.mark.criterion("AC-42")
def test_the_rejected_table_is_read_only_before_the_first_entry_and_outside_fences(eng):
    out = eng.import_log(write_log(eng, FENCED), **W)
    assert out.startswith("imported 2 entries (D-1..D-2, ids kept); 2 `#`/`## ` headings kept inside 1 entries") and "rejected rows" not in out
    assert "not imported: lines 1-11 (before the first entry, from '# Log')" in out
    assert {p.name.split("-")[1] for p in (eng.root / "decisions").glob("D-*.md")} == {"1", "2"}  # no REJECTED record
    assert okf.canonical(eng.store.get("D-1").doc.body) == "Body one.\n\n" + FENCED.split("Body one.\n\n")[1]  # the last entry's rejected section and all after it
    assert eng.store.lint() == []


@pytest.mark.criterion("AC-42")
def test_a_refusal_names_every_line_the_import_cannot_read_at_once_in_line_order(eng):
    text = LOG.replace("### D-4 -- the new way", "### D-4a -- the new way").replace("*(agent, 2026-10-05)*", "*(2026-10-05)*").replace("### D-1 – the first", "### D-1b – the first")
    with pytest.raises(Refusal) as r:
        eng.import_log(write_log(eng, text), **W)
    assert r.value.message.startswith("line 14: '### D-4a -- the new way")  # the first by line, not by the order found
    assert r.value.message.endswith("; 3 lines in all that the import cannot read: letter id x2 (lines 14, 32); date as actor x1 (line 20)")
    assert not (eng.root / "decisions").exists()


@pytest.mark.criterion("AC-42")
def test_the_dry_run_doc_names_each_line_left_out_and_each_heading_kept_inside_an_entry(eng):
    doc = eng.import_log(write_log(eng, SHAPED), dry_run=True, **W).split("then import:\n\n")[1]
    no_text = D.EMPTY_HEADING
    assert f"## Not imported\n\n- lines 1-5: before the first entry: '# A log in groups'\n- line 26: {no_text}: '## 2026-10-01'\n- line 52: {no_text}: '## 2026-09'\n" in doc
    assert "## Headings kept inside entries\n\n- line 11, in D-3: '## 1. An inner section'\n- line 32, in D-2: '## Amendments'\n- line 42, in D-1: \"## 1. The last entry's own section\"\n- line 46, in D-1: '## Amendments'\n" in doc



# -- CE-171: an entry-less log refuses saying why; sub-headings are listed; line numbers are the file's --

NO_ENTRIES = "# Log\n\n### 2026-10-06 -- the owner chose X\n\nBody.\n\n```md\n### in a fence\n```\n\n### Earlier notes\n\nMore.\n"


@pytest.mark.criterion("AC-42")
def test_an_import_of_a_log_with_no_entry_headings_refuses_naming_its_headings(eng):
    path = write_log(eng, NO_ENTRIES)
    for dry in (False, True):
        with pytest.raises(Refusal) as r:
            eng.import_log(path, dry_run=dry, **W)
        msg = r.value.message
        assert msg.startswith("the log has no `### <id> -- title *(actor, date)*` entries: none of its 2 `###` headings starts with an id and a dash")
        assert msg.endswith("(line 3: '### 2026-10-06 -- the owner chose X'; also line 11)")  # line 8 is in a fence: not named
        assert "line 8" not in msg and "### D-<n> -- <title> *(<actor>, <date>)*" in r.value.remedy
    assert main(["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "import", path]) == 2
    assert not (eng.root / "decisions").exists() and not (eng.root / "ops.jsonl").exists()
    with pytest.raises(Refusal) as r:
        eng.import_log(write_log(eng, "# Log\n\nJust prose.\n"), **W)
    assert r.value.message == "the log has no `### <id> -- title *(actor, date)*` entries: it has no `###` heading outside code fences and comments"
    many = "# Log\n\n" + "".join(f"### note {n}\n\n" for n in range(1, 12))
    with pytest.raises(Refusal) as r:
        eng.import_log(write_log(eng, many), **W)
    assert r.value.message.endswith("none of its 11 `###` headings starts with an id and a dash (line 3: '### note 1'; also lines 5, 7, 9, 11, 13, 15, 17, 19, ...)")


EDGES = "### D-1 -- one *(owner, 2026-10-01)*\n\nBody.\n\n####### seven\n###no-space\n\n    #### indented code\n\n   ###### three-space\n###\n\nEnd.\n"


@pytest.mark.criterion("AC-42")
def test_the_dry_run_doc_lists_each_sub_heading_kept_inside_an_entry(eng):
    dry = lambda text: eng.import_log(write_log(eng, text), dry_run=True, **W).split("then import:\n\n")[1]  # noqa: E731 (a dry run writes nothing)
    doc = dry(SHAPED)
    assert doc.endswith("## Sub-headings kept inside entries\n\n- line 34, in D-2: \"### D-2 FIX (2026-10-03) -- folded under its parent's amendments\"\n- line 48, in D-1: \"### D-1 FIX -- under the last entry's own amendments\"\n")
    assert "line 17" not in doc and "line 23" not in doc  # a `###` in a fence and in a comment is text, not a heading
    assert dry(LOG).endswith("## Sub-headings kept inside entries\n\n- line 24, in D-3: '#### a sub-heading inside an entry'\n")
    edges = "## Headings kept inside entries\n\n- none at `#` or `## `\n\n## Sub-headings kept inside entries\n\n- line 10, in D-1: '###### three-space'\n- line 11, in D-1: '###'\n"
    assert dry(EDGES).endswith(edges)  # not `#######`, `###no-space` or a 4-space-indented line: CommonMark reads none as a heading
    assert dry("### D-1 -- one *(owner, 2026-10-01)*\n\nBody.\n").endswith("## Headings kept inside entries\n\n- none at `#` or `## `\n\n## Sub-headings kept inside entries\n\n- none\n")
    out = eng.import_log(write_log(eng, SHAPED), **W)
    assert "4 `#`/`## ` headings kept inside 3 entries; 2 `###` to `######` headings kept inside 2 entries as text;" in out


@pytest.mark.criterion("AC-42")
def test_import_line_numbers_are_the_files_through_crlf_and_a_bom(eng):
    path = eng.root / "decisions-copy.md"
    path.write_bytes("﻿# Log\r\n\r\nIntro.\r\n\r\n### D-1 -- one *(owner, 2026-10-01)*\r\n\r\nBody.\r\n\r\n#### sub\r\n".encode("utf-8"))  # bytes: write_text would translate newlines on Windows
    dry = eng.import_log(path.name, dry_run=True, **W)
    assert "; not imported: lines 1-3 (before the first entry, from '# Log')" in dry.splitlines()[0]
    assert "- line 9, in D-1: '#### sub'\n" in dry and "Line numbers are those of decisions-copy.md, the file this import read." in dry
    eng.import_log(path.name, **W)
    body = eng.store.get("D-1").doc.body
    assert body.strip("\n") == "Body.\n\n#### sub" and "\r" not in body and "﻿" not in body


# -- DEC-37: an import renames to the framework's form, and each old id stays an alias --------------

DEC_CONFIG = {**CONFIG, "kinds": {**CONFIG["kinds"], "decision": {**CONFIG["kinds"]["decision"], "prefix": "DEC"}}}


@pytest.fixture
def deng(tmp_path):
    """A repo whose decision kind is DEC-n, adopting a log written as D-n (adhoc's case)."""
    (tmp_path / "context.toml").write_text(_toml(DEC_CONFIG), encoding="utf-8")
    (tmp_path / "criteria.md").write_text("| id | criterion | from | status |\n| --- | --- | --- | --- |\n| AC-7 | a criterion | US-1 | planned |\n", encoding="utf-8")
    return Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))


@pytest.mark.criterion("AC-42")
def test_import_renames_a_foreign_prefix_keeping_each_number_and_the_old_id_as_an_alias(deng):
    path = write_log(deng)
    dry = deng.import_log(path, dry_run=True, **W)
    assert not (deng.root / "decisions").exists()
    assert "| D-3 | DEC-3 | SUPERSEDED (from a heading note: review before importing) | the gate is X |" in dry and "| D-1 | DEC-1 | BUILT | the first |" in dry
    assert "| (rejected table row 1) | DEC-5 | REJECTED |" in dry  # no id in the log: a new number, no alias
    doc = dry.split("Save everything below this line as the id map's evidence doc, then import:\n\n")[1]
    assert doc.startswith("# Decision id map: decisions-copy.md into decisions\n\nFROZEN. ")  # a doc ready to save: a title and its liveness
    assert dry.splitlines()[0].endswith("review each and `decision set <id> --set decision_status=<status>` any that was parked, deferred or not built")
    out = deng.import_log(path, **W)
    assert "\n" not in out and "4 entries (D-1..D-4 as DEC-1..DEC-4, numbers kept, 4 old ids kept as aliases); 2 rejected rows as DEC-5..DEC-6" in out
    assert "3 set BUILT by default, as the log gives no status: review each" in out  # F22: the defaulted statuses are named, not silent
    get = lambda i: deng.store.get(i).doc  # noqa: E731
    assert [get(f"DEC-{n}").get("aliases") for n in range(1, 7)] == [["D-1"], ["D-2"], ["D-3"], ["D-4"], None, None]
    assert (get("DEC-3").get("superseded_by"), get("DEC-4").get("supersedes"), get("DEC-4").get("relaxes"), get("DEC-2").get("narrowed_by")) == (deng.store.get("DEC-4").path.name, ["DEC-3"], ["DEC-2"], ["DEC-4"])
    assert get("DEC-5").get("refs") == ["DEC-3"] and get("DEC-5").get("attribution").endswith("the reasoning is under DEC-3")
    assert "imported heading note: **SUPERSEDED by D-4 (for X); the rest stands**" in okf.get_section(get("DEC-3").body, "Amendments")  # history keeps the old id
    assert not list((deng.root / "decisions").glob("D-*.md"))
    assert deng.store.lint() == [] and G.ids(deng) == []


@pytest.mark.criterion("AC-42")
def test_a_reimport_refuses_an_old_id_already_imported_or_a_number_already_taken(deng):
    deng.import_log(write_log(deng), **W)
    before = sorted(p.name for p in (deng.root / "decisions").iterdir())
    with pytest.raises(Refusal, match="D-4 was imported already: it is an alias of DEC-4") as r:
        deng.import_log(write_log(deng), **W)
    assert "import a copy holding only them" in r.value.remedy
    # F21: the log gained D-5 by hand after the import, but DEC-5 is already a rejected row's record
    later = "### D-5 -- written by hand after the import *(owner, 2026-10-13)*\n\nNew words.\n"
    with pytest.raises(Refusal, match="D-5 would become DEC-5, which is already a record") as r:
        deng.import_log(write_log(deng, later), **W)
    assert "record new decision ... --set aliases=[<old id>]" in r.value.remedy
    assert sorted(p.name for p in (deng.root / "decisions").iterdir()) == before
    rid = deng.record_new("decision", "written by hand after the import", "New words.", {"actor": "owner", "decision_status": "BUILT", "aliases": "[D-5]"}, **W).id
    assert rid == "DEC-7" and deng.decision_show("D-5").startswith("D-5 is an alias of DEC-7\nDEC-7 · BUILT")


@pytest.mark.criterion("AC-40")
def test_show_why_link_and_supersede_resolve_an_alias_and_say_which_record_it_named(deng):
    deng.import_log(write_log(deng, LOG.replace("(owner asked + agent, 2026-10-06)", "(owner, 2026-10-06)")), **W)  # D-4 replaces the owner's D-1 below
    task = deng.new("task", "Estimate the activity", **W).id
    assert deng.set(task, {"aliases": "[1h, est-activity]"}, **W) == f"{task}: set aliases"
    assert deng.show("1h").startswith(f"1h is an alias of {task}\n{task} · LATER · open · Estimate the activity\naliases: 1h, est-activity\n")
    assert deng.decision_show("D-3").startswith("D-3 is an alias of DEC-3\nDEC-3 · SUPERSEDED · the gate is X\n")
    assert "aliases: D-3\n" in deng.decision_show("DEC-3")
    assert deng.link("D-1", "est-activity", **W) == f"DEC-1: tasks + {task} (D-1 is an alias of DEC-1) (est-activity is an alias of {task})"
    assert deng.store.get("DEC-1").doc.get("tasks") == [task]  # the live id is written, never the alias
    assert deng.why("1h") == [f"1h is an alias of {task}", f"{deng._row(deng.store.get('DEC-1'))}  via tasks"]
    assert deng.why("D-2")[0] == "D-2 is an alias of DEC-2" and "DEC-4" in deng.why("D-2")[1]
    assert deng.why("AC-7") == []  # a criterion is taken as given
    assert deng.supersede("D-1", "D-4", **W).endswith("(D-1 is an alias of DEC-1) (D-4 is an alias of DEC-4)")
    assert "DEC-2" in [ln.split()[0] for ln in deng.find("D-2")]  # its title and text never say D-2: find's text searches aliases too
    with pytest.raises(Refusal, match="no record Q9: it is not an id of a configured series"):
        deng.show("Q9")
    assert main(["--root", str(deng.root), "task", "show", "est-activity"]) == 0


@pytest.mark.criterion("AC-40")
def test_the_mcp_operations_resolve_an_alias(deng):
    deng.import_log(write_log(deng), **W)
    c = engine_ops.Caller(S, ACTOR)
    assert engine_ops.OPS["decision_show"].call(deng, c, id="D-4")[1].startswith("D-4 is an alias of DEC-4\n")
    assert engine_ops.OPS["why"].call(deng, c, target="D-3")[1].startswith("D-3 is an alias of DEC-3\n")


def _hand_alias(e, rid, aliases):
    """Write `aliases:` into a record's frontmatter by hand, as an editor would, past the engine's checks."""
    path = e.store.find(rid)
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(f"id: {rid}\n", f"id: {rid}\naliases: {aliases}\n", 1), encoding="utf-8", newline="\n")


@pytest.mark.parametrize(
    "aliases, match",
    [
        ("[CE-1]", "lists its own id CE-1 as an alias"),
        ("[ce-1]", "lists its own id ce-1 as an alias"),
        ("[DEC-9]", "has alias DEC-9, which reads as an id of the decision series"),
        ("[CE-7]", "has alias CE-7, which reads as an id of the task series"),
        ("[dec-3]", "has alias dec-3, which reads as an id of the decision series"),  # case aside
        ("[CE-014]", "has alias CE-014, which reads as an id of the task series"),  # leading zeros aside
        ("[AC-7]", "has alias AC-7, which reads as a criterion id"),  # a criterion row
        ("[AC-99]", "has alias AC-99, which reads as a criterion id"),  # the criteria's series, before the row exists
        ("[2h, 2h]", "lists alias 2h twice"),
        ("[2h, 2H]", "lists alias 2H twice"),
        ("[two words]", "has alias 'two words', which is not one word"),
        ("[a/b]", "has alias 'a/b', which is not one word"),
        ("[D‐27]", "which is not one word of printable ASCII"),  # a look-alike hyphen
        ("[1h]", "has alias 1h, which CE-2 also carries"),
        ("[1H]", "has alias 1H, which CE-2 also carries"),
    ],
)
def test_every_write_and_lint_g_d2_refuse_an_alias_that_does_not_name_one_record(deng, aliases, match):
    deng.new("task", "First", **W)
    deng.new("task", "Second", **W)
    deng.set("CE-2", {"aliases": "[1h]"}, **W)
    before = deng.store.find("CE-1").read_bytes()
    with pytest.raises(Refusal, match=match):
        deng.set("CE-1", {"aliases": aliases}, **W)
    assert deng.store.find("CE-1").read_bytes() == before and G.ids(deng) == []
    _hand_alias(deng, "CE-1", aliases)
    assert any(f.guard == "G-D2" and re.search(match, f.message) and f.path.startswith("tasks/CE-1") for f in G.ids(deng)), G.ids(deng)


def test_an_alias_two_records_carry_is_refused_on_lookup_and_a_decision_keeps_its_aliases(deng):
    deng.import_log(write_log(deng), **W)
    deng.new("task", "First", **W)
    _hand_alias(deng, "CE-1", "[D-2]")  # by hand: every write refuses it (above)
    with pytest.raises(Refusal, match=r"D-2 is an alias of 2 records \((DEC-2, CE-1|CE-1, DEC-2)\)"):
        deng.decision_show("D-2")
    with pytest.raises(Refusal, match="`decision set` does not change a decision's `aliases`"):
        deng.decision_set("DEC-1", {"aliases": "[D-01]"}, **W)
    with pytest.raises(Refusal, match="has alias D-3, which DEC-3 also carries"):
        deng.record_new("decision", "A copy", "Words.", {"actor": "owner", "decision_status": "BUILT", "aliases": "[D-3]"}, **W)


def test_task_new_and_ask_new_keep_an_imported_number(deng):
    assert deng.ask_new("Which way?", body=ASK_BODY, rid="ASK-8", **W).id == "ASK-8"  # Q8 keeps its number
    assert deng.ask_new("And then?", body=ASK_BODY, **W).id == "ASK-9"
    with pytest.raises(Refusal, match="ASK-8 is already in use"):
        deng.ask_new("Again", body=ASK_BODY, rid="ASK-8", **W)
    with pytest.raises(Refusal, match="CE-3 is not an id of the question series"):
        deng.ask_new("Wrong series", body=ASK_BODY, rid="CE-3", **W)
    assert main(["--root", str(deng.root), "--session", S, "--actor", ACTOR, "task", "new", "Kept", "--id", "CE-14"]) == 0
    assert deng.store.find("CE-14").name.startswith("CE-14-kept")
    for bad, want in (("CE-014", "give CE-14: no leading zeros"), ("CE-0", "give CE-n, n from 1")):
        with pytest.raises(Refusal, match=want):
            deng.new("task", "Padded", rid=bad, **W)
    deng.store.find("CE-14").unlink()  # the file is gone, but the op log shows CE-14 was created
    with pytest.raises(Refusal, match=r"CE-14 is already in use \(the op log shows it was created before\)"):
        deng.new("task", "Again", rid="CE-14", **W)


# -- the design review's findings (CE-74) ----------------------------------------------------------


def test_a_write_that_leaves_aliases_alone_is_not_refused_for_a_clash_made_elsewhere(deng):
    deng.new("task", "First", **W)
    deng.new("task", "Second", **W)
    deng.set("CE-1", {"aliases": "[1h]"}, **W)
    _hand_alias(deng, "CE-2", "[1h]")  # by hand, on the other record: lint is red, and says so
    assert deng.set("CE-1", {"brief": "still writable"}, **W) == "CE-1: set brief"
    assert any(f.guard == "G-D2" and "1h" in f.message for f in G.ids(deng))
    with pytest.raises(Refusal, match="which CE-2 also carries"):
        deng.set("CE-1", {"aliases": "[1h, 1i]"}, **W)  # a write that sets aliases is checked


def test_setting_aliases_names_the_ones_it_drops(deng):
    deng.new("task", "First", **W)
    deng.set("CE-1", {"aliases": "[1h, est-activity]"}, **W)
    assert deng.set("CE-1", {"aliases": "1h"}, **W) == "CE-1: set aliases; dropped alias est-activity, which no longer resolves"
    assert deng.set("CE-1", {}, unset=("aliases",), **W) == "CE-1: set aliases; dropped alias 1h, which no longer resolves"


@pytest.mark.criterion("AC-40")
def test_find_links_to_resolves_an_alias_and_a_refusal_names_the_alias_it_followed(deng):
    deng.import_log(write_log(deng), **W)
    via_alias = deng.find(links_to="D-3")
    assert via_alias[0] == "D-3 is an alias of DEC-3" and via_alias[1:] == deng.find(links_to="DEC-3") != []
    assert deng.find(links_to="D-1")[0] == "D-1 is an alias of DEC-1"
    deng.new("task", "First", **W)
    deng.set("CE-1", {"aliases": "[1h]"}, **W)
    with pytest.raises(Refusal, match="1h is an alias of CE-1, which is not a decision") as r:
        deng.decision_show("1h")
    assert "`task show 1h` shows it" in r.value.remedy


@pytest.mark.criterion("AC-42")
def test_a_reimport_refuses_a_rejected_row_already_imported(deng):
    deng.import_log(write_log(deng), **W)
    later = LOG.split("## Entries")[0] + "## Entries\n\n### D-9 -- added later *(owner, 2026-10-13)*\n\nNew words.\n"
    before = sorted(p.name for p in (deng.root / "decisions").iterdir())
    with pytest.raises(Refusal, match=r"the rejected row '`tool -x` for three papers' was imported already, as DEC-5") as r:
        deng.import_log(write_log(deng, later), **W)
    assert "drop the `## Built and rejected, or decided against evidence` table from the copy" in r.value.remedy
    assert sorted(p.name for p in (deng.root / "decisions").iterdir()) == before


@pytest.mark.criterion("AC-42")
@pytest.mark.parametrize(
    "edit, match",
    [
        (("D-", "US-"), "the log's entry US-4 would become DEC-4, whose old id US-4, which reads as an id of the story series"),  # a kind's prefix here
        (("### D-1 ", "### DEC-01 "), "the log's entry DEC-01 is in the kind's own prefix but not written as the engine writes it"),
    ],
)
def test_the_dry_run_refuses_what_the_import_would(deng, edit, match):
    path = write_log(deng, LOG.replace(*edit))
    for dry in (True, False):
        with pytest.raises(Refusal, match=match):
            deng.import_log(path, dry_run=dry, **W)
    assert not (deng.root / "decisions").exists()


def test_an_import_names_another_kinds_record_carrying_an_old_id(deng):
    deng.new("task", "First", **W)
    deng.set("CE-1", {"aliases": "[D-4]"}, **W)
    with pytest.raises(Refusal, match="D-4 is already an alias of CE-1"):
        deng.import_log(write_log(deng), **W)


# -- CE-76: `decision find <text>` (adhoc dry run F24) ---------------------------------------------


@pytest.mark.criterion("AC-40")
def test_decision_find_takes_its_text_as_a_positional_argument(eng, capsys):
    dec(eng, "Meet on Monday")
    dec(eng, "Something else", body="Unrelated words.\n")
    root = ["--root", str(eng.root)]
    assert main([*root, "decision", "find", "monday"]) == 0
    positional = capsys.readouterr().out
    assert main([*root, "decision", "find", "--text", "monday"]) == 0
    assert positional == capsys.readouterr().out and positional.split()[0] == "D-1" and "D-2" not in positional
    assert main([*root, "decision", "find", "monday", "--text", "monday"]) == 0  # the same text twice is one text
    capsys.readouterr()
    assert main([*root, "decision", "find", "monday", "--text", "tuesday"]) == 2
    assert "two search texts" in capsys.readouterr().err


# -- rulings made on the owner's delegation (CE-113, G-I3) ---------------------------------------

OWNER_DELEGATES = "You decide which index layout; I trust your call."
RULING = "Layout B: one line per decision, grouped by status.\n\nThe coordinator records it after verification.\n"


def delegated(e, body=None, **fields):
    """A ruling made on the owner's delegation, recorded through `record new`."""
    text = body if body is not None else f'Owner, delegating: *"{OWNER_DELEGATES}"*\n\n## Ruling\n\n{RULING}'
    return e.record_new("decision", "Layout B", text, {"actor": "owner asked", "decision_status": "PROVISIONAL", "ruled_by": "claude-code/fable", **fields}, **W).id


def g_i3(e):
    return [f for f in e.lint() if f.guard == "G-I3"]


@pytest.mark.criterion("AC-98")
def test_ask_answer_records_a_delegated_ruling_apart_from_the_owners_words(eng, capsys, tmp_path):
    """CE-113: with `ruling` and `ruled_by`, `ask answer` quotes only the owner's delegating words, puts
    the ruling under `## Ruling` outside the quote, stamps `actor: owner asked` with `ruled_by`, and says
    so on the question and in the index; lint stays green."""
    q = eng.ask_new("Which index layout?", body=ASK_BODY, **W)
    out = eng.ask_answer(q.id, OWNER_DELEGATES, title="Layout B", ruling=RULING, ruled_by="claude-code/fable", **W)
    assert out.startswith(f"{q.id}: answered as D-1 (ruled by claude-code/fable on the owner's delegation; actor: owner asked), closed")
    d = eng.store.get("D-1").doc
    assert (d.get("actor"), d.get("ruled_by"), d.get("answers")) == ("owner asked", "claude-code/fable", q.id)
    quote, ruling = d.body.split("\n## Ruling\n", 1)
    assert quote.lstrip("\n") == f'Owner, answering {q.id} by delegating the ruling to claude-code/fable: *"{OWNER_DELEGATES}"*\n'
    assert "Layout B: one line" not in quote and "Layout B: one line per decision" in ruling and '*"' not in ruling
    assert "on the owner's delegation; only the quote above is the owner's words" in ruling
    qd = eng.store.get(q.id).doc
    assert dict(qd.get("answered"))["ruled_by"] == "claude-code/fable" and qd.get("state") == "closed"
    assert "answered on the owner's delegation, ruled by claude-code/fable: D-1" in qd.body
    assert "*(owner asked, ruled by claude-code/fable, 2026-10-12)*" in eng.decision_index()
    assert eng.store.lint() == [] and g_i3(eng) == []
    # the owner's own answer is unchanged: `actor: owner`, no `ruled_by`, no `## Ruling`
    q2 = eng.ask_new("Red or blue?", body=ASK_BODY, **W)
    eng.ask_answer(q2.id, "blue", title="Blue", **W)
    d2 = eng.store.get("D-2").doc
    assert (d2.get("actor"), "ruled_by" in d2.data, "## Ruling" in d2.body) == ("owner", False, False)
    # the CLI: --ruling-file and --ruled-by
    (tmp_path / "words.md").write_text("Pick one yourself.\n", encoding="utf-8")
    (tmp_path / "ruling.md").write_text("Green.\n", encoding="utf-8")
    q3 = eng.ask_new("Which shade?", body=ASK_BODY, **W)
    root = ["--root", str(eng.root), "--session", S, "--actor", ACTOR]
    assert main([*root, "ask", "answer", q3.id, "--file", str(tmp_path / "words.md"), "--title", "Green", "--ruling-file", str(tmp_path / "ruling.md"), "--ruled-by", "claude-code/opus"]) == 0, capsys.readouterr().err
    d3 = eng.store.get("D-3").doc
    assert (d3.get("actor"), d3.get("ruled_by")) == ("owner asked", "claude-code/opus") and d3.body.endswith("\n\nGreen.\n") and '*"Pick one yourself."*' in d3.body


@pytest.mark.criterion("AC-98")
@pytest.mark.parametrize(
    "words, kw, match",
    [
        (OWNER_DELEGATES, {"ruling": RULING}, "a ruling without `ruled_by`"),
        (OWNER_DELEGATES, {"ruled_by": "claude-code/fable"}, "`ruled_by` without a ruling"),
        (OWNER_DELEGATES, {"ruling": RULING, "ruled_by": "owner"}, "`ruled_by: owner`"),
        (f"I said so.\n\n## Ruling\n\n{RULING}", {}, "has a `## Ruling` section but no `ruled_by`"),
    ],
    ids=["ruling-alone", "ruled_by-alone", "ruled_by-owner", "heading-in-words"],
)
def test_ask_answer_refuses_a_ruling_it_cannot_tell_apart_from_the_owners_words(eng, words, kw, match):
    q = eng.ask_new("Which index layout?", body=ASK_BODY, **W)
    before = eng.store.get(q.id).path.read_bytes()
    with pytest.raises(Refusal, match=re.escape(match)):
        eng.ask_answer(q.id, words, title="Layout B", **kw, **W)
    assert eng.store.get(q.id).path.read_bytes() == before and not list(eng.store.records("decision"))


@pytest.mark.criterion("AC-99")
@pytest.mark.parametrize(
    "body, fields, match",
    [
        (None, {"actor": "owner"}, "stamped `actor: owner`"),
        (None, {"actor": "human:avery"}, "stamped `actor: human:avery`"),
        (None, {"ruled_by": "owner"}, "`ruled_by: owner`"),
        (None, {"ruled_by": ""}, "a blank `ruled_by`"),
        (f'Owner, delegating: *"{OWNER_DELEGATES}"*\n\n{RULING}', {}, "no `## Ruling` section"),
        (f"## Ruling\n\n{RULING}", {}, "nothing above `## Ruling`"),
        (f'Owner, delegating: *"{OWNER_DELEGATES}"*\n\n## Ruling\n\n', {}, "an empty `## Ruling` section"),
    ],
    ids=["actor-owner", "actor-human", "ruled_by-owner", "ruled_by-blank", "no-ruling-section", "nothing-above", "empty-ruling"],
)
def test_record_new_refuses_a_delegated_ruling_stamped_as_the_owners_or_mixed_into_their_words(eng, body, fields, match):
    with pytest.raises(Refusal, match=re.escape(match)) as got:
        delegated(eng, body=body, **fields)
    assert "ruled_by=<who ruled>" in got.value.remedy and "## Ruling" in got.value.remedy
    assert not list(eng.store.records("decision"))


@pytest.mark.criterion("AC-99")
def test_record_new_refuses_a_ruling_section_with_no_ruled_by_and_takes_a_well_formed_delegated_ruling(eng):
    with pytest.raises(Refusal, match=re.escape("has a `## Ruling` section but no `ruled_by`")):
        dec(eng, body=f'Owner: *"{OWNER_DELEGATES}"*\n\n## Ruling\n\n{RULING}')
    assert not list(eng.store.records("decision"))
    rid = delegated(eng)
    d = eng.store.get(rid).doc
    assert (d.get("actor"), d.get("ruled_by")) == ("owner asked", "claude-code/fable") and d.get("body_sha")
    eng.amend(rid, "a line that says ## Ruling under Amendments is not read", speaker="owner", **W)  # only the text above ## Amendments counts
    own = dec(eng)  # the owner's own decision: a `## Ruling` heading under its Amendments is not its text
    eng.amend(own, "the owner added a note", speaker="owner", **W)
    path = eng.store.get(own).path
    path.write_bytes(path.read_bytes() + b"\n## Ruling\n\nquoted in an amendment, not read\n")
    assert eng.store.lint() == [] and g_i3(eng) == []


@pytest.mark.criterion("AC-100")
def test_lint_g_i3_fails_a_hand_edited_delegated_ruling_and_its_remedy_clears_it(eng):
    """G-I3: the frontmatter is not covered by body_sha, so a hand edit that stamps a delegated
    ruling as the owner's, blanks or drops its `ruled_by`, or names `ruled_by` on a decision with no
    `## Ruling`, is lint's to catch; a superseded decision is history and is not read."""
    rid = delegated(eng)
    path = eng.store.get(rid).path
    good = path.read_text(encoding="utf-8")
    for old, new, says in (("actor: owner asked", "actor: owner", "stamped `actor: owner`"),
                           ("ruled_by: claude-code/fable", "ruled_by: ''", "a blank `ruled_by`"),
                           ("ruled_by: claude-code/fable\n", "", "a `## Ruling` section but no `ruled_by`")):
        assert old in good
        path.write_text(good.replace(old, new), encoding="utf-8")
        got = g_i3(eng)
        assert [f.path for f in got] == [eng.store._rel(path)] and says in got[0].message, got
        assert f"decision supersede {rid} <new>" in got[0].remedy
    path.write_text(good, encoding="utf-8")
    assert g_i3(eng) == []
    own = dec(eng)  # the owner's own decision, then hand-marked as a delegated ruling
    p2 = eng.store.get(own).path
    mine = p2.read_text(encoding="utf-8")
    p2.write_text(mine.replace("actor: owner\n", "actor: owner asked\nruled_by: claude-code/fable\n"), encoding="utf-8")
    assert [f.message for f in g_i3(eng)] == [f"{own} names `ruled_by` but has no `## Ruling` section, so the ruling cannot be told from the owner's words"]
    p2.write_text(mine, encoding="utf-8")
    path.write_text(good.replace("actor: owner asked", "actor: owner"), encoding="utf-8")
    assert len(g_i3(eng)) == 1
    new = delegated(eng)  # the remedy: record it again, well formed, and supersede the broken one
    eng.supersede(rid, new, **W)
    assert g_i3(eng) == []


@pytest.mark.criterion("AC-106")
def test_lint_g_w4_fails_a_decision_whose_okf_status_disagrees_with_superseded(eng):
    """CE-137: a decision is `status: deprecated` exactly when it is SUPERSEDED (FRAMEWORK §9.3.1).
    A hand-set `status: deprecated` on a current decision hid it from G-I3 and the doc guards, which
    read a deprecated decision as history; G-W4 now compares the two keys. What `decision import`
    and `decision supersede` write passes."""
    def g_w4(e):
        return [f for f in e.lint() if f.guard == "G-W4"]

    eng.import_log(write_log(eng), **W)  # D-3 arrives SUPERSEDED (superseded before the import)
    assert eng.store.get("D-3").doc.get("status") == "deprecated" and g_w4(eng) == []
    rid = delegated(eng)
    new = dec(eng)
    eng.supersede("D-1", new, **W)
    assert g_w4(eng) == [] and g_i3(eng) == []
    path = eng.store.get(rid).path
    good = path.read_bytes()
    assert b"decision_status: PROVISIONAL\n" in good and b"\nstatus:" not in good
    # a current, broken delegated ruling hand-marked as history: G-I3 skips it, G-W4 does not
    path.write_bytes(good.replace(b"actor: owner asked", b"actor: owner").replace(b"decision_status: PROVISIONAL\n", b"decision_status: PROVISIONAL\nstatus: deprecated\n"))
    assert g_i3(eng) == []
    got = g_w4(eng)
    assert [(f.path, f.message) for f in got] == [(eng.store._rel(path), f"{rid} is `status: deprecated` but `decision_status: PROVISIONAL`, so a decision not superseded reads as history and the doc guards and G-I3 skip it")]
    assert f"decision supersede {rid} <new>" in got[0].remedy
    path.write_bytes(good.replace(b"actor: owner asked", b"actor: owner"))  # following the remedy: G-I3 sees it again
    assert g_w4(eng) == [] and len(g_i3(eng)) == 1
    path.write_bytes(good)
    old = eng.store.get("D-1").path  # a superseded decision whose derived status was dropped by hand
    was = old.read_bytes()
    assert b"status: deprecated\n" in was
    old.write_bytes(was.replace(b"status: deprecated\n", b"", 1))
    assert [f.message for f in g_w4(eng)] == ["D-1 is SUPERSEDED but its OKF `status` is None, not `deprecated`"]
    old.write_bytes(was)
    assert g_w4(eng) == []


@pytest.mark.criterion("AC-141")
@pytest.mark.parametrize("off", [[], ["G-W4"]], ids=["guards-on", "G-W4-off"])
@pytest.mark.parametrize(
    "fields, match",
    [
        ({"status": "deprecated"}, "`status`"),
        ({"status": "stable"}, "`status`"),
        ({"decision_status": "SUPERSEDED"}, "`decision_status: SUPERSEDED`"),
        ({"decision_status": "SUPERSEDED", "status": "deprecated"}, "`status`"),
    ],
    ids=["status-deprecated", "status-stable", "SUPERSEDED", "both"],
)
def test_record_new_refuses_a_decision_preset_as_superseded_or_with_a_status(tmp_path, fields, match, off):
    """CE-149: `record new decision --set status=...` or `--set decision_status=SUPERSEDED` created
    a stamped decision that G-W4 then failed. Only `decision supersede` writes those keys, with both
    links, so `record new` refuses them before any byte, with G-W4 switched off too, its remedy
    naming `decision supersede`; a decision that stands is still created."""
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "guards": {"off": off}}), encoding="utf-8")
    e = Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))
    with pytest.raises(Refusal, match=re.escape(f"would be created with {match}")) as got:
        e.record_new("decision", "Gone", WORDS, {"actor": "owner", "decision_status": "BUILT", **fields}, **W)
    assert "decision supersede <id> <new>" in got.value.remedy
    with pytest.raises(Refusal, match=re.escape(f"would be created with {match}")):
        e.record_new("decision", "Gone", WORDS, {"actor": "owner", "decision_status": "BUILT", **fields}, rid="D-9", **W)
    assert not list(e.store.records("decision")) and not (tmp_path / "decisions").exists()
    for status in ("BUILT", "PROVISIONAL", "DEFERRED", "REJECTED"):
        e.record_new("decision", status, WORDS, {"actor": "owner", "decision_status": status}, **W)
    assert len(list(e.store.records("decision"))) == 4 and [f for f in e.lint() if f.guard == "G-W4"] == []


@pytest.mark.criterion("AC-187")
@pytest.mark.parametrize("off", [[], ["G-D3"]], ids=["guards-on", "G-D3-off"])
@pytest.mark.parametrize(
    "fields, match",
    [
        ({"supersedes": "[D-1]"}, "`supersedes`"),
        ({"superseded_by": "[D-1]"}, "`superseded_by`"),
        ({"supersedes": "[D-1]", "superseded_by": "[D-2]"}, "`supersedes` and `superseded_by`"),
        ({"supersedes": "[]"}, "`supersedes`"),
    ],
    ids=["supersedes", "superseded_by", "both", "empty"],
)
def test_record_new_refuses_a_decision_given_a_supersede_link(tmp_path, fields, match, off):
    """CE-151: `record new decision --set supersedes=...` (or `superseded_by`) wrote a link on
    one side only, which G-D3 then failed; `decision supersede` is the one route that writes both
    sides. `record new` refuses either key before any byte, with G-D3 switched off too, its remedy
    naming `decision supersede`; the same decision without the key is still created."""
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "guards": {"off": off}}), encoding="utf-8")
    e = Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))
    base = {"actor": "owner", "decision_status": "BUILT"}
    with pytest.raises(Refusal, match=re.escape(f"would be created with {match}, which only `decision supersede` writes")) as got:
        e.record_new("decision", "Linked", WORDS, {**base, **fields}, **W)
    assert "decision supersede <old> <new>" in got.value.remedy
    with pytest.raises(Refusal, match=re.escape(f"would be created with {match}")):
        e.record_new("decision", "Linked", WORDS, {**base, **fields}, rid="D-9", **W)
    assert not list(e.store.records("decision")) and not (tmp_path / "decisions").exists()
    e.record_new("decision", "Unlinked", WORDS, base, **W)
    assert len(list(e.store.records("decision"))) == 1


@pytest.mark.criterion("AC-100")
def test_guards_off_g_i3_switches_off_the_lint_and_its_write_time_twins(tmp_path):
    """G-I3 is a guard `[guards] off` may name (config.py::LINT_IDS), and naming it switches off the
    lint and the refusals of `record new` and `ask answer` alike."""
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "guards": {"off": ["G-I3"]}}), encoding="utf-8")
    e = Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))
    rid = delegated(e, actor="owner")
    assert e.store.get(rid).doc.get("actor") == "owner" and g_i3(e) == []
    q = e.ask_new("Which layout?", body=ASK_BODY, **W)
    e.ask_answer(q.id, "I said so.\n\n## Ruling\n\nmine", title="Mine", **W)
    assert g_i3(e) == []


AMENDS = "Layout B.\n\n## Amendments\n\n- **2026-10-12 (owner):** a note that was never amended in\n"


@pytest.mark.criterion("AC-101")
@pytest.mark.parametrize(
    "body, fields, match, remedy",
    [
        (None, {"ruled_by": "Owner"}, "`ruled_by: Owner`", "ruled_by=<who ruled>` (never `owner`, in any case)"),
        (None, {"ruled_by": "OWNER"}, "`ruled_by: OWNER`", "ruled_by=<who ruled>` (never `owner`, in any case)"),
        (None, {"actor": "Owner"}, "stamped `actor: Owner`", "ruled_by=<who ruled>` (never `owner`, in any case)"),
        (None, {"actor": "Human:avery"}, "stamped `actor: Human:avery`", "ruled_by=<who ruled>` (never `owner`, in any case)"),
        (f'Owner, delegating: *"{OWNER_DELEGATES}"*\n\n## Ruling\n\n{AMENDS}', {}, "holds a `## Amendments` line", "record amend"),
    ],
    ids=["ruled_by-Owner", "ruled_by-OWNER", "actor-Owner", "actor-Human", "amendments-in-ruling"],
)
def test_record_new_refuses_the_owner_in_any_case_and_an_amendments_line_in_a_ruling(eng, body, fields, match, remedy):
    """CE-138: `owner` and `human:` name the owner whatever their case, and a `## Amendments` line
    in the text being recorded would put what follows it outside `body_sha`, reading as a later
    amendment; `record new` refuses both before any byte."""
    with pytest.raises(Refusal, match=re.escape(match)) as got:
        delegated(eng, body=body, **fields)
    assert remedy in got.value.remedy
    assert not list(eng.store.records("decision"))


@pytest.mark.criterion("AC-101")
@pytest.mark.parametrize(
    "words, kw, match, remedy",
    [
        (OWNER_DELEGATES, {"ruling": RULING, "ruled_by": "Owner"}, "`ruled_by: Owner`", "in any case"),
        (OWNER_DELEGATES, {"ruling": AMENDS, "ruled_by": "claude-code/fable"}, "holds a `## Amendments` line", "record amend"),
        (AMENDS, {}, "holds a `## Amendments` line", "record amend"),
    ],
    ids=["ruled_by-Owner", "amendments-in-ruling", "amendments-in-words"],
)
def test_ask_answer_refuses_the_owner_in_any_case_and_an_amendments_line(eng, words, kw, match, remedy):
    q = eng.ask_new("Which index layout?", body=ASK_BODY, **W)
    before = eng.store.get(q.id).path.read_bytes()
    with pytest.raises(Refusal, match=re.escape(match)) as got:
        eng.ask_answer(q.id, words, title="Layout B", **kw, **W)
    assert remedy in got.value.remedy
    assert eng.store.get(q.id).path.read_bytes() == before and not list(eng.store.records("decision"))


@pytest.mark.criterion("AC-140")
@pytest.mark.parametrize("off", [[], ["G-I3"]], ids=["guards-on", "G-I3-off"])
def test_an_amendments_line_is_refused_in_every_append_only_record_new_whatever_guards_are_off(tmp_path, off):
    """CE-147: a `## Amendments` line in a text being recorded puts what follows it outside
    `body_sha`, where it reads as a later amendment. `record new` refuses it for a story as for a
    decision, and `record new` and `ask answer` refuse it with G-I3 switched off too: it guards the
    stamp, not G-I3's rule. A `## Amendments` heading with trailing blanks counts; a mention in a
    sentence does not."""
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "guards": {"off": off}}), encoding="utf-8")
    e = Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))
    for kind, fields in (("story", {"actor": "owner"}), ("decision", {"actor": "owner", "decision_status": "BUILT"})):
        for body in (AMENDS, AMENDS.replace("## Amendments\n", "## Amendments  \r\n")):
            with pytest.raises(Refusal, match=re.escape(f"the {kind} holds a `## Amendments` line")) as got:
                e.record_new(kind, "Words", body, fields, **W)
            assert "record amend" in got.value.remedy
            with pytest.raises(Refusal, match=re.escape("holds a `## Amendments` line")):
                e.record_new(kind, "Words", body, fields, rid=f"{e.store.config.kind(kind).prefix}-9", **W)
        assert not list(e.store.records(kind))
    q = e.ask_new("Which index layout?", body=ASK_BODY, **W)
    with pytest.raises(Refusal, match=re.escape("holds a `## Amendments` line")):
        e.ask_answer(q.id, AMENDS, title="Layout B", **W)
    assert not list(e.store.records("decision")) and not (tmp_path / "stories").exists()
    sid = e.record_new("story", "Words", "The `## Amendments` heading is where notes go.\n", {"actor": "owner"}, **W).id
    assert "## Amendments" in e.store.get(sid).doc.body


# -- the write-time twin of G-D3's record citations (CE-183, DEC-205 to DEC-209) ----------------

OWNED = {"actor": "owner", "decision_status": "BUILT"}
FOREIGN = 'Owner, answering context-engine ASK-32 (recorded there as D-154): *"yes, switch"*\n'
NO_RECORD = "which is no record (cited before it was allocated, or mistyped)"


def cites_engine(tmp_path, **guards):
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "guards": {"stories": "story", **guards}}), encoding="utf-8")
    return Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))


def g_d3(e):
    return [f for f in e.lint() if f.guard == "G-D3"]


def files(root) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file() and ".context" not in p.parts}


@pytest.mark.criterion("AC-255")
def test_record_new_refuses_a_text_citing_an_id_no_record_has_before_anything_is_written(eng):
    """CE-183 (DEC-205): a stamped text is never edited, so `record new` refuses, before any byte,
    a citation lint G-D3 would fail at rest, read as lint reads it (inline code, blockquotes,
    history notes and fences are not read; a series the repo does not configure is not either),
    with line numbers counted from the text's first line, whatever its line endings and even when
    it opens with `---` (the zanzibar case: another repo's ids named bare)."""
    eng.record_new("story", "Seed", "words\n", {"actor": "owner"}, **W)  # the op log exists
    before = files(eng.root)
    with pytest.raises(Refusal) as got:
        dec(eng, body=FOREIGN)
    assert f"the text of the decision, at line 1: names ASK-32, {NO_RECORD} (and 1 more)" in str(got.value)
    assert "backticks" in got.value.remedy and got.value.remedy.endswith("Nothing was written")
    assert files(eng.root) == before and not list(eng.store.records("decision"))
    # the remedy: another repo's ids in backticks are written, and lint agrees
    dec(eng, body=FOREIGN.replace("ASK-32", "`ASK-32`").replace("D-154", "`D-154`"))
    dec(eng, body="> D-98 (history)\n\n*HISTORY —* D-97 was dropped.\n\n```\nD-96\n```\n\nDEC-154 and TK-301 are no series here.\n")
    why = dec(eng, body="Layout B.\n\n## Why the detectors miss them\n\nreasons\n")
    dec(eng, body=f"Per {why}, and {why} § Why the detectors miss them.\n")
    dec(eng, body=f"Per {why} § Why the detectors miss them\r\n")  # read as lint reads it once written
    assert g_d3(eng) == []
    for body, line in ((f"Fine.\n\n{why} § No such heading\n", f"line 3: `{why} § No such heading` names no heading of {why}"),
                       ("---\nfoo: bar\n---\nD-55\n", f"line 4: names D-55, {NO_RECORD}"),  # not frontmatter: it is below the record's own
                       ("per D-55\r\nand more\r\n", f"line 1: names D-55, {NO_RECORD}")):
        n = len(list(eng.store.records("decision")))
        with pytest.raises(Refusal, match=re.escape(f"the text of the decision, at {line}")):
            dec(eng, body=body)
        assert len(list(eng.store.records("decision"))) == n
    assert g_d3(eng) == []


@pytest.mark.criterion("AC-255")
def test_record_new_and_ask_answer_refuse_run_together_ids(eng):
    why = dec(eng)
    n = len(list(eng.store.records("decision")))
    with pytest.raises(Refusal, match=re.escape(f"at line 1: runs ids together: {why}{why}")):  # CE-312
        dec(eng, body=f"per {why}{why}\n")
    q = eng.ask_new("Which layout?", body=ASK_BODY, **W)
    before = files(eng.root)
    with pytest.raises(Refusal, match=re.escape(f"runs ids together: {why}{why}")):
        eng.ask_answer(q.id, f"as in {why}{why}", title="Layout B", **W)
    assert files(eng.root) == before and len(list(eng.store.records("decision"))) == n


@pytest.mark.criterion("AC-211")
def test_the_write_time_check_reads_numbered_paragraphs_and_ordered_items_as_sections(eng):
    """CE-238: `record new` reads a `<id> § <n>` as lint does, so a bold paragraph lead or a top-level
    ordered item is a section there too, and a number with none is refused before any write."""
    why = dec(eng, body="**1. The ask.** x\n\n**2. The call.** y\n\n3. a third point\n\n**§4 A sign-led lead.** z\n")
    dec(eng, body=f"Per {why} § 2.\n\nAnd {why} § 3.\n\nAnd {why} § 4.\n")
    assert g_d3(eng) == []
    n = len(list(eng.store.records("decision")))
    with pytest.raises(Refusal, match=re.escape(f"the text of the decision, at line 3: `{why} § 5` names no heading of {why}")):
        dec(eng, body=f"Fine.\n\n{why} § 5\n")
    assert len(list(eng.store.records("decision"))) == n


def test_the_write_time_check_allows_this_sessions_reserved_ids_and_the_records_own_id(eng):
    """CE-183 (DEC-206): the id being written passes, and so do the ids this session reserved, so
    a reserved batch citing each other is written one by one (lint is red on it until the whole
    batch is, AC-131); an id another session reserved is refused, since this session can never
    write it."""
    first, second = eng.store.reserve("decision", 2, **W)
    eng.record_new("decision", "One of a batch", f"{first} goes with {second}.\n", OWNED, rid=first, **W)
    assert [f.message for f in g_d3(eng) if second in f.message]
    eng.record_new("decision", "The other", f"{second} goes with {first}.\n", OWNED, rid=second, **W)
    assert g_d3(eng) == []
    eng.record_new("decision", "Its own id", "D-40 stands alone.\n", OWNED, rid="D-40", **W)  # never reserved: passes as its own
    [held] = eng.store.reserve("decision", 1, session="2026-10-12e", actor=ACTOR)
    n = len(list(eng.store.records("decision")))
    with pytest.raises(Refusal, match=re.escape(f"names {held}, {NO_RECORD}")):
        dec(eng, body=f"Wait for {held}.\n")
    assert len(list(eng.store.records("decision"))) == n
    assert g_d3(eng) == []


@pytest.mark.parametrize("op", ["record_new", "amend", "confirm", "retire", "correct", "ask_answer", "ask_answered"])
def test_the_write_time_check_is_off_with_g_d3(tmp_path, op):
    """CE-183 (DEC-205): the check is G-D3's twin, so `[guards] off` naming G-D3 turns it off, for
    every op that writes append-only text: the new-text check (`record new`, `ask answer`,
    `ask new --answered`) and the stored-body one (`record amend`, `confirm`, `retire`, `correct`,
    fix round 2). The bare id is written, and lint G-D3, switched back on, fails it, except in the
    retired story, which lint no longer reads (`status: deprecated`, guards.py::record_refs)."""
    e = cites_engine(tmp_path, off=["G-D3"])
    d1 = dec(e)
    recon = e.record_new("story", "Rebuilt", "words\n", {"actor": "agent (claude-x, reconstructed from the PRD)", "story_status": "unconfirmed", "date": "2026-10-12"}, **W).id
    owned = e.record_new("story", "Owned", "words\n", {"actor": "owner", "story_status": "live", "date": "2026-10-12"}, **W).id
    q = e.ask_new("Which index layout?", body=ASK_BODY, **W).id
    {
        "record_new": lambda: dec(e, body=FOREIGN),
        "amend": lambda: e.amend(d1, "superseded in spirit by ASK-32", speaker="owner", **W),
        "confirm": lambda: e.confirm(recon, "yes, per ASK-32", **W),
        "retire": lambda: e.retire(owned, "replaced by ASK-32", by="owner", **W),
        "correct": lambda: e.correct(d1, "noon.", "see ASK-32", **W),
        "ask_answer": lambda: e.ask_answer(q, "yes, as ASK-32 said", title="Layout B", **W),
        "ask_answered": lambda: e.ask_answered("Which layout?", "see ASK-32", title="Layout B", **W),
    }[op]()
    assert any(b"ASK-32" in v for v in files(tmp_path).values())
    assert any("names ASK-32" in f.message for f in g_d3(cites_engine(tmp_path))) != (op == "retire")


@pytest.mark.criterion("AC-255")
@pytest.mark.parametrize("op", ["amend", "confirm", "retire", "correct", "ask_answer", "ask_answered"])
def test_every_op_writing_append_only_text_refuses_a_citation_no_record_has(tmp_path, op):
    """CE-183 (DEC-205): every other op that writes append-only text refuses, before any byte, an
    id its text cites that no record has: `record amend`, `confirm`, `retire` and `correct`, and
    `ask answer`, whose question stays open, and `ask new --answered`, which leaves no question
    behind. The same text with the id in backticks is written."""
    e = cites_engine(tmp_path)
    d1 = dec(e)
    recon = e.record_new("story", "Rebuilt", "words\n", {"actor": "agent (claude-x, reconstructed from the PRD)", "story_status": "unconfirmed", "date": "2026-10-12"}, **W).id
    owned = e.record_new("story", "Owned", "words\n", {"actor": "owner", "story_status": "live", "date": "2026-10-12"}, **W).id
    q = e.ask_new("Which index layout?", body=ASK_BODY, **W).id
    run = {
        "amend": (f"amendment to {d1}", lambda t: e.amend(d1, f"superseded in spirit by {t}", speaker="owner", **W)),
        "confirm": (f"confirmation of {recon}", lambda t: e.confirm(recon, f"yes, per {t}", **W)),
        "retire": (f"reason for retiring {owned}", lambda t: e.retire(owned, f"replaced by {t}", by="owner", **W)),
        "correct": (f"correction to {d1}, as its body would read with it", lambda t: e.correct(d1, "noon.", f"see {t}", **W)),
        "ask_answer": (f"decision answering {q}", lambda t: e.ask_answer(q, f"yes, as {t} said", title="Layout B", **W)),
        "ask_answered": ("decision answering <the new question>", lambda t: e.ask_answered("Which layout?", f"see {t}", title="Layout B", **W)),
    }
    what, call = run[op]
    before = files(tmp_path)
    with pytest.raises(Refusal, match=re.escape(f"the text of the {what}, at line 1: names ASK-99, {NO_RECORD}")) as got:
        call("ASK-99")
    assert "backticks" in got.value.remedy
    assert files(tmp_path) == before  # the question still open, no decision, no question filed
    call("`ASK-99`")
    assert files(tmp_path) != before and g_d3(e) == []


def test_an_amendment_is_checked_as_it_will_stand_under_its_entry_prefix(tmp_path):
    """CE-183 (fix round 1, D1): `record amend`, `confirm` and `retire` check the body as the write
    leaves it (store.py::amended), not the bare text: the first line follows the
    `- **<key> (<actor>):** ` prefix and the others are indented, so a `>`, a fence or a `## Log`
    that would hide an id in the bare text hides nothing at rest, and is refused. Later lines keep
    their blockquote and fence, and pass; an id the body already failed is lint's, not this write's,
    so it does not block an amendment, but naming it again in the amendment does. Line 1 is the
    amendment's first line."""
    e = cites_engine(tmp_path)
    d = dec(e)
    recon = e.record_new("story", "Rebuilt", "words\n", {"actor": "agent (claude-x, reconstructed from the PRD)", "story_status": "unconfirmed", "date": "2026-10-12"}, **W).id
    for call, what, line in ((lambda: e.amend(d, "> owner: see context-engine ASK-32", speaker="owner", **W), f"amendment to {d}", 1),
                             (lambda: e.amend(d, "```\nASK-32\n```", speaker="owner", **W), f"amendment to {d}", 2),
                             (lambda: e.amend(d, "note\n## Log\nper ASK-32", speaker="owner", **W), f"amendment to {d}", 3),
                             (lambda: e.confirm(recon, "> yes, as context-engine ASK-32 says", **W), f"confirmation of {recon}", 1)):
        before = files(tmp_path)
        with pytest.raises(Refusal, match=re.escape(f"the text of the {what}, at line {line}: names ASK-32, {NO_RECORD}")):
            call()
        assert files(tmp_path) == before
    e.amend(d, "note\n> the owner: context-engine ASK-32\n\n```\nASK-33\n```\n*HISTORY —* ASK-34", speaker="owner", **W)
    assert g_d3(e) == []
    old = cites_engine(tmp_path, off=["G-D3"])
    red = dec(old, body="Per ASK-77.\n")
    e = cites_engine(tmp_path)
    assert [f.message for f in g_d3(e)] and all("ASK-77" in f.message for f in g_d3(e))
    e.amend(red, "a later note", speaker="owner", **W)  # the old red is lint's to report, not this write's to refuse
    with pytest.raises(Refusal, match=re.escape(f"the text of the amendment to {red}, at line 1: names ASK-77")):
        e.amend(red, "still per ASK-77", speaker="owner", **W)


def test_a_correction_is_checked_in_place_and_in_the_entry_that_echoes_its_anchor(tmp_path):
    """CE-183 (fix round 1, D2): `record correct` writes its text in place and its anchor and text
    again into a `corrected:` entry (okf.py::correction_entry), so it checks the body as it would
    read: an anchor taken from a blockquote lands bare in the entry, and a backticked text inserted
    after an unpaired backtick lands bare in its line; both are refused, numbered by the body's
    lines from the text's first, as `record new` counts them. The same correction on a plain line,
    its text backticked, is written."""
    e = cites_engine(tmp_path)
    quoted = dec(e, body="> the owner said context-engine ASK-32 settles it\n")
    odd = dec(e, body="A stray ` backtick, then the anchor here.\n")
    assert g_d3(e) == []
    for rid, after, text, line in ((quoted, "ASK-32 settles it", "sic", 5), (odd, "anchor here", "`ASK-32`", 1)):
        before = files(tmp_path)
        with pytest.raises(Refusal, match=re.escape(f"the text of the correction to {rid}, as its body would read with it, at line {line}: names ASK-32, {NO_RECORD}")):
            e.correct(rid, after, text, **W)
        assert files(tmp_path) == before
    plain = dec(e)
    e.correct(plain, "noon.", "`ASK-32` of context-engine", **W)
    assert g_d3(e) == []


@pytest.mark.criterion("AC-301")
def test_a_correction_beside_a_tolerated_second_citation_is_written_and_one_that_moves_it_first_is_not(tmp_path):
    """CE-248: a correction adds no citation by changing the text a message quotes after an old one,
    so it is written; one that leaves the second citation as its line's first is refused, since lint
    reads that one at rest."""
    e = cites_engine(tmp_path, off=["G-D3"])
    target = dec(e, body="## 1. Good\n\ntext\n")
    near, at = (dec(e, body=f"See {target} § 1 and {target} § 7.\n") for _ in range(2))
    moved = dec(e, body=f"See {target} § 1 and {target} § 7.\n")
    e = cites_engine(tmp_path)
    assert g_d3(e) == []
    e.correct(near, "§ 7", "sic: 1", **W)
    e.correct(at, f"and {target}", "sic", **W)
    before = files(tmp_path)
    with pytest.raises(Refusal, match=re.escape(f"`{target} § 7.` names no heading of {target}")):
        e.correct(moved, f"See {target}", "sic", **W)
    assert files(tmp_path) == before
    assert g_d3(e) == []


@pytest.mark.criterion("AC-301")
def test_a_section_write_that_swaps_one_bad_section_for_another_is_refused(tmp_path):
    """CE-248: only an append-only record knows a citation by its id alone; a board item is edited
    in place, so a different bad section is this write's own."""
    e = cites_engine(tmp_path, off=["G-D3"])
    target = dec(e, body="## 1. Good\n\ntext\n")
    rid = e.new("task", "A", body=f"## Traps\n\n{target} § 7 old\n\n## Read first\n\nx\n\n## Log\n", **W).id
    e = cites_engine(tmp_path)
    before = files(tmp_path)
    with pytest.raises(Refusal, match=re.escape(f"`{target} § 8 new` names no heading of {target}")):
        e.section(rid, "Traps", f"{target} § 8 new", **W)
    assert files(tmp_path) == before
    e.section(rid, "Traps", f"moved down\n\n{target} § 7 old", **W)  # the old red is lint's, wherever it moved


@pytest.mark.criterion("AC-301")
def test_an_amendment_or_correction_whose_second_citation_is_bad_is_refused(tmp_path):
    """CE-248: a write to a stamped record is read past the first citation of a line, though lint
    reads only the first there at rest."""
    e = cites_engine(tmp_path)
    target = dec(e, body="## 1. Good\n\ntext\n")
    rid = dec(e, body=f"See {target} § 1 today.\n")
    before = files(tmp_path)
    for write in (lambda: e.amend(rid, f"see {target} § 1 and {target} § 7", speaker="owner", **W), lambda: e.correct(rid, "today", f"and {target} § 7", **W)):
        with pytest.raises(Refusal, match=re.escape(f"names no heading of {target}")):
            write()
        assert files(tmp_path) == before


@pytest.mark.criterion("AC-101")
def test_lint_g_i3_fails_a_hand_edited_capitalised_owner(eng):
    """CE-138: G-I3 matches the owner in any case at rest too, where a hand edit puts it."""
    rid = delegated(eng)
    path = eng.store.get(rid).path
    good = path.read_text(encoding="utf-8")
    for old, new, says in (("ruled_by: claude-code/fable", "ruled_by: Owner", "says `ruled_by: Owner`"),
                           ("actor: owner asked", "actor: Owner", "stamped `actor: Owner`"),
                           ("actor: owner asked", "actor: HUMAN:avery", "stamped `actor: HUMAN:avery`")):
        assert old in good
        path.write_text(good.replace(old, new), encoding="utf-8")
        got = g_i3(eng)
        assert [f.path for f in got] == [eng.store._rel(path)] and says in got[0].message, got
    path.write_text(good, encoding="utf-8")
    assert g_i3(eng) == []


@pytest.mark.criterion("AC-40")
def test_link_reads_a_criterion_as_lint_reads_its_row(eng):
    """CE-150: a criterion is a row guards.py::criteria_rows reads (a table with `status` and source
    columns, indented or not, outside fenced code). A table lint cannot read as criteria is named in the refusal."""
    rid = dec(eng)
    with pytest.raises(Refusal) as r:
        eng.link(rid, "AC-999", "amends", **W)
    assert "lint cannot read" not in str(r.value)
    (eng.root / "criteria.md").write_text(
        "# Criteria\n\n| id | criterion | from | status |\n|---|---|---|---|\n| AC-7 | a | US-1 | planned |\n  | AC-11 | an indented row | US-1 | planned |\n\n"
        "```text\n| AC-12 | an example in a fence | US-1 | planned |\n```\n\n| id | note |\n|---|---|\n| AC-13 | a table with no status or from column |\n",
        encoding="utf-8")
    eng.link(rid, "AC-11", "amends", **W)
    assert eng.store.get(rid).doc.get("amends") == ["AC-11"]
    with pytest.raises(Refusal, match="not a record or a criterion"):
        eng.link(rid, "AC-12", "amends", **W)
    with pytest.raises(Refusal, match=r"lint cannot read part of criteria\.md"):
        eng.link(rid, "AC-13", "amends", **W)


# -- a bad or expired `stale_after` is refused at write time, G-D4's twin (CE-155) ----------------

NOW = dt.datetime(2026, 11, 1, 12, 0, tzinfo=dt.timezone.utc)
PAST = "2026-11-01T11:59:00Z"
EQUAL = "2026-11-01T20:00:00+08:00"  # the same instant as NOW
FUTURE = "2026-12-01T00:00:00Z"
WRITERS = ["record_new", "task_set", "decision_set"]


def clocked(tmp_path, **extra):
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, **extra}), encoding="utf-8")
    return Engine(tmp_path, today=lambda: dt.date(2026, 10, 12), now=lambda: NOW)


def write_stale_after(e, writer, value, target=None):
    """Write `stale_after: value` through one writer; return the id written (or the target)."""
    if writer == "record_new":
        return e.record_new("decision", "D", WORDS, {"actor": "owner", "decision_status": "BUILT", "stale_after": value}, **W).id
    if writer == "task_set":
        e.set(target, {"stale_after": value}, **W)
        return target
    e.decision_set(target, {"stale_after": value}, **W)
    return target


def target_for(e, writer):
    """The record a set writes to: a task, a decision, or none for record new."""
    if writer == "task_set":
        return e.new("task", "T", **W).id
    return dec(e) if writer == "decision_set" else None


def g_d4(e):
    return [f for f in e.lint() if f.guard == "G-D4"]


@pytest.mark.criterion("AC-190")
@pytest.mark.parametrize("writer", WRITERS)
@pytest.mark.parametrize("value, match", [
    ("2026-10-01", "is not an absolute instant"),
    ("2026-10-01T00:00:00", "is not an absolute instant"),
    ("soon", "is not an absolute instant"),
    ("", "an empty `stale_after`"),
    (PAST, "has already passed"),
], ids=["bare-date", "no-offset", "junk", "empty", "past"])
def test_record_new_task_set_and_decision_set_refuse_a_bad_or_expired_stale_after(tmp_path, writer, value, match):
    """CE-155: the three writers that take caller fields refuse, before any byte, a `stale_after`
    G-D4 would be red on (working.py::Engine._stale_after_check)."""
    e = clocked(tmp_path)
    target = target_for(e, writer)
    before = target and e.store.get(target).path.read_bytes()
    decisions = sorted(r.id for r in e.store.records("decision"))
    oplog = (e.root / "ops.jsonl").read_text(encoding="utf-8").splitlines() if (e.root / "ops.jsonl").is_file() else []
    with pytest.raises(Refusal, match=re.escape(match)) as r:
        write_stale_after(e, writer, value, target)
    assert "`2026-12-01T00:00:00Z`" in r.value.remedy
    assert ("leave it out" if writer == "record_new" else "`--unset stale_after`") in r.value.remedy
    assert sorted(r.id for r in e.store.records("decision")) == decisions  # record new wrote no decision
    if target:
        assert e.store.get(target).path.read_bytes() == before
    after = (e.root / "ops.jsonl").read_text(encoding="utf-8").splitlines() if (e.root / "ops.jsonl").is_file() else []
    assert after == oplog


@pytest.mark.criterion("AC-190")
@pytest.mark.parametrize("writer", WRITERS)
@pytest.mark.parametrize("value", [FUTURE, EQUAL], ids=["future", "equal-to-now"])
def test_a_future_or_equal_stale_after_is_written_and_lint_g_d4_stays_green(tmp_path, writer, value):
    e = clocked(tmp_path)
    rid = write_stale_after(e, writer, value, target_for(e, writer))
    stored = e.store.get(rid).doc.get("stale_after")
    assert G.instant(stored) == G.instant(value) is not None
    assert g_d4(e) == []


@pytest.mark.criterion("AC-190")
def test_unset_stale_after_is_taken_and_a_closed_task_still_refuses_a_past_one(tmp_path):
    e = clocked(tmp_path)
    tid = e.new("task", "T", **W).id
    e.set(tid, {"stale_after": FUTURE}, **W)
    e.set(tid, {}, unset=("stale_after",), **W)
    assert "stale_after" not in e.store.get(tid).doc.data
    rid = dec(e, stale_after=FUTURE)
    e.decision_set(rid, {}, unset=("stale_after",), **W)
    assert "stale_after" not in e.store.get(rid).doc.data
    e.close(tid, "done", **W)
    assert str(e.store.get(tid).doc.get("state")) == "closed"
    before = e.store.get(tid).path.read_bytes()
    with pytest.raises(Refusal, match="has already passed"):  # whatever the record's liveness (DEC-204)
        e.set(tid, {"stale_after": PAST}, **W)
    assert e.store.get(tid).path.read_bytes() == before


@pytest.mark.criterion("AC-190")
def test_guards_off_g_d4_switches_off_the_write_time_stale_after_stop(tmp_path):
    e = clocked(tmp_path, guards={"off": ["G-D4"]})
    rid = write_stale_after(e, "record_new", "2026-10-01")
    assert e.store.get(rid).doc.get("stale_after") == "2026-10-01"
    tid = write_stale_after(e, "task_set", PAST, e.new("task", "T", **W).id)
    assert G.instant(e.store.get(tid).doc.get("stale_after")) == G.instant(PAST)


@pytest.mark.criterion("AC-190")
@pytest.mark.parametrize("value", ["2026-10-01", "2000-01-01T00:00:00Z"], ids=["bare-date", "long-past"])
def test_task_set_refuses_a_bad_or_expired_stale_after_from_the_cli(eng, value, capsys):
    """The item's own repro, through the CLI on the real clock: both values are red whenever it runs."""
    tid = eng.new("task", "T", **W).id
    path = eng.store.get(tid).path
    before = path.read_bytes()
    assert main(["--root", str(eng.root), "--session", S, "--actor", ACTOR, "task", "set", tid, "--set", f"stale_after={value}"]) == 2
    assert "stale_after" in capsys.readouterr().err
    assert path.read_bytes() == before


# -- G-I4: no two current decisions share a title (CE-189, DEC-162) ---------------------------------


def g_i4(e):
    return [f for f in e.lint() if f.guard == "G-I4"]


@pytest.mark.criterion("AC-191")
def test_lint_g_i4_fails_the_later_of_two_current_decisions_with_one_title(eng):
    dec(eng, "Layout B"), dec(eng, "Layout B")
    got = g_i4(eng)
    assert [f.path for f in got] == [eng.store._rel(eng.store.get("D-2").path)]
    assert got[0].message.startswith("D-2 has the same title as D-1 (`Layout B`)")
    assert "decision supersede D-1 D-2" in got[0].remedy and "decision set <id> --set title=" in got[0].remedy


@pytest.mark.criterion("AC-191")
def test_lint_g_i4_names_every_earlier_holder_of_the_title(eng):
    for _ in range(3):
        dec(eng, "Layout B")
    got = {f.path: f.message for f in g_i4(eng)}
    rel = {rid: eng.store._rel(eng.store.get(rid).path) for rid in ("D-1", "D-2", "D-3")}
    assert set(got) == {rel["D-2"], rel["D-3"]}
    assert got[rel["D-2"]].startswith("D-2 has the same title as D-1 (")
    assert got[rel["D-3"]].startswith("D-3 has the same title as D-1, D-2 (")


@pytest.mark.criterion("AC-191")
def test_lint_g_i4_ignores_case_and_runs_of_whitespace(eng):
    dec(eng, "Layout B"), dec(eng, "LAYOUT   b")
    got = g_i4(eng)
    assert len(got) == 1 and got[0].message.startswith("D-2 has the same title as D-1 (`LAYOUT")


@pytest.mark.criterion("AC-191")
def test_lint_g_i4_passes_titles_that_differ_in_a_word_or_in_punctuation(eng):
    dec(eng, "Layout B"), dec(eng, "Layout B."), dec(eng, "Layout C")
    assert g_i4(eng) == []


@pytest.mark.criterion("AC-191")
def test_lint_g_i4_passes_once_one_of_the_pair_is_superseded(eng):
    """The DEC-91/DEC-92 case: a replacement recorded with the old title, then superseded in."""
    dec(eng, "Layout B"), dec(eng, "Layout B")
    assert len(g_i4(eng)) == 1
    eng.supersede("D-1", "D-2", **W)
    assert g_i4(eng) == []


@pytest.mark.criterion("AC-191")
def test_lint_g_i4_counts_rejected_and_built_decisions_as_current(eng):
    dec(eng, "Layout B", status="REJECTED"), dec(eng, "Layout B", status="BUILT")
    assert [f.message[:3] for f in g_i4(eng)] == ["D-2"]


@pytest.mark.criterion("AC-191")
def test_guards_off_g_i4_silences_it(tmp_path):
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "guards": {"off": ["G-I4"]}}), encoding="utf-8")
    e = Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))
    dec(e, "Layout B"), dec(e, "Layout B")
    assert G.decision_titles(e) != [] and g_i4(e) == []


@pytest.mark.criterion("AC-191")
def test_g_i4_is_off_with_no_working_decision(tmp_path):
    working = {k: v for k, v in CONFIG["working"].items() if k != "decision"}
    (tmp_path / "context.toml").write_text(_toml({**CONFIG, "working": working}), encoding="utf-8")
    e = Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))
    dec(e, "Layout B"), dec(e, "Layout B")
    assert len(list(e.store.records("decision"))) == 2
    assert G.decision_titles(e) == []


@pytest.mark.criterion("AC-191")
def test_lint_g_i4_orders_by_id_number_not_file_name(eng):
    """D-10's file name sorts before D-9's, but D-9 is the earlier decision."""
    for n in range(1, 11):
        dec(eng, "Dup" if n >= 9 else f"Distinct {n}")
    got = g_i4(eng)
    assert [f.path for f in got] == [eng.store._rel(eng.store.get("D-10").path)]
    assert got[0].message.startswith("D-10 has the same title as D-9 (")
    assert "decision supersede D-9 D-10" in got[0].remedy


def test_link_to_a_decision_without_rel_names_refs_and_relaxes_and_refs_writes_no_backlink(eng):
    """DEC-162's relates link is `refs` (CE-5): the refusal for a bare decision target names it."""
    a, b = dec(eng, "Strict rule"), dec(eng, "A related rule")
    with pytest.raises(Refusal) as err:
        eng.link(b, a, **W)
    assert "--rel refs" in err.value.remedy and "--rel relaxes" in err.value.remedy and "decision supersede" in err.value.remedy
    assert eng.link(b, a, "refs", **W) == f"{b}: refs + {a}"
    assert eng.store.get(b).doc.get("refs") == [a]
    assert eng.store.get(a).doc.get("narrowed_by") is None


def test_an_imported_heading_note_on_an_owners_decision_is_the_imports_once(eng):
    """CE-286: an `imported heading note:` lead counts as the import's only where its `import` op line backs it."""
    eng.import_log(write_log(eng), **W)
    d2 = eng.store.get("D-2")
    assert D.owners_own(d2.doc) and "imported heading note:" in d2.doc.body
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []
    assert D.hand_amendments(d2.doc.body, G.amendment_backing(eng)["D-2"]) == []
    entry = next(ln for ln in d2.path.read_text(encoding="utf-8").split("\n") if "imported heading note:" in ln)
    d2.path.write_text(d2.path.read_text(encoding="utf-8") + "\n" + entry + "\n", encoding="utf-8")  # a copy: one op line backs one entry
    bad = [f for f in eng.lint() if f.guard == "G-D10"]
    assert len(bad) == 1 and "has no `amend` op line" in bad[0].message and d2.path.name in bad[0].path


def test_an_import_line_backs_a_heading_note_only_where_it_wrote_one(eng):
    """CE-286: `decision import` writes `note: true` on the op line of a record it gave a heading note and `note: false` on
    every other; only a `note: true` line backs an `imported heading note:` entry, so the import's line of an owner's decision
    that got no note backs none typed later. A line with no `note` key (an import before the flag) still backs one."""
    eng.import_log(write_log(eng), **W)
    lines = [json.loads(x) for x in (eng.root / eng.store.config.oplog).read_text(encoding="utf-8").splitlines() if x.strip()]
    imp = {o["id"]: o for o in lines if o.get("op") == "import"}
    assert imp["D-2"]["note"] is True and imp["D-1"]["note"] is False
    d1 = eng.store.get("D-1")
    assert D.owners_own(d1.doc) and "imported heading note:" not in d1.doc.body
    typed = f"- **{S} ({ACTOR}):** imported heading note: the agent decides Z, a call of its own"
    d1.path.write_text(d1.path.read_text(encoding="utf-8").rstrip("\n") + "\n\n## Amendments\n\n" + typed + "\n", encoding="utf-8")
    body = eng.store.get("D-1").doc.body
    bad = [f for f in eng.lint() if f.guard == "G-D10"]
    assert len(bad) == 1 and "has no `amend` op line" in bad[0].message and d1.path.name in bad[0].path
    assert D.hand_amendments(body, G.amendment_backing(eng).get("D-1", collections.Counter())) == [f"{S} ({ACTOR})"]
    # the same line written before the flag (no `note` key) still backs one entry: an upgrade does not go red
    log = eng.root / eng.store.config.oplog
    raw = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()]
    log.write_text("".join(json.dumps({k: v for k, v in o.items() if not (o.get("op") == "import" and k == "note")}, ensure_ascii=False) + "\n" for o in raw), encoding="utf-8")
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []
    assert D.hand_amendments(body, G.amendment_backing(eng).get("D-1", collections.Counter())) == []


def test_a_decision_with_no_actor_is_refused_with_both_flags(eng):
    who = "claude-code/claude-test-9-9-20260101"
    before = ops(eng) if (eng.root / "ops.jsonl").exists() else []
    for fields in ({}, {"actor": ""}, {"actor": "null"}):
        with pytest.raises(Refusal, match="no `actor`") as r:
            eng.record_new("decision", "A call", WORDS, fields, session=S, actor=who)
        assert "--set actor=owner" in r.value.remedy and f'--set "actor={committed_actor(who)}"' in r.value.remedy, r.value.remedy
    assert not list((eng.root / "decisions").glob("*.md")) and (ops(eng) if (eng.root / "ops.jsonl").exists() else []) == before
    mine = eng.record_new("decision", "Mine", WORDS, {"actor": committed_actor(who)}, session=S, actor=who)
    assert mine.doc.get("decision_status") == D.PROVISIONAL
    assert eng.record_new("decision", "Theirs", WORDS, {"actor": "owner"}, **W).doc.get("actor") == "owner"


def test_a_decision_kind_that_does_not_require_actor_takes_none(tmp_path):
    cfg = json.loads(json.dumps(CONFIG))
    cfg["kinds"]["decision"]["required"] = ["title"]
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    rec = Engine(tmp_path, today=lambda: dt.date(2026, 10, 12)).record_new("decision", "A call", WORDS, {}, **W)
    assert rec.doc.get("actor") is None


@pytest.mark.criterion("AC-290")
def test_tasks_links_only_board_items(eng):
    rid, other = dec(eng), dec(eng, "Another")
    tid = eng.new("task", "T", **W).id
    qid = eng.new("question", "Q", body=ASK_BODY, **W).id
    sid = eng.record_new("story", "A story", "words", {"actor": "owner"}, **W).id
    for target in (other, sid, "AC-7", "ZZ-4"):
        with pytest.raises(Refusal, match="not a board item"):
            eng.link(rid, target, "tasks", **W)
    with pytest.raises(Refusal, match="no record CE-99"):
        eng.link(rid, "CE-99", "tasks", **W)
    assert eng.store.get(rid).doc.get("tasks") is None
    eng.link(rid, tid, "tasks", **W)
    eng.link(rid, qid, "tasks", **W)
    assert eng.store.get(rid).doc.get("tasks") == [tid, qid]


@pytest.mark.criterion("AC-290")
def test_record_new_checks_the_tasks_it_is_given(eng):
    tid = eng.new("task", "T", **W).id
    other, story = dec(eng, "Another"), eng.record_new("story", "A story", WORDS, {"actor": "owner"}, **W).id
    files, before = _files(eng.root), ops(eng)
    for rid in (other, story):  # each exists, so only the board check refuses it
        with pytest.raises(Refusal, match=f"{rid} is not a board item"):
            dec(eng, tasks=f"[{rid}]")
    for bad in ("[CE-99]", "[AC-7]", "[foo]", f"[{tid}, foo]"):
        with pytest.raises(Refusal):
            dec(eng, tasks=bad)
    assert _files(eng.root) == files and ops(eng) == before
    assert eng.store.get(dec(eng, tasks=f"[{tid}, {tid}]")).doc.get("tasks") == [tid]
    aliased = eng.new("task", "Old", extra={"aliases": ["T-9"]}, **W).id
    assert eng.store.get(dec(eng, tasks="[T-9]")).doc.get("tasks") == [aliased]
    assert not eng.store.get(dec(eng, tasks="")).doc.get("tasks")
    mine = eng.store.reserve("task", 1, session=S, actor=ACTOR)[0]
    theirs = eng.store.reserve("task", 1, session="2026-10-12e", actor=ACTOR)[0]
    assert eng.store.get(dec(eng, tasks=f"[{mine}]")).doc.get("tasks") == [mine]
    with pytest.raises(Refusal, match=theirs):
        dec(eng, tasks=f"[{theirs}]")


def test_no_board_means_tasks_is_not_checked(tmp_path):
    cfg = json.loads(json.dumps(CONFIG))
    cfg["working"]["board"] = []
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    e = Engine(tmp_path, today=lambda: dt.date(2026, 10, 12))
    rec = e.record_new("decision", "A call", WORDS, {"actor": "owner", "tasks": "[foo]"}, **W)
    assert rec.doc.get("tasks") == ["foo"]
    other = e.record_new("decision", "Another", WORDS, {"actor": "owner"}, **W).id
    e.link(rec.id, other, "tasks", **W)
    assert e.store.get(rec.id).doc.get("tasks") == ["foo", other]


@pytest.mark.criterion("AC-290")
def test_unlink_removes_one_tasks_entry(eng):
    tid = eng.new("task", "T", **W).id
    rid = dec(eng, tasks=f"[{tid}]")
    path = eng.store.find(rid)
    path.write_text(path.read_text(encoding="utf-8").replace(tid, f"{tid}, foo", 1), encoding="utf-8")
    assert eng.store.get(rid).doc.get("tasks") == [tid, "foo"]
    sha = eng.store.get(rid).doc.get("body_sha")
    eng.unlink(rid, "foo", **W)
    d = eng.store.get(rid).doc
    assert d.get("tasks") == [tid] and d.get("body_sha") == sha
    assert [(o["op"], o["id"], o["fields"]) for o in ops(eng)[-1:]] == [("unlink", rid, ["tasks"])]
    assert eng.store.lint() == []
    eng.unlink(rid, tid, **W)
    assert "\ntasks:" not in eng.store.find(rid).read_text(encoding="utf-8")
    eng.link(rid, tid, **W)
    assert eng.store.get(rid).doc.get("tasks") == [tid]


@pytest.mark.criterion("AC-290")
def test_unlink_refuses_writing_nothing(eng):
    tid = eng.new("task", "T", **W).id
    rid = dec(eng, tasks=f"[{tid}]", actor=ACTOR, imported_from="an old log")
    other = dec(eng, "Another")
    eng.link(rid, "src/mod.py", **W)
    eng.link(rid, other, "refs", **W)
    files, before = _files(eng.root), ops(eng)
    for i, target, match in [
        (rid, "CE-99", "no `tasks` link"),
        (rid, "  ", "no `tasks` link"),
        (rid, "src/mod.py", "only from a REJECTED decision"),
        (rid, other, "in `refs`"),
        (tid, tid, "not a decision"),
        (rid, tid, "only task"),
    ]:
        with pytest.raises(Refusal, match=match):
            eng.unlink(i, target, **W)
    assert _files(eng.root) == files and ops(eng) == before
    own = dec(eng, "Owners", tasks=f"[{tid}]")
    eng.unlink(own, tid, **W)
    assert eng.store.get(own).doc.get("tasks") is None


def _closed(e, **extra):
    tid = e.new("task", "T", extra=extra or None, **W).id
    e.close(tid, "done", residuals=["none"], **W)
    return tid


@pytest.mark.criterion("AC-290")
def test_unlink_takes_an_alias_for_the_decision_or_the_task(eng):
    tid = eng.new("task", "T", extra={"aliases": ["T-9"]}, **W).id
    rid = dec(eng, tasks=f"[{tid}]", aliases="[OLD-1]")
    assert "is an alias of" in eng.unlink("OLD-1", "T-9", **W)
    assert eng.store.get(rid).doc.get("tasks") is None


@pytest.mark.criterion("AC-290")
def test_unlink_keeps_the_last_closed_task_of_an_agents_built_call(eng):
    done, open_ = _closed(eng), eng.new("task", "Open", **W).id
    rid = dec(eng, tasks=f"[{done}, {open_}]", actor=ACTOR, imported_from="an old log")
    before = _files(eng.root), ops(eng)
    with pytest.raises(Refusal, match="only closed task"):
        eng.unlink(rid, done, **W)
    assert (_files(eng.root), ops(eng)) == before
    eng.unlink(rid, open_, **W)
    assert eng.store.get(rid).doc.get("tasks") == [done]
    one, two = _closed(eng), _closed(eng)
    both = dec(eng, "Two closed", tasks=f"[{one}, {two}]", actor=ACTOR, imported_from="an old log")
    eng.unlink(both, one, **W)
    assert eng.store.get(both).doc.get("tasks") == [two]


ID_LINKS = ["refs", "creates", "amends", "retires"]


@pytest.mark.criterion("AC-290")
@pytest.mark.parametrize("field", ID_LINKS)
def test_record_new_checks_the_other_id_links_it_is_given(eng, field):
    other = dec(eng, "Another", aliases="[OLD-1]")
    mine = eng.store.reserve("decision", 1, **W)[0]
    theirs = eng.store.reserve("decision", 1, session="2026-10-12e", actor=ACTOR)[0]
    before = files(eng.root)
    for bad, match in [("US-9", "no record US-9"), ("AC-999", "not a record or a criterion"), ("foo", "is not an id"), (theirs, f"no record {theirs}")]:
        with pytest.raises(Refusal, match=match) as e:
            dec(eng, **{field: f"[{bad}]"})
        assert files(eng.root) == before, bad
        assert "--rel" not in e.value.remedy, "`record new` has no such option"
    rid = dec(eng, **{field: f"[{other}, AC-7, OLD-1, {mine}]"})
    assert eng.store.get(rid).doc.get(field) == [other, "AC-7", mine]


@pytest.mark.criterion("AC-290")
def test_unlink_takes_out_a_rejected_decisions_link_to_removed_code_and_lint_names_the_command(eng):
    """CE-393: the file gone or only the symbol gone; the links that still resolve stay."""
    rid = dec(eng, actor=ACTOR, status="PROVISIONAL")
    (eng.root / "src" / "gone.py").write_text("def f():\n    pass\n", encoding="utf-8")
    for link in ("src/gone.py", "src/mod.py::Store.lint", "src/mod.py"):
        eng.link(rid, link, **W)
    sha = eng.store.get(rid).doc.get("body_sha")
    (eng.root / "src" / "gone.py").unlink()
    (eng.root / "src" / "mod.py").write_text("class Store:\n    pass\n", encoding="utf-8")
    t3 = lambda: [f for f in eng.lint() if f.guard == "G-T3"]
    assert len(t3()) == 2 and all("decision supersede" in f.remedy and "unlink" not in f.remedy for f in t3())
    eng.decision_set(rid, {"decision_status": "REJECTED"}, **W)
    assert len(t3()) == 2, "a rejected decision's dead link went unreported"
    for left in (["src/mod.py::Store.lint", "src/mod.py"], ["src/mod.py"]):
        cmd = re.search(r"`decision unlink ([^`]*)`", t3()[0].remedy).group(1).split()
        assert main(["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "unlink", *cmd]) == 0
        assert eng.store.get(rid).doc.get("code") == left
        assert [(o["op"], o["id"], o["fields"]) for o in ops(eng)[-1:]] == [("unlink", rid, ["code"])]
    assert t3() == [] and eng.store.lint() == []
    assert eng.store.get(rid).doc.get("body_sha") == sha
    with pytest.raises(Refusal) as typo:
        eng.unlink(rid, "src/mood.py", **W)
    assert "one of its `code:` links (src/mod.py)" in typo.value.remedy
    (eng.root / "src" / "mod.py").unlink()
    assert eng.unlink(rid, "src/mod.py", **W) == f"{rid}: code - src/mod.py"
    assert "\ncode:" not in eng.store.find(rid).read_text(encoding="utf-8")


@pytest.mark.criterion("AC-290")
def test_unlink_keeps_a_code_link_that_stands_or_a_decision_that_does(eng):
    """CE-393: code a rejected decision left standing, and a standing or superseded decision, stay linked."""
    rejected, stands, old, new = (dec(eng, t, actor=ACTOR, status="PROVISIONAL") for t in ("Rejected", "Stands", "Old", "New"))
    for rid in (rejected, stands, old):
        eng.link(rid, "src/mod.py::Store.lint", **W)
    eng.decision_set(rejected, {"decision_status": "REJECTED"}, **W)
    eng.supersede(old, new, **W)

    def refused(*cases):
        before = _files(eng.root), ops(eng)
        for rid, match in cases:
            with pytest.raises(Refusal, match=match):
                eng.unlink(rid, "src/mod.py::Store.lint", **W)
        assert (_files(eng.root), ops(eng)) == before

    refused((rejected, "still exists"))
    (eng.root / "src" / "mod.py").unlink()
    refused((stands, "only from a REJECTED decision"), (old, "is superseded"))
    eng.decision_set(stands, {"decision_status": "DEFERRED"}, **W)
    refused((stands, "is DEFERRED"))
    assert [f.path for f in eng.lint() if f.guard == "G-T3"] == sorted(eng.store.find(i).relative_to(eng.root).as_posix() for i in (rejected, stands))


def test_unlink_runs_from_the_cli(eng):
    tid = eng.new("task", "T", **W).id
    rid = dec(eng, tasks=f"[{tid}]")
    argv = ["--root", str(eng.root), "--session", S, "--actor", ACTOR, "decision", "unlink", rid, tid]
    assert main(argv) == 0
    assert main(argv) == 2


# -- open items that cite a changed decision (CE-245) ------------------------------------------


def _item(eng, title="An item", **kw):
    return eng.new("task", title, **W, **kw).id


@pytest.mark.criterion("AC-300")
def test_supersede_and_amend_name_the_open_items_that_cite_the_decision(eng):
    old, new = dec(eng, "The old way"), dec(eng, "The new way")
    body = _item(eng, "In the body", body=f"Build it as {old} says.\n\n## Log\n")
    brief = _item(eng, "In the brief", brief=f"per {old}")
    _item(eng, "Only in the log", body=f"Text.\n\n## Log\n\n- {old} was read\n")
    _item(eng, "Only as code", body=f"`{old}`\n\n```\n{old}\n```\n")
    shut = _item(eng, "Closed", body=f"Build it as {old} says.\n")
    eng.close(shut, "done", **W)
    tail = f"; open items that cite {old}: {body}, {brief}: re-read them"
    assert eng.amend(old, "noted", speaker="owner", **W).endswith(tail)
    assert eng.supersede(old, new, **W).endswith(tail)
    assert "open items" not in eng.amend(new, "nobody cites it", speaker="owner", **W)


@pytest.mark.criterion("AC-300")
def test_amending_a_record_that_is_no_decision_names_no_items(eng):
    sid = eng.record_new("story", "A story", "I want it.\n", {"actor": "owner"}, **W).id
    _item(eng, "Cites the story", body=f"For {sid}.\n")
    assert eng.amend(sid, "more", speaker="owner", **W) == f"{sid}: amendment added under ## Amendments (the words of owner; the close digest quotes them)"


@pytest.mark.criterion("AC-300")
def test_the_reply_names_eight_citers_and_counts_the_rest_and_an_unreadable_item_is_passed_over(eng):
    rid = dec(eng)
    ids = [_item(eng, f"Item number {n}", body=f"Per {rid}.\n") for n in range(10)]
    broken = eng.root / "tasks" / "CE-99-broken.md"
    broken.write_bytes(b"---\ntype: Task\n\xff\xfe\n---\n")
    said = eng.amend(rid, "noted", speaker="owner", **W)
    assert said.endswith(f"; open items that cite {rid}: {', '.join(ids[:8])}, +2 more: re-read them"), said


@pytest.mark.criterion("AC-300")
def test_task_show_names_a_cited_decision_that_was_superseded_since(eng):
    old, new = dec(eng, "The old way"), dec(eng, "The new way")
    stale = _item(eng, "Stale", body=f"Build it as {old} says.\n")
    both = _item(eng, "Knows", body=f"Build it as {new} says, not {old}.\n")
    assert "superseded since" not in eng.show(stale)
    eng.supersede(old, new, **W)
    assert f"\nsuperseded since: {old} (by {new})\n" in eng.show(stale)
    assert "superseded since" not in eng.show(both)
    eng.close(stale, "done", **W)
    assert "superseded since" not in eng.show(stale)
