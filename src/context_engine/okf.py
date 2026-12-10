"""OKF markdown records: frontmatter read with ruamel, written surgically.

A record is ``---\\n<yaml>\\n---\\n<body>``. Reading parses the frontmatter with ruamel's
round-trip loader. Writing never re-dumps the whole frontmatter: ruamel does not reproduce flow
mappings byte for byte (``{ by: x }`` comes back as ``{by: x}``), so only the keys an operation
changes are re-serialised and every other line is kept verbatim (AC-1, AC-2).

Line endings: the document is handled with ``\\n`` inside and written back with the line ending
it was read with, because a Windows checkout with ``core.autocrlf`` holds CRLF files.

Deliberately not handled: nested edits (a write replaces a whole top-level key), and files that
mix CRLF and LF (they are written back with the dominant ending).
"""

from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass, field
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq

from .errors import Refusal

SPEC_VERSION = "0.3"  # the OKF version this engine writes and lints against (CE-269, DEC-372); a spec bump must touch it

# The top-level keys OKF v0.3 defines, each with its value's shape (G-D14): str; path (a link target);
# list; mapping; instant (a timestamp: G-D4 owns its value, G-D14 checks only that it is not a container).
DEFINED_KEYS = {
    "type": "str", "title": "str", "description": "str", "status": "str", "runtime": "str",
    "resource": "path", "superseded_by": "path", "computation": "path",
    "tags": "list", "sources": "list", "verified": "list", "parameters": "list",
    "generated": "mapping", "executor": "mapping", "attester": "mapping", "usage_window": "mapping",
    "stale_after": "instant",
}
# The keys a bundle's own index.md may carry (§8.1); used by G-D11 and G-D14 from CE-269 step 3
INDEX_KEYS = ("okf_version", "title", "description", "license")
# Which config field types (config.py::FIELD_TYPES) can hold each shape
CONFIG_FITS = {"str": ("str",), "path": ("path",), "list": ("list",), "instant": ("str",), "mapping": ()}
# Shapes read and only noticed (orient) for one framework release: removed at framework 0.7 (CE-269, DEC-372).
# key -> the old shape name a record or a config type used (a list-valued `superseded_by`)
DEPRECATED_SHAPES = {"superseded_by": "list"}


def shape_problem(key: str, value: Any) -> str | None:
    """None when ``value`` suits OKF's shape for ``key`` (or the key is not defined, or the value is
    absent, null, "" or []: §11.2 rule 1); else what is wrong. A scalar or a bare mapping where a list
    is defined is taken (§11.2 rule 2). Not checked: what a path points at, an instant's value."""
    shape = DEFINED_KEYS.get(key)
    if shape is None or value is None or value == "" or (isinstance(value, (list, tuple)) and not value):
        return None
    got = "list" if isinstance(value, list) else "mapping" if isinstance(value, dict) else type(value).__name__
    if shape in ("str", "path"):
        return None if isinstance(value, str) else f"`{key}` is a {got}, but OKF v0.3 defines it as a {'string' if shape == 'str' else 'path string'}"
    if shape == "list":
        return None if isinstance(value, (list, tuple, str, dict)) else f"`{key}` is a {got}, but OKF v0.3 defines it as a list"
    if shape == "mapping":
        return None if isinstance(value, dict) else f"`{key}` is a {got}, but OKF v0.3 defines it as a mapping"
    return None if not isinstance(value, (list, tuple, dict)) else f"`{key}` is a {got}, but OKF v0.3 defines it as one timestamp"


AMENDMENTS_HEADING = re.compile(r"^## Amendments[ \t]*$", re.MULTILINE)


def _yaml() -> YAML:
    y = YAML()  # round-trip mode: keeps comments, key order and quoting on read
    y.preserve_quotes = True
    y.width = 4096  # never fold a long title onto a second line
    return y


@dataclass
class Document:
    """One parsed record. ``fm_lines`` excludes the ``---`` fences; each line ends in ``\\n``."""

    fm_lines: list[str] | None  # None: the file has no frontmatter at all
    body: str
    newline: str
    raw: str | None = None  # the exact text read, kept while the document is unmodified
    data: CommentedMap = field(default_factory=CommentedMap)

    @property
    def dirty(self) -> bool:
        return self.raw is None

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    # -- frontmatter edits -------------------------------------------------------------

    def _spans(self) -> dict[str, tuple[int, int]]:
        """Line span [start, end) of each top-level key, excluding trailing blank/comment lines."""
        keys = list(self.data.keys())
        starts = [self.data.lc.key(k)[0] for k in keys]
        spans = {}
        for i, k in enumerate(keys):
            end = starts[i + 1] if i + 1 < len(keys) else len(self.fm_lines)
            while end - 1 > starts[i] and _is_filler(self.fm_lines[end - 1]):
                end -= 1
            spans[k] = (starts[i], end)
        return spans

    def set(self, key: str, value: Any) -> None:
        """Set one top-level key, keeping every other line verbatim."""
        if self.fm_lines is None:
            self.fm_lines = []
        spans = self._spans()
        if key in spans:
            start, end = spans[key]
            new = dump_key(key, value)
            eol = _eol_comment(self.data, key, self.fm_lines[start])
            if eol and len(new) == 1 and end - start == 1:
                new = [new[0].rstrip("\n") + eol + "\n"]
            self.fm_lines[start:end] = new
        else:
            self.fm_lines.extend(dump_key(key, value))
        self._reparse()

    def delete(self, key: str) -> None:
        if self.fm_lines is None:
            return
        spans = self._spans()
        if key in spans:
            start, end = spans[key]
            del self.fm_lines[start:end]
            self._reparse()

    def set_body(self, body: str) -> None:
        self.body = body
        self.raw = None

    def _reparse(self) -> None:
        self.data = _load("".join(self.fm_lines))
        self.raw = None

    # -- output ------------------------------------------------------------------------

    def render(self) -> str:
        if self.raw is not None:
            return self.raw
        if self.fm_lines is None:
            text = self.body
        else:
            text = "---\n" + "".join(self.fm_lines) + "---\n" + self.body
        return text.replace("\n", self.newline) if self.newline != "\n" else text


def _is_filler(line: str) -> bool:
    s = line.strip()
    return not s or s.startswith("#")


def _eol_comment(data: CommentedMap, key: str, line: str) -> str:
    """The end-of-line comment on a key's line with the spaces before it, e.g. ``   # pending``.

    Taken from the original line: ruamel's comment token drops the spaces in front of it."""
    item = data.ca.items.get(key)
    if not item or len(item) < 3 or item[2] is None:
        return ""
    col = item[2].start_mark.column
    line = line.rstrip("\n")
    if col >= len(line) or line[col] != "#":
        return ""
    lead = len(line[:col]) - len(line[:col].rstrip())
    return line[col - lead :] if lead else " " + line[col:]


def _load(text: str) -> CommentedMap:
    try:
        data = _yaml().load(text) if text.strip() else CommentedMap()
    except Exception as exc:  # ruamel raises several unrelated types
        raise Refusal(
            f"frontmatter is not valid YAML ({type(exc).__name__}: {str(exc).splitlines()[0]})",
            "quote any value that contains ': ' or starts with a YAML indicator, then retry",
        ) from exc
    if not isinstance(data, CommentedMap):
        raise Refusal("frontmatter is not a mapping", "make the frontmatter `key: value` lines")
    return data


def dump_key(key: str, value: Any) -> list[str]:
    """Serialise one top-level ``key: value``. Lists and maps of scalars come out in flow style."""
    if isinstance(value, (list, tuple)):
        seq = CommentedSeq(value)
        seq.fa.set_flow_style()
        value = seq
    elif isinstance(value, dict) and not isinstance(value, CommentedMap):
        m = CommentedMap(value)
        m.fa.set_flow_style()
        value = m
    out = io.StringIO()
    _yaml().dump({key: value}, out)
    text = out.getvalue()
    if value is None:  # ruamel writes `key:` with a trailing space on some versions
        text = f"{key}:\n"
    return text.splitlines(keepends=True)


def parse(text: str) -> Document:
    """Parse a record. Text without a frontmatter fence parses with empty frontmatter."""
    newline = "\r\n" if text.count("\r\n") * 2 > text.count("\n") else "\n"
    norm = text.replace("\r\n", "\n")
    if not norm.startswith("---\n"):
        return Document(fm_lines=None, body=norm, newline=newline, raw=text)
    end = norm.find("\n---\n", 3)
    if end == -1:
        if norm.endswith("\n---"):
            end = len(norm) - 4
        else:
            raise Refusal("frontmatter has no closing `---` line", "add a `---` line after the last key")
    fm = norm[4 : end + 1]
    body = norm[end + 5 :]
    return Document(
        fm_lines=fm.splitlines(keepends=True), body=body, newline=newline, raw=text, data=_load(fm)
    )


def read_head(path) -> Document:
    """Parse only a record's frontmatter: the file is read up to its closing fence, never further.

    Listing reads every record, so it must not pay for (or choke on) bodies (AC-13)."""
    lines: list[bytes] = []
    with open(path, "rb") as f:
        if f.readline().rstrip(b"\r\n") != b"---":
            return Document(fm_lines=None, body="", newline="\n")
        for line in f:
            if line.rstrip(b"\r\n") == b"---":
                break
            lines.append(line)
        else:  # unnamed, as `parse` says it: the caller names the file (CE-161)
            raise Refusal("frontmatter has no closing `---` line", "add a `---` line after the last key")
    try:
        fm = b"".join(lines).decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError as e:
        raise Refusal(f"frontmatter is not UTF-8 ({e.reason} at byte {e.start} of it)", "save the file as UTF-8") from None
    return Document(fm_lines=fm.splitlines(keepends=True), body="", newline="\n", data=_load(fm))


# G-D15 (CE-247): the C0 control bytes and DEL, less TAB, LF and CR. Scanned over bytes, so 0x80-0xFF (UTF-8
# continuation bytes) are never touched; C1 controls (U+0080-U+009F) are two such bytes and out of scope.
CONTROL_BYTE_RE = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def control_hits(data: bytes) -> list[tuple[int, int, int]]:
    """Each C0 control byte or DEL in ``data`` except TAB, LF and CR, as (line, byte in the line, value), both
    numbers counted from 1, in order."""
    hits: list[tuple[int, int, int]] = []
    for m in CONTROL_BYTE_RE.finditer(data):
        line = data.count(b"\n", 0, m.start())
        hits.append((line + 1, m.start() - (data.rfind(b"\n", 0, m.start()) + 1) + 1, data[m.start()]))
    return hits


def has_frontmatter(doc: Document) -> bool:
    return doc.fm_lines is not None


def new_document(fields: dict[str, Any], body: str, newline: str = "\n") -> Document:
    lines: list[str] = []
    for k, v in fields.items():
        lines.extend(dump_key(k, v))
    body = "\n" + body.strip("\n") + "\n" if body.strip() else ""
    doc = Document(fm_lines=lines, body=body, newline=newline, raw=None)
    doc.data = _load("".join(lines))
    return doc


# -- append-only bodies (G-D10) -----------------------------------------------------------


def original_body(body: str) -> str:
    """The part of a body that may never change: everything above ``## Amendments``."""
    norm = body.replace("\r\n", "\n")
    m = AMENDMENTS_HEADING.search(norm)
    return norm[: m.start()] if m else norm


def canonical(body: str) -> str:
    """The bytes ``body_sha`` hashes: the original body, LF, stripped of outer newlines, plus one."""
    return original_body(body).strip("\n") + "\n"


def body_sha(body: str) -> str:
    """Hash of the original body, independent of line endings and surrounding blank lines (AC-7)."""
    return "sha256:" + hashlib.sha256(canonical(body).encode("utf-8")).hexdigest()


# -- corrections: bracketed insertions (DEC-13, FRAMEWORK §6.5) ---------------------------

# An amendment line `- **<key> (<actor>):** corrected: at <offset> (+<length>) inserted "<[text]>" after "<anchor>"`.
# The offset counts characters of ``canonical(body)`` at the time of the correction, so undoing
# the corrections newest first gives back the words as typed, exactly.
CORRECTED_RE = re.compile(r"^- \*\*\S+ \([^\n]*?\):\*\* corrected: at (\d+) \(\+(\d+)\) inserted \"", re.MULTILINE)


def corrections(body: str) -> list[tuple[int, str]]:
    """Every logged insertion, oldest first, as (offset, inserted text including its brackets)."""
    norm = body.replace("\r\n", "\n")
    m = AMENDMENTS_HEADING.search(norm)
    if not m:
        return []
    tail = norm[m.start() :]
    return [(int(c.group(1)), tail[c.end() : c.end() + int(c.group(2))]) for c in CORRECTED_RE.finditer(tail)]


def strip_corrections(body: str) -> str:
    """The original body as first stamped (``canonical`` form): every logged insertion removed,
    newest first. Raises ValueError when a logged insertion is not where its line says."""
    text = canonical(body)
    for pos, ins in reversed(corrections(body)):
        if not (ins.startswith("[") and ins.endswith("]")) or text[pos : pos + len(ins)] != ins:
            raise ValueError(f"the correction {ins[:40]!r} logged at {pos} is not in the body there")
        text = text[:pos] + text[pos + len(ins) :]
    return text


def typed_sha(body: str) -> str:
    """Hash of the words as typed: the original body with every logged correction undone. A
    stamp is never replaced, so this must equal ``body_sha`` for as long as the record lives
    (G-D10). Raises ValueError like ``strip_corrections``."""
    return "sha256:" + hashlib.sha256(strip_corrections(body).encode("utf-8")).hexdigest()


def correction_entry(pos: int, inserted: str, after: str) -> str:
    return f'corrected: at {pos} (+{len(inserted)}) inserted "{inserted}" after "{after}"'


def insert_correction(body: str, after: str, text: str) -> tuple[str, int, str]:
    """Insert ``[text]`` right after the one place ``after`` occurs in the original body.

    Returns the new body (LF), the offset in ``canonical`` coordinates, and the inserted text.
    Refuses an anchor that is missing or occurs more than once (overlapping matches count)."""
    norm = body.replace("\r\n", "\n")
    m = AMENDMENTS_HEADING.search(norm)
    head, tail = (norm[: m.start()], norm[m.start() :]) if m else (norm, "")
    lead = len(head) - len(head.lstrip("\n"))
    core = head.strip("\n")
    hits, i = [], core.find(after)
    while i != -1:
        hits.append(i)
        i = core.find(after, i + 1)
    if not hits:
        raise Refusal(f"the anchor {after[:60]!r} is not in the text above ## Amendments", "copy the anchor exactly from the record (`decision show <id>`)")
    if len(hits) > 1:
        raise Refusal(f"the anchor {after[:60]!r} occurs {len(hits)} times", "give a longer anchor that occurs once")
    pos = hits[0] + len(after)
    inserted = f"[{text}]"
    return head[: lead + pos] + inserted + head[lead + pos :] + tail, pos, inserted


# -- waivers: one text one guard fails, signed off in one record (DEC-347, CE-239) ---------

# An amendment line `- **<key> (<actor>):** waived: <guard> x<count> (+<len>) "<text>" because: <reason>`, written
# only by `record waive`. ``count`` is how often the body above the line holds ``text`` (non-overlapping), ``len``
# its length in characters, which makes the parse exact whatever the text holds (quotes, `)`, `§`).
WAIVED_LEAD_RE = re.compile(r"^- \*\*\S+ \([^\n]*?\):\*\* waived:")  # any line led like this must parse in full
WAIVED_RE = re.compile(r'^- \*\*(?P<key>\S+) \((?P<actor>[^\n]*?)\):\*\* waived: (?P<guard>G-[A-Z]+[0-9]+) x(?P<count>[1-9][0-9]*) \(\+(?P<len>[1-9][0-9]*)\) "')
WAIVED_TAIL = '" because: '


@dataclass(frozen=True)
class Waiver:
    line: int  # the entry's line number in the text given (guards.py::prose's numbering: 1-based, frontmatter counted)
    key: str = ""
    actor: str = ""
    guard: str = ""
    count: int = 0  # occurrences the entry claims
    text: str = ""
    reason: str = ""
    found: int = 0  # non-overlapping occurrences of `text` in the body lines above `line`
    problem: str = ""  # '' when the line is in the op's shape


def waiver_entry(guard: str, count: int, text: str, reason: str) -> str:
    return f'waived: {guard} x{count} (+{len(text)}) "{text}{WAIVED_TAIL}{reason}'


# -- owner-spoken amendments (DEC-377, DEC-420, CE-278) ---------------------------------------

# An amendment line `- **<key> (<actor>):** owner's words (by <who>): <text>`, written only by `record amend
# --speaker <who>`: the header keeps the agent that recorded it, the lead says whose words follow. Its `amend`
# op line carries `speaker`, which lint (guards.py::spoken_entries) matches to each such entry.
SPOKEN_RE = re.compile(r"^- \*\*(?P<key>\S+) \((?P<actor>[^\n]*?)\):\*\* owner's words \(by (?P<who>owner|human:\S+)\): ")
SPOKEN_LEAD_RE = re.compile(r"owner's words \(by (?:owner|human:\S+)\): ")  # an entry's text after its header


def spoken_lead(who: str) -> str:
    """The lead ``store.py::amended`` writes before the words of an amendment spoken by ``who``."""
    return f"owner's words (by {who}): "


def spoken_entries(text: str) -> list[tuple[int, str, str, str]]:
    """(line, key, actor, who) of every owner-spoken entry (``SPOKEN_RE``) under ``## Amendments`` of ``text``, a
    whole record file (LF or CRLF), oldest first."""
    lines = text.replace("\r\n", "\n").split("\n")
    first = _body_first_line(lines)
    head = next((i for i in range(first, len(lines)) if AMENDMENTS_HEADING.match(lines[i])), None)
    if head is None:
        return []
    out = []
    for i in range(head + 1, len(lines)):
        if m := SPOKEN_RE.match(lines[i]):
            out.append((i + 1, m["key"], m["actor"], m["who"]))
    return out


# -- pointer amendments (DEC-377 (ii), DEC-403, CE-286) ----------------------------------------

# `record amend DEC-n --see DEC-m` writes this whole entry line and nothing else: an agent's call on an owner's decision
# is its own decision (refs DEC-n); the amendment only points to it. No free text. Its `amend` op line carries `see`,
# which lint (guards.py::see_entries) matches to each such entry.
SEE_RE = re.compile(r"^- \*\*(?P<key>\S+) \((?P<actor>[^\n]*?)\):\*\* see (?P<see>[A-Za-z]+-\d+) \(a call recorded as its own decision\)\s*$")
SEE_LEAD_RE = re.compile(r"see [A-Za-z]+-\d+ \(a call recorded as its own decision\)\s*$")  # an entry's text after its header


def see_text(see: str) -> str:
    """The whole text ``store.py::amended`` writes for a pointer to the decision ``see``."""
    return f"see {see} (a call recorded as its own decision)"


def see_entries(text: str) -> list[tuple[int, str, str, str, bool]]:
    """(line, key, actor, see, continued) of every pointer entry (``SEE_RE``) under ``## Amendments`` of ``text``, a whole
    record file (LF or CRLF), oldest first. ``continued``: an indented line sits under it before the next entry or
    unindented text (blank lines between), which ``decisions.py::amendment_entries`` reads as the entry's own text."""
    lines = text.replace("\r\n", "\n").split("\n")
    first = _body_first_line(lines)
    head = next((i for i in range(first, len(lines)) if AMENDMENTS_HEADING.match(lines[i])), None)
    if head is None:
        return []
    out = []
    for i in range(head + 1, len(lines)):
        if m := SEE_RE.match(lines[i]):
            continued = False
            for nxt in lines[i + 1 :]:
                if not nxt.strip():
                    continue
                continued = nxt[0] in " \t"
                break
            out.append((i + 1, m["key"], m["actor"], m["see"], continued))
    return out


def _body_first_line(lines: list[str]) -> int:
    """The 0-based index of the first body line of a record file: below the frontmatter (a `---` first line,
    closed by the next `---`), the same rule as guards.py::frontmatter_end for a stored record."""
    if lines and lines[0] == "---":
        end = next((j for j in range(1, len(lines)) if lines[j] == "---"), None)
        if end is not None:
            return end + 1
    return 0


def waivers(text: str) -> list[Waiver]:
    """Every `waived:` line under ``## Amendments`` of ``text``, a whole record file (frontmatter included, LF or
    CRLF), oldest first. A line led like one (``WAIVED_LEAD_RE``) that does not parse in full (``WAIVED_RE``, then
    exactly ``len`` characters of text, then ``WAIVED_TAIL`` and a non-empty reason, all on that line) comes back
    with ``problem`` set. ``found`` counts ``text`` (``str.count``, non-overlapping) in the body (below the
    frontmatter) up to the entry line, that line excluded."""
    lines = text.replace("\r\n", "\n").split("\n")
    first = _body_first_line(lines)
    head = next((i for i in range(first, len(lines)) if AMENDMENTS_HEADING.match(lines[i])), None)
    if head is None:
        return []
    out: list[Waiver] = []
    for i in range(head + 1, len(lines)):
        line = lines[i]
        if not WAIVED_LEAD_RE.match(line):
            continue
        n = i + 1
        m = WAIVED_RE.match(line)
        if not m:
            out.append(Waiver(n, problem="a `waived:` entry not in the op's shape"))
            continue
        cut = m.end() + int(m["len"])
        wtext, rest = line[m.end() : cut], line[cut:]
        reason = rest[len(WAIVED_TAIL) :] if rest.startswith(WAIVED_TAIL) else ""
        if len(wtext) != int(m["len"]) or not rest.startswith(WAIVED_TAIL) or not reason.strip():
            out.append(Waiver(n, m["key"], m["actor"], m["guard"], int(m["count"]), problem="a `waived:` entry not in the op's shape"))
            continue
        found = "\n".join(lines[first:i]).count(wtext)
        out.append(Waiver(n, m["key"], m["actor"], m["guard"], int(m["count"]), wtext, reason, found))
    return out


# -- body sections (replaced-mode records) ------------------------------------------------


def _section_span(body: str, name: str) -> tuple[int, int] | None:
    """[start, end) of the content under ``## name``; the end is the next ``## `` heading."""
    m = re.search(rf"^## {re.escape(name)}[ \t]*(?:\n|\Z)", body, re.MULTILINE)  # the whole heading: `Log` is not `Logs`
    if not m:
        return None
    nxt = re.search(r"^## ", body[m.end() :], re.MULTILINE)
    return m.end(), m.end() + nxt.start() if nxt else len(body)


def get_section(body: str, name: str) -> str | None:
    span = _section_span(body.replace("\r\n", "\n"), name)
    return None if span is None else body.replace("\r\n", "\n")[span[0] : span[1]].strip("\n")


def set_section(body: str, name: str, text: str) -> str:
    """Replace the content of ``## name``. A missing section goes in above ``## Log``, a board
    item's history, which stays its last section (CE-158, DEC-175: `ask_parts` stops at the Log, so a
    part added after it was never read); with no Log, or for the Log itself, at the end."""
    text = text.strip("\n")
    span = _section_span(body, name)
    if span is None:
        log = None if name == "Log" else re.search(r"^## Log[ \t]*\r?$", body, re.MULTILINE)
        if log:
            head = body[: log.start()].rstrip("\r\n")
            return (head + "\n\n" if head else "") + f"## {name}\n\n{text}\n\n" + body[log.start() :]
        return body.rstrip("\n") + f"\n\n## {name}\n\n{text}\n"
    start, end = span
    tail = body[end:]
    return body[:start] + "\n" + text + "\n" + ("\n" if tail else "") + tail


def append_to_section(body: str, name: str, line: str) -> str:
    """Append one line at the end of ``## name``, creating the section if needed."""
    current = get_section(body, name)
    return set_section(body, name, (current + "\n" if current else "") + line)
