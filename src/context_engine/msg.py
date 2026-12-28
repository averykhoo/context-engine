"""The owner's messages, read on demand from Claude Code's transcript and taken into records by id (CE-397,
FRAMEWORK §6.2). No message text is kept: the state file holds ids, positions and fixed labels only.

What a record takes is screened first (private details marked, quotes tagged) and then passes ``leaks``. A
transcript that cannot be read is said, never read as "no messages"."""

from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

from . import usage as U
from .errors import Refusal

STATE = "messages.jsonl"  # in the lockfile's untracked directory
LABELS = ("name", "contact", "key", "link", "path", "other")
# text a client put in the message, not typed by its sender
PASTED = ("<pasted_content", "<ide_opened_file", "<ide_selection", "<terminal", "<browser")  # the last also opens `<browser_instruction`
SHOWN = 60  # characters of a message or quote in the listing
LISTED = 20  # messages a refused close names
FOOT = 260  # bytes kept for the last lines of an unscreened listing
BY_FILE = "write the owner's words to a file and pass it with `--file` (over MCP, as the text)"


# -- reading the transcripts ---------------------------------------------------------------


@dataclass(frozen=True)
class Message:
    id: str  # the first 8 characters of its uuid
    at: float
    text: str
    typed: bool
    claude: str  # the transcript it is in

    @property
    def pasted(self) -> bool:
        return any(tag in self.text for tag in PASTED)


class Seen(NamedTuple):
    messages: list[Message]  # those in the window, oldest first
    read: dict[str, float]  # each transcript read -> the time up to which it is then settled
    why: str = ""  # why nothing could be read
    short: str = ""  # why some of it could not
    any: bool = False  # whether a transcript read holds a person's message at all, in the window or not


def _text(content: object) -> str:
    blocks = [content] if isinstance(content, str) else [b["text"] for b in content or () if b.get("type") == "text"]
    return "\n".join(blocks).encode("utf-8", "surrogatepass").decode("utf-8", "replace")


def _person(records: list[tuple[float, dict]], claude: str) -> list[Message]:
    """The messages a person sent: only a line whose `origin.kind` says so. No sender named is no message of theirs."""
    out: dict[str, Message] = {}
    for at, d in records:
        a = d.get("attachment") or {}
        if d.get("isSidechain"):
            continue
        if d.get("type") == "user" and (d.get("origin") or {}).get("kind") == "human":
            uid, content = d["uuid"], d["message"]["content"]
        elif a.get("type") == "queued_command" and (a.get("origin") or {}).get("kind") == "human":
            uid, content = a.get("source_uuid") or d["uuid"], a["prompt"]
        else:
            continue
        out.setdefault(uid, Message(uid[:8], at, _text(content), not (d.get("textNotTyped") or d.get("mayNotBeTyped")), claude))
    return list(out.values())


def _floor(oplog: Path, private: Path | None, key: str, claude: str) -> float:
    """The time of the last session close before session ``key`` opened, else 0: where a transcript with no
    mark starts. A close whose session is known to have run in other transcripts only is no close of this one."""
    closes, opened = [], None
    if not oplog.exists():
        return 0.0
    with open(oplog, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"session.close"' in line or '"session.start"' in line:
                d = json.loads(line)
                if d["op"] == "session.close":
                    closes.append((U._stamp(d["at"]), d["session"]))
                elif d["op"] == "session.start" and d["session"] == key:
                    opened = U._stamp(d["at"])
    return max((at for at, session in closes if (opened is None or at <= opened) and claude in (U.remembered(private, session) or [claude])), default=0.0)


def look(root: Path, private: Path | None, oplog: Path, key: str) -> Seen:
    """The owner's messages in session ``key``'s own transcripts since each one's last close. Never raises:
    what cannot be read is ``why``, or ``short`` when only a part of it."""
    try:
        paths, missing = [], []
        for sid in U.remembered(private, key) if key else []:
            path, why = U.locate(root, sid)
            paths, missing = paths + [path] * bool(path), missing + [why] * bool(why)
        if not paths:
            path, why = U.find(root)
            if path is None:
                return Seen([], {}, why)
            paths = [path]
        marks: dict[str, float] = {}
        for r in rows(private):
            if "claude" in r:
                marks[r["claude"]] = max(U._stamp(r["read"]), marks.get(r["claude"], 0.0))
        found: dict[tuple[str, float], Message] = {}
        read, some = {}, False
        for path in paths:
            records, _, torn = U._read(path)
            missing += ["unreadable"] * torn
            everyone = _person(records, path.stem)
            some = some or bool(everyone)
            start = marks[path.stem] if path.stem in marks else _floor(oplog, private, key, path.stem)
            mine = [m for m in everyone if m.at > start]
            # up to the newest one seen, not to now: one that reaches the transcript later is still named
            read[path.stem] = max((m.at for m in mine), default=start)
            found.update({(m.id, m.at): m for m in mine})
        return Seen(sorted(found.values(), key=lambda m: m.at), read, "", ", ".join(dict.fromkeys(missing)), some)
    except Exception:  # an undocumented format: whatever breaks, the caller says so and goes on
        return Seen([], {}, "unreadable")


# -- what is known of each message ---------------------------------------------------------


def rows(private: Path | None) -> list[dict]:
    """Every row of the state file. A broken row raises: it may hold an omission."""
    try:
        return [json.loads(line) for line in (private / STATE).read_text(encoding="utf-8").splitlines() if line.strip()] if private else []
    except FileNotFoundError:
        return []


def write(private: Path, new: list[dict]) -> None:
    """Append rows; call it holding the engine's lock."""
    with open(private / STATE, "a", encoding="utf-8", newline="\n") as f:
        f.write("".join(json.dumps(r) + "\n" for r in new))


@dataclass
class Mark:
    """One message's state, from all its rows: a screening only ever adds."""

    screened: bool = False
    omit: list[tuple[int, int, str]] = field(default_factory=list)  # sorted, none overlapping
    quotes: list[tuple[int, int]] = field(default_factory=list)  # `#1` first
    taken: bool = False  # whole
    settled: bool = False
    parts: frozenset[int] = frozenset()  # the quotes taken


def _merged(spans: list) -> list[tuple[int, int, str]]:
    """Omissions with those that overlap joined; two that only touch stay two, so none grows over a quote's edge."""
    out: list[tuple[int, int, str]] = []
    for s, e, label in sorted(spans, key=lambda x: (x[0], -x[1])):
        if out and s < out[-1][1]:
            out[-1] = (out[-1][0], max(e, out[-1][1]), out[-1][2])
        else:
            out.append((s, e, label))
    return out


def marks(private: Path | None) -> dict[str, Mark]:
    out: dict[str, Mark] = {}
    for r in rows(private):
        if "id" not in r:
            continue
        m = out.setdefault(r["id"], Mark())
        if "omit" in r:
            m.screened, m.omit, m.quotes = True, _merged([*m.omit, *r["omit"]]), [*m.quotes, *(tuple(q) for q in r["quotes"])]
        elif "quote" in r:
            m.parts |= {r["quote"]}
        else:
            m.settled, m.taken = m.settled or r["as"] == "settled", m.taken or r["as"] != "settled"
    return out


def _mark(known: dict[str, Mark], mid: str) -> Mark:
    return known.get(mid) or Mark()


def is_open(m: Mark) -> bool:
    return not (m.taken or m.settled)


def with_marks(text: str, omit: list[tuple[int, int, str]], start: int = 0, end: int | None = None) -> str:
    """``text[start:end]`` with each omission as `[left out: <label>]` and every other character as sent."""
    end = len(text) if end is None else end
    out, at = [], start
    for s, e, label in omit:
        if e > start and s < end:
            out += [text[at:max(s, start)], f"[left out: {label}]"]
            at = min(e, end)
    return "".join(out) + text[at:end]


# -- the mechanical check ------------------------------------------------------------------

_NAMED = re.compile(r"""(?=(?:password|passwd|secret|token|api[ _-]?key|bearer)[\w-]{0,64}["'`*]*
                        (?:\s*[=:]+>?\s*|[ \t]+)(?:(?:is|was)\b[ \t:=]*)?(\S+))""", re.IGNORECASE | re.VERBOSE)
_KEYS = (
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY[A-Z ]*-----|\Z)", re.DOTALL),
    re.compile(r"(?<![A-Za-z0-9])eyJ[\w-]{6,}\.[\w-]{6,}(?:\.[\w-]*)?"),
)
_PREFIXED = re.compile(r"(?<![A-Za-z0-9])(?:sk-|gh[opsur]_|github_pat_|glpat-|xox[a-z]-|AKIA|ASIA|AIza|npm_|pypi-|hf_)([\w/+=.-]{8,})")
_RANDOM = re.compile(r"\d|[A-Za-z]{15}|[a-z][A-Z]")  # what follows a prefix in a key, and not in `npm_config_cache` or `sk-learn-like`
_DOMAIN = re.compile(r"@((?:[\w-]+\.)+[^\W\d_][\w-]+)")
_LOCAL = re.compile(r"[\w.%+'-]")  # a character of the part before the `@`
_EXAMPLE = re.compile(r"(?:[\w-]+\.)*example(?:\.(?:com|net|org))?", re.IGNORECASE)  # whole domain: `example.com.evil.io` is no example


def _trim(text: str, s: int, e: int) -> tuple[int, int]:
    while s < e and text[s] in "\"'`([{<*":
        s += 1
    while e > s and text[e - 1] in "\"'`.,;:!?)]}>*":
        e -= 1
    return s, e


def hits(text: str) -> list[tuple[str, int, int]]:
    """``(kind, start, end)`` of everything in ``text`` that looks like a key, a password or a mail address."""
    named = [(s, e) for m in _NAMED.finditer(text) for s, e in [_trim(text, *m.span(1))] if re.search(r"\d", text[s:e])]
    inner = {e: s for s, e in sorted(named)}  # `token secret=abc1`: the inner value
    keys = [*((s, e) for e, s in inner.items()), *(_trim(text, *m.span()) for r in _KEYS for m in r.finditer(text)),
            *(_trim(text, *m.span()) for m in _PREFIXED.finditer(text) if _RANDOM.search(m.group(1)))]
    mails = []
    for m in _DOMAIN.finditer(text):
        s = m.start()  # walked back from the `@`: a search forward from every character is quadratic on long text
        while s and _LOCAL.match(text[s - 1]):
            s -= 1
        if s < m.start() and not _EXAMPLE.fullmatch(m.group(1)):
            mails.append(_trim(text, s, m.end()))
    return sorted({("key", *k) for k in keys} | {("email", *k) for k in mails}, key=lambda h: h[1:])


def leaks(text: str, omit: list[tuple[int, int, str]], start: int = 0, end: int | None = None) -> list[tuple[str, int, int]]:
    """The ``hits`` in ``text[start:end]`` not wholly left out. They are found in the message as sent, so an
    omission can neither hide what is left of one nor make a new one: leaving out each hit always passes."""
    end = len(text) if end is None else end
    out = []
    for kind, s, e in hits(text):
        at, stop = max(s, start), min(e, end)
        for a, b, _ in omit:
            if a <= at < b:
                at = b
        if at < stop:
            out.append((kind, max(s, start), stop))
    return out


def _where(text: str, s: int, e: int) -> str:
    line, col = text.count("\n", 0, s) + 1, s - (text.rfind("\n", 0, s) + 1)
    last = text.count("\n", 0, e) + 1
    return f"lines {line} to {last}" if last > line else f"line {line}, characters {col + 1} to {col + e - s}"


# -- choosing and taking -------------------------------------------------------------------


def _ref(ref: str) -> tuple[str, int | None]:
    mid, hash_, n = ref.strip().lower().partition("#")
    if hash_ and not re.fullmatch(r"[1-9]\d{0,3}", n):
        raise Refusal(f"`{ref}` names no quote", "a quote is `<id>#<n>`, as `msg list` numbers it")
    return mid, int(n) if hash_ else None


def pick(seen: Seen, ref: str) -> Message:
    """The one message ``ref`` names, or a refusal that says what to do instead."""
    if seen.why:
        raise Refusal(f"the owner's messages cannot be read here ({seen.why})", BY_FILE)
    found = [m for m in seen.messages if m.id == ref]
    if len(found) == 1:
        return found[0]
    raise Refusal(f"`{ref}` is {'more than one' if found else 'none'} of the owner's messages since the last close",
                  f"`msg list` gives their ids; for {'one of these' if found else 'an older one'}, {BY_FILE}")


def take(seen: Seen, known: dict[str, Mark], ref: str) -> tuple[str, Message, int | None]:
    """``(the text to record, its message, the quote's number)``, or a refusal: nothing is recorded unscreened,
    or while it holds what looks like a key or a mail address."""
    mid, n = _ref(ref)
    m = pick(seen, mid)
    k = _mark(known, mid)
    if m.pasted:
        raise Refusal(f"message {mid} has pasted or editor text, so not all of it is the owner's",
                      f"pass the owner's own words with `--file`, then name {mid} in `session close --settled`")
    if not k.screened:
        raise Refusal(f"message {mid} was not screened for private details", f"read it (`msg list {mid}`), then `msg screen {mid}`, with an `--omit` for each private detail")
    if n is not None and n > len(k.quotes):
        raise Refusal(f"message {mid} has no quote #{n} ({len(k.quotes)} tagged)", f"`msg list` shows them; `msg screen {mid} --quote \"<exact text>\"` tags one")
    span = k.quotes[n - 1] if n else (0, len(m.text))
    text = with_marks(m.text, k.omit, *span)
    bare = with_marks(m.text, [(s, e, "") for s, e, _ in k.omit], *span).replace("[left out: ]", "")
    if bare != m.text[slice(*span)] and not any(unicodedata.category(c)[0] in "LN" or unicodedata.category(c) == "So" for c in bare):  # an emoji can be an answer
        raise Refusal(f"nothing of {ref.strip()} would be left to record", f"say it in your own words in a record of your own, and name {mid} in `session close --settled`")
    if found := leaks(m.text, k.omit, *span):
        said = "; ".join(f"{kind} at {_where(m.text, s, e)}" for kind, s, e in found[:5]) + (f"; and {len(found) - 5} more" if len(found) > 5 else "")
        omit = " ".join(f'--omit "{label}: <that text>"' for label in dict.fromkeys("contact" if kind == "email" else "key" for kind, _, _ in found))
        raise Refusal(f"message {mid} holds what looks like private text: {said}",
                      f"`msg screen {mid} {omit}` with the whole of each, up to the next space, then take it again; if it is not private, {BY_FILE}")
    return text, m, n


def screen(m: Message, k: Mark, omit: list[str], quote: list[str]) -> dict:
    """The row that adds these omissions and quotes to message ``m``, or a refusal that writes nothing."""
    if m.pasted or not m.text.strip():
        raise Refusal(f"message {m.id} {'has pasted or editor text' if m.pasted else 'has no text'}, so it is not taken by id",
                      f"leave it out here; pass the owner's own words with `--file`, then name {m.id} in `session close --settled`")
    new = []
    for i, o in enumerate(omit, 1):
        label, colon, text = o.partition(":")
        label, text = label.strip().lower(), text.removeprefix(" ")
        if not colon or label not in LABELS:
            raise Refusal(f"omission {i} opens with no known label", f"write it as `<label>: <exact text>`, the label one of {', '.join(LABELS)}")
        at = m.text.find(text) if text.strip() else -1
        if at < 0:
            raise Refusal(f"omission {i} (`{label}`) is not in message {m.id} exactly as given", f"copy it from `msg list {m.id}`, character for character")
        while at >= 0:
            new.append((at, at + len(text), label))
            at = m.text.find(text, at + 1)
    omits, quotes = _merged([*k.omit, *new]), list(k.quotes)
    crosses = lambda s, e: any(a < s < b or a < e < b for a, b, _ in omits)  # noqa: E731
    for n, q in enumerate(k.quotes, 1):
        if crosses(*q):
            raise Refusal(f"an omission runs over the edge of quote #{n} of message {m.id}", "give the part inside the quote and the part outside it as two `--omit`")
    for i, q in enumerate(quote, 1):
        places = [x.start() for x in re.finditer(f"(?={re.escape(q)})", m.text)] if q.strip() else []
        if not places:
            raise Refusal(f"quote {i} is not in message {m.id} exactly as given", f"copy whole sentences from `msg list {m.id}`, character for character")
        clear = [(s, s + len(q)) for s in places if not crosses(s, s + len(q))]
        if not clear:
            raise Refusal(f"quote {i} starts or ends inside an omission of message {m.id}", "tag a longer or a shorter quote, one that holds the omission whole or not at all")
        if not any(c in quotes for c in clear):
            quotes.append(clear[0])
    return {"id": m.id, "omit": [list(o) for o in _merged(new)], "quotes": [list(q) for q in quotes[len(k.quotes):]]}


# -- saying it -----------------------------------------------------------------------------


def _many(n: int, what: str) -> str:
    return f"{n} {what}{'' if n == 1 else 's'}"


def _start(text: str) -> str:
    text = " ".join(text.split())
    return f'"{text[:SHOWN]}{"..." if len(text) > SHOWN else ""}"' if text else "(no text)"


def head(m: Message, k: Mark) -> str:
    """One message on one line: its id, time, length, opening words and flags."""
    flags = [f for f, on in (("not screened", m.text.strip() and not k.screened and not m.pasted), (f"{_many(len(k.parts), 'quote')} taken", k.parts),
                             ("has pasted or editor text", m.pasted), ("not typed", not m.typed)) if on]
    at = dt.datetime.fromtimestamp(m.at, dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    return f"{m.id}  {at}  {_many(len(m.text), 'character')}  {_start(with_marks(m.text, k.omit))}" + (f"  [{'; '.join(flags)}]" if flags else "")


def _quotes(m: Message, k: Mark) -> list[str]:
    return [f"  #{n} {_start(with_marks(m.text, k.omit, *q))}" for n, q in enumerate(k.quotes, 1)]


def listing(seen: Seen, known: dict[str, Mark]) -> str:
    """Every open message and its quotes; what was not read is said last."""
    if seen.why:
        return f"owner messages not read: {seen.why}"
    out = [line for m in seen.messages if is_open(k := _mark(known, m.id)) for line in (head(m, k), *_quotes(m, k))]
    if not out:
        out = ["no open messages" if seen.any else "no owner messages found in the transcript"]
    return "\n".join([*out, *([f"not all read: {seen.short}"] if seen.short else [])])


def one(seen: Seen, known: dict[str, Mark], ref: str) -> str:
    """One message or quote as a record would hold it, between two lines that show it is whole."""
    mid, n = _ref(ref)
    m = pick(seen, mid)
    k = _mark(known, mid)
    if n is not None and n > len(k.quotes):
        raise Refusal(f"message {mid} has no quote #{n} ({len(k.quotes)} tagged)", "`msg list` shows them")
    text = with_marks(m.text, k.omit, *(k.quotes[n - 1] if n else ()))
    return "\n".join([head(m, k), *_quotes(m, k), f"--- message {ref.strip()} ---", text, f"--- end of {ref.strip()} ---"])


def unscreened(seen: Seen, known: dict[str, Mark], limit: int) -> str:
    """The unscreened messages whole, oldest first, in at most ``limit`` bytes. None is ever cut: one that does
    not fit now waits for the next call, and one that never fits is named as too long."""
    if seen.why:
        return f"owner messages not read: {seen.why}"
    out, size, waits, long = [], 0, 0, []
    for m in seen.messages:
        k = _mark(known, m.id)
        if k.screened or not is_open(k) or m.pasted or not m.text.strip():
            continue
        block = f"--- message {m.id} ---\n{m.text}\n--- end of {m.id} ---"
        n = len(block.encode()) + 1
        if n > limit - FOOT:
            long.append(m.id)
        elif waits or size + n > limit - FOOT:
            waits += 1
        else:
            out, size = [*out, block], size + n
    if waits:
        out.append(f"{waits} more not shown: call again after screening these")
    if long:
        out.append(f"too long to show, the session screens it: {', '.join(long[:8])}" + (f" and {len(long) - 8} more" if len(long) > 8 else ""))
    return "\n".join(out or ["nothing to screen"])


def unsettled(seen: Seen, known: dict[str, Mark], settled: list[str]) -> list[Refusal]:
    """What a close refuses: an id given as settled that is no message here, and each message still open."""
    if seen.why:
        return []
    ids = {m.id for m in seen.messages}
    given = {s.strip().lower() for s in settled}
    out = []
    if odd := sorted(given - ids):
        out.append(Refusal(f"--settled names {', '.join(f'`{x}`' for x in odd)}, none of the owner's messages since the last close", "give the ids `msg list` shows, whole messages only"))
    if left := [m for m in seen.messages if m.id not in given and is_open(_mark(known, m.id))]:
        shown = "; ".join(head(m, _mark(known, m.id)) for m in left[:LISTED]) + (f"; and {len(left) - LISTED} more" if len(left) > LISTED else "")
        out.append(Refusal(f"{_many(len(left), 'message')} of the owner's not recorded or settled: {shown}",
                           "record what holds intent (`msg screen <id>`, then `record new ... --msg <id>`), and name every other one in `session close --settled <id>,<id>`"))
    return out


def counted(seen: Seen, known: dict[str, Mark]) -> str:
    """The owner's messages in a close's reply."""
    if seen.why:
        return f"owner messages not checked: {seen.why}"
    short = f" (not all read: {seen.short})" if seen.short else ""
    if not seen.messages:
        return f"owner messages: none {'since the last close' if seen.any else 'found in the transcript'}{short}"
    taken = sum(_mark(known, m.id).taken for m in seen.messages)
    return f"owner messages: {len(seen.messages)}: {taken} taken, {len(seen.messages) - taken} settled{short}"


def closed(seen: Seen, known: dict[str, Mark], settled: list[str]) -> list[dict]:
    """The rows a successful close writes: what it settled, and how far each transcript was read."""
    given = {s.strip().lower() for s in settled}
    return [*({"id": m.id, "as": "settled"} for m in seen.messages if m.id in given and is_open(_mark(known, m.id))),
            *({"claude": c, "read": dt.datetime.fromtimestamp(at, dt.timezone.utc).isoformat()} for c, at in seen.read.items())]
