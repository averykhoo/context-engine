"""A cross-process file lock that works on Windows and POSIX.

Each concurrent Claude Code session runs its own MCP server process (spike/FINDINGS.md), so
the engine's lock has to be held by the operating system, not by a Python object. The lock is
an OS byte-range lock on a lock file: it is released when the holder closes it or dies, so a
crashed process never leaves a stale lock behind.

The timeout is how long the lock may stay with one holder, not how long a caller may wait
(CE-87). The lock is not fair: a process that lets it go takes it back before a waiter's next
try, so under many back-to-back writes one waiter's wait is the sum of every other hold. Each
holder writes a fresh token after the locked byte, and a waiter that sees the token change
starts its deadline again: the lock is changing hands, so nobody is stuck.

The gate-run lock (``RunLock``, G-V3, CE-135) is the same OS lock on a different file, but it
never waits: a gate run lasts minutes, so a second run is refused at once, naming the holder
(a line the holder writes after the locked byte). The OS lets it go when the holder dies, so it
needs no staleness rule.

Deliberately not handled: re-entrancy. The store takes the lock once per operation.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from .errors import Refusal

if sys.platform == "win32":
    import msvcrt

    def _try_lock(fd: int) -> bool:
        os.lseek(fd, 0, os.SEEK_SET)
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            return False

    def _unlock(fd: int) -> None:
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)

else:
    import fcntl

    def _try_lock(fd: int) -> bool:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def _unlock(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_UN)


TOKEN_AT, TOKEN_LEN = 1, 8  # after the locked byte 0: unlocked, so a waiter can read it


def _token(fd: int) -> bytes:
    os.lseek(fd, TOKEN_AT, os.SEEK_SET)
    return os.read(fd, TOKEN_LEN)


def _new_token(fd: int) -> None:
    os.lseek(fd, TOKEN_AT, os.SEEK_SET)
    os.write(fd, os.urandom(TOKEN_LEN // 2).hex().encode("ascii"))  # ASCII: a text-mode fd keeps it as is


class LockHeld(Refusal):
    """The lock was not free in time (CE-363: a turn's end then leaves its work to whoever comes next)."""


class FileLock:
    def __init__(self, path: Path, timeout: float = 30.0, poll: float = 0.01, patient: bool = True):
        """``patient`` False waits ``timeout`` in all, even while the lock changes hands."""
        self.path = Path(path)
        self.timeout = timeout
        self.patient = patient
        self.poll = poll
        self._fd: int | None = None

    def __enter__(self) -> "FileLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        deadline = time.monotonic() + self.timeout
        seen = _token(fd)
        while not _try_lock(fd):
            token = _token(fd)
            if self.patient and token != seen:  # the lock changed hands since the last try: its holders are not stuck
                seen, deadline = token, time.monotonic() + self.timeout
            elif time.monotonic() > deadline:
                os.close(fd)
                raise LockHeld(
                    f"the engine lock {self.path} was held for over {self.timeout:.0f}s",
                    "another engine process is writing; retry, and if it persists find the "
                    "process holding the lock file",
                )
            time.sleep(self.poll)
        _new_token(fd)
        self._fd = fd
        return self

    def __exit__(self, *exc) -> None:
        assert self._fd is not None
        try:
            _unlock(self._fd)
        finally:
            os.close(self._fd)
            self._fd = None


HOLDER_LEN = 400  # the most of the holder line a refusal reads


class RunLock:
    """The gate-run lock (G-V3, CE-135): one holder at a time, never waited for. ``holder`` is one
    line saying who holds it (session, actor, pid, what runs); a run that finds the lock taken is
    refused with that line, and nothing is written. Held by the OS, so released when the holder
    dies (no stale lock, no age-based stealing)."""

    def __init__(self, path: Path, holder: str):
        self.path = Path(path)
        self.holder = " ".join(holder.split())[:HOLDER_LEN]
        self._fd: int | None = None

    def __enter__(self) -> "RunLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        if not _try_lock(fd):
            os.lseek(fd, TOKEN_AT, os.SEEK_SET)  # byte 0 is the holder's; the line after it is readable
            held = os.read(fd, HOLDER_LEN * 4).decode("utf-8", "replace").strip() or "holder not named yet"
            os.close(fd)
            raise Refusal(
                f"a gate run holds this tree's gate lock ({held})",
                "wait for it to end, then run `context-engine gate status`: its row may already cover your scope; "
                f"a run whose process died lets the lock go by itself ({self.path.name})",
            )
        os.ftruncate(fd, TOKEN_AT)
        os.lseek(fd, TOKEN_AT, os.SEEK_SET)
        os.write(fd, self.holder.encode("utf-8"))
        self._fd = fd
        return self

    def __exit__(self, *exc) -> None:
        assert self._fd is not None
        try:
            _unlock(self._fd)
        finally:
            os.close(self._fd)
            self._fd = None


def holder_of(path: Path) -> str:
    """The holder line a RunLock wrote in ``path``, or "" (no file, or no line): a read, never a
    lock. It lives after the locked byte, so a holder's lock does not keep it from being read.
    The line stays after its holder ends: it says who held the lock last, not that it is held."""
    try:
        with open(path, "rb") as f:
            f.seek(TOKEN_AT)
            return f.read(HOLDER_LEN * 4).decode("utf-8", "replace").strip()
    except OSError:
        return ""


def is_held(path: Path) -> bool:
    """Whether some process holds the lock in ``path`` right now: a non-blocking try that lets go at
    once. Unlike ``holder_of`` (a line that outlives its holder), this is the lock itself, so a
    killed holder, a zombie, or a reused pid reads as not held."""
    try:
        fd = os.open(path, os.O_RDWR)
    except OSError:
        return False
    try:
        if _try_lock(fd):
            _unlock(fd)
            return False
        return True
    finally:
        os.close(fd)
