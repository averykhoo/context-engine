"""CE-187 (DEC-162): an owner's own decision is born ACCEPTED, an agent's call is born PROVISIONAL
and stays so until `decision accept <ids>` marks it reviewed, in one write and ONE op line; the
born-ACCEPTED rule applied at rest (`--owners`); `decision set` and `record new` refuse what only
the op may write; lint (G-W4) fails an agent's call ACCEPTED with no logged accept, and G-D0 a
kit-block repo whose enum lacks ACCEPTED. CE-237 (DEC-342): `decision accept` writes `accepted_by` from the
caller's actor and `covered_by` (an owner record, or `gap`); a caller that is not the owner needs one of them
for an agent's call, and is refused while the call's refs name an open question; lint (G-W4) fails an agent's
call ACCEPTED without `accepted_by` unless the accept line that named it predates the key."""

import collections
import datetime as dt
import json
import subprocess

import pytest

from context_engine import commit as C
from context_engine import decisions as D
from context_engine import guards as G
from context_engine import ops as engine_ops
from context_engine.cli import main
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import ASK_BODY, _toml

S, ACTOR = "2026-11-07d", "claude-code/test"
OWNER = "human:owner"
W = {"session": S, "actor": ACTOR}
WO = {"session": S, "actor": OWNER}
STATUSES = ["BUILT", "ACCEPTED", "PROVISIONAL", "DEFERRED", "SUPERSEDED", "REJECTED"]
LISTS = {k: "list" for k in ("tags", "supersedes", "superseded_by", "relaxes", "narrowed_by", "creates", "amends", "retires", "tasks", "code", "refs")}
LISTS["superseded_by"] = "path"  # OKF v0.3: one path (CE-269)
BOARD = {"enums": {"state": ["open", "closed"], "pri": ["NOW", "NEXT", "LATER", "SOMEDAY"]}, "types": {"created": "date", "moved": "key", "updated": "key", "closed": "key", "deps": "list", "last_asked": "key"}}


def config(statuses=STATUSES):
    return {
        "engine": {"oplog": "ops.jsonl", "lockfile": ".context/engine.lock", "bundles": ["decisions"]},
        "kinds": {
            "task": {"type": "Task", "prefix": "CE", "dir": "tasks", "mode": "replaced", "required": ["title", "pri", "state", "created"], **BOARD},
            "question": {"type": "Question", "prefix": "ASK", "dir": "tasks", "mode": "replaced", "required": ["title", "pri", "state", "created"], **BOARD},
            "decision": {"type": "Decision", "prefix": "DEC", "dir": "decisions", "mode": "append-only", "required": ["title", "actor", "decided", "session", "decision_status"],
                         "enums": {"decision_status": list(statuses)}, "types": {"decided": "date", "session": "key", **LISTS}},
        },
        "working": {"board": ["task", "question"], "task": "task", "question": "question", "decision": "decision"},
    }


def engine(root, statuses=STATUSES):
    (root / "context.toml").write_text(_toml(config(statuses)), encoding="utf-8")
    return Engine(root, today=lambda: dt.date(2026, 11, 7))


@pytest.fixture
def eng(tmp_path):
    return engine(tmp_path)


def new(e, actor="owner", status=None, title="A decision", **fields):
    raw = {"actor": actor, **({"decision_status": status} if status else {}), **fields}
    body = "The owner said: do it.\n" if "ruled_by" not in fields else "Owner: *\"you decide\"*\n\n## Ruling\n\nRuled by fable: this way.\n"
    return e.record_new("decision", title, body, raw, **W).id


def status(e, rid):
    return e.store.get(rid).doc.get("decision_status")


def lines(e):
    p = e.root / "ops.jsonl"
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def snapshot(e):
    return {p.name: p.read_bytes() for p in (e.root / "decisions").glob("*.md")}, (e.root / "ops.jsonl").read_bytes()


# -- born ACCEPTED, born PROVISIONAL ---------------------------------------------------------------


def test_an_owners_own_decision_is_born_accepted_and_an_agents_call_provisional(eng):
    assert status(eng, new(eng)) == "ACCEPTED"
    assert status(eng, new(eng, actor="human:morgan")) == "ACCEPTED"
    assert status(eng, new(eng, actor="Owner")) == "ACCEPTED"  # any case (CE-138)
    assert status(eng, new(eng, actor=ACTOR)) == "PROVISIONAL"
    assert status(eng, new(eng, actor=G.DELEGATED_ACTOR, ruled_by="claude-code/fable")) == "PROVISIONAL"
    assert status(eng, new(eng, status="BUILT")) == "BUILT"  # what became of it, taken as given
    assert status(eng, new(eng, actor=ACTOR, status="REJECTED")) == "REJECTED"
    # a ruling with the owner's own actor (G-I3 off, or a hand edit) is still the ruler's call
    assert not D.owners_own({"actor": "owner", "ruled_by": "claude-code/fable"}) and not D.owners_own({"actor": "owner", "ruled_by": ""})


@pytest.mark.parametrize("actor", ["owner asked", "owner + agent", "owner/claude-code", "the owner", "human:morgan and claude", "claude-code/owner", "human:", ""])
def test_an_actor_that_only_mentions_the_owner_is_not_the_owners_own(tmp_path, actor):
    # the whole actor is one human, or the decision skips review: born ACCEPTED, swept by --owners, exempt from G-W4
    assert not D.owners_own({"actor": actor})
    if not actor:
        return
    e = engine(tmp_path)
    rid = new(e, actor=actor)
    assert status(e, rid) == "PROVISIONAL", "an agent-side call is never born ACCEPTED"
    with pytest.raises(Refusal, match="no owner's decision is PROVISIONAL"):
        e.decision_accept([], owners=True, **W)  # --owners does not sweep it up
    path = e.store.get(rid).path
    path.write_bytes(path.read_bytes().replace(b"decision_status: PROVISIONAL\n", b"decision_status: ACCEPTED\n"))
    assert [f.guard for f in e.lint() if f.guard == "G-W4"] == ["G-W4"], "ACCEPTED by hand, it needs a logged accept"


def test_record_new_refuses_provisional_on_owner_words_and_accepted_on_an_agents_call(eng):
    with pytest.raises(Refusal, match="the owner's own .* would be created PROVISIONAL") as r:
        new(eng, status="PROVISIONAL")
    assert "drop `--set decision_status=PROVISIONAL`" in r.value.remedy
    with pytest.raises(Refusal, match="an agent's call .* would be created ACCEPTED") as r:
        new(eng, actor=ACTOR, status="ACCEPTED")
    assert "decision accept <id>" in r.value.remedy
    with pytest.raises(Refusal, match="ruled_by: claude-code/fable.* would be created ACCEPTED"):
        new(eng, actor=G.DELEGATED_ACTOR, status="ACCEPTED", ruled_by="claude-code/fable")
    assert not (eng.root / "decisions").exists() or not list((eng.root / "decisions").glob("*.md"))


def test_a_repo_whose_enum_lacks_accepted_is_born_provisional_as_before_and_accept_refuses(tmp_path):
    e = engine(tmp_path, [s for s in STATUSES if s != "ACCEPTED"])
    rid = new(e, status="PROVISIONAL")  # not refused: the repo has not upgraded its enum
    assert status(e, new(e)) == "PROVISIONAL" and status(e, rid) == "PROVISIONAL"
    with pytest.raises(Refusal, match="enum in context.toml has no ACCEPTED") as r:
        e.decision_accept([rid], **W)
    assert "context.toml.template" in r.value.remedy


def _ask(e):
    (e.root / "tasks").mkdir(exist_ok=True)
    return e.ask_new("Which way?", body=ASK_BODY, **W).id


def test_ask_answer_is_born_accepted_and_a_delegated_ruling_provisional(eng):
    eng.ask_answer(_ask(eng), "this way", title="This way", **W)
    eng.ask_answer(_ask(eng), "you decide", title="Fable's way", ruling="that way", ruled_by="claude-code/fable", **W)
    by = {r.doc.get("title"): r.doc for r in eng.store.heads("decision")}
    assert (by["This way"].get("actor"), by["This way"].get("decision_status")) == ("owner", "ACCEPTED")
    assert (by["Fable's way"].get("ruled_by"), by["Fable's way"].get("decision_status")) == ("claude-code/fable", "PROVISIONAL")


# -- decision accept -------------------------------------------------------------------------------


def test_accept_takes_ids_and_ranges_in_one_write_and_one_op_line(eng):
    calls = [new(eng, actor=ACTOR, title=f"Call {n}") for n in range(1, 6)]
    assert calls == ["DEC-1", "DEC-2", "DEC-3", "DEC-4", "DEC-5"]
    before = len(lines(eng))
    out = eng.decision_accept(["DEC-1..3", "DEC-5", "DEC-2"], gap=True, **W)
    assert out == "accepted 4: DEC-1..3, DEC-5 (one `accept` op line)"
    assert [status(eng, i) for i in calls] == ["ACCEPTED", "ACCEPTED", "ACCEPTED", "PROVISIONAL", "ACCEPTED"]
    added = lines(eng)[before:]
    assert len(added) == 1, added
    (line,) = added
    paths = [eng.store._rel(eng.store.get(i).path) for i in ("DEC-1", "DEC-2", "DEC-3", "DEC-5")]
    assert (line["op"], line["id"], line["ids"], line["paths"], line["path"], line["fields"], line["session"], line["actor"]) == (
        "accept", "DEC-1..3, DEC-5", ["DEC-1", "DEC-2", "DEC-3", "DEC-5"], paths, paths[0], ["decision_status", "accepted_by", "covered_by"], S, ACTOR)
    assert C.op_paths(line) == paths
    assert eng.lint_working() == [] or all(f.guard != "G-W4" for f in eng.lint_working())
    assert [f for f in eng._decision_status_failures()] == []
    for i in ("DEC-1", "DEC-5"):  # the body and its stamp never move
        doc = eng.store.get(i).doc
        assert doc.get("body_sha") and eng.store.body_problem(eng.store.config.kind("decision"), doc) is None


def test_accept_refuses_an_unknown_id_a_decision_not_provisional_and_a_superseded_one_writing_nothing(eng):
    a, built, b = new(eng, actor=ACTOR), new(eng, status="BUILT"), new(eng, actor=ACTOR)
    old, newer = new(eng, actor=ACTOR, title="Old call"), new(eng, actor=ACTOR, title="New call")
    eng.supersede(old, newer, **W)
    owner = new(eng)  # born ACCEPTED
    keep = snapshot(eng)
    cases = [
        (["DEC-99"], r"no decision DEC-99"),
        ([f"{a}..9"], r"no decision DEC-7\.\.9"),  # a range over numbers no decision has
        ([a, built], rf"only a PROVISIONAL decision is accepted: {built} is BUILT\. Remedy"),
        ([old], rf"{old} is SUPERSEDED \(by {newer}\)"),
        ([owner, b], rf"{owner} is ACCEPTED\. Remedy"),
        ([], r"no decisions to accept"),
        (["DEC-3..1"], r"runs downward"),
        (["DEC-1..CE-3"], r"is not a range of ids"),
        (["CE-1"], r"CE-1 is not a decision"),
    ]
    for ids, says in cases:
        with pytest.raises(Refusal, match=says):
            eng.decision_accept(ids, gap=True, **W)  # the flags are given, so the refusal that fires is the status or the id
        assert snapshot(eng) == keep, ids  # all or nothing: no file and no op line
    assert status(eng, a) == status(eng, b) == "PROVISIONAL"


def test_owners_applies_the_born_accepted_rule_to_decisions_recorded_before_it(tmp_path):
    old = engine(tmp_path, [s for s in STATUSES if s != "ACCEPTED"])  # before the upgrade
    mine, theirs = new(old, status="PROVISIONAL"), new(old, actor="human:morgan", status="PROVISIONAL")
    call = new(old, actor=ACTOR)
    ruled = new(old, actor=G.DELEGATED_ACTOR, ruled_by="claude-code/fable")
    built = new(old, status="BUILT")
    e = engine(tmp_path)  # the upgrade adds ACCEPTED to the enum
    before = len(lines(e))
    assert e.decision_accept([], owners=True, **W) == f"accepted 2: {mine}..{theirs[-1]} (one `accept` op line)"
    assert [status(e, i) for i in (mine, theirs, call, ruled, built)] == ["ACCEPTED", "ACCEPTED", "PROVISIONAL", "PROVISIONAL", "BUILT"]
    assert len(lines(e)) == before + 1
    with pytest.raises(Refusal, match="no owner's decision is PROVISIONAL"):
        e.decision_accept([], owners=True, **W)
    assert e.decision_accept([call], owners=True, gap=True, **W) == f"accepted 1: {call} (one `accept` op line)"  # the ids, with nothing to sweep


def test_decision_set_refuses_accepted_and_names_the_op(eng):
    rid = new(eng, actor=ACTOR)
    with pytest.raises(Refusal, match="does not mark DEC-1 ACCEPTED") as r:
        eng.decision_set(rid, {"decision_status": "ACCEPTED"}, **W)
    assert "decision accept DEC-1" in r.value.remedy and status(eng, rid) == "PROVISIONAL"


# -- a deferred owner decision: one route for a yes (CE-353) -----------------------------------------


@pytest.mark.criterion("AC-292")
def test_both_refusals_on_a_deferred_owner_decision_name_the_new_decision_route(eng):
    old = new(eng, status="DEFERRED")
    before = snapshot(eng)
    for run in (lambda: eng.decision_set(old, {"decision_status": "ACCEPTED"}, **W), lambda: eng.decision_accept([old], **W),
                lambda: eng.decision_accept([old], built=True, **W)):
        with pytest.raises(Refusal) as r:
            run()
        assert "actor=owner" in r.value.remedy and f"decision supersede {old} <new>" in r.value.remedy
        assert snapshot(eng) == before
    for run in (lambda: eng.decision_accept([new(eng, actor=ACTOR, status="DEFERRED")], gap=True, **W),
                lambda: eng.decision_accept([new(eng, title="Standing")], built=True, **W)):
        with pytest.raises(Refusal) as r:  # an agent's deferral, and an owner's decision that stands, have no such route
            run()
        assert "decision supersede" not in r.value.remedy
    newer = new(eng, title="Yes")
    eng.supersede(old, newer, **W)  # the route both name
    assert eng._deferred_owner_decision(old) is None


@pytest.mark.criterion("AC-292")
def test_decision_set_never_makes_the_owners_own_decision_provisional(tmp_path):
    e = engine(tmp_path)
    for rid in (new(e, status="DEFERRED"), new(e)):
        before = snapshot(e)
        with pytest.raises(Refusal, match="does not mark .* the owner's own decision, PROVISIONAL"):
            e.decision_set(rid, {"decision_status": "PROVISIONAL"}, **W)
        assert snapshot(e) == before
    call = new(e, actor=ACTOR, status="DEFERRED")
    e.decision_set(call, {"decision_status": "PROVISIONAL"}, **W)
    assert status(e, call) == "PROVISIONAL"
    old = _upgraded(tmp_path)  # a repo whose enum lacks ACCEPTED keeps its owner decisions PROVISIONAL
    mine = new(old, status="DEFERRED")
    old.decision_set(mine, {"decision_status": "PROVISIONAL"}, **W)
    assert status(old, mine) == "PROVISIONAL"


def test_a_deferred_decision_replaces_nothing_that_stands(eng):
    standing, parked = new(eng), new(eng, status="DEFERRED")
    before = snapshot(eng)
    with pytest.raises(Refusal, match="is DEFERRED, so it settles nothing"):
        eng.supersede(standing, parked, **W)
    assert snapshot(eng) == before
    later = new(eng, status="DEFERRED")
    assert eng.supersede(parked, later, **W).startswith(f"{parked}: SUPERSEDED by {later}")
    dropped = new(eng, status="REJECTED")
    assert eng.supersede(dropped, new(eng, status="DEFERRED"), **W).startswith(f"{dropped}: SUPERSEDED by ")
    yes = new(eng, title="Yes")
    assert eng.supersede(later, yes, **W).startswith(f"{later}: SUPERSEDED by {yes}")


# -- lint: an agent's call accepted by hand ---------------------------------------------------------


def test_g_w4_fails_an_agents_call_accepted_by_hand_and_passes_one_the_op_accepted(eng):
    hand, op, owner = new(eng, actor=ACTOR, title="By hand"), new(eng, actor=ACTOR, title="By the op"), new(eng)
    path = eng.store.get(hand).path
    path.write_bytes(path.read_bytes().replace(b"decision_status: PROVISIONAL\n", b"decision_status: ACCEPTED\n"))
    eng.decision_accept([op], gap=True, **W)
    got = [(f.guard, f.path, f.message) for f in eng.lint() if f.guard == "G-W4"]
    assert got == [("G-W4", eng.store._rel(path), f"{hand} is an agent's call (`actor: {ACTOR}`) and ACCEPTED, but no `decision accept` of it is logged, so nothing records that it was reviewed")], got
    assert status(eng, owner) == "ACCEPTED"  # born so: no line needed


# -- the one op line is carried whole --------------------------------------------------------------


def test_a_line_for_many_records_is_carried_with_every_file_it_names():
    mine = json.dumps({"session": "a", "op": "accept", "id": "DEC-1..2", "path": "d/DEC-1.md", "paths": ["d/DEC-1.md", "d/DEC-2.md"]})
    theirs = json.dumps({"session": "b", "op": "set", "id": "DEC-2", "path": "d/DEC-2.md"})
    other = json.dumps({"session": "b", "op": "accept", "id": "DEC-3..4", "path": "d/DEC-3.md", "paths": ["d/DEC-3.md", "d/DEC-4.md"]})
    taken, left = C.select([mine, theirs, other], "a")
    assert taken == [mine, theirs] and left == [other]  # DEC-2's file holds both sessions' writes
    assert C.select([theirs, other], "a", given=("d/DEC-4.md",)) == ([other], [theirs])  # a given path in `paths` takes the line


def test_g_w7_names_every_file_a_line_for_many_records_names_that_is_not_in_the_tree(eng):
    a, b = new(eng, actor=ACTOR), new(eng, actor=ACTOR)
    eng.decision_accept([a, b], gap=True, **W)
    gone = eng.store.get(b).path
    rel = eng.store._rel(gone)
    gone.unlink()
    got = [f.message for f in G.op_records(eng)]
    assert got == [f"line 2 (new {b}, session {S}) and 1 more name {rel}, which is not in the tree: the op line was committed without the record it wrote"], got
    log = eng.root / "ops.jsonl"  # the accept line alone names it: it is still found
    log.write_text("".join(ln + "\n" for ln in log.read_text(encoding="utf-8").splitlines() if '"op": "new"' not in ln), encoding="utf-8")
    assert [f.message for f in G.op_records(eng)] == [f"line 1 (accept DEC-1..2, session {S}) names {rel}, which is not in the tree: the op line was committed without the record it wrote"]


def git(root, *args):
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    return p.stdout


def test_commit_carries_every_decision_an_accept_line_names(tmp_path):
    e = engine(tmp_path)
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "user.email", "t@example.com")
    git(tmp_path, "config", "user.name", "T")
    ids = [new(e, actor=ACTOR, title=f"Call {n}") for n in range(1, 4)]
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "three calls")
    e.decision_accept(["DEC-1..3"], gap=True, **W)
    e.commit([], "the review", **W)
    shown = set(git(tmp_path, "show", "--name-only", "--format=", "HEAD").split())
    assert shown == {"ops.jsonl", *(e.store._rel(e.store.get(i).path) for i in ids)}, shown
    assert git(tmp_path, "status", "--porcelain").strip() == ""


# -- the CLI and the MCP tool ------------------------------------------------------------------------


def test_the_cli_and_the_tool_accept_ids_and_ranges(eng):
    for n in range(1, 5):
        new(eng, actor=ACTOR, title=f"Call {n}")
    base = ["--root", str(eng.root), "--session", S, "--actor", ACTOR]
    assert main([*base, "decision", "accept", "DEC-1..2,", "DEC-4", "--gap"]) == 0
    code, out = engine_ops.OPS["decision_accept"].call(Engine(eng.root), engine_ops.Caller(S, ACTOR), ids=["DEC-3"], gap=True)
    assert (code, out) == (0, "accepted 1: DEC-3 (one `accept` op line)")
    assert [status(eng, f"DEC-{n}") for n in range(1, 5)] == ["ACCEPTED"] * 4
    assert main([*base, "decision", "accept"]) == 2  # neither ids nor --owners: refused


def test_ranges_spell_out_and_fold_back():
    assert D.expand_ids(["DEC-86..90", "DEC-92", "DEC-92..DEC-93"]) == ["DEC-86", "DEC-87", "DEC-88", "DEC-89", "DEC-90", "DEC-92", "DEC-93"]
    assert D.compact_ids(["DEC-86", "DEC-87", "DEC-88", "DEC-90", "DEC-133", "D-1", "D-2"]) == "DEC-86..88, DEC-90, DEC-133, D-1..2"
    with pytest.raises(Refusal, match="holds 501 ids"):
        D.expand_ids(["DEC-1..501"])


def test_g_d0_fails_a_kit_repo_whose_decision_enum_lacks_accepted(tmp_path):
    """`init` never edits an existing context.toml, so a repo upgraded from a kit before CE-187
    keeps an enum without ACCEPTED: its owner decisions would be born PROVISIONAL, against its
    contract, with a clean lint."""
    from context_engine import bootstrap as B
    from context_engine.cli import run
    from test_kit import _fill_gate

    def d0() -> list[str]:
        return [ln.split(". Remedy:")[0] for ln in run(["--root", str(tmp_path), "lint"])[1].splitlines() if ln.startswith("G-D0")]

    B.init(tmp_path, {"task": "TK"})
    _fill_gate(tmp_path)
    assert d0() == []
    cfg = tmp_path / "context.toml"
    text = cfg.read_text(encoding="utf-8")
    assert text.count('"ACCEPTED", ') == 1
    cfg.write_text(text.replace('"ACCEPTED", ', ""), encoding="utf-8")
    assert d0() == ["G-D0 context.toml: the decision kind's `decision_status` enum has no ACCEPTED, the status the kit's contract gives an owner's decision at birth (CE-187)"], d0()


# -- CE-237 (DEC-342): who accepted, and what the acceptance rests on ------------------------------------


def _accepted(e, rid):
    return e.store.get(rid).doc


def test_accept_writes_accepted_by_and_covered_by_from_the_caller_and_the_flags(eng):
    owner_rec = new(eng, title="Owner words")  # DEC-1, the owner's own decision: born ACCEPTED
    a, b, c = (new(eng, actor=ACTOR, title=f"Call {n}") for n in (1, 2, 3))
    before = len(lines(eng))
    eng.decision_accept([a], covered_by=owner_rec, **W)  # a reviewer, covered
    eng.decision_accept([b], gap=True, **W)  # a reviewer, a gap
    eng.decision_accept([c], **WO)  # the owner: no flag needed
    assert [(_accepted(eng, i).get("accepted_by"), _accepted(eng, i).get("covered_by")) for i in (a, b, c)] == [(ACTOR, owner_rec), (ACTOR, "gap"), (OWNER, None)]
    assert [ln["fields"] for ln in lines(eng)[before:]] == [["decision_status", "accepted_by", "covered_by"]] * 2 + [["decision_status", "accepted_by"]]
    assert [f.message for f in eng.lint() if f.guard == "G-W4"] == []


def test_a_caller_that_is_not_the_owner_needs_covered_by_or_gap_for_an_agents_call(eng):
    call, owner_rec = new(eng, actor=ACTOR), new(eng, title="Owner words")
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=rf"accepting the agent's call {call} as {ACTOR}, who is not the owner, needs `--covered-by` or `--gap`") as r:
        eng.decision_accept([call], **W)
    assert "--covered-by <id>" in r.value.remedy and "--gap" in r.value.remedy
    with pytest.raises(Refusal, match="both `--covered-by` and `--gap`"):
        eng.decision_accept([call], covered_by=owner_rec, gap=True, **W)
    with pytest.raises(Refusal, match="both `--covered-by` and `--gap`"):
        eng.decision_accept([call], covered_by=owner_rec, gap=True, **WO)  # the owner is held to it too
    assert snapshot(eng) == keep
    assert status(eng, call) == "PROVISIONAL"
    eng.decision_accept([call], **WO)  # the owner needs neither
    assert (status(eng, call), _accepted(eng, call).get("accepted_by")) == ("ACCEPTED", OWNER)


def test_covered_by_must_name_an_owner_record(eng):
    owner_rec, owner_old, owner_new = new(eng, title="Owner words"), new(eng, title="Owner, old"), new(eng, title="Owner, new")
    eng.supersede(owner_old, owner_new, **W)
    agent_rec, a = new(eng, actor=ACTOR, title="An agent's call"), new(eng, actor=ACTOR, title="The call")
    keep = snapshot(eng)
    for ref, says in (("DEC-99", r"`--covered-by DEC-99` names no record or charter goal"),
                      (agent_rec, rf"`--covered-by {agent_rec}` is not an owner record"),
                      (owner_old, rf"`--covered-by {owner_old}` is not an owner record")):
        with pytest.raises(Refusal, match=says):
            eng.decision_accept([a], covered_by=ref, **W)
        assert snapshot(eng) == keep, ref
    eng.decision_accept([a], covered_by=owner_rec, **W)  # a standing owner decision covers it
    assert _accepted(eng, a).get("covered_by") == owner_rec


def test_a_call_whose_refs_name_an_open_question_waits_for_the_owner_unless_the_owner_accepts(eng):
    ask = _ask(eng)
    call = new(eng, actor=ACTOR, title="Waiting call", refs=ask)
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=rf"{call} refs the open question {ask}, so it waits for the owner's answer") as r:
        eng.decision_accept([call], gap=True, **W)
    assert f"ask answer {ask}" in r.value.remedy
    assert snapshot(eng) == keep and status(eng, call) == "PROVISIONAL"
    other = new(eng, actor=ACTOR, title="Not waiting")
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=rf"{call} refs the open question {ask}"):
        eng.decision_accept([other, call], gap=True, **W)  # one waiting call holds the whole batch
    assert snapshot(eng) == keep
    eng.decision_accept([call], **WO)  # the owner's own acceptance is not held (the owner has the question's answer to give)
    assert status(eng, call) == "ACCEPTED"
    ask2 = _ask(eng)
    call2 = new(eng, actor=ACTOR, title="Later call", refs=ask2)
    eng.ask_answer(ask2, "this way", title="This way", **W)  # the question closes
    eng.decision_accept([call2], gap=True, **W)
    assert status(eng, call2) == "ACCEPTED"


def test_g_w4_fails_an_accepted_agents_call_that_lost_accepted_by_unless_a_pre_key_line_named_it(eng):
    stripped, legacy, owner = new(eng, actor=ACTOR, title="Stripped"), new(eng, actor=ACTOR, title="Legacy"), new(eng)
    eng.decision_accept([stripped], gap=True, **W)
    path = eng.store.get(stripped).path
    path.write_bytes(path.read_bytes().replace(f"accepted_by: {ACTOR}\n".encode(), b""))
    lpath = eng.store.get(legacy).path  # accepted by hand, then named by a line an engine before CE-237 wrote
    lpath.write_bytes(lpath.read_bytes().replace(b"decision_status: PROVISIONAL\n", b"decision_status: ACCEPTED\n"))
    rel = eng.store._rel(lpath)
    with (eng.root / "ops.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"session": S, "actor": ACTOR, "op": "accept", "id": legacy, "path": rel, "ids": [legacy], "paths": [rel], "fields": ["decision_status"]}) + "\n")
    got = [(f.path, f.message) for f in eng.lint() if f.guard == "G-W4"]
    assert got == [(eng.store._rel(path), f"{stripped} is an agent's call (`actor: {ACTOR}`) and ACCEPTED, but carries no `accepted_by`, so nothing on it says who accepted it: the owner, or a reviewer")], got
    assert status(eng, owner) == "ACCEPTED"  # born so: needs neither a line nor the key


def test_decision_set_refuses_accepted_by_and_covered_by(eng):
    rid = new(eng, actor=ACTOR)
    for key in ("accepted_by", "covered_by"):
        with pytest.raises(Refusal, match=f"`decision set` does not change a decision's `{key}`") as r:
            eng.decision_set(rid, {key: "DEC-1"}, **W)
        assert "decision accept" in r.value.remedy
    assert eng.store.get(rid).doc.get("accepted_by") is None


def agent_amend(e, rid, text, **kw):
    """An agent's amendment on a decision as the store writes it, past `Engine.amend`'s refusal on an owner's own decision (CE-286): what an old record holds."""
    e.store.amend(rid, text, session=kw["session"], actor=kw["actor"])
    old_at(e)


def old_at(e):
    """Date the op log's last line before the cutoff: the amendment stands for one logged before `decisions.AGENT_AMEND_REFUSED_FROM`."""
    path = e.root / e.store.config.oplog
    rows = path.read_text(encoding="utf-8").splitlines()
    last = json.loads(rows[-1])
    last["at"] = "2026-11-07T10:00:00+08:00"
    rows[-1] = json.dumps(last)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


# -- CE-251: --owners holds back an owner's decision whose amendments hold hand-written text ---------------


def _upgraded(tmp_path):
    return engine(tmp_path, [s for s in STATUSES if s != "ACCEPTED"])  # before the upgrade


def test_owners_holds_back_an_owners_decision_with_a_hand_amendment_and_lists_it(tmp_path):
    old = _upgraded(tmp_path)
    a, b, c, d = (new(old, status="PROVISIONAL", title=t) for t in "ABCD")
    agent_amend(old, b, "Agent decision: also do the other thing.", **W)
    old.correct(c, "The owner said", "sic: the owner", **W)
    agent_amend(old, d, "imported heading note: SUPERSEDED by D-9", **W)  # an import's lead typed into a plain amendment: no `import` op line backs it (CE-286)
    e = engine(tmp_path)
    before = len(lines(e))
    said = e.decision_accept([], owners=True, **W)
    assert said == f"accepted 2: {a}, {c} (one `accept` op line); held 2 with amendments to review: {b} (1 by {ACTOR}), {d} (1 by {ACTOR}); accept each by id once read"
    assert [status(e, i) for i in (a, b, c, d)] == ["ACCEPTED", "PROVISIONAL", "ACCEPTED", "PROVISIONAL"]  # the genuine `corrected:` is swept, the typed lead is not
    assert len(lines(e)) == before + 1 and b not in lines(e)[-1]["ids"] and d not in lines(e)[-1]["ids"]
    assert e.decision_accept([b], **W) == f"accepted 1: {b} (one `accept` op line)"  # by id, the caller's word that it was read
    assert status(e, b) == "ACCEPTED"


def test_owners_refuses_when_every_candidate_is_held_naming_them(tmp_path):
    old = _upgraded(tmp_path)
    ids = [new(old, status="PROVISIONAL", title=t) for t in "AB"]
    agent_amend(old, ids[0], "one call", **W)
    agent_amend(old, ids[1], "another", **W)
    agent_amend(old, ids[1], "and a third", **W)
    e = engine(tmp_path)
    keep = snapshot(e)
    with pytest.raises(Refusal) as r:
        e.decision_accept([], owners=True, **W)
    assert f"held 2 with amendments to review: {ids[0]} (1 by {ACTOR}), {ids[1]} (2 by {ACTOR})" in str(r.value)  # every id named, never a count alone
    assert "decision show <id> --section Amendments" in r.value.remedy
    assert snapshot(e) == keep  # nothing written
    assert [status(e, i) for i in ids] == ["PROVISIONAL"] * 2


def test_hand_amendments_reads_entries_and_skips_op_owned_ones():
    body = (
        "Words.\n\n## Amendments\n\n"
        '- **2026-11-01a (claude-code/x):** corrected: at 3 (+5) inserted "[sic]" after "Wor"\n\n'
        '- **2026-11-01b (claude-code/x):** waived: G-D3 x1 (+4) "text" because: a formula\n\n'
        "- **2026-11-01c (claude-code/x):** imported heading note: SUPERSEDED by D-9\n\n"
        "- **2026-11-02a (claude-code/opus):** Agent decision under D-4.\n  A second line, indented.\n\n"
        "- **2026-11-02b (human:morgan):** Owner: do it.\n\n"
        "- **2026-11-02c (Owner):** the same.\n\n"
        "Loose text, not in entry form.\nA second loose line.\n\n"
        "- **2026-11-03a (claude-code/sonnet):** another call\n"
    )
    assert D.hand_amendments(body) == ["2026-11-02a (claude-code/opus)", "unattributed text", "2026-11-03a (claude-code/sonnet)"]
    assert D.amendment_actors(D.hand_amendments(body)) == ["claude-code/opus", "unattributed text", "claude-code/sonnet"]
    assert D.hand_amendments("Words.\n") == [] and D.hand_amendments("Words.\n\n## Amendments\n") == []
    assert D.hand_amendments(body.replace("\n", "\r\n")) == D.hand_amendments(body)


def test_decision_show_marks_hand_amendments_on_an_owners_decision(eng):
    a, b, call = new(eng, title="A"), new(eng, title="B"), new(eng, actor=ACTOR, title="Call")
    agent_amend(eng, b, "an agent's note", **W)
    agent_amend(eng, call, "an agent's note", **W)
    assert "amendments:" not in eng.decision_show(a)
    assert f"amendments: 1 by {ACTOR} (not covered by an owner's acceptance)\n" in eng.decision_show(b)
    assert "amendments:" not in eng.decision_show(call)  # an agent's call is its own to review


def test_the_cli_and_the_tool_name_every_held_decision(tmp_path, capsys):
    old = _upgraded(tmp_path)
    clean = new(old, status="PROVISIONAL", title="Clean")
    ids = [new(old, status="PROVISIONAL", title=f"T{n}") for n in range(1, 9)]
    for i in ids:
        agent_amend(old, i, "a call", **W)
    e = engine(tmp_path)
    base = ["--root", str(e.root), "--session", S, "--actor", ACTOR]
    code, out = engine_ops.OPS["decision_accept"].call(Engine(e.root), engine_ops.Caller(S, ACTOR), owners=True)
    assert code == 0 and out.startswith(f"accepted 1: {clean} ")
    assert all(f"{i} (1 by {ACTOR})" in out for i in ids), out  # all eight named, not a count or a truncated list
    assert main([*base, "decision", "accept", "--owners"]) == 2  # nothing left but held ones: refused, naming each
    err = capsys.readouterr()
    assert all(f"{i} (1 by {ACTOR})" in err.out + err.err for i in ids)


# -- CE-237 (DEC-388): `decision accept --built`, the one path to BUILT for an agent's call -----------------


def _task(e, close=True, mechanical=False):
    (e.root / "tasks").mkdir(exist_ok=True)
    tid = e.new("task", "A task", **W).id
    if close:
        e.close(tid, "done", residuals=["none"], mechanical=mechanical, **W)
    return tid


def _call(e, task="", **kw):
    """An agent's PROVISIONAL call that lists ``task`` (made and closed here when ``task`` is empty)."""
    return new(e, actor=ACTOR, tasks=task or _task(e), **kw)


def test_built_marks_a_reviewed_call_of_a_closed_task_built_with_its_reviewer(eng):
    owner_rec = new(eng, title="Owner words")
    a = _call(eng, title="Call a")
    before = len(lines(eng))
    out = eng.decision_accept([a], covered_by=owner_rec, built=True, **W)
    assert out == f"built 1: {a} (one `accept` op line)"
    doc = _accepted(eng, a)
    assert (doc.get("decision_status"), doc.get("accepted_by"), doc.get("covered_by")) == ("BUILT", ACTOR, owner_rec)
    (line,) = lines(eng)[before:]
    assert (line["op"], line["actor"], line["fields"]) == ("accept", ACTOR, ["decision_status", "accepted_by", "covered_by"])
    assert [f.message for f in eng.lint() if f.guard == "G-W4"] == []


def test_built_keeps_the_reviewer_of_an_accepted_call(eng):
    a = _call(eng)
    eng.decision_accept([a], gap=True, session=S, actor="claude-code/fable")  # the arbiter accepted it
    before = len(lines(eng))
    eng.decision_accept([a], built=True, **W)  # no flag: its basis was checked when it was accepted
    doc = _accepted(eng, a)
    assert (doc.get("decision_status"), doc.get("accepted_by"), doc.get("covered_by")) == ("BUILT", "claude-code/fable", "gap")
    (line,) = lines(eng)[before:]
    assert (line["actor"], line["fields"]) == (ACTOR, ["decision_status", "accepted_by"])  # who marked it built; accepted_by listed, so never legacy
    assert [f.message for f in eng.lint() if f.guard == "G-W4"] == []


def _pre_key(e, rid, by):
    """``rid`` ACCEPTED by hand and named by an `accept` line an engine before CE-237 wrote (no `accepted_by` in its fields)."""
    p = e.store.get(rid).path
    p.write_bytes(p.read_bytes().replace(b"decision_status: PROVISIONAL\n", b"decision_status: ACCEPTED\n"))
    rel = e.store._rel(p)
    with (e.root / "ops.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"session": S, "actor": by, "op": "accept", "id": rid, "path": rel, "ids": [rid], "paths": [rel], "fields": ["decision_status"]}) + "\n")


def test_built_takes_a_pre_key_reviewer_from_its_accept_line(eng):
    a, b = _call(eng, title="Has a line"), _call(eng, title="No line")
    _pre_key(eng, a, "claude-code/opus-old")
    eng.decision_accept([a], gap=True, built=True, **W)
    assert _accepted(eng, a).get("accepted_by") == "claude-code/opus-old"  # not the caller's actor
    p = eng.store.get(b).path  # ACCEPTED by hand, no line names it
    p.write_bytes(p.read_bytes().replace(b"decision_status: PROVISIONAL\n", b"decision_status: ACCEPTED\n"))
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=rf"no logged `accept` names {b}"):
        eng.decision_accept([b], gap=True, built=True, **W)
    assert snapshot(eng)[0][eng.store.get(b).path.name] == keep[0][eng.store.get(b).path.name] and _accepted(eng, b).get("accepted_by") is None


def test_built_needs_covered_by_or_gap_from_a_non_owner_like_accept(eng):
    prov, legacy, keyed = _call(eng, title="Provisional"), _call(eng, title="Pre-key"), _call(eng, title="Keyed")
    _pre_key(eng, legacy, ACTOR)
    eng.decision_accept([keyed], gap=True, **W)
    keep = snapshot(eng)
    for rid in (prov, legacy):
        with pytest.raises(Refusal, match=rf"accepting the agent's call {rid} as {ACTOR}, who is not the owner, needs `--covered-by` or `--gap`"):
            eng.decision_accept([rid], built=True, **W)
    assert snapshot(eng) == keep
    eng.decision_accept([keyed], built=True, **W)  # the keyed one needs none
    eng.decision_accept([prov, legacy], built=True, **WO)  # the owner needs none
    assert [status(eng, i) for i in (prov, legacy, keyed)] == ["BUILT"] * 3


@pytest.mark.parametrize("built", [False, True])
def test_covered_by_must_name_an_owner_record_with_or_without_built(eng, built):
    agent_rec, a = new(eng, actor=ACTOR, title="An agent's call"), _call(eng, title="The call")
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=rf"`--covered-by {agent_rec}` is not an owner record"):
        eng.decision_accept([a], covered_by=agent_rec, built=built, **W)
    assert snapshot(eng) == keep


def test_built_applies_the_open_question_refusal_to_an_accepted_call_too(eng):
    ask = _ask(eng)
    a = _call(eng, title="Waiting", refs=ask)
    eng.decision_accept([a], **WO)  # the owner accepted it with the question open
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=rf"{a} refs the open question {ask}"):
        eng.decision_accept([a], built=True, **W)
    assert snapshot(eng) == keep and status(eng, a) == "ACCEPTED"
    eng.decision_accept([a], built=True, **WO)  # the owner is not held
    assert status(eng, a) == "BUILT"


@pytest.mark.parametrize("why", ["open", "none", "mechanical", "unknown"])
def test_built_refuses_a_call_whose_task_is_open_missing_or_closed_by_housekeeping(eng, why):
    if why == "none":
        a = new(eng, actor=ACTOR)
        says = rf"{a} lists no task"
    else:
        tid = {"open": lambda: _task(eng, close=False), "mechanical": lambda: _task(eng, mechanical=True), "unknown": lambda: _task(eng)}[why]()
        a = new(eng, actor=ACTOR, tasks=tid)
        if why == "unknown":  # no operation writes a stray entry (CE-329), so it is planted by hand
            p = eng.store.get(a).path
            p.write_bytes(p.read_bytes().replace(tid.encode(), b"CE-99"))
        says = {"open": rf"{a}'s task {tid} is open, not closed", "mechanical": rf"{a}'s task {tid} was closed by housekeeping", "unknown": rf"{a} lists CE-99, which is no task"}[why]
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=says):
        eng.decision_accept([a], gap=True, built=True, **W)
    assert snapshot(eng) == keep and status(eng, a) == "PROVISIONAL"


def test_built_refuses_other_source_states_and_accept_still_refuses_accepted(eng):
    a = _call(eng, title="Accepted")
    eng.decision_accept([a], gap=True, **W)
    built = _call(eng, title="Built")
    eng.decision_accept([built], gap=True, built=True, **W)
    rej = _call(eng, title="Rejected")
    eng.decision_set(rej, {"decision_status": "REJECTED"}, **W)
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=rf"only a PROVISIONAL decision is accepted: {a} is ACCEPTED"):
        eng.decision_accept([a], gap=True, **W)  # plain accept still takes PROVISIONAL only
    with pytest.raises(Refusal, match=rf"only a PROVISIONAL or ACCEPTED decision is marked BUILT: {built} is BUILT; {rej} is REJECTED"):
        eng.decision_accept([built, rej], gap=True, built=True, **W)
    assert snapshot(eng) == keep


def test_built_refuses_the_owners_own_decision_and_the_owners_flag(eng):
    owner = new(eng, title="Owner words")
    t = _task(eng)
    eng.link(owner, t, "tasks", **W)
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=rf"does not take the owner's own decision {owner}") as r:
        eng.decision_accept([owner], built=True, **WO)
    assert "decision set" in r.value.remedy
    with pytest.raises(Refusal, match="`--built` takes ids"):
        eng.decision_accept([], owners=True, built=True, **WO)
    assert snapshot(eng) == keep


def test_built_never_overwrites_an_existing_covered_by(eng):
    owner_rec = new(eng, title="Owner words")
    a = _call(eng)
    eng.decision_accept([a], covered_by=owner_rec, **W)
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=rf"{a} is already covered by {owner_rec}, not gap"):
        eng.decision_accept([a], gap=True, built=True, **W)
    assert snapshot(eng) == keep
    eng.decision_accept([a], covered_by=owner_rec, built=True, **W)  # the same basis is no change
    assert _accepted(eng, a).get("covered_by") == owner_rec


def test_decision_set_refuses_built_on_an_agents_call_but_not_the_owners(eng):
    a, owner = new(eng, actor=ACTOR), new(eng, title="Owner words")
    with pytest.raises(Refusal, match=rf"`decision set` does not mark {a}, an agent's call, BUILT") as r:
        eng.decision_set(a, {"decision_status": "BUILT"}, **W)
    assert f"decision accept {a} --built" in r.value.remedy and status(eng, a) == "PROVISIONAL"
    eng.decision_set(owner, {"decision_status": "BUILT"}, **W)  # the owner's decision moves on the owner's words
    assert status(eng, owner) == "BUILT"


def test_record_new_refuses_an_agents_call_born_built_but_not_the_owners(eng):
    with pytest.raises(Refusal, match="an agent's call .* would be created BUILT") as r:
        new(eng, actor=ACTOR, status="BUILT")
    assert "decision accept <id> --built" in r.value.remedy
    assert status(eng, new(eng, status="BUILT")) == "BUILT"  # the owner's, as given
    assert not [r for r in eng.store.heads("decision") if r.doc.get("actor") == ACTOR]


def test_g_w4_fails_a_built_agents_call_without_accepted_by_after_the_cutover_and_the_remedy_runs(eng):
    def built_by_hand(title, decided, **extra):
        rid = _call(eng, title=title, **extra)
        p = eng.store.get(rid).path
        text = p.read_bytes().replace(b"decision_status: PROVISIONAL\n", b"decision_status: BUILT\n")
        p.write_bytes(text.replace(f"decided: {dt.date(2026, 11, 7).isoformat()}\n".encode(), f"decided: {decided}\n".encode()))
        return rid
    after, before = built_by_hand("After", D.BUILT_REVIEW_FROM), built_by_hand("Before", "2026-10-08")
    imported = built_by_hand("Imported", D.BUILT_REVIEW_FROM, imported_from="docs/old.md")
    marked = _call(eng, title="Marked")
    eng.decision_accept([marked], gap=True, built=True, **W)
    got = [f for f in eng.lint() if f.guard == "G-W4"]
    assert [f.path for f in got] == [eng.store._rel(eng.store.get(after).path)], got
    assert f"{after} is an agent's call" in got[0].message and "carries no `accepted_by`" in got[0].message
    eng.decision_set(after, {"decision_status": "PROVISIONAL"}, **W)  # the remedy: back to PROVISIONAL, then --built, through the engine
    eng.decision_accept([after], gap=True, built=True, **W)
    assert status(eng, after) == "BUILT" and [f for f in eng.lint() if f.guard == "G-W4"] == []
    assert D.BUILT_REVIEW_FROM > "2026-10-08" and before and imported


def test_the_cli_and_the_tool_take_built(eng):
    a, b = _call(eng, title="By the CLI"), _call(eng, title="By the tool")
    base = ["--root", str(eng.root), "--session", S, "--actor", ACTOR]
    assert main([*base, "decision", "accept", a, "--gap", "--built"]) == 0
    code, out = engine_ops.OPS["decision_accept"].call(Engine(eng.root), engine_ops.Caller(S, ACTOR), ids=[b], gap=True, built=True)
    assert (code, out) == (0, f"built 1: {b} (one `accept` op line)")
    assert [status(eng, i) for i in (a, b)] == ["BUILT", "BUILT"]


# -- CE-282: `decision unaccept` takes an acceptance back ------------------------------------------


def _hand_status(eng, rid, to):
    path = eng.store.get(rid).path
    path.write_bytes(path.read_bytes().replace(f"decision_status: {status(eng, rid)}\n".encode(), f"decision_status: {to}\n".encode()))


def test_unaccept_returns_accepted_to_provisional_without_accepted_by_or_covered_by_in_one_line(eng):
    a, b = new(eng, actor=ACTOR, title="A"), new(eng, actor=ACTOR, title="B")
    eng.decision_accept([a, b], gap=True, **W)
    said = eng.decision_unaccept([f"{a}..{b}"], **W)
    for rid in (a, b):
        doc = eng.store.get(rid).doc
        assert doc.get("decision_status") == "PROVISIONAL" and doc.get("accepted_by") is None and doc.get("covered_by") is None
    last = lines(eng)[-1]
    assert last["op"] == "unaccept" and last["ids"] == [a, b] and "accepted_by" in last["fields"] and "one `unaccept` op line" in said
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []


def test_unaccept_repairs_a_provisional_decision_decision_set_left_with_accepted_by(eng):
    rid = new(eng, actor=ACTOR)
    eng.decision_accept([rid], gap=True, **W)
    _hand_status(eng, rid, "PROVISIONAL")  # what `decision set ... PROVISIONAL` left behind
    assert [f.message for f in eng.lint() if f.guard == "G-W4"] and "decision unaccept" in [f.remedy for f in eng.lint() if f.guard == "G-W4"][0]
    eng.decision_unaccept([rid], **W)
    assert eng.store.get(rid).doc.get("accepted_by") is None and [f for f in eng.lint() if f.guard == "G-W4"] == []


def test_g_w4_fails_a_provisional_decision_carrying_accepted_by_or_covered_by(eng):
    rid = new(eng, actor=ACTOR)
    path = eng.store.get(rid).path
    path.write_bytes(path.read_bytes().replace(b"decision_status: PROVISIONAL\n", b"decision_status: PROVISIONAL\naccepted_by: someone\ncovered_by: gap\n"))
    got = [f for f in eng.lint() if f.guard == "G-W4"]
    assert len(got) == 1 and "PROVISIONAL but carries `accepted_by` and `covered_by`" in got[0].message and f"decision unaccept {rid}" in got[0].remedy, got


def test_unaccept_refuses_the_owners_own_built_superseded_and_a_clean_provisional_and_writes_nothing(eng):
    owner, built, clean, sup = new(eng), new(eng, actor=ACTOR, title="B"), new(eng, actor=ACTOR, title="C"), new(eng, actor=ACTOR, title="D")
    eng.decision_accept([built, sup], gap=True, **W)
    _hand_status(eng, built, "BUILT")
    _hand_status(eng, sup, "SUPERSEDED")
    before = snapshot(eng)
    with pytest.raises(Refusal, match="owner's own decision"):
        eng.decision_unaccept([owner], **W)
    with pytest.raises(Refusal, match=rf"{built} is BUILT; {sup} is SUPERSEDED|{built} is BUILT"):
        eng.decision_unaccept([built, sup], **W)
    with pytest.raises(Refusal, match="nothing to undo"):
        eng.decision_unaccept([clean], **W)
    with pytest.raises(Refusal, match="no decisions to unaccept"):
        eng.decision_unaccept([], **W)
    assert snapshot(eng) == before


def test_a_hand_accept_after_an_unaccept_is_red_even_though_an_old_accept_line_names_it(eng):
    """The latest of `accept`/`unaccept` per id stands: the old accept line must not cover a hand re-accept."""
    rid = new(eng, actor=ACTOR)
    eng.decision_accept([rid], gap=True, **W)
    eng.decision_unaccept([rid], **W)
    assert [f for f in eng.lint() if f.guard == "G-W4"] == []
    _hand_status(eng, rid, "ACCEPTED")
    got = [f.message for f in eng.lint() if f.guard == "G-W4"]
    assert len(got) == 1 and "no `decision accept` of it is logged" in got[0], got


# -- CE-278 (DEC-377, DEC-420): `record amend --speaker owner` ---------------------------------------------

OWNER_WORDS = "The owner said: also do the other thing."


def _spoken_held(tmp_path):
    """Two owner decisions PROVISIONAL from before the upgrade: A with an owner-spoken amendment, B with an agent's call."""
    old = _upgraded(tmp_path)
    a, b = (new(old, status="PROVISIONAL", title=t) for t in "AB")
    old.amend(a, OWNER_WORDS, speaker="owner", **W)
    agent_amend(old, b, "Agent decision: also do the other thing.", **W)
    return engine(tmp_path), a, b


def test_an_owner_spoken_amendment_keeps_the_recorder_gets_a_lead_and_is_not_held_back(tmp_path):
    e, a, b = _spoken_held(tmp_path)
    body = e.store.get(a).doc.body
    assert f"- **{S} ({ACTOR}):** owner's words (by owner): {OWNER_WORDS}\n" in body  # the recorder stays in the header
    assert [ln for ln in lines(e) if ln["op"] == "amend" and ln["id"] == a][0]["speaker"] == "owner"
    assert D.hand_amendments(body) == []
    assert D.hand_amendments(e.store.get(b).doc.body) == [f"{S} ({ACTOR})"]
    said = e.decision_accept([], owners=True, **W)
    assert said == f"accepted 1: {a} (one `accept` op line); held 1 with amendments to review: {b} (1 by {ACTOR}); accept each by id once read"
    assert [status(e, i) for i in (a, b)] == ["ACCEPTED", "PROVISIONAL"]
    assert [f for f in e.lint() if f.guard == "G-D10"] == []
    assert "amendments:" not in e.decision_show(a)


def test_a_human_speaker_is_taken_and_a_bad_speaker_is_refused_writing_nothing(eng):
    rid = new(eng)
    eng.amend(rid, "their words", speaker="human:morgan", **W)
    assert "owner's words (by human:morgan): their words" in eng.store.get(rid).doc.body
    keep = snapshot(eng)
    for bad in ("agent", "Owner", "owner asked", "human:", "claude-code/x"):
        with pytest.raises(Refusal, match="neither `owner` nor `human:<id>`") as r:
            eng.amend(rid, "words", speaker=bad, **W)
        assert "never under the owner's name" in r.value.remedy
    with pytest.raises(Refusal, match="opens with the engine's owner's-words lead"):
        eng.amend(rid, "owner's words (by owner): fake", **W)  # no speaker, but the lead typed in
    assert snapshot(eng) == keep
    code, out = engine_ops.OPS["record_amend"].call(Engine(eng.root), engine_ops.Caller(S, ACTOR), id=rid, text="more", speaker="owner")
    assert code == 0
    with pytest.raises(Refusal, match="neither"):
        engine_ops.OPS["record_amend"].call(Engine(eng.root), engine_ops.Caller(S, ACTOR), id=rid, text="more", speaker="agent")


def test_the_cli_takes_speaker(eng, capsys):
    rid = new(eng)
    base = ["--root", str(eng.root), "--session", S, "--actor", ACTOR]
    assert main([*base, "record", "amend", rid, "owner words", "--speaker", "owner"]) == 0
    assert f"({ACTOR}):** owner's words (by owner): owner words" in eng.store.get(rid).doc.body
    assert main([*base, "record", "amend", rid, "words", "--speaker", "agent"]) == 2


def test_lint_fails_an_owner_words_lead_with_no_op_line(tmp_path):
    e, a, b = _spoken_held(tmp_path)
    assert [f for f in e.lint() if f.guard == "G-D10"] == []
    def unlogged():  # the lead-without-op-line failures; a typed lead also changes the logged text (CE-304)
        return [f for f in e.lint() if f.guard == "G-D10" and "logs this owner's-words entry" in f.message]

    path = e.store.get(b).path  # a lead written by hand on an agent's call: it would exempt it from the hold-back
    path.write_text(path.read_text(encoding="utf-8").replace("Agent decision:", "owner's words (by owner): Agent decision:"), encoding="utf-8")
    bad = unlogged()
    assert len(bad) == 1 and bad[0].path.endswith(path.name), [str(x) for x in bad]
    assert f"no `amend` op line of session {S} by {ACTOR} logs this owner's-words entry by owner" in bad[0].message and "record amend --speaker" in bad[0].remedy
    copied = e.store.get(a).path  # a copy of a valid entry has no second op line
    text = copied.read_text(encoding="utf-8")
    entry = f"- **{S} ({ACTOR}):** owner's words (by owner): {OWNER_WORDS}\n"
    copied.write_text(text + "\n" + entry, encoding="utf-8")
    assert len(unlogged()) == 2
    copied.write_text(text.replace("(by owner)", "(by human:zed)"), encoding="utf-8")  # a different speaker than the op line
    assert len(unlogged()) == 2


# -- CE-304: an amendment's words are bound to its op line ------------------------------------------


def _words_red(e):
    return [f for f in e.lint() if f.guard == "G-D10" and "no longer reads as it was logged" in f.message]


@pytest.mark.criterion("AC-293")
@pytest.mark.parametrize("form", ["spoken", "plain", "see"])
def test_an_edited_amendment_is_red(eng, form):
    rid = new(eng) if form != "plain" else new(eng, actor=ACTOR)
    if form == "see":
        eng.amend(rid, None, see=_call_on(eng, rid), **W)
    else:
        eng.amend(rid, OWNER_WORDS, speaker="owner" if form == "spoken" else "", **W)
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []
    path = eng.store.get(rid).path
    text = path.read_text(encoding="utf-8")
    edited = text + "  and more\n" if form == "see" else text.replace("other thing", "another thing")
    assert edited != text
    path.write_text(edited, encoding="utf-8")
    assert len(_words_red(eng)) == 1


@pytest.mark.criterion("AC-293")
def test_a_removed_amendment_or_an_added_indented_line_is_red(eng):
    rid = new(eng)
    bare = eng.store.get(rid).path.read_text(encoding="utf-8")
    eng.amend(rid, OWNER_WORDS, speaker="owner", **W)
    path = eng.store.get(rid).path
    text = path.read_text(encoding="utf-8")
    path.write_text(bare, encoding="utf-8")
    assert len(_words_red(eng)) == 1
    path.write_text(text + "  and do a third thing\n", encoding="utf-8")
    assert len(_words_red(eng)) == 1


def test_one_of_two_identical_amendments_removed_is_red(eng):
    rid = new(eng, actor=ACTOR)
    eng.amend(rid, "the same words", **W)
    path = eng.store.get(rid).path
    once = path.read_text(encoding="utf-8")
    eng.amend(rid, "the same words", **W)
    assert _words_red(eng) == []
    path.write_text(once, encoding="utf-8")
    assert len(_words_red(eng)) == 1


@pytest.mark.parametrize("old,new_", [(S, "2026-10-01z"), (ACTOR, "codex/other-1")])
def test_an_amendments_edited_header_is_red(eng, old, new_):
    rid = new(eng, actor=ACTOR)
    eng.amend(rid, "the words", **W)
    path = eng.store.get(rid).path
    text = path.read_text(encoding="utf-8")
    edited = text.replace(f"- **{S} ({ACTOR}):**", f"- **{S} ({ACTOR}):**".replace(old, new_))
    assert edited != text
    path.write_text(edited, encoding="utf-8")
    assert len(_words_red(eng)) == 1


@pytest.mark.criterion("AC-293")
def test_an_amendment_logged_before_the_hash_is_not_checked(eng):
    rid = new(eng)
    eng.amend(rid, OWNER_WORDS, speaker="owner", **W)
    log = eng.root / eng.store.config.oplog
    rows = [json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()]
    assert rows[-1].pop("sha").startswith("sha256:")
    log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    path = eng.store.get(rid).path
    path.write_text(path.read_text(encoding="utf-8").replace("other thing", "another thing"), encoding="utf-8")
    assert _words_red(eng) == []


@pytest.mark.criterion("AC-293")
def test_the_hash_survives_a_later_amendment_and_crlf(eng):
    rid = new(eng)
    eng.amend(rid, "first line\nsecond line  \n\n- **x (y):** header-shaped\nlast\u2028after\n   ", speaker="owner", **W)
    eng.amend(rid, OWNER_WORDS, speaker="owner", **W)
    assert _words_red(eng) == []
    path = eng.store.get(rid).path
    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    assert _words_red(eng) == []
    path.write_bytes(path.read_bytes().rstrip(b"\r\n"))  # an editor that drops the final newline
    assert _words_red(eng) == []


@pytest.mark.criterion("AC-293")
def test_an_amend_line_under_a_record_whose_kind_is_now_replaced_is_not_checked(eng):
    tid = eng.new("task", "T", **W).id  # as a story moved to the words kind leaves its old id's lines
    with (eng.root / eng.store.config.oplog).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"op": "amend", "id": tid, "session": S, "actor": ACTOR, "sha": "sha256:0", "at": "2026-11-07T10:00:00+08:00"}) + "\n")
    assert _words_red(eng) == []


@pytest.mark.criterion("AC-293")
@pytest.mark.parametrize("header", ["human:morgan", "owner"])
def test_a_hand_written_owner_header_on_an_agents_decision_needs_its_op_line(eng, header):
    call, logged = new(eng, actor=ACTOR), new(eng, actor=ACTOR, title="Logged")
    path = eng.store.get(call).path
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + f"\n\n## Amendments\n\n- **{S} ({header}):** do it\n", encoding="utf-8")
    bad = [f for f in eng.lint() if f.guard == "G-D10"]
    assert len(bad) == 1 and "under an owner's header" in bad[0].message and "--speaker owner" in bad[0].remedy
    path.write_text(path.read_text(encoding="utf-8").split("\n## Amendments")[0], encoding="utf-8")
    eng.amend(logged, "do it", session=S, actor="human:morgan")  # the engine write of an owner-headed entry logs its line
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []


# -- CE-286 (DEC-377 (ii), DEC-403): an agent's call is never written as an amendment to an owner's decision ------


def _call_on(e, owned):
    """An agent's call that refs the owner's decision ``owned``."""
    return new(e, actor=ACTOR, title="The call", refs=f"[{owned}]")


def test_an_agent_amendment_on_an_owners_decision_is_refused_writing_nothing(eng):
    owned = new(eng)
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=r"is the owner's own decision: an agent's call is never written as an amendment to it") as r:
        eng.amend(owned, "I think we should also do the other thing", **W)
    assert f"new decision with refs=[{owned}]" in r.value.remedy and "--see" in r.value.remedy and "--speaker owner" in r.value.remedy
    assert snapshot(eng) == keep
    code, out = engine_ops.OPS["record_amend"].call(Engine(eng.root), engine_ops.Caller(S, OWNER), id=owned, text="the owner's own actor amends")  # (a) an owner actor
    assert code == 0
    eng.amend(owned, "owner words", speaker="owner", **W)  # (b) --speaker owner
    call = _call_on(eng, owned)
    eng.amend(call, "an agent amends its own call", **W)  # an agent's call is its own to amend
    eng.amend(owned, None, see=call, **W)  # (c) --see
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []


def test_see_writes_a_fixed_pointer_only_when_the_decision_refs_the_target(eng):
    owned, other = new(eng), new(eng, title="Other")
    call = _call_on(eng, owned)
    keep = snapshot(eng)
    with pytest.raises(Refusal, match=f"{call} does not ref {other}") as r:
        eng.amend(other, None, see=call, **W)  # DEC-m refs DEC-n only for n = owned
    assert f"refs=[{other}]" in r.value.remedy
    with pytest.raises(Refusal):
        eng.amend(owned, None, see="DEC-99", **W)  # no such decision
    for kw in ({"text": "free text"}, {"speaker": "owner"}):
        with pytest.raises(Refusal, match="takes no text and no --speaker"):
            eng.amend(owned, **{"text": None, **kw}, see=call, **W)
    with pytest.raises(Refusal, match="the engine's pointer entry"):
        eng.amend(owned, f"see {call} (a call recorded as its own decision)", speaker="owner", **W)  # typed by hand
    assert snapshot(eng) == keep
    said = eng.amend(owned, None, see=call, **W)
    assert said == f"{owned}: pointer to {call} added under ## Amendments"
    body = eng.store.get(owned).doc.body
    assert f"- **{S} ({ACTOR}):** see {call} (a call recorded as its own decision)\n" in body
    assert [ln for ln in lines(eng) if ln["op"] == "amend" and ln["id"] == owned][-1]["see"] == call
    assert D.hand_amendments(body) == []  # the pointer is the engine's, not a hand amendment
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []


def test_the_cli_takes_see_with_no_text(eng, capsys):
    owned = new(eng)
    call = _call_on(eng, owned)
    base = ["--root", str(eng.root), "--session", S, "--actor", ACTOR]
    assert main([*base, "record", "amend", owned]) == 2  # neither the words nor --see
    assert main([*base, "record", "amend", owned, "free", "--see", call]) == 2
    assert main([*base, "record", "amend", owned, "--see", call]) == 0
    assert f"see {call} (a call recorded as its own decision)" in eng.store.get(owned).doc.body


def test_lint_fails_a_hand_forged_pointer_lead(eng):
    owned = new(eng)
    call = _call_on(eng, owned)
    path = eng.store.get(owned).path
    text = path.read_text(encoding="utf-8")
    entry = f"- **{S} ({ACTOR}):** see {call} (a call recorded as its own decision)\n"
    path.write_text(text.rstrip("\n") + "\n\n## Amendments\n\n" + entry, encoding="utf-8")  # by hand: no op line
    bad = [f for f in eng.lint() if f.guard == "G-D10"]
    assert len(bad) == 1 and f"no `amend` op line of session {S} by {ACTOR} logs this pointer to {call}" in bad[0].message and "--see" in bad[0].remedy
    assert D.hand_amendments(path.read_text(encoding="utf-8")) == []  # exempt from the hold-back, which is why lint must fail it
    path.write_text(text, encoding="utf-8")
    eng.amend(owned, None, see=call, **W)
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []
    copied = eng.store.get(owned).path
    copied.write_text(copied.read_text(encoding="utf-8") + "\n" + entry, encoding="utf-8")  # a copy has no second op line
    assert len([f for f in eng.lint() if f.guard == "G-D10"]) == 1


def test_lint_fails_a_hand_agent_amendment_on_an_owners_decision_whatever_its_header_says(eng):
    owned = new(eng)
    path = eng.store.get(owned).path
    text = path.read_text(encoding="utf-8")

    def amended(entry):
        path.write_text(text.rstrip("\n") + "\n\n## Amendments\n\n" + entry + "\n", encoding="utf-8")
        return [f for f in eng.lint() if f.guard == "G-D10"]

    assert D.AGENT_AMEND_REFUSED_FROM == "2026-12-09"
    for key in ("2026-12-09a", "2026-12-08z", "2026-11-07d", "whenever"):  # genuine, back-dated, older, dateless: no op line, red
        bad = amended(f"- **{key} (claude-code/x):** an agent's call")
        assert len(bad) == 1 and "no `amend` op line" in bad[0].message and key in bad[0].message and "--see" in bad[0].remedy, key
    bad = amended("- **2026-12-09b (owner):** forged as the owner's own")  # an owner-shaped header needs its op line too
    assert len(bad) == 1 and "no `amend` op line" in bad[0].message
    bad = amended("a free line with no header")
    assert len(bad) == 1 and "unattributed text" in bad[0].message
    path.write_text(text, encoding="utf-8")
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []


def test_lint_dates_an_agent_amendment_on_an_owners_decision_by_its_op_line(eng):
    owned = new(eng)
    agent_amend(eng, owned, "an old call", session="2026-11-07d", actor="claude-code/x")  # logged before the cutoff: visible, green
    assert [f for f in eng.lint() if f.guard == "G-D10"] == []
    eng.store.amend(owned, "a new call", session="2026-11-07d", actor="claude-code/y")  # a back-dated key, but the op line is today
    bad = [f for f in eng.lint() if f.guard == "G-D10"]
    assert len(bad) == 1 and "claude-code/y" in bad[0].message and "on or after 2026-12-09" in bad[0].message
    one = new(eng, title="Other")
    eng.amend(one, "the owner's own", session="2026-12-09b", actor="human:morgan")  # an owner actor's, with its op line
    assert [f for f in eng.lint() if f.guard == "G-D10" and one in f.path] == []
    path = eng.store.get(one).path  # a copied entry has no second op line
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n\n- **2026-12-09b (human:morgan):** the owner's own\n", encoding="utf-8")
    assert len([f for f in eng.lint() if f.guard == "G-D10" and one in f.path]) == 1
    call = new(eng, actor=ACTOR, title="Call")  # an agent's call may take amendments
    cpath = eng.store.get(call).path
    cpath.write_text(cpath.read_text(encoding="utf-8").rstrip("\n") + "\n\n## Amendments\n\n- **2026-12-09a (claude-code/x):** a note\n", encoding="utf-8")
    assert [f for f in eng.lint() if f.guard == "G-D10" and call in f.path] == []
    spoken = new(eng, title="Spoken")  # a `--speaker` op line backs only its own lead, never a hand-written agent entry of the same key and actor
    eng.amend(spoken, OWNER_WORDS, speaker="owner", **W)
    old_at(eng)  # its op line is old: were it counted as plain, it would date (and so pass) the hand entry
    spath = eng.store.get(spoken).path
    spath.write_text(spath.read_text(encoding="utf-8").rstrip("\n") + f"\n- **{S} ({ACTOR}):** a hand-written call\n", encoding="utf-8")
    assert len([f for f in eng.lint() if f.guard == "G-D10" and spoken in f.path]) == 1


# -- CE-405: a repo may start the ban on a later day than the engine's (`[guards] agent_amend_from`) ----------------


def _from(root, since, today=dt.date(2027, 3, 1)):
    """An engine whose config sets `[guards] agent_amend_from` (None leaves it out), reading `today` as given."""
    cfg = {**config(), **({} if since is None else {"guards": {"agent_amend_from": since}})}
    (root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    return Engine(root, today=lambda: today)


def _logged(e, rid, day, actor=ACTOR):
    """An agent's amendment whose op line is dated ``day``, as an engine that still allowed it wrote it."""
    e.store.amend(rid, f"a call of {day}", session=S, actor=actor)
    path = e.root / e.store.config.oplog
    rows = path.read_text(encoding="utf-8").splitlines()
    rows[-1] = json.dumps({**json.loads(rows[-1]), "at": f"{day}T10:00:00+08:00"})
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def test_the_repos_date_moves_the_day_from_which_an_agent_amendment_is_red(tmp_path):
    e = _from(tmp_path, "2027-01-10")
    before, on, after = (new(e, title=t) for t in ("Before", "On", "After"))
    for rid, day in ((before, "2027-01-09"), (on, "2027-01-10"), (after, "2027-01-11")):
        _logged(e, rid, day)
    bad = _g_d10(e)
    assert len(bad) == 2 and _g_d10(e, before) == []
    for rid in (on, after):
        (f,) = _g_d10(e, rid)
        assert "(on or after 2027-01-10)" in f.message and "[guards] agent_amend_from" in f.remedy
    for unset in (None, ""):
        bad = _g_d10(_from(tmp_path, unset))
        assert len(bad) == 3 and all("(on or after 2026-12-09)" in f.message for f in bad), unset


def test_a_repo_date_after_today_is_red_and_the_engines_cutoff_still_applies(tmp_path):
    e = _from(tmp_path, "2027-01-06", today=dt.date(2027, 1, 5))
    old, late = new(e, title="Old"), new(e, title="Late")
    _logged(e, old, "2026-12-08")
    _logged(e, late, "2026-12-09")
    bad = _g_d10(e)
    (cfg,) = [f for f in bad if f.path == "context.toml"]
    assert "2027-01-06, a day after today" in cfg.message and "agent_amend_from" in cfg.remedy
    (f,) = [f for f in bad if f.path != "context.toml"]
    assert f.path == _g_d10(e, late)[0].path and "(on or after 2026-12-09)" in f.message and len(bad) == 2
    assert _g_d10(_from(tmp_path, "2027-01-06", today=dt.date(2027, 1, 6))) == []  # today itself is not the future
    early = _g_d10(_from(tmp_path, "", today=dt.date(2026, 11, 7)))  # a clock behind the engine's own cutoff is no failure of the repo's
    assert [x.path for x in early] == [f.path]


def test_the_repos_date_excuses_nothing_hand_written_and_allows_no_new_amendment(tmp_path):
    e = _from(tmp_path, "2027-03-01")
    owned = new(e)
    keep = snapshot(e)
    with pytest.raises(Refusal, match="never written as an amendment to it"):
        e.amend(owned, "another call", **W)
    assert snapshot(e) == keep
    path = e.store.get(owned).path
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n\n## Amendments\n\n- **2026-11-07d (claude-code/x):** a hand-written call\n", encoding="utf-8")
    (f,) = _g_d10(e, owned)
    assert "has no `amend` op line" in f.message


# -- CE-286 fix round 2: an op-owned lead is trusted only where its op line backs it; a pointer carries no text ------


def _g_d10(e, rid=None):
    return [f for f in e.lint() if f.guard == "G-D10" and (rid is None or e.store.get(rid).path.name in f.path)]


def _backed_hand(e, rid):
    """``decisions.hand_amendments`` as the engine reads it: with the record's op-line backing (``guards.amendment_backing``)."""
    return D.hand_amendments(e.store.get(rid).doc.body, G.amendment_backing(e).get(rid, collections.Counter()))  # no op line at all is an empty backing, not none given


TYPED_LEADS = [
    f"- **{S} ({ACTOR}):** corrected: the agent decides Z",  # the lead, not the op's shape
    f'- **{S} ({ACTOR}):** corrected: at 3 (+5) inserted "[sic]" after "The"',  # the op's shape, but no `correct` op line
    f"- **{S} ({ACTOR}):** imported heading note: an agent's call",  # no `import` op line
    f"- **{S} (owner):** corrected: an owner-shaped header",  # an owner-shaped header needs its op line too
]


def test_lint_fails_an_op_owned_lead_typed_by_hand_on_an_owners_decision(eng):
    owned = new(eng)
    path = eng.store.get(owned).path
    text = path.read_text(encoding="utf-8")
    for entry in TYPED_LEADS:
        path.write_text(text.rstrip("\n") + "\n\n## Amendments\n\n" + entry + "\n", encoding="utf-8")
        bad = [f for f in _g_d10(eng, owned) if "has no `amend` op line" in f.message]  # (a shaped `corrected:` is also red as not matching the body)
        assert len(bad) == 1 and "--see" in bad[0].remedy, entry
        if "(owner)" not in entry:  # the hold-back and `decision show` count it as hand-written too
            assert _backed_hand(eng, owned) == [f"{S} ({ACTOR})"], entry
            assert f"amendments: 1 by {ACTOR} (not covered by an owner's acceptance)" in eng.decision_show(owned), entry
    path.write_text(text.rstrip("\n") + "\n\n## Amendments\n\n" + TYPED_LEADS[0] + "\n", encoding="utf-8")
    assert D.hand_amendments(eng.store.get(owned).doc.body) == [f"{S} ({ACTOR})"]  # read alone too: a `corrected:` lead not in the op's shape is no correction
    path.write_text(text, encoding="utf-8")
    assert _g_d10(eng) == []


def test_a_genuine_correction_on_an_owners_decision_stays_green_once_per_op_line(eng):
    owned = new(eng)
    eng.correct(owned, "The owner said", "sic: the owner", **W)  # the op writes the lead and logs `correct`
    assert _g_d10(eng) == [] and _backed_hand(eng, owned) == []
    assert "amendments:" not in eng.decision_show(owned)
    path = eng.store.get(owned).path
    entry = next(ln for ln in path.read_text(encoding="utf-8").split("\n") if " corrected: at " in ln)
    path.write_text(path.read_text(encoding="utf-8") + "\n" + entry + "\n", encoding="utf-8")  # a copy: one op line backs one entry
    assert [f.message for f in _g_d10(eng, owned) if "op line" in f.message] == [f"an amendment ({S} ({ACTOR})) on an owner's own decision has no `amend` op line (written or edited by hand)"]
    assert _backed_hand(eng, owned) == [f"{S} ({ACTOR})"]


def test_owners_holds_back_an_owners_decision_with_a_typed_op_lead(tmp_path):
    old = _upgraded(tmp_path)
    a, b = new(old, status="PROVISIONAL", title="A"), new(old, status="PROVISIONAL", title="B")
    path = old.store.get(b).path
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n\n## Amendments\n\n" + TYPED_LEADS[1] + "\n", encoding="utf-8")
    assert D.hand_amendments(old.store.get(b).doc.body) == []  # read alone, the lead looks like the op's
    e = engine(tmp_path)
    said = e.decision_accept([], owners=True, **W)
    assert said == f"accepted 1: {a} (one `accept` op line); held 1 with amendments to review: {b} (1 by {ACTOR}); accept each by id once read"
    assert [status(e, i) for i in (a, b)] == ["ACCEPTED", "PROVISIONAL"]


TYPED_WAIVED = [
    f'- **{S} ({ACTOR}):** waived: G-D3 x1 (+4) "S-99" because: the agent decides Z',  # the op's shape, but no `waive` op line
    f"- **{S} ({ACTOR}):** waived: the agent decides Z",  # the lead, not the op's shape
]


def test_a_typed_waived_lead_on_an_owners_decision_is_held_and_marked(tmp_path):
    """CE-286: a `waived:` lead typed by hand (no `waive` op line) is hand-written text to the `--owners` hold-back and
    `decision show`, as a typed `corrected:` or `imported heading note:` is; lint's check of it stays ``waiver_entries``'."""
    for entry in TYPED_WAIVED:
        root = tmp_path / str(TYPED_WAIVED.index(entry))
        root.mkdir()
        old = _upgraded(root)
        a, b = new(old, status="PROVISIONAL", title="A"), new(old, status="PROVISIONAL", title="B")
        path = old.store.get(b).path
        path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n\n## Amendments\n\n" + entry + "\n", encoding="utf-8")
        assert D.hand_amendments(old.store.get(b).doc.body) == [], entry  # read alone, the lead looks like the op's
        e = engine(root)
        assert _backed_hand(e, b) == [f"{S} ({ACTOR})"], entry
        assert f"amendments: 1 by {ACTOR} (not covered by an owner's acceptance)" in e.decision_show(b), entry
        assert _g_d10(e, b), entry  # red, through waiver_entries
        said = e.decision_accept([], owners=True, **W)
        assert said == f"accepted 1: {a} (one `accept` op line); held 1 with amendments to review: {b} (1 by {ACTOR}); accept each by id once read", entry
        assert [status(e, i) for i in (a, b)] == ["ACCEPTED", "PROVISIONAL"], entry


def test_lint_fails_a_pointer_with_text_under_it(eng):
    owned = new(eng)
    call = _call_on(eng, owned)
    eng.amend(owned, None, see=call, **W)
    eng.amend(owned, OWNER_WORDS, speaker="owner", **W)  # an entry after the pointer is not text under it
    assert _g_d10(eng) == [] and _backed_hand(eng, owned) == []
    path = eng.store.get(owned).path
    text = path.read_text(encoding="utf-8")
    pointer = f"- **{S} ({ACTOR}):** see {call} (a call recorded as its own decision)\n"
    assert pointer in text
    for under in ("  and the agent's call, in free text\n", "\n  after a blank line, still under it\n"):
        path.write_text(text.replace(pointer, pointer + under), encoding="utf-8")
        bad = [f.message for f in _g_d10(eng, owned)]
        assert any(f"the pointer to {call} has text under it" in m for m in bad), (under, bad)
        assert _backed_hand(eng, owned) == [f"{S} ({ACTOR})"] and D.hand_amendments(eng.store.get(owned).doc.body) == [f"{S} ({ACTOR})"], under
    path.write_text(text, encoding="utf-8")
    assert _g_d10(eng) == []
