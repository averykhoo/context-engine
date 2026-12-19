"""G-W14 (CE-324, DEC-444, AC-259): the banner names no closed board item. Phase A tests the guard's
logic (`guards.py::banner_closed_cites`, `banner_cites`) and the kit's words; the refusals in
`banner set` and `session close` (T5 to T8 of the plan) land with their working.py hooks."""

import datetime as dt

import pytest

from context_engine import guards as G
from context_engine import config as C
from context_engine.working import Engine

from conftest import _toml
from test_working import CONFIG, NOTE

KEY = "2026-10-07b"
ACTOR = "claude-code/test"
HEAD = "# HANDOFF\n\n## Banner (2026-10-07b)\n\n"


def make(tmp_path, banner: str, off=("G-D9",), handoff=True) -> Engine:
    cfg = {**CONFIG, "guards": {"off": list(off)}}
    if not handoff:
        cfg = {**cfg, "working": {k: v for k, v in CONFIG["working"].items() if k != "handoff"}}
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text(HEAD + banner + "\n\n## Board\n\n| a | b |\n", encoding="utf-8")
    e = Engine(tmp_path)
    task = {"title": "t", "pri": "NEXT", "created": dt.date(2026, 10, 8)}
    e.store.new("task", {**task, "state": "closed"}, "body\n", session=KEY, actor=ACTOR)  # CE-1 closed
    e.store.new("task", {**task, "state": "open"}, "body\n", session=KEY, actor=ACTOR)  # CE-2 open
    e.store.new("question", {**task, "state": "closed"}, "body\n", session=KEY, actor=ACTOR)  # ASK-1 closed
    e.store.new("baton", {"title": "b", "session": KEY, "state": "done"}, "body\n", session=KEY, actor=ACTOR)  # BTN-1 done
    e.store.new("pause", {"title": "p", "session": KEY, "state": "expired", "branch": "main", "resume_step": "x"}, "body\n", session=KEY, actor=ACTOR)  # PAU-1 expired
    # a decision that carries a non-open `state`: the kind filter, not the state, must keep it green
    e.store.new("decision", {"title": "d", "actor": "owner", "decided": dt.date(2026, 10, 8), "session": KEY, "decision_status": "ACCEPTED", "state": "closed"}, "body\n", session=KEY, actor=ACTOR)
    return e


@pytest.mark.criterion("AC-259")
def test_a_banner_line_naming_a_closed_item_is_red_one_failure_per_line(tmp_path):
    e = make(tmp_path, "- done in CE-1.\n- ASK-1 was answered.\n- BTN-1 handed over.\n- PAU-1 and CE-1 again.\n- plain line.")
    got = G.banner_cites(e)
    assert [(f.guard, f.path) for f in got] == [("G-W14", "HANDOFF.md")] * 4
    assert [f.message.split(":")[0] for f in got] == ["line 5", "line 6", "line 7", "line 8"]  # file lines: heading is line 3, text starts at 5
    assert "names CE-1 (closed)" in got[0].message and "ASK-1 (closed)" in got[1].message
    assert "BTN-1 (done)" in got[2].message and "PAU-1 (expired), CE-1 (closed)" in got[3].message
    assert got[0].remedy.startswith("drop the line")
    assert G.banner_closed_cites(e, "x\nCE-1 and CE-1\n") == [(2, [("CE-1", "closed")])]  # per banner line, once


@pytest.mark.criterion("AC-259")
def test_open_items_decisions_foreign_ids_and_ids_outside_the_banner_stay_green(tmp_path):
    e = make(tmp_path, "- next is CE-2.\n- provenance DEC-1 and a state-carrying decision.\n- US-9 and ASK-99 and ZZ-3 and IV-5.")
    assert G.banner_cites(e) == []
    # a closed task named outside the banner is G-D8's territory (stale_rest), not G-W14's
    (tmp_path / "HANDOFF.md").write_text(HEAD + "- fine.\n\n## Board\n\nCE-1 closed here.\n", encoding="utf-8")
    assert G.banner_cites(e) == []


@pytest.mark.criterion("AC-259")
def test_a_line_naming_an_open_and_a_closed_item_names_only_the_closed_one(tmp_path):
    e = make(tmp_path, "- CE-2 waits on CE-1.")
    [f] = G.banner_cites(e)
    assert "CE-1 (closed)" in f.message and "CE-2" not in f.message


@pytest.mark.criterion("AC-259")
def test_guards_off_names_g_w14_and_the_guard_is_silent(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "LINT_IDS", (*C.LINT_IDS, "G-W14"))  # a no-op once the registry lists it
    e = make(tmp_path, "- done in CE-1.", off=("G-D9", "G-W14"))
    assert G.banner_closed_cites(e, "- done in CE-1.") == [] and G.banner_cites(e) == []
    assert G.banner_cites(make(tmp_path, "- done in CE-1.")) != []


@pytest.mark.criterion("AC-259")
def test_no_handoff_or_no_banner_reports_nothing(tmp_path):
    assert G.banner_cites(make(tmp_path, "- CE-1.", handoff=False)) == []
    e = make(tmp_path, "- CE-1.")
    (tmp_path / "HANDOFF.md").write_text("# HANDOFF\n\nno banner here, CE-1\n", encoding="utf-8")
    assert G.banner_cites(e) == []


@pytest.mark.criterion("AC-259")
def test_g_w14_is_a_lint_id_and_the_kit_says_a_banner_holds_no_board_ids():
    from pathlib import Path

    assert "G-W14" in C.LINT_IDS
    kit = Path(G.__file__).parent / "kit"
    assert "lint fails a line naming a closed one, G-W14" in (kit / "README.md").read_text(encoding="utf-8")


# -- the refusals (working.py::_refuse_banner_cites, session_close) and the kit's words -------

from test_working import eng, kw, receipts, started  # noqa: E402,F401  (the `eng` fixture and its helpers)
from context_engine.errors import Refusal  # noqa: E402


def _snap(eng):
    r = eng.root
    return {n: (r / n).read_bytes() for n in ("HANDOFF.md", "ledger.md", "ops.jsonl") if (r / n).exists()}


def _closed_task(eng, key):
    t = eng.new("task", "A task", pri="LATER", **kw(key))
    eng.close(t.id, "done", **kw(key))
    return t.id


@pytest.mark.criterion("AC-259")
def test_banner_set_refuses_a_banner_naming_a_closed_item_and_writes_nothing(eng):
    key = started(eng)
    cid = _closed_task(eng, key)
    seen, before = eng.banner().sha, _snap(eng)
    with pytest.raises(Refusal, match=rf"G-W14.*banner line 2: {cid} \(closed\)") as exc:
        eng.banner_set(f"- a rule.\n- shipped in {cid}.", seen, **kw(key))
    assert "drop each such line" in exc.value.remedy
    assert _snap(eng) == before
    eng.banner_set("- a rule.\n- shipped.", seen, **kw(key))  # the same text with the line dropped
    assert eng.banner().text == "- a rule.\n- shipped."


@pytest.mark.criterion("AC-259")
def test_session_close_refuses_a_given_banner_naming_a_closed_item_before_any_write(eng):
    key = started(eng)
    cid = _closed_task(eng, key)
    seen, before = eng.banner().sha, _snap(eng)
    with pytest.raises(Refusal, match=rf"G-W14.*{cid} \(closed\)"):
        eng.session_close(key, actor="claude-code/test", rows=f"{cid} (closed)", summary=["y"], receipts=receipts(), banner=f"- see {cid}.", seen=seen)
    assert _snap(eng) == before
    assert eng.read_ledger().get(key).kind == "open"  # the stub stays a stub


@pytest.mark.criterion("AC-259")
def test_session_close_refuses_to_keep_a_banner_that_names_a_closed_item(eng):
    key = started(eng)
    t = eng.new("task", "A task", pri="LATER", **kw(key))
    note = eng.root / "HANDOFF.md"
    note.write_text(note.read_text(encoding="utf-8").replace("where things stand", f"where {t.id} stands"), encoding="utf-8")  # a kept banner of an earlier session
    eng.close(t.id, "done", **kw(key))
    before = _snap(eng)
    with pytest.raises(Refusal, match=rf"G-W14.*{t.id} \(closed\)") as exc:
        eng.session_close(key, actor="claude-code/test", rows=f"{t.id} (closed)", summary=["y"], receipts=receipts())
    assert f"--banner-file <banner.md> --seen {eng.banner().sha}" in exc.value.remedy
    assert _snap(eng) == before
    # the banner `banner set` wrote this session can go red later, and a close refuses that too
    u = eng.new("task", "Another", pri="LATER", **kw(key))
    eng.banner_set(f"- waits on {u.id}.", eng.banner().sha, **kw(key))
    eng.close(u.id, "done", **kw(key))
    with pytest.raises(Refusal, match=rf"G-W14.*{u.id} \(closed\)"):
        eng.session_close(key, actor="claude-code/test", rows=f"{t.id} (closed); {u.id} (closed)", summary=["y"], receipts=receipts())
    eng.banner_set("- waits on nothing.", eng.banner().sha, **kw(key))
    assert eng.session_close(key, actor="claude-code/test", rows=f"{t.id} (closed); {u.id} (closed)", summary=["y"], receipts=receipts()).startswith(f"session {key} closed")


@pytest.mark.criterion("AC-259")
def test_lint_working_reports_g_w14_too(eng):
    key = started(eng)
    cid = _closed_task(eng, key)
    note = eng.root / "HANDOFF.md"
    note.write_text(note.read_text(encoding="utf-8").replace("where things stand", f"where {cid} stands"), encoding="utf-8")
    assert [f.guard for f in eng.lint(working=True) if f.guard == "G-W14"] == ["G-W14"]
    assert [f.guard for f in eng.lint() if f.guard == "G-W14"] == ["G-W14"]  # once, not twice


@pytest.mark.criterion("AC-259")
def test_the_kit_runbooks_say_a_banner_names_no_closed_item():
    from pathlib import Path

    kit = Path(G.__file__).parent / "kit" / "docs" / "runbooks"
    assert "closed fails lint (G-W14)" in (kit / "procedures.md").read_text(encoding="utf-8")
    assert "G-W14, on the whole new text" in (kit / "manual-mode" / "banner-set.md").read_text(encoding="utf-8")  # CE-325: its own file


@pytest.mark.criterion("AC-259")
def test_a_close_whose_housekeeping_expires_a_cited_baton_still_completes_and_lint_reports_it(eng):
    """Verify round 1: the given banner is checked before the writes only; the post-housekeeping banner write must not refuse (a half-done close)."""
    import subprocess
    root = eng.root
    for a in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-qm", "init"]):
        subprocess.run(["git", "-C", str(root), "-c", "user.email=a@b", "-c", "user.name=a", *a], check=True, capture_output=True)
    key = started(eng)
    eng.store.new("baton", {"title": "old", "session": "2026-10-06a", "state": "open"}, "body\n", session=key, actor="claude-code/test")
    out = eng.session_close(key, actor="claude-code/test", rows="none", summary=["y"], receipts=receipts(), banner="- carry BTN-1.", seen=eng.banner().sha, housekeeping=True)
    assert out.startswith(f"session {key} closed")
    assert eng.read_ledger().get(key).kind == "close"
    assert eng.banner().text == "- carry BTN-1."
    assert eng.store.get("BTN-1").doc.get("state") == "expired"  # housekeeping did expire it
    assert [f for f in eng.lint() if f.guard == "G-W14"]  # lint reports it after, as planned
    with pytest.raises(Refusal, match="G-W14"):  # banner set (direct) still refuses
        eng.banner_set("- carry BTN-1 again.", eng.banner().sha, session=key, actor="claude-code/test")
