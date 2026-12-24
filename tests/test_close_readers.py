"""A close runs the gate readers its own writes made stale (CE-298, AC-223, clean close step 7): where `[gate]
require` names a scope with `readers`, `session close` re-runs them after its last write when the scope's code is
covered and `<scope>+readers` is not, so no push or later session waits on a `gate run --readers` the agent had to
remember. A red result is a WARNING and the close stands; a repo with no readers is untouched.

Each test is sabotaged by hand (CE-298's commit message names each)."""

from contextlib import contextmanager

import pytest

from context_engine import gate as G
from context_engine.commit import Outcome
from context_engine.errors import Refusal
from context_engine.working import Engine

from test_close_tier import SCOPES, _cfg, _engine
from conftest import _toml
from test_commit import _init
from test_gate import EXCLUDE, OK, _target, gate_of
from test_working import ACTOR

READERS = ["tests/test_r.py::test_reads"]
WITH = {"code": {"exclude": [*EXCLUDE, "working/**"], "readers": READERS}, "all": {}}
READERS_RED = ["{python}", "-c", "import sys; print('1 passed'); sys.exit(1 if len(sys.argv) > 1 else 0)"]  # green whole, red readers (they add argv)


def _repo(tmp_path, scopes, command=OK):
    root = tmp_path / "repo"
    cfg = _cfg(command=command)
    cfg["gate"]["scopes"] = scopes
    _target(root, cfg)
    (root / "tests").mkdir()
    (root / "tests" / "test_x.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
    _init(root)
    return root


def _close(root, guards="whole: gate 3 passed", cover=True):
    e = _engine(root)
    key = e.session_start(actor=ACTOR)
    g = gate_of(root)
    if cover:
        assert G.run(root, g, session=key, actor=ACTOR)[0] == 0  # step 2: the whole gate
    out = e.session_close(key, actor=ACTOR, rows="`CE-1` (closed)", summary=["built it"], receipts={"guards": guards, "read": "board only"})
    return e, key, out, g


@pytest.mark.criterion("AC-256")
def test_a_sessions_records_never_stale_the_code_gate(tmp_path):
    """CE-313: a session's start, records and close leave a code gate fresh when its scope leaves them out;
    the engine itself refuses a bad tier or id at the close, so the gate need not read the records."""
    root = _repo(tmp_path, SCOPES)
    e = _engine(root)
    key = e.session_start(actor=ACTOR)
    g = gate_of(root)
    assert G.run(root, g, session=key, actor=ACTOR)[0] == 0
    ran = len(G.read_rows(root / g.ledger))

    def close(key, guards="whole: gate 3 passed", summary="built it"):
        return e.session_close(key, actor=ACTOR, rows="none", summary=[summary], receipts={"guards": guards, "read": "board only"})

    task = e.new("task", "A task", session=key, actor=ACTOR)
    e.comment(task.id, "worked on it", session=key, actor=ACTOR)
    close(key)
    assert G.status(root, g, require="code")[0] == 0 and len(G.read_rows(root / g.ledger)) == ran
    key = e.session_start(actor=ACTOR)
    assert G.status(root, g, require="code")[0] == 0 and len(G.read_rows(root / g.ledger)) == ran
    with pytest.raises(Refusal, match="red"):
        close(key, guards="red: gate 1 failed")
    with pytest.raises(Refusal, match="runs ids together"):
        close(key, summary="did CE-1CE-2")
    (root / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
    assert G.status(root, g, require="code")[0] != 0


@pytest.mark.criterion("AC-223")
def test_a_close_runs_the_readers_its_own_writes_made_stale(tmp_path):
    root = _repo(tmp_path, WITH)
    _, _, out, g = _close(root)
    assert "gate readers green on the close's writes (gate readers PASSED" in out, out
    assert G.status(root, g, require="code+readers")[0] == 0
    assert G.read_rows(root / g.ledger)[-1]["part"] == "readers"


@pytest.mark.criterion("AC-223")
def test_a_red_readers_run_is_a_warning_and_the_close_stands(tmp_path):
    root = _repo(tmp_path, WITH, command=READERS_RED)
    e, key, out, _ = _close(root)
    assert "WARNING: gate readers RED after the close" in out and "the close stands" in out, out
    assert e.read_ledger().get(key).kind == "close"


def test_a_scope_with_no_readers_is_untouched(tmp_path):
    root = _repo(tmp_path, SCOPES)
    _, _, out, g = _close(root)
    assert "gate readers" not in out, out
    assert [r["part"] for r in G.read_rows(root / g.ledger)] == ["all"]


def test_a_close_with_uncovered_code_runs_no_readers(tmp_path):
    root = _repo(tmp_path, WITH)
    (root / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")  # code no gate run covers
    _, _, out, g = _close(root, guards="not run: nothing committed", cover=False)
    assert "gate readers" not in out, out
    assert G.read_rows(root / g.ledger) == []


_PROBE = ("import sys; from context_engine.lock import FileLock\n"
          "try:\n    FileLock(__import__('pathlib').Path(sys.argv[1]), timeout=1.0).__enter__(); print('FREE')\n"
          "except Exception as e:\n    print('HELD', type(e).__name__)\n")


def test_the_engine_lock_is_free_while_the_readers_run(tmp_path, monkeypatch):
    """The readers run after the close's batch ends: its commit is made and another process can take the lock."""
    import subprocess
    import sys

    root = _repo(tmp_path, WITH)
    e = _engine(root)
    key = e.session_start(actor=ACTOR)
    assert G.run(root, gate_of(root), session=key, actor=ACTOR)[0] == 0
    seen, real = {}, G.run

    def spy(*a, **k):
        seen["held"] = e.store._held
        seen["other"] = subprocess.run([sys.executable, "-c", _PROBE, str(root / e.store.config.lockfile)], capture_output=True, text=True).stdout.strip()
        return real(*a, **k)

    monkeypatch.setattr(G, "run", spy)
    out = e.session_close(key, actor=ACTOR, rows="`CE-1` (closed)", summary=["built it"], receipts={"guards": "whole: gate 3 passed", "read": "board only"})
    assert seen == {"held": False, "other": "FREE"}, seen
    assert "gate readers green" in out.splitlines()[0], out


def test_a_refusal_reading_the_gate_state_is_a_warning_and_the_close_stands(tmp_path, monkeypatch):
    from context_engine.errors import Refusal

    root = _repo(tmp_path, WITH)
    e = _engine(root)
    key = e.session_start(actor=ACTOR)
    assert G.run(root, gate_of(root), session=key, actor=ACTOR)[0] == 0

    def boom(*a, **k):
        raise Refusal("`git ls-files` could not run (test)", "none")

    monkeypatch.setattr(G, "scope_ids", boom)
    out = e.session_close(key, actor=ACTOR, rows="`CE-1` (closed)", summary=["built it"], receipts={"guards": "whole: gate 3 passed", "read": "board only"})
    assert "WARNING: the close could not run the gate readers" in out, out
    assert e.read_ledger().get(key).kind == "close"


def test_a_targeted_close_runs_no_readers(tmp_path):
    root = _repo(tmp_path, WITH)
    e = _engine(root)
    key = e.session_start(actor=ACTOR)
    g = gate_of(root)
    assert G.run(root, g, session=key, actor=ACTOR, tests=["tests/test_x.py"])[0] == 0
    out = e.session_close(key, actor=ACTOR, rows="`CE-1` (closed)", summary=["built it"], receipts={"guards": "targeted: tests/test_x.py 1 passed", "read": "board only"})
    assert "gate readers" not in out, out


def _spied(root, e, monkeypatch):
    """Spy on the readers' gate run: whether the Store held the lock, and whether another process could take it."""
    import subprocess
    import sys

    seen, real = [], G.run

    def spy(*a, **k):
        other = subprocess.run([sys.executable, "-c", _PROBE, str(root / e.store.config.lockfile)], capture_output=True, text=True).stdout.strip()
        seen.append({"held": e.store._held, "other": other})
        return real(*a, **k)

    monkeypatch.setattr(G, "run", spy)
    return seen


def test_a_close_through_the_cli_and_mcp_path_runs_the_readers_with_the_lock_free(tmp_path, monkeypatch):
    """`Op.call` (what the CLI and the MCP server run) holds a batch around the close: the readers wait for its end."""
    from context_engine.ops import OPS, Caller

    root = _repo(tmp_path, WITH)
    e = _engine(root)
    key = e.session_start(actor=ACTOR)
    g = gate_of(root)
    assert G.run(root, g, session=key, actor=ACTOR)[0] == 0
    seen = _spied(root, e, monkeypatch)
    code, out = OPS["session_close"].call(e, Caller(session=key, actor=ACTOR), rows="`CE-1` (closed)", summary=["built it"],
                                          guards="whole: gate 3 passed", read="board only", housekeeping=False)
    assert code == 0 and seen == [{"held": False, "other": "FREE"}], (seen, out)
    first = out.splitlines()[0]
    assert "gate readers green on the close's writes" in first and "WARNING" not in out, out
    assert out.rindex("; committed ") > out.index("gate readers green"), out  # the commit line stays last
    assert G.status(root, g, require="code+readers")[0] == 0


def test_a_close_inside_an_enclosing_batch_runs_the_readers_at_its_end(tmp_path, monkeypatch):
    """A direct caller's own batch: the readers run once it ends (lock free), and their text is the Store's `after_text`."""
    root = _repo(tmp_path, WITH)
    e = _engine(root)
    key = e.session_start(actor=ACTOR)
    assert G.run(root, gate_of(root), session=key, actor=ACTOR)[0] == 0
    seen = _spied(root, e, monkeypatch)
    with e.store.batch():
        out = e.session_close(key, actor=ACTOR, rows="`CE-1` (closed)", summary=["built it"], receipts={"guards": "whole: gate 3 passed", "read": "board only"})
        assert seen == [] and "gate readers" not in out, (seen, out)
    assert seen == [{"held": False, "other": "FREE"}], seen
    assert "gate readers green on the close's writes" in e.store.after_text, e.store.after_text


def test_a_readers_run_that_raises_is_a_warning_and_the_close_keeps_its_commit_line(tmp_path, monkeypatch):
    """A failure inside the deferred readers must not turn a committed close into a traceback."""
    from context_engine.ops import OPS, Caller

    root = _repo(tmp_path, WITH)
    e = _engine(root)
    key = e.session_start(actor=ACTOR)
    g = gate_of(root)
    assert G.run(root, g, session=key, actor=ACTOR)[0] == 0

    def boom(*a, **k):
        raise RuntimeError("readers blew up")

    monkeypatch.setattr(G, "run", boom)
    code, out = OPS["session_close"].call(e, Caller(session=key, actor=ACTOR), rows="`CE-1` (closed)", summary=["built it"],
                                          guards="whole: gate 3 passed", read="board only", housekeeping=False)
    assert code == 0 and "WARNING: the close could not run the gate readers (readers blew up)" in out, out
    assert "; committed " in out and e.read_ledger().get(key).kind == "close", out


def test_work_deferred_in_a_batch_that_raised_does_not_leak_into_the_next_batch(tmp_path):
    root = _repo(tmp_path, WITH)
    store = _engine(root).store
    with pytest.raises(RuntimeError):
        with store.batch():
            store.after_batch.append(lambda: "; LEAK")
            raise RuntimeError("the op failed")
    with store.batch():
        pass
    assert store.after_text == "" and store.after_batch == []


def test_a_deferred_raise_is_a_warning_and_the_rest_still_run(tmp_path):
    store = _engine(_repo(tmp_path, WITH)).store

    def boom():
        raise RuntimeError("boom\nline two")

    with store.batch():
        store.after_batch += [lambda: "; A", boom, lambda: "; B", lambda: None]
    text = store.after_text
    assert "; A; WARNING" in text and "RuntimeError: boom line two" in text and "; B; WARNING" in text, text
    assert "TypeError" in text and "\n" not in text, text


@contextmanager
def _no_interrupt():
    """An escaped Ctrl-C fails the test instead of ending the pytest run."""
    try:
        yield
    except KeyboardInterrupt:
        pytest.fail("KeyboardInterrupt escaped the operation")


def test_ctrl_c_in_the_readers_keeps_the_close_and_its_commit_line(tmp_path, monkeypatch):
    from context_engine.ops import OPS, Caller

    def boom(*a, **k):
        raise KeyboardInterrupt

    def covered(name):
        root = _repo(tmp_path / name, WITH)
        e = _engine(root)
        key = e.session_start(actor=ACTOR)
        assert G.run(root, gate_of(root), session=key, actor=ACTOR)[0] == 0
        return e, key

    args = dict(rows="`CE-1` (closed)", summary=["built it"], guards="whole: gate 3 passed", read="board only", housekeeping=False)
    e, key = covered("op")
    with monkeypatch.context() as m, _no_interrupt():
        m.setattr(G, "run", boom)
        code, out = OPS["session_close"].call(e, Caller(session=key, actor=ACTOR), **args)
    assert code == 0 and "KeyboardInterrupt" in out, out
    assert "; committed " in out and e.read_ledger().get(key).kind == "close", out
    e, key = covered("direct")
    with monkeypatch.context() as m, _no_interrupt():
        m.setattr(G, "run", boom)
        out = e.session_close(key, actor=ACTOR, rows=args["rows"], summary=args["summary"], receipts={"guards": args["guards"], "read": args["read"]})
    assert "WARNING" in out and "KeyboardInterrupt" in out, out


def test_ctrl_c_skips_the_remaining_deferred_work(tmp_path):
    store = _engine(_repo(tmp_path, WITH)).store
    ran = []

    def stop():
        raise KeyboardInterrupt

    with _no_interrupt(), store.batch():
        store.after_batch += [stop, lambda: ran.append(1) or "; late"]
    assert not ran and "KeyboardInterrupt" in store.after_text, store.after_text


def test_a_deferred_raise_does_not_hide_a_missed_pause_commit(tmp_path):
    store = _engine(_repo(tmp_path, WITH)).store

    def boom():
        raise RuntimeError("boom")

    with pytest.raises(Refusal, match="written but not committed"):
        with store.batch():
            store._missed = Outcome(note="no git")
            store.after_batch.append(boom)
