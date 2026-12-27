"""A close states its gate tier (CE-309, DEC-435, DEC-443): where `[gate] require` is set, `session close`
refuses a `guards` receipt that opens with no tier or with one the run ledger does not bear out, refuses
`not run` after a commit of the session in the scope, wants a `red` or `partial` close's Still owed line and
`whole gate` baton, and appends the last whole-green id. Past `[working] whole_gate_every` code closes with no
`whole` one the engine writes a Still owed line and orient says so; no close is refused for the count and no
baton is written for it (the arbiter's ruling on DEC-443, 2026-12-12c).

Each test is sabotaged by `tools/sabotage_ce309.py` (the row named in its docstring)."""

import json
import re
import shutil

import pytest

from context_engine import ci as CI
from context_engine import gate as G
from context_engine import ledger as L
from context_engine.config import load
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import _toml
from test_commit import _init, git
from test_gate import CI_CFG, EXCLUDE, OK, RED, WF, _ci_run, _config, _target, gate_of
from test_working import ACTOR, CONFIG, TODAY

SCOPES = {"code": {"exclude": [*EXCLUDE, "working/**"]}, "all": {}}  # batons live in working/: a record, not code


def _cfg(every=0, command=OK, require="code", receipt=None, ci=False) -> dict:
    cfg = _config(command=command, require=require, scopes=SCOPES, ci=CI_CFG if ci else None)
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


def _close(e: Engine, key: str, guards: str, owed=(), ci: str = "", **kw) -> str:
    return e.session_close(key, actor=ACTOR, rows="`CE-1` (closed)", summary=["built it"],
                           receipts={"guards": guards, "read": "board only", **({"ci": ci} if ci else {})}, owed=list(owed), **kw)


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
def test_not_run_ignores_a_commit_that_only_mentions_this_sessions_trailer(repo):
    """CE-309: whose commit it is comes from the trailer paragraph, not from any line of the message."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    git(repo, "commit", "-q", "-m", f"theirs\n\nfollows\nSession: {key}\nabove\n\nSession: 2000-01-01a", "-o", "src/a.py")
    assert "closed" in _close(e, key, "not run: records only; lint: clean")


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
    assert _data(repo, k2)["gate"]["last_green"] == L.GREEN_RE.search(first)["id"]  # and the op line says the same (CE-392)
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


# -- a green CI verdict resets the whole-gate-owed count where [gate.ci] is declared (CE-339, DEC-464) --


def _head(root) -> str:
    return git(root, "rev-parse", "HEAD").strip()


def _says(monkeypatch, state="green", sha_runs=None):
    """CI answers every query with one run of the workflow on the sha asked (``state``: its conclusion),
    or nothing (``absent``), a running one, or an unreachable CI (``unknown``); returns the shas asked."""
    asked = []

    def get(url, headers):
        sha = url.split("head_sha=")[1].split("&")[0]
        asked.append(sha)
        if state == "unknown":
            raise OSError("offline")
        runs = {"green": [_ci_run(sha)], "cancelled": [_ci_run(sha, conclusion="cancelled")], "red": [_ci_run(sha, conclusion="failure")], "absent": [],
                "running": [_ci_run(sha, status="in_progress", conclusion=None)]}[state]
        return 200, {}, json.dumps({"workflow_runs": runs}).encode()

    monkeypatch.setattr(CI, "_get", get)
    return asked


def _pushed_setup(repo, every=2, ci=True):
    """Two targeted closes, kA then kB; ``pushed`` is HEAD after kB's close, as `git push` would send it."""
    _write(repo, every=every, ci=ci)
    e = _engine(repo)
    assert _tests_run(repo) == 0
    kA, _ = _targeted_close(e)
    kB, _ = _targeted_close(e)
    return e, kA, kB, _head(repo)


def _ledger_of(*guards, ci=None) -> L.Ledger:
    entries = []
    for i, g in enumerate(guards):
        rec = {"guards": g, "read": "x", **({"ci": ci[i]} if ci and ci[i] else {})}
        entries.append(L.Entry(f"2026-10-{i + 1:02d}a", "close", L.render_close(f"2026-10-{i + 1:02d}a", "CE-1", rec, ["s"], [])))
    return L.Ledger("# Session ledger\n\n---\n\n", list(reversed(entries)))


@pytest.mark.criterion("AC-274")
def test_code_closes_stops_at_the_ci_green_stop():
    """Sabotage: `ledger.py::code_closes` ignores `ci_stop`."""
    led = _ledger_of("targeted: 1 passed", "targeted: 1 passed", "not run: records", "targeted: 1 passed", "red: 1 failed")
    assert L.code_closes(led) == (4, None, False)
    assert L.code_closes(led, ci_stop="2026-10-02a") == (2, "2026-10-02a", True)  # the stop close ends the count; later ones count, `not run` skipped
    assert L.code_closes(led, ci_stop="2026-10-03a") == (2, "2026-10-03a", True)  # a `not run` stop close stops it too
    assert L.code_closes(led, upto="2026-10-04a", ci_stop="2026-10-02a") == (1, "2026-10-02a", True)
    assert L.code_closes(led, ci_stop="2026-10-09a") == (0, "2026-10-05a", True)  # newest close at or before the stop


@pytest.mark.criterion("AC-274")
def test_the_ci_stop_is_the_pushing_close_not_the_recording_one_and_a_mid_session_push_stops_before_it(repo):
    """Sabotage: `_ci_green_stop` returns the close that recorded the verdict."""
    e, kA, kB, pushed = _pushed_setup(repo)
    assert "session.close " + kB in git(repo, "log", "-1", "--format=%B", pushed) and f"Session: {kB}" in git(repo, "log", "-1", "--format=%B", pushed)
    led = e.read_ledger()
    assert e._ci_green_stop(led, f"{pushed[:10]}: green, run 1") == kB  # the pushing close, never the one recording
    assert e._ci_green_stop(led, f"{pushed[:10]}: red, run 1") is None  # a red verdict resets nothing
    assert e._ci_green_stop(led) is None
    kM = e.session_start(actor=ACTOR)  # a session that pushes mid-session and works on
    (repo / "src" / "a.py").write_text("a = 5\n", encoding="utf-8")
    assert _tests_run(repo) == 0
    assert e.commit(["src/a.py"], "CE-1: code", session=kM, actor=ACTOR).startswith("committed ")
    mid = _head(repo)
    assert e._pushed_close(mid) is None  # kM has not closed yet: the commit names no close
    (repo / "src" / "b.py").write_text("b = 3\n", encoding="utf-8")  # work after the push
    assert _tests_run(repo) == 0
    _close(e, kM, "targeted: 1 passed; lint: clean")
    assert e._ci_green_stop(e.read_ledger(), f"{mid[:10]}: green, run 2") == kB  # its later work is not covered: the close before it
    assert e._ci_green_stop(e.read_ledger(), f"{pushed[:10]}: green, run 1") == kB
    assert e._ci_green_stop(e.read_ledger(), f"{'0' * 40}: green, run 1") is None  # no such commit
    assert kA < kB < kM


@pytest.mark.criterion("AC-274")
def test_a_close_recording_a_green_ci_verdict_resets_the_whole_gate_owed_count(repo, monkeypatch):
    """Sabotage: `_close_gate` ignores the CI stop."""
    e, kA, kB, pushed = _pushed_setup(repo)
    asked = _says(monkeypatch, "green")
    k3, out = _new(e, "targeted: 1 passed; lint: clean", ci=f"{pushed[:10]}: green, run 1")
    assert "whole gate owed" not in out and "WARNING" not in out, out
    assert L.items(e.read_ledger().get(k3), "Still owed") == ["nothing"] and asked == [pushed]
    k4, out4 = _new(e, "targeted: 1 passed; lint: clean")  # the verdict stays on the ledger: still counted from the stop
    assert "whole gate owed" in out4  # kC and kD are now two code closes after the pushing close kB


@pytest.mark.criterion("AC-274")
def test_without_a_verdict_the_same_closes_nag(repo):
    e, kA, kB, pushed = _pushed_setup(repo)
    k3, out = _new(e, "targeted: 1 passed; lint: clean")
    assert "WARNING: whole gate owed" in out and "CI is the whole gate here" in out + str(L.items(e.read_ledger().get(k3), "Still owed"))


@pytest.mark.criterion("AC-274")
def test_orient_counts_from_the_ci_green_stop(repo, monkeypatch):
    """Sabotage: `_gate_line` ignores the CI stop."""
    e, kA, kB, pushed = _pushed_setup(repo)
    (line,) = _gate_lines(e)
    assert "2 code closes since" in line and "WHOLE GATE OWED" in line and "CI is the whole gate here" in line and "gate run --detach" not in line
    _says(monkeypatch, "green")
    k3, _ = _new(e, "targeted: 1 passed; lint: clean", ci=f"{pushed[:10]}: green, run 1")
    (line,) = _gate_lines(e)
    assert f"1 code closes since the last whole-green close ({kB})" in line and "WHOLE GATE OWED" not in line, line


@pytest.mark.criterion("AC-274")
@pytest.mark.parametrize("state", ["red", "absent", "running"])
def test_a_green_ci_receipt_ci_contradicts_is_refused_before_any_write_and_an_unreachable_ci_warns(repo, monkeypatch, state):
    """Sabotage: `session_close` skips `_ci_receipt_check`."""
    e, kA, kB, pushed = _pushed_setup(repo)
    key = e.session_start(actor=ACTOR)
    snap = lambda: ((repo / "ledger.md").read_bytes(), (repo / "ops.jsonl").read_bytes(), git(repo, "rev-parse", "HEAD"))  # noqa: E731
    before = snap()
    _says(monkeypatch, state)
    with pytest.raises(Refusal, match=f"says green, but CI says {state} on {pushed[:12]}"):
        _close(e, key, "targeted: 1 passed", ci=f"{pushed[:10]}: green, run 1")
    assert snap() == before and e.read_ledger().get(key).kind == "open"
    assert "closed" in _close(e, key, "targeted: 1 passed", ci=f"{pushed[:10]}: red, run 1")  # a red receipt is not checked and resets nothing
    k2 = e.session_start(actor=ACTOR)
    _says(monkeypatch, "unknown")
    out = _close(e, k2, "targeted: 1 passed", ci=f"{pushed[:10]}: green, run 1")
    assert "closed" in out and "WARNING: the `ci` receipt says green" in out and "could not be checked" in out


@pytest.mark.criterion("AC-274")
def test_a_ci_green_close_marks_done_the_whole_gate_batons_it_covers_only(repo, monkeypatch):
    """Sabotage: `_close_batons` marks every `whole gate` baton done."""
    _write(repo, every=0, ci=True)
    e = _engine(repo)
    assert _tests_run(repo) == 0
    kA = e.session_start(actor=ACTOR)
    old = _baton(e, kA, "whole gate: skipped in A")
    other = _baton(e, kA, "an unrelated skipped step")
    _close(e, kA, "targeted: 1 passed; lint: clean")
    kB, _ = _targeted_close(e)
    pushed = _head(repo)
    kC = e.session_start(actor=ACTOR)
    new = _baton(e, kC, "whole gate: skipped in C")
    _says(monkeypatch, "green")
    out = _close(e, kC, "targeted: 1 passed; lint: clean", ci=f"{pushed[:10]}: green, run 1")
    assert old in out and _state(e, old) == "done" and "CI green" in str(e.store.get(old).doc.get("evidence"))
    assert _state(e, new) == "open" and _state(e, other) == "open"


@pytest.mark.criterion("AC-274")
def test_without_gate_ci_a_green_ci_receipt_resets_nothing_and_the_wording_is_unchanged(repo):
    """Sabotage: the `gate.ci` condition dropped from `_close_gate` and `_gate_line`."""
    e, kA, kB, pushed = _pushed_setup(repo, ci=False)  # the conftest guard raises if CI is asked
    k3, out = _new(e, "targeted: 1 passed; lint: clean", ci=f"{pushed[:10]}: green, run 1")
    assert "WARNING: whole gate owed" in out
    (line,) = L.items(e.read_ledger().get(k3), "Still owed")
    assert "run `context-engine gate run --detach`, then close `whole`" in line and "CI" not in line
    (gate_line,) = _gate_lines(e)
    assert "3 code closes since" in gate_line and "gate run --detach" in gate_line and "CI is the whole gate" not in gate_line


@pytest.mark.criterion("AC-274")
def test_a_workflow_file_and_a_green_ci_receipt_without_gate_ci_reset_nothing_in_close_or_orient(repo):
    """Owner scope (2026-12-22): CI is the whole gate only where `[gate.ci]` is declared, never because a workflow file
    exists; elsewhere a green CI run is a partial check and the local whole gate stays owed. Sabotage: a workflow file
    on disk read as `[gate.ci]` by `_close_gate` and `_gate_line`."""
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / WF).write_text("name: gate" + chr(10), encoding="utf-8")
    git(repo, "add", WF)
    git(repo, "commit", "-q", "-m", "a workflow")
    e, kA, kB, pushed = _pushed_setup(repo, ci=False)  # the conftest guard raises if CI is asked
    k3, _ = _new(e, "targeted: 1 passed; lint: clean", ci=f"{pushed[:10]}: green, run 1")
    k4, out = _new(e, "targeted: 1 passed; lint: clean", ci=f"{pushed[:10]}: green, run 1")  # the receipt is now on the ledger too
    assert "WARNING: whole gate owed" in out
    (line,) = L.items(e.read_ledger().get(k4), "Still owed")
    assert "4 code closes since" in line and "gate run --detach" in line and "CI" not in line
    (gate_line,) = _gate_lines(e)
    assert "4 code closes since" in gate_line and "gate run --detach" in gate_line and "CI is the whole gate" not in gate_line
    assert G.status(repo, gate_of(repo), "code")[0] in (0, 1)  # (plain status makes no network call either)
    with pytest.raises(Refusal, match=r"no push check and no \[gate.ci\]"):
        G.status(repo, gate_of(repo), "code+push", rev=pushed)


@pytest.mark.criterion("AC-274")
def test_with_gate_ci_the_owed_line_and_orient_name_the_ci_push_not_a_local_run(repo):
    """Sabotage: the old wording in both."""
    e, kA, kB, pushed = _pushed_setup(repo)
    k3, out = _new(e, "targeted: 1 passed; lint: clean")
    (line,) = L.items(e.read_ledger().get(k3), "Still owed")
    assert "push the commit to its CI branch (CI is the whole gate here) and record the verdict with `--ci`" in line and "gate run --detach" not in line
    (gate_line,) = _gate_lines(e)
    assert "push the commit to its CI branch" in gate_line and "gate run --detach" not in gate_line


@pytest.mark.criterion("AC-306")
def test_a_red_close_with_neither_owed_line_nor_baton_names_both(repo):
    """CE-358: sabotage `_close_gate` raising at its first miss."""
    _write(repo, command=RED)
    e = _engine(repo)
    assert _tests_run(repo) == 1
    key = e.session_start(actor=ACTOR)
    with pytest.raises(Refusal) as r:
        _close(e, key, "red: 1 failed")
    assert "no Still owed line" in r.value.message and "no open `whole gate` baton" in r.value.message


@pytest.mark.criterion("AC-262")
@pytest.mark.parametrize("name, also", [("a.py", "Session: a\x1eb\n"), ("caf\u00e9.py", "")], ids=["a-separator-byte", "a-name-git-quotes"])
def test_not_run_is_refused_whatever_the_commits_trailers_or_paths_hold(repo, name, also):
    """CE-383: the session's commit in the scope is found all the same, and so are commits with no path around it."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    git(repo, "commit", "-q", "--allow-empty", "-m", "empty", "-m", f"Session: {key}")
    (repo / "src" / name).write_text("a = 2\n", encoding="utf-8")
    git(repo, "add", "--", f"src/{name}")
    git(repo, "commit", "-q", "-m", "work", "-m", f"{also}Session: {key}", "--", f"src/{name}")
    git(repo, "commit", "-q", "--allow-empty", "-m", "empty", "-m", f"Session: {key}")
    with pytest.raises(Refusal, match=rf"the close says `not run`, but src/{name} \(commit [0-9a-f]+\) of this session is in the `code` scope"):
        _close(e, key, "not run: records only")


def _data(root, key) -> dict:
    return L.close_data((root / "ops.jsonl").read_text(encoding="utf-8"))[key]


@pytest.mark.criterion("AC-329")
def test_the_closes_data_holds_the_gate_as_the_run_ledger_bears_it_out_and_full_hashes(repo):
    """CE-392: the tier, the pass count from the covering run's log, the id and the last whole green."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    e.baton_add("whole gate: not run, no time", "why", session=key, actor=ACTOR)
    _close(e, key, "partial: not run, no time", owed=["not run, no time"])
    data = _data(repo, key)
    assert data["gate"] == {"tier": "partial", "passed": None, "id": _code_id(repo), "last_green": None}
    assert G.run(repo, gate_of(repo))[0] == 0
    log = repo / G.read_rows(repo / gate_of(repo).ledger)[-1]["log"]
    log.write_text(log.read_text(encoding="utf-8") + "7 passed in 0.1s\n", encoding="utf-8")
    short = git(repo, "rev-parse", "--short", "HEAD").strip()
    key = e.session_start(actor=ACTOR)
    head = git(repo, "rev-parse", "HEAD").strip()  # before the close's own commit
    _close(e, key, "whole: 7 passed", ci=f"{short}: red, run 1")
    data = _data(repo, key)
    assert data["gate"] == {"tier": "whole", "passed": 7, "id": _code_id(repo), "last_green": _code_id(repo)}
    assert data["ci"] == [{"sha": head, "verdict": "red"}] and len(head) == 40
    assert data["end"] == head and len(data["start"]) == 40


# -- a close that is given no `guards` or `ci` receipt (CE-392) ------------------------------


def _bare(e: Engine, key: str, owed=(), **receipts) -> str:
    return e.session_close(key, actor=ACTOR, summary=["built it"], receipts=receipts, owed=list(owed))


def _log_ends(root, line: str) -> None:
    log = root / G.read_rows(root / gate_of(root).ledger)[-1]["log"]
    log.write_text(log.read_text(encoding="utf-8") + line + "\n", encoding="utf-8")


@pytest.mark.criterion("AC-329")
def test_a_close_with_no_guards_receipt_gets_the_tier_the_run_ledger_bears_out(repo):
    e = _engine(repo)
    assert _tests_run(repo) == 0
    _log_ends(repo, "=== 7 passed in 0.1s ===")
    key = e.session_start(actor=ACTOR)
    _bare(e, key)
    assert _guards(e, key) == "targeted: 7 passed in 0.1s; whole gate last green at unknown"
    assert _data(repo, key)["gate"]["tier"] == "targeted" and _data(repo, key)["gate"]["passed"] == 7
    assert L.code_closes(e.read_ledger())[0] == 1, "it counts like any targeted close"
    assert G.run(repo, gate_of(repo))[0] == 0
    _log_ends(repo, "9 passed in 0.2s")
    key = e.session_start(actor=ACTOR)
    _bare(e, key)
    assert _guards(e, key).startswith(f"whole: 9 passed in 0.2s; whole gate last green at {_code_id(repo)} (commit ")
    assert L.code_closes(e.read_ledger())[0] == 0
    assert not [f for f in e.lint_working() if f.guard == "G-W6"]


@pytest.mark.criterion("AC-329")
def test_a_close_with_no_guards_receipt_is_refused_where_only_the_closer_can_say(repo):
    """A red gate, code no run covers, and a run whose log is gone: refused before any write."""
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    snap = lambda: ((repo / "ledger.md").read_bytes(), (repo / "ops.jsonl").read_bytes())  # noqa: E731
    before = snap()
    (repo / "src" / "b.py").write_text("b = 2\n", encoding="utf-8")  # uncommitted: whose it is, the engine cannot tell
    with pytest.raises(Refusal, match="no `guards` receipt, and no gate run covers the `code` scope") as r:
        _bare(e, key)
    assert "partial: not run on the current code" in r.value.remedy
    assert _tests_run(repo) == 0
    log = repo / G.read_rows(repo / gate_of(repo).ledger)[-1]["log"]
    text = log.read_text(encoding="utf-8")
    for spoil in (lambda: log.write_text("bye\n", encoding="utf-8"), log.unlink):
        spoil()
        with pytest.raises(Refusal, match="is gone or ends in no gate result") as r:
            _bare(e, key)
        assert '--guards "targeted: ' in r.value.remedy
    log.write_text(text, encoding="utf-8")
    _write(repo, command=RED)
    e = _engine(repo)
    assert _tests_run(repo) == 1
    with pytest.raises(Refusal, match="the newest gate run on this code FAILED") as r:
        _bare(e, key)
    assert "red: <the failing tests>" in r.value.remedy
    assert snap() == before


@pytest.mark.criterion("AC-329")
def test_a_session_with_no_code_change_closes_not_run_and_one_with_a_commit_does_not(repo):
    e = _engine(repo)
    key = e.session_start(actor=ACTOR)
    _bare(e, key)
    assert _guards(e, key).startswith("not run: no commit of this session is in the `code` scope; whole gate last green at")
    assert L.code_closes(e.read_ledger())[0] == 0, "it is no code close"
    key = e.session_start(actor=ACTOR)
    (repo / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    git(repo, "commit", "-q", "-m", "code", "-m", f"Session: {key}", "-o", "src/a.py")
    with pytest.raises(Refusal, match="no gate run covers the `code` scope"):
        _bare(e, key)


@pytest.mark.criterion("AC-329")
def test_a_whole_gate_in_parts_is_written_with_each_parts_result(repo):
    cfg = _cfg()
    cfg["gate"] = {**{k: v for k, v in cfg["gate"].items() if k != "command"}, "parts": {"unit": {"command": OK, "scope": "code"}, "docs": {"command": OK, "scope": "all"}}}
    (repo / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    e = _engine(repo)
    assert G.run(repo, gate_of(repo))[0] == 0
    key = e.session_start(actor=ACTOR)
    _bare(e, key)
    assert _guards(e, key).startswith("whole: unit 1 passed, docs 1 passed; whole gate last green at")


def _published(repo, tmp_path, **kw):
    """``_pushed_setup``, then a real push to a bare remote: orient lists its CI verdict as owed."""
    e, kA, kB, _ = _pushed_setup(repo, **kw)
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(repo, "push", "-q", "-u", "origin", "HEAD")
    assert e.ci_owed_lines(), "the premise"
    return e, kB, _head(repo)


@pytest.mark.criterion("AC-329")
def test_a_close_records_the_green_run_of_the_push_orient_lists_as_owed(repo, tmp_path, monkeypatch):
    e, kB, pushed = _published(repo, tmp_path)
    asked = _says(monkeypatch, "green")
    key = e.session_start(actor=ACTOR)
    out = _bare(e, key, guards="targeted: 1 passed")
    assert asked == [pushed] and e.ci_owed_lines() == []
    assert re.fullmatch(rf"{pushed[:12]}: green, run \d+", e.read_ledger().get(key).receipt("ci"))
    assert _data(repo, key)["ci"] == [{"sha": pushed, "verdict": "green"}]
    assert f"; CI green on {pushed[:12]}" in out and "WARNING: whole gate owed" not in out, "the count stops at the pushing close, as with `--ci`"
    assert _bare(e, e.session_start(actor=ACTOR), guards="targeted: 1 passed") and asked == [pushed], "nothing owed, nothing asked"


@pytest.mark.criterion("AC-329")
def test_a_red_run_is_recorded_and_stays_owed_as_work(repo, tmp_path, monkeypatch):
    e, kB, pushed = _published(repo, tmp_path, every=0)
    _says(monkeypatch, "red")
    key = e.session_start(actor=ACTOR)
    out = _bare(e, key, owed=["a push"], guards="targeted: 1 passed")
    entry = e.read_ledger().get(key)
    assert entry.receipt("ci").startswith(f"{pushed[:12]}: red, run ") and _data(repo, key)["ci"][0]["verdict"] == "red"
    assert L.items(entry, "Still owed")[0] == "a push" and f"CI is red on {pushed[:12]}" in L.items(entry, "Still owed")[1]
    assert f"--follows {kB}" in out and "WARNING: CI is red" in out
    assert re.fullmatch(rf"{pushed[:12]}: red, run \d+", entry.receipt("ci")), "a plain failure needs no word more"


@pytest.mark.criterion("AC-329")
def test_a_red_run_that_was_cancelled_is_recorded_as_cancelled(repo, tmp_path, monkeypatch):
    e, _, pushed = _published(repo, tmp_path, every=0)
    _says(monkeypatch, "cancelled")
    key = e.session_start(actor=ACTOR)
    out = _bare(e, key, guards="targeted: 1 passed")
    entry = e.read_ledger().get(key)
    assert re.fullmatch(rf"{pushed[:12]}: red, run \d+, cancelled", entry.receipt("ci")) and _data(repo, key)["ci"][0]["verdict"] == "red"
    assert ", cancelled): run it again or fix it" in L.items(entry, "Still owed")[0] and ", cancelled): run it again" in out and e.ci_owed_lines() == []


@pytest.mark.criterion("AC-329")
@pytest.mark.parametrize("state", ["running", "absent", "unknown"])
def test_a_verdict_ci_has_not_given_stays_owed_and_the_close_goes_on(repo, tmp_path, monkeypatch, state):
    e, kB, pushed = _published(repo, tmp_path)
    _says(monkeypatch, state)
    key = e.session_start(actor=ACTOR)
    out = _bare(e, key, guards="targeted: 1 passed")
    assert e.read_ledger().get(key).receipt("ci") is None and _data(repo, key)["ci"] == []
    assert e.ci_owed_lines() and f"the CI verdict on {pushed[:12]} stays owed ({state}" in out
    assert "WARNING: whole gate owed" in out, "it resets nothing"


@pytest.mark.criterion("AC-329")
def test_ci_is_not_asked_without_gate_ci_nor_when_given_nor_for_a_refused_close(repo, tmp_path, monkeypatch):
    e, kB, pushed = _published(repo, tmp_path, every=0)
    asked = _says(monkeypatch, "green")
    key = e.session_start(actor=ACTOR)
    with pytest.raises(Refusal, match="0 lines"):
        e.session_close(key, actor=ACTOR, summary=[], receipts={"guards": "targeted: 1 passed"})
    _write(repo, ci=False)
    plain = _engine(repo)
    assert _tests_run(repo) == 0  # context.toml is in the scope
    _bare(plain, key, guards="targeted: 1 passed")
    assert asked == [] and plain.ci_owed_lines()
    _write(repo, ci=True)
    e = _engine(repo)
    assert _tests_run(repo) == 0
    _bare(e, e.session_start(actor=ACTOR), guards="targeted: 1 passed", ci=f"{pushed[:10]}: red, run 1")
    assert asked == []
