"""A detached gate run (FRAMEWORK §8.5 G-V1, CE-279, US-29): ``gate run --detach`` starts the run
as a child process that outlives the caller, and the caller's job ends at "started, run id X".

**The state file.** ``<ledger dir>/detached/<id>.json`` is the child's own note of where it is:
``running`` (written once it holds the gate lock), then ``finished`` (its exit and reply, written
before it lets the lock go), or ``refused`` (it did not get the lock). It is information for
``gate status`` and ``gate wait``; **nothing in coverage reads it**. Green comes only from a row
in the run ledger, and a row is written only when a command ends, so a killed run leaves no row
and can never read green. A ``running`` file whose process is gone, or no longer holds the lock
under that run id, is **abandoned**: it recorded nothing, and counts for nothing.

**The child.** It is this engine again (``gate run ... --run-id <id>``), started with no console
window and in its own process group (Windows: ``CREATE_BREAKAWAY_FROM_JOB`` too, retried without
it where the job forbids breakaway; POSIX: its own session), its output in ``<id>.out``. The
session and actor reach it through its arguments from the caller's environment, never from a file.
``spike/ce-279-detach/FINDINGS.md`` is the measurement that such a child outlives the tool call.

**Pruning (CE-283).** Each detached start (``spawn``, in the parent) first runs ``prune``: it deletes
the ``<id>.out`` and ``detached/<id>.json`` of runs that are not running (finished, refused or
abandoned) and whose newest file is older than ``PRUNE_AGE``, beyond the newest ``SHOWN`` of them
(what ``gate status`` shows). A run that is running is never deleted: it is re-classified right
before its files go. A finished run's result is its ledger row, so its files hold nothing the
ledger lacks.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from .errors import Refusal
from .lock import holder_of, is_held

DIR = "detached"  # in the run ledger's directory: gitignored, in no scope id
START_WAIT = 15.0  # how long the caller waits for the child to say it runs, or was refused
POLL = 2.0  # `gate wait`'s poll
SHOWN = 3  # the newest non-running runs `gate status` shows, and `prune` therefore keeps
PRUNE_AGE = 7 * 86400.0  # seconds: a non-running run's files older than this may go
_MINTED = re.compile(r"^\d{8}T\d{6}-[0-9a-f]{4}$")  # what `mint` makes: no other file in the ledger dir is touched
WIN_FLAGS = 0x00000200 | 0x08000000  # CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
WIN_BREAKAWAY = 0x01000000  # CREATE_BREAKAWAY_FROM_JOB


def mint() -> str:
    return f"{dt.datetime.now().strftime('%Y%m%dT%H%M%S')}-{os.urandom(2).hex()}"


def state_path(ledger_dir: Path, run_id: str) -> Path:
    return ledger_dir / DIR / f"{run_id}.json"


def write_state(ledger_dir: Path, run_id: str, data: dict) -> None:
    """Atomically: a reader sees the old file or the new one, never half of one."""
    path = state_path(ledger_dir, run_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8", newline="\n")
    for i in range(20):  # Windows refuses a replace while a reader has the target open
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if i == 19:
                raise
            time.sleep(0.05)


def read_state(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def alive(pid: int) -> bool:
    """Whether process ``pid`` is running, probed without touching it. Never ``os.kill(pid, 0)`` on
    Windows: there it is TerminateProcess."""
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = wintypes.DWORD()
            return bool(k32.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def classify(ledger_dir: Path, st: dict) -> str:
    """``finished``, ``refused``, ``running`` (its process lives and the gate lock names this run)
    or ``abandoned`` (a ``running`` file with no live holder: it recorded nothing)."""
    state = st.get("state")
    if state in ("finished", "refused"):
        return state
    lock = ledger_dir / "run.lock"
    if state == "running" and alive(int(st.get("pid", 0) or 0)) and is_held(lock) and f"run {st.get('id')}" in holder_of(lock):
        return "running"  # the lock itself, not the holder line or the pid: a zombie or a reused pid holds nothing
    now = read_state(state_path(ledger_dir, str(st.get("id"))))  # it may have finished between the read and the probes
    if now is not None and now.get("state") in ("finished", "refused"):
        return str(now["state"])
    return "abandoned"


def runs(ledger_dir: Path) -> list[tuple[dict, str]]:
    """Every detached run's state and classification, oldest first (by id: its start time)."""
    out = []
    for p in sorted((ledger_dir / DIR).glob("*.json")):
        st = read_state(p)
        if st is not None:
            st.setdefault("id", p.stem)
            out.append((st, classify(ledger_dir, st)))
    return out


def _newest(*paths: Path) -> float:
    ts = []
    for p in paths:
        try:
            ts.append(p.stat().st_mtime)
        except OSError:
            pass
    return max(ts, default=0.0)


def prune(ledger_dir: Path, keep: int = SHOWN, age: float = PRUNE_AGE, now: float | None = None) -> list[str]:
    """Delete the files of old runs that are not running: the ids whose files went. Never a running
    run's; never the newest ``keep`` non-running ones (what ``lines`` shows); only those whose newest
    file is older than ``age`` seconds. Never raises on a file it cannot delete."""
    now = time.time() if now is None else now
    gone: list[str] = []
    rest = [r for r in runs(ledger_dir) if r[1] != "running"]
    for st, _ in rest[:-keep] if keep > 0 else rest:
        rid = str(st["id"])
        path = state_path(ledger_dir, rid)
        out = ledger_dir / f"{rid}.out"
        if now - _newest(path, out) <= age:
            continue
        if classify(ledger_dir, read_state(path) or st) == "running":  # it may have started or been rewritten since `runs`
            continue
        try:
            out.unlink(missing_ok=True)
            path.unlink(missing_ok=True)
        except OSError:  # Windows: a handle still open
            continue
        gone.append(rid)
    try:
        for o in ledger_dir.glob("*.out"):
            if _MINTED.match(o.stem) and not state_path(ledger_dir, o.stem).exists() and now - _newest(o) > age:
                try:
                    o.unlink()
                except OSError:
                    continue
        for t in (ledger_dir / DIR).glob("*.tmp"):
            if now - _newest(t) > age:
                try:
                    t.unlink()
                except OSError:
                    continue
    except OSError:
        pass
    return gone


def lines(ledger_dir: Path, keep: int = SHOWN) -> list[str]:
    """What ``gate status`` says of detached runs: every live one, and the newest ``keep`` of the rest."""
    every = runs(ledger_dir)
    shown = [r for r in every if r[1] == "running"] + [r for r in every if r[1] != "running"][-keep:]
    out = []
    for st, kind in sorted(shown, key=lambda r: r[0]["id"]):
        if kind == "running":
            out.append(f"detached run {st['id']}: RUNNING (pid {st.get('pid')}, started {st.get('started')}); `context-engine gate wait {st['id']}`")
        elif kind == "abandoned":
            out.append(f"detached run {st['id']}: ABANDONED (its process is gone and it recorded no result: it counts for nothing; run it again)")
        elif kind == "refused":
            out.append(f"detached run {st['id']}: refused at start ({str(st.get('reply', ''))[:120]})")
        else:
            out.append(f"detached run {st['id']}: finished, exit {st.get('exit')} at {st.get('ended')}")
    return out


def spawn(root: Path, ledger_dir: Path, argv: list[str], run_id: str, wait: float = START_WAIT) -> tuple[int, str]:
    """Start the child ``argv`` detached and wait until it says it runs, or was refused, or ended."""
    (ledger_dir / DIR).mkdir(parents=True, exist_ok=True)
    try:
        prune(ledger_dir)  # in the parent, before the child holds the lock; never stops a run from starting
    except Exception:  # a malformed state file (a ValueError on its pid) is no reason not to start
        pass
    out = ledger_dir / f"{run_id}.out"
    kw: dict = {"cwd": root, "stdin": subprocess.DEVNULL, "stderr": subprocess.STDOUT, "close_fds": True}
    with open(out, "wb") as f:
        kw["stdout"] = f
        if sys.platform == "win32":
            try:
                p = subprocess.Popen(argv, creationflags=WIN_FLAGS | WIN_BREAKAWAY, **kw)
            except OSError:  # a job that forbids breakaway
                p = subprocess.Popen(argv, creationflags=WIN_FLAGS, **kw)
        else:
            p = subprocess.Popen(argv, start_new_session=True, **kw)
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        st = read_state(state_path(ledger_dir, run_id))
        if st and st.get("state") == "refused":
            raise Refusal(str(st.get("reply", "the detached run was refused")).removeprefix("refused: ").split(". Remedy:")[0],
                          "wait for the run that holds the lock (`context-engine gate status`, `context-engine gate wait <id>`), then start again")
        if st and st.get("state") in ("running", "finished"):
            return 0, (f"gate run started detached: run {run_id} (pid {p.pid}); output {out.as_posix()}; "
                       f"read it with `context-engine gate status`, or wait for it with `context-engine gate wait {run_id}`")
        if p.poll() is not None:
            break
        time.sleep(0.1)
    st = read_state(state_path(ledger_dir, run_id))
    if st and st.get("state") in ("running", "finished"):
        return 0, f"gate run started detached: run {run_id} (pid {p.pid}); output {out.as_posix()}; `context-engine gate wait {run_id}`"
    tail = out.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1:] if out.is_file() else []
    raise Refusal(f"the detached gate run {run_id} did not start ({tail[0] if tail else 'no output'})",
                  f"read {out.as_posix()}, or run the gate in the foreground")


def wait(ledger_dir: Path, run_id: str, timeout: float | None = None, poll: float = POLL) -> tuple[int, str]:
    """Block until detached run ``run_id`` ends: its exit code and reply when it finished; a
    refusal when it was refused, is abandoned, is unknown, or ``timeout`` seconds pass."""
    path = state_path(ledger_dir, run_id)
    deadline = None if timeout is None else time.monotonic() + timeout
    while True:
        st = read_state(path)
        if st is None:
            raise Refusal(f"no detached gate run {run_id!r}", f"name one of: {', '.join(s['id'] for s, _ in runs(ledger_dir)) or 'none recorded'}")
        kind = classify(ledger_dir, st)
        if kind in ("finished", "refused"):
            st = read_state(path) or st
        if kind == "finished":
            return int(st.get("exit", 1)), str(st.get("reply", ""))
        if kind == "refused":
            raise Refusal(f"detached gate run {run_id} was refused at start: {st.get('reply', '')}", "start it again when the lock is free")
        if kind == "abandoned":
            raise Refusal(f"detached gate run {run_id} is abandoned: its process is gone and recorded no result", "it counts for nothing; run the gate again")
        if deadline is not None and time.monotonic() >= deadline:
            raise Refusal(f"detached gate run {run_id} still runs after {timeout:g}s", f"wait again: `context-engine gate wait {run_id}`")
        time.sleep(poll)
