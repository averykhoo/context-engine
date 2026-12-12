"""A close states its gate tier (CE-309, DEC-435, DEC-443): where `[gate] require` is set, `session close`
refuses a `guards` receipt that opens with no tier or with one the run ledger does not bear out, refuses
`not run` after a commit of the session in the scope, wants a `red` or `partial` close's Still owed line and
`whole gate` baton, and appends the last whole-green id. Past `[working] whole_gate_every` code closes with no
`whole` one the engine writes a Still owed line and orient says so; no close is refused for the count and no
baton is written for it (the arbiter's ruling on DEC-443, 2026-12-12c).

Each test is sabotaged by `tools/sabotage_ce309.py` (the row named in its docstring)."""

import shutil

import pytest

from context_engine import gate as G
from context_engine import ledger as L
from context_engine.config import load
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import _toml
from test_commit import _init, git
from test_gate import EXCLUDE, OK, RED, _config, _target, gate_of
from test_working import ACTOR, CONFIG, TODAY

SCOPES = {"code": {"exclude": [*EXCLUDE, "working/**"]}, "all": {}}  # batons live in working/: a record, not code


def _cfg(every=0, command=OK, require="code", receipt=None) -> dict:
    cfg = _config(command=command, require=require, scopes=SCOPES)
    cfg["guards"] = {**CONFIG["guards"], "tests": ["tests"]}
    cfg["working"] = {**CONFIG["working"], "whole_gate_every": every, **({} if receipt is None else {"gate_receipt": receipt})}
    return cfg


def _write(root, **kw) -> None:
    (root / "context.toml").write_text(_toml(_cfg(**kw)), encoding="utf-8")


@pytest.fixture(scope="module")
def _template(tmp_path_factory):
    root = tmp_path_factory.mktemp("close-tier-template") / "repo"
    _target(root, _cfg())
    (root / "tests").mkdir()
    (root / "tests" / "test_x.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
    _init(root)
    return root


@pytest.fixture
def repo(tmp_path, _template):
    root = tmp_path / "repo"
    shutil.copytree(_template, root)
    return root


def _engine(root) -> Engine:
    return Engine(root, today=lambda: TODAY)


def _code_id(root) -> str:
    g = gate_of(root)
    return G.scope_id(root, g.scopes["code"], G.listing(root, g))


def _close(e: Engine, key: str, guards: str, owed=(), **kw) -> str:
    return e.session_close(key, actor=ACTOR, rows="CE-1 (closed)", summary=["built it"], receipts={"guards": guards, "read": "board only"}, owed=list(owed), **kw)


def _new(e: Engine, guards: str, owed=(), **kw) -> tuple[str, str]:
    key = e.session_start(actor=ACTOR)
    return key, _close(e, key, guards, owed, **kw)


def _guards(e: Engine, key: str) -> str:
    return e.read_ledger().get(key).receipt("guards")


def _tests_run(root) -> int:
    return G.run(root, gate_of(root), tests=["tests/test_x.py"])[0]


def _baton(e: Engine, key: str, title: str) -> str:
    return e.baton_add(title, "the whole gate has not run", session=key, actor=ACTOR).split(":")[0]


def _state(e: Engine, rid: str) -> str:
    return str(e.store.get(rid).doc.get("state"))


@pytest.mark.criterion("AC-260")
def test_a_receipt_without_a_tier_is_refused_under_require_and_taken_without_it(repo):
    """Sabotage: `_close_gate` takes a receipt with no tier."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    for bad in ("gate 3 passed", "bogus: 3 passed", "Whole: 3 passed", "whole gate green: 3 passed"):
        with pytest.raises(Refusal, match="no gate tier") as r:
            _close(e, key, bad)
        assert "`whole:`, `targeted:`, `red:`, `partial:` or `not run`" in r.value.remedy
    _write(repo, require="")  # no [gate] require: today's behaviour
    e2 = _engine(repo)
    assert _new(e2, "gate 3 passed")[1].startswith("session ")
    _write(repo, receipt="")  # [working] gate_receipt '' is off: no tier asked either
    e3 = _engine(repo)
    assert _new(e3, "anything at all")[1].startswith("session ")


@pytest.mark.criterion("AC-261")
def test_whole_claimed_on_an_id_only_a_tests_run_covers_is_refused_naming_targeted(repo):
    """Sabotage: `gate.py::tier_here` calls a `--tests` cover `whole`."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    assert _tests_run(repo) == 0
    with pytest.raises(Refusal, match="the receipt says `whole`, but the run ledger says `targeted`") as r:
        _close(e, key, "whole: 1 passed")
    assert "open it `targeted:`" in r.value.remedy
    assert "closed" in _close(e, key, "targeted: 1 passed; lint: clean")


@pytest.mark.criterion("AC-261")
def test_targeted_claimed_after_the_code_moved_is_refused_naming_none(repo):
    """Sabotage: `tier_here` takes the newest `--tests` row whatever id it tested."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    assert _tests_run(repo) == 0
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")  # the code moved after the run
    with pytest.raises(Refusal, match="the receipt says `targeted`, but the run ledger says `none`") as r:
        _close(e, key, "targeted: 1 passed")
    assert "partial: not run on the current code" in r.value.remedy


@pytest.mark.criterion("AC-261")
def test_red_and_partial_are_taken_when_the_run_ledger_bears_them_out(repo):
    """Sabotage: `tier_here` drops its FAILED branch (a red id reads `none`)."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    with pytest.raises(Refusal, match="the receipt says `red`, but the run ledger says `none`"):
        _close(e, key, "red: 1 failed", owed=["1 failed"])  # nothing run: not red
    _baton(e, key, "whole gate: nothing run")
    assert "closed" in _close(e, key, "partial: not run on the current code, out of time", owed=["not run on the current code, out of time"])
    _write(repo, command=RED)  # a red --tests run on the current id
    e = _engine(repo)
    assert _tests_run(repo) == 1
    key = e.session_start(actor=ACTOR)
    with pytest.raises(Refusal, match="the receipt says `partial`, but the run ledger says `red`") as r:
        _close(e, key, "partial: not run on the current code, x", owed=["not run on the current code, x"])
    assert "open it `red:" in r.value.remedy
    _baton(e, key, "whole gate: 1 failed, tests/test_x.py::test_x")
    assert "closed" in _close(e, key, "red: 1 failed, tests/test_x.py::test_x; lint: clean", owed=["1 failed, tests/test_x.py::test_x"])
    assert _guards(e, key).startswith("red: 1 failed")


@pytest.mark.criterion("AC-262")
def test_not_run_is_refused_after_a_session_commit_in_scope_and_taken_after_records_only_commits(repo):
    """Sabotage: `working.py::Engine._session_scope_files` finds nothing."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    assert G.run(repo, gate_of(repo), session=key, actor=ACTOR)[0] == 0
    assert e.commit(["src/a.py"], "CE-1: code", session=key, actor=ACTOR).startswith("committed ")
    with pytest.raises(Refusal, match=r"the close says `not run`, but src/a\.py \(commit [0-9a-f]+\) of this session is in the `code` scope") as r:
        _close(e, key, "not run: records only")
    assert "targeted:" in r.value.remedy and "partial: not run" in r.value.remedy
    key2 = e.session_start(actor=ACTOR)  # a fresh session whose only commit is records
    (repo / "HANDOFF.md").write_text((repo / "HANDOFF.md").read_text(encoding="utf-8") + "\nmore\n", encoding="utf-8")
    assert e.commit(["HANDOFF.md"], "records only", session=key2, actor=ACTOR).startswith("committed ")
    assert "closed" in _close(e, key2, "not run: records only; lint: clean")


@pytest.mark.criterion("AC-262")
def test_not_run_with_uncommitted_scope_files_warns_and_is_not_refused(repo):
    """Sabotage: `_close_gate` drops the `_dirty_in` warning."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    (repo / "src" / "b.py").write_text("b = 2\n", encoding="utf-8")  # uncommitted: maybe another session's
    out = _close(e, key, "not run: records only")
    assert "closed" in out and "WARNING" in out and "src/b.py" in out


@pytest.mark.criterion("AC-263")
def test_red_without_its_still_owed_line_is_refused(repo):
    """Sabotage: `_close_gate` drops the Still owed check."""
    _write(repo, command=RED)
    e = _engine(repo)
    assert _tests_run(repo) == 1
    key = e.session_start(actor=ACTOR)
    _baton(e, key, "whole gate: 1 failed")
    with pytest.raises(Refusal, match="no Still owed line holding its first clause") as r:
        _close(e, key, "red: 1 failed, tests/test_x.py::test_x; lint: clean", owed=["something else"])
    assert '--owed "1 failed, tests/test_x.py::test_x"' in r.value.remedy
    assert "closed" in _close(e, key, "red: 1 failed, tests/test_x.py::test_x; lint: clean", owed=["1 failed, tests/test_x.py::test_x, to fix"])


@pytest.mark.criterion("AC-263")
def test_red_without_its_whole_gate_baton_is_refused(repo):
    """Sabotage: `_close_gate` drops the baton check."""
    _write(repo, command=RED)
    e = _engine(repo)
    assert _tests_run(repo) == 1
    key = e.session_start(actor=ACTOR)
    _baton(e, key, "another step skipped")  # an open baton, but not a `whole gate` one
    with pytest.raises(Refusal, match="no open `whole gate` baton of this session") as r:
        _close(e, key, "red: 1 failed", owed=["1 failed"])
    assert "baton add" in r.value.remedy
    _baton(e, key, "whole gate: 1 failed")
    assert "closed" in _close(e, key, "red: 1 failed", owed=["1 failed"])


def _targeted_close(e: Engine, owed=()) -> tuple[str, str]:
    return _new(e, "targeted: 1 passed; lint: clean", owed)


@pytest.mark.criterion("AC-263")
def test_at_whole_gate_every_the_close_is_taken_and_the_engine_writes_the_owed_line_and_no_baton(repo):
    """Sabotage: the nag starts one close late (`count > N`); a nag close is refused; the engine writes a baton."""
    _write(repo, every=2)
    e = _engine(repo)
    assert _tests_run(repo) == 0
    k1, out1 = _targeted_close(e)
    assert "whole gate owed" not in out1 and "whole gate owed" not in str(L.items(e.read_ledger().get(k1), "Still owed"))
    k2, out2 = _targeted_close(e)  # the second code close since a whole one: at the count
    assert "WARNING: whole gate owed" in out2
    (line,) = L.items(e.read_ledger().get(k2), "Still owed")
    assert line.startswith("whole gate owed: 2 code closes since the last whole-green close")
    k3, out3 = _new(e, "not run: records only")  # past the count: nagged again, never refused
    assert "WARNING: whole gate owed" in out3 and L.items(e.read_ledger().get(k3), "Still owed")[0].startswith("whole gate owed")
    assert e._carried() == [], "the count nag writes no baton (DEC-443, the arbiter's ruling)"
    assert all(_state(e, r.id) != "open" for r in e.store.heads("baton"))


@pytest.mark.criterion("AC-263")
def test_a_whole_close_resets_the_count_and_marks_every_whole_gate_baton_done(repo):
    """Sabotage: `_close_batons` skips its `whole` branch."""
    _write(repo, command=RED)
    e = _engine(repo)
    assert _tests_run(repo) == 1
    k1 = e.session_start(actor=ACTOR)
    b1 = _baton(e, k1, "whole gate: 1 failed")
    other = _baton(e, k1, "an unrelated skipped step")
    _close(e, k1, "red: 1 failed", owed=["1 failed"])
    _write(repo, command=OK)  # fixed: a new command, a whole run on the same code
    e = _engine(repo)
    assert G.run(repo, gate_of(repo), session=k1, actor=ACTOR)[0] == 0
    k2, out = _new(e, "whole: 1 passed; lint: clean")
    assert "whole gate green" in out and b1 in out
    assert _state(e, b1) == "done" and "whole gate green at" in str(e.store.get(b1).doc.get("evidence"))
    assert _state(e, other) == "open", "only `whole gate` batons are the whole close's to end"
    assert f"; whole gate last green at {_code_id(repo)} (commit " in _guards(e, k2)


@pytest.mark.criterion("AC-263")
def test_the_count_stops_at_whole_and_at_a_tierless_close_and_skips_not_run():
    """Sabotage: `ledger.py::code_closes` counts every close."""
    def led(*guards) -> L.Ledger:
        entries = [L.Entry(f"2026-10-{i + 1:02d}a", "close", L.render_close(f"2026-10-{i + 1:02d}a", "CE-1", {"guards": g, "read": "x"}, ["s"], [])) for i, g in enumerate(guards)]
        return L.Ledger("# Session ledger\n\n---\n\n", list(reversed(entries)))

    ledger = led("whole gate green: 3 passed", "whole: 3 passed", "targeted: 1 passed", "not run: records", "red: 1 failed", "partial: not run, why", "targeted: 2 passed")
    assert L.code_closes(ledger) == (4, "2026-10-02a", True)  # the whole close stops it; `not run` is skipped
    assert L.code_closes(ledger, upto="2026-10-05a") == (2, "2026-10-02a", True)  # counted as of that close: the targeted and the red
    assert L.code_closes(led("whole gate green: 3 passed", "targeted: 1 passed", "red: 1 failed")) == (2, "2026-10-01a", False)  # a legacy close stops it too
    assert L.code_closes(led("targeted: 1 passed")) == (1, None, False)
    assert [L.tier(g) for g in ("whole gate: 3 passed", "whole: 3", "whole:", "Targeted: 1", "not run, why", "red : 1")] == [None, "whole", None, None, "not run", "red"]


@pytest.mark.criterion("AC-264")
def test_every_tiered_close_ends_with_the_engine_written_green_id_and_carries_it_when_the_run_ledger_is_empty(repo):
    """Sabotage: the phrase is always `unknown`; a receipt that carries the phrase is taken."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    with pytest.raises(Refusal, match="whole gate last green at"):
        _close(e, key, "whole: 1 passed; whole gate last green at g1/code:0000000000000000")
    g = gate_of(repo)
    assert G.run(repo, g)[0] == 0
    k1 = key
    _close(e, k1, "whole: 1 passed; lint: clean")
    first = _guards(e, k1)
    assert f"; whole gate last green at {_code_id(repo)} (commit " in first and first.startswith("whole: 1 passed; lint: clean; whole gate")
    (repo / ".context" / "gate" / "runs.jsonl").unlink()  # another checkout, or a cleaned one: no run ledger
    k2, _ = _new(e, "not run: records only")
    assert _guards(e, k2).endswith(L.GREEN_RE.search(first).group(0))  # the previous close's phrase, carried
    ledger = repo / "ledger.md"
    text = ledger.read_text(encoding="utf-8").replace("whole gate last green at", "whole gate nothing at")  # no close before this one carries a phrase
    ledger.write_text(text, encoding="utf-8")
    k3, _ = _new(e, "not run: records only")
    assert _guards(e, k3).endswith("; whole gate last green at unknown")


@pytest.mark.criterion("AC-260")
def test_a_refused_tier_close_writes_nothing(repo):
    """Sabotage: `session_close` runs `_close_gate` after `_finalise` (a refused close has written the entry)."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    snap = lambda: ((repo / "ledger.md").read_bytes(), (repo / "ops.jsonl").read_bytes(), sorted(p.name for p in (repo / "working").glob("*")) if (repo / "working").is_dir() else [], git(repo, "rev-parse", "HEAD"))  # noqa: E731
    assert _tests_run(repo) == 0
    before = snap()
    for bad in ("gate 3 passed", "whole: 1 passed", "red: 1 failed"):
        with pytest.raises(Refusal):
            _close(e, key, bad, owed=["1 failed"])
    assert snap() == before
    assert e.read_ledger().get(key).kind == "open"


def _gate_lines(e: Engine, key: str | None = None) -> list[str]:
    return [ln for ln in e.orient(key).splitlines() if ln.startswith("- gate:")]


@pytest.mark.criterion("AC-265")
def test_orient_shows_the_last_close_s_tier_count_and_green_id_and_says_the_whole_gate_is_owed(repo):
    """Sabotage: `follows_lines` drops the gate line; the `WHOLE GATE OWED` suffix is dropped."""
    _write(repo, every=2)
    e = _engine(repo)
    assert G.run(repo, gate_of(repo))[0] == 0
    k0, _ = _new(e, "whole: 1 passed; lint: clean")
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    assert _tests_run(repo) == 0
    k1, _ = _targeted_close(e)
    (line,) = _gate_lines(e)  # the Last close section
    assert line.startswith("- gate: closed targeted; 1 code closes since the last whole-green close (" + k0 + ")")
    assert "whole gate last green at g1/code:" in line
    assert "WHOLE GATE OWED" not in line
    k2, _ = _targeted_close(e)
    (line,) = _gate_lines(e)
    assert "closed targeted; 2 code closes since the last whole-green close" in line and "WHOLE GATE OWED (whole_gate_every = 2)" in line
    follower = e.session_start(actor=ACTOR, follows=k2)
    assert any("WHOLE GATE OWED" in ln for ln in _gate_lines(e, follower))  # the Follows section shows it too
    assert k1 < k2


@pytest.mark.criterion("AC-260")
def test_lint_g_w6_takes_a_red_or_partial_close_at_rest(repo):
    """Sabotage: `_gate_receipt_problem` applies the pass-count pattern to every receipt."""
    ledger = repo / "ledger.md"
    led = L.parse_ledger(ledger.read_text(encoding="utf-8"))
    for key, guards in (("2026-10-09a", "red: 2 failed, tests/test_x.py::test_a; lint: clean"), ("2026-10-09b", "partial: not run on the current code, out of time")):
        led.entries.insert(0, L.Entry(key, "close", L.render_close(key, "CE-1 (closed)", {"guards": guards, "read": "x", "banner": "kept 2026-10-07b"}, ["s"], ["2 failed"])))
        ledger.write_text(led.render(), encoding="utf-8")
        assert not [f for f in _engine(repo).lint() if f.guard == "G-W6" and "guards" in f.message and "gate result" in f.message], guards


@pytest.mark.criterion("AC-263")
def test_whole_gate_every_below_zero_is_refused_at_load(repo):
    """Sabotage: `config.py::from_dict` drops the `< 0` refusal."""
    _write(repo, every=-1)
    with pytest.raises(Refusal, match="whole_gate_every"):
        load(repo)
    _write(repo, every=0)
    assert load(repo).working.whole_gate_every == 0


@pytest.mark.criterion("AC-260")
def test_the_receipt_pattern_is_read_after_the_tier_and_a_red_receipt_needs_only_its_first_clause(repo):
    """Sabotage: `_gate_receipt_problem` reads the pattern on the whole receipt, tier and all."""
    _write(repo, receipt="^[0-9]+ passed")  # anchored: only text that opens with the count
    e = _engine(repo)
    assert e._gate_receipt_problem("whole: 3 passed; lint: clean") is None
    assert e._gate_receipt_problem("targeted: 3 passed") is None
    assert e._gate_receipt_problem("targeted: lint only") is not None
    assert e._gate_receipt_problem("red: 2 failed, tests/test_x.py::test_a") is None
    assert L.tier("red: ;") == "red" and e._gate_receipt_problem("red: ;") is not None
