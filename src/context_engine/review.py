"""Design reviews and the residual-risk register (FRAMEWORK P17, P18, §5.2, §7.4; CE-23).

A board item above the threshold carries ``review: [<trigger>, ...]`` (the triggers are
``[working] review_triggers``) and a ``## Design review`` section in this line format::

    affects: <who can be hurt>
    - eliminated: <risk>
    - reduced: <risk> | rung: <rung> | control: <guard or rule>
    - residual: <risk> | rung: <rung> | why: <why not eliminated> | control: <guard or rule>
    F: <forecast the upkeep>
    A: <as simple as possible>
    M: <minimise interventions>
    E: <enable through standard components>

``task promote <id> NOW`` refuses while :func:`problems` finds anything, and ``task close``
appends every ``residual:`` line to the register: one markdown file of ``## <prefix>-n: <risk>``
entries, appended idempotently (keyed on the task id and the risk text). The prefix is the one the
register's entries use (``series``), ``RISK`` for a new register (FRAMEWORK P3, DEC-233). An entry
no longer live is retired in place (:func:`retire`, ``register retire``), never deleted (CE-196).

The engine's own register ships inside the package (:data:`PACKAGED`), so a repo the engine is
pointed at can read it (``register show --engine``). That is how the engine hands its residual
risks over to every repo that adopts it (P17: regulations 7 and 11 of Singapore's Design for
Safety Regulations).

Deliberately not here: deciding whether a task is above the threshold (its author declares it),
and turning the register into a record kind.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from .errors import Refusal

SECTION = "Design review"
CLASSES = ("eliminated", "reduced", "residual")
RUNGS = ("eliminate", "reduce", "collective", "individual")  # P17's ladder, strongest first
FAME = ("F", "A", "M", "E")
RISK_KEYS = ("rung", "why", "control", "affects")
ENTRY_FIELDS = ("affects", "why not eliminated", "control", "from")  # G-W13's required fields
SHOWN = (*ENTRY_FIELDS, "merged", "retired")  # what `register show` prints, in this order (CE-196)
PACKAGED = "REGISTER.md"  # package data: the engine's own register, handed over with it
TEMPLATE = """affects: <who can be hurt: the building session, the next session, the owner, a person using plain git, every deployed repo>
- eliminated: <a risk the design cannot produce>
- reduced: <risk> | rung: <reduce|collective> | control: <the refusal, guard or rule, by name>
- residual: <risk> | rung: <reduce|collective|individual> | why: <why it was not eliminated> | control: <the guard or rule, by name>
F: <what will need doing to it later (an upgrade, adoption, a migration, a rollback), by whom, how often, and what makes it stale>
A: <how it stays as simple as possible: the fewest steps, one command, a by-hand path short enough to follow>
M: <which forms keep it from drifting>
E: <which standard components it reuses: one engine, one record format, one name per operation, one runbook section>"""
PREFIX = "RISK"  # a new register's id prefix: the standard one (config.py::STANDARD_PREFIXES, pinned equal by a test)


def header(prefix: str = PREFIX) -> str:
    """A new register's opening lines, naming its id series."""
    return f"""# Residual-risk register

LIVING. Residual risks (FRAMEWORK P17, §7.4): each is a risk that was not reasonably practicable to
eliminate, with whom it affects, why it stays, the control that holds it and where it came from.
`task close` appends the residuals of a task's `## Design review`; edit an entry only when the
code changes. Ids are `{prefix}-n`, never reused.
"""


HEADER = header(PREFIX)

_RISK = re.compile(r"^- ([A-Za-z]+):\s*(.*)$")
_ENTRY = re.compile(r"^## ([A-Z]+-(\d+)):[ \t]*(.*)$", re.MULTILINE)  # any prefix: a register kept from before keeps its own
_FIELD = re.compile(r"^- \*\*(.+?):\*\*[ \t]*(.*)$", re.MULTILINE)
# a retired entry's heading: `(retired <session>: <why>) <risk>` (CE-196, INV-97's hand form)
_RETIRED = re.compile(r"^\(retired ([^\s:()]+): ([^()]*)\)[ \t]*(.*)$")


@dataclass
class Risk:
    cls: str
    text: str
    fields: dict[str, str] = field(default_factory=dict)


@dataclass
class Review:
    affects: str | None = None
    risks: list[Risk] = field(default_factory=list)
    fame: dict[str, str] = field(default_factory=dict)
    bad: list[str] = field(default_factory=list)  # lines that do not parse

    @property
    def residuals(self) -> list[Risk]:
        return [r for r in self.risks if r.cls == "residual"]


def parse(section: str) -> Review:
    rv = Review()
    for raw in section.replace("\r\n", "\n").splitlines():
        line = raw.strip()
        if not line:
            continue
        if raw.startswith("- "):
            m = _RISK.match(raw)
            if not m:
                rv.bad.append(f"line {line[:60]!r} is not `- <class>: <risk>`")
                continue
            text, *parts = [p.strip() for p in m.group(2).split(" | ")]
            fields = {}
            for p in parts:
                k, sep, v = p.partition(":")
                if not sep:
                    rv.bad.append(f"field {p[:40]!r} in the {m.group(1)} line is not `key: value`")
                    continue
                fields[k.strip().lower()] = v.strip()
            rv.risks.append(Risk(m.group(1).lower(), text, fields))
            continue
        key, sep, value = line.partition(":")
        if sep and key.strip().lower() == "affects":
            rv.affects = value.strip()
        elif sep and key.strip() in FAME:
            rv.fame[key.strip()] = value.strip()
        elif not raw.startswith((" ", "\t")):  # an indented line continues the one above
            rv.bad.append(f"line {line[:60]!r} is not `affects:`, a `- <class>:` risk or an F/A/M/E line")
    return rv


def problems(rv: Review | None, section: str | None = None) -> list[str]:
    """Every reason the review is not ready, in reading order. Empty means valid."""
    if rv is None:
        return [f"there is no `## {SECTION}` section"]
    out = list(rv.bad)
    template = {ln.strip() for ln in TEMPLATE.splitlines()}
    if section is not None and any(ln.strip() in template for ln in section.splitlines()):
        out.append("the template's placeholder text is still there")
    if not rv.affects:
        out.append("no `affects:` line naming who can be hurt")
    if not rv.risks:
        out.append("no risk line (`- eliminated:`, `- reduced:` or `- residual:`)")
    for r in rv.risks:
        name = f"the {r.cls} risk {r.text[:40]!r}"
        if r.cls not in CLASSES:
            out.append(f"{name} has class {r.cls!r}, not one of {', '.join(CLASSES)}")
            continue
        if not r.text:
            out.append(f"a {r.cls} line names no risk")
        unknown = [k for k in r.fields if k not in RISK_KEYS]
        if unknown:
            out.append(f"{name} has unknown field {unknown[0]!r} (use {', '.join(RISK_KEYS)})")
        if r.cls in ("reduced", "residual"):
            rung = r.fields.get("rung")
            if rung not in RUNGS:
                out.append(f"{name} has no rung from the P17 ladder ({', '.join(RUNGS)})")
            elif r.cls == "residual" and rung == "eliminate":
                out.append(f"{name} is at rung eliminate, so it is not residual")
            elif r.cls == "reduced" and rung == "individual":
                out.append(f"{name} is controlled only at rung individual, so it is residual: write it as `- residual:` with `why:` (P17)")
        if r.cls == "residual":
            for k in ("why", "control"):
                if not r.fields.get(k):
                    out.append(f"{name} has no `{k}:`")
    for k in FAME:
        if not rv.fame.get(k):
            out.append(f"no `{k}:` line (F.A.M.E., P18)")
    return out


def read(body: str) -> tuple[Review | None, str | None]:
    """The parsed review of a record body, and the raw section (None, None when absent)."""
    from . import okf

    section = okf.get_section(body, SECTION)
    return (None, None) if section is None else (parse(section), section)


def check(body: str) -> tuple[Review | None, list[str]]:
    rv, section = read(body)
    return rv, problems(rv, section)


# -- the register ------------------------------------------------------------------------


@dataclass
class Entry:
    """One ``## <id>: <heading>`` block. ``risk`` is the bare risk, a retired marker parsed off,
    so G-W13 and a re-close's idempotency key on it whether or not it is retired (CE-196);
    ``head`` is the heading as written."""

    id: str
    n: int
    risk: str
    fields: dict[str, str]
    head: str = ""

    @property
    def source(self) -> str:
        """The task id in ``from:``, e.g. ``CE-3`` from ``CE-3, session 2026-10-12b``."""
        return self.fields.get("from", "").split(",")[0].strip()

    @property
    def retired(self) -> bool:
        """It has a ``retired:`` line."""
        return bool(self.fields.get("retired"))

    @property
    def marked(self) -> bool:
        """Its heading says ``(retired <session>: <why>)`` (G-W13 checks the two agree)."""
        return bool(_RETIRED.match(self.head))


def entries(text: str) -> list[Entry]:
    text = text.replace("\r\n", "\n")
    heads = list(_ENTRY.finditer(text))
    out = []
    for i, m in enumerate(heads):
        block = text[m.end() : heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        fields = {k.strip().lower(): v.strip() for k, v in _FIELD.findall(block)}
        raw = m.group(3).strip()
        marker = _RETIRED.match(raw)
        risk = marker.group(3).strip() if marker else raw
        out.append(Entry(m.group(1), int(m.group(2)), risk, fields, head=raw))
    return out


def key(source: str, risk: str) -> tuple[str, str]:
    return (source, " ".join(risk.split()))


def next_id(es: list[Entry], floor: int = 0) -> int:
    """One above the highest number in the register, whatever its prefix, and ``floor`` (the
    highest ever issued)."""
    return max([floor, *(e.n for e in es)]) + 1


def series(es: list[Entry], logged: str = "") -> str:
    """The prefix the register's next id takes (DEC-233): the one its entries use; with none, the
    prefix of the last id the op log handed out (``logged``: a register deleted and made again);
    with neither, ``PREFIX``. Entries in two prefixes refuse: the next id is not clear."""
    have = sorted({e.id.rsplit("-", 1)[0] for e in es})
    if len(have) > 1:
        raise Refusal(f"the register's entries use {len(have)} id prefixes ({', '.join(have)}), so the next id is not clear",
                      "rename the entries to one prefix by hand, each keeping its number (FRAMEWORK P3), then close again")
    return have[0] if have else (logged or PREFIX)


def render(n: int, risk: Risk, affects: str, source: str, session: str, prefix: str = PREFIX) -> str:
    return (
        f"## {prefix}-{n}: {risk.text}\n\n"
        f"- **affects:** {risk.fields.get('affects') or affects}\n"
        f"- **why not eliminated:** {risk.fields['why']}\n"
        f"- **control:** {risk.fields['rung']}: {risk.fields['control']}\n"
        f"- **from:** {source}, session {session}\n"
    )


def append(text: str | None, rv: Review, source: str, session: str, floor: int = 0, logged: str = "") -> tuple[str, list[str]]:
    """The register text with every residual of ``rv`` not already in it, and the new ids.
    Idempotent: a residual already filed from ``source`` with the same risk text is skipped.
    New ids start above ``floor``, the highest number ever issued, so none is reused; their prefix
    is ``series``' (``logged``: the prefix of the last id the op log handed out)."""
    fresh = text is None or not text.strip()
    es = [] if fresh else entries(text)
    prefix = series(es, logged)
    text = header(prefix) if fresh else text.replace("\r\n", "\n")
    have = {key(e.source, e.risk) for e in es}
    n = next_id(es, floor)
    added = []
    for r in rv.residuals:
        if key(source, r.text) in have:
            continue
        text = text.rstrip("\n") + "\n\n" + render(n, r, rv.affects or "", source, session, prefix)
        have.add(key(source, r.text))
        added.append(f"{prefix}-{n}")
        n += 1
    return text, added


def _block(text: str, rid: str) -> tuple[re.Match, int]:
    """The heading match of entry ``rid`` and the end of its block (the next heading, or the end)."""
    heads = list(_ENTRY.finditer(text))
    for i, m in enumerate(heads):
        if m.group(1) == rid:
            return m, heads[i + 1].start() if i + 1 < len(heads) else len(text)
    raise KeyError(rid)


def _add_line(text: str, rid: str, line: str) -> str:
    """``line`` added after the last ``- **x:**`` line of entry ``rid`` (after its heading, a blank
    line between, when it has none)."""
    m, end = _block(text, rid)
    last = [f for f in _FIELD.finditer(text, m.end(), end)]
    at = last[-1].end() if last else m.end()
    return text[:at] + ("\n" if last else "\n\n") + line + text[at:]


def retire(text: str, rid: str, note: str, session: str, actor: str, into: str = "") -> str:
    """The register text with entry ``rid`` retired in place (CE-196, INV-97's hand form): its
    heading becomes ``## <rid>: (retired <session>: <note>) <risk>`` and its block gains a last
    ``- **retired:**`` line; with ``into``, that entry's ``- **merged:**`` line is extended, or
    added. Every other byte is kept (CRLF is read as LF). The caller checks both entries exist,
    are live and differ, and that ``note`` is one line without brackets."""
    text = text.replace("\r\n", "\n")
    m, _ = _block(text, rid)
    text = text[: m.start(3)] + f"(retired {session}: {note}) {m.group(3).strip()}" + text[m.end(3) :]
    text = _add_line(text, rid, f"- **retired:** session {session} ({actor}): {note}; kept so its id is never reused")
    if into:
        folded = f"{rid} folded into this entry, session {session}"
        t, end = _block(text, into)
        merged = [f for f in _FIELD.finditer(text, t.end(), end) if f.group(1).strip().lower() == "merged"]
        if merged:
            f = merged[-1]
            text = text[: f.start()] + f.group(0).rstrip() + f"; {folded}" + text[f.end() :]
        else:
            text = _add_line(text, into, f"- **merged:** {folded}")
    return text


def entry_problems(es: list[Entry]) -> list[str]:
    out = []
    seen: set[str] = set()
    numbers: dict[int, str] = {}  # a number is one risk's, whatever the prefix (DEC-233)
    for e in es:
        if e.id in seen:
            out.append(f"{e.id} is used by two entries")
        elif e.n in numbers:
            out.append(f"{e.id} reuses the number of {numbers[e.n]}")
        seen.add(e.id)
        numbers.setdefault(e.n, e.id)
        if not e.risk:
            out.append(f"{e.id} names no risk")
        for f in ENTRY_FIELDS:
            if not e.fields.get(f):
                out.append(f"{e.id} has no `{f}:` line")
        if e.marked and not e.retired:
            out.append(f"{e.id} says retired in its heading but has no `retired:` line")
        elif e.retired and not e.marked:
            out.append(f"{e.id} has a `retired:` line but its heading does not say `(retired <session>: <why>)`")
    return out


def packaged() -> Path:
    """The register shipped with the engine (package data)."""
    return Path(str(resources.files("context_engine").joinpath(PACKAGED)))


def summary(text: str, where: str) -> str:
    """`register show`: the count (every entry, retired ones too: their ids are never reused),
    `, M retired` when any is, then each entry's heading as written and its ``SHOWN`` lines."""
    es = entries(text)
    gone = sum(e.retired or e.marked for e in es)
    lines = [f"register {where}: {len(es)} residual risk{'s' if len(es) != 1 else ''}" + (f", {gone} retired" if gone else "")]
    for e in es:
        lines.append(f"\n{e.id}: {e.head or e.risk}")
        lines += [f"  {f}: {e.fields[f]}" for f in SHOWN if e.fields.get(f)]
    return "\n".join(lines)
