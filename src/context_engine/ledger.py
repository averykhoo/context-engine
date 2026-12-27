"""The session ledger and the banner: the two working-state files that are not records.

The ledger is one markdown file, newest entry first, each entry headed
``## <key> · kind: <kind>`` and separated by a ``---`` line (FRAMEWORK §7.1). It stays one file
under the engine lock rather than one file per entry (Q-H, DEC-14): every existing reader cites
the single file, and the lock already serialises writers.

The banner is the ``## Banner (<key>)`` section of the orientation note (FRAMEWORK §5.1). It is
prose; the engine only stamps its key and guards its write with a hash (§5.5 rule 2).

Deliberately not handled: rotating the ledger by period (FRAMEWORK §7.1), and entries written
in any other heading shape (they are not entries to this parser, and lint reports none of them).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import subprocess
import textwrap
from dataclasses import dataclass

from .errors import Refusal
from .store import SESSION_RE, key_order

ENTRY_RE = re.compile(r"^## (?P<key>\d{4}-\d{2}-\d{2}[a-z]+) · kind: (?P<kind>[a-z]+)[ \t]*$", re.MULTILINE)
SEPARATOR_RE = re.compile(r"\n---[ \t]*\n\s*\Z")
BANNER_RE = re.compile(r"^## Banner \((?P<key>\d{4}-\d{2}-\d{2}[a-z]+)\)[ \t]*$", re.MULTILINE)
KINDS = ("open", "close", "pause", "foreign", "abandoned")
WIDTH = 100
EMPTY_LEDGER = "# Session ledger\n\nAppend-only, newest first, one entry per session (FRAMEWORK §7.1).\n\n---\n\n"


# -- session keys -------------------------------------------------------------------------


def _letters_to_int(s: str) -> int:
    n = 0
    for c in s:
        n = n * 26 + (ord(c) - 96)
    return n


def _int_to_letters(n: int) -> str:
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(97 + r) + out
    return out


def next_key(newest: str | None, today: dt.date) -> str:
    """``max(newest, today's first key) + 1 letter``: a later day restarts at ``a``; the same day,
    or a clock behind the newest key, takes the next letter (z is followed by aa)."""
    day = today.isoformat()
    if newest is None or newest[:10] < day:
        return day + "a"
    return newest[:10] + _int_to_letters(_letters_to_int(newest[10:]) + 1)


def newest(keys) -> str | None:
    keys = [k for k in keys if k]
    return max(keys, key=key_order) if keys else None


# -- ledger -------------------------------------------------------------------------------


@dataclass
class Entry:
    key: str
    kind: str
    text: str  # heading to end of entry, without the trailing separator; ends in "\n"

    def field(self, name: str) -> str | None:
        """The text of a ``- **name:**`` bullet, continuation lines joined."""
        m = re.search(rf"^- \*\*{re.escape(name)}(?::\*\*| \*\*|\*\*:?)(.*(?:\n  .*)*)", self.text, re.MULTILINE)
        return " ".join(part.strip() for part in m.group(1).splitlines()).strip() if m else None

    def receipt(self, name: str) -> str | None:
        """The text of a ``  - name: ...`` line under ``- **receipts:**``."""
        m = re.search(rf"^  - {re.escape(name)}:(.*(?:\n    .*)*)", self.text, re.MULTILINE)
        return " ".join(part.strip() for part in m.group(1).splitlines()).strip() if m else None


@dataclass
class Ledger:
    preamble: str
    entries: list[Entry]
    newline: str = "\n"

    def render(self) -> str:
        pre = self.preamble
        if self.entries and not re.search(r"(^|\n)---[ \t]*\n\s*$", pre):
            pre = pre.rstrip("\n") + "\n\n---\n\n"
        blocks = [e.text.rstrip("\n") + "\n" for e in self.entries]
        text = pre + "\n---\n\n".join(blocks)
        return text.replace("\n", self.newline) if self.newline != "\n" else text

    def keys(self) -> list[str]:
        return [e.key for e in self.entries]

    def get(self, key: str) -> Entry | None:
        return next((e for e in self.entries if e.key == key), None)

    def after(self, key: str, kinds=("close", "pause")) -> list[Entry]:
        """Entries of the given kinds keyed after ``key``."""
        return [e for e in self.entries if e.kind in kinds and key_order(e.key) > key_order(key)]


def parse_ledger(text: str) -> Ledger:
    newline = "\r\n" if text.count("\r\n") * 2 > text.count("\n") else "\n"
    text = text.replace("\r\n", "\n")
    heads = list(ENTRY_RE.finditer(text))
    if not heads:
        return Ledger(text, [], newline)
    entries = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        block = SEPARATOR_RE.sub("\n", text[m.start() : end])
        entries.append(Entry(m.group("key"), m.group("kind"), block.rstrip("\n") + "\n"))
    return Ledger(text[: heads[0].start()], entries, newline)


def _fill(text: str, first: str, rest: str) -> str:
    """Wrap at spaces only: a break inside `context-engine` or a long path hides it from a grep
    (CE-76, docs/evidence/adhoc-dryrun-2026-10-14.md F34); a word longer than a line overruns it."""
    return textwrap.fill(text, WIDTH, initial_indent=first, subsequent_indent=rest, break_on_hyphens=False, break_long_words=False) + "\n"


def bullet(name: str, value: str, bold_colon: bool = True) -> str:
    head = f"- **{name}:** " if bold_colon else f"- **{name}** "
    return _fill(value, head, "  ")


def sub_bullets(head: str, items: list[str]) -> str:
    out = head + "\n"
    for item in items:
        out += _fill(item, "  - ", "    ")
    return out


START_HEAD = "start head"  # HEAD when the session started: it reconciles foreign commits up to it (CE-65)


def _head(head: str | None) -> str:
    return bullet(START_HEAD, head) if head else ""


FOLLOWS = "follows"  # the closed session a follow-up continues (CE-84, DEC-45): `session start --follows <key>`; a bullet, not a digest line (DEC-106)


def _follows(key: str | None) -> str:
    return bullet(FOLLOWS, key) if key else ""


CONTINUES = "continues"  # the closed session of the same conversation this one continues (CE-195, DEC-163): `session start --continues <key>`; a bullet, as `follows` is
LINKS = (FOLLOWS, CONTINUES)  # a session's link back to the closed one before it: one of these, never both


def _link(follows: str | None, continues: str | None) -> str:
    """A session's link back to a closed session, first in the entry: ``follows`` or ``continues``
    (`session start` refuses both)."""
    return _follows(follows) + (bullet(CONTINUES, continues) if continues else "")


def thread(led: "Ledger", key: str, limit: int = 30) -> list[str]:
    """The keys of the conversation that ends at ``key``, oldest first: ``key`` and each
    `continues:` link back from it, at most ``limit`` (CE-195). A key the ledger lacks ends it.

    Not checked: a loop, which only a hand edit can make (a key is never reused); the walk stops
    at a key it has already seen."""
    out = [key]
    while len(out) < limit:
        e = led.get(out[-1])
        prev = e.field(CONTINUES) if e else None
        if not prev or prev in out:
            break
        out.append(prev)
    return out[::-1]


TASKS = "tasks"  # the board items the owner asked this session for, named at intake (`session tasks`, CE-112); the close's rows say how each ended


def _tasks(ids: str | None) -> str:
    return bullet(TASKS, ids) if ids else ""


def render_open(key: str, at: str, actor: str, head: str | None = None, follows: str | None = None, continues: str | None = None) -> str:
    return f"## {key} · kind: open\n\n" + bullet("opened", f"{at} by {actor}") + _link(follows, continues) + _head(head)


# `housekeeping`: what the close's own `hk run close` did; `pushed`: a push made
# while no session was open, `<hash>[, <hash>...]: <note>`, which clears orient's flag on it (CE-176); `ci`: the CI verdict on a pushed commit orient lists as owed,
# `<hash>: green|red, <run>`, which clears that line (CE-267);
# `granted`: the questions answered this session by a one-off grant, from the stub's line (CE-190);
# `decided`: the questions closed this session by an agent's decision (`ask decide`), from the stub's line (CE-218);
# `accepted`: the agent calls a non-owner accepted this session, counted flagged or silent, from the op log (CE-237, DEC-391);
# `spoken`: the records amended this session with `--speaker`, an owner's words an agent recorded, which the summary quotes (CE-278)
# An entry from before CE-392, or one made by hand, also has `read` and `banner` lines (``banner_said``).
RECEIPTS = ("guards", "asked", "granted", "decided", "accepted", "spoken", "housekeeping", "pushed", "ci")
USED = "used"  # the session's token counts in one line (CE-392); the numbers themselves are on the close's op line
# what a close did with the banner: `set`, or `kept <key>` when it left it as it was (CE-195, DEC-163), which G-W1 reads
BANNER_SET = "set"
BANNER_KEPT = "kept"


def render_close(key: str, rows: str, receipts: dict[str, str], summary: list[str], owed: list[str], head: str | None = None, follows: str | None = None, tasks: str | None = None, continues: str | None = None, used: str = "") -> str:
    rec = [f"{k}: {receipts[k]}" for k in RECEIPTS if receipts.get(k)]
    return (
        f"## {key} · kind: close\n\n"
        + _link(follows, continues)
        + _tasks(tasks)
        + bullet("rows", rows)
        + sub_bullets("- **receipts:**", rec)
        + sub_bullets("- **summary** (the owner digest):", summary)
        + sub_bullets("- **Still owed:**", owed or ["nothing"])
        + (bullet(USED, used) if used else "")
        + _head(head)
    )


def closed_in_rows(rows: str, rid: str) -> re.Match | None:
    """A finished entry's `rows:` saying ``rid`` closed, as `CE-2 (closed)`: housekeeping's
    ledger evidence for a close (FRAMEWORK §6.11, G-W9)."""
    return re.search(rf"(?<![\w-]){re.escape(rid)}(?![\w-])\s*\(closed", rows)


ASKED_ID_RE = re.compile(r"\s*(?:(?:,|\band\b|\.\.)\s*)?([A-Z]+-\d+)\b(?:[ \t]*\([^()\n]*\))?")


def asked_ids(text: str | None) -> list[str]:
    """The questions an `asked` receipt or `asked:` line says were raised (CE-266): the ids it opens
    with, separated by commas, whitespace, `and` or `..` (a range names both ends), each id optionally
    followed by one bracketed note (`ASK-109 (context given), ASK-110`), up to the first other word. A receipt that opens
    with anything else (`none`, `none raised: ASK-30 ...`) names none. An id the receipt opens with
    counts whatever follows it (`ASK-1 not raised` names ASK-1), so a question that was not raised is
    written after a word. The id pattern is the engine's `ID_RE`.

    Not checked: whether a leading id was really raised (the receipt is that session's word)."""
    out, pos, text = [], 0, text or ""
    while m := ASKED_ID_RE.match(text, pos):
        out.append(m.group(1))
        pos = m.end()
    return list(dict.fromkeys(out))


def render_pause(key: str, rows: str, deferred: str, head: str | None = None, follows: str | None = None, tasks: str | None = None, continues: str | None = None) -> str:
    return f"## {key} · kind: pause\n\n" + _link(follows, continues) + _tasks(tasks) + bullet("rows", rows) + bullet("deferred", deferred) + _head(head)


def render_foreign(key: str, commits: str, reconciled_by: str) -> str:
    """The entry that records commits made without the procedures (FRAMEWORK §6.10 item 2)."""
    return f"## {key} · kind: foreign\n\n" + bullet("commits", commits) + bullet("reconciled by", reconciled_by)


def items(entry: Entry, head: str) -> list[str]:
    """The `  - ` items under the bullet that starts ``- **<head>`` (a close's `summary`, its
    `Still owed`), each with its continuation lines joined."""
    m = re.search(rf"^- \*\*{re.escape(head)}[^\n]*\n((?:  .*\n?)*)", entry.text, re.MULTILINE)
    out: list[str] = []
    for ln in (m.group(1).splitlines() if m else []):
        if ln.startswith("  - "):
            out.append(ln[4:].strip())
        elif out and ln.startswith("    "):
            out[-1] += " " + ln.strip()
    return out


# -- foreign commits (FRAMEWORK §6.10, CE-65) ----------------------------------------------

SHA_RE = re.compile(r"\b[0-9a-f]{7,40}\b")


def _git(root, *args: str) -> str | None:
    """git's stdout, or None when git is missing or the command fails (no repo, no commits). Never a
    signature check's text, which `log.showSignature` puts ahead of a commit's fields (CE-383)."""
    try:
        p = subprocess.run(["git", "-c", "log.showSignature=false", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return p.stdout if p.returncode == 0 else None


def log_rows(root, fields: tuple[str, ...], *args: str) -> list[list[str]] | None:
    """`git log <args>` as each commit's ``fields`` (git's format placeholders), or None when it fails. They
    end in NUL, the one byte no commit message or name can hold (CE-383)."""
    out = _git(root, "log", "--format=" + "".join(f"{f}%x00" for f in fields), *args)
    if out is None:
        return None
    parts, n = out.split("\0"), len(fields)
    return [[parts[i].removeprefix("\n"), *parts[i + 1:i + n]] for i in range(0, len(parts) - 1, n)]


def one_line(text: str) -> str:
    """A commit's subject or author fit to print or record: each control byte a space."""
    return "".join(ch if ch.isprintable() else " " for ch in text)


def head_sha(root) -> str | None:
    """HEAD's full hash, or None outside a git checkout or before its first commit."""
    out = _git(root, "rev-parse", "--verify", "-q", "HEAD")
    return out.strip() or None if out else None


def reconciled(led: Ledger) -> set[str]:
    """The hashes, as written, that a ``kind: foreign`` entry already names in its ``commits:``."""
    return {m for e in led.entries if e.kind == "foreign" for m in SHA_RE.findall(e.field("commits") or "")}


def _newest_in_history(root, heads: set[str]) -> str | None:
    """The one of ``heads`` nearest HEAD in HEAD's history; a hash no longer in it (rebased away,
    or gone from the object store) is dropped."""
    if heads:
        for sha in (_git(root, "rev-list", "HEAD") or "").split():
            if sha in heads:
                return sha
    return None


def foreign_baseline(root, led: Ledger, key: str | None, ledger_path: str) -> str | None:
    """The commit after which ``key`` looks for foreign commits (FRAMEWORK §6.10 item 2).

    `session start` records HEAD as the session's ``start head``, under the lock that mints its
    key, and a session reconciles the commits after the newest start head of a session keyed
    before it, up to and including its own start head (`foreign_range`). Those ranges partition
    HEAD's history: each foreign commit is exactly one session's, the first session whose start
    head it is at or before; except that a session's own start head rebased away, or a start head
    on a merged side branch, lets two ranges overlap (a double report, never a skip). A later key's start head is no baseline (that session may not have
    reconciled yet), and nor is "the newest commit touching the ledger that ``key`` did not
    make": another live session's milestone commits the ledger and moves that past foreign
    commits no session has reconciled (CE-65). Before any earlier entry records a start head,
    that older rule is the fallback, which can skip a commit once at the switch-over; None means
    the whole history."""
    heads = {e.field(START_HEAD) for e in led.entries if e.field(START_HEAD) and (key is None or key_order(e.key) < key_order(key))}
    base = _newest_in_history(root, heads)
    if base:
        return base
    args = ["log", "-1", "--format=%H"]
    if key:
        args += ["--invert-grep", f"--grep=Session: {key}"]
    out = _git(root, *args, "--", ledger_path)
    return out.strip() or None if out else None


def foreign_range(root, led: Ledger, key: str | None, ledger_path: str) -> tuple[str | None, str]:
    """``(baseline, end)``: ``key`` reconciles ``baseline..end``. ``end`` is its own start head,
    or HEAD when it recorded none (no key, a stub written before start heads, or a start head no
    longer in HEAD's history). A commit after the newest start head is the next session's."""
    own = led.get(key) if key else None
    end = _newest_in_history(root, {own.field(START_HEAD)}) if own and own.field(START_HEAD) else None
    return foreign_baseline(root, led, key, ledger_path), end or "HEAD"


def foreign_commits(root, led: Ledger, key: str | None, ledger_path: str) -> list[tuple[str, str, str]]:
    """``(hash, author, subject)`` of each commit in ``key``'s range (`foreign_range`) that carries
    no ``Session:`` line and that no ``kind: foreign`` entry names yet, oldest first. A ``Session:``
    line outside the trailer paragraph (an older layout) still makes the commit an agent's
    (procedures.md § Reconciling foreign commits)."""
    base, end = foreign_range(root, led, key, ledger_path)
    named = reconciled(led)
    found = []
    for sha, author, subject, body in log_rows(root, ("%H", "%an", "%s", "%B"), "--reverse", f"{base}..{end}" if base else end) or []:
        if re.search(r"^Session:", body, re.MULTILINE) or any(sha.startswith(n) for n in named):
            continue
        found.append((sha, one_line(author), one_line(subject)))
    return found


# -- banner -------------------------------------------------------------------------------


@dataclass
class Banner:
    key: str
    text: str  # the content under the heading, stripped of surrounding blank lines
    sha: str  # hash of heading and content, the `seen_hash` banner.set compares
    start: int  # heading start in the LF-normalised note
    end: int  # where the next `## ` heading starts


NO_BANNER = "none"  # the `seen` hash of an orientation note with no banner yet: the first `banner set` passes it


def find_banner(note: str) -> Banner | None:
    """The orientation note's banner, or None when it has no ``## Banner (<key>)`` heading yet."""
    return read_banner(note) if BANNER_RE.search(note.replace("\r\n", "\n")) else None


def read_banner(note: str) -> Banner:
    note = note.replace("\r\n", "\n")
    m = BANNER_RE.search(note)
    if not m:
        raise Refusal("the orientation note has no `## Banner (<session key>)` heading", f"the first `banner set` writes it: pass --seen {NO_BANNER}")
    nxt = re.search(r"^## ", note[m.end() :], re.MULTILINE)
    end = m.end() + nxt.start() if nxt else len(note)
    section = note[m.start() : end]
    sha = "sha256:" + hashlib.sha256(section.strip("\n").encode("utf-8")).hexdigest()[:16]
    return Banner(m.group("key"), note[m.end() : end].strip("\n"), sha, m.start(), end)


def replace_banner(note: str, key: str, text: str) -> str:
    if not SESSION_RE.match(key):
        raise Refusal(f"session key {key!r} is not like 2026-10-08a", "pass this session's key")
    newline = "\r\n" if note.count("\r\n") * 2 > note.count("\n") else "\n"
    norm = note.replace("\r\n", "\n")
    b = find_banner(norm)
    if b is None:  # the first banner goes before the orientation note's first `## ` section, so that section still bounds it
        first = re.search(r"^## ", norm, re.MULTILINE)
        start = end = first.start() if first else len(norm)
        if not first and norm and not norm.endswith("\n\n"):
            norm += "\n" if norm.endswith("\n") else "\n\n"
            start = end = len(norm)
    else:
        start, end = b.start, b.end
    tail = norm[end:]
    out = norm[:start] + f"## Banner ({key})\n\n" + text.strip("\n") + "\n" + ("\n" if tail else "") + tail
    return out.replace("\n", newline) if newline != "\n" else out


# -- a close's structured data (CE-392) ----------------------------------------------------

KNOWN = 2  # the newest `close.v` this engine knows; an entry with no `close` object is version 1


def close_data(oplog_text: str) -> dict[str, dict]:
    """``{session key: close}`` from the op log's `session.close` lines. A `session.pause` line carries
    the same object and is no close. A higher ``v`` is returned as it stands: read what is known."""
    out: dict[str, dict] = {}
    for line in oplog_text.split("\n"):
        if '"session.close"' not in line:
            continue
        try:
            op = json.loads(line)
        except ValueError:
            continue
        if isinstance(op, dict) and op.get("op") == "session.close" and isinstance(op.get("close"), dict):
            out[str(op.get("session"))] = op["close"]
    return out


def banner_said(entry: Entry | None, data: dict[str, dict]) -> list[str]:
    """The words of what a close did with the banner (`set`, or `kept <key>`; none: []): its entry's
    `banner:` receipt when it has one (from before CE-392, or by hand), else its op line's (``close_data``)."""
    if entry is None:
        return []
    head = Entry(entry.key, entry.kind, re.split(r"^- \*\*summary", entry.text, maxsplit=1, flags=re.MULTILINE)[0])
    said = (data.get(entry.key) or {}).get("banner")
    return (head.receipt("banner") or (said if isinstance(said, str) else "") or entry.receipt("banner") or "").split()


# -- a close's gate tier (CE-309, DEC-435, DEC-443) ----------------------------------------

TIERS = ("whole", "targeted", "red", "partial", "not run")
CODE_TIERS = ("targeted", "red", "partial")  # what the count counts: `not run` is skipped, `whole` stops it
TIER_RE = re.compile(r"^(?:(?P<tier>whole|targeted|red|partial)[ ]*:[ ]*(?P<rest>\S.*)|(?P<nr>not run)\b.*)$")
GREEN_PHRASE = "whole gate last green at"
GREEN_RE = re.compile(r";\s*whole gate last green at (?P<id>\S+)(?: \(commit (?P<head>[^,()]*), (?P<started>[^()]*)\))?\s*$")


def tier(receipt: str | None) -> str | None:
    """The gate tier a `guards:` receipt opens with (``TIERS``), or None. Lowercase only, on the receipt
    whitespace-collapsed; `whole gate ...` with no colon after `whole` is no tier (legacy receipts open so)."""
    m = TIER_RE.match(" ".join((receipt or "").split()))
    return None if not m else (m.group("tier") or "not run")


def tier_rest(receipt: str | None) -> str:
    """The text after ``<tier>:`` (the whole receipt, collapsed, for `not run` or no tier)."""
    text = " ".join((receipt or "").split())
    m = TIER_RE.match(text)
    return m.group("rest") if m and m.group("rest") else text


def first_clause(receipt: str | None) -> str:
    """``tier_rest`` up to its first ``;``, whitespace-collapsed."""
    return " ".join(tier_rest(receipt).split(";", 1)[0].split())


def green_phrase(id: str, head: str = "", started: str = "") -> str:
    """The text the engine appends to a tiered close's receipt: the last whole-green id, with its commit and time."""
    if id == "unknown":
        return f"; {GREEN_PHRASE} unknown"
    return f"; {GREEN_PHRASE} {id} (commit {head}, {started})"


def carried_green(led: Ledger) -> str | None:
    """The phrase (``GREEN_RE`` match, verbatim) of the newest close whose `guards:` receipt carries one."""
    for e in sorted((e for e in led.entries if e.kind == "close"), key=lambda e: key_order(e.key), reverse=True):
        m = GREEN_RE.search(" ".join((e.receipt("guards") or "").split()))
        if m:
            return m.group(0)
    return None


def code_closes(led: Ledger, upto: str | None = None, ci_stop: str | None = None) -> tuple[int, str | None, bool]:
    """``(n, key, whole)``: the closes since the last whole-green close, newest first (with ``upto``, only
    keys at or before it). `not run` is skipped, ``CODE_TIERS`` add one; it stops at a `whole` close
    (``whole`` True) or at a tier-less one (legacy, closed under the whole-gate rule; ``whole`` False), and
    ``key`` is where it stopped (None: it ran out of closes).

    ``ci_stop`` (CE-339, DEC-464): the key of a close a green CI verdict covers (``working.py::Engine._ci_green_stop``,
    only where ``[gate.ci]`` is declared): the newest close at or before it stops the count like a `whole` one
    (``whole`` True), `not run` included.

    Source is the session ledger, never the run ledger (gitignored, per checkout: gate.py's docstring)."""
    n = 0
    closes = sorted((e for e in led.entries if e.kind == "close" and (upto is None or key_order(e.key) <= key_order(upto))), key=lambda e: key_order(e.key), reverse=True)
    for e in closes:
        t = tier(e.receipt("guards"))
        if ci_stop and key_order(e.key) <= key_order(ci_stop):
            return n, e.key, True
        if t == "not run":
            continue
        if t == "whole":
            return n, e.key, True
        if t is None:
            return n, e.key, False
        n += 1
    return n, None, False
