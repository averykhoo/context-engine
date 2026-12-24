# CE-326 plan: `task new` refuses a near-duplicate; `task find` ranks the board

FROZEN 2026-12-24 (session 2026-12-24b): CE-326 closed; below, the plan as it stood

ACTIVE-PLAN. Planner, session 2026-12-22d, 2026-12-23, read at `51e51b1e`. Verdict: **build**. Nothing in the engine
compares board items today: `src/context_engine/working.py::Engine.find` is a substring search over decisions, and
G-I4 (`src/context_engine/guards.py`) compares decision titles only. No other lane builds it.

## 1. What the measurement says

Corpus: the 428 board items of this repo (352 CE, 76 ASK), each as first committed, replayed in filing order: every
item is scored against the items of its own kind filed before it (426 filings had one). Formula: § 3's code, run
from this file by the script in the appendix.

**Known duplicates.** This repo records no task filed as an unwitting duplicate. What it has:

| pair | what the record says | score |
|---|---|---|
| CE-153 -> CE-154 | closed "merged into" (DEC-162): same file, different refusal | 0.23 |
| CE-159 -> CE-156 | closed "merged into" (DEC-162): one doc sentence covers both | 0.11 |
| CE-205 -> CE-279 | "folded into" by the owner (DEC-393) | 0.18 |
| ASK-23 / CE-145 | the question is about the task | 0.26 |
| CE-319 / CE-341, CE-249 / CE-330, CE-93 / CE-94 | called overlaps | 0.29, 0.01, 0.20 |
| INV-97 / INV-95 (register, not the board) | "a reworded duplicate" (DEC-162): the one true duplicate found | **0.82**; the next entry 0.28 |

The merges are neighbouring tasks folded together, not one task filed twice. A threshold low enough to catch them
(0.11 to 0.23) would refuse more than 4 filings in 10.

**So 14 paraphrases were written** (appendix, `SYN`): each files an existing task again in other words, from its
symptom. They are the planner's, written after seeing the titles, so they are a proxy and probably a kind one.

| threshold | real filings refused, of 426 | of the last 100 filed | paraphrases whose original is refused, of 14 |
|---|---|---|---|
| 0.25 | 169 (39.7%) | 47 | 11 |
| 0.30 | 93 (21.8%) | 27 | 9 |
| 0.35 | 43 (10.1%) | 13 | 7 |
| **0.40** | **29 (6.8%)** | **6** | **5** |
| 0.45 | 18 (4.2%) | 3 | 3 |
| 0.50 | 9 (2.1%) | 2 | 1 |

- **Every refusal of a real filing is counted as a false alarm:** no record calls any of the 29 a duplicate (judged on
  titles and closes, not by reading every pair in full). They are close relatives, e.g. CE-277 / CE-135 (0.54),
  CE-197 / CE-64 (0.52), CE-207 / CE-132 (0.51), CE-191 / CE-36 (0.47), CE-31 / CE-20 (0.46).
- **No threshold separates the two groups.** The paraphrases score 0.09 to 0.54; related but different tasks score up
  to 0.54, and two ASKs 0.61.
- **Ranking works far better than any threshold:** the original is the top match for 11 of 14 and in the top 3 for 13.
  The miss is CE-326 itself (rank 26, 0.09): the paraphrase shares none of its rare words ("near-duplicate", "TF-IDF").
- Variants tried at 0.40, none better: title only, or title and brief (the known pairs get no closer); no suffix
  stripping (a quarter fewer false alarms, but lower paraphrase scores); title three times; only open items (23
  refusals); closed within 30 days (28, against 30 for all closed); requiring a lead over the second match (at equal
  false alarms it catches no more). Comparing across kinds nearly doubles the refusals (51 against 28), since a
  question is about its task.

**Conclusion.** Refusal catches copies and close rewordings only: about a third of the paraphrases. `task find`, and
the near matches named in `task new`'s reply, carry the rest. Say so in the docs; never call a filing "checked for
duplicates".

**Not measured:** the pairs the owner saw in another repo, which CE-326's body asks for. DEC-468 keeps this session out
of the other repos. When one is free, score its pairs and move the config value if they say so.

## 2. Behaviour

1. **`task new`** scores the new item against every item of the same kind, open and closed. It refuses, writing
   nothing, when a match scores at or above `[working] dup_threshold` (0.40) and shares 5 distinct words or more, or
   scores 0.8 or more. It names every such match: id, score, state, title. Exit 2, as every refusal.
2. **`--not-dup CE-5,CE-9`** (MCP `not_dup`) lets it through only when it names every refused match; one left out is
   refused again. The new item's `## Log` opens with `compared with CE-5, CE-9 (--not-dup): not a duplicate`.
3. **The reply names near matches:** at most 3 scoring 0.25 or more, on the same line:
   `CE-9: created at LATER (tasks/...); reads like CE-5 0.31, CE-2 0.27: if it is one of them, comment there and close this`.
   About a third of filings (142 of 426) would carry it.
4. **`task find <text> [--head N]`** lists the board items of every kind most like the text, best first, 10 by default:
   `0.52  CE-5    LATER   <title>  (closed 2026-11-06c)`. The bracket shows only on a closed item. No threshold. No
   word in common: `no matching items`.
5. `dup_threshold = 0` turns 1 and 3 off: the board is not read, and `--not-dup` still logs.

**Calls settled here, all PROVISIONAL** (each is a constant, a config value or a few lines to undo):
- 0.40, not 0.35 or 0.45: at 0.35 one filing in ten is refused, and agents learn to pass the flag blindly (CE-326
  § Traps); 0.45 drops 2 more of the 14 paraphrases.
- All closed items, not "closed recently" as CE-326's body says: 1 or 2 more refusals in 426, no date rule, and it
  catches work already done.
- `task new` only. `ask new`, `task import`, an expired baton's task and direct `Engine.new` calls are not checked:
  questions about one task are alike on purpose, and an import keeps history.
- The comparison goes in the Log, not in a new frontmatter key, so no adopter's schema changes.
- The 5-word floor: "Fix the signup page" against "Fix the login page" on an empty board scores 0.54 on 2 words. Every
  pair here at 0.40 or more shares at least 10, so the floor costs nothing.

**Rejected:** embeddings (the owner: TF-IDF for now); any dependency; `difflib` (character order, not words); warning
only (the owner asked for a check before filing); a lint guard (red on relatives already on the board); a cached index
(reading all 428 records took 3.2 s on a loaded laptop, their frontmatter alone 2.5 s).

## 3. Source changes

Work from the merged result of the running lanes. Grep each symbol first.

**A. `src/context_engine/dupes.py` (new).** This text ran the measurement; copy it as it is.

```python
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
        size = math.sqrt(sum(x * x for x in v.values())) or 1.0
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
```

**B. `src/context_engine/config.py`**
- `src/context_engine/config.py::Working`: add `dup_threshold: float = 0.4`, with a comment (CE-326; 0 is off).
- `src/context_engine/config.py::_PY`: add `float: (int, float)`, so a TOML `0` is taken. `_typed` already handles a
  tuple of types and refuses a bool.
- `src/context_engine/config.py::from_dict`, beside the `whole_gate_every` check: refuse a value outside 0 to 1, remedy
  `give a similarity from 0 to 1 (0.4), or 0 to turn the check off`.

**C. `src/context_engine/working.py`**: `from . import dupes as DU`, two methods beside
`src/context_engine/working.py::Engine.new`, and one parameter on it.

```python
    def alike(self, kinds: tuple[str, ...], title: str, brief: str = "", body: str = "") -> list[tuple[DU.Match, Record]]:
        """The items of the board ``kinds`` that share a word with the text, most alike first (CE-326)."""
        recs = {r.id: r for k in kinds for r in self.store.records(k)}
        texts = {i: DU.terms(str(r.doc.get("title") or ""), str(r.doc.get("brief") or ""), r.doc.body) for i, r in recs.items()}
        return [(m, recs[m.id]) for m in DU.rank(DU.terms(title, brief, body), texts)]

    def dup_check(self, kind: str, title: str, brief: str, body: str, not_dup: list[str]) -> tuple[str, str]:
        """Refuse a new board item that reads like one of its kind (US-37, CE-326), before any write.
        Returns the Log line for the matches ``not_dup`` names, and what the reply says of near ones.

        Not checked: meaning (a reworded duplicate can score low), and other kinds."""
        for rid in not_dup:
            self.store.find(rid)
        log = f"compared with {', '.join(not_dup)} (--not-dup): not a duplicate" if not_dup else ""
        limit = self.w.dup_threshold
        if not limit or kind not in self._board():  # an unknown kind is `new`'s to refuse
            return log, ""
        found = [(m, r) for m, r in self.alike((kind,), title, brief, body) if m.id not in not_dup]
        if dups := [(m, r) for m, r in found if DU.is_dup(m, limit)]:
            ids = ",".join([*not_dup, *(m.id for m, _ in dups)])
            raise Refusal("the new item reads like " + "; ".join(f"{m.id} ({m.score:.2f}, {r.doc.get('state')}: {r.doc.get('title')})" for m, r in dups),
                          f"read each: if one is the same task, file nothing and `task comment` it (`task reopen` a closed one); if none is, rerun with `--not-dup {ids}`, which the item's Log records (the score is shared wording, not meaning: [working] dup_threshold)")
        near = [f"{m.id} {m.score:.2f}" for m, _ in found[:3] if m.score >= DU.NEAR]
        return log, f"; reads like {', '.join(near)}: if it is one of them, comment there and close this" if near else ""
```

In `src/context_engine/working.py::Engine.new`: add `log: str = ""` after `capped`; right after the line that sets `text`
from `body` or `TASK_BODY`, add `if log: text = self._log_line(session, actor, log)(text)`
(`src/context_engine/working.py::Engine._log_line`). One docstring sentence.

**D. `src/context_engine/ops.py`**
- `src/context_engine/ops.py::task_new`: add `not_dup: list[str] | None = None` last. Before `e.new`:
  `log, near = e.dup_check(kind, title, brief, body, not_dup or [])`. Pass `log=log`; append `near` to the reply.
  Docstring: what is refused, and that `not_dup` names the items read and found different.
- New operation `src/context_engine/ops.py::task_find` (new), after `src/context_engine/ops.py::task_list`:
  `@op(write=False, rest="give a smaller head, or more specific words")`, parameters `text: str, head: int = 10`. Refuse an
  empty text. Rows from `e.alike(e._board(), text)[:head]`. Docstring: "Board items most like `text`, best first, by shared
  wording: look before `task_new`. A low score never means there is no duplicate."

**E. `src/context_engine/cli.py`**
- `src/context_engine/cli.py::build`: `--not-dup` on `task new` (default `""`, comma- or space-separated); `task find`
  with a positional `text` and `--head` (int, default 10, declared as `task show` declares its own). Every option needs
  help text.
- `src/context_engine/cli.py::CLI_OPS`: add `"find"` to the tuple of `task` verbs.
- `src/context_engine/cli.py::_params`: add `"not_dup"` to the tuple that `_ids` splits (`deps`, `add`, ...).
- The MCP tool comes from `OPS`; `mcp.py` does not change.

## 4. Tests

**`tests/test_dupes.py` (new)**: the pure module, then the operation through
`ops.OPS["task_new"].call(eng, ops.Caller(key, ACTOR), title=..., body=...)`, on a config like the `eng` fixture of
`tests/test_working.py`. Fixture texts, scored with § 3's code:

- A: title `Export fails on large boards`; body `The CSV export stops at one thousand rows and the file is cut without an error. Read the board in pages and write each page.`
- B: `CSV export is cut on a large board`; `Exporting a board with more than one thousand rows writes a cut file and reports no error. Page through the rows.`
- C: `Import refuses duplicate rows`; `The CSV import writes the same row twice when a file is loaded again. Refuse a row whose key is on the board.`
- F: `Colour the login button`; `The button is grey on the dark theme, so nobody finds it.`
- With A and F filed, B scores 0.66 against A (10 shared words) and C scores 0.15 (4 shared).

| test | input | expect | break it so |
|---|---|---|---|
| a near-duplicate is refused | A and F filed, then B | `Refusal` naming A's id and `0.66`; op log bytes and record count unchanged | drop the `dup_check` call in `task_new` |
| a related task is filed | A and F, then C | filed | `MIN_SHARED = 1` and default threshold 0.1 |
| the flag must name every match | A, then A again with `not_dup=[first]`, then B with only the first | refused, naming the second | treat any non-empty `not_dup` as a pass |
| the flag passes and is logged | then B with both ids; also a bare title with the default body | filed; `## Log` holds `compared with` and the ids | drop `log=log` |
| an unknown id in the flag | `CE-99` | refused | drop the `store.find` loop |
| a closed item counts | A closed, then B | refused, says `closed` | skip closed records in `alike` |
| the other kind does not | B's text inside a valid question, then B as a task | filed | pass `self._board()` instead of `(kind,)` |
| short titles | `Fix the login page`, then `Fix the signup page` | filed | `MIN_SHARED = 1` |
| one bare title twice | `Fix the login page` twice | refused, `1.00` | `SAME = 2` |
| nothing to score | titles `---` and `CE-1` | filed, no error | remove `or 1.0` in `rank` |
| the Log is not read | an item titled as F whose `## Log` alone holds B's text (with LF, and with CRLF), then B | filed | drop the `_LOG` split; drop the CRLF replace |
| the reply names near ones | `dup_threshold = 0.9`; A, then B | filed; the reply holds `reads like` and A's id | `NEAR = 0.99` |
| off | `dup_threshold = 0`; A twice | filed, no `reads like` | drop `not limit` |
| `task find` ranks | A and F filed; `export cut at a thousand rows`; then `zzz` | A first; `no matching items` | sort ascending |
| config | `0` and `0.4` load; `-0.1`, `1.5`, `true`, `"x"` | refused | drop the range check; drop the `_PY` entry |

If a listed break leaves its test green, the test is not checking that line: fix the test, not the table.

**Existing tests that move**
- `tests/test_mcp.py::CALLS`: add `"--not-dup", "CE-3"` and `"not_dup": ["CE-3"]` to `task_new`; add
  `"task_find": (["words", "--head", "3"], {"text": "words", "head": 3})`.
- `tests/test_kit.py::test_the_config_template_names_every_key_the_engine_reads_and_parses` is red until the template
  has the key; also assert the template's value equals `C.Working().dup_threshold`.
- Files that file tasks through the CLI: `tests/test_working.py`, `tests/test_decisions.py`, `tests/test_intent.py`,
  `tests/test_kit.py`, `tests/test_lanes.py`. None should trip. If one does, give it a distinct title; do not raise the
  threshold.
- Add `tests/test_dupes.py` to `tools/ci_chunk_weights.json`, as `tools/ci_chunks.py` says.

**Run** through `gate run --tests`: `tests/test_dupes.py`, `tests/test_mcp.py`, `tests/test_cli_help.py`,
`tests/test_config.py`, `tests/test_kit.py`, `tests/test_manual_mode.py`, `tests/test_plugin.py`, `tests/test_working.py`
and the three other files above. Sabotage with a fresh `PYTHONPYCACHEPREFIX`, one `Sabotage:` line each. In a worktree,
first check that `context_engine.__file__` is the worktree's.

## 5. Docs, runbooks, kit copies

- `src/context_engine/kit/context.toml.template` and this repo's `context.toml`, under `[working]`: `dup_threshold = 0.4`
  with the comment `0 is off; provenance: MEASURED 2026-12-23, the engine repo's 426 filings replayed: 6.8% refused, 5 of
  14 paraphrases caught; wrong if agents pass --not-dup without reading, or a real duplicate scores below it`. G-D9
  needs the `provenance:` and `wrong if` parts.
- `docs/runbooks/manual-mode/task-new.md`: a step before "Id". By hand, search `tasks/` for the two or three rarest words
  of the title and body, read what matches, and log `compared with <ids>: not a duplicate`. Nobody computes TF-IDF by hand.
- `docs/runbooks/manual-mode/task-find.md` (new): the preamble line of `docs/runbooks/manual-mode/task-list.md`, then
  `### context-engine task find`, what it prints, the by-hand search, and a **Why:** line. Link it in
  `docs/runbooks/manual-mode/README.md` after `task list`.
- `docs/runbooks/procedures.md` § Intake, row 7: `look first with context-engine task find "<words>"`, before "file a task
  first for any that has none".
- Run `tools/stitch_manual_mode.py`, which rewrites `docs/runbooks/manual-mode.md` and the kit's copies of both. Copy
  `procedures.md` to `src/context_engine/kit/docs/runbooks/procedures.md` byte for byte.
- `docs/framework/FRAMEWORK.md`: §8.0.2, Tasks row: `find(text, head)`, and `new` with `not_dup`. §5.2: one bullet on what
  is refused, that ranking finds more than the score does, and what is not checked.
- `docs/framework/RELEASE-NOTES.md`, on top of the open version (0.7 if it has opened): on by default, no upgrade step,
  `0` turns it off.
- `docs/evidence/duplicate-tasks-2026-12-23.md` (new): FROZEN; § 1 and the appendix of this plan.
- The contract does not change.

## 6. Records (after the merge)

- Two criteria, `criterion new --from US-37`, with the next free numbers after the merge, since other lanes add some:
  (1) `task new` refuses a near-duplicate of its kind at `[working] dup_threshold`, writing nothing, until `--not-dup`
  names every match, which the item's Log records; (2) `task find` ranks board items by the same score.
- One PROVISIONAL decision holding § 2's settled calls.
- `review: [shipped]` applies (FRAMEWORK §5.2). Text for the design review: affects: every agent filing a task, every
  adopter. reduced: false refusals train agents to pass the flag | rung: reduce | why: relatives score like duplicates |
  control: a measured 0.40, and the flag must name each match. residual: a reworded duplicate, or one filed in another
  worktree at the same time, is not refused | rung: individual | why: the score is wording, and each tree sees only its
  own board | control: `task find` at intake, the near matches in the reply. File the residual with `task close --residual`.

## 7. Likely conflicts with the running lanes

| lane | files | what to do |
|---|---|---|
| CE-242 | `ops.py`, `cli.py`, `tests/test_mcp.py::CALLS`, manual-mode `README.md`, FRAMEWORK, release notes | separate hunks; re-run the stitch, never merge `manual-mode.md` by hand |
| CE-349 | `config.py`, `cli.py::build`, `procedures.md` § Intake rows 1 and 5, FRAMEWORK | row 7 is ours; close lines |
| CE-330 | FRAMEWORK, runbooks, release notes | land after it; the note goes under 0.7 |
| CE-339 | `config.py`, the template, `context.toml`, `tests/test_kit.py` | additive |
| CE-344, CE-352 | `src/context_engine/working.py::Engine._owner_record`, `src/context_engine/working.py::Engine._now_short` | none expected |
| CE-340 | which readers run | none expected |

Size: about 120 lines of source, 150 of tests, 80 of docs by hand (the stitched and kit copies are generated).

## Open calls

None. The threshold and the other calls are PROVISIONAL and cheap to undo.

## Appendix: the measurement script

Run from the repo root: `<interpreter> <this script> <this plan>`. It reads § 3's code out of the plan, then git history
and `tasks/`; it writes nothing.

```python
import glob, re, subprocess, sys, types
F = "`" * 3
src = open(sys.argv[1], encoding="utf-8").read().split(F + "python\n")[1].split(F)[0]
S = types.ModuleType("S"); sys.modules["S"] = S; exec(src, S.__dict__)
def fm(s):
    f={}
    for l in s.splitlines():
        m=re.match(r"([a-z_]+): (.*)",l)
        if m: f[m[1]]=m[2].strip("'").strip('"')
    return f
def split(t):
    m=re.match(r"---\n(.*?)\n---\n?(.*)",t,re.S)
    if not m: print("UNPARSED",repr(t[:80])); return {},t
    f=fm(m[1])
    b=re.split(r"^## (?:Log|Resolution)\b",m[2],maxsplit=1,flags=re.M)[0]
    return f,b
out=subprocess.run(["git","log","--diff-filter=A","--no-renames","--format=@%H","--name-only","--","tasks"],capture_output=True,text=True).stdout
first={};c=None
for l in out.splitlines():
    if l.startswith("@"): c=l[1:]
    elif l.endswith(".md"): first[l]=c
names=[p.replace("\\","/") for p in glob.glob("tasks/*.md")]
names=[n for n in names if re.search(r"/(CE|ASK)-\d+",n) and n in first]
r=subprocess.run(["git","cat-file","--batch"],input="".join(f"{first[n]}:{n}\n" for n in names).encode(),capture_output=True).stdout
D={};i=0
for n in names:
    e=r.index(b"\n",i);sz=int(r[i:e].split()[-1]);t=r[e+1:e+1+sz].decode().replace(chr(13),"");i=e+2+sz
    rid=re.search(r"(CE|ASK)-\d+",n)[0]
    f,b=split(t); cur,_=split(open(n,encoding="utf-8").read())
    D[rid]=dict(title=str(f.get("title","")),brief=str(f.get("brief") or ""),body=b,created=str(f.get("moved") or f.get("created")),closed=str(cur.get("closed") or ""),state=cur.get("state"))
KNOWN=[("CE-154","CE-153"),("CE-159","CE-156"),("CE-279","CE-205"),("ASK-23","CE-145"),("CE-330","CE-249"),("CE-341","CE-319"),("CE-94","CE-93")]
SYN = [
 ("CE-326", "Warn when filing a board item that already exists", "Agents keep adding tasks that repeat one already on the board, and someone has to merge them later. Before writing a new item, compare its text with the existing ones and show the closest."),
 ("CE-242", "An upgrade --dry-run", "There is no way to see what moving a repo to a newer engine version would change without doing it. Add a mode that lists the files and config keys it would touch and writes nothing."),
 ("CE-340", "Readers gate: run just the tests whose files changed", "After a hand edit outside the code scope, gate run --readers runs every reader test although most read other files. Pick the ones that read the edited file."),
 ("CE-344", "A deferred decision closes its question", "Answering with a DEFERRED decision marks the owner question as settled, so it drops off orient although nothing was decided. Keep it open."),
 ("CE-128", "A corrupt line in ops.jsonl from another session blocks commit", "context-engine commit fails when the op log holds one line that is not JSON, even if the line belongs to someone else. Skip it with a warning."),
 ("CE-153", "doc archive can move HANDOFF.md, context.toml and the ledger", "doc archive accepts the engine's own files. Moving the ledger breaks every command. It should refuse them."),
 ("CE-191", "Session close should complain when nothing is at NOW", "After closing the last NOW item the next session has no top task and lint is red. Print a clear warning at close with what to do."),
 ("CE-31", "An answered question can be reopened", "task reopen on a closed ASK puts it back on the board although its decision stands. Refuse it and point to superseding the decision."),
 ("CE-64", "Session trailer is not recognised by git", "A blank line between Session: and Co-Authored-By: means git reads only the last paragraph as trailers, so our own commits show up as foreign."),
 ("CE-246", "Agent worktrees show as untracked files", "git status lists .claude/worktrees after a subagent makes one. init should add it to the ignore file."),
 ("CE-146", "Plugin orient hook does not run beside an old settings hook", "If settings.local.json has any hook naming orient, the plugin skips its own, even when that hook points at a python that is gone. Nothing prints at session start."),
 ("CE-85", "MCP server times out on startup on a loaded laptop", "The server needs over 30 seconds to start when the machine is busy and Claude Code gives up. Document how to raise the timeout."),
 ("CE-28", "One list of open owner questions across all repos", "The owner has to open each repo to see what is waiting on them. Generate a single index at session start."),
 ("CE-154", "Archiving by line range breaks pointers", "doc archive --lines leaves references to the removed lines dangling. Check them before the write."),
]
num = lambda k: int(k.split("-")[1])
order = sorted(D, key=lambda k: (D[k]["created"], num(k)))
T = {k: S.terms(d["title"], d["brief"], d["body"]) for k, d in D.items()}
rows = []
for i, a in enumerate(order):
    r = S.rank(T[a], {b: T[b] for b in order[:i] if b[0] == a[0]})
    if i and r: rows.append((i, a, r))
CE = {k: v for k, v in T.items() if k[0] == "C"}
syn = [(rid, S.rank(S.terms(t, "", b), CE)) for rid, t, b in SYN]
print("filings", len(rows), "with CE", sum(r[1][0] == "C" for r in rows))
for th in (.25, .3, .35, .4, .45, .5):
    h = [r for r in rows if any(S.is_dup(x, th) for x in r[2])]
    print(th, "refused", len(h), f"{100*len(h)/len(rows):.1f}%", "CE", sum(r[1][0] == "C" for r in h), "first 50:", sum(r[0] < 50 for r in h), "last 100:", sum(r[0] >= len(order) - 100 for r in h), "avg listed %.1f" % (sum(sum(S.is_dup(x, th) for x in r[2]) for r in h) / max(1, len(h))), "| paraphrase original refused", sum(any(x.id == rid and S.is_dup(x, th) for x in r) for rid, r in syn), "of", len(syn))
print("reply line (top3 >= .25, not refused at .4):", sum(not S.is_dup(r[2][0], .4) and r[2][0].score >= .25 for r in rows))
print("original in top3 at >= .25:", sum(any(x.id == rid and x.score >= .25 for x in r[:3]) for rid, r in syn), "; in top3 any score:", sum(any(x.id == rid for x in r[:3]) for rid, r in syn), "; top1:", sum(r[0].id == rid for rid, r in syn))
print([(rid, [i + 1 for i, x in enumerate(r) if x.id == rid], [round(x.score, 2) for x in r if x.id == rid], r[0].id, round(r[0].score, 2)) for rid, r in syn])
print("min shared among >= .4:", sorted(x.shared for r in rows for x in r[2] if x.score >= .4)[:8])
print(">= .4:", [(a, r[0].id, round(r[0].score, 2)) for i, a, r in sorted(rows, key=lambda z: -z[2][0].score) if r[0].score >= .4])
print("known:", [(a, b, round(next((x.score for x in S.rank(T[a], {k: v for k, v in T.items() if k != a}) if x.id == b), 0), 2)) for a, b in KNOWN])
def mini(*ts): 
    d = {f"CE-{i}": S.terms(*t) for i, t in enumerate(ts[1:], 1)}
    return [(x.id, round(x.score, 2), x.shared, S.is_dup(x, .4)) for x in S.rank(S.terms(*ts[0]), d)]
print("small boards:", mini(("Fix the signup page",), ("Fix the login page",)), mini(("Fix the login page",), ("Fix the login page",)), mini(("Fix login page",), ("Fix the login page",), ("Write docs",)), mini(("One",), ("One",)), mini(("Two",), ("One",)), mini(("---",), ("One",)), mini(("CE-1",), ("One",)))
A = ("Export fails on large boards", "", "The CSV export stops at one thousand rows and the file is cut without an error. Read the board in pages and write each page.")
B = ("CSV export is cut on a large board", "", "Exporting a board with more than one thousand rows writes a cut file and reports no error. Page through the rows.")
Cc = ("Import refuses duplicate rows", "", "The CSV import writes the same row twice when a file is loaded again. Refuse a row whose key is on the board.")
F = ("Colour the login button", "", "The button is grey on the dark theme, so nobody finds it.")
print("fixture:", mini(B, A, F), mini(Cc, A, F), mini(B, A), mini(Cc, A))
r = open("src/context_engine/REGISTER.md", encoding="utf-8").read(); ent = {x.split(":")[0]: S.terms("", "", re.sub(r"\(retired[^)]*\)", "", x.split("\n- **retired")[0])) for x in re.split(r"^## ", r, flags=re.M)[1:]}
print("register INV-97:", S.rank(ent.pop("INV-97"), ent)[:2])
```
