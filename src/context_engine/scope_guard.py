"""The guard on a gate scope's exclusions, for a pytest suite (FRAMEWORK §8.5 G-V1, CE-78).

A scope's exclusion fails open: a file the scope excludes can no longer make a green run stale,
so a test that reads one could go red on a change the gate calls covered. (CE-78 holds the prior art.) A survey goes stale when a test is added; this
guard does not. While each test runs (its fixtures included), an audit hook watches every file
the test process opens or lists, and every process it starts, under the repo root; a test that
touches a path the scope excludes fails, unless the scope names it in ``readers``:

- **open** of a file the scope excludes (one git lists: tracked, or untracked and not ignored);
- **listing** a directory that directly holds such a file (the test sees which exist), but for the
  import system's own refresh of its directory cache (`_IMPORT_LISTERS`);
- **a process started in the repo**: what it reads is out of the hook's sight, so it counts as
  reading everything when its working directory is under the root, given or inherited, unless
  its command names a path outside the root (a test pointing it at a temporary repo); and a
  process whose command names the root itself, or a path under it that the scope excludes or
  that holds such a path, counts too.

A reader is re-run on every file (``gate run --readers``), so its read cannot go stale; name it
by pytest node id (parameters left off) or by its file (``tests/test_x.py``). Wire the guard
from ``conftest.py``::

    from context_engine.scope_guard import pytest_runtest_makereport, pytest_runtest_protocol  # noqa: F401

The scope is ``[gate] require`` in the repo's ``context.toml``, the root is the directory
holding it, found upward from the working directory; ``CE_SCOPE_GUARD=off`` turns it off for a
run (the sabotage that proves it). **With ``[gate.parts]``** (CE-181), ``gate run`` sets
``CE_GATE_PART`` to the running part's name, and the scope is that part's ``scope``: a part is
fresh on its own scope's id, so its tests must read only what that scope holds, whatever
``require`` is; parts take no ``readers``, so the remedy is a part keyed on a scope that holds the
path. Run outside ``gate run`` (no ``CE_GATE_PART``), the guard keys on ``require`` as before, and
says so. Deliberately not seen: reads by a process the test starts
outside the repo, and C extensions that open files without Python's audit events. Not seen
either, so reviewed by hand: a check that an excluded path exists (``os.stat``,
``Path.exists``, ``is_file``: no audit event), and a read at collection time (module level, a
``parametrize`` argument), since the guard watches only while a test runs.

**In a repo that adopts the engine,** the tests run in that repo's own environment, where the
engine is never installed (DEC-1): put the engine's ``src`` on ``PYTHONPATH`` for the gate run so
this module imports (it needs only pytest and the standard library of Python 3.11 or later, for
``tomllib``), and give ``[gate] command`` that environment's interpreter, not
``{python}`` (the engine's).
"""

from __future__ import annotations

import importlib.machinery
import importlib.metadata
import os
import sys
import textwrap
from pathlib import Path

import pytest

from . import gate as G
from .config import CONFIG_NAME, load

# The two functions that list a `sys.path` or package directory only to refresh the import system's cache, when its
# mtime moved: whichever test imports next runs them, and what it then opens is still seen (CE-396).
_IMPORT_LISTERS = {f.__code__ for f in (importlib.machinery.FileFinder._fill_cache, importlib.metadata.FastPath.children)}


class Guard:
    def __init__(self, root: Path, scope: G.Scope, part: str = "", parted: bool = False):
        self.root = root.resolve()
        self.scope = scope
        self.part = part  # the gate part running (CE_GATE_PART), whose scope this is; "" outside a part
        self.parted = parted  # [gate.parts] declared: the remedy is a part, never `readers`
        listed = G.files(self.root)
        self.excluded = {f for f in listed if not scope.matches(f)}
        self.dirs: dict[str, set[str]] = {}  # directory -> its direct children that are excluded files
        for f in self.excluded:
            parent = f.rpartition("/")[0]
            self.dirs.setdefault(parent, set()).add(f)
        self.prefix = os.path.normcase(str(self.root)) + os.sep
        self.test: str | None = None
        self.seen: dict[str, list[str]] = {}

    def reader(self, nodeid: str) -> bool:
        base = nodeid.split("[", 1)[0]
        return any(r in (base, base.split("::", 1)[0]) for r in self.scope.readers)

    def _holds(self, rel: str) -> bool:
        """``rel`` is an excluded file, the root, or a directory holding an excluded file."""
        return rel == "" or rel in self.excluded or any(f.startswith(rel.rstrip("/") + "/") for f in self.excluded)

    def _rel(self, path) -> str | None:
        try:
            p = os.fspath(path)
        except TypeError:
            return None
        if isinstance(p, bytes):
            p = os.fsdecode(p)
        full = os.path.normcase(os.path.abspath(p))
        if full == self.prefix[:-1]:
            return ""
        if not full.startswith(self.prefix):
            return None
        rel = os.path.abspath(p)[len(self.prefix):].replace(os.sep, "/")
        return rel

    def hook(self, event: str, args: tuple) -> None:
        if self.test is None or not self.excluded or self.reader(self.test):
            return  # a scope that excludes nothing has nothing to read outside it, by any process
        if event == "open":
            if args and not isinstance(args[0], int):
                rel = self._rel(args[0])
                if rel in self.excluded:
                    self._note(f"opened {rel}")
        elif event in ("os.listdir", "os.scandir"):
            if args and not isinstance(args[0], int):
                rel = self._rel(args[0] if args[0] is not None else ".")
                # frame 0 is this method, 1 the audit lambda, 2 the direct caller: code that an import runs still counts
                if rel is not None and self.dirs.get(rel) and sys._getframe(2).f_code not in _IMPORT_LISTERS:
                    self._note(f"listed {rel or '.'}/, which holds {sorted(self.dirs[rel])[0]}")
        elif event == "subprocess.Popen":
            _, argv, cwd, _ = args
            words = [os.fsdecode(a) if isinstance(a, bytes) else str(a) for a in argv] if isinstance(argv, (list, tuple)) else _split(str(argv))
            shown = " ".join(words)[:80]
            paths = [w for w in (_path_in(x) for x in words[1:]) if w]
            inside = [r for r in (self._rel(x) for x in paths) if r is not None]
            outside = len(paths) > len(inside)
            rel = self._rel(cwd if cwd is not None else os.getcwd())
            if rel is not None and not outside:
                self._note(f"started a process in {rel or '.'}/ ({shown}), which may read any file")
            elif any(self._holds(r) for r in inside):
                self._note(f"started a process naming {next(r for r in inside if self._holds(r)) or '.'} ({shown})")

    def _note(self, what: str) -> None:
        notes = self.seen.setdefault(self.test, [])
        if what not in notes and len(notes) < 5:
            notes.append(what)

    def verdict(self, nodeid: str) -> str:
        notes = self.seen.pop(nodeid, [])
        if not notes:
            return ""
        if self.parted:
            where = (f"this test, in gate part {self.part!r}, reads what that part's scope {self.scope.name!r} excludes, so a green "
                     f"run of the part" if self.part else
                     f"this test, run outside `context-engine gate run` (no {G.PART_ENV}, so keyed on [gate] require), reads what "
                     f"gate scope {self.scope.name!r} excludes, so a green run on the scope")
            return (f"scope guard (FRAMEWORK §8.5 G-V1): {where} would not notice a change to it: {'; '.join(notes)}. Keep the "
                    f"path in the scope (drop its glob from [gate.scopes.{self.scope.name}] exclude), stop the test reading it, "
                    f"or move the test to a part keyed on a scope that holds the path (parts take no `readers`)"
                    + ("." if self.part else "; run a part's tests as `context-engine gate run --part <name>`."))
        return (f"scope guard (FRAMEWORK §8.5 G-V1): this test reads what gate scope {self.scope.name!r} excludes, so a "
                f"green run on the scope would not notice a change to it: {'; '.join(notes)}. Keep the path in the scope "
                f"(drop its glob from [gate.scopes.{self.scope.name}] exclude), stop the test reading it, or name the "
                f"test in the scope's `readers`, which `context-engine gate run --readers` re-runs on every file.")


def _split(command: str) -> list[str]:
    """A Windows command line (the audit event gets one string there) cut into its words."""
    import shlex

    try:
        return shlex.split(command, posix=False)
    except ValueError:
        return command.split()


def _path_in(word: str) -> str | None:
    """The absolute path a command word names (`--root=C:/x` too), else None."""
    w = word.strip('"').split("=", 1)[-1].strip('"')
    return w if w and os.path.isabs(w) else None


GUARD: Guard | None = None


def _install() -> Guard | None:
    global GUARD
    if GUARD is not None or os.environ.get("CE_SCOPE_GUARD") == "off":
        return GUARD
    here = Path.cwd().resolve()
    root = next((p for p in (here, *here.parents) if (p / CONFIG_NAME).is_file()), None)
    if root is None:
        return None
    gate = load(root).gate
    part = next((p for p in gate.parts if p.name == os.environ.get(G.PART_ENV)), None)  # set by `gate run` for a part
    if part is None and not gate.require:
        return None
    scope = gate.scopes[part.scope if part else gate.require]
    GUARD = Guard(root, scope, part.name if part else "", parted=bool(gate.parts))
    sys.addaudithook(lambda event, args: GUARD.hook(event, args) if GUARD is not None else None)
    return GUARD


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    guard = _install()
    if guard is not None:
        guard.test = item.nodeid
    try:
        yield
    finally:
        if guard is not None:
            guard.test = None


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """The test fails with the reads of its setup and its call; a read in its teardown fails the
    teardown."""
    outcome = yield
    if GUARD is None or call.when == "setup":
        return
    why = GUARD.verdict(item.nodeid)
    if why:
        rep = outcome.get_result()
        rep.outcome = "failed"
        rep.longrepr = "\n".join("E   " + line for line in textwrap.wrap(why, 110))  # pytest's own failure-line form
