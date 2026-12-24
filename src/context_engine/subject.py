"""The subject of a commit the engine titles itself (FRAMEWORK §5.5 rule 4, CE-351): what changed, in
words, as `Record DEC-7: <title>`. Pure: it reads op log lines and is handed the record titles.

It never opens with a bare id and a colon, which would read as a task's own commit
(``working.Engine.leading_ids``), and it names only records whose op line says what happened to
them; the commit's `Ops:` line names every op.
"""

from __future__ import annotations

import re
from typing import Callable

from .decisions import compact_ids

SESSION_ID = re.compile(r"\d{4}-\d{2}-\d{2}[a-z]+")  # a ledger or banner line's id: it names no record
IDS_MAX = 32  # characters of ids in one phrase, which leaves a subject room for a title
# op -> the verb a subject opens with; in the middle of one it is in lower case
VERBS = {"new": "Record", "amend": "Amend", "retire": "Retire", "confirm": "Confirm", "supersede": "Supersede"}
ANSWERS = {"ask.answer": "answering", "ask.decide": "deciding"}  # with the decision the same operation recorded
ALONE = {"ask.answer": "Answer {}", "ask.decide": "Decide {}", "ask.comment": "Owner's words on {}"}  # with none


# how a commit that only records opens, whoever's words follow: housekeeping reads no task's work in it (CE-363)
RECORDS = re.compile(r"(?:Record|Amend|Retire|Confirm|Supersede|Answer|Decide|Owner's words on|Baton) [A-Z]+-\d+|(?:Close|Pause|Abandon) \d{4}-\d{2}-\d{2}[a-z]+\b|Banner: |Records: ")


def cut(text: str, limit: int) -> str:
    """``text`` on one line, control characters read as spaces, cut at a word with `...` to fit ``limit``."""
    line = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    if len(line) <= limit:
        return line
    if limit <= 3:
        return ""
    head = line[: limit - 3]
    if line[limit - 3] != " " and " " in head:
        head = head.rsplit(" ", 1)[0]
    return head.rstrip(" ,;:") + "..."


def ids_text(ids: list[str]) -> str:
    """``ids`` once each, by prefix in the order given, consecutive ones as a range, with a count from
    three up; too many apart to list are the first and a count."""
    ids = list(dict.fromkeys(ids))
    prefixes = list(dict.fromkeys(i.rpartition("-")[0] for i in ids))
    number = lambda i: int(i.rpartition("-")[2]) if i.rpartition("-")[2].isdigit() else 0
    text = compact_ids(sorted(ids, key=lambda i: (prefixes.index(i.rpartition("-")[0]), number(i))))
    return f"{ids[0]} (+{len(ids) - 1} more)" if len(text) > IDS_MAX else text + (f" ({len(ids)})" if len(ids) > 2 else "")


def subject(ops: list[dict], title_of: Callable[[str], str], limit: int) -> str:
    """The subject for the op lines ``ops``, at most ``limit`` characters, or "" when no line says a
    record was written that has a readable title (``title_of``: a line's path -> title, or ""): the
    caller then lists the ops."""
    lines = [o for o in ops if o.get("op") != "index" and o.get("id") and not SESSION_ID.fullmatch(str(o["id"]))]
    did: dict[str, list[str]] = {}
    path: dict[str, str] = {}
    answers: dict[str, list[str]] = {}  # answering|deciding -> the questions a decision here settled
    alone: list[tuple[str, str]] = []
    open_: str | None = None  # the newest decision recorded that no question has claimed
    replaced: list[tuple[str, str]] = []  # (old, new); new "" when the pair is not known
    for o in lines:
        op, rid = str(o["op"]), str(o["id"])
        path.setdefault(rid, str(o.get("path") or ""))
        fields = o.get("fields") if isinstance(o.get("fields"), list) else []
        if op in ANSWERS and open_ and open_ != rid:
            answers.setdefault(ANSWERS[op], []).append(rid)
            open_ = None
        elif op in ALONE:
            alone.append((op, rid))
        elif op == "supersede" and "supersedes" in fields and "superseded_by" not in fields:
            if replaced and not replaced[-1][1]:
                replaced[-1] = (replaced[-1][0], rid)
        elif op == "retire" and "supersedes" in fields and "superseded_by" not in fields:
            continue  # the record that replaces the retired one, not a retired one
        elif op in VERBS:
            did.setdefault(op, []).append(rid)
            if op == "new":
                open_ = rid
            elif op == "supersede":
                replaced.append((rid, ""))
    settled = [q for qs in answers.values() for q in qs]
    new = [i for i in did.get("new", []) if i not in settled and i not in [q for _, q in alone]]
    named: list[tuple[str, str]] = []  # (phrase, the id whose title it takes)
    for op, ids in ({"new": new} | {k: v for k, v in did.items() if k != "new"}).items():
        ids = [i for i in ids if op == "new" or i not in new]
        if not ids:
            continue
        text, whose = f"{VERBS[op]} {ids_text(ids)}", ids[0]
        if op == "new":
            text += "".join(f", {how} {ids_text(qs)}" for how, qs in answers.items())
        elif op == "supersede" and len(replaced) == 1 and replaced[0][1] and replaced[0][1] not in new:
            text, whose = f"{text} with {replaced[0][1]}", replaced[0][1]
        named.append((text, whose))
    for op in ALONE:
        if ids := [q for k, q in alone if k == op]:
            named.append((ALONE[op].format(ids_text(ids)), ids[0]))
    title = next((t for _, i in named if (t := title_of(path.get(i, "")).strip())), "")
    if not named or not title:
        return ""
    head = named[0][0]
    for n, (text, _) in enumerate(named[1:], 1):
        more = f", {text[0].lower()}{text[1:]}"
        if len(head) + len(more) > limit - 12:  # room for `: ` and a word of the title
            head += f" (+{len(named) - n} more)"
            break
        head += more
    room = limit - len(head) - 2
    return f"{head}: {cut(title, room)}" if room > 8 else cut(head, limit)
