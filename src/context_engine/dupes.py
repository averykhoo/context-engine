"""How alike two board items are (US-37, CE-326): TF-IDF cosine similarity over title, brief and
body, standard library only. Pure: it takes text and returns scores; the threshold is
`[working] dup_threshold`, and `working.py` reads the board and refuses.

Not checked: meaning. Two items that say one thing in different words score low, so a low score never
says there is no duplicate; `task find` ranks, and the reader judges."""

from __future__ import annotations

import collections
import math
import re
from typing import NamedTuple

NEAR = 0.25  # at or above it, and not refused, `task new`'s reply names the match (CE-326's measurement)
MIN_SHARED = 5  # fewer distinct words in common is a coincidence of short texts, never a refusal ...
SAME = 0.8  # ... unless the texts are this alike: one title filed twice with no body
STOP = frozenset(
    "a an and are as at be been but by can do does for from had has have if in into is it its may must no not of on "
    "one only or so that the then there these this to was were when where which will with".split())
_ID = re.compile(r"\b[A-Z]+-\d+\b")
_LOG = re.compile(r"^## Log\b", re.M)
_BOILER = re.compile(r"^(?:#+ .*|- none yet)[ \t]*$", re.M)  # headings and the template's empty sections say nothing of the task
_WORD = re.compile(r"[^\W_]+")
_SUFFIX = re.compile(r"(?:ing|ed|es|s)$")


class Match(NamedTuple):
    score: float
    shared: int  # distinct words in common
    id: str


def _words(text: str) -> list[str]:
    raw = (w for w in _WORD.findall(_ID.sub(" ", text).lower()) if len(w) > 1 and w not in STOP and not w.isdigit())
    return [_SUFFIX.sub("", w) if len(w) > 4 else w for w in raw]


def terms(title: str, brief: str = "", body: str = "") -> collections.Counter:
    """The counted words of an item, its title twice, its `## Log` and record ids left out."""
    body = _LOG.split(body.replace("\r\n", "\n"), maxsplit=1)[0]
    return collections.Counter(_words(title) * 2 + _words(brief) + _words(_BOILER.sub("", body)))


def rank(new: collections.Counter, items: dict[str, collections.Counter]) -> list[Match]:
    """Every item sharing a word with ``new``, most alike first (ties by id)."""
    df = collections.Counter(w for c in items.values() for w in c)

    def vector(c: collections.Counter) -> dict[str, float]:
        v = {w: (1 + math.log(n)) * math.log((1 + len(items)) / (1 + df[w]) + 1) for w, n in c.items()}
        size = math.sqrt(sum(x * x for x in v.values()))
        return {w: x / size for w, x in v.items()}

    q = vector(new)
    out = []
    for rid, c in items.items():
        if common := q.keys() & c.keys():
            v = vector(c)
            out.append(Match(sum(q[w] * v[w] for w in common), len(common), rid))
    return sorted(out, key=lambda m: (-m.score, m.id))


def is_dup(m: Match, threshold: float) -> bool:
    """Whether a match is refused under ``threshold`` (0 is off)."""
    return threshold > 0 and m.score >= threshold and (m.shared >= MIN_SHARED or m.score >= SAME)
