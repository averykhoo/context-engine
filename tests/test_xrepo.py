"""The cross-repo owner-question index (FRAMEWORK §5.6, CE-28): each repo publishes a shard of its
open owner questions and re-renders an index; orient says in one line what other repos have
overdue. Every test keeps repos and the index under ``tmp_path``: none touches the real home."""

import copy
import datetime as dt
import json
import os

import pytest

from context_engine import ops, xrepo
from context_engine.config import from_dict
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import ASK_BODY, _toml
from test_working import ACTOR, CONFIG, FRAMEWORK, LEDGER, NOTE, TODAY, kw, receipts, started


def repo(base, name, index, **working):
    """A fixture repo named ``name`` under ``base`` that publishes to ``index`` ('' is off)."""
    root = base / name
    root.mkdir()
    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["question_index"] = index.as_posix() if index else ""
    cfg["working"].update(working)
    (root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (root / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (root / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    (root / "CLAUDE.md").write_text(f"# contract\n\nframework: {FRAMEWORK}\n", encoding="utf-8")
    return Engine(root, today=lambda: TODAY)


def ask(e, key, title, pri="LATER"):
    return e.ask_new(title, body=ASK_BODY, pri=pri, **kw(key))


def shards(index):
    d = index.with_name(index.stem + ".d")
    return sorted(d.glob("*.json")) if d.is_dir() else []


@pytest.fixture
def index(tmp_path):
    return tmp_path / "home" / "owner-questions.md"


@pytest.mark.criterion("AC-236")
def test_session_start_publishes_this_repos_open_questions_to_its_shard_and_the_index(tmp_path, index):
    a = repo(tmp_path, "alpha", index)
    key = started(a)
    asked, never, done = ask(a, key, "Asked one"), ask(a, key, "Never asked"), ask(a, key, "Done one")
    a.ask_raised([asked.id], **kw(key))
    a.store.set(done.id, {"state": "closed"}, **kw(key))
    assert a.publish_warning == "" and json.loads(shards(index)[0].read_text(encoding="utf-8"))["questions"] == []  # the start published before the questions existed
    a.session_start(actor=ACTOR)
    [shard] = shards(index)
    data = json.loads(shard.read_text(encoding="utf-8"))
    assert data["repo"] == "alpha" and data["root"] == a.root.resolve().as_posix()
    got = {q["id"]: q for q in data["questions"]}
    assert set(got) == {asked.id, never.id}  # the closed one is not open
    assert got[asked.id]["last_asked"] == key and got[asked.id]["overdue"] is False
    assert got[never.id]["last_asked"] == "" and got[never.id]["overdue"] is True
    text = index.read_text(encoding="utf-8")
    assert "## alpha (" in text and f"- {asked.id} (LATER): Asked one; last asked {key}\n" in text
    assert f"- {never.id} (LATER): Never asked; last asked never; overdue" in text and "Done one" not in text


@pytest.mark.criterion("AC-236")
def test_with_question_index_unset_nothing_is_written_or_read_outside_the_repo(tmp_path, monkeypatch):
    home = tmp_path / "fakehome"
    home.mkdir()
    for var in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(var, str(home))
    assert from_dict(CONFIG).working.question_index == ""
    a = repo(tmp_path, "alpha", "")
    key = started(a)
    q = ask(a, key, "A question")
    assert xrepo.index_paths(a) is None and a.publish_warning == ""
    a.orient(key)
    a.ask_raised([q.id], **kw(key))
    a.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(asked=f"{q.id} raised in chat"))
    assert list(home.iterdir()) == []
    assert [p.name for p in tmp_path.iterdir()] == ["alpha", "fakehome"]


@pytest.mark.criterion("AC-238")
def test_orient_names_other_repos_overdue_questions_in_one_line_and_never_its_own(tmp_path, index):
    a, b = repo(tmp_path, "alpha", index), repo(tmp_path, "beta", index)
    ka = started(a)
    q1, q2 = ask(a, ka, "One"), ask(a, ka, "Two")  # never asked: overdue
    a.session_start(actor=ACTOR)  # publishes
    kb = started(b)
    out = b.orient(kb)
    line = f"also 2 overdue questions in other repos: alpha {q1.id}, {q2.id}"
    assert f"## Other repos' overdue questions: one line to the owner\n{line}\n" in out
    assert out.count("also ") == 1 and "One" not in out.split("## Other repos'")[1].split("\n## ")[0]  # a count and ids, never the text
    assert "Other repos' overdue" not in a.orient(ka)  # its own shard does not count
    assert [s["repo"] for s in xrepo.read_others(a)[0]] == ["beta"]  # beta started too, and published: only alpha's own shard is left out


@pytest.mark.criterion("AC-238")
def test_the_days_rule_is_reapplied_when_the_shard_is_read(tmp_path, index):
    a, b = repo(tmp_path, "alpha", index), repo(tmp_path, "beta", index)
    ka = started(a)
    q = ask(a, ka, "Fresh")
    a.ask_raised([q.id], **kw(ka))
    a.session_start(actor=ACTOR)
    [shard] = shards(index)
    assert json.loads(shard.read_text(encoding="utf-8"))["questions"][0]["overdue"] is False
    kb = started(b)
    assert xrepo.overdue_line(b) == ""  # asked today: not overdue
    assert "Other repos' overdue" not in b.orient(kb)
    later = Engine(b.root, today=lambda: TODAY + dt.timedelta(days=8))
    assert xrepo.overdue_line(later) == f"also 1 overdue question in other repos: alpha {q.id}"
    edge = Engine(b.root, today=lambda: TODAY + dt.timedelta(days=b.w.ask_overdue_days))  # exactly the threshold: overdue (>=)
    assert xrepo.overdue_line(edge) == f"also 1 overdue question in other repos: alpha {q.id}"
    day_before = Engine(b.root, today=lambda: TODAY + dt.timedelta(days=b.w.ask_overdue_days - 1))
    assert xrepo.overdue_line(day_before) == ""


@pytest.mark.criterion("AC-238")
def test_orient_has_no_cross_repo_part_when_nothing_is_overdue(tmp_path, index):
    a, b = repo(tmp_path, "alpha", index), repo(tmp_path, "beta", index)
    ka = started(a)
    q = ask(a, ka, "Fresh")
    a.ask_raised([q.id], **kw(ka))
    a.session_start(actor=ACTOR)
    assert "Other repos' overdue" not in b.orient(started(b))
    kb = started(b)
    own = ask(b, kb, "Beta's own, never asked").id
    b.session_start(actor=ACTOR)  # the control: once beta publishes an overdue question, alpha's orient says so
    assert f"beta {own}" in a.orient(ka)


@pytest.mark.criterion("AC-238")
def test_a_shard_of_a_vanished_repo_and_a_malformed_shard_are_skipped(tmp_path, index):
    a, b = repo(tmp_path, "alpha", index), repo(tmp_path, "beta", index)
    ka = started(a)
    q = ask(a, ka, "One")
    a.session_start(actor=ACTOR)
    d = index.with_name(index.stem + ".d")
    gone = {"repo": "ghost", "root": (tmp_path / "ghost").as_posix(), "questions": [{"id": "ASK-9", "last_asked": ""}]}
    (d / "ghost-00000000.json").write_text(json.dumps(gone), encoding="utf-8")  # its root does not exist
    (d / "broken-00000000.json").write_text("{not json", encoding="utf-8")
    (d / "shapeless-00000000.json").write_text(json.dumps({"repo": "x"}), encoding="utf-8")
    out = b.orient(started(b))
    assert f"also 1 overdue question in other repos: alpha {q.id}; 2 shards unreadable\n" in out
    assert "ghost" not in out
    b.session_start(actor=ACTOR)  # publishing re-renders the index from the live shards only
    assert "ghost" not in index.read_text(encoding="utf-8")


@pytest.mark.criterion("AC-236")
def test_an_unwritable_index_never_fails_session_start_or_close(tmp_path, index):
    index.mkdir(parents=True)  # the index path is a directory: os.replace cannot put a file there
    a = repo(tmp_path, "alpha", index)
    key = started(a)
    assert a.publish_warning.startswith("warning: question index not written")
    code, reply = ops.OPS["session_start"].call(Engine(a.root, today=lambda: TODAY), ops.Caller(actor=ACTOR))  # the reply callers see, CLI or MCP
    assert code == 0 and "\nwarning: question index not written" in reply
    out = a.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(asked="none raised"))
    assert "closed" in out and "\nwarning: question index not written" in out
    assert a.read_ledger().get(key).kind == "close"
    assert [p for p in index.iterdir() if p.is_file()] == []  # no temp file left behind


@pytest.mark.criterion("AC-236")
def test_session_close_republishes_so_a_raised_question_stops_counting_overdue(tmp_path, index):
    a = repo(tmp_path, "alpha", index)
    key = started(a)
    q = ask(a, key, "Raise me")
    xrepo.publish(a, key)
    assert json.loads(shards(index)[0].read_text(encoding="utf-8"))["questions"][0]["overdue"] is True
    a.ask_raised([q.id], **kw(key))
    a.session_close(key, actor=ACTOR, rows="x", summary=["y"], receipts=receipts(asked=f"{q.id} raised in chat"))
    assert json.loads(shards(index)[0].read_text(encoding="utf-8"))["questions"][0]["overdue"] is False
    assert "overdue" not in index.read_text(encoding="utf-8").split("## alpha")[1]


@pytest.mark.criterion("AC-236")
def test_two_clones_with_one_folder_name_get_two_shards(tmp_path, index):
    (tmp_path / "x").mkdir()
    (tmp_path / "y").mkdir()
    a, b = repo(tmp_path / "x", "proj", index), repo(tmp_path / "y", "proj", index)
    started(a)
    started(b)
    assert len(shards(index)) == 2
    assert xrepo.shard_name(a.root) != xrepo.shard_name(b.root)
    assert index.read_text(encoding="utf-8").count("## proj (") == 2


@pytest.mark.criterion("AC-237")
@pytest.mark.parametrize("value", ["owner-questions.md", "./x/owner-questions.md", "x/y.md"])
def test_config_refuses_a_relative_question_index(value):
    cfg = copy.deepcopy(CONFIG)
    cfg["working"]["question_index"] = value
    with pytest.raises(Refusal, match="question_index") as exc:
        from_dict(cfg)
    assert "~" in exc.value.remedy
    for ok in ("~/.claude/owner-questions.md", os.path.abspath("owner-questions.md"), ""):
        cfg["working"]["question_index"] = ok
        assert from_dict(cfg).working.question_index == ok


@pytest.mark.criterion("AC-238")
def test_the_cross_repo_line_is_cut_after_its_bound_and_names_the_index(tmp_path, index):
    a, b = repo(tmp_path, "alpha", index), repo(tmp_path, "beta", index)
    ka = started(a)
    ids = [ask(a, ka, f"Q{i}").id for i in range(11)]
    a.session_start(actor=ACTOR)
    line = xrepo.overdue_line(b)
    assert line.startswith(f"also {len(ids)} overdue questions in other repos: alpha {ids[0]}, ")
    assert ids[7] in line and ids[8] not in line  # the bound is eight ids
    assert line.endswith(f"(+3 more: {index})")
    tiny = repo(tmp_path, "tiny", index, orient_max_bytes=1500)
    out = tiny.orient(started(tiny))
    assert len(out.encode("utf-8")) <= tiny.w.orient_max_bytes  # AC-17: the cap holds with the part in
