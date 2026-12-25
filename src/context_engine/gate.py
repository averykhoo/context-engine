"""The scoped gate: each gate run's result recorded against a content id of its inputs (FRAMEWORK
§8.5 G-V1, CE-78).

``[gate]`` in ``context.toml`` names the repo's gate command and its scopes. A scope is a set of
globs over the repo's files; its **scope id** is a content address over the tracked and
untracked-non-ignored files it matches (``git ls-files --cached --others --exclude-standard``),
``g1/<scope>:<16 hex>``. ``gate run`` runs the command and appends one row to a gitignored run
ledger: its result and the id of every scope, taken before and after the run. ``gate status``
says whether a scope is covered: the newest row on its current id passed, with the command
configured now. ``context-engine commit`` refuses a commit that names a path in the ``require``
scope while that scope is not covered (P7: a refusal, not a doc rule).

**What the id is.** A digest of each file's path, size and sha256, in path order, after a header
holding the algorithm, the scope's name and its whole definition (so a changed glob can never
match a row recorded under the old one). No commit id goes in: the id does not move on ``git
add`` or ``git commit``, so a green row earned before a commit is still green after it. A path
in the index but gone from the work tree (a deletion, or the old half of a rename, not yet
committed) is skipped, exactly as it is once the deletion is committed and the path leaves the
index; so the id survives that commit too, and still moves when the file goes, since its content
leaves the hash.

**It fails loudly, never plausibly.** A git failure, an unreadable file or a scope that matches
nothing refuses (``Refusal``); no id is ever invented, and a run whose ids could not be taken
records none, so it matches nothing.

**What it does not see:** gitignored files and the environment (the interpreter, installed
packages, and the one `{test-python}` names). A green row means "the command passed against these sources", not full provenance;
so the push still runs the full gate (FRAMEWORK §6.8). It hashes bytes, so a checkout that
rewrites line endings (``core.autocrlf=true``) moves the id with no content change: a false red,
never a false green (kit README § 2a; init and orient warn, ``bootstrap.eol_warnings``; DEC-273).

**The run ledger must be gitignored**, or each row would sit inside the id it records and every
row would be born stale. ``gate run`` writes a ``.gitignore`` of ``*`` into a ledger directory
it creates, and refuses to record into a ledger git does not ignore.

**A scope's exclusions fail open:** an excluded file can no longer invalidate a green row. So an
exclusion must be verified, not assumed: ``scope_guard`` is the check for a pytest suite (a test
that opens an excluded path fails unless the scope names it in ``readers``). The readers are a
part of their own: they read files outside the scope, so they are keyed on every file
(``<scope>+readers``). After a hand edit outside the scope, ``gate status --require
<scope>+readers`` says whether they are covered and ``gate run --readers`` re-runs just them
(their names are appended to the command, as pytest takes node ids). The commit refusal checks
the scope alone (``check_commit`` says why).

**A run whose files move while it runs** records only the ids that did not move, and names the
rest in ``moved``; it is ``INCONSISTENT``, and counts for nothing, only when every id moved.

**A gate too long for one command is split into parts** (``[gate.parts.<name>]``, CE-181): each
its own command, keyed on the scope it reads, run in declared order, with no top-level
``command`` and no ``readers`` beside them. Each part's run appends its own row, ``part`` its
name, with every scope's id, so a part keyed on every file still counts toward the code scope. A
scope is **covered** when every part's newest row on its id passed with that part's command now
(``covered``: what ``check_commit`` and ``--require <scope>`` test); a part is **fresh** when it
covers its own scope, and **stale** when it is not fresh or does not cover ``require``
(``stale_parts``). ``gate run --stale`` re-runs only the stale parts, so a close's record writes
re-run only the parts that read records; ``--require <scope>+parts`` is the scope covered and
every part fresh (the close's last check, and the push's). A part's command runs with ``CE_GATE_PART`` set
to its name, so ``scope_guard`` checks its tests against that part's scope, not ``require``'s.

**A targeted run** (``gate run --tests <ids>``, CE-306, DEC-428) runs ``command`` with the readers and the named
node ids, and appends one row, ``kind`` and ``part`` ``tests``: ``tests`` the ids as given, ``scopes`` only the
``+readers`` ids that did not move, ``tested`` ``{<require>: the require scope's content id}`` (``{}``, and
``INCONSISTENT``, when that id moved). It is never in ``scopes`` under a scope's own name, so it can never make a
scope, ``gate status --require <scope>`` or the push green: those stay the whole gate's. What it buys is a
commit: ``check_commit`` takes the newest PASSED ``tests`` row on the current id (``tests_covering``) when it
names every changed test file the commit carries, so a task completes on its tests, in minutes. It certifies
that those tests passed on exactly these files, not that they were the right tests (the selection is the
agent's: the verifier, the close's and the push's whole gate are the backstop).

**A close's tier** (CE-309, DEC-435, DEC-443): ``session close`` under ``[gate] require`` asks the run ledger what
covers the ``require`` scope's id now (``tier_here``): `whole` (the whole gate), `targeted` (a ``--tests`` run: no
gate with parts), `red` (the newest run on that id failed) or none (a close then says `partial`, or `not run` when
no commit of its session touched the scope). The claim must match; ``last_whole_green`` is the id the engine writes
at the end of the receipt, for blame. Never a refusal for how many closes ran without a whole one: past
``[working] whole_gate_every`` the close and orient nag.

**CI as the whole gate** (``[gate.ci]``, CE-339, DEC-458, DEC-464): where a repo names the workflow that runs its whole
gate (``ci.py``), ``--require <scope>+push`` reads CI's newest completed run of it on exactly the commit instead of
asking a local whole run, readers or parts: green only for a success; absent, running, red or unreachable CI is never
green (``status``). ``gate run --push`` then never runs the local gate (``_run_push``). Without the table everything
above is unchanged; a plain ``gate status`` and ``--require <scope>`` make no network call.

**One gate run per working tree** (G-V3, CE-135). ``gate run`` holds an OS lock on ``run.lock`` in
the run ledger's directory (``lock.py::RunLock``) from its first command to its last row, every
part of ``[gate.parts]`` under the one hold, ``--stale``'s plan included. A second run in the same
checkout is refused at once, naming the holder, and writes no row and no log: it never waits (a run
lasts minutes), and the lock is the OS's, so a dead holder frees it. It keys the working tree (each
checkout has its own ledger directory), as FRAMEWORK §5.5 rule 5 says (DEC-382). The content id keys the result, not the lock.
The lock sits in the ledger's gitignored directory, which ``listing`` skips, so it is in no scope id.
A `git worktree` has its own ``.context/``, so its own lock. ``gate status`` and ``check_commit``
read and take no lock.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import ci as CI
from . import gate_detach as D
from .errors import Refusal
from .lock import RunLock

ALGO = "g1"
PASSED, FAILED, INCONSISTENT = "PASSED", "FAILED", "INCONSISTENT"
LEDGER = ".context/gate/runs.jsonl"
RUN_LOCK = "run.lock"  # in the run ledger's directory: one gate run per working tree (G-V3)
PYTHON = "{python}"  # in `command`: the interpreter the engine runs on
TEST_PYTHON = "{test-python}"  # in any command: this clone's test interpreter, which TEST_PYTHON_FILE names
TEST_PYTHON_FILE = ".context-engine/test-python"
REV = "{rev}"  # in a push check's `command`: the full sha of the commit the run tests
PART_ENV = "CE_GATE_PART"  # set to the part's name for a part's command, so scope_guard keys on that part's scope
NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")
GIT_TIMEOUT = 120


@dataclass(frozen=True)
class Scope:
    """``[gate.scopes.<name>]``: which files a gate result depends on."""

    name: str
    include: tuple[str, ...] = ("**",)  # repo-relative globs; `**` spans directories, `*` does not
    exclude: tuple[str, ...] = ()  # a fail-open surface: verify every one (scope_guard)
    readers: tuple[str, ...] = ()  # the tests that read excluded paths, as the command takes them (pytest node ids): re-run on every file

    def matches(self, rel: str) -> bool:
        return any(_glob(g).fullmatch(rel) for g in self.include) and not any(_glob(g).fullmatch(rel) for g in self.exclude)

    def header(self) -> bytes:
        spec = json.dumps({"include": sorted(self.include), "exclude": sorted(self.exclude), "readers": sorted(self.readers)}, sort_keys=True)
        return f"context-engine-gate/{ALGO}/{self.name}/{spec}".encode() + b"\0"


def _argv(command: tuple[str, ...]) -> list[str]:
    return [sys.executable if a == PYTHON else a for a in command]


def _test_python(root: Path, words: list[str]) -> list[str]:
    """``words`` with each `{test-python}` replaced by the interpreter on the one line of this
    clone's `.context-engine/test-python`; without one the run is refused, never given the
    engine's (CE-316). Not checked: that the file is ignored, or that the interpreter exists
    (``run`` checks that for the commands it uses)."""
    if TEST_PYTHON not in words:
        return words
    try:
        path = (root / TEST_PYTHON_FILE).read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeDecodeError):
        path = ""
    if len(path.splitlines()) != 1:
        raise Refusal(f"the gate command names {TEST_PYTHON}, but {TEST_PYTHON_FILE} does not name one interpreter",
                      "write the path of this clone's test interpreter on one line of that file (gitignored: each clone and worktree has its own)")
    if not os.path.isabs(path) and (os.sep in path or "/" in path):
        path = str(root / path)
    return [path if w == TEST_PYTHON else w for w in words]


@dataclass(frozen=True)
class Part:
    """``[gate.parts.<name>]``: one command of a gate split into parts, keyed on ``scope``, the
    scope whose files it reads (CE-181)."""

    name: str
    command: tuple[str, ...]
    scope: str

    def argv(self) -> list[str]:
        return _argv(self.command)


@dataclass(frozen=True)
class PushCheck:
    """``[gate.push.<name>]``: a check of the *commit*, not the working tree (CE-279): CI's job on
    another platform. ``command`` may hold ``{rev}``, the full sha the run resolved once at its
    start. Its row is keyed on that commit and on the ``require`` scope's content id of it (``content``,
    CE-300), never in ``scopes``, so it can never cover a scope."""

    name: str
    command: tuple[str, ...]

    def argv(self, sha: str) -> list[str]:
        return [sys.executable if a == PYTHON else a.replace(REV, sha) for a in self.command]


@dataclass(frozen=True)
class Gate:
    """``[gate]``: the repo's gate command (or its parts), its run ledger, its scopes, and the
    scope a session's own commit of a path in it needs green (``require``; empty: no check)."""

    command: tuple[str, ...] = ()
    ledger: str = LEDGER
    require: str = ""
    scopes: dict[str, Scope] = field(default_factory=dict)
    skip: tuple[str, ...] = ()  # the engine's own working files (its lock file), never in a scope: set from [engine]
    parts: tuple[Part, ...] = ()  # [gate.parts], in declared order; exclusive with `command` and with scope readers
    push: tuple[PushCheck, ...] = ()  # [gate.push], run by `gate run --push`: checks of the commit
    ci: CI.CI | None = None  # [gate.ci]: the workflow that is the whole gate; `+push` reads its run on the commit (CE-339)

    def argv(self) -> list[str]:
        return _argv(self.command)


GATE_KEYS = ("ci", "command", "ledger", "parts", "push", "require", "scopes")
SCOPE_KEYS = ("include", "exclude", "readers")
PART_KEYS = ("command", "scope")
PUSH_KEYS = ("command",)
RESERVED_PARTS = ("all", "readers", "tests")  # the `part` a single-command run writes in its row: never a part's name
TESTS = "tests"  # the `kind` and `part` of a targeted run's row (CE-306)


def from_dict(raw: dict) -> Gate:
    """Parse ``[gate]``, refusing an unknown key, a wrong type, a bad glob or an unknown scope."""
    if not isinstance(raw, dict):
        raise Refusal(f"`gate` is {type(raw).__name__}, not a table", "write it as a [gate] table (the kit's context.toml.template shows it)")
    extra = sorted(set(raw) - set(GATE_KEYS))
    if extra:
        raise Refusal(f"[gate] has unknown key {extra[0]!r}", f"use only {', '.join(GATE_KEYS)} (the kit's context.toml.template is the schema)")
    cmd = raw.get("command", [])
    if not isinstance(cmd, list) or not all(isinstance(x, str) and x for x in cmd):
        raise Refusal(f"[gate] `command` is {cmd!r}", 'give the gate command as a list of words, e.g. ["{python}", "-m", "pytest", "-q"]')
    for key in ("ledger", "require"):
        if not isinstance(raw.get(key, ""), str):
            raise Refusal(f"[gate] `{key}` is {type(raw[key]).__name__}, not str", "fix its type (the kit's context.toml.template shows each)")
    ledger = raw.get("ledger", LEDGER)
    _check_rel("[gate] `ledger`", ledger)
    scopes = {}
    table = raw.get("scopes", {})
    if not isinstance(table, dict):
        raise Refusal("[gate] `scopes` is not a table", "declare each scope as [gate.scopes.<name>]")
    for name, s in table.items():
        if not NAME_RE.match(name):
            raise Refusal(f"[gate.scopes] names a scope {name!r}", "name scopes in lower case: letters, digits and `-`, starting with a letter")
        if not isinstance(s, dict):
            raise Refusal(f"[gate.scopes.{name}] is not a table", "give it include, exclude and readers lists")
        extra = sorted(set(s) - set(SCOPE_KEYS))
        if extra:
            raise Refusal(f"[gate.scopes.{name}] has unknown key {extra[0]!r}", f"use only {', '.join(SCOPE_KEYS)}")
        for key in SCOPE_KEYS:
            v = s.get(key, [])
            if not isinstance(v, list) or not all(isinstance(x, str) and x for x in v):
                raise Refusal(f"[gate.scopes.{name}] `{key}` is {v!r}", "give a list of non-empty strings")
        for g in [*s.get("include", []), *s.get("exclude", [])]:
            _check_rel(f"[gate.scopes.{name}] glob", g)
        scopes[name] = Scope(name, tuple(s.get("include", ["**"])), tuple(s.get("exclude", [])), tuple(s.get("readers", [])))
    require = raw.get("require", "")
    if require and require not in scopes:
        raise Refusal(f"[gate] `require` names scope {require!r}, which is not declared", f"declare [gate.scopes.{require}], or name one of: {', '.join(sorted(scopes)) or 'none declared'}")
    parts = _parts(raw.get("parts", {}), scopes)
    if parts and cmd:
        raise Refusal("[gate] sets both `command` and `parts`", "give either `command` or `parts`, not both: one command for the whole gate, or one per part")
    if require and not cmd and not parts:
        raise Refusal("[gate] sets `require` but no `command`", "set the gate command, or unset `require`")
    return Gate(tuple(cmd), ledger, require, scopes, parts=parts, push=_push(raw.get("push", {}), parts), ci=CI.from_dict(raw["ci"]) if "ci" in raw else None)


def _parts(table: object, scopes: dict[str, Scope]) -> tuple[Part, ...]:
    """Parse ``[gate.parts]``: each part a command and the declared scope it is keyed on."""
    if not isinstance(table, dict):
        raise Refusal("[gate] `parts` is not a table", "declare each part as [gate.parts.<name>], with `command` and `scope`")
    out = []
    for name, p in table.items():
        if not NAME_RE.match(name):
            raise Refusal(f"[gate.parts] names a part {name!r}", "name parts in lower case: letters, digits and `-`, starting with a letter")
        if name in RESERVED_PARTS:
            raise Refusal(f"[gate.parts] names a part {name!r}, which is reserved", f"rename it: {', '.join(RESERVED_PARTS)} label a single-command run's row")
        if not isinstance(p, dict):
            raise Refusal(f"[gate.parts.{name}] is not a table", "give it `command` and `scope`")
        extra = sorted(set(p) - set(PART_KEYS))
        if extra:
            raise Refusal(f"[gate.parts.{name}] has unknown key {extra[0]!r}", f"use only {', '.join(PART_KEYS)}")
        cmd = p.get("command")
        if not isinstance(cmd, list) or not cmd or not all(isinstance(x, str) and x for x in cmd):
            raise Refusal(f"[gate.parts.{name}] `command` is {cmd!r}", 'give the part\'s command as a non-empty list of words, e.g. ["{python}", "-m", "pytest", "-q", "tests/unit"]')
        scope = p.get("scope", "")
        if not isinstance(scope, str) or not scope:
            raise Refusal(f"[gate.parts.{name}] names no `scope`", "name the scope whose files the part reads, e.g. scope = \"code\" (a part keyed on too narrow a scope fails open)")
        if scope not in scopes:
            raise Refusal(f"[gate.parts.{name}] names scope {scope!r}, which is not declared", f"declare [gate.scopes.{scope}], or name one of: {', '.join(sorted(scopes)) or 'none declared'}")
        out.append(Part(name, tuple(cmd), scope))
    if out and any(s.readers for s in scopes.values()):
        raise Refusal("[gate] declares `parts` and a scope with `readers`", "parts and readers are exclusive: drop the readers, and key a part on a scope that holds what they read")
    return tuple(out)


def _push(table: object, parts: tuple[Part, ...]) -> tuple[PushCheck, ...]:
    """Parse ``[gate.push]``: each check a command, which may hold ``{rev}``."""
    if not isinstance(table, dict):
        raise Refusal("[gate] `push` is not a table", "declare each push check as [gate.push.<name>], with `command`")
    out = []
    for name, p in table.items():
        if not NAME_RE.match(name):
            raise Refusal(f"[gate.push] names a check {name!r}", "name checks in lower case: letters, digits and `-`, starting with a letter")
        if name in RESERVED_PARTS or name in {x.name for x in parts}:
            raise Refusal(f"[gate.push] names a check {name!r}, which a part or a single-command row already uses", "rename it: a row's `part` names one or the other")
        if not isinstance(p, dict):
            raise Refusal(f"[gate.push.{name}] is not a table", "give it `command`")
        extra = sorted(set(p) - set(PUSH_KEYS))
        if extra:
            raise Refusal(f"[gate.push.{name}] has unknown key {extra[0]!r}", f"use only {', '.join(PUSH_KEYS)}")
        cmd = p.get("command")
        if not isinstance(cmd, list) or not cmd or not all(isinstance(x, str) and x for x in cmd):
            raise Refusal(f"[gate.push.{name}] `command` is {cmd!r}", "give the check's command as a non-empty list of words, e.g. [\"{python}\", \"tools/linux_gate.py\", \"{rev}\"]")
        out.append(PushCheck(name, tuple(cmd)))
    return tuple(out)


def _check_rel(what: str, path: str) -> None:
    if not path or "\\" in path or path.startswith("/") or re.match(r"^[A-Za-z]:", path) or ".." in path.split("/"):
        raise Refusal(f"{what} {path!r} is not a path relative to the repo root", "write it from the repo root with `/`, no `..`, no leading `/` or drive")


_GLOBS: dict[str, re.Pattern[str]] = {}


def _glob(pattern: str) -> re.Pattern[str]:
    """A repo-relative glob as a regex over a whole `/`-separated path: `**` spans directories
    (`docs/**` is everything under docs/, `**/*.md` every .md file), `*` and `?` stay inside one
    path part. Unlike gitignore, a pattern without `/` is not matched at every depth."""
    if pattern not in _GLOBS:
        out, i = [], 0
        while i < len(pattern):
            if pattern.startswith("**/", i):
                out.append("(?:.*/)?")
                i += 3
            elif pattern.startswith("/**", i) and i + 3 == len(pattern):
                out.append("(?:/.*)?")
                i += 3
            elif pattern.startswith("**", i):
                out.append(".*")
                i += 2
            elif pattern[i] == "*":
                out.append("[^/]*")
                i += 1
            elif pattern[i] == "?":
                out.append("[^/]")
                i += 1
            else:
                out.append(re.escape(pattern[i]))
                i += 1
        _GLOBS[pattern] = re.compile("".join(out), re.DOTALL)
    return _GLOBS[pattern]


# -- the scope id ------------------------------------------------------------------------------


class _GitNotRunnable(Refusal):
    """git could not be started at all (not on PATH, timed out): unlike a non-zero answer, no
    caller may read it as git's "no"."""


def _git(root: Path, *args: str) -> bytes:
    """Git's stdout as bytes, or a refusal: never a guess. Output goes through a temporary file,
    as the engine's commits do (a hook's child can hold a pipe open on Windows)."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            p = subprocess.run(["git", "-C", str(root), *args], stdin=subprocess.DEVNULL, stdout=out, stderr=err, timeout=GIT_TIMEOUT)
        except (OSError, subprocess.SubprocessError) as exc:
            raise _GitNotRunnable(f"`git {' '.join(args)}` could not run ({exc})", "a scope id needs git: install it, or run the full gate") from exc
        out.seek(0)
        err.seek(0)
        if p.returncode != 0:
            tail = err.read().decode("utf-8", "replace").strip().splitlines()
            raise Refusal(f"`git {' '.join(args)}` exited {p.returncode}" + (f" ({tail[-1]})" if tail else ""), "a scope id needs a git work tree; outside one, run the full gate")
        return out.read()


def files(root: Path) -> list[str]:
    """Every path a scope can cover, relative to ``root`` with `/`: tracked and untracked, less
    what git ignores; sorted, each once (an unmerged path is listed once per stage)."""
    raw = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return sorted({p.decode("utf-8", "surrogateescape") for p in raw.split(b"\0") if p})


def _fingerprint(root: Path, rel: str) -> bytes | None:
    path = root / rel
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None  # in the index, gone from the work tree: skipped, as after its deletion is committed
    except IsADirectoryError:
        return b"dir"  # a submodule's gitlink: its content is not this repo's
    except PermissionError:
        if path.is_dir():
            return b"dir"  # Windows says PermissionError for a directory
        raise Refusal(f"cannot read {rel}", "a scope id must read every file it covers; fix its permissions, or run the full gate") from None
    except OSError as exc:
        raise Refusal(f"cannot read {rel} ({exc})", "a scope id must read every file it covers; fix it, or run the full gate") from exc
    return b"%d:%s" % (len(data), hashlib.sha256(data).hexdigest().encode())


def listing(root: Path, gate: Gate) -> list[str]:
    """``files``, less the engine's own working files: its lock file and the run ledger's
    directory (which holds the gate-run lock, G-V3), which change as the engine runs and say nothing about what the gate tested."""
    runs = Path(gate.ledger).parent.as_posix() + "/"
    return [f for f in files(root) if f not in gate.skip and not f.startswith(runs)]


def scope_id(root: Path, scope: Scope, listed: list[str] | None = None) -> str:
    """The content id of ``scope`` in the work tree at ``root``. ``listed`` is ``files(root)``,
    when the caller already has it."""
    h = hashlib.sha256(scope.header())
    covered = 0
    for rel in files(root) if listed is None else listed:
        if not scope.matches(rel):
            continue
        fp = _fingerprint(root, rel)
        if fp is None:
            continue
        covered += 1
        h.update(rel.encode("utf-8", "surrogateescape") + b"\0" + fp + b"\0")
    if not covered:
        raise Refusal(f"scope {scope.name!r} covers no file", "an id over nothing would certify anything: fix the scope's globs")
    return f"{ALGO}/{scope.name}:{h.hexdigest()[:16]}"


def readers_scope(scope: Scope) -> Scope:
    """What a scope's readers depend on: every file (they read what the scope leaves out, and the
    code too). Its id names the readers, so a run of another reader list never matches."""
    return Scope(f"{scope.name}+readers", ("**",), (), scope.readers)


def scope_ids(root: Path, gate: Gate) -> dict[str, str]:
    """The id of every scope, and of every scope's readers (``<scope>+readers``), here."""
    listed = listing(root, gate)
    out = {}
    for name, s in sorted(gate.scopes.items()):
        out[name] = scope_id(root, s, listed)
        if s.readers:
            out[f"{name}+readers"] = scope_id(root, readers_scope(s), listed)
    return out


# -- the run ledger ----------------------------------------------------------------------------


def read_rows(path: Path) -> list[dict]:
    """The ledger's rows, in the order they were appended; a torn or foreign line is skipped."""
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and isinstance(row.get("scopes"), dict):
            rows.append(row)
    return rows


def covering(rows: list[dict], gate: Gate, key: str, here: str) -> dict | None:
    """The newest row recorded on ``key`` (a scope, or ``<scope>+readers``) at id ``here``, if it
    passed with the command configured now; else None. The newest row on that id decides: a pass
    then a fail on the same files is not green."""
    last = None
    for row in rows:
        if row.get("scopes", {}).get(key) == here and row.get("status") in (PASSED, FAILED):
            last = row
    if last and last["status"] == PASSED and list(last.get("command", [])) == list(gate.command):
        return last
    return None


def _tests_rows(rows: list[dict], key: str, here: str) -> list[dict]:
    return [r for r in rows if r.get("kind") == TESTS and (r.get("tested") or {}).get(key) == here and r.get("status") in (PASSED, FAILED)]


def tests_covering(rows: list[dict], gate: Gate, key: str, here: str) -> dict | None:
    """The newest targeted (``--tests``) row whose ``tested`` names scope ``key`` at id ``here``, if it passed
    with the command configured now; else None (CE-306). Like ``covering``: a pass then a fail on the same
    files is red, and another command proves nothing. It is for a commit and a close's tier only (``tier_here``,
    CE-309): no status or push check asks it."""
    seen = _tests_rows(rows, key, here)
    if seen and seen[-1]["status"] == PASSED and list(seen[-1].get("command", [])) == list(gate.command):
        return seen[-1]
    return None


def tier_here(rows: list[dict], gate: Gate, key: str, here: str) -> str:
    """The gate tier the run ledger bears out for scope ``key`` at id ``here`` (CE-309, DEC-435): `whole` when
    the whole gate covers it; else `targeted` when a passing ``--tests`` run does (only a gate with no parts);
    else `red` when the newest PASSED or FAILED row on that id (a whole run's ``scopes``, or a targeted run's
    ``tested``) is FAILED; else `none`.

    Not checked: that a targeted run's tests were the right ones (the selection is the agent's)."""
    if covered(rows, gate, key, here)[0]:
        return "whole"
    if not gate.parts and tests_covering(rows, gate, key, here):
        return "targeted"
    last = None
    for r in rows:
        if r.get("status") in (PASSED, FAILED) and (r.get("scopes", {}).get(key) == here or (r.get("tested") or {}).get(key) == here):
            last = r
    return "red" if last and last["status"] == FAILED else "none"


def last_whole_green(rows: list[dict], gate: Gate, key: str) -> dict | None:
    """The newest scope id ``key`` that the whole gate covers (green with the command configured now), from the
    ids the rows record under ``scopes[key]`` (never ``tested``): ``{"id", "head", "started"}``, the head and
    start of the newest PASSED row naming it; None when the ledger holds none (CE-309: the blame baseline)."""
    seen: list[str] = []
    for r in reversed(rows):
        i = r.get("scopes", {}).get(key)
        if i and i not in seen:
            seen.append(i)
    for i in seen:
        if covered(rows, gate, key, i)[0]:
            hit = next((r for r in reversed(rows) if r.get("status") == PASSED and r.get("scopes", {}).get(key) == i), {})
            return {"id": i, "head": str(hit.get("head") or hit.get("commit") or "")[:12], "started": str(hit.get("started") or "")}
    return None


def _tests_why(rows: list[dict], key: str, here: str) -> str:
    seen = _tests_rows(rows, key, here)
    if not seen:
        return "no --tests run on it"
    return f"its newest --tests run on it {seen[-1]['status']}" if seen[-1]["status"] != PASSED else "its newest --tests run on it ran another command"


def _part_rows(rows: list[dict], part: Part, key: str, here: str) -> list[dict]:
    return [r for r in rows if r.get("part") == part.name and r.get("scopes", {}).get(key) == here and r.get("status") in (PASSED, FAILED)]


def part_covering(rows: list[dict], part: Part, key: str, here: str) -> dict | None:
    """``covering`` for one part: the newest row of this part on ``key`` at id ``here``, if it
    passed with the part's command now; else None. Another part's row never counts, whatever its
    command."""
    seen = _part_rows(rows, part, key, here)
    if seen and seen[-1]["status"] == PASSED and list(seen[-1].get("command", [])) == list(part.command):
        return seen[-1]
    return None


def covered(rows: list[dict], gate: Gate, key: str, here: str) -> tuple[bool, list[str]]:
    """Whether the whole gate passed on scope ``key`` at id ``here``, and the names of the parts
    that did not: with parts, every part must cover it; without, ``covering`` decides."""
    if not gate.parts:
        return covering(rows, gate, key, here) is not None, []
    missing = [p.name for p in gate.parts if part_covering(rows, p, key, here) is None]
    return not missing, missing


def stale_parts(rows: list[dict], gate: Gate, ids: dict[str, str]) -> list[Part]:
    """The parts ``gate run --stale`` runs, in declared order: each not fresh (no green run of it
    on its own scope's id here) or not covering the ``require`` scope's id here."""
    out = []
    for p in gate.parts:
        fresh = part_covering(rows, p, p.scope, ids[p.scope]) is not None
        if not fresh or (gate.require and part_covering(rows, p, gate.require, ids[gate.require]) is None):
            out.append(p)
    return out


def _part_why(rows: list[dict], part: Part, key: str, here: str) -> str:
    seen = _part_rows(rows, part, key, here)
    if not seen:
        return "no run on it"
    return f"its newest run on it {seen[-1]['status']}" if seen[-1]["status"] != PASSED else "its newest run on it ran another command"


def _ignored(root: Path, rel: str) -> bool:
    try:
        _git(root, "check-ignore", "-q", "--no-index", rel)
        return True
    except _GitNotRunnable:
        raise
    except Refusal:
        return False


def _ledger_path(root: Path, gate: Gate) -> Path:
    """The ledger, in a directory that git ignores: a directory gate run creates gets a
    `.gitignore` of `*`, as `.context/` does. A ledger git tracks or does not ignore is refused."""
    path = root / gate.ledger
    if not path.parent.exists():
        path.parent.mkdir(parents=True)
        (path.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    if not _ignored(root, gate.ledger) or gate.ledger in files(root):
        raise Refusal(f"the run ledger {gate.ledger} is tracked or not gitignored, so each row would sit inside the scope id it records",
                      f"untrack and ignore it (a `.gitignore` of `*` in {Path(gate.ledger).parent.as_posix()}/), or point [gate] `ledger` into .context/")
    return path


def _run_lock(ledger: Path, session: str | None, actor: str | None, what: str, run_id: str = "") -> RunLock:
    """The tree's gate-run lock, in the ledger's directory (already ignored, so in no scope id)."""
    holder = f"session {session or '?'}, actor {actor or '?'}, pid {os.getpid()}, started {_stamp(time.time())}, running {what}" + (f", run {run_id}" if run_id else "")
    return RunLock(ledger.parent / RUN_LOCK, holder)


def wait(root: Path, gate: Gate, run_id: str, timeout: float | None = None) -> tuple[int, str]:
    """``gate_detach.wait`` on this repo's ledger directory."""
    return D.wait(_ledger_path(root, gate).parent, run_id, timeout)


def _stamp(t: float) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _head(root: Path) -> str:
    """A label for the row, never part of a match: HEAD's short hash."""
    try:
        return _git(root, "rev-parse", "--short", "HEAD").decode().strip()
    except Refusal:
        return ""


def _check_args(gate: Gate, readers: bool, parts: list[str] | None, stale: bool, push: bool, fresh: bool, tests: list[str] | None = None) -> None:
    """Every refusal of a run's arguments, before any lock or ledger: a detached run makes them all
    in the caller, so a bad flag is the caller's refusal, not a state file's."""
    if tests is not None:
        if not tests:
            raise Refusal("`--tests` names no test", "give pytest node ids or paths: `context-engine gate run --tests tests/test_x.py`")
        if readers or parts or stale or push or fresh:
            raise Refusal("`--tests` with `--readers`, `--part`, `--stale`, `--push` or `--fresh`", "give `--tests` alone: it runs the readers and the tests named, and is for a commit, never the push")
    if readers and (parts or stale):
        raise Refusal("`--readers` with `--part` or `--stale`", "give one: readers belong to a single-command gate, parts to a gate split into parts")
    if parts and stale:
        raise Refusal("`--part` with `--stale`", "give one: `--part NAME` runs the parts named, `--stale` the parts whose files moved")
    if push and (readers or parts or stale):
        raise Refusal("`--push` with `--readers`, `--part` or `--stale`", "give `--push` alone: it decides which of the gate it runs (the part not covered), then the push checks")
    if fresh and not push:
        raise Refusal("`--fresh` without `--push`", "`--fresh` re-runs the whole local gate before the push checks: give `--push --fresh`")
    if not gate.command and not gate.parts:
        raise Refusal("[gate] has no `command`", 'set it in context.toml, e.g. command = ["{python}", "-m", "pytest", "-q"]; or run the gate by hand')
    if push and not gate.push and gate.ci:
        raise Refusal("`--push` but CI is this repo's push check ([gate.ci]) and no [gate.push] check is declared",
                      f"run `context-engine lint`, push the commit to its CI branch, then `context-engine gate status --require {gate.require or '<scope>'}+push`")
    if push and not gate.push:
        raise Refusal("`--push` but [gate] declares no push check and no [gate.ci]", "declare one as [gate.push.<name>] (a command that may hold {rev}), or run `context-engine gate run`")
    if gate.parts:
        if tests is not None:
            raise Refusal("[gate] declares parts, which take no `--tests`", "run `context-engine gate run --part NAME` (or `--stale`): a part is the targeted run of a gate split into parts")
        if readers:
            raise Refusal("[gate] declares parts, which take no `--readers`", "run `context-engine gate run --stale`: it re-runs the parts whose files moved")
        return
    if parts or stale:
        raise Refusal(f"`--{'part' if parts else 'stale'}` but [gate] declares no parts", "run the whole gate: `context-engine gate run` (or `context-engine gate run --readers` for the readers)")
    if readers and not any(s.readers for s in gate.scopes.values()):
        raise Refusal("no gate scope names `readers`", "run the whole gate: `context-engine gate run`")
    if tests is not None and not gate.require:
        raise Refusal("`--tests` but [gate] sets no `require`", "`--tests` records a run for `context-engine commit`'s check of `require`: set it, or run `context-engine gate run`")


def _check_tests(root: Path, tests: list[str]) -> None:
    """Each id of a targeted run is a node id or path of this repo, never an option: nothing else may
    reach the recorded command, and a path that is not there would run nothing."""
    for t in tests:
        if t.startswith("-"):
            raise Refusal(f"`--tests` id {t!r} is an option", "give node ids or paths, not pytest options: they would change what the recorded run means")
        path = t.split("::", 1)[0]
        _check_rel("`--tests` id", path)
        if not (root / path).exists():
            raise Refusal(f"`--tests` id {t!r}: {path} is not in the repo", "name an existing test file, directory or node id, written from the repo root with `/`")


def run(root: Path, gate: Gate, *, readers: bool = False, parts: list[str] | None = None, stale: bool = False,
        push: bool = False, fresh: bool = False, detach: bool = False, run_id: str | None = None,
        session: str | None = None, actor: str | None = None, tests: list[str] | None = None) -> tuple[int, str]:
    """Run the gate command at ``root`` and append its row; the reply is one line. ``readers``
    runs only the scopes' readers (their names appended to the command) and records only their
    ids: what a change outside a covered scope needs. An id that moved while the command ran is
    left out of the row (named in ``moved``): the run tested no set of those files anyone can
    name; the ids that did not move are recorded.

    With ``[gate.parts]``, it runs every part in declared order, or the named ``parts``, or with
    ``stale`` only the stale ones (``stale_parts``), and goes on past a failing part; each part
    appends its own row as it ends. The reply is a line per part, then a summary.

    ``push`` is the whole push check (CE-279): the local gate where no green run covers it
    (``fresh``: always), then every ``[gate.push]`` check on HEAD's commit, under one lock.
    ``detach`` starts the run as a child that outlives the caller and returns at once with its
    run id (``gate_detach``); ``run_id`` is the child's side of that, set by the parent only.

    ``tests`` is a targeted run (CE-306, DEC-428): the readers, then the node ids named, one row
    ``kind`` ``tests``; it covers a commit's code path (``check_commit``), never a scope or the push."""
    _check_args(gate, readers, parts, stale, push, fresh, tests)
    if tests is not None:
        _check_tests(root, tests)
    _check_test_python(root, gate, parts, push, tests)
    ledger = _ledger_path(root, gate)
    if detach:
        if push:
            _refuse_dirty(root, gate)  # a refusal is the caller's, not a started run's
        flags = [f for f, on in (("--readers", readers), ("--stale", stale), ("--push", push), ("--fresh", fresh)) if on]
        flags += [x for n in parts or [] for x in ("--part", n)]
        flags += ["--tests", *tests] if tests else []
        rid = D.mint()
        argv = [sys.executable, "-m", "context_engine", "--root", str(root)]
        argv += ["--session", session] if session else []
        argv += ["--actor", actor] if actor else []
        return D.spawn(root, ledger.parent, argv + ["gate", "run", *flags, "--run-id", rid], rid)
    if push:
        what = "the gate's push check"
    elif gate.parts:
        what = "the gate's parts" + (" (--stale)" if stale else f" ({', '.join(parts)})" if parts else "")
    else:
        what = "the gate's targeted tests" if tests else "the gate readers" if readers else "the gate command"
    if run_id:
        argv = " ".join(x for x in (("--push" if push else ""), ("--fresh" if fresh else ""), ("--readers" if readers else ""), ("--stale" if stale else ""),
                                    *[f"--part {n}" for n in parts or []], *(["--tests", *tests] if tests else [])) if x)
        started = {"id": run_id, "pid": os.getpid(), "started": _stamp(time.time()), "argv": argv, "state": "running"}
    try:
        with _run_lock(ledger, session, actor, what, run_id or ""):
            if run_id:
                D.write_state(ledger.parent, run_id, started)
            try:
                code, reply = _run_locked(root, gate, ledger, readers, parts, stale, push, fresh, run_id or D.mint(), session, actor, tests)
            except BaseException as exc:
                if run_id:
                    D.write_state(ledger.parent, run_id, {**started, "state": "finished", "exit": 1, "reply": f"the run failed before it finished: {exc}", "ended": _stamp(time.time())})
                raise
            if run_id:
                D.write_state(ledger.parent, run_id, {**started, "state": "finished", "exit": code, "reply": reply, "ended": _stamp(time.time())})
            return code, reply
    except Refusal as r:
        if run_id and not D.state_path(ledger.parent, run_id).is_file():
            D.write_state(ledger.parent, run_id, {"id": run_id, "state": "refused", "reply": str(r)})  # the lock was taken: nothing ran
        raise


def _check_test_python(root: Path, gate: Gate, parts: list[str] | None, push: bool, tests: list[str] | None) -> None:
    """Refuse, before anything runs, a command this run uses whose `{test-python}` this clone does
    not name, or names as no program here (CE-376). A command the run does not use asks nothing."""
    used = [c.command for c in gate.push] if push else []
    if gate.parts and tests is None:
        used += [p.command for p in gate.parts if push or not parts or p.name in parts]
    else:
        used.append(gate.command)
    for command in used:
        if TEST_PYTHON not in command:
            continue
        path = _test_python(root, [TEST_PYTHON])[0]
        if shutil.which(path) is None:
            raise Refusal(f"{TEST_PYTHON_FILE} names {path}, which is no program here",
                          "write the path of this clone's test interpreter on its one line")


def _run_locked(root: Path, gate: Gate, ledger: Path, readers: bool, parts: list[str] | None, stale: bool, push: bool, fresh: bool,
                run_id: str, session: str | None, actor: str | None, tests: list[str] | None = None) -> tuple[int, str]:
    """What a run does while it holds the lock."""
    if tests is not None:
        return _run_tests(root, gate, ledger, tests, run_id, session, actor)
    if push:
        return _run_push(root, gate, ledger, fresh, run_id, session, actor)
    return _run_local(root, gate, ledger, readers, parts, stale, run_id, session, actor)


def _run_local(root: Path, gate: Gate, ledger: Path, readers: bool, parts: list[str] | None, stale: bool,
               run_id: str, session: str | None, actor: str | None) -> tuple[int, str]:
    if gate.parts:
        return _run_parts(root, gate, ledger, parts, stale, run_id, session, actor)
    names = list(dict.fromkeys(r for s in gate.scopes.values() for r in s.readers))
    keep = (lambda k: k.endswith("+readers")) if readers else (lambda k: True)
    row, moved, kept, log = _run_one(root, gate, ledger, gate.argv() + (names if readers else []), gate.command,
                                     "readers" if readers else "all", keep, names if readers else [], session, actor, "", run_id)
    status, seconds = row["status"], row["seconds"]
    what = "gate readers" if readers else "gate"
    if status == INCONSISTENT:
        return 1, f"{what} {status}: the files of {', '.join(moved)} changed while it ran ({seconds}s), so the run counts for nothing; run it again; log {row['log']}"
    unrecorded = f"; not recorded on {', '.join(moved)}: their files changed while it ran" if moved else ""
    return (0 if status == PASSED else 1), f"{what} {status} in {seconds}s ({_last_line(log)}) on {', '.join(kept.values())}{unrecorded}; log {row['log']}"


def _run_tests(root: Path, gate: Gate, ledger: Path, tests: list[str], run_id: str, session: str | None, actor: str | None) -> tuple[int, str]:
    """A targeted run (CE-306): the command with the readers, then the ids, appended; one row, keyed
    on the ``require`` scope's whole content id (``tested``), with only the ``+readers`` ids in ``scopes``."""
    names = list(dict.fromkeys(r for s in gate.scopes.values() for r in s.readers))
    args = list(dict.fromkeys([*names, *tests]))
    req = gate.require
    row, moved, kept, log = _run_one(root, gate, ledger, gate.argv() + args, gate.command, TESTS, lambda k: k.endswith("+readers") or k == req,
                                     args, session, actor, "tests", run_id, tests=list(tests))
    status, seconds = row["status"], row["seconds"]
    if status == INCONSISTENT:
        return 1, f"gate --tests {status}: the files of {req} changed while it ran ({seconds}s), so the run counts for nothing; run it again; log {row['log']}"
    unrecorded = f"; not recorded on {', '.join(moved)}: their files changed while it ran" if moved else ""
    return (0 if status == PASSED else 1), (f"gate --tests {status} in {seconds}s ({_last_line(log)}) on {req}'s files, for a commit of them "
                                            f"(not the push: the whole gate runs for that){unrecorded}; log {row['log']}")


def _dirty(root: Path, gate: Gate) -> list[str]:
    """The paths of the ``require`` scope with an uncommitted change (staged, unstaged or untracked)."""
    if not gate.require:
        return []
    scope = gate.scopes[gate.require]
    toks = [t.decode("utf-8", "surrogateescape") for t in _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all").split(b"\0") if t]
    out, i = [], 0
    while i < len(toks):
        xy, path = toks[i][:2], toks[i][3:]
        paths = [path] + ([toks[i + 1]] if xy[0] in "RC" and i + 1 < len(toks) else [])  # a rename lists its old path next
        i += len(paths)
        out += [x for x in paths if scope.matches(x)]
    return sorted(set(out))


def _head_content(root: Path, gate: Gate, sha: str) -> dict[str, str]:
    """``{require: id}``: the ``require`` scope's content id of commit ``sha``, read from the working tree
    only while HEAD is ``sha`` and the scope has no uncommitted change (checked before and after), else
    ``{}`` (CE-300, DEC-418): then a row matches its commit alone."""
    if not gate.require:
        return {}
    def sound() -> bool:
        return _git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip() == sha and not _dirty(root, gate)
    if not sound():
        return {}
    got = scope_id(root, gate.scopes[gate.require], listing(root, gate))
    return {gate.require: got} if sound() else {}


def _push_rows(rows: list[dict], check: PushCheck, sha: str, content: dict[str, str] | None = None) -> list[dict]:
    """The finished rows of push check ``check`` on commit ``sha`` or on the same ``require`` content."""
    want = content or {}
    return [r for r in rows if r.get("kind") == "push" and r.get("part") == check.name and r.get("status") in (PASSED, FAILED)
            and (r.get("commit") == sha or (want and all((r.get("content") or {}).get(k) == v for k, v in want.items())))]


def push_covering(rows: list[dict], check: PushCheck, sha: str, content: dict[str, str] | None = None) -> dict | None:
    """The newest row of push check ``check`` on commit ``sha`` or on the same ``require`` content id
    (``content``, CE-300), if it passed with the command now."""
    seen = _push_rows(rows, check, sha, content)
    if seen and seen[-1]["status"] == PASSED and list(seen[-1].get("command", [])) == list(check.command):
        return seen[-1]
    return None


def _push_why(rows: list[dict], check: PushCheck, sha: str, content: dict[str, str] | None = None) -> str:
    seen = _push_rows(rows, check, sha, content)
    if not seen:
        return "no run on it"
    return f"its newest run on it {seen[-1]['status']}" if seen[-1]["status"] != PASSED else "its newest run on it ran another command"


def _local_covered(rows: list[dict], gate: Gate, ids: dict[str, str]) -> str:
    """What the local gate still needs for a push: "" (nothing: a green run covers the ``require``
    scope, readers and parts included), "all", or "readers"."""
    if not gate.require:
        return "all"
    if gate.parts:
        return "all" if stale_parts(rows, gate, ids) else ""
    if covering(rows, gate, gate.require, ids[gate.require]) is None:
        return "all"
    key = f"{gate.require}+readers"
    if key in ids and covering(rows, gate, key, ids[key]) is None:
        return "readers"
    return ""


def _refuse_dirty(root: Path, gate: Gate) -> None:
    dirty = _dirty(root, gate)
    if dirty:
        raise Refusal(f"{gate.require!r} has uncommitted changes ({', '.join(dirty[:3])}{' ...' if len(dirty) > 3 else ''}), and the push checks test the commit, not the working tree",
                      "commit them first (`context-engine commit <paths>`), then `context-engine gate run --push`")


def _run_push(root: Path, gate: Gate, ledger: Path, fresh: bool, run_id: str, session: str | None, actor: str | None) -> tuple[int, str]:
    sha = _git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()  # resolved once: HEAD may move while a check runs
    _refuse_dirty(root, gate)
    lines, ok = [], True
    need = "" if gate.ci else "all" if fresh else _local_covered(read_rows(ledger), gate, scope_ids(root, gate))  # CI is the whole gate: never a local run (DEC-464)
    if gate.ci:
        lines.append("gate: CI is the whole gate ([gate.ci]): the local gate is not run; `gate status --require <scope>+push` reads CI's run")
    elif need:
        code, reply = _run_local(root, gate, ledger, need == "readers", None, bool(gate.parts) and not fresh, run_id, session, actor)  # parts: only the stale ones
        ok = ok and code == 0
        lines.append(reply)
    else:
        lines.append(f"gate: the local gate is already green on {gate.require}'s files: not re-run (`--fresh` re-runs it)")
    for check in gate.push:
        content = _head_content(root, gate, sha)  # right before each check: a long local gate lets HEAD or the files move
        hit = None if fresh else push_covering(read_rows(ledger), check, sha, content)
        if hit:
            if hit.get("commit") == sha:
                lines.append(f"gate push {check.name}: already PASSED on {sha[:12]}: not re-run (`--fresh` re-runs it)")
            else:
                lines.append(f"gate push {check.name}: covered on {sha[:12]}: PASSED on commit {str(hit.get('commit'))[:12]} with the same code content "
                             f"({next(iter(content.values()))}): not re-run (`--fresh` re-runs it)")
            continue
        row, log = _run_push_check(root, ledger, check, sha, session, actor, run_id, content)
        ok = ok and row["status"] == PASSED
        lines.append(f"gate push {check.name} {row['status']} in {row['seconds']}s ({_last_line(log)}) on commit {sha[:12]}; log {row['log']}")
    lines.append(f"gate --push: {'green' if ok else 'RED'} on commit {sha[:12]}" + ("" if ok else ": see the lines above"))
    return (0 if ok else 1), "\n".join(lines)


def _run_push_check(root: Path, ledger: Path, check: PushCheck, sha: str, session: str | None, actor: str | None, run_id: str,
                    content: dict[str, str] | None = None) -> tuple[dict, Path]:
    """Run one push check on commit ``sha`` and append its row: keyed on the commit and the ``require``
    scope's content id (``content``, ``{}`` when not soundly taken), never in ``scopes``."""
    started = time.time()
    log = ledger.parent / f"{dt.datetime.fromtimestamp(started).strftime('%Y%m%dT%H%M%S')}-{os.getpid()}-push-{check.name}.log"
    env = {k: v for k, v in os.environ.items() if k != PART_ENV}
    argv = _test_python(root, check.argv(sha))
    with open(log, "wb") as out:
        try:
            code = subprocess.run(argv, cwd=root, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env).returncode
        except OSError as exc:
            out.write(f"could not start {argv!r}: {exc}\n".encode())
            code = 127
    row = {
        "started": _stamp(started), "seconds": round(time.time() - started, 1), "status": PASSED if code == 0 else FAILED, "exit": code, "part": check.name,
        "kind": "push", "commit": sha, "command": list(check.command), "args": [sha], "scopes": {}, "content": dict(content or {}),
        "log": log.relative_to(root).as_posix(), "head": sha[:7], "session": session or "", "actor": actor or "", "run": run_id,
    }
    with open(ledger, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")
    return row, log


def _run_parts(root: Path, gate: Gate, ledger: Path, parts: list[str] | None, stale: bool, run_id: str, session: str | None, actor: str | None) -> tuple[int, str]:
    names = [p.name for p in gate.parts]
    unknown = [n for n in parts or [] if n not in names]
    if unknown:
        raise Refusal(f"no gate part named {unknown[0]!r}", f"name one of: {', '.join(names)}")
    if parts:
        chosen = [p for p in gate.parts if p.name in parts]
    elif stale:
        chosen = stale_parts(read_rows(ledger), gate, scope_ids(root, gate))
        if not chosen:
            return 0, "gate: every part is fresh" + (f" and covers {gate.require}" if gate.require else "") + ": nothing to run"
    else:
        chosen = list(gate.parts)
    lines, results = [], {PASSED: [], FAILED: [], INCONSISTENT: []}
    for p in chosen:
        row, moved, kept, log = _run_one(root, gate, ledger, p.argv(), p.command, p.name, lambda k: True, [], session, actor, p.name, run_id)
        status, seconds = row["status"], row["seconds"]
        results[status].append(p.name)
        if status == INCONSISTENT:
            lines.append(f"gate part {p.name} {status}: the files of {', '.join(moved)} changed while it ran ({seconds}s), so the run counts for nothing; run it again; log {row['log']}")
            continue
        unrecorded = f"; not recorded on {', '.join(moved)}: their files changed while it ran" if moved else ""
        lines.append(f"gate part {p.name} {status} in {seconds}s ({_last_line(log)}) on {', '.join(kept.values())}{unrecorded}; log {row['log']}")
    summary = f"gate: {len(chosen)} part{'s' if len(chosen) != 1 else ''} run: {len(results[PASSED])} {PASSED}"
    summary += "".join(f"; {s}: {', '.join(results[s])}" for s in (FAILED, INCONSISTENT) if results[s])
    return (0 if len(results[PASSED]) == len(chosen) else 1), "\n".join([*lines, summary])


def _run_one(root: Path, gate: Gate, ledger: Path, argv: list[str], command: tuple[str, ...], part: str, keep, args: list[str],
             session: str | None, actor: str | None, tag: str, run_id: str = "", tests: list[str] | None = None) -> tuple[dict, list[str], dict[str, str], Path]:
    """Run one command, append its row and return it, with the ids that moved, those kept, and
    its log. ``tag`` goes in the log's name, so parts run in the same second keep their logs.
    ``tests`` makes it a targeted row (CE-306): the ``require`` id goes in ``tested``, never ``scopes``,
    and the row is INCONSISTENT when that id moved."""
    argv = _test_python(root, argv)
    before = {k: v for k, v in scope_ids(root, gate).items() if keep(k)}
    started = time.time()
    log = ledger.parent / f"{dt.datetime.fromtimestamp(started).strftime('%Y%m%dT%H%M%S')}-{os.getpid()}{'-' + tag if tag else ''}.log"
    env = {k: v for k, v in os.environ.items() if k != PART_ENV}  # never an inherited part's name
    if gate.parts:
        env[PART_ENV] = part
    with open(log, "wb") as out:
        try:
            code = subprocess.run(argv, cwd=root, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env).returncode
        except OSError as exc:
            out.write(f"could not start {argv!r}: {exc}\n".encode())
            code = 127
    seconds = round(time.time() - started, 1)
    try:
        after = {k: v for k, v in scope_ids(root, gate).items() if keep(k)}
    except Refusal:
        after = {}
    # Each id is judged on its own: a scope whose files did not move is recorded, so a change
    # elsewhere during a long run (another session's op-log line, a HANDOFF edit) costs only the
    # ids it moved, never the code scope's. INCONSISTENT only when every id moved.
    moved = sorted(k for k in before if before[k] != after.get(k))
    kept = {k: v for k, v in before.items() if k not in moved}
    status = INCONSISTENT if not kept else PASSED if code == 0 else FAILED
    if tests is not None:
        status = INCONSISTENT if gate.require not in kept else PASSED if code == 0 else FAILED
    row = {
        "started": _stamp(started), "seconds": seconds, "status": status, "exit": code, "part": part,
        "command": list(command), "args": list(args), "scopes": kept,
        "log": log.relative_to(root).as_posix(), "head": _head(root), "session": session or "", "actor": actor or "",
    }
    if tests is not None:
        row["kind"], row["tests"] = TESTS, list(tests)
        row["tested"] = {gate.require: kept[gate.require]} if gate.require in kept else {}
        row["scopes"] = {k: v for k, v in kept.items() if k != gate.require}  # never the scope's own name: it covers nothing but a commit
    if run_id:
        row["run"] = run_id
    if moved:
        row["moved"] = moved
    with open(ledger, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")
    return row, moved, kept, log


def _last_line(log: Path) -> str:
    lines = [ln.strip() for ln in log.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    return (lines[-1].strip("= ") if lines else "no output")[:160]


def _verdict(rows: list[dict], gate: Gate, key: str, here: str) -> tuple[bool, str]:
    row = covering(rows, gate, key, here)
    if row:
        return True, f"{key}: covered on {here} by the {row.get('part', 'all')} run of {row['started']} ({row['seconds']}s, {row.get('log', '')})"
    seen = [r for r in rows if r.get("scopes", {}).get(key) == here]
    why = f"its newest run on it {seen[-1]['status']}" if seen else "no run on it"
    return False, f"{key}: NOT covered on {here} ({why})"


def _push_lines(root: Path, gate: Gate, rows: list[dict], sha: str | None = None) -> tuple[list[str], bool]:
    """A line per push check: passed on HEAD's commit (or on ``sha``) with its command now, or not and why."""
    sha = sha or _git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    content = _head_content(root, gate, sha)
    out, ok = [], True
    for c in gate.push:
        row = push_covering(rows, c, sha, content)
        ok = ok and row is not None
        if row and row.get("commit") != sha:
            out.append(f"push {c.name}: covered on commit {sha[:12]} by the run of {row['started']} on commit {str(row.get('commit'))[:12]}, "
                       f"same code content ({next(iter(content.values()))})")
        else:
            out.append(f"push {c.name}: passed on commit {sha[:12]} by the run of {row['started']} ({row['seconds']}s, {row.get('log', '')})" if row
                       else f"push {c.name}: NOT passed on commit {sha[:12]} ({_push_why(rows, c, sha, content)})")
    return out, ok


def status(root: Path, gate: Gate, require: str = "", rev: str = "") -> tuple[int, str]:
    """What ``_status`` says, with a line for each detached run still of interest (``gate_detach.lines``)
    and for each push check (``push <name>: passed on commit ...``). ``--require <scope>+push`` is
    the push's own check (CE-279): what ``<scope>+readers`` (``+parts`` with parts) needs, every push
    check passed on HEAD's commit with its command now, and no uncommitted change in the scope; the
    push checks test the commit, so they are not keyed on the working tree's ids. When the local
    part is red, the remedy names ``gate run --push`` (which runs just what is missing, the readers
    alone when only they moved), not ``gate run --readers``.

    With ``[gate.ci]`` the CI run is the whole gate (``_ci_status``, CE-339): no local run is asked. ``rev``
    checks that commit instead of HEAD (the tree is then not looked at)."""
    if not gate.scopes:
        raise Refusal("[gate] declares no scopes", "declare one, e.g. [gate.scopes.all] (include defaults to every file)")
    name, _, tail = require.partition("+")
    rows = read_rows(root / gate.ledger)
    ledger_dir = (root / gate.ledger).parent
    if rev and tail != "push":
        raise Refusal("`--rev` without `--require <scope>+push`", "`--rev` names the commit the push check reads: give `--require <scope>+push --rev <sha>`")
    if tail == "push":
        if not gate.push and not gate.ci:
            raise Refusal(f"`--require {require}` but [gate] declares no push check and no [gate.ci]", "declare one as [gate.push.<name>] or [gate.ci], or require the scope alone")
        if name not in gate.scopes:
            raise Refusal(f"no gate scope named {name!r}", f"name one of: {', '.join(sorted(gate.scopes))}")
        if gate.ci:
            return _ci_status(root, gate, require, name, rev, rows, ledger_dir)
        if rev:
            raise Refusal("`--rev` but [gate] declares no [gate.ci]", "`--rev` reads CI's run on that commit; without CI the push checks test HEAD")
        base = f"{name}+parts" if gate.parts else f"{name}+readers" if gate.scopes[name].readers else name
        code, text = _status(root, gate, base)
        body = text.splitlines()
        local = body.pop()
        pl, pok = _push_lines(root, gate, rows)
        dirty = _dirty_in(root, gate.scopes[name])
        out = [*D.lines(ledger_dir), *body, *pl]
        if dirty:
            out.append(f"{name}: UNCOMMITTED changes ({', '.join(dirty[:3])}{' ...' if len(dirty) > 3 else ''}): the push checks test the commit")
        if code == 0 and pok and not dirty:
            return 0, "\n".join([*out, f"require {require}: green"])
        lead = local.split(": red: ", 1)[1].split(": run `", 1)[0] if code else ""
        why = ((f"{lead}: " if lead and not lead.startswith("run `") else "") + "run `context-engine gate run --push` "
               "(it runs what the local gate still needs, then the push checks)") if code else "commit the changes above, then `context-engine gate run --push`" if dirty else "run `context-engine gate run --push`"
        return 1, "\n".join([*out, f"require {require}: red: {why}"])
    code, text = _status(root, gate, require)
    body = text.splitlines()
    last = [body.pop()] if require else []
    pl = _push_lines(root, gate, rows)[0] if gate.push else []
    return code, "\n".join([*D.lines(ledger_dir), *body, *pl, *last])


def _ci_status(root: Path, gate: Gate, require: str, name: str, rev: str, rows: list[dict], ledger_dir: Path) -> tuple[int, str]:
    """``--require <scope>+push`` where ``[gate.ci]`` is declared (CE-339, DEC-464): green iff CI's verdict on the
    commit is green, every declared push check passed on it, and (checking HEAD) the scope has no uncommitted
    change. No local whole run, readers or parts are asked: CI's run is the whole gate.

    Not checked: that the workflow runs the whole suite (``ci.py``)."""
    ci = gate.ci
    if not (root / ci.workflow).is_file():
        raise Refusal(f"[gate.ci] `workflow` {ci.workflow} is not in the tree", "point it at the workflow file that runs the whole gate")
    if rev.startswith("-"):
        raise Refusal(f"`--rev` {rev!r} is an option", "give a commit hash")
    sha = _git(root, "rev-parse", "--verify", f"{rev or 'HEAD'}^{{commit}}").decode().strip()
    v = CI.verdict(root, ci, sha)
    s12 = sha[:12]
    where = f" (run {v.run_id}, {v.url})" if v.run_id else ""
    line = {CI.GREEN: f"ci {ci.workflow}: green on commit {s12}{where}",
            CI.RUNNING: f"ci {ci.workflow}: RUNNING on commit {s12}{where}",
            CI.RED: f"ci {ci.workflow}: RED ({v.detail}) on commit {s12}{where}",
            CI.ABSENT: f"ci {ci.workflow}: NO RUN on commit {s12} ({v.detail})",
            CI.UNKNOWN: f"ci {ci.workflow}: UNKNOWN ({v.detail}) on commit {s12}"}[v.state]
    pl, pok = _push_lines(root, gate, rows, sha) if gate.push else ([], True)
    dirty = [] if rev else _dirty_in(root, gate.scopes[name])
    out = [*D.lines(ledger_dir), line, *pl]
    if dirty:
        out.append(f"{name}: UNCOMMITTED changes ({', '.join(dirty[:3])}{' ...' if len(dirty) > 3 else ''}): CI tested the commit, not the working tree")
    if v.state == CI.GREEN and pok and not dirty:
        return 0, "\n".join([*out, f"require {require}: green"])
    if v.state != CI.GREEN:
        why = {CI.ABSENT: f"push the commit to the branch CI runs on (`git push origin {sha}:ci/{sha}`) and watch it",
               CI.RUNNING: "wait for the CI watcher's verdict, then run this again",
               CI.RED: "the failing run is a red gate: fix it in a new session, then push the fix to its CI branch",
               CI.UNKNOWN: "check the run by hand (the Actions page for that commit; manual-mode gate-status) or retry: an unreachable CI is never green"}[v.state]
    elif not pok:
        why = "a push check has not passed on the commit: run `context-engine gate run --push`"
    else:
        why = "commit the changes above: CI tested the commit, not the working tree"
    return 1, "\n".join([*out, f"require {require}: red: {why}"])


def _dirty_in(root: Path, scope: Scope) -> list[str]:
    return _dirty(root, Gate(require=scope.name, scopes={scope.name: scope}))


def _status(root: Path, gate: Gate, require: str = "") -> tuple[int, str]:
    """One line per scope, and per scope's readers: its id here and whether a green run covers
    it. ``require`` names what must be covered, or the exit code is 1 and the last line says what
    to run: a scope (``code``: what ``context-engine commit`` checks for a path in it), or a
    scope with its readers (``code+readers``: what a hand-edited file the scope leaves out
    needs)."""
    if gate.parts:
        return _status_parts(root, gate, require)
    name, plus, _ = require.partition("+")
    keys = sorted(gate.scopes) + sorted(f"{n}+readers" for n, s in gate.scopes.items() if s.readers)
    if require and require not in keys:
        raise Refusal(f"no gate scope named {require!r}", f"name one of: {', '.join(keys)}")
    rows = read_rows(root / gate.ledger)
    out, ok = [], {}
    ids = scope_ids(root, gate)
    for key, here in ids.items():
        ok[key], line = _verdict(rows, gate, key, here)
        out.append(line)
    if gate.require and gate.require in ids:
        out += _tests_line(rows, gate, ids[gate.require])
    if not require:
        return 0, "\n".join(out)
    code, part = ok[name], ok[require] if plus else True
    if code and part:
        out.append(f"require {require}: green")
    elif code:
        out.append(f"require {require}: red: the scope is covered, its readers are not (a file it leaves out changed): run `context-engine gate run --readers`")
    else:
        out.append(f"require {require}: red: run `context-engine gate run` ({' '.join(gate.command)})")
    return (0 if code and part else 1), "\n".join(out)


def _tests_line(rows: list[dict], gate: Gate, here: str) -> list[str]:
    """The line for a targeted run on the ``require`` scope's current id, if there is one: what a commit
    takes, said apart from the scope's own coverage, which it never is (CE-306)."""
    seen = _tests_rows(rows, gate.require, here)
    if not seen:
        return []
    row = seen[-1]
    if tests_covering(rows, gate, gate.require, here):
        ids = row.get("tests", [])
        more = " ..." if len(ids) > 3 else ""
        return [f"{gate.require}: a --tests run covers {here} for a commit (not the push): the run of {row['started']} ({row['seconds']}s, {row.get('log', '')}), tests {', '.join(ids[:3])}{more}"]
    return [f"{gate.require}: {_tests_why(rows, gate.require, here)} ({here}): a commit needs a green one"]


def _status_parts(root: Path, gate: Gate, require: str) -> tuple[int, str]:
    """``status`` for a gate split into parts: a line per scope (covered when every part passed on
    its id), a line per part (fresh, or STALE: what ``gate run --stale`` runs), and with
    ``require`` (a scope, or ``<scope>+parts``: the scope covered and every part fresh) a last
    line naming what to run."""
    keys = sorted(gate.scopes) + sorted(f"{n}+parts" for n in gate.scopes)
    if require and require not in keys:
        raise Refusal(f"no gate scope named {require!r}", f"name one of: {', '.join(keys)}")
    rows = read_rows(root / gate.ledger)
    ids = scope_ids(root, gate)
    out, missing = [], {}
    for key, here in ids.items():
        ok, missing[key] = covered(rows, gate, key, here)
        if ok:
            out.append(f"{key}: covered on {here} (every part passed on it)")
        else:
            whys = "; ".join(f"part {p.name}: {_part_why(rows, p, key, here)}" for p in gate.parts if p.name in missing[key])
            out.append(f"{key}: NOT covered on {here} ({whys})")
    stale = [p.name for p in stale_parts(rows, gate, ids)]
    unfresh = []
    for p in gate.parts:
        here = ids[p.scope]
        row = part_covering(rows, p, p.scope, here)
        if row is None:
            unfresh.append(p.name)
            out.append(f"part {p.name} (scope {p.scope}): STALE on {here} ({_part_why(rows, p, p.scope, here)})")
        elif p.name in stale:
            out.append(f"part {p.name} (scope {p.scope}): STALE: it passed on {here}, not on {gate.require}'s files ({ids[gate.require]})")
        else:
            out.append(f"part {p.name} (scope {p.scope}): fresh on {here} by the run of {row['started']} ({row['seconds']}s, {row.get('log', '')})")
    if not require:
        return 0, "\n".join(out)
    name, plus, _ = require.partition("+")
    need = list(dict.fromkeys(n for n in [p.name for p in gate.parts] if n in missing[name] or (plus and n in unfresh)))
    if not need:
        out.append(f"require {require}: green")
        return 0, "\n".join(out)
    what = "--stale" if set(need) <= set(stale) else " ".join(f"--part {n}" for n in need)
    out.append(f"require {require}: red: run `context-engine gate run {what}` (parts {', '.join(need)})")
    return 1, "\n".join(out)


def _under(root: Path, path: str, listed: list[str]) -> list[str]:
    """The files a commit path stands for: a directory's listed files, else the path itself
    (a file, or one deleted from the tree and the index, which is a change all the same)."""
    rel = path.rstrip("/")
    if (root / rel).is_dir():
        return [f for f in listed if f.startswith(rel + "/")]
    return [rel, *(f for f in listed if f.startswith(rel + "/"))]


def _unnamed(root: Path, gate: Gate, paths: list[str], tests: tuple[str, ...], row: dict) -> str | None:
    """The first changed test file the commit carries that ``row`` (a targeted run) does not name, or None.
    A changed test file is an uncommitted path of the ``require`` scope under one of the commit's paths and
    one of the ``tests`` roots, still in the work tree (a deleted one cannot be run). It is named when an id
    of the row, cut at its first ``::``, is that file or a directory above it."""
    ps = [p.rstrip("/") for p in paths]
    roots = [t.rstrip("/") for t in tests]
    named = [t.split("::", 1)[0].rstrip("/") for t in row.get("tests", [])]
    for f in _dirty(root, gate):
        if not any(f == p or f.startswith(p + "/") for p in ps) or not any(f == r or f.startswith(r + "/") for r in roots):
            continue
        if (root / f).is_file() and not any(f == n or f.startswith(n + "/") for n in named):
            return f
    return None


def check_commit(root: Path, gate: Gate, paths: list[str], tests: tuple[str, ...] = (),
                 named: frozenset[str] | set[str] = frozenset()) -> None:
    """Refuse a session's own commit that names a path in the ``require`` scope unless a green run
    covers that scope's current id (FRAMEWORK §8.5 G-V1). Files the op lines the commit takes name
    (``named``, ``commit.named_paths``) are not counted, file by file, so a given directory holding
    such records and dirty code still hits on the code: the engine's own commits of its writes run
    no gate (FRAMEWORK §5.5 rule 4, CE-211).

    The exemption is by op line, not by kind of file. Trap: a hand edit to a record an op line also
    names skips the gate here; ``working.py::Engine._lint_carried`` still lints it.

    A gate without parts also takes a green targeted run (``gate run --tests``, CE-306, DEC-428) on that
    id: ``tests_covering``, provided its ids name every changed test file the commit carries (``tests``
    are the test roots, ``[guards] tests``). That is enough for a commit and never for a push: the run
    tested exactly these files, and a commit is one local step, undone by the next; it did not run the
    tests of the code it was not told about, which the close's and the push's whole gate do. With parts,
    ``gate run --stale`` is already the targeted run.

    The scope's readers are not checked here. A green row on the scope is a whole-gate run,
    readers included, on exactly these files; what the readers would re-check is the files the
    scope leaves out, which a commit of a path in it does not commit. Their id is keyed on every
    file, the op log included (lint reads it), so every engine write moves it, this session's or
    a concurrent one's: requiring it here refused code commits on activity unrelated to them
    (CE-78). A hand-edited file outside the scope needs ``gate status --require
    <scope>+readers``, as a records-only commit, which is not refused, always has."""
    if not gate.require or not paths:
        return
    scope = gate.scopes[gate.require]
    listed = listing(root, gate)
    hit = next((p for p in paths if any(f not in named and scope.matches(f) for f in _under(root, p, listed))), None)
    if hit is None:
        return
    rows = read_rows(root / gate.ledger)
    here = scope_id(root, scope, listed)
    ok, missing = covered(rows, gate, scope.name, here)
    if ok:
        return
    why = ""
    if not gate.parts:
        row = tests_covering(rows, gate, scope.name, here)
        miss = _unnamed(root, gate, paths, tuple(tests), row) if row else None
        if row and miss is None:
            return
        why = f"; the --tests run of {row['started']} does not name the changed test file {miss}" if row else f"; {_tests_why(rows, scope.name, here)}"
    if gate.parts:  # every part must have passed on these files; freshness is not checked, as the readers are not
        raise Refusal(f"{hit} is in gate scope {scope.name!r}, which no green gate run covers ({here}); parts not passed on it: {', '.join(missing)}",
                      "run `context-engine gate run --stale` (the stale parts, recorded), then commit; `context-engine gate status` says what is covered")
    raise Refusal(f"{hit} is in gate scope {scope.name!r}, which no green gate run covers ({here}){why}",
                  "run `context-engine gate run --tests <the changed code's tests>` (minutes: those tests and the readers, recorded) or `context-engine gate run` (the whole gate), "
                  "then commit; `context-engine gate status` says what is covered")
