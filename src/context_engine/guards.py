"""The guard catalogue's doc, trace and tool-ownership guards (FRAMEWORK §8.2 to §8.4; CE-14).

Each guard is one function from an :class:`~context_engine.working.Engine` to a list of
:class:`~context_engine.store.Failure`, and each docstring says what it deliberately does not
check (P7). ``lint`` runs them all; ``Engine.lint`` drops the ids ``[guards] off`` names.

What a doc guard reads is configured, never guessed: G-D1's caps sit on ``[[routes]]``, and G-D3,
G-T3 and G-D7 read the paths listed in ``[guards]``. A path list that is empty checks nothing.
G-D12 reads the spec and the coverage maps ``[guards]`` names, and is off while neither is set.
G-D13 reads ``[guards] reader_docs`` and the repo's id series, and is off while that list is empty.
G-D14 (CE-269) reads every kind's ``types`` and records for the keys OKF v0.3 defines (``okf.DEFINED_KEYS``).
G-D15 (CE-247) reads every routed doc and every record file for C0 control bytes and DEL.
G-W15 (CE-341) reads ``[guards] todos``: a task-shaped line there names an open board item.
G-T3 also reads the `code:` links of the ``[working] decision`` kind's current records. G-D4
reads ``[guards] liveness`` and ``history`` (with ``liveness_given`` for docs whose opening lines
the repo may not edit), and G-D5 reads ``[guards] numbers``; each is off while its lists are empty.
G-D4's freshness half (``stale``, CE-136) reads every record, ``[working] criteria`` and
``[working] register`` whatever those lists hold: an expired ``stale_after`` on a live item is red.

The correctness chain (G-I1, G-I2, G-T1, G-T2, G-T6; CE-25) reads ``[guards] charter``, ``stories``,
``tests`` and ``claim`` with ``[working] criteria``: a guard is off while a source it needs is unset,
and red when a set path is missing or a source yields nothing (no goal row, no criterion row, no
claim), so a reworded table or a pattern that does not fit cannot pass by finding nothing.
G-T8 (CE-206) reads ``[working] criteria`` and ``board``: a `manual` criterion is named by an open board item.
G-I3 (CE-113) reads the ``[working] decision`` kind's current records: a ruling made on the owner's
delegation names who ruled (`ruled_by`) and keeps the owner's words apart from it. G-I4 (CE-189)
reads them too: no two current decisions share a title.
G-V5 (CE-273, ``tests_in_scope``) reads ``[gate] require`` and ``[guards] tests``: the required scope keeps every test.

``framework_status`` (CE-141) is no guard: it reads what G-D12 reads, the board and the guard ids lint
reports, and gives each item of the spec one build status, on demand (`context-engine coverage`).

Not here (FRAMEWORK §8, with their homes): G-T5 mutation per criterion, G-T4 structural anchors, G-T7 deviations, G-W10 (housekeeping's run), G-W11 (working.py::Engine.lint_working), G-V1 to
G-V3 (the run ledger).
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import TYPE_CHECKING, Iterable, Iterator, Sequence

from . import decisions as D
from . import gate as GATE
from . import ledger as L
from . import okf
from . import review as R
from .bootstrap import ENGINE_DIR
from .commit import op_paths
from .config import CONFIG_NAME, LIVENESS, RESERVED_PREFIXES, STANDARD_PREFIXES
from .errors import Refusal
from .store import ALIASES, LANE_RE, OKF_STATUS, SESSION_OWNED, Failure, head_id, key_order

if TYPE_CHECKING:
    from .working import Engine

FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")  # a fence line: its marker run, then the info string (CE-61)
# a frontmatter line (CE-61): a `key:` line, a list item, an indented continuation, a comment, or blank
FM_KEY_RE = re.compile(r"^[A-Za-z_][\w.-]*\s*:(?:\s|$)")
FM_LINE_RE = re.compile(r"^(?:[A-Za-z_][\w.-]*\s*:(?:\s|$)|\s*-(?:\s|$)|\s+\S|\s*#|\s*$)")
SPAN_RE = re.compile(r"`([^`\n]+)`")
LINK_RE = re.compile(r"!?\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REF_DEF_RE = re.compile(r"^\s{0,3}\[[^\]\n]+\]:\s*<?(\S+?)>?(?:\s|$)")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
# a `file::symbol` span: a path with a `/` or a file extension, then a dotted name (`()` allowed)
CODE_REF_RE = re.compile(r"^(?P<file>[\w.\-/]*(?:/|\.[A-Za-z0-9]+)[\w.\-/]*)::(?P<symbol>[A-Za-z_][\w.]*)(?:\(\))?$")
# a span naming a file: a path with a `/`, or a name with an extension the repo keeps text in
PATH_SPAN_RE = re.compile(r"^(?P<file>[\w][\w.\-/]*?\.(?:py|md|toml|json|jsonl|yml|yaml|txt|cfg|ini|sh|ps1|feature)|[\w][\w.\-]*(?:/[\w.\-]+)+/?)$")
HISTORY_MARK = "*HISTORY —*"
KEY_RE = r"\d{4}-\d{2}-\d{2}[a-z]+"
WARN = "⚠"
BOLD_CAPS_RE = re.compile(r"\*\*(?=[^*\n]*[A-Z]{4})[^*a-z\n]+\*\*")
STRING_RE = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'")  # TOML strings, blanked before a `#` is read as a comment
NUMBER_KEY_RE = re.compile(r"([\w-]+)\s*=\s*[-+]?\d[\d_]*(?:\.\d+)?(?=\s*(?:[,}\]]|$))")  # `key = 12`, also inside `{ ... }`
PROVENANCE_RE = re.compile(r"provenance:\s*(MEASURED|JUDGEMENT)\b")
SKIP_DIRS = {".git", ".scratch", ".context", ENGINE_DIR, "__pycache__", "node_modules", ".venv", "venv", ".pytest_cache"}  # ENGINE_DIR holds the engine's env (kit README § 1)


def tests_in_scope(e: Engine) -> list[Failure]:
    """G-V5 (CE-273, US-27, AC-232): the scope `[gate] require` names keeps every test. A test is
    code: a commit that adds or changes one must need a green gate run, so a scope that excludes
    a file under `[guards] tests` would let `context-engine commit` wave it through. Red for each
    such file, naming the scope. A test that reads prose or records goes in the scope's `readers`,
    never out of the scope.

    Off while `[gate] require` or `[guards] tests` is unset, outside a git work tree (the gate
    lists files through git), and with G-V5 in `[guards] off`.

    Not checked: a part's scope (`[gate.parts]`: the part's own tests are checked against it by
    scope_guard), a file under a test root that is not a test (a fixture is code here too), and
    files git ignores."""
    gate, roots = e.store.config.gate, e.store.config.guards.tests
    if not (gate.require and roots and gate.require in gate.scopes):
        return []
    try:
        listed = GATE.listing(e.root, gate)
    except Refusal:
        return []
    scope = gate.scopes[gate.require]
    tops = [r.rstrip("/") for r in roots]
    out: list[Failure] = []
    for rel in listed:
        if any(rel == t or rel.startswith(t + "/") for t in tops) and (e.root / rel).is_file() and not scope.matches(rel):
            out.append(Failure("G-V5", "context.toml", f"`[gate.scopes.{scope.name}]` leaves out {rel}, a test: a commit changing it would need no gate run",
                               "take it out of `exclude` (a test is code: US-27, AC-232); a test that reads prose or records goes in the scope's `readers`"))
    return out


def lint(e: Engine) -> list[Failure]:
    return tests_in_scope(e) + caps(e) + control_bytes(e) + ids(e) + placeholders(e) + links(e) + reader_ids(e) + supersede_links(e) + okf_keys(e) + record_refs(e) + waiver_entries(e) + spoken_entries(e) + see_entries(e) + agent_amendments(e) + amendment_words(e) + liveness(e) + numbers(e) + signals(e) + note_layers(e) + untracked_todos(e) + provenance(e) + existence(e) + tool_owned(e) + op_records(e) + mechanical_closes(e) + coverage(e) + intent(e) + stale(e)


# -- shared reading ----------------------------------------------------------------------


def _text(path: Path) -> str:
    return path.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")


def _deprecated(text: str) -> bool:
    """An OKF record no longer current (`status: deprecated`): a closed task, a superseded decision."""
    m = re.match(r"---\n(.*?)\n---", text, re.DOTALL)
    return bool(m and re.search(r"^status:\s*deprecated\s*$", m.group(1), re.MULTILINE))


def docs(root: Path, paths: tuple[str, ...]) -> Iterator[tuple[str, Path | None]]:
    """Each listed file, and each ``.md`` under a listed directory, as (repo-relative path, path).
    A listed path that does not exist comes back with ``None``."""
    for rel in paths:
        p = root / rel
        if p.is_file():
            yield rel, p
        elif p.is_dir():
            for f in sorted(p.rglob("*.md")):
                if not SKIP_DIRS.intersection(f.relative_to(root).parts):
                    yield f.relative_to(root).as_posix(), f
        else:
            yield rel, None


def frontmatter_end(lines: list[str]) -> int | None:
    """The index of the `---` that closes a frontmatter block opening ``lines``, or None when
    there is none (CE-61): the block opens on line one, closes on a later `---`, holds at least one
    `key:` line and nothing but YAML key lines, list items, indented continuations, comments and
    blank lines. A doc opening with a thematic break (`---`, then prose) has no frontmatter."""
    if not lines or lines[0] != "---":
        return None
    end = next((j for j in range(1, len(lines)) if lines[j] == "---"), None)
    if end is None:
        return None
    block = lines[1:end]
    if not any(FM_KEY_RE.match(ln) for ln in block) or not all(FM_LINE_RE.match(ln) for ln in block):
        return None
    return end


def prose(text: str, history: bool = False) -> Iterator[tuple[int, str]]:
    """(line number, line) outside fenced code and frontmatter, with inline code kept. With
    ``history``, blockquotes and lines carrying a ``*HISTORY —*`` note are skipped too.

    A fence closes only on a run of its own marker (backtick or tilde) at least as long as the one
    that opened it, with nothing after it (CommonMark), so a `~~~` inside a backtick fence is code
    (CE-61); frontmatter is read by ``frontmatter_end``. An unclosed fence runs to the end."""
    lines = text.split("\n")
    end = frontmatter_end(lines)
    i = 0 if end is None else end + 1
    fence: str | None = None  # the opening marker run while inside a fence
    for n in range(i, len(lines)):
        line = lines[n]
        m = FENCE_RE.match(line)
        if fence is None and m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            fence = m.group(1)
            continue
        if fence is not None:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = None
            continue
        if history and (line.lstrip().startswith(">") or HISTORY_MARK in line):
            continue
        yield n + 1, line


class Files:
    """The repo's files by name, read once per lint run, for case-exact lookups."""

    def __init__(self, root: Path):
        self.root = root
        self._by_name: dict[str, list[str]] | None = None

    def case_exact(self, rel: str, base: Path | None = None) -> Path | None:
        """``rel`` under ``base`` (the repo root by default) if every part exists with exactly that
        case. Case-insensitive file systems would otherwise find `Store.py` for `store.py`."""
        here = base or self.root
        for part in Path(rel).parts:
            if part == ".":
                continue
            if part == "..":
                here = here.parent
                continue
            if not here.is_dir() or part not in os.listdir(here):
                return None
            here = here / part
        return here

    def named(self, name: str) -> list[str]:
        """Every repo file whose file name is ``name``, less what git ignores (CE-41: a stale copy
        under `build/` is no answer). Outside a git work tree, a walk that skips `build/` and `dist/`.
        Git still lists a file deleted from the work tree but not staged, and a submodule's gitlink;
        neither is a file here, so neither is listed (as once the deletion is committed: CI's view)."""
        if self._by_name is None:
            self._by_name = {}
            try:
                paths = [r for r in GATE.files(self.root)
                         if not SKIP_DIRS.intersection(r.split("/")) and (self.root / r).is_file()]
            except Refusal:
                paths = []
                for d, dirs, files in os.walk(self.root):
                    dirs[:] = [x for x in dirs if x not in SKIP_DIRS | {"build", "dist"} and not x.endswith(".egg-info")]
                    paths += [(Path(d) / f).relative_to(self.root).as_posix() for f in files]
            for r in paths:
                self._by_name.setdefault(r.rsplit("/", 1)[-1], []).append(r)
        return self._by_name.get(name, [])

    def find(self, rel: str) -> Path | None:
        """A repo path, case-exact; a bare file name resolves to any file of that name."""
        rel = rel.rstrip("/")
        hit = self.case_exact(rel)
        if hit is None and "/" not in rel:
            names = self.named(rel)
            hit = self.root / names[0] if names else None
        return hit

    def case_twin(self, rel: str, base: Path | None = None) -> str | None:
        """The repo-relative path that differs from ``rel`` (under ``base``, else the root) only
        in the case of some part, or None: the same answer on every file system (CE-236)."""
        here, off = base or self.root, False
        for part in Path(rel).parts:
            if part == "..":
                return None
            names = os.listdir(here) if here.is_dir() else []
            twin = part if part in names else next((n for n in sorted(names) if n.casefold() == part.casefold()), None)
            if twin is None:
                return None
            here, off = here / twin, off or twin != part
        return here.relative_to(self.root).as_posix() if off else None

    def differing(self, name: str) -> list[str]:
        """The repo paths a bare file name ``name`` matches when it is not at the repo root, matches
        more than one file, and their texts differ (line endings ignored); else none (CE-144, DEC-114).
        Byte-equal copies, such as the kit's runbooks and contract beside this repo's (AC-71), are
        one text under two paths, so a bare name for them is no ambiguity."""
        name = name.rstrip("/")
        if "/" in name or self.case_exact(name) is not None:
            return []
        paths = self.named(name)
        if len(paths) < 2:
            return []
        texts = set()
        for p in paths:
            try:
                texts.add((self.root / p).read_bytes().replace(b"\r\n", b"\n"))
            except OSError:
                return []  # gone or unreadable since the listing: no text to compare, so no claim
        return sorted(paths) if len(texts) > 1 else []


AMBIGUOUS_REMEDY = "write the path from the repo root, so it names one file (or make the copies byte-equal, if they are meant to be one text)"


def ambiguous_problem(files: Files, name: str) -> str | None:
    """G-D3 on a bare file name matching files that differ (``Files.differing``), or None."""
    paths = files.differing(name)
    return f"`{name}` names {len(paths)} files whose texts are not all one ({', '.join(paths)}), so which one is meant is a guess" if paths else None


def symbol_missing(path: Path, symbol: str) -> str | None:
    """The first dotted part of ``symbol`` the file does not name as a word, or None."""
    text = path.read_bytes().decode("utf-8", errors="replace") if path.is_file() else ""
    return next((p for p in symbol.split(".") if not re.search(rf"\b{re.escape(p)}\b", text)), None)


def code_ref_problem(files: Files, file: str, symbol: str) -> str | None:
    hit = files.find(file)
    if hit is None:
        return f"`{file}` does not exist (case-exact)"
    if symbol:
        missing = symbol_missing(hit, symbol)
        if missing:
            return f"`{file}` has no `{missing}` (from `{file}::{symbol}`)"
    return None


def code_link_problem(files: Files, link: str) -> tuple[str, str] | None:
    """Why a decision's `code:` link names no code, with its remedy, or None (CE-35). A link is
    `file` or `file::symbol`: a path from the repo root, written with `/`, that stays inside the
    repo and names a file (not a directory) existing case-exact, and a symbol whose every dotted
    part is non-empty and named in the file as a word. `decision link` and `decision relink`
    refuse what this names, and G-T3 fails a stored link it names, so a dead link cannot be
    replaced by one that names nothing."""
    file, sep, symbol = link.partition("::")
    if "\\" in file:
        return f"`{file}` is written with `\\`", "write the path with `/`: a `\\` path resolves on Windows only"
    parts = Path(file).parts
    if file.startswith("/") or re.match(r"[A-Za-z]:", file) or ".." in parts:
        return f"`{file}` is not a path inside the repo", "link a path from the repo root, with no `..` and no leading `/` or drive"
    if not parts:
        return f"`{link}` names no file", "link a repo file: `path/to/file.py` or `path/to/file.py::Name`"
    hit = files.case_exact(file)
    if hit is None:
        return f"`{file}` does not exist (case-exact)", "link a file that exists, with its exact case"
    if not hit.is_file():
        return f"`{file}` is a directory, not a file", "link a file in it, or a symbol in that file"
    if sep and not all(symbol.split(".")):
        return f"`{link}` has an empty symbol part", "name the symbol after `::`, dotted as `Class.method`, or drop the `::`"
    missing = symbol_missing(hit, symbol) if symbol else None
    if missing:
        return f"`{file}` has no `{missing}`", "grep for the symbol and link the name that exists"
    return None


def slug(heading: str) -> str:
    """GitHub's anchor for a heading: link text kept, lower case, punctuation dropped, spaces to hyphens."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def anchors(text: str) -> set[str]:
    out: set[str] = set()
    for _, line in prose(text):
        m = HEADING_RE.match(line)
        if m:
            base = slug(m.group(2))
            a, n = base, 0
            while a in out:
                n += 1
                a = f"{base}-{n}"
            out.add(a)
    return out


# -- G-D1 caps ---------------------------------------------------------------------------


def caps(e: Engine) -> list[Failure]:
    """G-D1: every routed component under its caps (`max_lines`, `max_bytes`, `max_width` on its
    `[[routes]]` entry): the routed file, or each `.md` under a routed directory. The remedy for
    a line or byte cap names where text cut to fit goes (a rule to the contract or a runbook, a
    ruling to a decision, owed work to a task), and to delete it only once it has landed (CE-109).

    Not checked: whether cut text did land anywhere (the remedy says to; nothing compares the
    texts), table rows against `max_width` (a table cannot wrap), files other than `.md`
    under a routed directory, and a route with no caps (it has none to break)."""
    out: list[Failure] = []
    for r in e.store.config.routes:
        if not (r.max_lines or r.max_bytes or r.max_width):
            continue
        for rel, path in docs(e.root, (r.path,)):
            if path is None:
                continue  # G-R1 reports a missing routed path
            out += cap_failures(r, rel, _text(path))
    return out


def cap_remedy(component: str) -> str:
    """G-D1's remedy for a line or byte cap (AC-105): where text cut to fit goes, and to delete it
    only once it has landed there. The failure's and the headroom warning's alike (CE-231), one
    text, so the warning cannot drift from the failure."""
    return (f"move text out, never just cut it: a rule to the contract or a runbook, a ruling to a decision, owed work to a task, "
            f"what has gone stale to the archive, the ledger or an evidence doc; delete it here only once it has landed there; "
            f"raise the cap in [[routes]] {component!r} only with a new provenance note")


def cap_failures(r, rel: str, text: str) -> list[Failure]:
    """G-D1 on one doc's text, under route ``r``'s caps: lint's check, and a write's (CE-63)."""
    out: list[Failure] = []
    lines = text.split("\n")
    if text.endswith("\n"):
        lines = lines[:-1]
    remedy = cap_remedy(r.component)
    if r.max_lines and len(lines) > r.max_lines:
        out.append(Failure("G-D1", rel, f"{len(lines)} lines, over the {r.component} cap of {r.max_lines}", remedy))
    size = len(text.encode("utf-8"))
    if r.max_bytes and size > r.max_bytes:
        out.append(Failure("G-D1", rel, f"{size} bytes, over the {r.component} cap of {r.max_bytes}", remedy))
    if r.max_width:
        wide = [(n, len(ln)) for n, ln in enumerate(lines, 1) if len(ln) > r.max_width and not ln.lstrip().startswith("|")]
        if wide:
            n, w = wide[0]
            out.append(Failure("G-D1", rel, f"{len(wide)} lines wider than {r.max_width} characters (the first: line {n}, {w})", "wrap them; tables are exempt"))
    return out


def _headroom_pct(value: int, cap: int) -> str:
    """``value`` as a percentage of ``cap``, rounded down to one decimal, a trailing ``.0`` dropped
    (CE-231): integer tenths, so a value under the cap never reads 100 (9996 of 10000 is 99.9),
    exactly at it reads 100, and over it its floored figure (21 of 20 is 105)."""
    whole, tenth = divmod(value * 1000 // cap, 10)
    return f"{whole}.{tenth}" if tenth else str(whole)


def _at_headroom(value: int, cap: int) -> bool:
    """``value`` is at or over 95% of ``cap`` (integer arithmetic, so 19 of 20 warns and 18 does not)."""
    return bool(cap) and value * 20 >= 19 * cap


def cap_warnings(r, rel: str, text: str) -> list[str]:
    """G-D1 headroom on one doc's text, under route ``r``'s caps: a warning, never a failure.
    Warns at or over 95% of ``max_lines`` or ``max_bytes`` (``max_width`` is per-line, not a
    total, so it has no headroom). A warning is not a ``Failure``: lint stays clean and a write
    is not refused by one (CE-231). Its remedy is ``cap_remedy``'s, as the failure's is."""
    out: list[str] = []
    lines = text.split("\n")
    if text.endswith("\n"):
        lines = lines[:-1]
    remedy = cap_remedy(r.component)
    if r.max_lines and _at_headroom(len(lines), r.max_lines):
        out.append(f"{rel}: {len(lines)} lines, {_headroom_pct(len(lines), r.max_lines)}% of the {r.component} cap of {r.max_lines}. Remedy: {remedy}")
    size = len(text.encode("utf-8"))
    if r.max_bytes and _at_headroom(size, r.max_bytes):
        out.append(f"{rel}: {size} bytes, {_headroom_pct(size, r.max_bytes)}% of the {r.component} cap of {r.max_bytes}. Remedy: {remedy}")
    return out


def headroom(e: Engine) -> list[str]:
    """G-D1 headroom warnings for every routed component: the routed file, or each ``.md``
    under a routed directory. Warnings only — never failures, so this is not part of ``lint()``.
    None while `[guards] off` names G-D1."""
    if "G-D1" in e.store.config.guards.off:
        return []  # `[guards] off` drops G-D1 (AC-43), and its warning with it
    out: list[str] = []
    for r in e.store.config.routes:
        if not (r.max_lines or r.max_bytes):
            continue
        for rel, path in docs(e.root, (r.path,)):
            if path is None:
                continue  # G-R1 reports a missing routed path
            out += cap_warnings(r, rel, _text(path))
    return out


def _listed(rel: str, paths: tuple[str, ...]) -> bool:
    """``rel`` is one of ``paths``, or a ``.md`` under one that is a directory: what ``docs``
    yields for them, for a file not written yet."""
    for p in paths:
        p = p.rstrip("/")
        if rel == p or (rel.endswith(".md") and rel.startswith(p + "/") and not SKIP_DIRS.intersection(rel.split("/"))):
            return True
    return False


def prose_failures(e: Engine, rel: str, text: str) -> list[Failure]:
    """The guards lint runs on one prose doc, run on ``text`` (what a write is about to store at
    ``rel``) instead of the stored file (CE-63): G-D1 under each route that caps it, G-D5 when
    `[guards] numbers` lists it and it is neither FROZEN nor ACTIVE-PLAN, and G-D8 when it is the
    orientation note; less those `[guards] off` names. The same functions lint calls, so a write
    refuses only what lint would fail.

    Not checked: the doc-set failures (a listed path missing, a `numbers` list that checks
    nothing), and every other guard (lint, in the gate)."""
    out: list[Failure] = []
    for r in e.store.config.routes:
        if (r.max_lines or r.max_bytes or r.max_width) and _listed(rel, (r.path,)):
            out += cap_failures(r, rel, text)
    g = e.store.config.guards
    if g.numbers and _listed(rel, g.numbers) and liveness_of(e, rel, text, given(e)[0]) not in ("FROZEN", "ACTIVE-PLAN"):
        out += count_failures(rel, text, g.count_nouns)
    if e.w.handoff and rel == e.w.handoff:
        out += layer_failures(rel, text)
    if bad := control_failure(rel, text.encode("utf-8")):
        out.append(bad)
    off = set(g.off)
    return [f for f in out if f.guard not in off]


# -- G-D15 control bytes -----------------------------------------------------------------


def control_failure(rel: str, data: bytes, hits: list[tuple[int, int, int]] | None = None) -> Failure | None:
    """G-D15's one failure for a file: the first C0 control byte or DEL (TAB, LF and CR are text), the count of
    the rest, and the remedy, so one edit fixes it. None when ``data`` holds none (``hits`` are those it holds)."""
    hits = okf.control_hits(data) if hits is None else hits
    if not hits:
        return None
    line, col, val = hits[0]
    more = f" (and {len(hits) - 1} more)" if len(hits) > 1 else ""
    return Failure("G-D15", rel, f"line {line}, byte {col}: control byte 0x{val:02x}{more}",
                   "delete it or replace it with a space (an editor shows it as ^A or a box); a stamped decision or story body, which no edit changes, is noticed instead")


def _control_files(e: Engine) -> Iterator[tuple[str, Path, object | None]]:
    """(rel, path, kind) for each routed doc and each record file, once: ``docs`` over every route, then every kind's records."""
    st = e.store
    seen: set[str] = set()
    for kind in st.config.kinds.values():
        for path in st._files(kind):
            rel = st._rel(path)
            if rel not in seen:
                seen.add(rel)
                yield rel, path, kind
    for r in st.config.routes:
        for rel, path in docs(e.root, (r.path,)):
            if path is not None and rel not in seen:
                seen.add(rel)
                yield rel, path, None


def _control_scan(e: Engine) -> tuple[list[Failure], list[str]]:
    """(failures, notices). A hit is a notice, not a failure, only in the body of an append-only record whose
    ``body_sha`` matches (no operation can remove a byte there); a hit in its frontmatter, in a record of any
    other mode or in a doc stays red, and so does one in a body whose hash does not match."""
    st = e.store
    failures: list[Failure] = []
    notices: list[str] = []
    for rel, path, kind in _control_files(e):
        try:
            data = path.read_bytes()
        except OSError:
            continue
        hits = okf.control_hits(data)
        if not hits:
            continue
        if kind is not None and kind.mode == "append-only":
            try:
                doc = st.read(path)
                pinned = okf.has_frontmatter(doc) and bool(doc.get("body_sha")) and st.body_problem(kind, doc) is None
            except Exception:
                pinned = False  # the schema check reports an unreadable record
            if pinned:  # the frontmatter parsed (YAML refuses a control byte there), so every hit is in the body
                for line, col, val in hits:
                    notices.append(f"- G-D15 notice: {rel}: line {line}, byte {col}: control byte 0x{val:02x} in a stamped body, which no edit changes "
                                   f"(lint does not fail it; every record write refuses a new one, CE-247)")
                hits = []
        if bad := control_failure(rel, data, hits):
            failures.append(bad)
    return failures, notices


def control_bytes(e: Engine) -> list[Failure]:
    """G-D15 (CE-247): no C0 control byte or DEL (0x00-0x08, 0x0B, 0x0C, 0x0E-0x1F, 0x7F; TAB, LF and CR are text)
    in a routed doc (``docs`` over each `[[routes]]` path: the file, or each `.md` under a directory) or a record
    file of a configured kind, read as bytes. One failure per file, naming the first byte's line and its place in
    the line, with the count of the rest. Where no operation can remove a byte, a stamped append-only (decision or
    story) body whose `body_sha` matches, it is a notice instead (``control_notices``: printed by every plain
    `lint` and by orient), because `record waive` takes only G-D3 and a byte cannot be quoted as a waiver's text;
    every record write refuses a new one, so the set never grows. A task, question, baton or pause body, a
    frontmatter and a doc stay red: a hand edit or an operation fixes them.

    Not checked: files outside `[[routes]]` and the record directories (a `.md` outside any route and a `.py`
    docstring, where the first sighting was, need a route to be read; add one, or a board item for a wider scan),
    non-`.md` files under a routed directory, a route marked optional and absent, C1 controls (U+0080 to U+009F),
    a stamped amendment's bytes beyond the stamp (only the body above `## Amendments` is hash-pinned), and
    `.scratch/`."""
    return _control_scan(e)[0]


def control_notices(e: Engine) -> list[str]:
    """Lint's and orient's lines for the control bytes G-D15 notices without failing (see ``control_bytes``): each names
    its record, line, byte and hex. Empty when none, or when G-D15 is in `[guards] off`. At most 20 lines."""
    if "G-D15" in e.store.config.guards.off:
        return []
    notices = _control_scan(e)[1]
    return notices[:20] + ([f"- G-D15 notice: and {len(notices) - 20} more"] if len(notices) > 20 else [])


# -- G-D2 ids ----------------------------------------------------------------------------


def ids(e: Engine) -> list[Failure]:
    """G-D2 on the stored files: no two files of a series carry the same id (by file name or by `id:`),
    the op log never shows an id created twice (a reuse), and every alias (a record's earlier id,
    `aliases:`) resolves to one record: it is one word, not the record's own id, not in the form of
    a configured series, and carried by no other record (``Store.alias_problems``, which every
    write applies too). And the `[working] task` kind's prefix is neither a standard prefix of
    another role (`config.py::STANDARD_PREFIXES`) nor a reserved one (`config.py::RESERVED_PREFIXES`),
    so a task id never reads as another kind's (FRAMEWORK P3, DEC-231).

    Not checked: an id reused before the op log began, or after a record was deleted outside the
    engine with no op logged (allocation already scans closed records and never reuses, AC-4);
    whether an alias was ever really the record's id (it is provenance, set when the record is);
    other kinds' prefixes (a repo's kinds need not carry the kit's names); and prefix length (a
    config from the old kit has one-letter prefixes, DEC-230)."""
    out: list[Failure] = []
    st = e.store
    tk = st.config.kinds.get(st.config.working.task) if st.config.working.task else None
    if tk is not None:
        role = next((r for r, p in STANDARD_PREFIXES.items() if p == tk.prefix), None)
        why = (f"is reserved for {RESERVED_PREFIXES[tk.prefix]}, a kind not built yet" if tk.prefix in RESERVED_PREFIXES
               else f"is the standard prefix of {role} ids, so task ids would read as {role} ids" if role else "")
        if why:
            out.append(Failure("G-D2", CONFIG_NAME, f"[kinds.{tk.name}] prefix {tk.prefix} {why} (FRAMEWORK P3)",
                               "give the board's tasks their own prefix, 2 to 5 capitals naming the board: rename each task to it by hand, keeping its number, with its old id in `aliases` (FRAMEWORK §11.4)"))
    amap = st.alias_map()
    for kind in st.config.kinds.values():
        seen: dict[str, list[str]] = {}
        for path in st._files(kind):
            names = {st._id_of(kind, path)}
            try:
                head = st.read(path)
                fid = head.get("id")
            except Exception:
                head, fid = None, None  # the schema check reports an unreadable record
            if head is not None and head.get(ALIASES) and names != {None}:
                rid = st._id_of(kind, path)
                for msg, remedy in st.alias_problems(rid, head.get(ALIASES), amap):
                    out.append(Failure("G-D2", st._rel(path), msg, remedy))
            if fid and kind.id_re.match(str(fid)):
                names.add(str(fid))
            for rid in names - {None}:
                seen.setdefault(rid, []).append(st._rel(path))
        for rid, paths in sorted(seen.items()):
            if len(paths) > 1:
                out.append(Failure("G-D2", paths[0], f"id {rid} is carried by {len(paths)} files ({', '.join(paths)})", "give the newer record the next free id by hand (ids are never reused), then fix what cites it"))
    created: dict[str, str] = {}
    for n, op in _ops(e):
        if isinstance(op, dict) and op.get("op") in ("new", "import", "criterion.new") and op.get("id"):  # a criterion row too (CE-42)
            rid = str(op["id"])
            if rid in created:
                out.append(Failure("G-D2", e.store.config.oplog, f"{rid} was created twice (sessions {created[rid]} and {op.get('session')}, op log line {n}): an id was reused", "renumber the newer record by hand to the next free id; ids are never reused"))
            created[rid] = str(op.get("session"))
    return out


PLACEHOLDER_RE = re.compile(r"(?<![\w-])[A-Z]+-<[^<>\n]*\bnew\b[^<>\n]*>", re.IGNORECASE)  # `DEC-<NEW>`, `CE-<new id>`


def placeholders(e: Engine) -> list[Failure]:
    """G-D2 on ids not yet allocated (CE-119): no current record of any kind, and no doc
    `[guards] links` lists, holds a literal id placeholder such as `DEC-<NEW>` (a draft written
    before its id was handed out). Inline and fenced code are mentions, not uses, and pass; so does
    a record's first body line when it repeats its `title` (the line `task new` writes).

    Not checked: frontmatter (a title may name the placeholder it is about), records no longer
    current (`status: deprecated`: history), other placeholder forms (`DEC-n`, `<id>`: templates
    use them), and whether an id that replaced a placeholder is the right one (a guessed id passes:
    `id reserve` is how a draft gets the id it will cite, store.py::Store.reserve)."""
    st = e.store
    seen: set[Path] = set()
    out: list[Failure] = []

    def scan(rel: str, path: Path) -> None:
        if path in seen:
            return
        seen.add(path)
        text = _text(path)
        if _deprecated(text):
            return
        title = re.search(r"^title:\s*(.*?)\s*$", text.split("\n---", 1)[0], re.MULTILINE) if text.startswith("---") else None
        echo = title.group(1).strip("'\"") if title else None
        for n, line in prose(text):
            if echo and line.strip() == echo:
                continue
            for m in PLACEHOLDER_RE.finditer(SPAN_RE.sub("", line)):
                out.append(Failure("G-D2", rel, f"line {n}: `{m.group()}` is an id placeholder, not an id",
                                   "write the record first and cite the id it was given (`record new` / `task new` print it), or reserve it first (`id reserve <kind>`) and write the record with `--id`, or drop the citation; never guess the next number"))

    for kind in st.config.kinds.values():
        for path in st._files(kind):
            scan(st._rel(path), path)
    listed = [*docs(e.root, st.config.guards.links)]
    if e.w.handoff and (e.root / e.w.handoff).is_file():
        listed.append((e.w.handoff, e.root / e.w.handoff))
    for rel, path in listed:
        if path is not None:
            scan(rel, path)
    return out


def _ops(e: Engine) -> list[tuple[int, object]]:
    path = e.root / e.store.config.oplog
    if not path.is_file():
        return []
    out: list[tuple[int, object]] = []
    for n, line in enumerate(_text(path).split("\n"), 1):
        if line.strip():
            try:
                out.append((n, json.loads(line)))
            except ValueError:
                out.append((n, None))
    return out


# -- G-D3 links and `file::symbol` -------------------------------------------------------


def without_log(lines: Iterable[tuple[int, str]]) -> Iterator[tuple[int, str]]:
    """``prose``'s (number, line) pairs less a `## Log` section: a board item's Log is never edited (CE-307)."""
    log = False
    for n, line in lines:
        if line.startswith("## "):
            log = bool(LOG_HEAD_RE.match(line))
        if not log:
            yield n, line


def code_refs(files: Files, lines: Iterable[tuple[int, str]], new_mark: bool = False) -> Iterator[tuple[int, str, bool]]:
    """(line, problem, dead) for each backticked `file::symbol` of ``lines`` that fails
    (``code_ref_verdict``). ``new_mark``: a span followed by ` (new)` is one still to be created,
    and is not checked (a board item's, CE-307)."""
    for n, line in lines:
        for s in SPAN_RE.finditer(line):
            m = CODE_REF_RE.match(s.group(1).strip())
            if m and not (new_mark and NEW_MARK_RE.match(line, s.end())) and (v := code_ref_verdict(files, m["file"], m["symbol"])):
                yield n, v[0], v[1]


def board_code_refs(e: Engine, rel: str, body: str) -> list[str]:
    """The write-time twin of ``links``' `file::symbol` half for a board item at ``rel`` whose body
    will be ``body`` (CE-307), numbered as ``_body_refs`` numbers it; empty when `[guards] links`
    does not list that file."""
    if not _listed(rel, e.store.config.guards.links):
        return []
    lines = ((n - 3, line) for n, line in prose(CITE_STUB + body.replace("\r\n", "\n")))
    return [f"line {n}: {p}" for n, p, _ in code_refs(Files(e.root), without_log(lines), new_mark=True)]


def links(e: Engine) -> list[Failure]:
    """G-D3: in each doc `[guards] links` lists, every relative markdown link (and its `#anchor`)
    and every backticked `file::symbol` resolves, case-exact. A bare file name in a
    `file::symbol` resolves to any file of that name in the repo that git does not ignore (never a
    stale `build/` copy, CE-41); a symbol resolves when each of
    its dotted parts is a word in the file. A bare name not at the repo root that matches files
    whose texts differ is red (``Files.differing``, CE-144): which one is meant is a guess; byte-equal
    copies (the kit's runbooks beside this repo's, AC-71) pass. Then, in the docs `[guards] paths`
    lists, every backticked file name or repo path (``path_pointers``, CE-142), by the same rules.

    Not checked: URLs (anything with a scheme), fenced code, an anchor into a file that is not
    markdown, which definition a symbol word is (a grep, not an import), and records no longer
    current (`status: deprecated`: a closed task or a superseded decision is history). In a board
    item the `## Log` is not read, and a `file::symbol` marked ` (new)` is not checked (CE-307)."""
    out: list[Failure] = []
    files = Files(e.root)
    board = {e.store._rel(p) for k in e.w.board for p in e.store._files(e.store.config.kind(k))}
    texts: dict[Path, set[str]] = {}

    def anchors_of(p: Path) -> set[str]:
        if p not in texts:
            texts[p] = anchors(_text(p))
        return texts[p]

    for rel, path in docs(e.root, e.store.config.guards.links):
        if path is None:
            out.append(Failure("G-D3", CONFIG_NAME, f"[guards] links names {rel}, which does not exist", "fix the path, or drop it from [guards] links"))
            continue
        text = _text(path)
        if _deprecated(text):
            continue
        bad: list[str] = []
        unsure: list[str] = []
        lines = list(without_log(prose(text)) if rel in board else prose(text))
        for n, line in lines:
            for _, problem, dead in code_refs(files, [(n, line)], new_mark=rel in board):
                (bad if dead else unsure).append(f"line {n}: {problem}")
            bare = SPAN_RE.sub("", line)
            targets = [m.group(1) for m in LINK_RE.finditer(bare)]
            rd = REF_DEF_RE.match(bare)
            if rd:
                targets.append(rd.group(1))
            for t in targets:
                if SCHEME_RE.match(t):
                    continue
                target, _, frag = t.partition("#")
                hit = files.case_exact(target, path.parent) if target else path
                if hit is None or not hit.exists():
                    bad.append(f"line {n}: link `{t}` points at nothing (case-exact)")
                elif frag and hit.is_file() and hit.suffix == ".md" and frag not in anchors_of(hit):
                    bad.append(f"line {n}: link `{t}` names no heading of {hit.name}")
        out += [Failure("G-D3", rel, b, "point it at the path, heading or symbol that exists (grep it first), or drop it") for b in bad]
        out += [Failure("G-D3", rel, u, AMBIGUOUS_REMEDY) for u in unsure]
    return out + path_pointers(e, files)


POINTER_REMEDY = ("point it at the path that exists (grep it first); if the span is an example or another repo's path, "
                  "write it without backticks, or drop the doc from [guards] paths")


def code_ref_verdict(files: Files, file: str, symbol: str) -> tuple[str, bool] | None:
    """G-D3 on one backticked `file::symbol` (``links`` and ``plan_problems`` share it, CE-225):
    (problem, True) when it names nothing (``code_ref_problem``), (problem, False) when a bare
    file name matches files whose texts differ (``ambiguous_problem``), else None."""
    if p := code_ref_problem(files, file, symbol):
        return p, True
    if p := ambiguous_problem(files, file):
        return p, False
    return None


def is_pointer(span: str) -> bool:
    """A stripped backticked span G-D3 reads as a path pointer (CE-142): ``PATH_SPAN_RE``'s shape,
    not a `file::symbol`, not starting with `.` or `/`."""
    return bool(PATH_SPAN_RE.match(span)) and not CODE_REF_RE.match(span) and not span.startswith((".", "/"))


def path_exists(files: Files, span: str, here: Path | None) -> bool:
    """A path pointer names a file or directory of the repo, case-exact, from the repo root (a bare
    name: any file of that name git does not ignore) or from ``here`` (``path_verdict``'s test)."""
    return files.find(span) is not None or files.case_exact(span.rstrip("/"), here) is not None


def path_verdict(files: Files, span: str, here: Path | None) -> tuple[str, bool] | None:
    """G-D3 on one path pointer (``path_pointers`` and ``plan_problems`` share it, CE-225): it
    resolves case-exact from the repo root (a bare name: any file of that name git does not
    ignore) or from ``here``, the citing doc's directory (None: the root only). (problem, True)
    when it names nothing; (problem, False) when a bare name matches files whose texts differ and
    ``here`` holds no file of that name; else None."""
    if not path_exists(files, span, here):
        return f"`{span}` names no file or directory of this repo (case-exact)", True
    if not _is_file(files.case_exact(span, here)) and (p := ambiguous_problem(files, span)):
        return p, False
    return None


def path_pointers(e: Engine, files: Files) -> list[Failure]:
    """G-D3 on prose pointers (CE-142, DEC-113): in each doc `[guards] paths` lists, every backticked span
    shaped like a file name or a repo path (G-T3's shape, `PATH_SPAN_RE`: a name with a text file's
    extension, or a path with a `/`) resolves case-exact, from the repo root or from the doc's own
    directory; a bare file name resolves to any file of that name that git does not ignore, and is
    red when those files differ (``Files.differing``, CE-144) unless the doc's own directory holds
    a file of that name, which is then the one meant. Listing
    a doc says every such span in it is a pointer into this repo, so the list holds docs that cite
    no example paths, other repos' files or files not written yet: syntax cannot tell a pointer
    from an example (`docs/invariants.md`, the kit's default, is an example in a runbook).

    Not checked: docs not listed (a spec or runbook that cites example paths), spans with spaces,
    globs or placeholders, or starting with `.` or `/`, `file::symbol` spans (G-D3 checks those in
    the `links` docs), history notes (blockquotes, `*HISTORY —*` lines), fenced code, and records
    no longer current (`status: deprecated`)."""
    out: list[Failure] = []
    for rel, path in docs(e.root, e.store.config.guards.paths):
        if path is None:
            out.append(Failure("G-D3", CONFIG_NAME, f"[guards] paths names {rel}, which does not exist", "fix the path, or drop it from [guards] paths"))
            continue
        text = _text(path)
        if _deprecated(text):
            continue
        for n, line in prose(text, history=True):
            for span in SPAN_RE.findall(line):
                span = span.strip()
                if is_pointer(span) and (v := path_verdict(files, span, path.parent)):
                    out.append(Failure("G-D3", rel, f"line {n}: {v[0]}", POINTER_REMEDY if v[1] else AMBIGUOUS_REMEDY))
    return out


# -- the plan-citation check (CE-225, DEC-341): G-D3's resolution on a plan, before its build --


NEW_MARK_RE = re.compile(r"[ \t]?\(new\)")  # `` `path` (new) ``: a path or `file::symbol` the plan creates
PLAN_REMEDY = ("send the plan back to its planner: cite only what exists (grep it first), put ` (new)` after the span of each "
               "path or `file::symbol` the plan creates, and write an example or another repo's path without backticks")
PLAN_EMPTY_REMEDY = "a plan names each file it changes: backtick each path (`path/to/file.py`) and symbol (`path/to/file.py::Name`) it cites"


def _covered(declared: str, path: str) -> bool:
    """Whether a path a plan marked `(new)` covers ``path``: the same path, a path under it, or
    one of the two the bare file name of the other (CE-225)."""
    d, p = declared.rstrip("/"), path.rstrip("/")
    return p == d or p.startswith(d + "/") or d.endswith("/" + p) or p.endswith("/" + d)


def plan_problems(files: Files, text: str, here: Path | None = None) -> tuple[int, int, list[str]]:
    """The plan-citation check (CE-225, FRAMEWORK §6.6's build ladder): every backticked
    `file::symbol` and path pointer a plan cites outside fenced code and frontmatter, read by
    G-D3's rules (``code_ref_verdict``, ``is_pointer``, ``path_verdict``; ``here`` is the plan's
    directory when it lies in the repo). A span followed by ``(new)`` (``NEW_MARK_RE``) is one the
    plan creates: it is not checked, and nor is any citation of that path, of a path under it, of
    its bare name, or of that `file::symbol` or a dotted name under it, wherever in the plan. A
    path so marked that exists (``path_exists``; a bare name: any repo file of that name) is not
    new: its mark exempts nothing, and is itself a problem (`marked (new) but exists`), since a
    plan that adds to a file marks each new `file::symbol`, and one that believes an existing
    file is new may have the builder overwrite it (CE-225 verify-1, DEC-341's amendment).
    Likewise a path differing only in case from an existing one is not new on any platform, and a
    new path does not exempt a `file::symbol` cited by a bare name the repo has (CE-236).
    Returns (citations checked, citations exempt as new, ``line <n>: <problem>`` for each that
    names nothing, names files whose texts differ, or is a path marked new that exists, in order).

    Not checked: spans that are no citation by G-D3's shapes (globs, placeholders, spaces, URLs,
    a leading `.` or `/`), anything outside backticks, a `file::symbol` marked new that already
    exists, and which definition a symbol word is (a grep, as G-D3's)."""
    def twin(path: str) -> str | None:
        if path_exists(files, path, here):
            return None
        return files.case_twin(path) or (files.case_twin(path, here) if here else None)

    lines = list(prose(text))
    paths: set[str] = set()
    refs: set[tuple[str, str]] = set()
    for _, line in lines:
        for m in SPAN_RE.finditer(line):
            if NEW_MARK_RE.match(line, m.end()):
                span = m.group(1).strip()
                if r := CODE_REF_RE.match(span):
                    if not twin(r["file"]):
                        refs.add((r["file"], r["symbol"]))
                elif is_pointer(span) and not path_exists(files, span, here) and not twin(span):
                    paths.add(span)
    cited, new, problems = 0, 0, []
    for n, line in lines:
        for m in SPAN_RE.finditer(line):
            span = m.group(1).strip()
            if r := CODE_REF_RE.match(span):
                old = "/" not in r["file"] and files.find(r["file"]) is not None  # a new path never stands for a bare name the repo has
                if not old and any(_covered(d, r["file"]) for d in paths) or any(
                        _covered(f, r["file"]) and (r["symbol"] == s or r["symbol"].startswith(s + ".")) for f, s in refs):
                    new += 1
                    continue
                v = code_ref_verdict(files, r["file"], r["symbol"])
            elif is_pointer(span):
                if any(_covered(d, span) for d in paths):
                    new += 1
                    continue
                v = path_verdict(files, span, here)
                if not v and NEW_MARK_RE.match(line, m.end()):
                    v = (f"`{span}` is marked (new) but exists: mark the new symbols (or files) in it instead", True)
                elif v and NEW_MARK_RE.match(line, m.end()) and (existing := twin(span)):
                    v = (f"`{span}` is marked (new) but differs only in case from `{existing}`", True)
            else:
                continue
            cited += 1
            if v:
                problems.append(f"line {n}: {v[0]}")
    return cited, new, problems


def plan_check(root: Path, path: str) -> tuple[int, str]:
    """`plan check` (CE-225): ``plan_problems`` on the plan file at ``path`` (from ``root``, or
    absolute), as (exit code, text): 0 when every citation resolves; 1 when any does not, or when
    the plan cites nothing and marks nothing new (a check that read nothing must not pass).
    Refused when ``path`` names no file."""
    raw = str(path).strip().replace("\\", "/")
    q = Path(raw)
    p = q if q.is_absolute() else root / q
    if not raw or not p.is_file():
        raise Refusal(f"there is no plan file at {path}", "give the plan's path from the repo root, or an absolute one")
    try:
        rel = p.resolve().relative_to(Path(root).resolve()).as_posix()
        here = p.parent
    except ValueError:
        rel, here = p.as_posix(), None
    cited, new, problems = plan_problems(Files(Path(root)), _text(p), here)
    if problems:
        return 1, "\n".join([f"plan check: {rel}: {len(problems)} of {cited} cited fail", *problems, f"remedy: {PLAN_REMEDY}"])
    if not cited and not new:
        return 1, f"plan check: {rel}: cites no path or file::symbol in backticks outside fenced code, so nothing was checked\nremedy: {PLAN_EMPTY_REMEDY}"
    return 0, f"plan check: {rel}: {cited} cited, all resolve; {new} marked (new), not checked"


# -- G-D13 record ids in reader-facing docs ----------------------------------------------


READER_REMEDY = ("give the reader the words in this doc, or point them where it lives: the board for what is built and what is next "
                 "(`context-engine task list`), the records site for decisions and stories (`context-engine site build`); "
                 "a reader-facing doc cites no record id")
LINK_DEST_RE = re.compile(r"\]\(\s*<?[^)\s>]*>?(?:\s+\"[^\"]*\")?\s*\)")  # a link's `(destination "title")`; the visible `[text]` stays
URL_RE = re.compile(r"<?[A-Za-z][A-Za-z0-9+.-]*://[^\s<>]*>?")  # a bare URL or an autolink


def record_series(e: Engine) -> re.Pattern[str] | None:
    """G-D13's record ids (CE-233): an id of any series the repo keeps, standing alone: each kind's
    prefix, the prefixes leading the criteria rows (`[working] criteria`), the register's entry
    prefixes (`[working] register`), and `GOAL` and `G` while `[guards] charter` is set (a goal id;
    a guard id such as `G-D1` has a letter after the dash, so it is none). None with no series."""
    st = e.store
    prefixes = {k.prefix for k in st.config.kinds.values()} | st._criterion_prefixes()
    if e.w.register and (p := e.root / e.w.register).is_file():
        prefixes |= {x.id.rsplit("-", 1)[0] for x in R.entries(_text(p))}
    if st.config.guards.charter:
        prefixes |= {"GOAL", "G"}
    if not prefixes:
        return None
    alts = "|".join(re.escape(p) for p in sorted(prefixes, key=lambda p: (-len(p), p)))
    return re.compile(rf"(?<![\w-])(?:{alts})-[0-9]+(?![\w-])")


def reader_failures(rel: str, text: str, series: re.Pattern[str]) -> list[Failure]:
    """G-D13 on one doc's text: each record id of ``series`` its reader sees, once per line. Read:
    prose outside fenced code and frontmatter, inline code included. Not read: link destinations,
    reference definitions and URLs (a reader does not see them)."""
    out: list[Failure] = []
    for n, line in prose(text):
        if REF_DEF_RE.match(line):
            continue
        seen = URL_RE.sub(" ", LINK_DEST_RE.sub("]", line))
        for rid in dict.fromkeys(series.findall(seen)):
            out.append(Failure("G-D13", rel, f"line {n}: cites the record id {rid}", READER_REMEDY))
    return out


def reader_ids(e: Engine) -> list[Failure]:
    """G-D13 (CE-233, DEC-338): a reader-facing doc (`[guards] reader_docs`: the README, the page a
    code host shows a stranger) cites no record id, so it orients the reader in its own words and
    leaves what is built and what is next to the board. Red too: a listed path that is missing.
    Off while the list is empty.

    Not checked: progress or status prose that cites no id (a judgement, left to review), ids of
    series the repo does not keep, fenced code, link destinations and URLs, and text a write is
    about to store (the engine writes no reader-facing doc)."""
    g = e.store.config.guards
    if not g.reader_docs:
        return []
    series = record_series(e)
    out: list[Failure] = []
    for rel, path in docs(e.root, g.reader_docs):
        if path is None:
            out.append(Failure("G-D13", CONFIG_NAME, f"[guards] reader_docs names {rel}, which does not exist", "fix the path, or drop it from [guards] reader_docs"))
            continue
        if series is not None:
            out += reader_failures(rel, _text(path), series)
    return out


def _is_file(p: Path | None) -> bool:
    return p is not None and p.is_file()


# -- G-D14 the keys OKF v0.3 defines ----------------------------------------------------------


def _okf_scan(e: Engine) -> list[Failure]:
    """G-D14's failures."""
    st = e.store
    out: list[Failure] = []
    for kind in st.config.kinds.values():
        for key, typ in kind.types.items():
            shape = okf.DEFINED_KEYS.get(key)
            if shape is None or typ in okf.CONFIG_FITS[shape]:
                continue
            fits = " or ".join(f"`{t}`" for t in okf.CONFIG_FITS[shape]) or "no config type (a mapping)"
            out.append(Failure("G-D14", CONFIG_NAME, f"[kinds.{kind.name}] types `{key}` as `{typ}`, but OKF v0.3 defines `{key}` as a {shape}",
                               f"type it as {fits}, or rename the field if it is not OKF's `{key}` (FRAMEWORK §9.3.1)"))
        for path in st._files(kind):
            try:
                doc = st.read(path)
            except Exception:
                continue  # the schema check reports an unreadable record
            rid = st._id_of(kind, path) or path.name
            for key, shape in okf.DEFINED_KEYS.items():
                value = doc.get(key)
                problem = okf.shape_problem(key, value)
                if problem:
                    out.append(Failure("G-D14", st._rel(path), f"{rid}: {problem}", f"write `{key}` as OKF v0.3 defines it (a {shape}; FRAMEWORK §9.3.1)"))
    for d in sorted(st.bundle_dirs()):
        idx = st.root / d / "index.md"
        if not idx.is_file():
            continue  # OKF §11.2: a reader never rejects a bundle for lacking one
        try:
            doc = st.read(idx)
        except Exception:
            continue  # G-D11 reports it
        if okf.has_frontmatter(doc) and "okf_version" in doc.data and doc.data["okf_version"] != okf.SPEC_VERSION:
            got = doc.data["okf_version"]
            hint = f"quote it: `okf_version: \"{okf.SPEC_VERSION}\"` (an unquoted number is a float)" if not isinstance(got, str) else f"set `okf_version: \"{okf.SPEC_VERSION}\"`, the version this engine pins"
            out.append(Failure("G-D14", st._rel(idx), f"`okf_version` is {got!r}, but the engine pins OKF v{okf.SPEC_VERSION}", hint))
    return out


def okf_keys(e: Engine) -> list[Failure]:
    """G-D14 (CE-269, DEC-372): a key OKF v0.3 defines (`okf.DEFINED_KEYS`) holds the shape the spec
    gives it: each ``[kinds.<k>] types`` entry for such a key names a config type that can hold that
    shape, and each record's value for it has that shape (an absent, null, "" or [] value is fine; a
    scalar or bare mapping where a list is defined is taken). A list-valued `superseded_by`, or a config
    type `list` for it, is red since framework 0.7 (CE-271); `record migrate superseded_by` rewrites it.

    A bundle directory's `index.md` that declares `okf_version` other than the pinned string is red (a missing
    one is not: OKF §11.2).

    Not checked: the other keys of an `index.md` (G-D11), the charter and other
    non-record docs, a path's target, and `stale_after`'s value (G-D4)."""
    return _okf_scan(e)


MIRROR = {"supersedes": "superseded_by", "superseded_by": "supersedes"}


def supersede_links(e: Engine) -> list[Failure]:
    """G-D3 on the `supersedes` and `superseded_by` links of every record kind's records, stories
    and decisions alike (CE-57, INV-52): no record names itself; each id a link names resolves to a
    record of the same kind (directly or by an alias) and names this record back in the mirrored
    key; and the chain has no cycle. `record retire` and `decision supersede` write both sides, so
    a failure here is a hand edit, named with the record and the side that is missing.

    Not checked: a link naming no record of the story kind (G-I2 reports it, with its own remedy),
    whether the record that is superseded is also retired or `SUPERSEDED` (G-I2 for stories, the
    decision's own status), and links between kinds (no operation writes one)."""
    st = e.store
    amap = st.alias_map()
    stories = e.store.config.guards.stories
    out: list[Failure] = []
    for kind in st.config.kinds.values():
        heads: dict[str, tuple[str, object]] = {}
        for path in st._files(kind):
            rid = st._id_of(kind, path)
            if not rid:
                continue
            try:
                heads[rid] = (st._rel(path), st.read(path))
            except Exception:
                continue  # the schema check reports an unreadable record
        if not any(doc.get(k) for _, doc in heads.values() for k in MIRROR):
            continue

        def resolve(ref: str) -> str | None:
            if ref in heads:
                return ref
            hits = [h for h in amap.get(ref, []) if h in heads]
            return hits[0] if len(hits) == 1 else None

        remedy = ("restore the links from git (`git log -p` on both files); story links are written only by `record retire`"
                  if kind.name == stories else
                  "restore the links from git (`git log -p` on both files); `decision supersede <old> <new>` writes both sides at once")
        path_remedy = ("this profile writes the replacement's file name, in the same directory (FRAMEWORK §9.3.1); restore the link from git "
                       "(`git log -p` on the file), or `decision supersede <old> <new>` / `record retire` writes it")
        later: dict[str, set[str]] = {}  # each record and the records that supersede it
        for rid, (rel, doc) in sorted(heads.items()):
            for key, back in MIRROR.items():
                if key == "superseded_by" and isinstance(doc.get(key), str) and doc.get(key):
                    why = _path_problem(st, rel, str(doc.get(key)))
                    if why:
                        out.append(Failure("G-D3", rel, f"{rid} `superseded_by` {why}", path_remedy))
                        continue
                for ref in (D.superseded_ids if key == "superseded_by" else D.as_list)(doc.get(key)):
                    target = resolve(ref)
                    if target == rid:
                        out.append(Failure("G-D3", rel, f"{rid} `{key}` names {ref}, itself", remedy))
                    elif target is None:
                        if kind.name != stories:
                            out.append(Failure("G-D3", rel, f"{rid} `{key}` names {ref}, which is no {kind.name} record", remedy))
                    else:
                        if rid not in {resolve(r) for r in (D.superseded_ids if back == "superseded_by" else D.as_list)(heads[target][1].get(back))}:
                            out.append(Failure("G-D3", rel, f"{rid} `{key}` names {target}, but {target} does not name {rid} in `{back}`: the missing side is {target}'s `{back}`", remedy))
                        old, new = (target, rid) if key == "supersedes" else (rid, target)
                        later.setdefault(old, set()).add(new)
        for cycle in _cycles(later):
            rel = heads[cycle[0]][0]
            out.append(Failure("G-D3", rel, f"supersedes links form a cycle: {' -> '.join([*cycle, cycle[0]])} (each is superseded by the next)", remedy))
    return out


def _path_problem(st, rel: str, value: str) -> str | None:
    """What is wrong with a `superseded_by` path (OKF v0.3 §6; this profile: the replacement's bare file
    name, in the record's own directory), or None: not a bare file name; no such file beside the record;
    or a file whose own `id` is not the id its name leads with (the link would name one record and reach
    another)."""
    if "/" in value or "\\" in value or ".." in value or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", value):
        return f"`{value}` is not a bare file name (a `/`, `..` or a scheme in it)"
    target = st.root / rel
    target = target.parent / value
    if not target.is_file():
        return f"`{value}` names no file beside {rel}"
    named = D.superseded_ids(value)[0]
    own = head_id(target)
    if own != named:
        return f"`{value}` names {named}, whose own id is {own}"
    return None


def _cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    """Each cycle of ``graph`` once, as its nodes from the smallest, by depth-first search."""
    found: dict[frozenset[str], list[str]] = {}
    done: set[str] = set()

    def walk(node: str, path: list[str]) -> None:
        if node in path:
            cyc = path[path.index(node):]
            if len(cyc) > 1:
                i = cyc.index(min(cyc, key=key_order_id))
                found.setdefault(frozenset(cyc), cyc[i:] + cyc[:i])
            return
        if node in done:
            return
        for nxt in sorted(graph.get(node, ())):
            walk(nxt, [*path, node])
        done.add(node)

    for start in sorted(graph):
        walk(start, [])
    return list(found.values())


def key_order_id(rid: str) -> tuple[str, int]:
    """An id's sort key: its series, then its number (`DEC-9` before `DEC-10`)."""
    prefix, _, num = rid.rpartition("-")
    return (prefix, int(num) if num.isdigit() else 0)


SECTION_REF_RE = re.compile(r"(?<![\w-])(?P<id>[A-Z]+-[0-9]+)\s*§\s*(?=.)")  # `DEC-5 § The method to try`, up to the section
QUOTED_HEAD_RE = re.compile(r"""^(?:"([^"\n]+)"|'([^'\n]+)'|“([^”\n]+)”|‘([^’\n]+)’)""")
LOG_HEAD_RE = re.compile(r"^##\s+Log\s*$")
# a numbered section that is not a `#` heading (CE-238): a paragraph led at column 0 by a bold span that opens
# with a number, a `§` before it allowed (`**5. Title.** body`, `**§5 Title.** body`; the span may wrap), or a
# top-level ordered item (`5. Title`). The `§` is outside `head`, so the head starts at the number.
BOLD_SECTION_RE = re.compile(r"^\*\*(?:§[ \t]*)?(?P<head>\d+(?:\.\d+)*\.?[ \t]+\S(?:(?!\*\*).)*)")
ORDERED_SECTION_RE = re.compile(r"^(?P<num>\d+)\.[ \t]+\S")
LIST_LINE_RE = re.compile(r"^(?:\d+\.[ \t]|[-*+][ \t]|[ \t]+\S)")  # a list item or an indented continuation


def _plain(heading: str) -> str:
    return re.sub(r"[*_`]", "", heading).strip().lower()


def _headings(text: str) -> list[str]:
    """The sections a `<id> § <n>` may cite in ``text`` (CE-238), outside fenced code and frontmatter: each `#`
    heading; each paragraph led at column 0 by a bold span opening with a number, or with `§` and a number
    (`**5. Title.** ...`, `**§5 Title.** ...`; its text is the span on that line, after the `§`), where the line
    opens a block (the line above is blank, a heading, or was not prose: frontmatter, a fence); and each
    top-level ordered item (`5. Title`), where it opens a block, is a
    list's first item (`1.`, which may interrupt a paragraph, as in CommonMark) or follows another item or an
    indented line. Not a section: anything indented (a nested item), a number or bold span inside a prose
    line, a bold lead or a numbered line that continues a paragraph, `**5.** Title` (only the number bold)."""
    heads: list[str] = []
    last_n, last = 0, ""
    for n, line in prose(text):
        opens = last_n != n - 1 or not last.strip() or bool(HEADING_RE.match(last))
        if m := HEADING_RE.match(line):
            heads.append(_plain(m.group(2)))
        elif (b := BOLD_SECTION_RE.match(line)) and opens:
            heads.append(_plain(b["head"]))
        elif (o := ORDERED_SECTION_RE.match(line)) and (opens or o["num"] == "1" or LIST_LINE_RE.match(last)):
            heads.append(_plain(line))
        last_n, last = n, line
    return heads


def _cites_heading(rest: str, heads: list[str]) -> bool:
    """Whether the text after `§` names one of ``heads``, the target's sections: a quoted name equals one, an unquoted one
    starts with one (where the heading ends is not marked), or its number opens one (`§ 2` for
    `2. The components`)."""
    q = QUOTED_HEAD_RE.match(rest.strip())
    if q:
        return _plain(next(g for g in q.groups() if g)) in heads
    flat = _plain(rest)
    num = re.match(r"\d+(?:\.\d+)*", flat)
    return any(h and flat.startswith(h) for h in heads) or bool(num and any(re.match(rf"{re.escape(num.group())}(?:\.|\s|$)", h) for h in heads))


def record_refs(e: Engine) -> list[Failure]:
    """G-D3 on what a current record's body cites of other records (CE-105): every id in a
    configured series names a record (or an alias of one), so an id cited before it was allocated, or
    mistyped, is red, and so are ids run together (CE-312); and a `<id> § <heading>` citation names a section that record has (a `#`
    heading, a numbered bold paragraph lead or a top-level ordered item, ``_headings``; a quoted
    name exactly; an unquoted one by the section it starts with, or by its number). Every such citation on
    a line is read, but in an append-only record only the first, so stamped text stays green (CE-248). A text a valid
    `waived:` entry of that same append-only record signs off (``record_waivers``, DEC-347) is dropped from each
    line up to the entry's own, and from no line below it.

    Not checked: records no longer current (`status: deprecated`: history), a task's `## Log`
    (dated comments that quote other repos' ids), inline code, fenced code, blockquotes and
    `*HISTORY —*` lines, frontmatter (the link fields are the operations' to check), ids of series
    this repo does not configure, and whether a cited id is the record the writer meant (an id
    that exists passes: entry 31's misnumbered batch is prevented by reserving its ids first,
    store.py::Store.reserve, not caught here). An id reserved but not yet written is no record, so
    a batch citing it is red until the batch is written. A waived text on the lines up to its
    waiver's entry (`record waive`, DEC-347). A `waived:` line in a record that is not append-only is
    never honoured, and nothing reports it."""
    st = e.store
    known = record_ids(e)
    if not known:
        return []
    ctx = (known, st.alias_map(), id_series(e), {}, _append_only_paths(e))
    ops = waiver_ops(e)
    out: list[Failure] = []
    for rid, path in sorted(known.items()):
        text = _text(path)
        if _deprecated(text):
            continue
        bad = _record_cites(rid, path, text, ops, ctx)
        out += [Failure("G-D3", st._rel(path), b, "cite the id and heading that exist (`task show` / `decision show` the record first), or drop the citation") for b in bad]
    return out


def _append_only_paths(e: Engine) -> set[Path]:
    """Every file of every append-only kind: the records a waiver may be read in."""
    st = e.store
    return {path for kind in st.config.kinds.values() if kind.mode == "append-only" for path in st._files(kind)}


def _record_cites(rid: str, path: Path, text: str, ops, ctx) -> list[str]:
    known, aliases, series, heads, appendonly = ctx
    waived = record_waivers(rid, text, ops)[0].get("G-D3", []) if path in appendonly else []
    return cite_problems(prose(text, history=True), known, aliases, series, heads, waived=waived, every=path not in appendonly)


def one_record_cites(e: Engine, rid: str, text: str, ops) -> list[str]:
    """What G-D3 fails in one record's file ``text`` (frontmatter included), as ``record_refs`` reads it: nothing
    for a record no longer current, and with the record's own valid G-D3 waivers honoured (``ops``: ``waiver_ops``).
    The one code path lint and `record waive`'s check share."""
    st = e.store
    known = record_ids(e)
    path = known.get(rid)
    if path is None or _deprecated(text):
        return []
    return _record_cites(rid, path, text, ops, (known, st.alias_map(), id_series(e), {}, _append_only_paths(e)))


# -- waivers (DEC-347, CE-239) --------------------------------------------------------------

WAIVABLE = frozenset({"G-D3"})  # the guards `record waive` may sign off text for (DEC-347): those that read append-only bodies at rest
WAIVER_REMEDY = ("restore the file from git (`git log -p` on it); a waiver is written only by `context-engine record waive`, whose op line logs it "
                 "(docs/runbooks/manual-mode/record-waive.md); to withdraw one, delete its entry line: the text is red again")


def waiver_ops(e: Engine) -> collections.Counter:
    """(id, session, guard, text) of every `waive` op line (``_ops``), counted."""
    out: collections.Counter = collections.Counter()
    for _, o in _ops(e):
        if isinstance(o, dict) and o.get("op") == "waive":
            out[(str(o.get("id")), str(o.get("session")), str(o.get("guard")), str(o.get("text")))] += 1
    return out


def record_waivers(rid: str, text: str, ops) -> tuple[dict[str, list[tuple[str, int]]], list[tuple[int, str]]]:
    """The waivers of one append-only record's file ``text`` (``okf.waivers``): guard -> [(waived text, entry line)] of
    those lint honours, and (line, problem) for each it does not. Honoured: in the op's shape (W1), of a guard in
    WAIVABLE (W2), ``found == count`` (W3: the body above holds the text as many times as the entry says, so a
    text the body lacks, or one added above it by hand since, is red), and logged (W4: an op line `waive` with this
    id, the entry's session key, guard and text; each op line backs one entry, oldest first, so a copied entry
    lacks one). Each problem starts with `line <n>: `."""
    honoured: dict[str, list[tuple[str, int]]] = {}
    problems: list[tuple[int, str]] = []
    used: collections.Counter = collections.Counter()
    for w in okf.waivers(text):
        if w.problem:
            problems.append((w.line, f"line {w.line}: a `waived:` entry not in the op's shape"))
        elif w.guard not in WAIVABLE:
            problems.append((w.line, f"line {w.line}: waives {w.guard}, which cannot be waived (only {', '.join(sorted(WAIVABLE))})"))
        elif w.found != w.count:
            problems.append((w.line, f"line {w.line}: waives {w.text!r} for {w.guard} x{w.count}, but the body above it holds it {w.found} times"))
        else:
            key = (rid, w.key, w.guard, w.text)
            if ops[key] <= used[key]:
                problems.append((w.line, f"line {w.line}: no `waive` op line of session {w.key} logs this waiver of {w.text!r} for {w.guard} (written or edited by hand)"))
            else:
                used[key] += 1
                honoured.setdefault(w.guard, []).append((w.text, w.line))
    return honoured, problems


def waiver_entries(e: Engine) -> list[Failure]:
    """G-D10: each `waived:` entry under `## Amendments` of an append-only record (every kind of that mode, the
    deprecated ones too: an entry's shape holds for history) is in the op's shape, waives a guard that can be waived,
    holds a count the body above it has, and has its `waive` op line (``record_waivers``). One failing any of these
    is red and waives nothing: its text stays red under G-D3."""
    st = e.store
    ops = waiver_ops(e)
    out: list[Failure] = []
    for kind in st.config.kinds.values():
        if kind.mode != "append-only":
            continue
        for path in st._files(kind):
            rid = st._id_of(kind, path)
            if not rid:
                continue
            for _, problem in record_waivers(rid, _text(path), ops)[1]:
                out.append(Failure("G-D10", st._rel(path), problem, WAIVER_REMEDY))
    return out


def spoken_ops(e: Engine) -> collections.Counter:
    """(id, session, actor, speaker) of every `amend` op line that carries `speaker` (``_ops``), counted."""
    out: collections.Counter = collections.Counter()
    for _, o in _ops(e):
        if isinstance(o, dict) and o.get("op") == "amend" and o.get("speaker"):
            out[(str(o.get("id")), str(o.get("session")), str(o.get("actor")), str(o.get("speaker")))] += 1
    return out


SPOKEN_REMEDY = ("restore the file from git (`git log -p` on it); an `owner's words (by <who>):` entry is written only by `context-engine record amend --speaker <who>`, "
                 "whose op line logs the speaker (docs/runbooks/manual-mode/record-amend.md); owner words an agent did not record that way are a plain amendment without the lead")


def spoken_entries(e: Engine) -> list[Failure]:
    """G-D10: each `owner's words (by <who>): ` entry under `## Amendments` of an append-only record (CE-278, DEC-420)
    has its `amend` op line carrying the same id, session key, actor and speaker, each op line backing one entry, so a
    lead written by hand or copied has none and is red. The lead exempts an amendment from `decision accept --owners`'s
    hold-back (``decisions.hand_amendments``), which is why a hand-written one must fail. The words under the lead are
    ``amendment_words``' to check."""
    st = e.store
    ops = spoken_ops(e)
    used: collections.Counter = collections.Counter()
    out: list[Failure] = []
    for kind in st.config.kinds.values():
        if kind.mode != "append-only":
            continue
        for path in st._files(kind):
            rid = st._id_of(kind, path)
            if not rid:
                continue
            for line, key, actor, who in okf.spoken_entries(_text(path)):
                k = (rid, key, actor, who)
                if ops[k] <= used[k]:
                    out.append(Failure("G-D10", st._rel(path), f"line {line}: no `amend` op line of session {key} by {actor} logs this owner's-words entry by {who} (written or edited by hand)", SPOKEN_REMEDY))
                else:
                    used[k] += 1
    return out


def see_ops(e: Engine) -> collections.Counter:
    """(id, session, actor, see) of every `amend` op line that carries `see` (``_ops``), counted."""
    out: collections.Counter = collections.Counter()
    for _, o in _ops(e):
        if isinstance(o, dict) and o.get("op") == "amend" and o.get("see"):
            out[(str(o.get("id")), str(o.get("session")), str(o.get("actor")), str(o.get("see")))] += 1
    return out


SEE_REMEDY = ("restore the file from git (`git log -p` on it); a `see <id> (a call recorded as its own decision)` entry is written only by `context-engine record amend <id> --see <id>`, "
              "whose op line logs the pointer (docs/runbooks/manual-mode/record-amend.md)")


def see_entries(e: Engine) -> list[Failure]:
    """G-D10: each pointer entry (`see DEC-m (a call recorded as its own decision)`, ``okf.SEE_RE``) under `## Amendments`
    of an append-only record (CE-286, DEC-377 (ii)) has its `amend` op line carrying the same id, session key, actor and
    `see`, each op line backing one entry: the same pattern as ``spoken_entries``; and has no continuation line under
    it (the pointer carries no text, so text under it is hand-written). The pointer exempts an amendment from
    `decision accept --owners`'s hold-back (``decisions.hand_amendments``), which is why a hand-written one must fail."""
    st = e.store
    ops = see_ops(e)
    used: collections.Counter = collections.Counter()
    out: list[Failure] = []
    for kind in st.config.kinds.values():
        if kind.mode != "append-only":
            continue
        for path in st._files(kind):
            rid = st._id_of(kind, path)
            if not rid:
                continue
            for line, key, actor, see, continued in okf.see_entries(_text(path)):
                k = (rid, key, actor, see)
                if continued:
                    out.append(Failure("G-D10", st._rel(path), f"line {line}: the pointer to {see} has text under it; a pointer entry is the engine's one line, with no text of its own (written or edited by hand)", SEE_REMEDY))
                if ops[k] <= used[k]:
                    out.append(Failure("G-D10", st._rel(path), f"line {line}: no `amend` op line of session {key} by {actor} logs this pointer to {see} (written or edited by hand)", SEE_REMEDY))
                else:
                    used[k] += 1
    return out


OWNER_HEADER_REMEDY = "remove the entry; owner words are recorded with `context-engine record amend <id> --speaker owner`, whose op line logs them"
AGENT_AMEND_REMEDY = ("an agent's call is its own decision, never an amendment to the owner's (DEC-377): record it as a new decision with `refs` naming this one and "
                      "point to it with `context-engine record amend <id> --see <new id>`; owner words are `record amend --speaker owner`. An amendment is written only by "
                      "`record amend`, whose op line dates it; one logged before the date in force is not failed. For amendments an older engine allowed before this repo upgraded, "
                      "set `[guards] agent_amend_from` to the day of the upgrade")
AMEND_FROM_REMEDY = "set `[guards] agent_amend_from` to the day this repo upgraded, today or earlier, or remove it"


def amendment_backing(e: Engine) -> dict[str, collections.Counter]:
    """For each record id, the (op, session, actor) counts of its op lines that write an op-owned amendment lead
    (``decisions.OP_LEAD_OPS``: `correct`, `waive`, `import`), which ``decisions.hand_amendment_entries`` matches
    each such lead to (CE-286): a lead is text anyone can type, its op line is the op's. An `import` line backs a heading
    note only where it says it wrote one: `decision import` writes `note: true` or `note: false` on every line, and one with
    `note: false` backs nothing. An `import` line with no `note` key (written before the engine wrote the flag, as an
    adopter's older import may be; a `task import` line too, which names no decision) still backs one, so a repo that
    imported its log before the flag does not go red at the upgrade; such a line cannot tell a note it wrote from one typed
    later, so that repo's census of its imported owner's decisions is the check there."""
    ops = set(D.OP_LEAD_OPS.values())
    out: dict[str, collections.Counter] = {}
    for _, o in _ops(e):
        if isinstance(o, dict) and o.get("op") in ops:
            if o.get("op") == "import" and "note" in o and o.get("note") is not True:
                continue  # this import wrote no heading note: its line backs none
            for rid in (o.get("ids") if isinstance(o.get("ids"), list) else None) or [o.get("id")]:
                out.setdefault(str(rid), collections.Counter())[(str(o.get("op")), str(o.get("session")), str(o.get("actor")))] += 1
    return out


def agent_amendments(e: Engine) -> list[Failure]:
    """G-D10: an owner's own decision (``decisions.owners_own``) carries no amendment that is hand-written, nor one by an agent
    logged on or after the date in force (CE-286, DEC-377 (ii), DEC-403): ``[guards] agent_amend_from``, else
    ``decisions.AGENT_AMEND_REFUSED_FROM``; a date after today is itself red and the constant applies (CE-405). ``decisions.hand_amendment_entries``
    (owner-shaped headers included) lists the entries that are not an op's own; a `corrected:` (in ``okf.CORRECTED_RE``'s
    shape) or `imported heading note:` lead counts as the op's only where its `correct` or `import` op line (same id,
    session key, actor; one per entry, ``amendment_backing``) backs it, else it is listed like any entry (a `waived:` one
    is ``waiver_entries``' to check), and so is a pointer with text under it; each listed entry must
    have a plain `amend` op line (same id, session key, actor; each op line backs one entry, as ``spoken_entries`` does) and
    is dated by that op line's `at`, never by its own header, which a hand-writer controls: an entry with no op line is red
    whatever its header says (back-dated key, no date, owner-shaped actor), and an agent's one whose op line is on or after
    the cutoff is red. Entries logged before the cutoff stay visible under `decision show` and the `--owners` hold-back.
    On an agent's decision only an entry under an owner-shaped header needs its `amend` op line (CE-304)."""
    st = e.store
    out: list[Failure] = []
    try:
        kind = st.config.kinds.get(e._role("decision"))
    except Refusal:
        return out  # a repo with no decision kind has no owner's decision to guard
    if kind is None:
        return out
    since = st.config.guards.agent_amend_from or D.AGENT_AMEND_REFUSED_FROM
    if since > D.AGENT_AMEND_REFUSED_FROM and since > e.today().isoformat():
        out.append(Failure("G-D10", "context.toml", f"`[guards] agent_amend_from` is {since}, a day after today: {D.AGENT_AMEND_REFUSED_FROM} applies meanwhile", AMEND_FROM_REMEDY))
        since = D.AGENT_AMEND_REFUSED_FROM
    plain: dict[tuple[str, str, str], list[str]] = {}
    for _, o in _ops(e):
        if isinstance(o, dict) and o.get("op") == "amend" and not o.get("speaker") and not o.get("see"):
            plain.setdefault((str(o.get("id")), str(o.get("session")), str(o.get("actor"))), []).append(str(o.get("at") or ""))
    used: collections.Counter = collections.Counter()
    backing = amendment_backing(e)
    for path in st._files(kind):
        try:
            doc = st.read(path)
        except Refusal:
            continue  # a broken record is the schema guards' to report
        own = D.owners_own(doc)
        rid = st._id_of(kind, path)
        for key, actor in D.hand_amendment_entries(doc.body, include_owner=True, backing=backing.get(rid, collections.Counter()), checked=("correct", "import")):
            if not own and not D.OWNERS_OWN_RE.fullmatch(actor.strip()):
                continue
            label = f"{key} ({actor})" if key else actor
            k = (rid, key, actor)
            ats = plain.get(k, [])
            if not key or used[k] >= len(ats):
                where = "on an owner's own decision" if own else "on an agent's decision, under an owner's header,"
                out.append(Failure("G-D10", st._rel(path), f"an amendment ({label}) {where} has no `amend` op line (written or edited by hand)", AGENT_AMEND_REMEDY if own else OWNER_HEADER_REMEDY))
                continue
            at = ats[used[k]]
            used[k] += 1
            if not D.OWNERS_OWN_RE.fullmatch(actor.strip()) and at[:10] >= since:
                out.append(Failure("G-D10", st._rel(path), f"an amendment by an agent ({label}) on an owner's own decision, logged {at[:10]} (on or after {since})", AGENT_AMEND_REMEDY))
    return out


def amendment_words(e: Engine) -> list[Failure]:
    """G-D10: every `amend` op line that carries a `sha` finds, in the append-only record it names, an entry of the same
    session, actor and text hash (``decisions.amendment_shas``, CE-304), so an edited or removed amendment is red. A line
    with no `sha` is not checked."""
    logged: dict[str, list[tuple[str, str, str, str]]] = {}
    for _, o in _ops(e):
        if isinstance(o, dict) and o.get("op") == "amend" and o.get("sha"):
            logged.setdefault(str(o.get("id")), []).append((str(o.get("session")), str(o.get("actor")), str(o.get("sha")), str(o.get("at") or "")))
    st = e.store
    out: list[Failure] = []
    for kind in st.config.kinds.values():
        if kind.mode != "append-only":
            continue
        for path in st._files(kind):
            lines = logged.get(st._id_of(kind, path) or "")
            if not lines:
                continue
            try:
                body = st.read(path).body
            except Refusal:
                continue  # a broken record is the schema guards' to report
            have = collections.Counter(D.amendment_shas(body))
            for session, actor, sha, at in lines:
                if have[(session, actor, sha)]:
                    have[(session, actor, sha)] -= 1
                    continue
                out.append(Failure("G-D10", st._rel(path), f"the amendment of session {session} by {actor}, logged {at}, no longer reads as it was logged: its text was edited or it was removed",
                                   "restore the entry from git (`git log -p` on the file); a change is a new `record amend`, never an edit"))
    return out


def record_ids(e: Engine) -> dict[str, Path]:
    """Every record id in the repo, of every kind, with the file holding it (the first, if two do)."""
    st = e.store
    known: dict[str, Path] = {}
    for kind in st.config.kinds.values():
        for path in st._files(kind):
            rid = st._id_of(kind, path)
            if rid:
                known.setdefault(rid, path)
    return known


def id_series(e: Engine) -> re.Pattern[str]:
    """An id of any series the repo configures (`<prefix>-<n>`, standing alone)."""
    prefixes = "|".join(re.escape(k.prefix) for k in e.store.config.kinds.values())
    return re.compile(rf"(?<![\w-])(?:{prefixes})-[0-9]+(?![\w-])")


RUN_TOGETHER_RE = re.compile(r"(?<![\w-])[A-Z]+-[0-9]+(?:[A-Z]+-[0-9]+)+")  # `CE-1CE-2`
ANY_ID_RE = re.compile(r"[A-Z]+-[0-9]+")


def id_problems(line: str, known, aliases, series: re.Pattern[str], allow: frozenset[str] = frozenset()) -> list[str]:
    """The ids of ``series`` in one prose line that name no record, and ids run together (at least one
    of ``series``); inline code is not read. Not checked: an id glued to a word or by a hyphen (CE-312)."""
    bad = [f"names {c}, which is no record (cited before it was allocated, or mistyped)"
           for c in dict.fromkeys(series.findall(SPAN_RE.sub("", line)))
           if c not in known and c not in aliases and c not in allow]
    # a space for each span: the text either side of inline code is not run together
    for tok in dict.fromkeys(RUN_TOGETHER_RE.findall(SPAN_RE.sub(" ", line))):
        if any(series.fullmatch(p) for p in ANY_ID_RE.findall(tok)):
            bad.append(f"runs ids together: {tok} (put a space or a comma between them)")
    return bad


def cite_problems(lines: Iterable[tuple[int, str]], known: dict[str, Path], aliases, series: re.Pattern[str],
                  heads: dict[str, list[str]], allow: frozenset[str] = frozenset(), waived: Sequence[tuple[str, int]] = (), every: bool = True) -> list[str]:
    """G-D3's record citations in ``lines`` (``prose(text, history=True)``'s (number, line)
    pairs): each id of ``series`` that is neither in ``known``, nor an alias, nor in ``allow``,
    ids run together (``id_problems``, CE-312), and each `<id> § <heading>` whose target in ``known`` has no such heading (``heads`` caches
    the targets' sections; every citation on a line unless ``every`` is false, then the first, CE-248). A task's `## Log` is skipped, and so is inline code. ``waived``: (text, line) of the
    waivers of this record (DEC-347): a text one signs off is dropped from each line up to the waiver's own
    (which echoes it), and from no line below it."""
    bad: list[str] = []
    log = False
    for n, line in lines:
        if line.startswith("## "):
            log = bool(LOG_HEAD_RE.match(line))
        if log:
            continue
        for t, upto in waived:
            if n <= upto:
                line = line.replace(t, " ")  # a space, not "": the text either side cannot join into a new id
        bad += [f"line {n}: {p}" for p in id_problems(line, known, aliases, series, allow)]
        bare = SPAN_RE.sub("", line)
        at = 0
        while m := SECTION_REF_RE.search(bare, at):
            rest = bare[m.end():]
            quoted = QUOTED_HEAD_RE.match(rest.lstrip())  # a citation inside a quoted section name is part of the name
            at = m.end() + (len(rest) - len(rest.lstrip()) + quoted.end() if quoted else 0)
            target = known.get(m["id"])
            if target is not None:  # else reported above as an id that is no record, or allowed with no text yet
                if m["id"] not in heads:
                    heads[m["id"]] = _headings(_text(target))
                if not _cites_heading(rest, heads[m["id"]]):
                    bad.append(f"line {n}: `{m['id']} § {rest.strip()[:40]}` names no heading of {m['id']}")
            if not every:
                break
    return bad


def cited_ids(text: str) -> tuple[set[str], set[str]]:
    """The ids a record's ``text`` cites where G-D3 reads (``record_refs``): all of them, and those cited
    by a section (`<id> § <heading>`). None for a record no longer current."""
    ids: set[str] = set()
    headed: set[str] = set()
    if _deprecated(text):
        return ids, headed
    log = False
    for _, line in prose(text, history=True):
        if line.startswith("## "):
            log = bool(LOG_HEAD_RE.match(line))
        if not log:
            bare = SPAN_RE.sub("", line)
            ids.update(re.findall(r"(?<![\w-])[A-Za-z]+-[0-9]+(?![\w-])", bare))
            headed.update(m["id"] for m in SECTION_REF_RE.finditer(bare))
    return ids, headed


CITE_STUB = "---\nid: x\n---\n"  # stands in for the frontmatter a text is written below


def new_text_refs(e: Engine, text: str, allow: frozenset[str] = frozenset()) -> list[str]:
    """The write-time twin of ``record_refs`` (CE-183, DEC-205): what G-D3 would fail in ``text``,
    an append-only text about to be written, read as lint reads a body at rest (below its
    frontmatter, so a text opening with `---` is body, INV-61), with line numbers counted from the
    text's first line. Beyond lint's set it lets ``allow`` pass: the id being written and ids
    this session reserved (DEC-206). The callers skip it when `[guards] off` names G-D3. An
    empty repo is checked too: the record being written is what lint will then read."""
    return _body_refs(text, record_ids(e), e.store.alias_map(), id_series(e), allow)


def _body_refs(text: str, known: dict[str, Path], aliases, series: re.Pattern[str], allow: frozenset[str], first: int = 1, every: bool = True) -> list[str]:
    """``cite_problems`` on ``text``, a body read below a stub frontmatter, numbered so that its
    line ``first`` is line 1."""
    lines = ((n - 3 - (first - 1), line) for n, line in prose(CITE_STUB + text.replace("\r\n", "\n"), history=True))
    return cite_problems(lines, known, aliases, series, {}, allow, every=every)


LINE_AT_RE = re.compile(r"^line \d+: ")  # how every G-D3 message opens (``links``, ``path_pointers``)
CITED_TEXT_RE = re.compile(r"(?<= § ).*(?=` names no heading of )")  # the text a section message quotes after `§`


def fresh(before: list[str], after: list[str], by_id: bool = False) -> list[str]:
    """The problems of ``after`` that ``before`` does not account for: exact matches go first, then
    the rest are matched as a multiset with the line number blanked, since text above may have moved.
    ``by_id`` also knows a section citation by its id alone: a correction may land in the text quoted
    after it (CE-248). Without it, one bad section replaced by another is a new problem."""
    old = collections.Counter(before)
    rest = []
    for p in after:
        if old[p] > 0:
            old[p] -= 1
        else:
            rest.append(p)

    def same(p: str) -> str:
        p = LINE_AT_RE.sub("", p)
        return CITED_TEXT_RE.sub("", p) if by_id else p

    left = collections.Counter(same(p) for p in old.elements())
    out = []
    for p in rest:
        key = same(p)
        if left[key] > 0:
            left[key] -= 1
        else:
            out.append(p)
    return out


def added_refs(e: Engine, before: str, after: str, allow: frozenset[str] = frozenset(), first: int = 1, appendonly: bool = False) -> list[str]:
    """The write-time twin of ``record_refs`` for a write to a stored record's body (CE-183): what
    G-D3 would fail in ``after``, the body as the write leaves it, that it does not already fail
    in ``before``, the body now. Reading the body as it will stand, not the text passed in, is what
    makes it exact: an amendment's first line follows its `- **<key> (<actor>):** ` prefix and its
    other lines are indented (store.py::amended), so a `>`, a fence or a `## Log` that would hide an
    id in the bare text hides nothing there; and `record correct` echoes its anchor and its text into
    a `corrected:` entry (okf.py::correction_entry) as well as inserting the text in place. What
    the body already fails is left out, wherever a section write moved it (``fresh``): an old red is
    lint's, not this write's. With ``appendonly``, both are also read as lint reads that record at rest,
    since a write can make a later citation on a line its first (CE-248). Line numbers count from line
    ``first`` of ``after``."""
    known, aliases, series = record_ids(e), e.store.alias_map(), id_series(e)
    out: list[str] = []
    for every in (True, False) if appendonly else (True,):
        old, new = (_body_refs(t, known, aliases, series, allow, first, every) for t in (before, after))
        out += [p for p in fresh(old, new, by_id=appendonly) if p not in out]
    return out


def log_id_problems(e: Engine, text: str, allow: frozenset[str] = frozenset()) -> list[str]:
    """``id_problems`` over a text about to become a log or ledger entry, which lint does not read
    at rest (CE-312). The text is read as its author wrote it, so a fence or a quote opening its first line
    hides what it holds and no more. Section citations are not checked."""
    lines = [line for _, line in prose("\n" + "\n".join(text.strip().splitlines()), history=True)]  # led by a blank line: never frontmatter
    known, series = record_ids(e), id_series(e)

    def run(aliases):
        return list(dict.fromkeys(p for ln in lines for p in id_problems(ln, known, aliases, series, allow)))

    return run(e.store.alias_map()) if run(()) else []  # alias_map opens every record: only when an id failed


SCRATCH_RE = re.compile(r"(?<![^\W_])(?<![.-])(?:\.scratch|[^\s`'\"()]*[/\\]scratchpad)[/\\][^\s`'\"(),;<>*{}|\[\]]*")  # a path under `.scratch/` or a harness's own scratch folder


WEB_URL_RE = re.compile(r"\bhttps?://[^\s`'\"()<>]*")
CITED_FILE_RE = re.compile(r"([^:#]*\w\.(?:[A-Za-z][A-Za-z0-9]{0,7}|(?i:7z|3gp|3mf)))(?:[:#–—].*|[-_*]+)?")  # a path's last part, and what may trail it


def scratch_cites(text: str) -> list[str]:
    """The scratch files ``text`` cites: paths into a scratch folder whose last part has an
    extension that starts with a letter (or is `.7z`, `.3gp` or `.3mf`), without what trails it (a
    `:<line>`, a `#<anchor>`, a long dash, dashes or underscores), read as ``log_id_problems`` reads a
    text, inline code included. A directory named without a file, and a web address, are not citations
    (CE-370).

    Not checked: a scratch path with no extension or another one that starts with a digit (`v0.6` is a
    version), other temporary folders, and files git ignores elsewhere."""
    out: list[str] = []
    for _, line in prose("\n" + "\n".join(text.strip().splitlines()), history=True):
        for m in SCRATCH_RE.finditer(WEB_URL_RE.sub("", line)):
            path = m[0].rstrip(".:#")
            last = re.split(r"[/\\]", path)[-1]
            if named := CITED_FILE_RE.fullmatch(last):
                out.append(path[: len(path) - len(last)] + named[1])
    return list(dict.fromkeys(out))


# -- G-T3 existence in normative text ----------------------------------------------------


def existence(e: Engine) -> list[Failure]:
    """G-T3: in each doc `[guards] existence` lists (criteria, an NFR doc, the residual-risk
    register), every file named in a backticked span, and every `file::symbol`, exists. History
    notes are exempt: blockquotes, and lines carrying `*HISTORY —*`.

    Not checked: names outside backticks, globs and placeholders (`*`, `<`, spaces), paths that
    start with `/` or `.` (commands, extensions), HTTP routes, a bare name matching files whose
    texts differ (it resolves to any of them; G-D3 fails that in its docs, CE-144), and whether a
    cited symbol is the definition meant (each dotted part is grepped as a word, as G-D3 does)."""
    out: list[Failure] = []
    files = Files(e.root)
    for rel, path in docs(e.root, e.store.config.guards.existence):
        if path is None:
            out.append(Failure("G-T3", CONFIG_NAME, f"[guards] existence names {rel}, which does not exist", "fix the path, or drop it from [guards] existence"))
            continue
        bad: list[str] = []
        for n, line in prose(_text(path), history=True):
            for span in SPAN_RE.findall(line):
                span = span.strip()
                m = CODE_REF_RE.match(span)
                if m:
                    p = code_ref_problem(files, m["file"], m["symbol"])
                elif PATH_SPAN_RE.match(span) and not span.startswith((".", "/")):
                    p = None if files.find(span) else f"`{span}` does not exist (case-exact)"
                else:
                    continue
                if p:
                    bad.append(f"line {n}: {p}")
        out += [Failure("G-T3", rel, b, "point the text at what exists, or mark a line that is history `*HISTORY —*`") for b in bad]
    return out + decision_code(e, files)


def decision_code(e: Engine, files: Files) -> list[Failure]:
    """G-T3 over the `code:` links of every current decision (`[working] decision`; a
    `status: deprecated` one is history): each file exists case-exact from the repo root and
    names every dotted part of its symbol, by `code_link_problem`, the check `decision link` and
    `decision relink` made when they wrote the link.

    Not checked: a superseded decision's links, and the other link fields (ids: `decision link`
    refuses one that is not a record, and ids are never reused)."""
    if not e.w.decision:
        return []
    out: list[Failure] = []
    st = e.store
    for path in st._files(st.config.kind(e.w.decision)):
        try:
            doc = st.read(path)
        except Exception:
            continue  # the schema check reports an unreadable record
        if doc.get("status") == "deprecated":
            continue
        rel = st._rel(path)
        for link in D.as_list(doc.get("code")):
            problem = code_link_problem(files, link)
            if problem:
                rid = doc.get("id")
                gone = f"`decision unlink {rid} {link}`" if str(doc.get(D.STATUS_KEY)) == "REJECTED" else "`decision supersede` the decision"
                out.append(Failure("G-T3", rel, f"`code:` links `{link}`, but {problem[0]}", f"if the code moved, `decision relink {rid} {link} <file::symbol>`; if what it did is gone, {gone}; do not hand-edit `code:`"))
    return out


# -- G-D4 liveness -----------------------------------------------------------------------

WORD_RE = "|".join(LIVENESS)
# a declaration is a line LED by the word (after a blockquote's `>` and emphasis) that opens a block:
# `LIVING. ...`, `**FROZEN 2026-10-12d.**`, `> **FROZEN ...**`. The word in passing ("not a LIVING
# doc"), on a wrapped line, or in fenced code declares nothing, so it cannot pass a doc unread
DECLARED_RE = re.compile(rf"^\s*(?:>\s*)*(?:\*\*|__|\*|_)?({WORD_RE})(?![A-Za-z0-9-])")  # `_FROZEN_` closes with a `_`
FM_LIVENESS_RE = re.compile(r"""^liveness:\s*["']?(.*?)["']?\s*(?:#.*)?$""")  # a frontmatter key, YAML-quoted or not
ARCHIVED_RE = re.compile(r"^\s*ARCHIVED \d{4}-\d{2}-\d{2}")  # an archive's first line (FRAMEWORK §7.3) is FROZEN


@dataclass
class Liveness:
    """What a doc declares near its top: the word (None if nothing), its line, and a problem."""

    word: str | None = None
    line: int = 0
    problem: str = ""


def declared(text: str, window: int) -> Liveness:
    """The first liveness declaration in the first ``window`` lines: a frontmatter `liveness:`
    key, or a line that opens a block (the file's first, or one after a blank line, a heading
    or the frontmatter) led by LIVING, ACTIVE-PLAN or FROZEN, or `ARCHIVED <date>` (FROZEN);
    never fenced code. The topmost wins, because a correction is added at the top (P2)."""
    lines = text.lstrip("\ufeff").split("\n")
    end = None
    if lines and lines[0] == "---":
        end = next((j for j in range(1, len(lines)) if lines[j] == "---"), None)
    fence = False
    for i, line in enumerate(lines[:window]):
        if end is not None and i <= end:
            m = FM_LIVENESS_RE.match(line) if 0 < i < end else None
            if m:
                if m.group(1) in LIVENESS:
                    return Liveness(m.group(1), i + 1)
                return Liveness(None, i + 1, f"line {i + 1}: `liveness: {m.group(1)}` is none of {', '.join(LIVENESS)}")
            continue
        if FENCE_RE.match(line):
            fence = not fence
        if fence or FENCE_RE.match(line):
            continue
        prev = lines[i - 1] if i else ""
        if prev.lstrip(" >").strip() and not HEADING_RE.match(prev) and i != (end if end is not None else -2) + 1:
            continue  # a wrapped line: the word at a soft line break is the word in passing
        if ARCHIVED_RE.match(line):
            return Liveness("FROZEN", i + 1)
        m = DECLARED_RE.match(line)
        if m:
            return Liveness(m.group(1), i + 1)
    return Liveness()


def given(e: Engine) -> tuple[dict[str, tuple[str, str]], list[Failure]]:
    """Each doc `[guards] liveness_given` names, as repo-relative path -> (liveness, glob); and a
    failure for a glob that matches no file (a declaration of nothing has gone stale)."""
    out: dict[str, tuple[str, str]] = {}
    reds: list[Failure] = []
    for glob, word in e.store.config.guards.liveness_given.items():
        hits = sorted(p for p in e.root.glob(glob) if p.is_file())
        if not hits:
            reds.append(Failure("G-D4", CONFIG_NAME, f"[guards] liveness_given names {glob}, which matches no file", "fix the glob, or drop the entry: the doc it declared is gone"))
        for p in hits:
            out.setdefault(p.relative_to(e.root).as_posix(), (word, glob))
    return out, reds


def liveness_of(e: Engine, rel: str, text: str, table: dict[str, tuple[str, str]]) -> str | None:
    """A doc's liveness: its own declaration, else the one `liveness_given` gives it (``table``,
    from `given`). G-D5's banner escape reads it."""
    own = declared(text, e.store.config.guards.liveness_lines).word
    if own:
        return own
    hit = table.get(rel)
    return hit[0] if hit else None


def _board_ids(e: Engine) -> dict[str, bool]:
    """Every board item's id -> whether it is open (not `status: deprecated`)."""
    out: dict[str, bool] = {}
    st = e.store
    for k in e.w.board:
        kind = st.config.kind(k)
        for p in st._files(kind):
            rid = st._id_of(kind, p)
            if rid:
                out[rid] = not _deprecated(_text(p))
    return out


def _under(rel: str, dirs: tuple[str, ...]) -> bool:
    """``rel`` is a listed path or lies under one; `./evidence` and `evidence\\` name `evidence`, and `.` the whole repo."""
    norm = [PurePosixPath(d.replace("\\", "/")).as_posix() for d in dirs]
    return any(d == "." or rel == d or rel.startswith(d + "/") for d in norm)


def liveness(e: Engine) -> list[Failure]:
    """G-D4: every doc under `[guards] liveness` and `history` declares its liveness (P2) in
    its first `liveness_lines` lines (the window): a frontmatter `liveness:` key (YAML quotes
    and a trailing comment allowed; a value that is not a liveness word is red), or a line that
    opens a block (`declared`) led, after a blockquote's `>` and emphasis, by LIVING,
    ACTIVE-PLAN or FROZEN, or by `ARCHIVED <date>` (FROZEN). A doc whose opening lines the repo may
    not edit (frozen provenance, a framework-owned or engine-written file, one signed off by the
    owner) is given its liveness by `liveness_given` instead, and a doc that declares one must agree with
    it. A doc under a `history` directory is FROZEN, or ACTIVE-PLAN while its item is open: with
    `[working] board` set, an ACTIVE-PLAN doc anywhere names a board item in the window, and is
    red only once every board item it names there is closed (freeze it when its item closes, §6.7).
    Red too: a listed path that is missing, a `liveness_given` glob that matches no file, and a
    `liveness` list that yields no doc at all (it would check nothing).

    Not checked: whether the declaration is true (a LIVING doc gone stale is DR9), the change
    mode beside it (P2's other half), files other than `.md` under a listed directory, the word
    in passing (mid-line, on a wrapped line, in fenced code: it declares nothing, so the doc is
    red), indented code, an ACTIVE-PLAN doc whose window also names an open item it does not
    serve, a `liveness_given` glob wide enough to cover every listed doc, which of two globs
    giving one doc different words wins (the first), a floor for `history` (an empty history
    directory is a fresh repo's), and the ACTIVE-PLAN item rule while `[working] board` is
    unset."""
    g = e.store.config.guards
    if not (g.liveness or g.history):
        return []
    table, out = given(e)
    board = _board_ids(e) if e.w.board else None
    seen: set[str] = set()
    read = 0
    for name, paths in (("liveness", g.liveness), ("history", g.history)):
        for rel, path in docs(e.root, paths):
            if path is None:
                out.append(Failure("G-D4", CONFIG_NAME, f"[guards] {name} names {rel}, which does not exist", f"fix the path, or drop it from [guards] {name}"))
                continue
            read += name == "liveness"
            if rel in seen:
                continue
            seen.add(rel)
            text = _text(path)
            own = declared(text, g.liveness_lines)
            give = table.get(rel)
            if own.problem:
                out.append(Failure("G-D4", rel, own.problem, f"write one of {', '.join(LIVENESS)}"))
                continue
            if own.word and give and own.word != give[0]:
                fix = "open it with `ARCHIVED <date>` or a FROZEN line if it is an archived copy (the topmost declaration counts); else " if give[0] == "FROZEN" else ""
                out.append(Failure("G-D4", rel, f"declares {own.word} (line {own.line}), but [guards] liveness_given ({give[1]}) gives it {give[0]}", f"{fix}keep one declaration: make the doc agree, or narrow the liveness_given glob"))
                continue
            word = own.word or (give[0] if give else None)
            if word is None:
                out.append(Failure("G-D4", rel, f"declares no liveness in its first {g.liveness_lines} lines", f"open it with a line led by {', '.join(LIVENESS)}, or a frontmatter `liveness:` key (FRAMEWORK P2); a doc whose opening lines this repo may not edit (frozen provenance, a framework-owned file) goes in [guards] liveness_given"))
                continue
            if word == "LIVING" and _under(rel, g.history):
                out.append(Failure("G-D4", rel, "is LIVING, but it sits in a history directory ([guards] history), which holds provenance", "freeze it (a FROZEN line at the top), or mark it ACTIVE-PLAN while its item is open; a doc kept current belongs outside the history directory"))
            if word == "ACTIVE-PLAN" and board is not None:
                named = list(_named(text, g.liveness_lines, board))
                if not named:
                    out.append(Failure("G-D4", rel, f"is ACTIVE-PLAN but names no board item in its first {g.liveness_lines} lines, so nobody can tell when its item closes", "name the item it serves near the top (FRAMEWORK §7.2), or freeze it"))
                elif not any(board[i] for i in named):
                    out.append(Failure("G-D4", rel, f"is ACTIVE-PLAN, but every item it names ({', '.join(named)}) is closed", "freeze it: a FROZEN line with the date at the top, above the ACTIVE-PLAN one (FRAMEWORK §6.7)"))
    if g.liveness and read == 0:
        out.append(Failure("G-D4", CONFIG_NAME, f"[guards] liveness ({', '.join(g.liveness)}) holds no doc, so G-D4 checks nothing there", "list the docs to check, or empty the list"))
    return out


STALE_AFTER = "stale_after"  # the instant after which a concept is stale (OKF §5; our profile takes only an absolute instant, FRAMEWORK §9.3.1)
DONE_STATES = ("closed", "done", "expired")  # a record's own `state` once it is no longer live (tasks, questions, batons, pause records)


def instant(value: object) -> dt.datetime | None:
    """``value`` as an absolute instant (our profile, FRAMEWORK §9.3.1: a timestamp with its offset,
    `2026-12-01T00:00:00Z`; OKF v0.3 reads a bare date as midnight UTC), else None: a bare date, a time without an offset, and anything that
    does not parse are not instants, so none of them can be compared with the clock."""
    if isinstance(value, dt.datetime):  # YAML reads an unquoted timestamp as one; check it before date, its base class
        return value if value.tzinfo is not None else None
    if isinstance(value, dt.date):
        return None
    try:
        when = dt.datetime.fromisoformat(str(value).strip().strip("`").strip())
    except ValueError:
        return None
    return when if when.tzinfo is not None else None


def stale(e: Engine) -> list[Failure]:
    """G-D4's freshness half (FRAMEWORK §9.3, CE-136, DEC-120): no live item carries an expired
    `stale_after`. Read in three places: the frontmatter of every record of every kind that is
    live (not `status: deprecated`, and its `state`, where it has one, not closed, done or
    expired); the `stale_after` cell of each criterion of `[working] criteria` that is not
    `retired`, in a criteria table with a `stale_after` column; and the `- **stale_after:**` line
    of an entry of `[working] register`. A value that is not an absolute instant (a timestamp
    with its offset: our profile, §9.3.1) is red too, since it cannot be compared with the clock
    (`Engine.now`). Runs whatever `[guards] liveness` and `history` hold; off only with G-D4.

    Not checked: whether an item that should carry one does (`manual` criteria and register
    entries about something external, §7.4: the author's call), a doc that is not a record (the
    charter, a `type: Readme`), a retired criterion or a record no longer live (history), and a
    `stale_after` far in the future."""
    now = e.now()
    out: list[Failure] = []

    def check(rel: str, what: str, value: object) -> None:
        when = instant(value)
        if when is None:
            out.append(Failure("G-D4", rel, f"{what}: `stale_after: {value}` is not an absolute instant", "write it as a timestamp with its offset, e.g. `2026-12-01T00:00:00Z` (our profile, FRAMEWORK §9.3.1: OKF v0.3 reads a bare date as midnight UTC)"))
        elif now > when:
            out.append(Failure("G-D4", rel, f"{what} is live and went stale at {when.isoformat()} (`stale_after`)", "re-check what it rests on (re-run a manual criterion's driver; confirm the external fact a register entry is about), then move `stale_after` forward; or retire or close the item (FRAMEWORK §9.3)"))

    st = e.store
    for kind in st.config.kinds.values():
        for path in st._files(kind):
            rid = st._id_of(kind, path)
            if rid is None:
                continue
            try:
                doc = okf.read_head(path)
            except Exception:
                continue  # the schema check reports an unreadable record
            if STALE_AFTER not in doc.data or doc.get("status") == "deprecated" or str(doc.get("state")) in DONE_STATES:
                continue
            check(st._rel(path), rid, doc.get(STALE_AFTER))
    if e.w.criteria and (path := e.root / e.w.criteria).is_file():
        rows, _ = criteria_rows(_text(path))  # a table that cannot be read is G-T2's and G-T6's to report
        for r in rows:
            if r.stale_after and r.status != "retired":
                check(e.w.criteria, f"line {r.line}: {r.id}", r.stale_after)
    if e.w.register and (path := e.root / e.w.register).is_file():
        for entry in R.entries(_text(path)):
            if entry.fields.get(STALE_AFTER):
                check(e.w.register, entry.id, entry.fields[STALE_AFTER])
    return out


def _named(text: str, window: int, board: dict[str, bool]) -> dict[str, bool]:
    """The board items an ACTIVE-PLAN doc names in its window, each -> whether it is open."""
    top = "\n".join(text.lstrip("\ufeff").split("\n")[:window])
    return {i: board[i] for i in dict.fromkeys(ID_RE.findall(top)) if i in board}


def active_plans(e: Engine) -> list[tuple[str, dict[str, bool]]]:
    """Each doc G-D4 reads (`[guards] liveness` and `history`) whose liveness is ACTIVE-PLAN, as
    (repo-relative path, the board items its window names -> open), read as `liveness` reads
    it. `task close` reads it (CE-27): closing the last open item a plan names would turn G-D4
    red, so the close refuses until the plan is frozen (`doc freeze`). Empty while G-D4 reads
    nothing or `[working] board` is unset."""
    g = e.store.config.guards
    if not (g.liveness or g.history) or not e.w.board:
        return []
    table, _ = given(e)
    board = _board_ids(e)
    out: list[tuple[str, dict[str, bool]]] = []
    seen: set[str] = set()
    for rel, path in docs(e.root, (*g.liveness, *g.history)):
        if path is None or rel in seen:
            continue
        seen.add(rel)
        text = _text(path)
        own = declared(text, g.liveness_lines)
        word = own.word or (table[rel][0] if rel in table else None)
        if word == "ACTIVE-PLAN" and not own.problem:
            out.append((rel, _named(text, g.liveness_lines, board)))
    return out


# -- G-D5 typed numbers ------------------------------------------------------------------

SPELLED = "three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty"
# a number: a numeral, or a spelled one from three up ("one test" and "two checks" are narrative far
# more often than a census); never mid-token (`R6`, `1.5`, `§6`, `G-D5`, `#3`, `a/3`)
COUNT_NUMBER = rf"(?<![\w.,\-§#/])(?:\d+(?:,\d{{3}})*|{SPELLED})"
COUNT_ADJ = r"(?:(?:open|closed|new)\s+)?"  # `12 open tasks`
DATED_RE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")  # a date or session key anywhere on the line, a file name's too (P5)
QUOTED_RE = re.compile("`[^`\n]*`|\"[^\"\n]*\"|“[^”\n]*”")  # a backticked or quoted span (P5)
# a bound is a rule's value, not a count of things in the tree: `at most 2 entries`, `more than 3 tasks`
BOUND_RE = re.compile(r"(?:at most|at least|more than|fewer than|less than|up to)\s*$", re.IGNORECASE)


def count_re(nouns: tuple[str, ...]) -> re.Pattern[str]:
    return re.compile(rf"{COUNT_NUMBER}\s+{COUNT_ADJ}(?:{'|'.join(map(re.escape, nouns))})(?![\w-])", re.IGNORECASE)


def typed_counts(text: str, nouns: tuple[str, ...]) -> list[tuple[int, str]]:
    """(line number, the count) for each hand-typed count of things in the tree: a number directly
    before a counted noun (an `open`, `closed` or `new` between them allowed), outside P5's
    other forms: fenced code (and frontmatter), a backticked or quoted span, a line carrying a
    `YYYY-MM-DD` key; and not a bound (`at most N`), which is a rule's value."""
    rx = count_re(nouns)
    out: list[tuple[int, str]] = []
    for n, line in prose(text.lstrip("\ufeff")):  # an editor's BOM must not hide the frontmatter
        if DATED_RE.search(line):
            continue
        bare = QUOTED_RE.sub(lambda m: " " * len(m.group(0)), line)
        for m in rx.finditer(bare):
            if not BOUND_RE.search(bare[: m.start()]):
                out.append((n, re.sub(r"\s+", " ", m.group(0))))
    return out


def numbers(e: Engine) -> list[Failure]:
    """G-D5: in each doc `[guards] numbers` lists, no count of things in the tree is typed in prose (P5):
    a number (a numeral, or a spelled one from three to twenty) directly before a noun of
    `[guards] count_nouns` (`23 components`, `12 open tasks`), case-insensitive. A number glued
    on its left to a letter, digit, `.`, `,`, `-`, `§`, `#` or `/` is part of a token (`R6`,
    `1.5`, `§6`, `G-D5`) and counts for nothing. P5's four forms pass: fenced code (and
    frontmatter), a backticked or double-quoted span, a line with a `YYYY-MM-DD` anywhere on it
    (a dated measurement), and a doc whose liveness is FROZEN or ACTIVE-PLAN (its body is
    provenance; G-D4's reader, so `liveness_given` counts). A bound (`at most 2 entries`, `more
    than 3 tasks`) is a rule's value, not a count, and passes. Red too: a listed path that is
    missing, and a list whose docs are all FROZEN or ACTIVE-PLAN or none (it would check
    nothing).

    Not checked: counts of nouns not in `count_nouns`, singulars, an adjective other than
    `open`, `closed` or `new` between number and noun (`four method runbooks`), emphasis or a
    sign on the number (`**23**`, `23+`), spelled numbers outside three to twenty, a count split
    across a line break, a single-quoted span (scanned), whether a dated number is still true
    (P5: re-measure), a FROZEN or ACTIVE-PLAN word G-D4 does not check (list each `numbers` doc
    under `liveness` too), and generated blocks inside a hand-written doc (no generator writes
    one yet). Red although no count: a rule's value without a bound word (`the last 5 entries`)
    and a label (`Step 3 checks`); the remedy is backticks."""
    g = e.store.config.guards
    if not g.numbers:
        return []
    out: list[Failure] = []
    table = given(e)[0]
    scanned = 0
    for rel, path in docs(e.root, g.numbers):
        if path is None:
            out.append(Failure("G-D5", CONFIG_NAME, f"[guards] numbers names {rel}, which does not exist", "fix the path, or drop it from [guards] numbers"))
            continue
        text = _text(path)
        if liveness_of(e, rel, text, table) in ("FROZEN", "ACTIVE-PLAN"):
            continue
        scanned += 1
        out += count_failures(rel, text, g.count_nouns)
    if scanned == 0 and not out:
        out.append(Failure("G-D5", CONFIG_NAME, f"[guards] numbers ({', '.join(g.numbers)}) holds no doc that is not FROZEN or ACTIVE-PLAN, so G-D5 checks nothing", "list the LIVING docs, or empty the list to switch G-D5 off"))
    return out


def count_failures(rel: str, text: str, nouns: tuple[str, ...]) -> list[Failure]:
    """G-D5 on one doc's text: lint's check, and a write's (CE-63)."""
    return [Failure("G-D5", rel, f"line {n}: `{count}` is a hand-typed count of things in the tree", "delete the number and point at its home (the command, table or file that counts it; P5); a measurement keeps its YYYY-MM-DD on the line; a quoted figure, a rule's value or a label (`Step 3 checks`) goes in backticks")
            for n, count in typed_counts(text, nouns)]


# -- G-D7 signal budgets -----------------------------------------------------------------


def signals(e: Engine) -> list[Failure]:
    """G-D7: in each doc `[guards] signals` lists, at most `warn_max` ⚠ and `bold_caps_max` bold
    all-caps spans (`**NEVER**`: a bold span with a run of four capitals and no lower case), and
    no glyph from `retired_glyphs`. A signal stands out only while it is rare.

    Not checked: fenced code, other emphasis (italics, `!`), and whether a signal is deserved."""
    g = e.store.config.guards
    out: list[Failure] = []
    for rel, path in docs(e.root, g.signals):
        if path is None:
            out.append(Failure("G-D7", CONFIG_NAME, f"[guards] signals names {rel}, which does not exist", "fix the path, or drop it from [guards] signals"))
            continue
        body = "\n".join(line for _, line in prose(_text(path)))
        warns = body.count(WARN)
        if warns > g.warn_max:
            out.append(Failure("G-D7", rel, f"{warns} {WARN} signals (at most {g.warn_max})", f"keep {WARN} for the few traps that cost the most; demote the rest to plain text"))
        caps_ = BOLD_CAPS_RE.findall(body)
        if len(caps_) > g.bold_caps_max:
            out.append(Failure("G-D7", rel, f"{len(caps_)} bold all-caps spans (at most {g.bold_caps_max}; the first: {caps_[0]})", "keep bold capitals for the few rules that must never break; write the rest in sentence case"))
        for glyph in g.retired_glyphs:
            if glyph in body:
                out.append(Failure("G-D7", rel, f"uses the retired glyph {glyph!r}", "replace it with words or a current signal"))
    return out


# -- G-D8 the orientation note's stacking check -------------------------------------------


def note_layers(e: Engine) -> list[Failure]:
    """G-D8: the orientation note has at most one `## Banner (<key>)` heading (G-W1 asks for
    one), no other heading carries a session key (a session's section, or a ledger entry heading
    pasted in), and no bullet or bold lead in the banner is a session key (a session's stacked update).

    Not checked: session keys inside a sentence (dated facts cite them as provenance), the
    banner's size (G-D1 on the orientation note's route), and an inline board's position: the board is one
    file per item, read with `task list`."""
    rel = e.w.handoff
    path = e.root / rel if rel else None
    if path is None or not path.is_file():
        return []
    text = _text(path)
    return layer_failures(rel, text) + stale_rest(e, rel, text)


def layer_failures(rel: str, text: str) -> list[Failure]:
    """G-D8 on the orientation note's text: lint's check, and a write's (CE-63)."""
    out: list[Failure] = []
    banners = L.BANNER_RE.findall(text)
    if len(banners) > 1:
        out.append(Failure("G-D8", rel, f"{len(banners)} banner headings ({', '.join(banners)})", "keep the newest; `banner set` replaces the banner, it never adds one"))
    key_head = re.compile(rf"^#+ .*\b{KEY_RE}\b")
    stacked = [line for _, line in prose(text) if key_head.match(line) and not L.BANNER_RE.match(line)]
    if stacked:
        out.append(Failure("G-D8", rel, f"{len(stacked)} headings carry a session key (the first: {stacked[0].strip()!r}): session history in the orientation note", "move it to the ledger, or into the one banner; the orientation note is replaced, not stacked"))
    b = L.find_banner(text)
    if b is not None:
        lead = re.compile(rf"^\s*(?:(?:[-*+]|\d+\.)\s+\**|\*\*)\s*{KEY_RE}\b")  # a bullet or bold lead, not a wrapped line
        stacked = [ln for ln in b.text.split("\n") if lead.match(ln)]
        if stacked:
            out.append(Failure("G-D8", rel, f"{len(stacked)} banner lines start with a session key (the first: {stacked[0].strip()[:60]!r}): a stacked banner", "rewrite the banner as what is true now, under its one key; history goes in the ledger"))
    return out


_NOTE_ID = r"[A-Z]+-[0-9]+"
# a closed item named as next (CE-115): `Next: CE-5`, `Next session (owner): CE-5, then CE-6`, `CE-5 next`, `CE-5 is next`
NEXT_LIST_RE = re.compile(rf"\bnext\b(?:\s+[a-z]+)?(?:\s*\([^)]*\))?\s*[:—–-]\s*(?P<ids>{_NOTE_ID}(?:\s*(?:,|\band\b|\bthen\b)\s*(?:\bthen\b\s*)?{_NOTE_ID})*)", re.IGNORECASE)
NEXT_AFTER_RE = re.compile(rf"(?<![\w-])(?P<id>{_NOTE_ID})\s+(?:is\s+)?\(?next\b", re.IGNORECASE)
# an answered question named as open: the line says it is still to be raised, answered or waited on
OPEN_WORDS_RE = re.compile(r"\b(?:open|raise[sd]?|unanswered|pending|awaiting|waits?\s+(?:on|for)|outstanding)\b", re.IGNORECASE)
ANSWERED_RE = re.compile(r"\banswered\b", re.IGNORECASE)


def stale_rest(e: Engine, rel: str, text: str) -> list[Failure]:
    """G-D8 on the orientation note outside its banner (CE-115): `banner set` replaces the banner
    and nothing rewrites the rest, so the rest goes stale. A line there that names a closed task
    as next (`Next: CE-5`, `Next session (owner): CE-5, then CE-6`, `CE-5 next`) or an answered
    owner question as still open (the line says open, raise, unanswered, pending, awaiting, waits on
    or outstanding, and not `answered`) is red.

    Not checked: the banner (G-W14 reads its closed items), other wordings of "next"
    or "open" (the wording is free text: this is a tripwire, not a parser), blockquotes and
    `*HISTORY —*` lines (history), and ids of kinds off the board."""
    task, question = e.w.task, e.w.question
    closed = {r.id: r.kind.name for r in e.board_heads() if r.doc.get("state") == "closed" and r.kind.name in (task, question)}
    if not closed:
        return []
    banner = L.find_banner(text)
    span = (text[: banner.start].count("\n") + 1, text[: banner.end].count("\n")) if banner else (0, -1)
    out: list[Failure] = []
    for n, line in prose(text, history=True):
        if span[0] <= n <= span[1]:
            continue
        flat = line.replace("*", "").replace("`", "")
        named = {i for m in NEXT_LIST_RE.finditer(flat) for i in re.findall(_NOTE_ID, m["ids"])}
        named |= {m["id"] for m in NEXT_AFTER_RE.finditer(flat)}
        for rid in sorted(named, key=key_order_id):
            if closed.get(rid) == task:
                out.append(Failure("G-D8", rel, f"line {n}: names {rid} as next, but {rid} is closed",
                                   "rewrite the line as what is true now (the board is `task list`), or drop it: the orientation note is replaced, not kept"))
        if OPEN_WORDS_RE.search(flat) and not ANSWERED_RE.search(flat):
            for rid in sorted({m for m in re.findall(rf"(?<![\w-]){_NOTE_ID}(?![\w-])", flat) if closed.get(m) == question}, key=key_order_id):
                out.append(Failure("G-D8", rel, f"line {n}: names {rid} as open, but {rid} was answered",
                                   f"rewrite the line as what is true now (`task show {rid}` gives the answer and its decision), or drop it"))
    return out


# -- G-W14 a banner names no closed board item ------------------------------------------

BANNER_CITE_REMEDY = (
    "drop the line, or rewrite it without the id (cite the decision that holds the rule instead): the banner keeps "
    "durable lines only, and orient shows the board; write it with `banner set --seen <hash from banner show> "
    "--file <banner.md>` or the close's `--banner-file` (procedures § Clean close, step 3)"
)
BANNER_ID_RE = re.compile(r"\b[A-Z]+-\d+\b")  # working.py::ID_RE, the form `parked_deps` reads


def banner_closed_cites(e: Engine, text: str) -> list[tuple[int, list[tuple[str, str]]]]:
    """G-W14 (CE-324, DEC-444): for each line of a banner ``text`` (1-based), the ``(id, state)`` pairs
    it names that are not open, in order of first appearance. Only ids of a `[working] board`, baton or
    pause kind count; decisions, stories and the like cited as provenance never do, and nor does an open
    item. An id is read against this repo's own kinds and records: a prefix no kind has, or an id with no
    record, is skipped. [] while `[guards] off` names G-W14.

    Not checked: an id range (`IV-1..IV-22` reads its two ends), an alias (an old id), an id of another
    repo whose prefix this one also uses and whose number exists here (read as the local item)."""
    cfg = e.store.config
    if "G-W14" in cfg.guards.off:
        return []
    kinds = {k for k in (*e.w.board, e.w.baton, e.w.pause) if k}
    out: list[tuple[int, list[tuple[str, str]]]] = []
    for n, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        hits: list[tuple[str, str]] = []
        for rid in dict.fromkeys(BANNER_ID_RE.findall(line)):
            try:
                if cfg.kind_for_id(rid).name not in kinds:
                    continue
                state = e.store.get(rid).doc.get("state")
            except Refusal:
                continue
            if state != "open":
                hits.append((rid, str(state)))
        if hits:
            out.append((n, hits))
    return out


def banner_cites(e: Engine) -> list[Failure]:
    """G-W14 on the stored banner: one failure per banner line naming a closed task, question, baton or
    pause, with its line number in the orientation note. Silent without `[working] handoff` or a banner."""
    if not e.w.handoff:
        return []
    path = e.root / e.w.handoff
    if not path.exists():
        return []
    note = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    b = L.find_banner(note)
    if b is None:
        return []
    section = note[b.start : b.end]
    first = note[: b.start].count("\n") + 1 + section[: max(section.find(b.text), 0)].count("\n")  # the file line of banner line 1
    return [
        Failure("G-W14", e.w.handoff, f"line {first + k - 1}: names {', '.join(f'{i} ({s})' for i, s in hits)}: a banner holds no board state", BANNER_CITE_REMEDY)
        for k, hits in banner_closed_cites(e, b.text)
    ]


# -- G-W15 a task-shaped line outside the board names its task ----------------------------

_TODO = r"(?P<mark>TODO|FIXME|XXX)\b"
# code: the marker straight after a comment leader (or a block comment's `*`); `%` and `;` lead a comment only in
# the languages of the file extensions below, since elsewhere they are operators
_TODO_LEADERS = r"#|//|/\*|<!--|--|\"\"\"|\'\'\'|^\s*\*"
TODO_LEADER_OF = {
    "%": frozenset(".tex .sty .cls .bib .m .erl .hrl .pro .prolog".split()),
    ";": frozenset(".asm .s .nasm .ini .cfg .inf .reg .clj .cljs .cljc .edn .el .lisp .lsp .cl .scm .ss .rkt .ahk .iss .nsi".split()),
}


def todo_code_re(rel: str) -> re.Pattern[str]:
    """The marker-comment pattern for a file, by its extension."""
    own = "".join(f"|{lead}" for lead, exts in TODO_LEADER_OF.items() if PurePosixPath(rel).suffix.lower() in exts)
    return re.compile(rf"(?:{_TODO_LEADERS}{own})[\s*!#/\-]*{_TODO}")


# markdown: the marker leading a line, a list item or an HTML comment, then `:` or `(`
TODO_MD_RE = re.compile(rf"(?:^|<!--)[\s>*+\-\d.)\[\]]*{_TODO}\**\s*[:(]")
OWED_HEAD_RE = re.compile(r"^(?:still owed|owed|to[- ]?dos?|backlog|roadmap)\b", re.IGNORECASE)
TOP_ITEM_RE = re.compile(r"^ ?(?:[-*+]|\d+[.)])\s+(?P<text>.*)")
NOTHING_RE = re.compile(r"^\W*(?:none|nothing)\b", re.IGNORECASE)
OLD_ID = r"[A-Za-z]+-?[0-9]+[a-z]?"  # an id, or an alias shaped like one (`T-12`, `Q8`); a bare rank (`7`, `1h`) is not read
TODO_REMEDY = ("file it (`task new`) and name its id on the line (`TODO(<id>): ...`), or delete the line if the work is "
               "done or dropped: the board is the one task list")


def owed_items(text: str) -> Iterator[tuple[int, str]]:
    """(line, text with its wrapped lines) of each top-level list item under a heading that names owed work."""
    level, item = 0, None
    for n, line in prose(text, history=True):
        if h := HEADING_RE.match(line):
            if item:
                yield item
            item = None
            if not (level and len(h[1]) > level):  # a deeper heading stays inside the owed section
                level = len(h[1]) if OWED_HEAD_RE.match(_plain(h[2])) else 0
        elif level:
            if m := TOP_ITEM_RE.match(line):
                if item:
                    yield item
                item = (n, m["text"])
            elif item and line.strip():
                item = (item[0], f"{item[1]} {line.strip()}")
    if item:
        yield item


def task_lines(rel: str, text: str) -> Iterator[tuple[int, str, str]]:
    """(line, what it is, its text) for each task-shaped line of a file."""
    if not rel.endswith(".md"):
        code = todo_code_re(rel)
        for n, line in enumerate(text.split("\n"), 1):
            if m := code.search(line):
                yield n, f"a {m['mark']} comment", line
        return
    seen = set()
    for n, item in owed_items(text):
        seen.add(n)
        if not NOTHING_RE.match(item):
            yield n, "an owed item", item
    for n, line in prose(text, history=True):
        if n not in seen and (m := TODO_MD_RE.search(line)):
            yield n, f"a {m['mark']} line", line


def _carried_ids(e: Engine) -> dict[str, bool]:
    """Every board item, baton and pause id, and each alias shaped like an id -> whether it is open.
    Read from `state`: a finished baton or pause carries no `status: deprecated`."""
    st = e.store
    ids: dict[str, bool] = {}
    for name in {k for k in (*e.w.board, e.w.baton, e.w.pause) if k}:
        kind = st.config.kind(name)
        for p in st._files(kind):
            if rid := st._id_of(kind, p):
                try:
                    ids[rid] = okf.read_head(p).get("state") == "open"
                except Exception:
                    continue  # the schema check reports an unreadable record
    own = set(ids)
    for a, rids in st.alias_map().items():
        hit = [r for r in rids if r in own]
        if hit and a not in own and re.fullmatch(OLD_ID, a):
            ids[a] = any(ids[r] for r in hit)
    return ids


def untracked_todos(e: Engine) -> list[Failure]:
    """G-W15 (CE-341, DEC-459): in the paths `[guards] todos` lists, a task-shaped line names an open
    board item, baton or pause, by id or old id: a marker comment in code; in a `.md`, a marker line or
    a list item under an owed-work heading. A listed path holding no file git lists is red too, so
    none is silently unchecked. Off while the list is empty.

    Not checked: a directory outside git (files come from git's list); ignored files; a marker inside a
    comment's sentence, on a bare docstring line or in lower case; `- [ ]` boxes; owed work in paragraphs
    or under other headings; whether the named task is the right one; a rank or slug alias; another
    repo's id that matches a local one. A code string holding a comment leader and a marker reads as a
    comment."""
    paths = e.store.config.guards.todos
    if not paths:
        return []
    out = [Failure("G-W15", CONFIG_NAME, f"[guards] todos names {p}, which does not exist", "fix the path, or drop it from [guards] todos")
           for p in paths if not (e.root / p).exists()]
    try:
        listed = GATE.files(e.root)
    except Refusal:
        return out
    out += [Failure("G-W15", CONFIG_NAME, f"[guards] todos names {p}, which holds no file git lists, so nothing there is checked", "write it from the repo root (`.` is the whole repo), or drop it from [guards] todos")
            for p in paths if (e.root / p).exists() and not any(_under(rel, (p,)) for rel in listed)]
    ids: dict[str, bool] | None = None
    for rel in listed:
        if not _under(rel, paths) or not (e.root / rel).is_file():
            continue
        text = _text(e.root / rel)
        if "\0" in text:
            continue  # binary
        for n, what, line in task_lines(rel, text):
            if ids is None:
                ids = _carried_ids(e)
            named = [i for i in dict.fromkeys(re.findall(rf"(?<![\w-]){OLD_ID}(?![\w-])", line)) if i in ids]
            if not any(ids[i] for i in named):
                why = f"names only {', '.join(named)}, closed" if named else "names no task"
                out.append(Failure("G-W15", rel, f"line {n}: {what} {why}", TODO_REMEDY))
    return out


# -- G-D9 provenance on tuned values -----------------------------------------------------


@dataclass
class Tuned:
    line: int
    key: str
    problem: str = ""


def provenance_problems(text: str) -> list[Tuned]:
    """Every number a context.toml text assigns (inline tables included), and what is wrong with
    the provenance note on its line."""
    out: list[Tuned] = []
    for n, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        code, _, note = STRING_RE.sub('""', line).partition("#")
        for key in NUMBER_KEY_RE.findall(code):
            t = Tuned(n, key)
            if not PROVENANCE_RE.search(note):
                t.problem = "has no `provenance: MEASURED` or `provenance: JUDGEMENT` note"
            elif not re.search(r"wrong if|wrong as above", note):
                t.problem = "says nothing about what would make it wrong (`wrong if ...`)"
            elif re.search(r"\bexample", note, re.IGNORECASE):
                t.problem = "cites an example as its provenance: a spec example is not a measurement or a judgement"
            out.append(t)
    return out


def provenance(e: Engine) -> list[Failure]:
    """G-D9: every number in context.toml (a cap, a budget, a window, a timeout) carries, on its
    own line, `provenance: MEASURED` or `provenance: JUDGEMENT`, the method, and `wrong if ...`
    (`wrong as above` for a run of lines); a note citing an example is refused (§8.0).

    Not checked: whether the note is true, values the file leaves at the engine default (the
    kit's template carries their provenance), and non-numeric settings."""
    path = e.root / CONFIG_NAME
    if not path.is_file():
        return []
    return [
        Failure("G-D9", CONFIG_NAME, f"`{t.key}` (line {t.line}) {t.problem}", "add `# provenance: MEASURED <date, method>` or `JUDGEMENT <why>`, then `; wrong if <what would show it is wrong>`")
        for t in provenance_problems(_text(path))
        if t.problem
    ]


# -- G-W7 tool-owned frontmatter ---------------------------------------------------------

UNPARSEABLE = "do not parse as JSON"  # G-W7's op log parse failure; working.py::_unparseable_oplog matches it


def tool_owned(e: Engine) -> list[Failure]:
    """G-W7 on the stored files: every session-keyed tool-owned key of a board item (`moved`, `updated`,
    `closed`, `last_asked`) names the session of the newest logged operation that wrote it (or
    the value that line's `as` records for it: housekeeping stamping `last_asked`, CE-6, or an
    import keeping a legacy board's history, CE-178); a
    value no operation wrote must be older than the op log's first entry (written before the
    engine ran the board). Every op log line parses, and a line's `lane` (CE-126), where it has
    one, is a lane id (`store.LANE_RE`): the engine writes none other, and a commit reads any
    other value as the coordinator's.

    Not checked: the values of `state`, `pri` and `deps` (the log records which keys changed,
    not their values; `task set` refuses them at write time), and keys of kinds off the board."""
    if not e.w.board:
        return []
    ops = _ops(e)
    out: list[Failure] = []
    log_rel = e.store.config.oplog
    bad = [n for n, op in ops if not isinstance(op, dict)]
    if bad:
        out.append(Failure("G-W7", log_rel, f"{len(bad)} lines {UNPARSEABLE} (the first: line {bad[0]})",
                           "a line HEAD has: restore it from git; a line HEAD lacks (a write cut short, a hand edit): repair it "
                           "by hand, or redo the operation that wrote it and delete the line; the op log is written only by the engine"))
    lanes = [n for n, op in ops if isinstance(op, dict) and "lane" in op
             and not (isinstance(op["lane"], str) and LANE_RE.fullmatch(op["lane"]))]
    if lanes:
        k = len(lanes)
        out.append(Failure("G-W7", log_rel, f"{k} op line{'s' if k != 1 else ''} carr{'y' if k != 1 else 'ies'} a `lane` that is not a lane id "
                           f"like CE-126 (the first: line {lanes[0]})",
                           "the engine writes `lane` only from CE_AGENT, checked: a line HEAD has: restore it from git; one HEAD lacks: "
                           "repair the value by hand, or drop the key (the line is then the coordinator's)"))
    good = [op for _, op in ops if isinstance(op, dict)]
    first = min((str(op.get("session")) for op in good if op.get("session")), key=key_order, default=None)
    newest: dict[tuple[str, str], dict] = {}
    for op in good:
        for k in op.get("fields") or ():
            if k in SESSION_OWNED:
                newest[(str(op.get("id")), k)] = op
    for r in e.board_heads():
        rel = r.path.relative_to(e.root).as_posix()
        for k in SESSION_OWNED:
            v = r.doc.get(k)
            if v in (None, ""):
                continue
            v = str(v)
            op = newest.get((r.id, k))
            if op is not None:
                stamped = op.get("as") if isinstance(op.get("as"), dict) else {}
                want = str(stamped.get(k) or op.get("session"))  # `as`: housekeeping stamped another session's key (CE-6), or an import kept a legacy value (CE-178)
                if v != want:
                    said = f"stamped {want}" if stamped.get(k) else f"was in session {op.get('session')}"
                    out.append(Failure("G-W7", rel, f"`{k}: {v}`, but the newest operation that wrote it ({op.get('op')}, {op.get('at', '?')}) {said}", f"restore `{k}` from git: {k} is changed only by an operation (docs/runbooks/manual-mode/common.md)"))
            elif first is None or not re.fullmatch(KEY_RE, v) or key_order(v) >= key_order(first):
                out.append(Failure("G-W7", rel, f"`{k}: {v}`, but no logged operation wrote it", f"restore `{k}` from git, or redo the change with the operation that owns it"))
    return out


def op_records(e: Engine) -> list[Failure]:
    """G-W7 on the op log's records (CE-54, INV-44): every op line that wrote a record of a
    configured kind (its `id` in a kind's series) names, in `path`, a file that is in the tree. The
    engine commits an op line with the files it names, but a by-hand commit can carry the op log
    alone, and then a clean checkout holds a write whose record is not there. One failure per
    missing path, naming its first line.

    Not checked: op lines of what is not a record (the banner, the ledger, an index, the register:
    their files are routes, G-R1's), a `doc.archive` line (it names the path it moved away from),
    whether the file at the path is the record the line names (ids are in file names, G-D2), and a
    record committed later than its op line (a commit's own state: `context-engine commit` takes
    them together)."""
    st = e.store
    seen: dict[str, tuple[int, dict, int]] = {}
    for n, op in _ops(e):
        if not isinstance(op, dict) or op.get("op") == "doc.archive":
            continue
        rids = [str(i) for i in op["ids"]] if isinstance(op.get("ids"), list) else [str(op.get("id") or "")]  # a line for several records names each (CE-187)
        if not any(k.id_re.match(rid) for k in st.config.kinds.values() for rid in rids):
            continue
        for rel in op_paths(op):
            if rel in seen:
                first, line, count = seen[rel]
                seen[rel] = (first, line, count + 1)
            elif not (e.root / rel).is_file():
                seen[rel] = (n, op, 1)
    return [
        Failure("G-W7", st.config.oplog,
                f"line {n} ({op.get('op')} {op.get('id')}, session {op.get('session')})" + (f" and {count - 1} more name" if count > 1 else " names") + f" {rel}, which is not in the tree: the op line was committed without the record it wrote",
                f"restore {rel} from the working copy or commit that has it and commit it by path with its op line (docs/runbooks/manual-mode/commit.md); never delete an op line")
        for rel, (n, op, count) in seen.items()
    ]


# -- G-W9 mechanical closes ---------------------------------------------------------------

CLOSE_EVIDENCE_RE = re.compile(
    r"^- (?P<session>\S+) \(.*?\): closed: (?:done in (?P<sha>[0-9a-f]{7,40}) \(its `Closes: (?P<id>[^`]+)` trailer"
    r"|closed in session (?P<key>\S+) \(its ledger entry)", re.MULTILINE)


LOG_CLOSE_OR_REOPEN_RE = re.compile(r"^- (?P<session>\S+) \(.*?\): (?P<what>closed|reopened): ", re.MULTILINE)


def ledger_close_outweighed(log: str, rid: str, key: str) -> str:
    """Why session ``key``'s ledger entry naming ``rid`` closed is no evidence for closing it now,
    read from ``log``, the item's log before that close: its log has a close from session ``key``
    (it was closed then, and is open again, so it was reopened since), or a reopen from a later
    session. A reopen outweighs the old rows, as it outweighs an old trailer. '' when neither."""
    for m in LOG_CLOSE_OR_REOPEN_RE.finditer(log):
        if m["what"] == "closed" and m["session"] == key:
            return f"{rid}'s log has a close from session {key}: it was closed then, and has been reopened since"
        if m["what"] == "reopened" and key_order(m["session"]) > key_order(key):
            return f"{rid} was reopened in session {m['session']}, after session {key}"
    return ""


def mechanical_closes(e: Engine) -> list[Failure]:
    """G-W9 on the stored files (CE-6, AC-165, DEC-129): every mechanical `close` op line's item has a
    close line in its `## Log` from that session citing its evidence, as `hk close` writes it,
    and the evidence holds: the commit is in HEAD's history and its `Closes:` trailers, as git
    reads them, name the item, or the ledger entry's `rows:` names it closed and the item's log
    before that close shows no reopen since (`ledger_close_outweighed`). One failure per close
    line.

    A cited commit git does not know fails in a full clone; in a shallow one (a `--depth` clone; CI
    fetches full history, AC-180), or with no git at all, its citation is trusted, as G-W7 trusts the op log.

    Not checked: a commit a shallow clone does not have; a close line edited by hand to cite other evidence
    (that is a body edit G-W7 does not see); whether the work is really done."""
    if not e.w.board:
        return []
    heads = {r.id: r for r in e.board_heads()}
    led = None
    shallow: bool | None = None  # asked of git once, the first time a cited commit is not found
    out: list[Failure] = []
    for _, op in _ops(e):
        if not isinstance(op, dict) or op.get("op") != "close" or op.get("mechanical") is not True:
            continue
        rid, who = str(op.get("id")), str(op.get("session"))
        r = heads.get(rid)
        if r is None:
            continue  # gone from the board: G-W7's op_records names a missing file
        rel = r.path.relative_to(e.root).as_posix()
        ok, why = False, f"its ## Log has no close line from session {who} citing a commit's `Closes: {rid}` trailer or a ledger entry"
        body = okf.parse(r.path.read_bytes().decode("utf-8", errors="replace")).body  # heads carry no body
        for m in CLOSE_EVIDENCE_RE.finditer(body):
            if m["session"] != who:
                continue
            if m["sha"]:
                if m["id"] != rid:
                    why = f"its close cites `Closes: {m['id']}`, not {rid}"
                    continue
                said = L._git(e.root, "log", "-1", "--format=%(trailers:key=Closes,valueonly,separator=%x2C)", m["sha"], "--")
                if said is None and shallow is None:
                    shallow = (L._git(e.root, "rev-parse", "--is-shallow-repository") or "").strip() != "false"
                if said is None and not shallow:
                    why = f"its close cites {m['sha']}, which git does not know in this full clone"
                    continue
                if said is not None and L._git(e.root, "merge-base", "--is-ancestor", m["sha"], "HEAD") is None:
                    # a commit git has, shallow clone or not, is reachable from HEAD if it is in its history
                    why = f"its close cites {m['sha']}, which is not in HEAD's history"
                    continue
                if said is None or rid in [x.strip() for x in said.replace("\n", ",").split(",")]:
                    ok = True  # None in a shallow clone, or with no git: the commit may be cut off, so its citation is trusted
                    break
                why = f"its close cites {m['sha']}, whose trailers do not carry `Closes: {rid}`"
            else:
                led = led if led is not None else (L.parse_ledger((e.root / e.w.ledger).read_bytes().decode("utf-8")) if e.w.ledger and (e.root / e.w.ledger).is_file() else L.parse_ledger(L.EMPTY_LEDGER))
                entry = led.get(m["key"])
                if entry is not None and entry.kind != "open" and L.closed_in_rows(entry.field("rows") or "", rid):
                    outweighed = ledger_close_outweighed(body[:m.start()], rid, m["key"])
                    if not outweighed:
                        ok = True
                        break
                    why = f"its close cites the ledger entry {m['key']}, but {outweighed}"
                    continue
                why = f"its close cites the ledger entry {m['key']}, whose `rows:` does not name {rid} closed"
        if not ok:
            out.append(Failure("G-W9", rel, f"{rid} was closed mechanically in session {who}, but {why}",
                               f"a mechanical close needs evidence (FRAMEWORK §6.11): reopen it (`task reopen {rid}`), then close it with `hk close {rid} --commit <sha>` on a commit carrying `Closes: {rid}`, or with `task close` as a session's own judgement"))
    return out


# -- G-D12 framework coverage ------------------------------------------------------------

# What G-D12 extracts from the spec, each class with its floor: fewer than the floor means the
# spec's format changed under the pattern, so the class is red rather than silently unchecked.
# Floors: provenance: JUDGEMENT, CE-30 (components, procedures, G-ids), CE-164 + DEC-283 (operations); wrong if the spec is trimmed below them on purpose.
COMPONENT_SECTION_RE = re.compile(r"^##\s+2\.\s")  # §2 "The components at a glance": its table
COMPONENT_RE = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*\*\*(?P<name>[^*|]+?)\*\*")  # `| 1 | Intent | **Charter** |`
PROCEDURE_RE = re.compile(r"^###\s+(?P<num>5\.6|6\.\d+)\s+(?P<name>.+?)\s*$")  # `### 6.1 Session start`
GID_RE = re.compile(r"(?<![\w-])G-[A-Z]\d+(?!\w)")  # `G-D3`
OPERATION_SECTION_RE = re.compile(r"^###\s+8\.0\.2\s")  # §8.0.2 "Three entry points, one library": its operations
# A backticked `noun.verb` followed by `(` or the closing backtick (`hk.run`, `ask.answer(id, words)`);
# a verb that is a file extension makes a file name (`gate.md`), not an operation.
OPERATION_RE = re.compile(r"`(?P<name>[a-z]+\.(?!(?:md|toml|json|ya?ml|py|txt)`)[a-z_]+)(?=[(`])")
COVERAGE_FLOORS = {"component": 20, "procedure": 10, "G-id": 30, "operation": 30}
MAP_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})([a-z]*)")
# Where a coverage map's table owns each class: (the headers, any one of which marks the table; the
# header of the column holding the key). A component row's `§` cell is not a procedure, nor is a
# guard row's. `Ritual` is the procedures' old name (DEC-39): frozen maps keep it, new maps say
# `Procedure`, and both count.
MAP_COLUMNS = {"component": (("Component",), "Component"), "procedure": (("Procedure", "Ritual"), "§"), "G-id": (("Guard",), "Guard"),
               "operation": (("Operation",), "Operation")}
# A §2 component's earlier names (DEC-39), so a frozen map's row under the old name still owns it.
COMPONENT_ALIASES = {
    "Residual-risk register": ("Invariants",),
    "Non-functional requirements (NFRs)": ("Law / NFRs",),
    "Non-functional requirements": ("Law / NFRs",),
}


@dataclass(frozen=True)
class Owned:
    """One thing the spec names that something must own: its class, its key, and how to name it."""

    cls: str
    key: str  # a component's name, `§6.4`, `G-D3`, or an operation's `hk.run`
    label: str
    name: str = ""  # a procedure's heading text, `Session start`

    def names(self) -> tuple[str, ...]:
        """The key, then a component's earlier names (`COMPONENT_ALIASES`), or an operation's
        registered name (`hk_run`, as its MCP tool is named)."""
        if self.cls == "component":
            return (self.key, *COMPONENT_ALIASES.get(self.key, ()))
        if self.cls == "operation":
            return (self.key, self.key.replace(".", "_"))
        return (self.key,)

    def in_cell(self, cell: str) -> bool:
        """A map row names it: the cell is the key or an earlier name (a component's cell may add a
        parenthesis)."""
        return any(cell == n or (self.cls == "component" and cell.startswith(n + " (")) for n in self.names())

    def in_text(self, text: str) -> bool:
        """A board item names it: the key or an earlier name as a word (`§6.1` is not `§6.13`;
        `G-D1` is not `G-D10`)."""
        return any(re.search(rf"(?<![\w-]){re.escape(n)}(?!\w|\.\d)", text) is not None for n in self.names())


def spec_items(text: str) -> dict[str, list[Owned]]:
    """Every component (§2's table), procedure (§5.6 and §6.n headings), G-id and operation
    (§8.0.2's backticked `noun.verb` names, `OPERATION_RE`) the spec names, by class, outside
    fenced code; each key once, in order of first appearance. An operation §8.0.2 writes bare
    (`list`, `.set`) is not extracted."""
    out: dict[str, list[Owned]] = {c: [] for c in COVERAGE_FLOORS}
    seen: set[tuple[str, str]] = set()

    def add(item: Owned) -> None:
        if (item.cls, item.key) not in seen:
            seen.add((item.cls, item.key))
            out[item.cls].append(item)

    section = ops_section = False
    for _, line in prose(text):
        h = HEADING_RE.match(line)
        if h and len(h.group(1)) <= 2:
            section = bool(COMPONENT_SECTION_RE.match(line))
        if h and len(h.group(1)) <= 3:
            ops_section = bool(OPERATION_SECTION_RE.match(line))
        if ops_section:
            for m in OPERATION_RE.finditer(line):
                add(Owned("operation", m["name"], f"operation {m['name']}"))
        m = COMPONENT_RE.match(line)
        if section and m:
            name = m["name"].strip()
            add(Owned("component", name, f"component {name!r} (§2)"))
        m = PROCEDURE_RE.match(line)
        if m:
            add(Owned("procedure", f"§{m['num']}", f"procedure §{m['num']} {m['name']!r}", m["name"]))
        for gid in GID_RE.findall(line):
            add(Owned("G-id", gid, f"guard {gid}"))
    return out


def _registered(key: str) -> bool:
    """An operation the engine carries: its name, the dot as an underscore, is in `ops.OPS`
    (imported here, since ops imports this module)."""
    from .ops import OPS

    return key.replace(".", "_") in OPS


def coverage_maps(root: Path, pattern: str) -> tuple[list[Path], list[Path]]:
    """(the maps the repo-relative glob matches, newest first by the date and session letters in
    the file name, ordered as session keys are (`z` before `aa`); the matches with no date in
    their name)."""
    dated, undated = [], []
    for p in root.glob(pattern):
        if p.is_file():
            (dated if MAP_DATE_RE.search(p.name) else undated).append(p)
    dated.sort(key=lambda p: (key_order("".join(MAP_DATE_RE.search(p.name).groups())), p.name), reverse=True)
    return dated, sorted(undated)


def map_cells(text: str) -> dict[str, set[str]]:
    """By class, the stripped cells of a coverage map's tables that can own it: in each table
    whose header row has one of the class's marking headers, the cells under its key column
    (`MAP_COLUMNS`)."""
    return {cls: set(rows) for cls, rows in map_rows(text).items()}


def map_rows(text: str) -> dict[str, dict[str, dict[str, str]]]:
    """By class, each row of a coverage map's tables that can own it (`map_cells`), keyed by its
    cell under the class's key column, as {header: cell}; the first row wins a repeated key."""
    out: dict[str, dict[str, dict[str, str]]] = {c: {} for c in MAP_COLUMNS}
    header: list[str] | None = None
    last = -2
    for n, line in prose(text):
        row = line.strip()
        if not row.startswith("|") or n != last + 1:
            header = None
        last = n
        if not row.startswith("|"):
            continue
        cells = [c.strip() for c in row.strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if all(set(c) <= set("-: ") for c in cells):  # the |---| separator
            continue
        for cls, (marks, column) in MAP_COLUMNS.items():
            if any(m in header for m in marks) and column in header and header.index(column) < len(cells):
                out[cls].setdefault(cells[header.index(column)], dict(zip(header, cells)))
    return out


def coverage(e: Engine) -> list[Failure]:
    """G-D12: every component (§2's table), procedure (§5.6, §6.n headings), G-id and operation
    (§8.0.2's backticked `noun.verb` names) the spec (`[guards] coverage_spec`) names is owned:
    an operation the engine registers (`ops.OPS`, the dot as an underscore) owns itself; else a
    table row of the newest coverage map (`[guards] coverage_maps`, a repo-relative glob; newest
    by the date and session letters in the file name) names it in its class's key column
    (`MAP_COLUMNS`: `Component`; `§` in a table with a `Procedure` or `Ritual` column; `Guard`;
    `Operation`), or a board item, open or closed, names it; a component's earlier name
    (`COMPONENT_ALIASES`) counts as its name, and an operation's registered name (`hk_run`) as
    its. Red when a class extracts fewer than its floor (`COVERAGE_FLOORS`), so a reworded format
    cannot pass by finding nothing; when only one of the two keys is set; when the spec is
    missing; when the glob is not repo-relative or matches nothing; and when a matching map has
    no date in its name.

    Not checked: whether a board item's mention is ownership or a passing reference (a
    judgement; the map's one-class-per-table layout carries it), whether a map row's class is
    right, the rest of the spec (§3, §7 and §9 are context; operations only in §8.0.2, and not
    the ones it writes bare, `list` or `.set`), whether a registered operation does what the
    spec says, and maps other than the newest."""
    out, items, newest = coverage_sources(e)
    if out or items is None or newest is None:
        return out
    g = e.store.config.guards
    map_rel = newest.relative_to(e.root).as_posix()
    cells = map_cells(_text(newest))
    board = [_text(p) for p in sorted({p for k in e.w.board for p in e.store._files(e.store.config.kind(k))})]  # tasks and questions may share a directory
    for cls in COVERAGE_FLOORS:
        for item in items[cls]:
            if cls == "operation" and _registered(item.key):
                continue
            if not any(item.in_cell(c) for c in cells[cls]) and not any(item.in_text(t) for t in board):
                out.append(Failure("G-D12", g.coverage_spec, f"{item.label} is owned by no row of {map_rel} and named by no board item", f"file a board item that names {item.key} (`task new`), or write a new dated coverage map with a row for it; the map is frozen, never edit it"))
    return out


def coverage_sources(e: Engine) -> tuple[list[Failure], dict[str, list[Owned]] | None, Path | None]:
    """G-D12's checks of its own config, spec and maps (`coverage`), then what it reads: (the
    failures; the spec's items by class (components, procedures, G-ids, operations) and the newest
    map, both None unless there are no failures). Off (nothing, and no items) while neither key
    is set."""
    g = e.store.config.guards
    if not (g.coverage_spec or g.coverage_maps):
        return [], None, None
    off = 'or switch G-D12 off (`[guards] off = ["G-D12"]`, or unset both coverage_spec and coverage_maps)'
    if not (g.coverage_spec and g.coverage_maps):
        have, need = ("coverage_spec", "coverage_maps") if g.coverage_spec else ("coverage_maps", "coverage_spec")
        return [Failure("G-D12", CONFIG_NAME, f"[guards] sets {have} but not {need}", f"set {need} too, {off}")], None, None
    out: list[Failure] = []
    spec = e.root / g.coverage_spec
    if not spec.is_file():
        out.append(Failure("G-D12", CONFIG_NAME, f"[guards] coverage_spec names {g.coverage_spec}, which does not exist", f"fix the path, {off}"))
    glob = PureWindowsPath(g.coverage_maps)  # reads `/` and `\` alike: a root or a drive on either OS is an anchor
    if glob.anchor or ".." in glob.parts:
        out.append(Failure("G-D12", CONFIG_NAME, f"[guards] coverage_maps ({g.coverage_maps}) is not a glob relative to the repo root", f"make it repo-relative with no `..` (e.g. docs/evidence/framework-coverage-*.md), {off}"))
        return out, None, None
    maps, undated = coverage_maps(e.root, g.coverage_maps)
    for p in undated:
        out.append(Failure("G-D12", p.relative_to(e.root).as_posix(), "matches [guards] coverage_maps but has no date (YYYY-MM-DD) in its name, so the engine cannot tell which map is newest", "rename it with its date, or narrow the coverage_maps glob"))
    if not maps and not undated:
        out.append(Failure("G-D12", CONFIG_NAME, f"[guards] coverage_maps matches no file ({g.coverage_maps})", f"fix the glob, {off}"))
    if out:
        return out, None, None
    items = spec_items(_text(spec))
    for cls, floor in COVERAGE_FLOORS.items():
        if len(items[cls]) < floor:
            out.append(Failure("G-D12", g.coverage_spec, f"{len(items[cls])} {cls}s extracted, under the floor of {floor}: the spec's format no longer matches the pattern, so they would go unchecked", "the patterns and floors are the engine's (guards.py: COMPONENT_RE, PROCEDURE_RE, GID_RE, OPERATION_RE, COVERAGE_FLOORS) and fit FRAMEWORK.md's format: change them in the engine with a provenance note if FRAMEWORK changed on purpose; a repo whose spec they do not fit switches G-D12 off (`[guards] off = [\"G-D12\"]`, or unset both coverage_spec and coverage_maps)"))
    return (out, None, None) if out else ([], items, maps[0])



# -- the framework's build status (CE-141) --------------------------------------------------

# What `framework_status` says of each item G-D12 reads, in the order its rules are tried. Built
# from G-D12's own sources, so there is no second list to keep in step: the spec's items, the
# newest coverage map's rows, the board, the guard ids lint reports (`config.LINT_IDS`), the G-ids
# an operation enforces (`ENFORCED`) and the operations the engine registers (`ops.OPS`). It is
# printed on demand, never stored, so it cannot go stale.
STATUS_RULES = (
    ("built", "a guard `context-engine lint` reports or an operation enforces (`ENFORCED`), or an operation the engine registers, or the coverage map's row marks it `(built)` (an open item naming it is a refinement: listed in Board, not counted)"),
    ("deferred", "the coverage map's row says DEFERRED; its note is the row's reason, with what un-defers it"),
    ("prose-only", "the coverage map's row says PROSE-ONLY: a rule, no tool; its note is where the rule lives"),
    ("open work", "an open board item owns it: the map row's item, or one that names it"),
    ("done", "the board items that own it are all closed"),
    ("map only", "the map's row names no item this board holds, and no board item names it; its note is the row's class"),
    ("unowned", "no map row and no board item (G-D12 is red for it)"),
)
# G-ids no lint guard reports but an operation refuses or counts at write time: G-id -> (the
# operation's `file::symbol`, the tested criterion that pins it). `framework_status` reads them as
# built; tests/test_coverage_status.py checks every home resolves and every criterion is tested
# (DEC-285, CE-164).
ENFORCED = {
    "G-W8": ("working.py::Engine.session_close", "AC-11"),
    "G-W10": ("working.py::Engine.hk_run", "AC-177"),
}
STATUS_SHOWN = 5  # open items listed per row before `+n more`; provenance: JUDGEMENT, CE-141; wrong if a row's Board cell is routinely cut


@dataclass(frozen=True)
class ItemStatus:
    """One spec item's build status (`STATUS_RULES`), the board items behind it and a note."""

    item: Owned
    status: str
    board: str
    note: str


def _row_class(row: dict[str, str]) -> str:
    return row.get("Class", "").strip().upper()


def framework_status(e: Engine) -> tuple[str, dict[str, list[ItemStatus]]]:
    """(the newest coverage map's repo-relative path; by class, each component, procedure, G-id
    and operation the spec names with its build status; G-ids by letter and number, operations
    by name). The first of `STATUS_RULES` that holds decides: a G-id lint reports or an
    operation enforces (`ENFORCED`), or an operation the engine registers, is built; else the
    newest map's DEFERRED or PROSE-ONLY row says so (an open board item does not outrank it,
    DEC-286); else an open board item that owns it (the item the map row's class names, or any
    naming it as G-D12 reads a mention) makes it open work, unless the row's class carries `(built)`,
    which the map's word makes built whatever open item names it (an open refinement does not keep a
    built element open; the mark is checked before DEFERRED, and a row has one class); else a closed one makes it done; else
    a map row alone leaves it map only, and nothing at all unowned. Refused while G-D12's own
    config, spec or maps are off or broken (its failure is the reason). Built at read time and
    never stored, so it needs no guard that it is current (DEC-115).

    Not checked: whether a `(built)` mark is true (it is the map's word, as DEFERRED is), whether
    the row's home item is closed, whether a closed item built what it names (a close is the board's word, as
    G-D12 takes a mention as ownership), what an open item does with it (a passing mention reads
    as open work), whether a registered operation does what the spec says, the operations
    §8.0.2 writes bare (`list`, `.set`), and whether an old map row's class still holds (a later
    map replaces it)."""
    from .config import LINT_IDS

    out, items, newest = coverage_sources(e)
    if out:
        f = out[0]
        raise Refusal(f"G-D12 cannot read its sources: {f.path}: {f.message}", f.remedy)
    if items is None or newest is None:
        raise Refusal("[guards] names no coverage_spec and coverage_maps, so there is no spec or coverage map to read the status from",
                      'set both in [guards] of context.toml (G-D12), e.g. coverage_spec = "docs/framework/FRAMEWORK.md" and coverage_maps = "docs/evidence/framework-coverage-*.md"')
    ids = _board_ids(e)
    board = [(rid, ids[rid], text) for rid, text in _board_texts(e)]
    rows = map_rows(_text(newest))
    result: dict[str, list[ItemStatus]] = {}
    for cls, its in items.items():
        if cls == "G-id":
            its = sorted(its, key=lambda i: (i.key[2], int(i.key[3:])))
        elif cls == "operation":
            its = sorted(its, key=lambda i: i.key)
        result[cls] = [_item_status(i, rows[cls], board, ids, LINT_IDS) for i in its]
    return newest.relative_to(e.root).as_posix(), result


def _board_texts(e: Engine) -> list[tuple[str, str]]:
    """(id, text) of every board record, in file order; tasks and questions may share a directory."""
    st = e.store
    out = []
    for k in e.w.board:
        kind = st.config.kind(k)
        for p in st._files(kind):
            rid = st._id_of(kind, p)
            if rid:
                out.append((rid, _text(p)))
    return sorted(set(out), key=lambda t: _id_order(t[0]))


def _id_order(rid: str) -> tuple[str, int, str]:
    """`CE-9` before `CE-10`: the prefix, then the number."""
    prefix, _, n = rid.rpartition("-")
    return (prefix, int(n) if n.isdigit() else 0, rid)


def _some(ids: list[str]) -> str:
    """The first `STATUS_SHOWN` ids, then how many more."""
    more = len(ids) - STATUS_SHOWN
    return ", ".join(ids[:STATUS_SHOWN]) + (f" +{more} more" if more > 0 else "")


def _item_status(item: Owned, rows: dict[str, dict[str, str]], board: list[tuple[str, bool, str]], ids: dict[str, bool], lint_ids: tuple[str, ...]) -> ItemStatus:
    row = next((r for cell, r in rows.items() if item.in_cell(cell)), None)
    cls = _row_class(row) if row else ""
    home = next((m for m in re.findall(ID_FORM, cls) if m in ids), None)
    naming = [(rid, is_open) for rid, is_open, text in board if item.in_text(text)]
    open_ids = list(dict.fromkeys(([home] if home and ids[home] else []) + [rid for rid, o in naming if o]))
    closed_ids = list(dict.fromkeys(([home] if home and not ids[home] else []) + [rid for rid, o in naming if not o]))
    parts = [f"map: {home} ({'open' if ids[home] else 'closed'})"] if home else []
    if open_ids:
        parts.append("open: " + _some(open_ids))
    elif not home and closed_ids:
        parts.append("closed: " + _some(closed_ids))
    board_cell = "; ".join(parts) or "none"
    if item.cls == "G-id" and item.key in lint_ids:
        return ItemStatus(item, "built", board_cell, "lint reports it")
    if item.cls == "G-id" and item.key in ENFORCED:
        home, crit = ENFORCED[item.key]
        return ItemStatus(item, "built", board_cell, f"{home} enforces it ({crit})")
    if item.cls == "operation" and _registered(item.key):
        return ItemStatus(item, "built", board_cell, f"the engine registers it (`{item.key.replace('.', '_')}`)")
    if "(BUILT)" in cls:
        where = (row or {}).get("Home", "").strip()
        return ItemStatus(item, "built", board_cell, "the coverage map marks it built" + (f": {where}" if where and where.lower() != "none" else ""))
    if cls.startswith("DEFERRED"):
        return ItemStatus(item, "deferred", board_cell, (row or {}).get("Reason", ""))
    if cls.startswith("PROSE-ONLY"):
        return ItemStatus(item, "prose-only", board_cell, (row or {}).get("Home", ""))
    if open_ids:
        return ItemStatus(item, "open work", board_cell, "")
    if closed_ids:
        return ItemStatus(item, "done", board_cell, "")
    if row:
        return ItemStatus(item, "map only", board_cell, (row or {}).get("Class", ""))
    return ItemStatus(item, "unowned", board_cell, "")



STATUS_TABLES = (  # class -> (heading, its columns before Status)
    ("component", "Components (§2)", ("Component",)),
    ("procedure", "Procedures (§5.6, §6)", ("§", "Procedure")),
    ("G-id", "Guards (§8)", ("Guard",)),
    ("operation", "Operations (§8.0.2)", ("Operation",)),
)


def render_status(e: Engine) -> str:
    """`framework_status` as text: what it was generated from, the totals, the rules, then one
    markdown table per class, one row per item."""
    map_rel, by_cls = framework_status(e)
    spec = e.store.config.guards.coverage_spec
    names = [s for s, _ in STATUS_RULES]
    cell = lambda t: t.replace("|", r"\|")
    totals = []
    for cls, heading, _ in STATUS_TABLES:
        counts = {n: sum(1 for r in by_cls[cls] if r.status == n) for n in names}
        totals.append(f"{heading.split(' (')[0].lower()} {len(by_cls[cls])}: " + ", ".join(f"{n} {c}" for n, c in counts.items() if c))
    left = [r.item.key for cls, _, _ in STATUS_TABLES for r in by_cls[cls] if r.status in ("open work", "map only", "unowned")]
    out = [
        "# Framework build status",
        "",
        f"Generated by `context-engine coverage` from {spec}, the newest coverage map ({map_rel}), the board and the guard ids "
        "`context-engine lint` reports; printed on demand, never stored, so never stale.",
        "",
        "Totals: " + "; ".join(totals) + ".",
        "",
        f"Not yet built, deferred or prose-only ({len(left)}): " + (", ".join(left) if left else "none"),
        "",
        "Each item's status is the first of these that holds:",
        *(f"- **{n}**: {why}" for n, why in STATUS_RULES),
    ]
    for cls, heading, cols in STATUS_TABLES:
        out += ["", f"## {heading}", "", "| " + " | ".join((*cols, "Status", "Board", "Note")) + " |", "|" + "---|" * (len(cols) + 3)]
        for r in by_cls[cls]:
            lead = (r.item.key, r.item.name) if cls == "procedure" else (r.item.key,)
            out.append("| " + " | ".join(cell(c) for c in (*lead, r.status, r.board, r.note)) + " |")
    return "\n".join(out) + "\n"


# -- the correctness chain: G-I1, G-I2, G-T1, G-T2, G-T6 (CE-25) --------------------------

ID_FORM = r"[A-Z]+-[1-9][0-9]*"  # every id the framework mints: a capital prefix, a dash, a number (FRAMEWORK P3)
# An id in the stored files is read verbatim, so one stamped before a repo took up the form (`ADR-0007`)
# still resolves (P3); the store's ids are `prefix-digits` too (config.py::Kind.id_re).
READ_FORM = r"[A-Z]+-[0-9]+"
ID_RE = re.compile(rf"(?<![\w-]){READ_FORM}(?![\w-])")
ROW_ID_RE = re.compile(READ_FORM)  # a criterion row's whole first cell (criteria_rows; working.py::Engine._criterion_ids reads it too)
PIPE_RE = re.compile(r"(?<!\\)\|")  # a cell boundary; a GFM-escaped `\|` stays inside its cell
GOAL_RE = re.compile(r"(?:GOAL-|G-?)([1-9][0-9]*)")  # `GOAL-3` (the standard prefix, P3), `G-3`, and the legacy `G3` of records written before the standard id form: one goal, by number (DEC-232)
CHARTER_FORM = re.compile(r"(?:GOAL|G)-[1-9][0-9]*")  # how a charter row writes a goal id: `GOAL-3`, or `G-3` in a charter that uses G-n
STORY_STATUSES = ("live", "unspecified", "unconfirmed", "retired")  # FRAMEWORK §3.2
CRITERION_STATUSES = ("planned", "tested", "manual", "deviates", "retired")  # FRAMEWORK §3.3
CLAIMED = ("tested", "manual")  # the statuses G-T2 requires a claim for
AGENT_ACTOR_RE = re.compile(r"agent \([^()]*reconstructed from .+\)")
STORY_ACTOR_RE = re.compile(rf"owner|human:\S+|{AGENT_ACTOR_RE.pattern}")  # FRAMEWORK §3.2
STATEMENT_ACTOR_RE = re.compile(r"agent \(.+\)")  # who wrote a story's statement where the owner's words are kept apart (CE-349, FRAMEWORK §3.2)
NOT_IDEAS = ("", "true", "false", "yes", "no")  # what `invented` may not be: it states an idea, not a flag
RETIRE_BY_RE = re.compile(r"owner|human:\S+|agent")  # whose call a `record retire` is (FRAMEWORK §3.2)
RETIRE_KEYS = ("supersedes", "superseded_by")  # a story's links: only `record retire` writes them
CONFIRM_BY_RE = re.compile(r"owner|human:\S+")  # whose words a `record confirm` records: never an agent's (FRAMEWORK §3.2)
CONFIRMED = ("live", "unspecified")  # what `record confirm` makes an agent's reconstruction (FRAMEWORK §3.2)
# G-I3 (CE-113): a ruling made on the owner's delegation, told apart from the owner's own words
RULED_BY = "ruled_by"  # the decision key naming who ruled on the owner's delegation (FRAMEWORK §6.5)
RULING_RE = re.compile(r"^## Ruling[ \t]*$", re.MULTILINE)  # the heading the ruling sits under, below the owner's words
LONE_HUMAN_RE = re.compile(r"owner|human:\S+", re.IGNORECASE)  # an actor that says the words and the call are one human's own; any case (CE-138)
DELEGATED_ACTOR = "owner asked"  # FRAMEWORK §6.5: the owner asked, another made the call
SOURCE_COLUMNS = ("from", "story", "source")  # a criteria table's source column, by its header
INTENT_OFF = "unset it in [guards] to switch the guard off"


def _goal_text(text: str) -> str:
    return str(text).strip().strip("*`").strip()


def goal_number(text: str) -> int | None:
    """The number of a goal id (`GOAL-3`, `G-3` or the legacy `G3`: 3); None if it is not one."""
    m = GOAL_RE.fullmatch(_goal_text(text))
    return int(m.group(1)) if m else None


def goal_id(text: str) -> str | None:
    """A goal id in a standard id form, as written (`GOAL-3` or `G-3`), or `G-3` from the legacy
    `G3`; None if it is not one. `GOAL3` and `G-03` are not goal ids."""
    t = _goal_text(text)
    if CHARTER_FORM.fullmatch(t):
        return t
    n = goal_number(t)
    return None if n is None else f"G-{n}"


def row_cells(line: str) -> list[str]:
    """A table row's cells, stripped: split on the pipes that are not GFM-escaped (`\\|`)."""
    row = line.strip()
    inner = row[1:-1] if len(row) > 1 and row.endswith("|") and not row.endswith("\\|") else row[1:]
    return [c.strip() for c in PIPE_RE.split(inner)]


@dataclass(frozen=True)
class Table:
    """One markdown table outside fenced code: its header's line number, its header cells
    (lower-cased), its body rows as (line number, stripped cells) with the `|---|` separator
    skipped, and its last line's number. The one table parser: the guards read it, and so does the
    criterion write op (criteria.py), which needs the spans to write one row in place (CE-42)."""

    head: int
    header: list[str]
    body: list[tuple[int, list[str]]]
    last: int


def table_blocks(text: str) -> Iterator[Table]:
    """Each markdown table outside fenced code (``Table``), in file order: a run of consecutive
    lines led by `|`, its first line the header."""
    header: list[str] | None = None
    body: list[tuple[int, list[str]]] = []
    head = end = 0
    last = -2
    for n, line in prose(text):
        row = line.strip()
        if not row.startswith("|") or n != last + 1:
            if header is not None:
                yield Table(head, header, body, end)
            header, body = None, []
        last = n
        if not row.startswith("|"):
            continue
        end = n
        cells = row_cells(row)
        if header is None:
            head, header = n, [c.lower() for c in cells]
        elif not all(set(c) <= set("-: ") for c in cells):
            body.append((n, cells))
    if header is not None:
        yield Table(head, header, body, end)


def tables(text: str) -> Iterator[tuple[list[str], list[tuple[int, list[str]]]]]:
    """Each markdown table outside fenced code: (its header cells, lower-cased; its body rows as
    (line number, stripped cells)). The `|---|` separator is skipped."""
    for t in table_blocks(text):
        yield t.header, t.body


def charter_goals(text: str) -> tuple[list[tuple[int, str, str]], list[tuple[int, str]]]:
    """(line number, goal id, the cell as written) for each table row the charter leads with a
    goal id, in the standard form or the legacy one (`goal_id`); and (line number, first cell) of each
    other row of a table that has goal rows: no goal, and it must not pass unread."""
    found: list[tuple[int, str, str]] = []
    strays: list[tuple[int, str]] = []
    for _, body in tables(text):
        mine = [(n, cells[0], goal_id(cells[0])) for n, cells in body]
        if any(gid for _, _, gid in mine):
            found += [(n, gid, raw) for n, raw, gid in mine if gid]
            strays += [(n, raw) for n, raw, gid in mine if not gid]
    return found, strays


@dataclass(frozen=True)
class Criterion:
    """One row of the criteria file: its id, line, source cell (`from`) and status, lower-cased,
    and its `stale_after` cell where the table has that column (FRAMEWORK §9.3, CE-136)."""

    id: str
    line: int
    source: str
    status: str
    stale_after: str = ""


def criteria_columns(header: list[str]) -> tuple[int | None, int | None]:
    """The index of a criteria table's source column (`from`, `story` or `source`, the first the
    header has) and of its `status` column, each None when the header lacks it."""
    src = next((header.index(c) for c in SOURCE_COLUMNS if c in header), None)
    return src, (header.index("status") if "status" in header else None)


def criteria_rows(text: str) -> tuple[list[Criterion], list[tuple[str, str]]]:
    """The criterion rows (a table row whose whole first cell is an id, `ROW_ID_RE`), and the
    problems, as (message, remedy), that stop a row being read: a table of criteria with no
    `status` column or no source column (`from`, `story` or `source`), and a row of a table of
    criteria not led by a plain id (`**AC-4**`, `AC 6`), which would otherwise pass unread; and an
    id leading two rows (CE-42), whose claims and links would be traced to either."""
    rows: list[Criterion] = []
    problems: list[tuple[str, str]] = []
    for header, body in tables(text):
        mine = [(n, cells) for n, cells in body if ROW_ID_RE.fullmatch(cells[0])]
        if not mine:
            continue
        for n, cells in body:
            if not ROW_ID_RE.fullmatch(cells[0]):
                problems.append((f"line {n}: a row of a table of criteria is led by `{cells[0]}`, which is not an id, so the row is not read", "lead the row with its id alone and plain (`| AC-4 | ...`), or move the line out of the table (FRAMEWORK §3.3)"))
        src, status = criteria_columns(header)
        if src is None or status is None:
            missing = "source column (`from`, `story` or `source`)" if src is None else "`status` column"
            problems.append((f"line {mine[0][0]}: a table of criteria has no {missing}, so its {len(mine)} rows cannot be read", "give the table its `status` and `from` columns (FRAMEWORK §3.3)"))
            continue
        stale_col = next((i for i, c in enumerate(header) if c.strip("`") == STALE_AFTER), None)  # optional (§9.3)
        for n, cells in mine:
            src_cell = cells[src] if src < len(cells) else ""
            status_cell = cells[status] if status < len(cells) else ""
            stale_cell = cells[stale_col].strip() if stale_col is not None and stale_col < len(cells) else ""
            rows.append(Criterion(cells[0], n, src_cell, status_cell.strip("`*").strip().lower(), stale_cell))
    seen: dict[str, int] = {}
    for r in rows:  # CE-42: the rest-time twin of `criterion set`'s refusal of an id leading two rows
        if r.id in seen:
            problems.append((f"line {r.line}: {r.id} leads a second row (the first is line {seen[r.id]}), so its claims and links are traced to one of two criteria", "ids are never reused (P3): give the newer row the next free id by hand (`criterion new` hands it out), and move its claims"))
        seen.setdefault(r.id, r.line)
    return rows, problems


def story_problems(doc) -> list[str]:
    """G-I2 on one story's frontmatter: an actor of the vocabulary, a date, a status of the
    vocabulary, and `unconfirmed` only from an agent's reconstruction. `record new` calls it too.
    A retired story is history: its provenance is not read (`record retire` replaced a story
    with bad provenance by its replacement story, a new record with the same words), and its
    retirement is `retire_problems`' to check."""
    if str(doc.get("story_status") or "") == "retired":
        return []
    out = []
    actor = str(doc.get("actor") or "")
    if not STORY_ACTOR_RE.fullmatch(actor):
        out.append(f"`actor: {actor}` is none of `owner`, `human:<id>` or `agent (reconstructed from ...)`")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(doc.get("date") or "")):
        out.append(f"`date: {doc.get('date') or ''}` is not a date (YYYY-MM-DD)")
    status = str(doc.get("story_status") or "")
    if status not in STORY_STATUSES:
        out.append(f"`story_status: {status}` is none of {', '.join(STORY_STATUSES)}")
    elif status == "unconfirmed" and not AGENT_ACTOR_RE.fullmatch(actor):
        out.append(f"`unconfirmed` is for a story an agent reconstructed, but its actor is `{actor}`")
    return out


def statements(e: Engine) -> bool:
    """The new story form (CE-349): `[guards] words` names the kind holding the owner's words, and the
    stories' kind is `replaced`, so a story is an agent's statement citing those words. Anything else is
    the form before it, unchanged."""
    cfg = e.store.config
    g = cfg.guards
    if not (g.words and g.stories and g.stories in cfg.kinds):
        return False
    return cfg.kinds[g.stories].mode == "replaced"


def words_problems(doc) -> list[str]:
    """G-I2 on one words record: its actor is the owner's or a human's (`owner`, `human:<id>`), never an
    agent's (CE-349), its `status` is one it counts under (`words_status_problem`), and it has no `ruled_by`, which
    makes a record the ruler's call (``decisions.py::owners_own``) (CE-391). `record new` calls it too."""
    out = []
    actor = str(doc.get("actor") or "")
    if not CONFIRM_BY_RE.fullmatch(actor):
        out.append(f"`actor: {actor}` is neither `owner` nor `human:<id>`: a words record holds a human's message, and an agent's note is a decision or a story's statement")
    if (bad := words_status_problem(doc)):
        out.append(bad)
    if doc.get(RULED_BY) is not None:
        out.append(f"`{RULED_BY}: {doc.get(RULED_BY)}` stops the owner's words counting: it names who made a call on the owner's delegation, and only a decision holds one")
    return out


def words_remedy(problem: str, new: bool = False) -> str:
    """The remedy for one of ``words_problems``, by the key it opens with; ``new``: for the text `record new` refuses."""
    if problem.startswith("`status"):
        return "leave `status` out" if new else "take `status` out of the record's frontmatter by hand; words recorded by mistake are cited by no story and need no mark"
    if problem.startswith(f"`{RULED_BY}"):
        return f"leave `{RULED_BY}` out; record a delegated ruling as a decision" if new else f"take `{RULED_BY}` out of the record's frontmatter by hand; a delegated ruling is a decision of its own"
    if new:
        return "pass `--set actor=owner` (or `human:<id>`): a words record holds a human's message, verbatim, whole; an agent's note is a decision or a story's statement"
    return "a words record is a human's message: record it again with `--set actor=owner` (or `human:<id>`); an agent's note is not owner words"


def words_status_problem(doc) -> str:
    """What stops a words record counting as the owner's words by its own `status` (only unset or `stable`
    counts), or "". ``working.py::Engine._owner_words`` reads the same rule (CE-391)."""
    status = str(doc.get("status") or "stable")
    return "" if status == "stable" else f"`status: {status}` stops the owner's words counting, and no operation sets it: only the owner withdraws them, by `record retire --by owner` of the story they ask for"


def statement_problems(e: Engine, doc) -> list[str]:
    """G-I2 on one story in the new form (CE-349): an agent wrote the statement (`agent (<who>)`), with a
    date and a status; no `body_sha` (it is edited by hand, git is its history); every id in `words` is a words
    record or a decision; a `live` or `unspecified` story that is not invented cites at least one record
    holding the owner's words; `invented`, where present, states an idea. A retired story is history and
    reads clean. `record new` calls it too. Whether a cited decision was superseded later is not read here:
    that would turn lint red with no edit to blame (`working.py::Engine._owner_record` reads it)."""
    status = str(doc.get("story_status") or "")
    if status == "retired":
        return []
    out = []
    actor = str(doc.get("actor") or "")
    if not STATEMENT_ACTOR_RE.fullmatch(actor):
        out.append(f"`actor: {actor}` is not `agent (<who wrote it>)`: owner words go in a words record")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(doc.get("date") or "")):
        out.append(f"`date: {doc.get('date') or ''}` is not a date (YYYY-MM-DD)")
    if status not in STORY_STATUSES:
        out.append(f"`story_status: {status}` is none of {', '.join(STORY_STATUSES)}")
    if doc.get("body_sha"):
        out.append("carries `body_sha`, so it is still in the old form")
    cfg = e.store.config
    kinds = (cfg.guards.words, e.w.decision)
    owned = False
    for ref in D.as_list(doc.get("words")):
        try:
            rec = e.store.get(str(ref))
        except Refusal:
            out.append(f"`words` names {ref}, which is no words record or decision")
            continue
        if rec.kind.name not in kinds:
            out.append(f"`words` names {ref}, which is no words record or decision")
        elif rec.kind.name == cfg.guards.words or D.owners_own(rec.doc):
            owned = True
    invented = doc.get("invented")
    if invented is not None:
        if isinstance(invented, bool) or str(invented).strip().lower() in NOT_IDEAS:
            out.append("`invented` must state the idea the story illustrates, not be empty or a yes/no flag")
    elif status in CONFIRMED and not owned:
        out.append(f"is `{status}` but cites no owner words: put the owner's words in a words record and its id in `words` (an invented story says so in `invented`)")
    return out


def goal_problems(goals, known: set[str], legacy: bool = True) -> list[str]:
    """G-I1 on one story's or open task's `goals`: at least one, each a goal of the charter (`known`),
    matched by number, so `GOAL-3`, `G-3` and the legacy `G3` name one goal (DEC-232). The stored files
    may use any of the three (``legacy``); a new write must spell the goal as the charter does, so one
    repo never spells one goal two ways. `record new` calls it too."""
    values = D.as_list(goals)
    if not values:
        return ["names no goal (`goals` is empty)"]
    by_n = {goal_number(k): k for k in known}
    out = []
    for v in values:
        n = goal_number(v)
        if n is None:
            out.append(f"`{v}` in `goals` is not a goal id (GOAL-n, or G-n)")
        elif n not in by_n:
            out.append(f"`goals` names {goal_id(v)}, which is not a goal of the charter")
        elif not legacy and str(v) != by_n[n]:
            out.append(f"`{v}` in `goals` is not in the charter's form; write {by_n[n]}")
    return out


def _stories(e: Engine) -> list[tuple[str, str, object]]:
    """(id, repo-relative path, frontmatter) of each story record (`[guards] stories`)."""
    st = e.store
    kind = st.config.kind(st.config.guards.stories)
    out = []
    for path in st._files(kind):
        rid = st._id_of(kind, path)
        if rid is None:
            continue
        try:
            out.append((rid, st._rel(path), st.read(path)))
        except Exception:
            continue  # the schema check reports an unreadable record
    return out


def known_goals(e: Engine) -> tuple[set[str] | None, list[Failure]]:
    """The charter's goal ids (None when `[guards] charter` is unset), and G-I1's failures on the
    charter itself: missing, no goal rows (the table changed under the pattern), a legacy id, a
    goal id leading two rows, and its lifecycle keys (`charter_problems`), listed last."""
    rel = e.store.config.guards.charter
    if not rel:
        return None, []
    path = e.root / rel
    if not path.is_file():
        return set(), [Failure("G-I1", CONFIG_NAME, f"[guards] charter names {rel}, which does not exist", f"fix the path, or {INTENT_OFF}")]
    out: list[Failure] = []
    found, strays = charter_goals(_text(path))
    for n, raw in strays:
        out.append(Failure("G-I1", rel, f"line {n}: a row of the goal table is led by `{raw}`, which is not a goal id, so the row is not read as a goal", "lead each goal's row with its id in the standard form, GOAL-n (or G-n) (FRAMEWORK P3), or move the row out of the goal table"))
    if not found:
        out.append(Failure("G-I1", rel, "no goal rows: no table row starts with a goal id (`| GOAL-1 | ... |`), so no story's goals can be checked", f"give each goal a row led by its id, GOAL-n (or G-n) (FRAMEWORK §3.1), or {INTENT_OFF}"))
    seen: set[str] = set()
    first: dict[int, str] = {}  # goal number -> the id of the row it first leads (DEC-232: one goal, by number)
    for n, gid, raw in found:
        num = goal_number(gid)
        if not CHARTER_FORM.fullmatch(raw.strip("*`").strip()):
            out.append(Failure("G-I1", rel, f"line {n}: goal id {raw} is not in the standard id form", f"write it GOAL-{num}, or G-{num} where the charter uses G-n (FRAMEWORK P3); a story's `goals` may keep the legacy {raw}, which reads as goal {num}"))
        if num in first:
            out.append(Failure("G-I1", rel, f"line {n}: goal {num} leads two rows ({first[num]}, {gid})", "give the newer goal the next free number (ids are never reused, P3)"))
            continue
        first[num] = gid
        seen.add(gid)
    out += [Failure("G-I1", rel, m, rem) for m, rem in charter_problems(_text(path))]
    return seen, out


CHARTER_STATUS = "charter_status"  # the charter's own lifecycle key (FRAMEWORK §9.3.1): its state never goes in OKF `status`
CHARTER_STATUSES = ("confirmed", "unconfirmed")  # FRAMEWORK §3.1, §11.4: a reconstruction is `unconfirmed` until the owner reviews it


def charter_head(text: str) -> okf.Document | None:
    """The charter's frontmatter, or None when it has none or it does not parse."""
    try:
        doc = okf.parse(text.lstrip("\ufeff"))
    except Refusal:
        return None
    return doc if okf.has_frontmatter(doc) else None


def charter_problems(text: str) -> list[tuple[str, str]]:
    """G-I1 on the charter's lifecycle keys (FRAMEWORK §9.3.1, CE-136, DEC-120), as (message, remedy):
    where it has frontmatter, a `charter_status` from the vocabulary (`CHARTER_STATUSES`) and an
    OKF `status`, where present, of `draft`, `stable` or `deprecated` only, since the charter's own
    state goes in `charter_status`. A charter with no frontmatter (the kit's) or none of these
    keys passes.

    Not checked: whether `charter_status` is true (the owner's review is in the transcript and the
    decision that records it), and frontmatter that does not parse (nothing else reads it)."""
    doc = charter_head(text)
    if doc is None:
        return []
    out = []
    cs = doc.get(CHARTER_STATUS)
    if cs is not None and str(cs) not in CHARTER_STATUSES:
        out.append((f"`{CHARTER_STATUS}: {cs}` is none of {', '.join(CHARTER_STATUSES)}", f"use `confirmed` once the owner has reviewed it, `unconfirmed` for an agent's reconstruction awaiting review (FRAMEWORK §3.1, §11.4)"))
    status = doc.get("status")
    if status is not None and str(status) not in OKF_STATUS:
        out.append((f"has OKF status {status!r}", f"use one of {', '.join(OKF_STATUS)}; the charter's own state goes in `{CHARTER_STATUS}` (FRAMEWORK §9.3.1)"))
    return out


def goals(e: Engine) -> list[Failure]:
    """G-I1: every goal of the charter (`[guards] charter`) is named by a story that is not
    retired, and every such story names at least one goal, each a goal of the charter (a legacy
    `G3` reads as `G-3`, and `GOAL-3`, `G-3` and `G3` are one goal, by number). Off while `charter` is unset; red when `charter` is set without
    `stories` (half set, as G-D12's pair), when the charter is missing or yields no goal rows,
    and on a charter goal id not in the standard form. With `task_goals` set, every open task names
    goals of the charter too (`task_goal_failures`), and `task_goals` without `charter` is red.

    Not checked: whether a story really serves the goal it names (judgement, at intake), the
    charter's own prose (its `Stories` column included), and retired stories (history)."""
    g = e.store.config.guards
    if g.task_goals and not g.charter:  # half set: open tasks would go unchecked under a clean lint
        return [Failure("G-I1", CONFIG_NAME, "[guards] task_goals is set but `charter` is not, so no task's goals are checked", "set [guards] charter to the charter, or unset task_goals")]
    if g.charter and not g.stories:  # half set: the guard would be off under a clean lint
        return [Failure("G-I1", CONFIG_NAME, "[guards] charter is set but `stories` is not, so no story is checked against the charter", "set [guards] stories to the kind holding the stories, or unset charter to switch G-I1 off")] + known_goals(e)[1]
    if not (g.charter and g.stories):
        return []
    known, out = known_goals(e)
    if not known:
        return out
    out += task_goal_failures(e, known)
    by_n = {goal_number(k): k for k in known}
    served: set[str | None] = set()
    for rid, rel, doc in _stories(e):
        if doc.get("story_status") == "retired":
            continue
        for p in goal_problems(doc.get("goals"), known):
            out.append(Failure("G-I1", rel, f"{rid} {p}", f"edit the story's `goals` by hand (the statement is not hashed); if the charter lacks the goal, ask the owner (it may be a new goal, FRAMEWORK §6.2 step 2)" if statements(e) else f"a story's goals are set at `record new` and never rewritten: if the charter lacks the goal, ask the owner (it may be a new goal, FRAMEWORK §6.2 step 2); if the story names the wrong one, record it again with the right goals and the owner's words as they are (`record new story`), then retire this one: {retire_hint(rid)}"))
        served |= {by_n.get(goal_number(v)) for v in D.as_list(doc.get("goals"))}
    for gid in sorted(known - served, key=goal_number):
        out.append(Failure("G-I1", g.charter, f"goal {gid} is served by no story", f"record the owner's story for it (`record new story ... --set goals=[{gid}]`), or ask the owner whether the goal still stands (FRAMEWORK §3.1)"))
    return out


def task_goal_failures(e: Engine, known: set[str]) -> list[Failure]:
    """G-I1 on the board (CE-99, DEC-64): every open item of the `[guards] task_goals` kind names
    at least one goal in `goals`, each a goal of the charter, spelled as the charter spells it (a task's
    goals are set by `task set`, so no legacy form is kept). Off while `task_goals` is unset.

    Not checked: closed items (history, filed before tasks carried goals), whether an item really
    serves the goal it names (judgement: the rerank, procedures § Rerank), and other board kinds
    (an owner question serves whatever it blocks)."""
    name = e.store.config.guards.task_goals
    if not name:
        return []
    st = e.store
    kind = st.config.kind(name)
    out = []
    for path in st._files(kind):
        rid = st._id_of(kind, path)
        try:
            doc = st.read(path)
        except Exception:
            continue  # the schema check reports an unreadable record
        if rid is None or doc.get("state") != "open":
            continue
        for p in goal_problems(doc.get("goals"), known, legacy=False):
            out.append(Failure("G-I1", st._rel(path), f"{rid} {p}", f"name the charter goals it serves, as the charter spells them: `context-engine task set {rid} --set goals=[GOAL-n, ...]`; an item serving no goal is a rerank's to flag for SOMEDAY or retirement (procedures § Rerank), and a goal the charter lacks is an owner question (FRAMEWORK §3.1)"))
    return out


LAST_RERANK_RE = re.compile(r"^Last rerank:[ \t]*(\S*)[ \t]*$", re.M)  # the charter's line (CE-99, DEC-68): quoted by orient's rerank due, never a trigger


def last_rerank(text: str) -> str | None:
    """The value of the charter's `Last rerank:` line (a session key, or `never`); None when the
    charter has no such line. The first line wins (a second one is the rerank's to tidy)."""
    m = LAST_RERANK_RE.search(text.replace("\r\n", "\n"))
    return m.group(1) if m else None


def retire_hint(rid: str) -> str:
    """The command that retires a story in favour of its replacement story, a new record with the same
    words (G-I1's and G-I2's remedies)."""
    return f"`record retire {rid} --by agent --superseded-by <new id> --why \"<what was wrong>\"`"


def logged_retires(e: Engine) -> dict[str, dict]:
    """The newest logged `record retire` of each story, by id (the line that set its
    `story_status`; the successor's `supersedes` line is not one)."""
    out: dict[str, dict] = {}
    for _, op in _ops(e):
        if isinstance(op, dict) and op.get("op") == "retire" and "story_status" in (op.get("fields") or ()):
            out[str(op.get("id"))] = op
    return out


def logged_confirms(e: Engine) -> dict[str, dict]:
    """The newest logged `record confirm` of each story, by id."""
    out: dict[str, dict] = {}
    for _, op in _ops(e):
        if isinstance(op, dict) and op.get("op") == "confirm" and "story_status" in (op.get("fields") or ()):
            out[str(op.get("id"))] = op
    return out


def confirm_problems(e: Engine, stories: list[tuple[str, str, object]]) -> list[tuple[str, str, str, str]]:
    """G-I2 on confirmations, as (id, path, message, remedy): a story that is not retired, whose
    actor is an agent's reconstruction and whose status is `live` or `unspecified`, was confirmed by
    `record confirm` (a logged `confirm` line), so whose words confirmed it are recorded; and a
    story that a logged `confirm` confirmed is not `unconfirmed` again. Retired stories are history."""
    done = logged_confirms(e)
    out = []
    for rid, rel, doc in stories:
        status = str(doc.get("story_status") or "")
        op = done.get(rid)
        if status in CONFIRMED and op is None and AGENT_ACTOR_RE.fullmatch(str(doc.get("actor") or "")):
            out.append((rid, rel, f"is `{status}` with an agent's actor, but no `record confirm` of it is logged, so nothing records who confirmed the reconstruction or in what words",
                        f"if the owner confirmed it, record their words: `record confirm {rid} --by owner --file <their words>` (add `--status unspecified` if it has no criterion yet); if not, restore `story_status: unconfirmed` from git (`git log -p` on the file)"))
        elif op is not None and status == "unconfirmed":
            out.append((rid, rel, f"was confirmed by `record confirm` in session {op.get('session')}, but its frontmatter now says `story_status: unconfirmed`",
                        f"a confirmation stands: restore `story_status` from git (`git log -p` on the file); if the owner withdrew the story, `record retire {rid} --by owner --why \"<their words>\"`"))
    return out


def words_kept(e: Engine, stories: list[tuple[str, str, object]], words: list[str], but: str = "") -> dict[str, list[str]]:
    """Each words record in ``words`` -> the stories, other than ``but``, that keep it counting as the owner's: those
    neither retired nor invented that cite it (CE-391). `record retire` logs it; ``uncounted_words`` compares it."""
    kind = e.store.config.kinds[e.store.config.guards.words]
    standing = [(rid, set(map(str, D.as_list(doc.get("words"))))) for rid, _, doc in stories
                if rid != but and doc.get("story_status") != "retired" and not doc.get("invented")]
    found = {w: [rid for rid, cited in standing if w in cited] for w in words if kind.id_re.fullmatch(w)}
    return {w: by for w, by in found.items() if by}


def uncounted_words(e: Engine, stories: list[tuple[str, str, object]]) -> list[tuple[str, str, str, str]]:
    """G-I2 where the owner's words are kept apart (CE-391), as (id, path, message, remedy): owner words that a hand
    edit, not a retirement, stopped from counting. An id was added to a retired story's `words`; or the last retirement
    to list a word logged a story keeping it (`kept`), that story dropped it, is now `invented` or has no file, and no
    other keeps it. A `retire` line without `words` and `kept` lists what its story cites and keeps nothing, so it blames
    no edit. A retired story whose file is gone is read from its line, so its withdrawal still stands."""
    st = e.store
    kind = st.config.kind(st.config.guards.stories)
    words_id = e.store.config.kinds[e.store.config.guards.words].id_re
    docs = {rid: (rel, doc) for rid, rel, doc in stories}
    cites = {rid: [w for w in map(str, D.as_list(doc.get("words"))) if words_id.fullmatch(w)] for rid, _, doc in stories}
    retired = {rid for rid, _, doc in stories if doc.get("story_status") == "retired"}
    ops = {rid: op for rid, op in logged_retires(e).items() if rid in retired or rid not in docs}
    listed = {rid: [str(w) for w in op["words"]] if isinstance(op.get("words"), list) else cites.get(rid, []) for rid, op in ops.items()}
    out = []
    last: dict[str, str] = {}  # each word -> the story whose retirement listed it last
    for rid, words in listed.items():
        last |= dict.fromkeys(words, rid)
        if added := [w for w in cites.get(rid, ()) if w not in words]:
            out.append((rid, docs[rid][0], f"is retired, and a hand edit added {', '.join(added)} to its `words` since: words only a retired story cites stop counting as the owner's",
                        f"take {', '.join(added)} out of `words` of {rid}; a story that stands may cite {'it' if len(added) == 1 else 'them'}"))
    last |= dict.fromkeys((w for rid in retired - set(ops) for w in cites[rid]), "")  # retired by hand: `retire_problems` reports it
    stopped = {w for rid in retired for w in cites[rid]} - set(words_kept(e, stories, list(last)))
    files = {st._id_of(kind, p) for p in st._files(kind)}  # an unreadable story has a file, and the schema check reports it
    lost: dict[str, list[str]] = {}  # the story a hand edit changed or deleted -> the words it kept until then
    for w in sorted(stopped & set(last)):
        kept = ops[last[w]].get("kept") if last[w] else None
        for rid in kept.get(w, ()) if isinstance(kept, dict) else ():
            if (rid not in files and w not in listed.get(rid, [])) or (rid in docs and (w not in listed.get(rid, cites[rid]) or (rid not in retired and docs[rid][1].get("invented")))):
                lost.setdefault(rid, []).append(w)
    for rid, words in lost.items():
        rel, doc = docs.get(rid, (kind.dir, {}))
        ids, olds, it = ", ".join(words), ", ".join(dict.fromkeys(last[w] for w in words)), "it" if len(words) == 1 else "them"
        why = "its file is gone" if rid not in docs else "is now `invented`" if doc.get("invented") and rid not in retired else f"no longer cites {it}"
        cite = f"add {ids} to `words` of a standing story that asks for the same"
        fix = (f"restore the file from git (`git log --diff-filter=D --name-only -- {kind.dir}`), or {cite}" if rid not in docs
               else f"{cite} ({rid} is retired by now, so leave its `words` as they are)" if rid in retired
               else f"undo the edit (`git log -p` on the file), or {cite}")
        out.append((rid, rel, f"kept {ids} counting as the owner's words when {olds} was retired, but {why}, and no other standing story cites {it}: a hand edit stopped owner words counting",
                    f"{fix}; owner words are withdrawn only by `record retire --by owner` of the story that cites them"))
    return out


def retire_problems(e: Engine, stories: list[tuple[str, str, object]]) -> list[tuple[str, str, str, str]]:
    """G-I2 on retires, as (id, path, message, remedy): a retired story was retired by `record
    retire` (a logged `retire` line), so who retired it and why are recorded; a story that a logged
    `retire` retired is still `retired` and `status: deprecated` (a retirement is never undone); only
    a retired story is `status: deprecated` (FRAMEWORK §9.3's one mapping); and each id in a
    story's `superseded_by` or `supersedes` is a story, `superseded_by` only on a retired one."""
    done = logged_retires(e)
    known = {rid for rid, _, _ in stories}
    out = []
    for rid, rel, doc in stories:
        status = str(doc.get("story_status") or "")
        op = done.get(rid)
        if status == "retired" and op is None:
            out.append((rid, rel, "is `retired`, but no `record retire` of it is logged, so nothing records who retired it or why",
                        f"if it was retired, record who and why: `record retire {rid} --by owner --why \"<their words>\"` (or `--by agent --superseded-by <id>` when a replacement story replaces it); if it was not, restore `story_status` from git (`git log -p` on the file)"))
        elif op is not None and (status != "retired" or doc.get("status") != "deprecated"):
            now = f"`story_status: {status}`" if status != "retired" else f"`status: {doc.get('status') or ''}`, not `deprecated`"
            out.append((rid, rel, f"was retired by `record retire` in session {op.get('session')}, but its frontmatter now says {now}",
                        "a retirement is never undone: restore `story_status: retired` and `status: deprecated` from git (`git log -p` on the file); to bring the intent back, record it as a new story (`record new story`)"))
        elif op is None and status != "retired" and doc.get("status") == "deprecated":
            out.append((rid, rel, f"is `status: deprecated` but `{status}`: only a retired story is deprecated, so readers would skip it as history",
                        f"restore `status` from git; to retire {rid}, `record retire {rid}` (it writes both)"))
        for key in RETIRE_KEYS:
            for ref in (D.superseded_ids if key == "superseded_by" else D.as_list)(doc.get(key)):
                if str(ref) not in known:
                    out.append((rid, rel, f"`{key}` names {ref}, which is not a story", "restore the link from git; story links are written only by `record retire`"))
        if D.superseded_ids(doc.get("superseded_by")) and status != "retired":
            out.append((rid, rel, f"has `superseded_by` but is `{status}`, not retired", "restore the story from git; `record retire --superseded-by` writes the link and the retire together"))
    return out


AMENDMENTS_IN_NEW_TEXT = "holds a `## Amendments` line in the text being recorded, so the text below it would fall outside `body_sha` and read as a later amendment, not as the words recorded"


def amendments_in_new_text(body: str) -> str:
    """What is wrong with a text about to be recorded as an append-only record's own words, or ""
    (CE-147, DEC-88, DEC-125): a `## Amendments` line anywhere in it puts the text below that line outside
    `body_sha`, where it reads as a later amendment. `record new` (every append-only kind) and `ask
    answer` refuse it whatever `[guards] off` names: it guards the stamp, not one guard's rule. At
    rest the line is the amendments' own, so lint cannot tell a hand-written one apart."""
    return AMENDMENTS_IN_NEW_TEXT if okf.AMENDMENTS_HEADING.search(body.replace("\r\n", "\n")) else ""


def delegation_problems(data, body: str) -> list[str]:
    """G-I3 on one decision (CE-113): a ruling made on the owner's delegation names who ruled and
    keeps the owner's words apart from it. With `ruled_by`: it names someone other than the owner;
    the `actor` is not a lone `owner` or `human:<id>` (the ruling is not that human's own words or
    call: `owner asked`, FRAMEWORK §6.5); and the text above `## Amendments` is the owner's
    delegating words, then a `## Ruling` section holding the ruling. Without `ruled_by`: no `##
    Ruling` section, which would be a ruling with nobody named as having made it. ``data`` is the
    frontmatter (a mapping: a `ruled_by` key that is present but blank counts); ``body`` the text.
    `owner` and `human:` are matched in any case (CE-138). `record new` and `ask answer` call it
    too, on what they are about to write, after `amendments_in_new_text` (CE-147)."""
    text = body.replace("\r\n", "\n")
    m = okf.AMENDMENTS_HEADING.search(text)
    out: list[str] = []
    text = text[: m.start()] if m else text
    ruling = RULING_RE.search(text)
    if RULED_BY not in data:
        return out + ([] if ruling is None else ["has a `## Ruling` section but no `ruled_by`, so nothing says who made the ruling, and it reads as the owner's"])
    who = str(data.get(RULED_BY) or "").strip()
    actor = str(data.get("actor") or "").strip()
    if not who:
        out.append("has a blank `ruled_by`, so nothing says who made the ruling")
    elif who.casefold() == "owner":
        out.append(f"says `ruled_by: {who}`, but a ruling is delegated only to someone else; the owner's own call is a decision with `actor: owner` and no `ruled_by`")
    if LONE_HUMAN_RE.fullmatch(actor):
        out.append(f"is a ruling by {who or 'someone'} on the owner's delegation, but is stamped `actor: {actor}`, so the ruling reads as the owner's own words and call")
    if ruling is None:
        out.append("names `ruled_by` but has no `## Ruling` section, so the ruling cannot be told from the owner's words")
    else:
        if not text[: ruling.start()].strip():
            out.append("has nothing above `## Ruling`: the owner's delegating words, verbatim, go there")
        if not text[ruling.end():].strip():
            out.append("has an empty `## Ruling` section")
    return out


# -- an owner question's three parts (FRAMEWORK §5.3; CE-44) ---------------------------------

# The labels a question's body is split on, as a heading (`## Options`), a bold label
# (`**Options:**`) or, in a body that writes none of its parts as a heading or a bold label, a
# plain one (`Options:`). Only these names are bold or plain labels (CE-158, DEC-175): `**A:** ...` under
# Options is an option, and only the heading `## Log` (the board's history) ends the body.
ASK_LABELS = ("question", "context", "background", "why owner-only", "options", "recommendation", "blocks", "log")
ASK_PARTS = tuple(x for x in ASK_LABELS if x != "log")  # the names a bold or a plain label opens: `Log:` in prose is prose
ASK_LABEL_RE = re.compile(
    r"^[ \t]{0,3}(?:(?P<hashes>#{1,6})[ \t]+(?P<h>[^\n]*?)[ \t]*:?[ \t]*#*[ \t]*$"
    r"|\*\*(?P<b>[^*\n:]+?)[ \t]*(?::\*\*|\*\*[ \t]*:)[ \t]*(?P<brest>.*)$"
    rf"|(?P<p>{'|'.join(re.escape(x) for x in ASK_PARTS)})[ \t]*:[ \t]*(?P<prest>.*)$)",
    re.IGNORECASE,
)
# `- A ...`, `1. ...`, `A) ...` (tabs expanded first, CE-158: the indent is read, so a sub-bullet is no option), `### A ...`, `**A:** ...`
ASK_OPTION_RE = re.compile(
    r"^(?P<indent>[ ]{0,3})(?:(?:[-*+]|\d{1,2}[.)]|[A-Za-z][.)])[ \t]+(?P<text>\S.*)"
    r"|#{3,6}[ \t]+(?P<htext>\S.*)|\*\*(?P<blabel>[^*\n]+?)\*\*[ \t]*(?P<btext>.*))$"
)
ASK_PLACEHOLDER_RE = re.compile(r"<[^<>\n]*>")  # a template's `<the option, and why>`, which says nothing
ASK_NONE_RE = re.compile(r"^\W*none\b", re.IGNORECASE)
ASK_EXEMPT_RE = re.compile(r"cost|judge?ment|needs context", re.IGNORECASE)  # which exemption a `none` takes: too costly, human judgement, or (CE-237, DEC-343) needs context
ASK_NEEDS_CONTEXT_RE = re.compile(r"none\s*\(needs context\)", re.IGNORECASE)  # the open-ended question: no options, and no recommendation (FRAMEWORK §6.5)
# Provenance: JUDGEMENT (CE-44, DEC-103; the check lives in G-W4, DEC-102): the fewest words that can hold an option and a reason ("B: it
# needs no migration"); wrong if a real recommendation with its why is refused, or a bare option passes.
RECOMMENDATION_MIN_WORDS = 5


def _ask_label(line: str, plain: bool) -> tuple[str, int, str] | None:
    """The part a line opens, as (lower-cased name, level, the label line's own text), or None:
    any heading; a bold label only for a name in ``ASK_PARTS``; a plain one only when ``plain``."""
    m = ASK_LABEL_RE.match(line)
    if not m:
        return None
    if m["hashes"]:
        return m["h"].strip().rstrip(":").strip().lower(), len(m["hashes"]), ""
    if m["b"]:
        name = m["b"].strip().lower()
        return (name, 2, m["brest"] or "") if name in ASK_PARTS else None
    return (m["p"].strip().lower(), 2, m["prest"] or "") if plain else None


def ask_parts(body: str) -> dict[str, str]:
    """A question's body split into its labelled parts (lower-cased label -> text, the label
    line's own text first), up to the heading `## Log`. A heading deeper than the part's own
    (`### A` under `## Options`, or under a bold label) stays inside it, unless it is one of
    ``ASK_LABELS``. A bold label opens a part only for a name in ``ASK_PARTS``, and a plain one
    only in a body that writes none of its parts as a heading or a bold label (CE-158): any
    other such line is text of the part it is in, so `**A:** ...` stays under Options and a
    prose line led by `Log:` or `Question:` splits nothing."""
    lines = body.replace("\r\n", "\n").split("\n")
    plain = not any((lab := _ask_label(ln, False)) and lab[0] in ASK_PARTS for ln in lines)
    parts: dict[str, str] = {}
    current, level = None, 0
    for line in lines:
        lab = _ask_label(line, plain)
        if lab and current is not None and lab[1] > level and lab[0] not in ASK_LABELS:
            lab = None  # a heading deeper than the part's own, `### B` under Options
        if lab is None:
            if current is not None:
                parts[current] += line + "\n"
            continue
        current, level, rest = lab
        if current == "log":
            break
        parts[current] = parts.get(current, "") + rest + "\n"
    parts.pop("log", None)
    return parts


def ask_options(part: str) -> list[str]:
    """The options an `Options` part lists (``ASK_OPTION_RE``): one per list item or `###`
    heading; or, in a part that lists neither (placeholders aside), one per line led by a bold
    label (`**A:** ...`, or a whole option in bold), so a bold intro or note above a list
    (`**Pick one**`, `**Note:** ...`) is no option. A line indented to the text of the list item
    above it, or past it, is that item's own text, a bold note (`  **Why:** ...`) as much as a
    sub-bullet; everything under a `###` option, a list or a bold `**Pros:**` line, is its text;
    and a line indented past a bold option is that option's text. None of those is another option
    (CE-158, DEC-175). Tabs count as four columns. One that says nothing but a template
    placeholder counts as none.

    Two shapes read as the CommonMark reader would, and are pinned as such (CE-201): a bold
    option with unindented bullets under it reads as those bullets (`**A:** read` then `- x`,
    `- y` is the options x and y); bold options beside an unindented list item read as that
    list (`**A:** ...`, `**B:** ...`, `- note` is one option). Indent a note under its option,
    or write the options as list items."""
    items: list[str] = []  # list items and `###` headings
    bold: list[str] = []  # bold-led lines that no option above owns
    sub = None  # the column from which a line belongs to the option above it
    for ln in part.split("\n"):
        m = ASK_OPTION_RE.match(ln.expandtabs(4))
        if not m:
            continue
        if m["htext"] is not None:
            items.append(m["htext"])
            sub = 0  # a `###` option owns everything under it
            continue
        if sub is not None and len(m["indent"]) >= sub:
            continue  # the text of the option above: a sub-bullet, or a bold note under it
        if m["text"] is not None:
            items.append(m["text"])
            sub = m.start("text")
        else:
            bold.append(m["btext"] if m["btext"].strip() else m["blabel"])
            sub = len(m["indent"]) + 1  # a bold line owns only what is indented past it
    said = [t for t in items if _said(t)]
    return said or [t for t in bold if _said(t)]


def _said(text: str) -> str:
    """The text with template placeholders dropped, nested ones too (`<... "none: <why>" ...>`):
    what it actually says."""
    while (cut := ASK_PLACEHOLDER_RE.sub("", text)) != text:
        text = cut
    return text.strip()


def ask_problems(body: str) -> list[str]:
    """What an owner question's body lacks of the three parts every question states (FRAMEWORK
    §5.3, DEC-34 and its amendment): context (`Context` or `Background`); two or more options,
    one list item or `###` heading each, under `Options`, or one bold-led line each where it has
    neither (``ask_options``: a sub-bullet or a note is no option); and a recommendation with its reasoning (at least
    ``RECOMMENDATION_MIN_WORDS`` words), or `none` saying which exemption applies (too costly to
    reach, or it needs human judgement) and why. A NEEDS CONTEXT question (CE-237, DEC-343,
    FRAMEWORK §6.5) recommends `none (needs context): <what is missing>` and lists no options: the
    options part is not required of it. `ask new` refuses a body that lacks one; G-W4
    fails an open question that does. A part is a heading, a bold label or a plain label
    (``ask_parts``); a template's `<...>` placeholder counts as nothing.

    Not checked: whether the context, the options or the reasoning are any good (a judgement),
    that the recommendation names one of the options, a closed question (its answer is a
    decision; it is history), that bold options and a list are not mixed (a bold option with
    unindented bullets under it reads as those bullets; bold options beside an unindented list
    item read as the list, so indent a note under its option or write the options as list
    items: ``ask_options``, CE-201), and, in a body of plain labels only, a prose line led by a part's
    name (`Options: ...`), which opens that part: only the writer knows it is prose."""
    parts = ask_parts(body)
    out: list[str] = []
    if not _said(parts.get("context", "") + parts.get("background", "")):
        out.append("states no context: a `**Context:**` part saying what led to the question")
    options = ask_options(parts.get("options", ""))
    rec = _said(parts.get("recommendation", ""))
    open_ended = bool(ASK_NONE_RE.match(rec) and ASK_NEEDS_CONTEXT_RE.search(rec))  # NEEDS CONTEXT: what is missing is the owner's story or goal, so no options
    if not open_ended and len(options) < 2:
        out.append(f"lists {len(options)} option{'' if len(options) == 1 else 's'} under `**Options:**`, not two or more (one list item or `###` heading each, or one bold-led line each where it has neither)")
    words = len(rec.split())
    if not rec:
        out.append("has no recommendation: a `**Recommendation:**` part with the option and why")
    elif ASK_NONE_RE.match(rec) and not ASK_EXEMPT_RE.search(rec):
        out.append("recommends `none` without saying which exemption applies: too costly to reach, or it needs human judgement")
    elif words < RECOMMENDATION_MIN_WORDS:
        out.append(f"gives its recommendation without reasoning ({words} word{'' if words == 1 else 's'}; the option and why take at least {RECOMMENDATION_MIN_WORDS})")
    return out


ASK_REMEDY = ("give the question a `**Context:**` part, two or more `**Options:**` (one list item or `###` heading each, or one bold-led line each where it has neither) and a `**Recommendation:**` "
              "with its why, or `none (too costly): <why>` or `none (needs human judgement): <why>`; a NEEDS CONTEXT question, `none (needs context): <what is missing>` and no options (FRAMEWORK §5.3, §6.5; "
              "docs/runbooks/manual-mode/ask-new.md has the template)")


def delegated_rulings(e: Engine) -> list[Failure]:
    """G-I3 (CE-113): every current decision (`[working] decision`; a `status: deprecated` one is
    history) passes `delegation_problems`, so a ruling made on the owner's delegation is never
    stamped as the owner's own, and its text never sits inside the owner's words. Off while
    `[working] decision` is unset.

    Not checked: a delegated ruling recorded with no `ruled_by` and no `## Ruling` section (it
    reads as the owner's own decision, and only the transcript can tell: FRAMEWORK §6.5 makes
    that the recorder's duty at the write), whether the words above `## Ruling` are the owner's
    (G-D10 pins them as typed), whether `ruled_by` names who really ruled, and a text written by
    hand with a `## Amendments` line of its own (at rest it reads as a real amendment; `record
    new` and `ask answer` refuse it at the write, CE-138)."""
    if not e.w.decision:
        return []
    st = e.store
    out = []
    for path in st._files(st.config.kind(e.w.decision)):
        try:
            doc = st.read(path)
        except Exception:
            continue  # the schema check reports an unreadable record
        if doc.get("status") == "deprecated":
            continue
        rid = doc.get("id")
        for p in delegation_problems(doc.data, doc.body):
            out.append(Failure("G-I3", st._rel(path), f"{rid} {p}",
                               f"a decision's provenance is fixed when it is created: record the ruling again with `record new decision` (`--set ruled_by=<who ruled> --set \"actor={DELEGATED_ACTOR}\"`, the owner's delegating words verbatim above a `## Ruling` section holding the ruling), then `decision supersede {rid} <new>`"))
    return out


def decision_titles(e: Engine) -> list[Failure]:
    """G-I4 (CE-189, DEC-162): no two current decisions (`[working] decision`; a `status:
    deprecated` one is history, as G-I3 reads it) share a title, compared case-folded with runs of
    whitespace collapsed. Each record after the first of a shared title, in id-number order, fails,
    naming the earlier ones. A decision recorded to replace another shares its title until
    `decision supersede` runs, so this is lint's check and no write refuses it. Off while
    `[working] decision` is unset.

    Not checked: titles that differ in a word or in punctuation (a paraphrase reads as two
    decisions), two current decisions that conflict in meaning under different titles (no semantic
    detection, DEC-162), and a superseded decision (history)."""
    if not e.w.decision:
        return []
    st = e.store
    kind = st.config.kind(e.w.decision)
    seen: dict[str, list[tuple[int, str, str, str]]] = {}
    for path in st._files(kind):
        try:
            doc = st.read(path)
        except Exception:
            continue  # the schema check reports an unreadable record
        if doc.get("status") == "deprecated":
            continue
        title = str(doc.get("title") or "")
        key = " ".join(title.split()).casefold()
        if not key:
            continue  # the schema check reports a missing title
        rid = str(doc.get("id"))
        m = kind.id_re.match(rid)
        seen.setdefault(key, []).append((int(m.group(1)) if m else 10**9, rid, title, st._rel(path)))
    out = []
    for recs in seen.values():
        recs.sort()
        for i, (_, rid, title, rel) in enumerate(recs[1:], 1):
            earlier = [r[1] for r in recs[:i]]
            out.append(Failure("G-I4", rel, f"{rid} has the same title as {', '.join(earlier)} (`{title}`), and none of them is superseded, so one decision is recorded twice or two current decisions conflict",
                               f"if {rid} replaces {earlier[-1]}, run `decision supersede {earlier[-1]} {rid}`; if both stand, retitle one to say how it differs: `decision set <id> --set title=\"<title>\"`"))
    return out


def story_fields(e: Engine) -> list[Failure]:
    """G-I2: every story (`[guards] stories`) that is not retired has an actor from the
    vocabulary (`owner`, `human:<id>`, `agent (reconstructed from ...)`), a date and a
    `story_status` from the vocabulary, and `unconfirmed` only with an agent's actor
    (`story_problems`); every retired story was retired by `record retire`, and stays retired
    (`retire_problems`); every agent's reconstruction that is `live` or `unspecified` was confirmed by
    `record confirm`, and is not `unconfirmed` again (`confirm_problems`). Off while `stories` is unset.

    Where the owner's words are kept apart (`statements`: `[guards] words` set, stories `replaced`) a story
    is an agent's statement: `statement_problems` replaces `story_problems` and `confirm_problems`; the
    words kind's records are checked for an owner's or human's actor and a `status` that counts, and no `ruled_by`
    (`words_problems`), whenever `words` is set, and no hand edit may stop owner words counting after a retirement (`uncounted_words`).

    Not checked: whether the actor really spoke (git cannot tell, FRAMEWORK §3.2), `via`, a hand
    edit between `live` and `unspecified` (no operation owns that move, and the op log records which
    keys a write changed, not their values), an actor rewritten by hand (an agent's reconstruction
    made the owner's would pass), that a confirmation's amendment is still there, a retired
    story's frontmatter after the retirement (history), that the amendment a retirement wrote is still
    there, that `supersedes` mirrors `superseded_by`, and an op log line written by hand (it is
    trusted as written, as G-W7 trusts it)."""
    g = e.store.config.guards
    out: list[Failure] = []
    if g.words:  # the words kind's records, wherever the stories stand (CE-349)
        wk = e.store.config.kind(g.words)
        for path in e.store._files(wk):
            rid = e.store._id_of(wk, path)
            if rid is None:
                continue
            try:
                doc = e.store.read(path)
            except Exception:
                continue  # the schema check reports an unreadable record
            out += [Failure("G-I2", e.store._rel(path), f"{rid}: {p}", words_remedy(p)) for p in words_problems(doc)]
    if not g.stories:
        return out
    stories = _stories(e)
    if statements(e):
        new_remedy = "edit the story's frontmatter by hand and commit it with `context-engine commit <path>`; if no owner words are recorded for it yet, `record new words` first and put the id in `words`"
        out += [Failure("G-I2", rel, f"{rid}: {p}", new_remedy) for rid, rel, doc in stories for p in statement_problems(e, doc)]
        return out + [Failure("G-I2", rel, f"{rid} {msg}", rem) for rid, rel, msg, rem in [*retire_problems(e, stories), *uncounted_words(e, stories)]]

    def remedy(rid: str) -> str:
        return f"a story's provenance is set at `record new` and never rewritten: record the story again with the right actor, date and status and the owner's words as they are (`record new story`), then retire this one: {retire_hint(rid)}"

    out += [Failure("G-I2", rel, f"{rid}: {p}", remedy(rid)) for rid, rel, doc in stories for p in story_problems(doc)]
    out += [Failure("G-I2", rel, f"{rid} {msg}", rem) for rid, rel, msg, rem in retire_problems(e, stories)]
    return out + [Failure("G-I2", rel, f"{rid} {msg}", rem) for rid, rel, msg, rem in confirm_problems(e, stories)]


def _criteria(e: Engine, guard: str) -> tuple[list[Criterion], list[Failure]]:
    """The criterion rows of `[working] criteria`, and ``guard``'s failures when the file is missing,
    a table of criteria cannot be read, or it yields no rows (the table changed under the pattern)."""
    rel = e.w.criteria
    path = e.root / rel
    if not path.is_file():
        return [], [Failure(guard, CONFIG_NAME, f"[working] criteria names {rel}, which does not exist", "fix the path, or create the criteria file (FRAMEWORK §3.3)")]
    rows, problems = criteria_rows(_text(path))
    out = [Failure(guard, rel, p, remedy) for p, remedy in problems]
    if not rows and not problems:
        out.append(Failure(guard, rel, "no criterion rows: no table row starts with an id (`| AC-1 | ... |`), so nothing is traced", "write the criteria as table rows led by their ids, with `from` and `status` columns (FRAMEWORK §3.3)"))
    return rows, out


def _board_open(e: Engine) -> list[str]:
    """The text of every open board item (tasks and questions may share a directory)."""
    paths = sorted({p for k in e.w.board for p in e.store._files(e.store.config.kind(k))})
    return [t for t in (_text(p) for p in paths) if not _deprecated(t)]


def specified(e: Engine) -> list[Failure]:
    """G-T1: every `live` story is the source (`from`) of at least one criterion that is not
    retired; every `unspecified` story is named by an open board item (the task to specify it).
    Off while `stories` or `[working] criteria` is unset; red when the criteria file is missing or
    yields no rows.

    Not checked: whether the board item that names an `unspecified` story is the task to specify
    it or a passing mention (judgement; the session reads the item at intake), and stories in
    other statuses (`unconfirmed` waits on the owner, `retired` is history)."""
    if not (e.store.config.guards.stories and e.w.criteria):
        return []
    rows, out = _criteria(e, "G-T1")
    if not rows:
        return out  # no criterion could be read: one red for the file, not one per story
    sourced = {rid for r in rows if r.status != "retired" for rid in ID_RE.findall(r.source)}
    board: list[str] | None = None
    for rid, rel, doc in _stories(e):
        status = doc.get("story_status")
        if status == "live" and doc.get("invented") and statements(e):  # an invented story illustrates an idea no owner words back: it needs no criterion (CE-349)
            continue
        if status == "live" and rid not in sourced:
            old = [str(s) for s in D.as_list(doc.get("supersedes")) if str(s) in sourced]
            remedy = (f"it replaced {', '.join(old)}: add {rid} to the `from` cell of the criteria that come from {', '.join(old)} in {e.w.criteria}, or draft its own"
                      if old else f"draft its criteria as `planned` rows of {e.w.criteria} with `from` {rid} (FRAMEWORK §6.2 step 3)")
            out.append(Failure("G-T1", rel, f"{rid} is live but no criterion comes from it", remedy))
        elif status == "unspecified":
            board = _board_open(e) if board is None else board
            if not any(re.search(rf"(?<![\w-]){re.escape(rid)}(?![\w-])", t) for t in board):
                out.append(Failure("G-T1", rel, f"{rid} is unspecified and no open board item names it", f"`task new` the work to specify {rid}; an owner question only if what the story means is unclear (FRAMEWORK §3.4)"))
    return out


def claim_sites(e: Engine) -> tuple[dict[str, tuple[str, int]], list[Failure]]:
    """``claim_lines`` cut to each id's first claim, which is what `claims` reads at rest."""
    found, out = claim_lines(e)
    return {cid: sites[0] for cid, sites in found.items()}, out


def claim_lines(e: Engine) -> tuple[dict[str, list[tuple[str, int]]], list[Failure]]:
    """G-T2's claim scan: each criterion id the `[guards] claim` pattern finds in the files under
    `[guards] tests` -> every (repo-relative path, line) claiming it, in file-name order; and a
    G-T2 failure for each listed path that does not exist. `criterion new` and `criterion set` read
    it at the write, before a row is made `tested` or `manual` (CE-42, CE-314). Empty while `tests`
    is unset."""
    g = e.store.config.guards
    pattern = re.compile(g.claim)
    found: dict[str, list[tuple[str, int]]] = {}
    out: list[Failure] = []
    for rel in g.tests:
        p = e.root / rel
        if not p.exists():
            out.append(Failure("G-T2", CONFIG_NAME, f"[guards] tests names {rel}, which does not exist", f"fix the path, or {INTENT_OFF}"))
            continue
        files = [p] if p.is_file() else sorted(f for f in p.rglob("*") if f.is_file() and f.suffix != ".pyc" and not SKIP_DIRS.intersection(f.relative_to(e.root).parts))
        for f in files:
            for n, line in enumerate(_text(f).split("\n"), 1):
                for m in pattern.finditer(line):
                    found.setdefault(m.group(1), []).append((f.relative_to(e.root).as_posix(), n))
    return found, out


def claims(e: Engine) -> list[Failure]:
    """G-T2: every `tested` or `manual` criterion is claimed by a test or driver (the `[guards]
    claim` pattern, in the files under `[guards] tests`), every claim names a criterion row, and
    every row's status is from the vocabulary. Off while `tests` is unset; red when it is set
    without `[working] criteria` (half set), a listed path is missing, the criteria file yields no rows, or the pattern
    finds no claim at all (it does not fit the repo's test syntax).

    Not checked: that a claiming test checks its criterion (a skipped test, an assert that cannot
    fail): the sabotage rule (P7) covers that by hand, mutation (G-T5) later; and tests that claim
    nothing (a test may be internal, FRAMEWORK §3.4)."""
    g = e.store.config.guards
    if g.tests and not e.w.criteria:  # half set: the guard would be off under a clean lint
        missing = [rel for rel in g.tests if not (e.root / rel).exists()]
        return [Failure("G-T2", CONFIG_NAME, "[guards] tests is set but [working] criteria is not, so no claim is traced", f"set [working] criteria to the criteria file, or {INTENT_OFF}")] + [Failure("G-T2", CONFIG_NAME, f"[guards] tests names {rel}, which does not exist", f"fix the path, or {INTENT_OFF}") for rel in missing]
    if not (g.tests and e.w.criteria):
        return []
    rows, out = _criteria(e, "G-T2")
    found, missing = claim_sites(e)
    out += missing
    if not found and not out:
        out.append(Failure("G-T2", CONFIG_NAME, f"[guards] claim matched nothing under {', '.join(g.tests)}, so no test is traced", "fit the pattern to the repo's test syntax (one group: the criterion id), or fix the paths"))
    ids = {r.id for r in rows}
    for r in rows:
        if r.status not in CRITERION_STATUSES:
            out.append(Failure("G-T2", e.w.criteria, f"line {r.line}: {r.id} has status `{r.status}`, none of {', '.join(CRITERION_STATUSES)}", "use a status from the vocabulary (FRAMEWORK §3.3)"))
        elif r.status in CLAIMED and found and r.id not in found:
            out.append(Failure("G-T2", e.w.criteria, f"line {r.line}: {r.id} is `{r.status}` but no test or driver claims it", "claim it in the test that checks it, once that test has been seen red with the behaviour broken (P7), or set the row back to `planned`"))
    for cid, (where, n) in sorted(found.items()):
        if rows and cid not in ids:
            out.append(Failure("G-T2", where, f"line {n}: claims {cid}, which is not a row of {e.w.criteria}", "claim an id that is a row, or add the row (ids are never reused, P3)"))
    return out


def sources(e: Engine) -> list[Failure]:
    """G-T6: every criterion's source cell (`from`) names at least one id, and each is a story
    (`[guards] stories`) or a decision (`[working] decision`). A criterion's actor is its
    source's, so resolving the source is the whole check. Off while `stories` or `[working]
    criteria` is unset; red when the criteria file is missing or yields no rows.

    Not checked: whether the criterion follows from its source (judgement, at intake), and text in
    the source cell that is not an id."""
    if not (e.store.config.guards.stories and e.w.criteria):
        return []
    rows, out = _criteria(e, "G-T6")
    known, names = source_ids(e)
    for r in rows:
        for msg, remedy in source_problems(r.id, r.source, known, names):
            out.append(Failure("G-T6", e.w.criteria, f"line {r.line}: {msg}", remedy))
    return out


def source_ids(e: Engine) -> tuple[set[str], str]:
    """The ids a criterion's source may name: every story (`[guards] stories`) and decision
    (`[working] decision`); and their series, for a remedy (`US-n or DEC-n`). Empty while
    `stories` is unset."""
    st = e.store
    if not st.config.guards.stories:
        return set(), ""
    kinds = [st.config.kind(st.config.guards.stories)] + ([st.config.kind(e.w.decision)] if e.w.decision else [])
    return {rid for k in kinds for p in st._files(k) if (rid := st._id_of(k, p))}, " or ".join(f"{k.prefix}-n" for k in kinds)


def source_problems(cid: str, source: str, known: set[str], names: str) -> list[tuple[str, str]]:
    """G-T6 on one criterion's source cell, as (message, remedy): it names at least one id, and
    each is in ``known`` (``source_ids``). `sources` reads it at rest, and `criterion new` and
    `criterion set --from` at the write (CE-42)."""
    refs = ID_RE.findall(source)
    if not refs:
        return [(f"{cid} names no source (`{source}`)", f"name the story or decision it comes from ({names}) in its `from` cell")]
    return [(f"{cid} comes from {ref}, which is neither a story nor a decision", f"name a {names} that exists") for ref in refs if ref not in known]


def unnamed_on_board(e: Engine, ids: list[str]) -> list[str]:
    """The ids of ``ids`` no open board item names as a whole word: what G-T8 and the criterion
    writes share."""
    board = _board_open(e)
    return [i for i in ids if not any(re.search(rf"(?<![\w-]){re.escape(i)}(?![\w-])", t) for t in board)]


def unautomated(e: Engine) -> list[Failure]:
    """G-T8: every `manual` criterion is named by an open board item, the task to automate its
    driver (FRAMEWORK P19, CE-206). Off while `[working] criteria` or `[working] board` is unset.

    Not checked: whether the item that names it is that task or a passing mention, and closing the
    last one (refused by nothing; lint reports it next). A missing or empty criteria file is G-T1's
    and G-T2's to report."""
    rel = e.w.criteria
    if not (rel and e.w.board and (e.root / rel).is_file()):
        return []
    manual = [r for r in criteria_rows(_text(e.root / rel))[0] if r.status == "manual"]
    unnamed = set(unnamed_on_board(e, [r.id for r in manual])) if manual else set()
    return [Failure("G-T8", rel, f"line {r.line}: {r.id} is manual and no open board item names it",
                    f"`task new` the work that automates its driver and name {r.id} in it, or name {r.id} in a comment on the open task that will")
            for r in manual if r.id in unnamed]


def intent(e: Engine) -> list[Failure]:
    return goals(e) + story_fields(e) + delegated_rulings(e) + decision_titles(e) + specified(e) + claims(e) + sources(e) + unautomated(e)
