"""Working-state operations: sessions, the board, owner questions, batons, pauses, the banner,
``orient()`` and the working-state guards (FRAMEWORK §5, §6.1, §6.3, §6.4, §8.4).

Every operation here is one function that the CLI and the MCP server call. Each
write goes through the store, so it is checked against its kind's schema, made under the repo
lock and logged with the session key and the actor. Every write returns one line.

Which kinds play which part is configured in ``[working]`` of ``context.toml``; an operation
whose part is not configured refuses and says so.

Deliberately not handled here: rotating the ledger (CE-169), and the `hk_` operation not
built yet (``hk.ratchet``: no ratcheting floor exists until G-V2's, CE-168).
"""

from __future__ import annotations

import datetime as dt
import collections
import functools
import itertools
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterable, NamedTuple

from . import __version__
from . import archive as A
from . import decisions as D
from . import dupes as DU
from . import guards as G
from . import ledger as L
from . import criteria as CR
from . import okf
from . import manual as M  # the by-hand runbook's per-operation files (CE-325)
from . import msg as MSG
from . import review as R
from . import bootstrap as K  # the kit: its block markers, kit block and contract (G-D0)
from . import commit as C
from .actors import committed_actor
from . import xrepo
from . import gate as GATE
from . import ci as CIR
from .bootstrap import ANY_BEGIN  # the kit block's begin marker, any version
from .config import CONFIG_NAME, Config, Kind, claude_home
from .errors import Refusal
from .store import ACTOR_RE, ALIASES, SESSION_OWNED, SESSION_RE, WAIT_MAX, WAIVE_COPY_REMEDY, BodyCheck, Failure, Record, Store, _now, amended, coerce, key_order, log_line, waited, waiting_ids
from .subject import RECORDS, cut, ids_text
from . import usage as U

ID_RE = re.compile(r"\b[A-Z]+-\d+\b")
SESSION_TRAILERS = "%(trailers:key=Session,valueonly,separator=%x2C)"  # git's format for a commit's `Session:` values
CLOSES_TRAILERS = "%(trailers:key=Closes,valueonly,separator=%x2C)"
LEADING_IDS_RE = re.compile(r"\s*([A-Z]+-\d+\b(?:(?:[\s,&]|and\b)+[A-Z]+-\d+\b)*)\s*(?::|$)")  # the ids a `record retire --why` opens with, before its colon (CE-349)
SILENT_PHRASE = "accepted silently"  # the count `session close` wants in the summary when a reviewer accepted calls unflagged (CE-237, DEC-391)
KILL_BAR = "Kill bar"  # the board-item section holding a bar written before a run (CE-108)
LABEL_RE = re.compile(r"[a-z0-9][a-z0-9_-]*")
VERDICTS = ("KILL", "PASS", "VOID")  # the bar fired; it did not; the run cannot judge it
VERDICT_RE = re.compile(rf"(?:{'|'.join(VERDICTS)}):\s*\S.*")
RESIDUAL_FORM = "<risk> | rung: <reduce|collective|individual> | why: <why not eliminated> | control: <the guard or rule> | affects: <who>"  # a residual stated at `task close` (CE-120)
HAZARD_LABEL = "hazard"  # the board label of a suspected, unconfirmed hazard, whose close must resolve it (FRAMEWORK §7.4, CE-29)


SCRATCH_REMEDY = ("only this machine has that file: move what matters into a tracked evidence doc (read it whole first, and cut private details if the repo is public) "
                  "and cite that; to name the place and not the evidence, name the directory without the file. Nothing was written")


def _owner_actor(actor: Any) -> bool:
    """Whether ``actor`` is the owner or a human: their words are stored whole (CE-370)."""
    return str(actor or "").strip().lower().startswith(("owner", "human:"))


def clean_labels(labels: list[str]) -> list[str]:
    """The labels `task new` stores: stripped, lowercased and deduplicated, each one word of
    `[a-z0-9_-]` that opens with a letter or digit (CE-311)."""
    out = list(dict.fromkeys(str(x).strip().lower() for x in labels))
    if bad := [x for x in out if not LABEL_RE.fullmatch(x)]:
        raise Refusal(f"{bad[0]!r} is not a label", "a label is one word of a-z, 0-9, `_` and `-`, opening with a letter or digit; repeat `--label` for each")
    return out


RESIDUAL_EXAMPLE = '--residual "a stale cache shows old prices | rung: collective | why: the source sends no change notice | control: the hourly refresh | affects: the shop\'s customers"'  # shown with the refusal of a malformed one (CE-358)


def is_hazard(doc: Any) -> bool:
    """Whether a board item is labelled `hazard` (FRAMEWORK §7.4), in any case: a false negative
    closes a hazard blind, a false positive costs one `--residual none` (CE-29)."""
    return any(str(x).strip().lower() == HAZARD_LABEL for x in D.as_list(doc.get("labels")))


# G-D0 (DEC-23): the engine is major.minor.patch, the framework major.minor; `0.5.*` == `0.5`
VERSION_RE = re.compile(r"(?P<major>\d+)\.(?P<minor>\d+)\b")
PIN_RE = re.compile(r"(?P<major>\d+)\.(?P<minor>\d+)(?:\.\*)?")
AMENDMENT_ENTRY_RE = re.compile(r"^- \*\*[^\n]*?\):\*\* (.*?)(?=^- \*\*|\Z)", re.MULTILINE | re.DOTALL)  # store.py::amended's entries
CONFIRMED_RE = re.compile(r"confirmed \(by [^)]*\): (.*)")  # Engine.confirm's amendment text


def confirmation_words(body: str) -> list[str]:
    """The words of each `confirmed (by <who>): <words>` amendment of a story's body, each with
    its whitespace collapsed (the entry's own indentation included), so a quote re-wrapped or
    re-indented is still the same words."""
    out = []
    for m in AMENDMENT_ENTRY_RE.finditer(okf.get_section(body, "Amendments") or ""):
        if c := CONFIRMED_RE.fullmatch(" ".join(m.group(1).split())):
            out.append(c.group(1))
    return out


EPIC_LABEL = "epic"  # CE-275: exempt from the blocked-in-NEXT rule (DEC-374)
BRIEF_MAX = 120  # FRAMEWORK §5.2: a constraint, not a summary
BOARD_OWNED = {
    "state": "close or reopen",
    "status": "close or reopen (status is derived from state)",
    "closed": "close or reopen",
    "moved": "touch or promote (moved is never hand-edited, FRAMEWORK §5.2)",
    "updated": "any operation (it is bumped on every write)",
    "pri": "promote",
    "deps": "dep",
    "last_asked": "ask raised or ask later",
    "answered": "ask answer; an answer changes only through its decision (`record amend`, `decision supersede`), and a one-off grant (`ask answer --grant`) never changes",
    "agent_decided": "ask decide; it changes only through its decision (`decision accept` confirms it, `ask answer` overturns it)",
}
# A decision's keys that `decision set` refuses (CE-32), each with the remedy. The engine-owned
# `type`, `id` and `body_sha` are refused by Store.set itself.
_FIXED = "it is fixed when the record is created (provenance of the decision); note a correction with `record amend <id> \"<text>\"`"
DECISION_OWNED = {
    "status": "use `decision supersede <id> <new>`: OKF status is derived from SUPERSEDED",
    "answers": "it is written by `ask answer` and never changes",
    D.ACCEPTED_BY: "it is written by `decision accept`, from the caller's actor: who accepted the decision, the owner or a reviewer (FRAMEWORK §6.5)",
    D.COVERED_BY: "it is written by `decision accept --covered-by <owner record>` or `--gap`: what the acceptance rests on (FRAMEWORK §6.5)",
    **{k: _FIXED for k in ("actor", "decided", "session", "attribution", "imported_from", "generated", "ruled_by")},
    "verified": "an owner's endorsement must be the owner's own words, which no operation can supply: record them with `record amend <id> \"<the owner's words>\" --speaker owner`",
    **{k: "use `decision supersede <old> <new>`: it writes both directions" for k in ("supersedes", "superseded_by")},
    "narrowed_by": "it is the backlink `relaxes` writes: run `decision link <other> <id> --rel relaxes` on the decision that narrows this one",
    **{k: "use `decision link <id> <target> --rel <field>`; no operation removes an id link (ids are never reused, so it never goes stale)" for k in D.LINK_FIELDS if k not in ("supersedes", "superseded_by", "narrowed_by", "tasks", "code")},
    "tasks": "add one with `decision link <id> <task>`; remove one linked by mistake with `decision unlink <id> <target>`",
    "code": "add one with `decision link <id> <file::symbol>`; move one when the code moves with `decision relink <id> <old> <new>`; take a REJECTED decision's link to removed code out with `decision unlink <id> <file::symbol>`",
    ALIASES: "a decision's earlier ids are provenance, fixed when it is created (`decision import`, or `record new decision ... --set aliases=[<old id>]`)",
}


def actor_model(actor: str) -> tuple[str, str] | None:
    """An agent actor's (harness, model) in one spelling (CE-122): lowercase, `.` and `_` read as
    `-`, a leading `claude-` dropped from the model, so `claude-code/claude-opus-5-5`,
    `claude-code/Opus-5.5` and `claude-code/opus-5_5` are one agent. None for a `human:` or
    `process:` actor, which is the owner's or a tool's own spelling. DEC-324's committed form
    (`claude-code/opus-5.5`) reads as the same agent as its API id."""
    if actor.startswith(("human:", "process:")) or "/" not in actor:
        return None
    harness, model = actor.split("/", 1)
    model = re.sub(r"[._]", "-", model.lower())
    return harness.lower(), model.removeprefix("claude-")


def actor_lacks_model_id(actor: str) -> bool:
    """True when the commit code would give this actor the bare `Claude <noreply@anthropic.com>` co-author (CE-317):
    a Claude harness (`claude-code/agent`, `claude-code/test`) whose model part is no Claude model id. It asks
    ``commit.co_author`` itself, so the warning fires exactly when that fallback does: not for `codex/assistant`
    (no co-author), a real id, a role actor, or while `CE_CO_AUTHOR` sets another line."""
    return C.co_author(actor, strict=False) == f"Claude <{C.ANTHROPIC}>"


def same_agent(a: str, b: str) -> bool:
    """Two actor spellings that name one agent (CE-122): the same harness and model in
    ``actor_model``'s spelling, or one model a dash-prefix of the other (`opus` and `opus-5-5`,
    a bare tier and a versioned id)."""
    x, y = actor_model(a), actor_model(b)
    if not x or not y or x[0] != y[0]:
        return False
    return x[1] == y[1] or x[1].startswith(y[1] + "-") or y[1].startswith(x[1] + "-")


def _unheld(recs: list[Record]) -> list[Record]:
    """The records not at HOLD (CE-188): the open items that count as live work."""
    return [r for r in recs if r.doc.get("pri") != HOLD]


def _resolved(alias: str | None, rid: str) -> str:
    """The line that says an alias was looked up, so a reader knows which record answered."""
    return f"{alias} is an alias of {rid}\n" if alias else ""
TASK_BODY = "{summary}\n\n## Traps\n\n- none yet\n\n## Read first\n\n- none yet\n\n## Log\n"
SHOW_LOG_HEAD = 5
LINK_RELS = ("tasks", "creates", "amends", "retires", "relaxes", "code", "refs")  # what `decision link` writes
HOUSEKEEPER = "process:housekeep"
PLUGIN_KEY = re.compile(r"context-engine@[A-Za-z0-9._-]+")  # a key printed inside a command the owner runs (CE-359)
MCP_MARK = "mcp-seen"  # in the lockfile's directory: the MCP server has reached this clone (CE-177, DEC-258)
BANNER_REST = "`context-engine banner show`"  # where orient says the rest of a cut banner is
RERANK_HOW = "The full rerank is procedures.md § Rerank: run it now that NEXT is empty, or whenever the owner asks."
RERANK_REST = "procedures.md § Rerank"
DEFERRED_HOW = ("A deferred decision settles no question at triage (`ask decide`, `decision accept --covered-by`). "
                "Ask the owner to resolve it, one way or the other: they deferred it, so something may still be open for them. "
                "On a yes, record their words as a new decision (`record new decision`, `actor: owner`, or `ask answer`), then `decision supersede <id> <new>`. "
                "On a no, `record amend <id> --speaker owner`, then `decision set` REJECTED (BUILT only if it is already built).")
# The route a yes to a DEFERRED decision takes, `{id}` filled with its id (CE-353)
DEFERRED_YES = ("on the owner's yes, record their words as a new decision (`record new decision \"<title>\" --file <words.md> --set actor=owner`, "
                "or `ask answer` where a question is open on it), then `decision supersede {id} <new>`: no amendment first, and never BUILT for a yes not built yet")
# The held tier (CE-188, DEC-162): an open item at it is never ready, so G-W5's NOW rule, the empty-NOW
# warnings and `rerank_due` leave it out, and `parked_deps` flags a dep on it. Read by its literal name,
# like NOW, NEXT and SOMEDAY: a repo whose `pri` enum lacks it gets none of this.
HOLD = "HOLD"
NOT_BEFORE = "not_before"  # the instant before which a held task neither leaves HOLD nor closes (US-22, DEC-513)
# orient's banner is served last but one (CE-75); `Last close`, a copy of a ledger entry, after it (CE-195)
BANNER_RANK, LAST_CLOSE_RANK = 3, 4
# The `housekeeping:` receipt a one-call close checks its entry's prose with before `hk run close`
# writes (CE-195): as wide as a real one at up to 99 writes (`hk run close: 2 writes, 3 op log lines`)
HK_RECEIPT_STANDIN = "hk run close: 00 writes, 00 op log lines"
HK_NOTHING = "hk run close: 0 writes, 0 op log lines"  # a run that did nothing leaves no receipt
# CE-309 (DEC-435, DEC-443): a baton titled with WHOLE_GATE is a red or partial close's debt, marked done by a `whole` close;
# the engine's own nag (never a baton, DEC-443's ruling) opens its Still owed line with WHOLE_GATE_OWED
WHOLE_GATE = "whole gate"
WHOLE_GATE_OWED = "whole gate owed"
# The remedy for a board item's citation (CE-213): the item is not stamped, so nothing was written and a rewrite is free.
BOARD_CITES_REMEDY = ("lint G-D3 would fail it, and the next milestone would commit it red: put an id of another repo in backticks "
                      "(`` `ASK-32` ``) saying which repo, or in a blockquote; cite an id of this repo only once it exists or this session "
                      "reserved it (`id reserve`, then `--id`). Nothing was written")
BOARD_CODE_REMEDY = ("lint G-D3 would fail it, and the next milestone would commit it red: cite a file and symbol that exist (grep "
                     "it first), put ` (new)` after the span of one this item will create, or write another repo's without "
                     "backticks. Nothing was written")

# The remedy of the write-time twin of G-D3's record citations (CE-183, DEC-205 to DEC-209)
CITES_REMEDY = ("the text is stamped and never edited, so a citation G-D3 fails there cannot be fixed later: put an id of another repo in backticks "
                "(`` `ASK-32` ``), saying which repo in the words around it, since G-D3 does not read inline code (in an owner's quote that is "
                "markup, not a change of their words; in a new record a blockquote is the alternative, but an amendment's first line follows its "
                "`- **<key> (<actor>):**` prefix, so a `>` or a fence opened there hides nothing); cite an id of this repo only once it exists "
                "(`task show` / `decision show` it) or this session reserved it (`id reserve`, then write it with `--id`); never a guessed "
                "next number. Nothing was written")
# The same for a text that becomes a `## Log` or ledger entry (CE-312)
LOG_CITES_REMEDY = ("a log or ledger entry is never edited: separate ids run together; put an id of another repo in backticks, saying which "
                    "repo (a whole quote of the owner may go in backticks too); cite an id of this repo only once it exists or this session "
                    "reserved it (`id reserve`). Nothing was written")


# A one-off permission (CE-190, DEC-162, DEC-247): `ask answer --grant` writes the owner's words, as
# GRANT_RE reads them, into the question's own `## Grant` section, and `answered: {on, session, grant}`
# holds that section's okf.body_sha; it mints no decision. G-W4 checks the hash at rest.
GRANT = "Grant"
OWNER_WORDS = "Owner words"  # CE-208: the section `ask comment` appends the owner's partial answer to
ACCEPTED = "Accepted recommendation"  # CE-209: a decision's copy of the recommendation the owner accepted: agent text
GRANT_RE = re.compile(r'Owner, granting (?P<id>\S+): \*"(?P<words>.*)"\*', re.DOTALL)
A_GRANT = "a one-off grant"  # what `_answered_by` names for a grant, where an answer names its decision


def _grant_text(rid: str, words: str) -> str:
    """The `## Grant` section's text for ``rid``: the owner's words, verbatim, in one quote."""
    return f'Owner, granting {rid}: *"{words}"*'


def _is_grant(answered: Any) -> bool:
    """An `answered:` mapping written by `ask answer --grant`: a `grant` hash and no `decision`."""
    return isinstance(answered, dict) and bool(answered.get("grant")) and not answered.get("decision")


def answered_remedy(rid: str, dec: str, was: str | None = None) -> str:
    """What to do instead of reopening or re-answering an answered question (CE-31): the answer
    is a decision. ``dec`` is the decision that stands now; ``was`` the owner's answer it replaced."""
    now = f"the owner's answer was {was}, superseded by {dec}" if was and was != dec else f"the owner's answer is {dec}"
    return (f"{now}: change it with `record amend {dec} \"<words>\" --speaker owner` or replace it "
            f"with `decision supersede {dec} <new DEC>`; for a follow-up, `ask new \"<question>\" --body-file <ask.md>` citing {rid} and {dec}")


def grant_remedy(rid: str) -> str:
    """``answered_remedy`` for a question answered by a one-off grant (CE-190): there is no
    decision to amend or supersede, and the words under `## Grant` are never edited."""
    return (f"the owner's answer was {A_GRANT}, its words under `## {GRANT}`, and it minted no decision, so there is nothing to amend or supersede: "
            f"for a follow-up, `ask new \"<question>\" --body-file <ask.md>` citing {rid}")


def _answered_by(answered: Any) -> str:
    """The decision id in a question's `answered:` mapping, ``A_GRANT`` for a one-off grant
    (CE-190), or a placeholder."""
    if _is_grant(answered):
        return A_GRANT
    return str(answered.get("decision") or "<DEC>") if isinstance(answered, dict) else "<DEC>"


def _decided_by(decided: Any) -> str:
    """The decision id in a question's `agent_decided:` mapping (CE-218), or a placeholder."""
    return str(decided.get("decision") or "<DEC>") if isinstance(decided, dict) else "<DEC>"


def _decided_line(rid: str, dec: str) -> str:
    """The line a close summary holds for a question an agent decided (CE-218)."""
    return f"{rid} decided by the agent as {dec} (overturn: ask answer {rid})"


def _milestone(fn):
    """The operation is a milestone (FRAMEWORK §5.5 rule 4, DEC-36): under the `milestones`
    policy its end commits its writes, with every op log line HEAD lacks and the files they
    name. Milestones are what must reach HEAD at once: a task's close, a hand-off to the
    next session (a baton, a pause), the session's own close or pause, another session's stub
    abandoned, and the banner. Owner words and decisions wait (``_waits``); every other write
    stays uncommitted and goes into the next commit."""

    @functools.wraps(fn)
    def run(self, *args, **kw):
        with self.store.milestone():
            return fn(self, *args, **kw)

    return run


def _waits(fn):
    """The operation records owner words or a decision, and its writes wait for a commit (CE-363, FRAMEWORK
    §5.5 rule 4): the session's next one, the turn's end, the 30-minute cap or the next `session start`
    takes them, whichever comes first (``store.Store.waiting``)."""

    @functools.wraps(fn)
    def run(self, *args, **kw):
        with self.store.waiting():
            return fn(self, *args, **kw)

    return run


def _close_readers_after(fn):
    """`session_close`, then the gate readers its writes made stale (CE-298): run after the milestone's batch has
    ended, so its commit is made and the engine lock is free while the readers run (a second session is not
    held out for a test run). The commit moves no file's content, so the readers' id is the one the close's
    writes left. Inside an enclosing batch (``ops.py::Op.call`` runs every write in one, so every CLI and MCP close
    is inside one) they are deferred to that batch's end (``Store.after_batch``), after its commit with the lock let
    go, and the batch's owner puts their text in its reply (``Store.after_text``); a direct call puts it there itself."""

    @functools.wraps(fn)
    def run(self, key, *args, **kw):
        out = fn(self, key, *args, **kw)
        readers = functools.partial(self._close_readers, key, kw["actor"])
        if self.store._held:
            self.store.after_batch.append(readers)
            return out
        line, nl, rest = out.partition("\n")
        return line + self.store.run_deferred([readers]) + nl + rest

    return run


def _hold_hint(kind: str) -> str:
    """How to give the task kind the optional held tier (CE-188)."""
    return f"to hold items, add \"{HOLD}\" to `pri` in `enums` under [kinds.{kind}], after SOMEDAY, as the kit's context.toml.template has it"


def _short(text: str, limit: int) -> str:
    """The first line of ``text``, cut at a word to fit ``limit`` characters."""
    line = text.strip().splitlines()[0].strip() if text.strip() else ""
    if len(line) <= limit:
        return line
    cut = line[: limit - 3].rsplit(" ", 1)[0].rstrip(" ,;:")
    return (cut or line[: limit - 3]) + "..."


def _brief_refusal(brief: str) -> Refusal:
    """The refusal for a brief over ``BRIEF_MAX``: how far over, and where the cap falls (CE-244)."""
    over = len(brief) - BRIEF_MAX
    return Refusal(f"the brief is {len(brief)} characters, {over} over the cap of {BRIEF_MAX}",
                   f"cut at least {over} characters: the cap ends it at \"...{brief[max(BRIEF_MAX - 30, 0):BRIEF_MAX]}\"; a brief is a constraint, not a summary")


def _one(items) -> str:
    return ", ".join(items) if items else "none"


def _link_note(e: L.Entry) -> str:
    """`; follows <key>` or `; continues <key>` for a ledger entry that links back (CE-84, CE-195)."""
    for name in L.LINKS:
        if e.field(name):
            return f"; {name} {e.field(name)}"
    return ""


def status_paths(z: str) -> list[str]:
    """Every path `git status --porcelain=v1 -z` names, from the top of the work tree, as it is
    on disk: -z neither quotes a path (non-ASCII, a quote, a backslash) nor writes `old -> new`.
    A rename or copy entry (`R`/`C` in either column) is followed by its source path, a field of
    its own, which is read and dropped: a rename is listed by its new path, as the by-hand step
    does (docs/runbooks/manual-mode/pause-open.md, CE-66)."""
    out: list[str] = []
    fields = iter(z.split("\0"))
    for entry in fields:
        if len(entry) < 4:
            continue  # the empty field after the last NUL
        out.append(entry[3:])
        if "R" in entry[:2] or "C" in entry[:2]:
            next(fields, None)  # the source path, never read as an entry of its own
    return list(dict.fromkeys(out))


def _same_words(a: okf.Document, b: okf.Document) -> bool:
    """Two append-only records carry the same words as typed (above `## Amendments`, logged
    corrections undone): the test of a replacement story, a new record with the same words (`record retire --by
    agent`)."""
    try:
        return okf.typed_sha(a.body) == okf.typed_sha(b.body)
    except ValueError:
        return False  # a broken `corrected:` line: G-D10 reports it


def _all_of(wrong: list[Refusal]) -> Refusal:
    """One refusal for every piece a check found missing or wrong, numbered; one alone as it is
    (CE-358), a remedy several share said once. The list stays on ``parts``."""
    if len(wrong) == 1:
        return wrong[0]
    remedies: dict[str, str] = {}
    for i, r in enumerate(wrong, 1):
        remedies[r.remedy] = f"{remedies.get(r.remedy, '')}({i}) "
    out = Refusal(f"{len(wrong)} things are missing or wrong: " + "; ".join(f"({i}) {r.message}" for i, r in enumerate(wrong, 1)),
                  "; ".join(f"{at}{remedy}" for remedy, at in remedies.items()))
    out.parts = wrong
    return out


def _gather(wrong: list[Refusal], fn: Callable[..., Any], *args: Any, default: Any = None) -> Any:
    """``fn(*args)``, or ``default`` with what it refused added to ``wrong`` (CE-358)."""
    try:
        return fn(*args)
    except Refusal as r:
        wrong.extend(getattr(r, "parts", None) or [r])
        return default


class CloseGate(NamedTuple):
    """What ``Engine._close_gate`` decided about a close's gate tier (CE-309)."""

    tier: str
    guards: str  # the receipt as written: with the engine's last whole-green phrase
    owed_line: str  # the engine-written `whole gate owed` Still owed line, or ''
    count: int
    warn: str
    green_id: str
    ci_stop: str = ""  # the close a green CI verdict covers ([gate.ci], CE-339): the count stops there
    here: str = ""  # the `require` scope's id at this close


class Engine:
    def __init__(self, root: Path | str, config: Config | None = None, today: Callable[[], dt.date] | None = None, now: Callable[[], dt.datetime] | None = None):
        self.store = Store(root, config)
        self.root = self.store.root
        self.w = self.store.config.working
        self.actor_warning = ""  # what the last `session_start` found wrong with the actor's model id (CE-317)
        self.publish_warning = ""  # what the last `session_start` could not write of the question index (xrepo.py, CE-28)
        self.today = today or dt.date.today
        self.now = now or (lambda: dt.datetime.now(dt.timezone.utc))  # an aware instant: what `stale_after` is compared with (G-D4, §9.3)

    # -- configuration -----------------------------------------------------------------

    def _role(self, role: str) -> str:
        name = getattr(self.w, role)
        if not name:
            raise Refusal(f"no kind is configured as the {role}", f"set `{role} = \"<kind>\"` in [working] of context.toml")
        return name

    def _path(self, setting: str) -> Path:
        rel = getattr(self.w, setting)
        if not rel:
            raise Refusal(f"[working] has no `{setting}` path", f"set `{setting} = \"<repo-relative path>\"` in [working] of context.toml")
        return self.root / rel

    def _board(self) -> tuple[str, ...]:
        if not self.w.board:
            raise Refusal("[working] names no board kinds", 'set `board = ["task", "question"]` in [working] of context.toml')
        return self.w.board

    def _check(self, session: str, actor: str, *, closed_ok: bool = False) -> None:
        """The caller's key and actor are well formed (``Store._check_caller``), and the key is not a
        closed session's (CE-310): a write under another session's closed key would attribute records
        to a session that is over. The refusal names the open sessions this actor holds, so the caller
        finds its own. Reads do not come here; `session_start` checks only the actor. ``closed_ok`` is for
        a close or pause, which has its own refusal for a session no longer open, and for `banner_set`."""
        self.store._check_caller(session, actor)
        if closed_ok or not self.w.ledger or not self._path("ledger").exists():
            return
        led = self.read_ledger()
        entry = led.get(session)
        if entry is None or entry.kind != "close":
            return
        opens = [e for e in led.entries if e.kind == "open"]
        mine = [e.key for e in opens if (e.field("opened") or "").split(" by ", 1)[-1].strip() == actor]
        others = [e.key for e in opens if e.key not in mine]
        hint = (f"your own open session is {', '.join(mine)}: set CE_SESSION to it" if mine
                else f"none of yours is open: run `session start --follows {session}` to follow up this one, or `session start` for new work"
                + (f" (open, but another actor's: {', '.join(others)})" if others else ""))
        raise Refusal(f"session {session} is closed (`kind: close`), and a write under its key would be attributed to a session that is over", hint)

    # -- reading working state ---------------------------------------------------------

    def read_ledger(self) -> L.Ledger:
        path = self._path("ledger")
        return L.parse_ledger(path.read_bytes().decode("utf-8")) if path.exists() else L.parse_ledger(L.EMPTY_LEDGER)

    def banner(self) -> L.Banner | None:
        path = self._path("handoff")
        return L.find_banner(path.read_bytes().decode("utf-8")) if path.exists() else None

    def board_heads(self, kinds: tuple[str, ...] | None = None) -> list[Record]:
        return [r for k in (kinds or self._board()) for r in self.store.heads(k)]

    def _open_board(self) -> list[Record]:
        return [r for r in self.board_heads() if r.doc.get("state") == "open"]

    def _decisions_cited(self, rec: Record) -> list[str]:
        """The decision ids an item's title, brief and body above `## Log` name outside fences and
        inline code, each once, in order: what "cites" means to `_citers_note` and `task show` (CE-245)."""
        if not self.w.decision:
            return []
        prefix = self.store.config.kind(self.w.decision).prefix + "-"
        lines = [str(rec.doc.get("title") or ""), str(rec.doc.get("brief") or "")]
        for _, line in G.prose(rec.doc.body.replace("\r\n", "\n")):
            if G.LOG_HEAD_RE.match(line):
                break
            lines.append(line)
        series = G.id_series(self)
        return list(dict.fromkeys(i for line in lines for i in series.findall(G.SPAN_RE.sub(" ", line)) if i.startswith(prefix)))

    def _citers_note(self, rid: str) -> str:
        """The tail of a reply that changed decision ``rid``: the open board items citing it, or "".
        It never raises, since the write is done: an item that cannot be read is passed over (CE-245)."""
        citers: list[str] = []
        with self.store.skipping_unreadable():
            for head in self._open_board():
                try:
                    if rid in self._decisions_cited(Record(head.id, head.kind, head.path, self.store.read(head.path))):
                        citers.append(head.id)
                except (Refusal, OSError):
                    continue
        if not citers:
            return ""
        citers.sort(key=G.key_order_id)
        more = f", +{len(citers) - 8} more" if len(citers) > 8 else ""
        return f"; open items that cite {rid}: {', '.join(citers[:8])}{more}: re-read them"

    def _superseded_cites(self, rec: Record) -> list[str]:
        """``DEC-a (by DEC-b)`` for each superseded decision the item cites without also citing
        its replacement (CE-245)."""
        cited = self._decisions_cited(rec)
        out: list[str] = []
        for rid in cited:
            try:
                new = D.superseded_ids(self.store.get(rid).doc.get("superseded_by"))
            except (Refusal, OSError):
                continue
            if new and not set(new) & set(cited):
                out.append(f"{rid} (by {', '.join(new)})")
        return out

    def _age(self, led: L.Ledger, key: str | None) -> int:
        """Sessions closed or paused after the session ``key``."""
        return len(led.after(key)) if key else 10**6

    def overdue(self, q: Record, led: L.Ledger) -> bool:
        """FRAMEWORK §5.3: not raised in the last N sessions or D days, whichever comes first."""
        last = q.doc.get("last_asked")
        if not last:
            return True
        if self._age(led, str(last)) >= self.w.ask_overdue_sessions:
            return True
        return (self.today() - dt.date.fromisoformat(str(last)[:10])).days >= self.w.ask_overdue_days

    def _questions(self) -> list[Record]:
        if not self.w.question:
            return []
        return [r for r in self.store.heads(self.w.question) if r.doc.get("state") == "open"]

    def _pending_asks(self, led: L.Ledger) -> tuple[list[str], list[str]]:
        """(questions at NOW or NEXT, overdue questions): the ones a session must raise."""
        qs = self._questions()
        return [q.id for q in qs if q.doc.get("pri") in ("NOW", "NEXT")], [q.id for q in qs if self.overdue(q, led)]

    # -- sessions (FRAMEWORK §5.5, §6.3, §6.4) ------------------------------------------

    def session_start(self, *, actor: str, follows: str = "", continues: str = "", tool_use: str | None = None) -> str:
        """Mint ``max(newest ledger key, banner key) + 1 letter`` under the lock and reserve it
        with a ``kind: open`` stub (AC-10), recording HEAD as its ``start head``: the session
        reconciles foreign commits up to it (CE-65). ``follows`` (CE-84, DEC-45) names the closed
        session this one follows up (work found wanting after its close): the stub carries
        `follows: <key>`, the close or pause carries it on, and orient shows what that session
        left. ``continues`` (CE-195, DEC-163) names the closed session of the same conversation
        that this one continues (the owner replied after its eager close): the stub carries
        `continues: <key>` the same way, and orient shows the thread. The closed session is never
        reopened or written to; a key that is not a `kind: close` entry, or both links at once,
        is refused before anything is written."""
        if not actor or not ACTOR_RE.match(actor):
            self._check("2000-01-01a", actor)  # raises the actor refusal
        follows, continues = follows.strip(), continues.strip()
        if follows and continues:
            raise Refusal(f"both --follows {follows} and --continues {continues}", "a session links back to one closed session: --continues for the next turn of the same conversation, --follows for work found wanting after a close")
        path = self._path("ledger")
        with self.store.lock():
            self.store.flush_waiting()  # first, so the start head holds what a dead session left waiting (CE-363)
            led = self.read_ledger()
            if follows or continues:
                self._followable(led, follows or continues, "continue" if continues else "follow")
            b = self.banner()
            key = L.next_key(L.newest([*led.keys(), b.key if b else None]), self.today())
            led.entries.insert(0, L.Entry(key, "open", L.render_open(key, _now(), actor, L.head_sha(self.root), follows or None, continues or None)))
            path.parent.mkdir(parents=True, exist_ok=True)
            self.store.write_text(path, led.render())
            self.store.log("session.start", key, path, key, actor, ["kind"])
        self.note_claude_session(key, tool_use)
        self.actor_warning = (f"warning: the actor `{actor}` names no model id, so this session's commits carry the co-author `Claude <noreply@anthropic.com>`; "
                              "set CE_ACTOR to `<harness>/<model id>` (e.g. `claude-code/claude-opus-5-5`) for this session's writes") if actor_lacks_model_id(actor) else ""  # CE-317: a warning, never a refusal
        self.publish_warning = xrepo.publish(self, key)  # CE-28: best effort, outside the lock and the repo
        return key

    def note_claude_session(self, key: str, tool_use: str | None = None) -> None:
        """Remember this call's Claude session under engine session ``key``, in the lockfile's untracked
        directory, so a close counts the transcripts from before a `/clear` (CE-392). Best effort."""
        try:
            if not self.w.session_stats or not SESSION_RE.match(key):
                return
            if tool_use is None:  # the CLI: the id is the variable's, whether or not its file is written yet
                sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
            else:
                found, _ = U.find(self.root, tool_use)
                sid = found.stem if found else ""
            if sid:
                U.remember(self.store.private_dir(), key, sid)
        except Exception:
            pass

    def owner_messages(self, key: str, tool_use: str | None = None, closing: bool = False) -> tuple[MSG.Seen, dict[str, MSG.Mark]]:
        """The owner's messages in session ``key``'s transcripts since the last close, and what is known of each
        (CE-397). Never raises: what is not read is in ``why`` or ``short``. ``closing``: this call's own
        transcript must be among those read, or it is said to be missing."""
        if not self.w.session_stats:
            return MSG.Seen([], {}, "off"), {}
        private = self.store.private_dir()
        if private is None:
            return MSG.Seen([], {}, "no private directory"), {}
        seen = MSG.look(self.root, private, self.root / self.store.config.oplog, key)
        try:
            known = MSG.marks(private)
            if closing and not seen.why:
                current, why = U.find(self.root, tool_use)
                if current is None or current.stem not in seen.read:
                    seen = seen._replace(short=", ".join(x for x in (seen.short, why or "no-transcript") if x))
        except Exception:
            return MSG.Seen([], {}, "unreadable"), {}
        return seen, known

    def _settle_messages(self, seen: MSG.Seen, known: dict[str, MSG.Mark], settled: list[str]) -> str:
        """Write what a close settled, once its entry is written, and say how many messages it covered."""
        try:
            if private := self.store.private_dir() if not seen.why else None:
                MSG.write(private, MSG.closed(seen, known, settled))
            return MSG.counted(seen, known)
        except Exception:
            return "WARNING: the owner's messages this close settled could not be saved, so the next one lists them again"

    def _measured(self, key: str, stub: L.Entry, tool_use: str | None) -> dict:
        """The part of a close's data read before its first write (CE-392): the engine, the window's two
        commits and its counts, from the stub's `opened:` time to now."""
        end = dt.datetime.now().astimezone()
        try:
            start = dt.datetime.fromisoformat((stub.field("opened") or "").split(" by ")[0]).timestamp()
        except ValueError:
            start = None
        stats, claude = ({"unmeasured": "off"}, None)
        if self.w.session_stats:
            private = (self.root / self.store.config.lockfile).parent
            stats, claude = U.session(self.root, None if private == self.root else private, key, start, end.timestamp(), tool_use)
        return {"v": L.KNOWN, "engine": __version__, "engine_commit": U.engine_commit(), "claude": claude,
                "start": stub.field(L.START_HEAD), "end": L.head_sha(self.root), "stats": stats}

    def _close_record(self, key: str, measured: dict, gc: CloseGate | None, receipts: dict[str, str]) -> dict:
        """The `close` object of a `session.close` or `session.pause` line: ``measured`` plus what the
        engine knows of the tasks touched, the gate, CI and the banner (CE-392). Full commit hashes."""
        ci = []
        head, _, note = (receipts.get("ci") or "").partition(":")
        word = re.split(r"[,\s]+", note.strip())[0].lower()
        for t in [x for x in re.split(r"[,\s]+", head.strip()) if x]:
            full = (L._git(self.root, "rev-parse", "--verify", "--quiet", f"{t}^{{commit}}") or "").strip()
            ci.append({"sha": full or None, "verdict": word})
        order = ("v", "engine", "engine_commit", "claude", "start", "end", "tasks", "gate", "ci", "banner", "stats")
        data = {**measured, "tasks": self._tasks_touched(key), "gate": self._gate_record(gc), "ci": ci, "banner": receipts.get("banner")}
        return {k: data[k] for k in order}

    def _tasks_touched(self, key: str) -> dict[str, list[str]]:
        """The board items this session's op lines wrote: created, closed (and closed still), or else
        changed. Raising a question and mechanical stamps change nothing."""
        new, closers, changed = set(), set(), set()
        for _, op in G._ops(self):
            if not isinstance(op, dict) or op.get("session") != key or op.get("op") == "ask.raised":
                continue
            ids = [str(n) for n in (op.get("ids") if isinstance(op.get("ids"), list) else [op.get("id")])]
            if op.get("op") in ("new", "import"):
                new.update(ids)
            if op.get("op") in ("close", "ask.answer", "ask.decide"):
                closers.update(ids)
            elif not op.get("mechanical"):
                changed.update(ids)
        out: dict[str, list[str]] = {"new": [], "closed": [], "changed": []}
        for rid in sorted(new | closers | changed, key=lambda i: (i.rsplit("-", 1)[0], len(i), i)):
            try:
                rec = self.store.get(rid)
            except Refusal:
                continue
            if rec.kind.name not in self.w.board:
                continue
            done = rec.doc.get("state") == "closed" and (rid in closers or rid in new)
            if rid in new:
                out["new"].append(rid)
            if done:
                out["closed"].append(rid)
            elif rid not in new:
                out["changed"].append(rid)
        return out

    def _rows_here(self, key: str, tasks: str | None) -> str:
        """The entry's `rows:` when the close gives none (CE-392): each board item this session's op lines
        wrote and each on its `tasks:` line, with how it stands now. `(closed)` only for an item this
        session closed or the owner asked for: a later housekeeping reads it as evidence (G-W9)."""
        touched = self._tasks_touched(key)
        said = {rid: "closed" for rid in touched["closed"]}
        said.update({rid: "new" for rid in touched["new"] if rid not in said})
        said.update({rid: state for rid, state in self._task_states([i for i in dict.fromkeys(ID_RE.findall(tasks or "")) if i not in said])})
        said.update({rid: "changed" if state == "closed" else state for rid, state in self._task_states([i for i in touched["changed"] if i not in said])})
        return "; ".join(f"{rid} ({how})" for rid, how in said.items()) or "none"

    def _guards_here(self, key: str) -> str:
        """The `guards:` receipt when the close gives none (CE-392): the tier the run ledger bears out now
        (``gate.py::tier_here``) and the covering run's own result line, or `not run` when no commit of this
        session and no uncommitted file is in the scope. Refused where only the closer can say: `red`,
        uncovered code, a run whose log is gone, and a repo with no tier. ``_close_gate`` checks it like any other."""
        gate, none = self.store.config.gate, "the close has no `guards` receipt"
        if not self.w.gate_receipt or not gate.require:
            raise Refusal(none, "guards: the gate and lint results, verbatim (written by the engine only where [gate] require is set)")
        rows, scope = GATE.read_rows(self.root / gate.ledger), gate.scopes[gate.require]
        here = GATE.scope_id(self.root, scope, GATE.listing(self.root, gate))
        tier = GATE.tier_here(rows, gate, scope.name, here)
        if tier == "red":
            raise Refusal(f"{none}, and the newest gate run on this code FAILED", "fix it and run the gate again, or say what fails: `--guards \"red: <the failing tests>\"`, with its Still owed line and `whole gate` baton")
        if tier == "none":
            if L.head_sha(self.root) and not self._session_scope_files(key, scope) and not GATE._dirty_in(self.root, scope):
                return f"not run: no commit of this session is in the `{scope.name}` scope"
            raise Refusal(f"{none}, and no gate run covers the `{scope.name}` scope on {here}",
                          "run `context-engine gate run --tests <its tests>` or `context-engine gate run`, or say why not: `--guards \"partial: not run on the current code, <why>\"` with its Still owed line and `whole gate` baton, or `--guards \"not run: <why>\"` when the changes are not this session's")
        runs = ([(p.name + " ", GATE.part_covering(rows, p, scope.name, here)) for p in gate.parts] if gate.parts
                else [("", (GATE.covering if tier == "whole" else GATE.tests_covering)(rows, gate, scope.name, here))])
        try:
            said = f"{tier}: " + ", ".join(name + GATE._last_line(self.root / row["log"]) for name, row in runs)
        except (OSError, KeyError, TypeError):
            said = ""
        if not said or self._gate_receipt_problem(said):
            raise Refusal(f"{none}, and the log of the run that covers this code is gone or ends in no gate result", f'pass the run\'s result line: `--guards "{tier}: <its pass count>"`')
        return said

    def _ci_here(self) -> tuple[str, str, str]:
        """What CI says of the push orient lists as owed, asked once when the close gives no `ci` receipt and
        ``[gate.ci]`` is declared (CE-392): ``(receipt, Still owed line, reply)``. Only a finished run is
        recorded; anything else, an unreachable CI included, leaves the verdict owed. A red run is recorded
        and owed as work, since nobody has read it."""
        ci, owed = self.store.config.gate.ci, self._ci_owed()
        if not ci or owed is None:
            return "", "", ""
        full = owed[2]
        sha, v = full[:12], CIR.verdict_within(self.root, ci, full)
        if v.state == CIR.GREEN:
            return f"{sha}: green, run {v.run_id}", "", f"; CI green on {sha} (run {v.run_id}): recorded"
        if v.state == CIR.RED:
            how = "" if v.detail in ("", "failure", "None") else f", {v.detail}"  # a cancelled or timed-out run is red too: say which
            line = f"CI is red on {sha} (run {v.run_id}{how}): {'run it again or ' if how else ''}fix it in a session started `--follows {self._pushed_close(full) or '<the session that pushed it>'}`"
            return f"{sha}: red, run {v.run_id}{how}", line, f"; WARNING: {line}, and say so in the owner digest"
        return "", "", f"; the CI verdict on {sha} stays owed ({v.state}{': ' + v.detail if v.detail else ''})"

    def _closes_data(self) -> dict[str, dict]:
        """Every close's `close` object, by session key (``ledger.py::close_data``)."""
        path = self.root / self.store.config.oplog
        return L.close_data(G._text(path)) if path.is_file() else {}

    def _gate_record(self, gc: CloseGate | None) -> dict | None:
        """The close's gate as data, or None where no tier is checked. ``passed`` comes from the log of the
        one run covering the code now, and is null when no single run does or its log is gone."""
        if gc is None:
            return None
        gate, passed = self.store.config.gate, None
        if gc.tier in ("whole", "targeted") and not gate.parts:
            rows = GATE.read_rows(self.root / gate.ledger)
            row = (GATE.covering if gc.tier == "whole" else GATE.tests_covering)(rows, gate, gate.require, gc.here)
            try:
                said = re.search(r"(\d+) passed", GATE._last_line(self.root / row["log"])) if row else None
                passed = int(said[1]) if said else None
            except (OSError, KeyError, TypeError):
                passed = None
        return {"tier": gc.tier, "passed": passed, "id": gc.here, "last_green": None if gc.green_id == "unknown" else gc.green_id}

    def _followable(self, led: L.Ledger, key: str, verb: str = "follow") -> None:
        """Refuse a ``--follows`` or ``--continues`` key that names no closed session (CE-84,
        CE-195): a follow-up continues work that was closed, so an open, paused or abandoned
        session has its own way back (DEC-105)."""
        entry = led.get(key)
        if entry is None:
            raise Refusal(f"the ledger has no session {key} to {verb}", f"pass the key of a closed session, as its `## <key> · kind: close` heading in {self.w.ledger} shows it")
        if entry.kind != "close":
            how = {
                "open": "it is still open: work in it if it is yours, or wait for its close",
                "pause": "resume its pause record instead (`pause resume <id>`, orient lists it)",
                "abandoned": "its unfinished work is in the baton it was abandoned with: do that baton",
            }.get(entry.kind, f"{verb} a closed session only")
            raise Refusal(f"session {key} is `kind: {entry.kind}`, not closed, so there is nothing to {'follow up' if verb == 'follow' else verb}", how)

    def actor_spellings(self, actor: str) -> list[tuple[str, int]]:
        """The other spellings of ``actor`` the op log already signs with (``same_agent``), each
        with its line count, most used first (CE-122). `session start` warns with them.

        Not checked: two spellings of one agent that share no model prefix (`opus` and
        `claude-4-opus`); an agent that differs only in a suffix the other lacks is read as one."""
        log = self.root / self.store.config.oplog
        if actor_model(actor) is None or not log.is_file():
            return []
        counts: dict[str, int] = {}
        for ln in log.read_bytes().decode("utf-8", errors="replace").splitlines():
            try:
                o = json.loads(ln)
            except ValueError:
                continue
            a = o.get("actor") if isinstance(o, dict) else None
            if isinstance(a, str) and a != actor and committed_actor(a) != committed_actor(actor):  # history in the old form is not drift (DEC-324)
                counts[a] = counts.get(a, 0) + 1
        return sorted(((a, n) for a, n in counts.items() if same_agent(a, actor)), key=lambda x: (-x[1], x[0]))

    @staticmethod
    def _open_entry(led: L.Ledger, key: str) -> L.Entry:
        """The session's own `kind: open` stub, or the refusal that says why there is none."""
        entry = led.get(key)
        if entry is None:
            raise Refusal(f"the ledger has no entry for {key}", "run `session start` at the start of a session and use the key it gives")
        if entry.kind != "open":
            raise Refusal(f"session {key} is already `kind: {entry.kind}`", "a session closes or pauses once; start a new session for new work")
        return entry

    def _finalise(self, key: str, actor: str, render: Callable[[L.Entry], str], op: str, check: Callable[[L.Ledger, L.Entry], None] | None = None, data: Callable[[], dict] | None = None) -> None:
        path = self._path("ledger")
        with self.store.lock():
            led = self.read_ledger()
            entry = self._open_entry(led, key)
            if check:
                check(led, entry)
            extra = {"close": data()} if data else None
            entry.text = render(entry)
            entry.kind = op.split(".")[1]
            self._refuse_prose(path, led.render(), f"this {op.replace('.', ' ')}")  # CE-63: a digest line lint would fail
            self.store.write_text(path, led.render())
            self.store.log(op, key, path, key, actor, ["kind"], extra=extra)

    def _gate_receipt_problem(self, guards: str) -> str | None:  # noqa: C901
        """What is wrong with a close's ``guards:`` receipt under ``[working] gate_receipt`` (CE-123):
        a receipt that does not match carries no gate pass count and says nothing of the gate not
        being run, so the gate's baseline cannot be read from it (gate.md § Test baselines). On by
        default, with the kit's pattern (config.py::GATE_RECEIPT, CE-192, DEC-162), where `not
        run` counts only when it opens the receipt or is said of the gate in the same clause, so
        "lint not run" is no gate result (CE-165, DEC-288); ``''`` is off.

        Tier-aware (CE-309), so `session close` and lint G-W6 at rest agree: after a `whole:` or `targeted:`
        tier the pattern is applied to the text after it; a `red:` or `partial:` receipt carries no pass
        count, so it needs only its first clause (the failing tests, or why the gate was not run); `not run`
        and a receipt with no tier are read as before.

        Not checked here: whether the tier or the `not run` is true (`_close_gate` checks that against the
        run ledger, at the close only), or is the gate's and not some other suite's (INV-86)."""
        pattern = self.w.gate_receipt
        t = L.tier(guards)
        if t in ("red", "partial"):
            return None if L.first_clause(guards) else f"the `{t}:` receipt names nothing after its tier"
        if t in ("whole", "targeted"):
            guards = L.tier_rest(guards)
        if not pattern or re.search(pattern, guards):
            return None
        return f"the `guards` receipt has no gate result: it does not match [working] gate_receipt ({pattern!r})"

    def _session_scope_files(self, key: str, scope: GATE.Scope) -> list[tuple[str, str]]:
        """``(sha, path)`` for each file of ``scope`` that a commit with `Session: <key>` in its trailer touched
        (CE-309), newest commit first; [] with no git history.

        Not checked: commits on another branch, or whose trailer is not in the last paragraph."""
        out = L._git(self.root, "log", "-F", f"--grep=Session: {key}", "--name-only", "-z",
                     f"--format=%x00%h%x00{SESSION_TRAILERS}", "HEAD")
        hits: list[tuple[str, str]] = []
        sha, mine = "", False
        fields = iter(out.removesuffix("\0").split("\0") if out else [])
        for f in fields:
            if not f:  # opens a commit: its hash and trailers, then its paths, which are never empty
                sha, mine = next(fields), key in [x.strip() for x in next(fields).split(",")]
            elif mine and scope.matches(f.removeprefix("\n")):
                hits.append((sha, f.removeprefix("\n")))
        return hits

    def _close_gate(self, key: str, guards: str, owed: list[str], ci: str = "") -> CloseGate | None:
        """A close's gate tier, checked against the run ledger before any write (CE-309, DEC-435, DEC-443).
        None (as before) unless `[working] gate_receipt` and `[gate] require` are both set.

        The `guards` receipt must open with a tier (`whole:`, `targeted:`, `red:`, `partial:`, `not run`) that the
        run ledger bears out on the `require` scope's id now (`gate.py::tier_here`; `partial` is the ledger saying
        none); `not run` is refused when a commit with this session's trailer touched that scope; `red` and
        `partial` need a Still owed line holding the receipt's first clause and an open `whole gate` baton of this
        session. The engine writes the last whole-green id at the end of the receipt (the receipt may not).
        The count of code closes (`ledger.py::code_closes`) never refuses a close: at or past `[working]
        whole_gate_every` a close that is not `whole` gets an engine-written `whole gate owed` Still owed line
        (no baton: DEC-443 nags, the owner turned down forcing).

        With `[gate.ci]` a green CI verdict (a `ci:` receipt of an earlier close, or this close's own ``ci``,
        already checked against CI) stops the count at the close that pushed it (``_ci_green_stop``, CE-339).

        Not checked: the `require` scope only, never its readers; whether a targeted run's tests were the right
        ones; the count reads the ledger outside the lock, so a close landing between this and `_finalise`
        is not counted in this one; and uncommitted scope files, which are only warned of."""
        gate = self.store.config.gate
        if not self.w.gate_receipt or not gate.require:
            return None
        t = L.tier(guards)
        if t is None:
            raise Refusal("the `guards` receipt opens with no gate tier (CE-309)",
                          f"open it with `whole:`, `targeted:`, `red:`, `partial:` or `not run`; `context-engine gate status --require {gate.require}` says which run covers the code")
        if L.GREEN_PHRASE in guards:
            raise Refusal(f"the `guards` receipt carries `{L.GREEN_PHRASE}`, which the engine writes", "drop it")
        rows = GATE.read_rows(self.root / gate.ledger)
        scope = gate.scopes[gate.require]
        here = GATE.scope_id(self.root, scope, GATE.listing(self.root, gate))
        warn = ""
        if t == "not run":
            if hit := self._session_scope_files(key, scope):
                raise Refusal(f"the close says `not run`, but {hit[0][1]} (commit {hit[0][0]}) of this session is in the `{scope.name}` scope",
                              "run `context-engine gate run --tests <its tests>` and close `targeted: ...`, or close `partial: not run, <why>` with its Still owed line and `whole gate` baton")
            if dirty := GATE._dirty_in(self.root, scope):
                warn = f"{scope.name} has uncommitted changes ({', '.join(dirty[:3])}{' ...' if len(dirty) > 3 else ''}) that the close says nothing of: say so in the owner digest if they are this session's"
        else:
            true = GATE.tier_here(rows, gate, scope.name, here)
            if (t if t != "partial" else "none") != true:
                fix = {"whole": "open it `whole:`",
                       "targeted": "open it `targeted:` (a --tests run covers it; the whole gate has not)",
                       "red": "open it `red: <the failing tests>`, with its Still owed line and `whole gate` baton, or fix and re-run",
                       "none": f"run `context-engine gate run --tests <tests>` or `context-engine gate run`, or close `partial: not run on the current code, <why>`"}[true]
                raise Refusal(f"the receipt says `{t}`, but the run ledger says `{true}` on {here}", fix)
            if t in ("red", "partial"):
                clause = L.first_clause(guards)
                short: list[Refusal] = []
                if not any(clause in " ".join(o.split()) for o in owed):
                    short.append(Refusal(f"a `{t}` close has no Still owed line holding its first clause",
                                         f'add `--owed "{clause}"` and `context-engine baton add "{WHOLE_GATE}: {clause}" --why "<why>"`'))
                if self.w.baton and not any(r.kind.name == self.w.baton and r.doc.get("session") == key and str(r.doc.get("title", "")).startswith(WHOLE_GATE) for r in self._carried()):
                    short.append(Refusal(f"a `{t}` close has no open `{WHOLE_GATE}` baton of this session",
                                         f'`context-engine baton add "{WHOLE_GATE}: {clause}" --why "<why>"` before the close'))
                if short:
                    raise _all_of(short)
        green = GATE.last_whole_green(rows, gate, scope.name)
        phrase = L.green_phrase(green["id"], green["head"], green["started"]) if green else (L.carried_green(self.read_ledger()) or L.green_phrase("unknown"))
        green_id = here if t == "whole" else L.GREEN_RE.search(phrase)["id"]  # the one the receipt says, carried or not
        led = self.read_ledger()
        ci_stop = (self._ci_green_stop(led, ci) or "") if gate.ci else ""
        n, stop, whole = L.code_closes(led, ci_stop=ci_stop or None)
        count = 0 if t == "whole" else n + (t in L.CODE_TIERS)
        every = self.w.whole_gate_every
        nag = every > 0 and count >= every and t != "whole"
        line = ""
        if nag:
            since = f"the last whole-green close was {stop}" if whole else f"the newest close with no tier was {stop}" if stop else "no whole-green close is on record"
            since = f"the last close a green CI run covers was {stop}" if ci_stop and stop == ci_stop else since
            how = ("push the commit to its CI branch (CI is the whole gate here) and record the verdict with `--ci`" if gate.ci
                   else "run `context-engine gate run --detach`, then close `whole`")
            line = f"{WHOLE_GATE_OWED}: {count} code closes since the last whole-green close ({since}), at or past [working] whole_gate_every = {every}: {how}"
        return CloseGate(t, guards.rstrip(" ;.") + phrase, line, count, warn, green_id, ci_stop, here)

    def _close_batons(self, gc: CloseGate, key: str, actor: str) -> str:
        """After a `whole` close's entry is written: every open baton titled `whole gate` (a red or partial
        close's debt) is done, with the whole-green id as evidence (CE-309). A close of any other tier does
        nothing here: the nag is a Still owed line, never a baton (DEC-443).

        Not checked: a baton of another session titled `whole gate` that was not a close's debt."""
        if (gc.tier != "whole" and not gc.ci_stop) or not self.w.baton:
            return ""
        whole = gc.tier == "whole"
        done = [r.id for r in self._carried() if r.kind.name == self.w.baton and str(r.doc.get("title", "")).startswith(WHOLE_GATE)
                and (whole or (str(r.doc.get("session") or "") and key_order(str(r.doc.get("session"))) <= key_order(gc.ci_stop)))]
        evidence = f"whole gate green at {gc.green_id} (close {key})" if whole else f"CI green, which covers the close {gc.ci_stop} (recorded by close {key})"
        for rid in done:
            self._end(rid, "baton", "done", {"done": key, "evidence": evidence}, session=key, actor=actor, op="baton.done")
        return f"; whole gate green: {_one(done)} done" if done else ""

    @_close_readers_after
    @_milestone
    def session_close(self, key: str, *, actor: str, summary: list[str], receipts: dict[str, str], rows: str = "", owed: list[str] | None = None,
                      banner: str = "", seen: str = "", housekeeping: bool = False, settled: list[str] | None = None, tool_use: str | None = None) -> str:
        """Write the session's ledger entry over its stub, refusing a malformed receipt (AC-11, G-W6, G-W8).

        The clean close in one call (CE-195, DEC-163): with ``housekeeping``, `hk run close` runs
        first and its count, when it wrote anything, is the entry's `housekeeping:` receipt; with ``banner`` (and the
        ``seen`` hash, as `banner set` takes it), the banner is replaced after the entry, and
        `close.banner` on the op line says `set`; without it the banner is left as it is, and
        it says `kept <its key>`, which G-W1 reads. Everything is one milestone, so one
        commit. Every refusal the entry or the banner would meet is met before the first write
        (the lock is held throughout), so a refused close writes nothing: the entry's prose is
        checked before housekeeping runs, with a stand-in `housekeeping:` receipt as wide as a
        real one (``HK_RECEIPT_STANDIN``). Only a real receipt wider than that (100 writes or more)
        can still be refused after housekeeping wrote; its writes are kept (they are committed;
        run the close again).

        Left out, ``rows`` (``_rows_here``), the `guards` receipt (``_guards_here``) and, with `[gate.ci]`,
        the `ci` one (``_ci_here``) are written by the engine (CE-392). A `read` receipt is ignored.

        Refused without a banner: one no close has written under CE-195 (``_banner_cut``, DEC-169), so a repo's first close under CE-195 cuts it; a banner already written this session
        (`banner set` before the close) gives `banner: set`.

        When the close leaves NOW below its cap while board items not at HOLD stay open (G-W5 red, whoever
        emptied NOW and whether `hk run close` did), the first line of the reply ends with a
        WARNING that gives G-W5's message and the `task promote <id> NOW` remedy, for the owner
        digest. It is a warning, never a refusal (DEC-162: a close once everything asked for is
        done is legitimate), and nothing of it is written to the entry.

        Commits of HEAD on no remote are warned of the same way (``_unpushed``, CE-366): never refused.

        A one-off grant made this session (CE-190, DEC-248: the stub's `granted:` line) is carried
        as a `granted:` receipt, and the close is refused unless the summary, joined and
        whitespace-collapsed, holds each grant's words (whitespace-collapsed) as its `## Grant`
        section quotes them; the remedy names the line to add. The engine writes no summary line.
        A question an agent decided this session (CE-218: the stub's `decided:` line) is carried as a
        `decided:` receipt the same way, and the close is refused unless some one summary line names
        the question and its decision; the remedy gives the line `ASK-n decided by the agent as DEC-n
        (overturn: ask answer ASK-n)`.

        A non-owner's acceptances this session (CE-237, DEC-391: the `accept` op lines of this session whose
        actor is not the owner's, `--built` ones included, an id counted once) are carried as an `accepted:`
        receipt, `<N> by <actors>; <F> flagged in the summary, <S> silent`. *Flagged* means a summary line names
        the call's id (a line holding the phrase below does not count); the engine cannot see the
        conversation, where the owner is told, so the receipt is no proof a call was raised in chat. When
        S > 0 the close is refused unless some summary line holds `<S> accepted silently`; the remedy gives
        `<S> accepted silently by the arbiter (<ids>)`. The phrase may share a line (the cap is 7).
        An owner's own decision swept in by a non-owner's `--owners`, an accept by the owner, and a call accepted
        `--covered-by <owner record>` (anything but `gap`) do not count (CE-284).

        The `asked` receipt, and the stub's `asked:` line, name the question ids they open with
        (`ledger.py::asked_ids`, CE-266): `ASK-5, ASK-6 raised in chat` names both; one that opens
        with any other word (`none raised: ASK-30 ...`) names none, so it satisfies no NOW/NEXT or
        overdue question.

        Where `[gate] require` is set, the `guards` receipt opens with its gate tier and the engine checks it
        against the run ledger before any write, appends the last whole-green id, and (past `[working]
        whole_gate_every` code closes with no `whole` one) writes the `whole gate owed` Still owed line, which
        never refuses the close (``_close_gate``; CE-309, DEC-435, DEC-443); a `whole` close marks every
        open `whole gate` baton done (``_close_batons``).

        Not checked: whether the banner kept still holds only true lines (judgement: a durable
        line that went false is the closer's to rewrite); the grants' quotes once the entry is
        written (the questions hold the hashed words).

        An id with no record, or ids run together, in the rows, a summary line or a Still owed line
        refuses the close, naming the field (CE-312, AC-255).

        Refused too while a message of the owner's since the last close is neither taken whole nor in ``settled``
        (CE-397, FRAMEWORK §6.3); the rows that settle them are written after the entry. A transcript that cannot
        be read refuses nothing: the reply says so.

        Every missing or wrong piece above is refused at once, numbered (CE-358, CE-376), the banner's
        among them. Not checked: the entry's prose (G-D1, G-D5, G-D8), which needs a finished entry,
        so it can cost a second try.

        Its one commit takes every lane of the session (CE-126): what a subagent working under
        this key left uncommitted, a dead one's included, goes in with the close."""
        self.store.commit_every_lane = True
        self._check(key, actor, closed_ok=True)
        self._open_entry(self.read_ledger(), key)  # a closed or missing stub is said alone
        wrong: list[Refusal] = []  # CE-358: every missing piece down to the banner is refused at once
        summary = [s.strip() for s in summary if s.strip()]
        given = rows.strip()
        rows = given or self._rows_here(key, self._open_entry(self.read_ledger(), key).field(L.TASKS))
        if not 1 <= len(summary) <= 7:
            wrong.append(Refusal(f"the summary has {len(summary)} lines", "give the owner digest in 1 to 7 lines (FRAMEWORK §5.6)"))
        guards = " ".join((receipts.get("guards") or "").split()) or _gather(wrong, self._guards_here, key, default="")
        bad = self._gate_receipt_problem(guards) if guards else ""
        if bad:
            wrong.append(Refusal(bad, f"put the gate's own result line in it (its pass count, e.g. `1112 passed`), or say the gate was not run and why; or, for a gate that prints no pass count, fit [working] gate_receipt in {CONFIG_NAME} to its result line ('' turns the check off; CE-123, CE-192)"))
        receipts = {**receipts, "guards": guards}
        if (receipts.get("pushed") or "").strip():  # CE-176, DEC-238: before any write
            receipts["pushed"] = _gather(wrong, self._pushed_receipt, receipts["pushed"], default=receipts["pushed"])
        ci_warn = ci_said = ""
        if (receipts.get("ci") or "").strip():  # CE-267: before any write
            form = "`--ci \"<sha>: green|red, <the run's id or URL>\"`; a run that has not reported yet goes in --owed, and the next session's orient asks for it"
            if ci := _gather(wrong, self._hash_receipt, "ci", receipts["ci"], form):
                receipts["ci"] = ci
                ci_warn = _gather(wrong, self._ci_receipt_check, ci, default="")  # CE-339: a green one is checked against CI
        elif not wrong:  # CE-392: a close that is refused anyway asks nothing of the network
            receipts["ci"], ci_red, ci_said = self._ci_here()
            owed = [*(owed or []), *([ci_red] if ci_red else [])]
        gc = None
        if guards and not bad:  # CE-309: the tier, before any write
            gc = _gather(wrong, self._close_gate, key, guards, [*(owed or [])], receipts.get("ci") or "")
        if gc:
            receipts["guards"] = gc.guards
            owed = [*(owed or []), *([gc.owed_line] if gc.owed_line else [])]

        def check(led: L.Ledger, stub: L.Entry) -> None:
            found: list[Refusal] = []
            stated = receipts.get("asked") or ""
            if not stated and stub.field("asked"):
                receipts["asked"] = stated = stub.field("asked")
            named = set(L.asked_ids(stated)) | set(L.asked_ids(stub.field("asked")))
            pending, overdue = self._pending_asks(led)
            missing = [q for q in pending if q not in named]
            if missing:
                found.append(Refusal(
                    f"the `asked` receipt does not name {_one(missing)}, which sit at NOW or NEXT",
                    "raise each in chat, one line each, then run `ask raised`; or demote the question to LATER. "
                    "A receipt given with `--asked` names the ids it opens with (`ASK-5, ASK-6 raised in chat`), and one opening with `none` names none",
                ))
            unraised = [q for q in overdue if q not in named and q not in missing]
            if unraised:
                found.append(Refusal(f"overdue owner questions {_one(unraised)} were not raised this session (G-W8)", "raise each in chat, then run `ask raised`, or `ask later` if the owner defers. "
                                                                     "A receipt given with `--asked` names the ids it opens with (`ASK-5, ASK-6 raised in chat`), and one opening with `none` names none"))
            if unsaid := self._unsaid_tasks(stub.field(L.TASKS), rows):
                found.append(Refusal(f"the rows do not say how {_one(unsaid)} ended, which the owner asked for (the stub's `{L.TASKS}:` line, CE-112)",
                                     f"name each in --rows with how it ended, e.g. `{unsaid[0]} (closed)` or `{unsaid[0]} (open: <why>)`"))
            if granted := [x for x in re.split(r"[,\s]+", stub.field("granted") or "") if x]:  # CE-190, DEC-248
                receipts["granted"] = ", ".join(granted)
                said = " ".join(" ".join(summary).split())
                lines = []
                for rid in granted:
                    words = self._grant_words(rid)
                    if words is None:
                        found.append(Refusal(f"{rid} is in the stub's `granted:` line, but its `## {GRANT}` section is missing or not in the form `ask answer --grant` writes (G-W4)",
                                             "restore it from git; owner words are never edited"))
                        continue
                    if " ".join(words.split()) not in said:
                        lines.append(f'`{rid} granted: "{" ".join(words.split())}"`')
                if lines:
                    found.append(Refusal(f"the summary does not quote the owner's words of {'a one-off grant' if len(lines) == 1 else f'{len(lines)} one-off grants'} made this session (DEC-162: the words go in the ledger summary)",
                                         f"add {'the line' if len(lines) == 1 else 'the lines'} {'; '.join(lines)} to the summary (`--summary`), or put the quoted words in a line of your own; the engine writes no summary line itself"))
            if decided := [x for x in re.split(r"[,\s]+", stub.field("decided") or "") if x]:  # CE-218: the owner's digest names every question an agent closed
                receipts["decided"] = ", ".join(decided)
                lines = []
                for rid in decided:
                    ad = self.store.get(rid).doc.get("agent_decided")
                    if not isinstance(ad, dict) or not ad.get("decision"):
                        found.append(Refusal(f"{rid} is in the stub's `decided:` line, but carries no `agent_decided:` naming its decision (G-W4)", "restore it from git; an agent decision is never edited out"))
                        continue
                    pair = {rid, str(ad["decision"])}
                    if not any(pair <= set(ID_RE.findall(" ".join(line.split()))) for line in summary):
                        lines.append(f"`{_decided_line(rid, str(ad['decision']))}`")
                if lines:
                    found.append(Refusal(f"the summary does not name {'a question' if len(lines) == 1 else f'{len(lines)} questions'} an agent decided this session with {'its decision' if len(lines) == 1 else 'their decisions'} (the owner can only overturn what the digest tells them)",
                                         f"add {'the line' if len(lines) == 1 else 'the lines'} {'; '.join(lines)} to the summary (`--summary`), or name the question and its decision in a line of your own; the engine writes no summary line itself"))
            if found:
                raise _all_of(found)

        def count_accepts() -> None:  # CE-237 (DEC-391): the digest counts what a reviewer accepted without raising it
            ids, actors = self._accepts_this_session(key)
            if not ids:
                return
            lines = [" ".join(line.split()) for line in summary]
            flagged = [i for i in ids if any(i in ID_RE.findall(line) for line in lines if SILENT_PHRASE not in line)]
            silent = [i for i in ids if i not in flagged]
            receipts["accepted"] = f"{len(ids)} by {', '.join(actors)}; {len(flagged)} flagged in the summary, {len(silent)} silent"
            if silent and not any(re.search(rf"(?<!\d){len(silent)} {SILENT_PHRASE}", line) for line in lines):
                raise Refusal(f"the summary does not count the {len(silent)} agent call{'s' if len(silent) > 1 else ''} accepted silently this session ({D.compact_ids(silent)}; DEC-391)",
                              f"add the line `{len(silent)} {SILENT_PHRASE} by the arbiter ({D.compact_ids(silent)})` to the summary (`--summary`), or name a call's id in a line of your own to flag it; the engine writes no summary line itself")

        def count_spoken() -> None:  # CE-278 (DEC-377, DEC-420): the digest quotes every owner-spoken amendment an agent recorded
            spoken = self._spoken_this_session(key)
            if not spoken:
                return
            receipts["spoken"] = f"{len(spoken)}: {', '.join(dict.fromkeys(i for i, _, _ in spoken))}"
            said = " ".join(" ".join(summary).split())
            lines = [f'`{rid} {okf.spoken_lead(who).rstrip()} "{words}"`' for rid, who, words in spoken if words not in said]
            if lines:
                raise Refusal(f"the summary does not quote the owner's words of {'an amendment' if len(lines) == 1 else f'{len(lines)} amendments'} recorded `--speaker` this session (CE-278: the owner can only catch a false claim of their words if the digest shows them)",
                              f"add {'the line' if len(lines) == 1 else 'the lines'} {'; '.join(lines)} to the summary (`--summary`), or put the quoted words in a line of your own; the engine writes no summary line itself")

        _gather(wrong, count_accepts)
        _gather(wrong, count_spoken)
        _gather(wrong, check, self.read_ledger(), self._open_entry(self.read_ledger(), key))  # before any write: housekeeping's, the entry's or the banner's
        banner = banner.strip()

        def check_banner() -> None:  # CE-376: the banner's refusals join the list above; what it says goes on the op line
            if banner:
                if not self.w.handoff:
                    raise Refusal("a banner was given, but [working] handoff names no orientation note", f"close without --banner, or set [working] handoff in {CONFIG_NAME}")
                if not seen.strip():
                    raise Refusal("a banner was given without the hash of the one it replaces", f"read it with `banner show` and pass its hash as --seen (`{L.NO_BANNER}` for the first banner)")
                self._banner_note(banner, seen, key)  # refuses a stale hash or a banner lint would fail, before any write
                receipts["banner"] = L.BANNER_SET
            elif self.w.handoff:
                b = self.banner()
                if b is None:
                    raise Refusal(f"{self.w.handoff} has no banner yet, and the first close writes it (G-W1)",
                                  f"pass the banner's durable lines: `session close ... --banner-file <banner.md> --seen {L.NO_BANNER}`")
                self._refuse_banner_cites(b.text, "the banner kept by this close", f"pass the banner without those lines: `session close ... --banner-file <banner.md> --seen {b.sha}`")  # G-W14 (CE-324): a close writes no entry lint then fails
                if b.key == key:  # written this session, by `banner set` before the close
                    receipts["banner"] = L.BANNER_SET
                elif not self._banner_cut([e for e in self.read_ledger().entries if e.kind == "close"], b.key, self._closes_data()):
                    raise Refusal(f"the banner ({b.key}) has not been written since orient generates the board, push and close lines (CE-195): no close says `banner: set`, so it may still hold lines that are no longer true",
                                  f"cut it to its durable lines and pass them: `session close ... --banner-file <banner.md> --seen <its hash, from banner show>`; or `banner set` first, then close")
                else:
                    receipts["banner"] = f"{L.BANNER_KEPT} {b.key}"

        _gather(wrong, self._log_ids_known, [("close's rows", rows),
                                             *((f"close's summary line {i}", s) for i, s in enumerate(summary, 1)),
                                             *((f"close's Still owed line {i}", s) for i, s in enumerate(owed or [], 1))], key)
        _gather(wrong, self._no_scratch, [("close's rows", rows), *((f"close's summary line {i}", s) for i, s in enumerate(summary, 1)),
                                          *((f"close's Still owed line {i}", s) for i, s in enumerate(owed or [], 1))])
        _gather(wrong, check_banner)
        self.note_claude_session(key, tool_use)  # a transcript met only now is then read by `msg list` too
        seen_msgs, known_msgs = self.owner_messages(key, tool_use, closing=True)
        wrong += MSG.unsettled(seen_msgs, known_msgs, settled or [])
        if wrong:
            raise _all_of(wrong)
        measured = self._measured(key, self._open_entry(self.read_ledger(), key), tool_use)  # CE-392: before the first write
        # rows the engine writes are read again here, after housekeeping: they agree with the op line's `tasks`
        render = lambda e: L.render_close(key, given or self._rows_here(key, e.field(L.TASKS)), receipts, summary, owed or [], e.field(L.START_HEAD), e.field(L.FOLLOWS), e.field(L.TASKS), e.field(L.CONTINUES), U.used(measured["stats"]))  # noqa: E731
        if housekeeping:  # CE-63 before housekeeping writes: the entry as it will be, with a stand-in receipt
            receipts["housekeeping"] = HK_RECEIPT_STANDIN
            led = self.read_ledger()
            stub = self._open_entry(led, key)
            stub.text, stub.kind = render(stub), "close"
            self._refuse_prose(self._path("ledger"), led.render(), "this session close")
        done = ""
        if housekeeping and L.head_sha(self.root) is None:  # `hk close --scan` reads git's history, which is not there
            receipts["housekeeping"] = "hk run close not run: no git history here (run `hk run close` once there is)"
        elif housekeeping:
            done = self.hk_run("close", session=key, actor=actor)
            receipts["housekeeping"] = done.splitlines()[-1].split("; no model", 1)[0]
            if receipts["housekeeping"] == HK_NOTHING:  # the op log already shows it (CE-363)
                del receipts["housekeeping"]
        self._finalise(key, actor, render, "session.close", check, lambda: self._close_record(key, measured, gc, receipts))
        messages = self._settle_messages(seen_msgs, known_msgs, settled or [])
        st = self.store  # titled after every refusal, so a refused close titles nothing; a title housekeeping's own close set is kept in the body
        st.commit_body = "\n\n".join(x for x in (st.commit_title, st.commit_body) if x and x.strip())
        st.commit_title = cut(f"Close {key}: {summary[0]}", C.TITLE_MAX)
        out = f"session {key} closed: ledger entry written ({len(summary)}-line summary)"
        if gc:
            out += self._close_batons(gc, key, actor)
            out += f"; WARNING: {WHOLE_GATE_OWED} ({gc.count} code closes, whole_gate_every {self.w.whole_gate_every}); say so in the owner digest" if gc.owed_line else ""
            out += f"; WARNING: {gc.warn}" if gc.warn else ""
        out += f"; WARNING: {ci_warn}" if ci_warn else ci_said
        if banner:
            out += "; " + self.banner_set(banner, seen, session=key, actor=actor, cites=False)  # G-W14 was checked before the writes; lint reports a cite housekeeping closed since
        elif receipts.get("banner"):
            out += f"; banner {receipts['banner']}"
        out += f"; {messages}"
        named = ID_RE.findall(self.read_ledger().get(key).field(L.TASKS) or "")
        still = [rid for rid, state in self._task_states(named) if state != "closed"]
        out += f"; the owner's named tasks still open: {_one(still)} (the rows say how each ended; the digest should too)" if still else ""
        if gone := self._unpushed():  # before the close's own commit, so that one is not counted (CE-366)
            out += f"; WARNING: {gone}"
        if left := self._now_refill():  # the board as the close leaves it, after housekeeping (CE-191, DEC-162)
            out += f"; WARNING: {left}; say so in the owner digest"
        if warn := xrepo.publish(self, key):  # CE-28, FRAMEWORK §5.6: a question raised this session stops reading overdue to other repos
            out += f"\n{warn}"
        return out + (f"\n{done}" if done else "")

    def _close_readers(self, key: str, actor: str) -> str:
        """After every write of a close: re-run the gate's readers where they are stale, so the close leaves no
        `gate run --readers` for the agent to remember (CE-298, AC-223; clean close step 7). The close's own
        writes (the ledger entry, the banner, housekeeping's) move the readers' id, which covers every file.

        Runs only where `[gate] require` is set with no `parts`, its scope names `readers`, and the run ledger
        says the scope's code is covered but `<scope>+readers` is not (``gate.py::_local_covered`` is
        `readers`): a close whose code is uncovered (a `partial`, `not run` or `targeted` close: its covered state is `all`) runs nothing, since the
        readers alone would not make it green. Same machinery as `gate run --readers`. A red result is a
        WARNING in the reply, and so is a refusal (a gate run already holding the lock); neither undoes the close.

        Not checked: the readers' own verdict beyond pass or fail; edits after the close (a `banner set` or
        a hand edit moves the id again: step 7 then reads `gate status --require <scope>+readers`)."""
        gate = self.store.config.gate
        if not gate.require or gate.parts or not gate.scopes[gate.require].readers:
            return ""
        try:
            if GATE._local_covered(GATE.read_rows(self.root / gate.ledger), gate, GATE.scope_ids(self.root, gate)) != "readers":
                return ""
            code, reply = GATE.run(self.root, gate, readers=True, session=key, actor=actor)
        except Exception as r:  # the close is committed: whatever the readers' run raises is a warning, never a failed close
            return f"; WARNING: the close could not run the gate readers ({r}): run `context-engine gate run --readers` before the push"
        first = reply.splitlines()[0] if reply else ""
        if code == 0:
            return f"; gate readers green on the close's writes ({first})"
        return f"; WARNING: gate readers RED after the close ({first}): the close stands; fix, then `context-engine gate run --readers`, and say so in the owner digest"

    def _pushed_receipt(self, value: str) -> str:
        """The `pushed` receipt, whitespace collapsed, or a refusal: `<hash>[, <hash>...]: <note>`,
        each hash 7 to 40 hex characters naming a commit here, and a note after the colon (CE-176,
        DEC-238). Hashes are read only before the first colon, so a word of hex letters in the
        note is never one.

        Not checked: that the note is true."""
        return self._hash_receipt("pushed", value, '`--pushed "<sha>: what was pushed, and whether the gate ran first"`')

    def _hash_receipt(self, name: str, value: str, form: str) -> str:
        """A `pushed` or `ci` receipt, whitespace collapsed, or a refusal: `<hash>[, <hash>...]: <note>`
        (``form`` is the remedy's spelling). `ci` adds one check: the note opens with `green` or `red`,
        then the run (CE-267).

        Not checked: that the note is true, or that the verdict is."""
        head, sep, note = value.partition(":")
        if not sep or not note.strip():
            raise Refusal(f"the `{name}` receipt has no note after its hashes", form)
        shas = [t for t in re.split(r"[,\s]+", head.strip()) if t]
        for t in shas or [head.strip()]:
            if not re.fullmatch(r"[0-9a-fA-F]{7,40}", t):
                raise Refusal(f"the `{name}` receipt's `{t}` is not a commit hash", "name the pushed commit, as orient's Upstream line gives it (a range like a..b is not read: name its tip)")
            if not (L._git(self.root, "rev-parse", "--verify", "--quiet", f"{t}^{{commit}}") or "").strip():
                raise Refusal(f"the `{name}` receipt names `{t}`, which is no commit here", "check the hash with `git reflog show @{upstream}`")
        if name == "ci":
            word = (re.split(r"[,\s]+", note.strip())[0]).lower()
            if word not in ("green", "red"):
                raise Refusal(f"the `ci` receipt's note opens with `{word}`, not `green` or `red`", form)
        return " ".join(value.split())

    def _ci_receipt_check(self, receipt: str) -> str:
        """With ``[gate.ci]``, a `ci` receipt that says `green` is checked against CI for each hash it names
        (CE-339): a verdict CI contradicts (`red`, `running`, `absent`) is refused before any write; one that
        could not be checked (`unknown`) is accepted and returned as a warning for the digest. A `red` receipt
        resets nothing and is not checked; nor is any receipt without `[gate.ci]`.

        Not checked: the receipt's run id or URL."""
        ci = self.store.config.gate.ci
        head, _, note = receipt.partition(":")
        if not ci or (re.split(r"[,\s]+", note.strip())[0]).lower() != "green":
            return ""
        warns = []
        for t in [x for x in re.split(r"[,\s]+", head.strip()) if x]:
            full = (L._git(self.root, "rev-parse", "--verify", "--quiet", f"{t}^{{commit}}") or "").strip()
            v = CIR.verdict(self.root, ci, full)
            if v.state == CIR.UNKNOWN:
                warns.append(f"the `ci` receipt says green on {t}, but CI could not be checked ({v.detail}): say so in the owner digest")
            elif v.state != CIR.GREEN:
                raise Refusal(f"the `ci` receipt says green, but CI says {v.state} on {full[:12]}" + (f" ({v.detail})" if v.detail else ""),
                              "record what CI says (`red`), or wait for the run to finish and check `context-engine gate status --require <scope>+push --rev <sha>`")
        return "; ".join(warns)

    def _ci_green_stop(self, led: L.Ledger, extra: str = "") -> str | None:
        """The close a green CI verdict covers (CE-339, DEC-464): the newest, by key, over the 3 newest `ci:`
        receipts (and ``extra``, the closing session's own) whose note opens `green`. Each hash resolves to the
        close that pushed it (``_pushed_close``); when that close's commit is an ancestor of (or is) the hash, the
        stop is that close, else the newest close before it (the push came mid-session: its later work is not
        covered). Unresolvable: none. Reads only the ledger and git, never the network.

        Not checked: that the verdict is true (the closing session's own was checked against CI,
        ``_ci_receipt_check``)."""
        receipts = [extra] if extra.strip() else []
        for e in sorted((e for e in led.entries if e.kind == "close" and e.receipt("ci")), key=lambda e: key_order(e.key), reverse=True)[:3]:
            receipts.append(e.receipt("ci"))
        best = None
        closes = sorted((e.key for e in led.entries if e.kind == "close"), key=key_order)
        for r in receipts:
            head, _, note = r.partition(":")
            if (re.split(r"[,\s]+", note.strip())[0]).lower() != "green":
                continue
            for t in [x for x in re.split(r"[,\s]+", head.strip()) if x]:
                full = (L._git(self.root, "rev-parse", "--verify", "--quiet", f"{t}^{{commit}}") or "").strip()
                k = self._pushed_close(full) if full else None
                if not k:
                    continue
                landed = (L._git(self.root, "log", "-1", "--format=%H", "-F", f"--grep=session.close {k}", full) or "").strip()
                stop = k if landed else next((c for c in reversed(closes) if key_order(c) < key_order(k)), None)
                if stop and (best is None or key_order(stop) > key_order(best)):
                    best = stop
        return best

    def _receipt_names(self, full: str, name: str) -> str | None:
        """The key of the newest close whose ``name`` receipt (`pushed` or `ci`) names a prefix of
        ``full`` before its colon (CE-176, DEC-237; CE-267), or None."""
        for e in self.read_ledger().entries:
            if e.kind != "close":
                continue
            head = (e.receipt(name) or "").partition(":")[0]
            if any(full.lower().startswith(t.lower()) for t in re.split(r"[,\s]+", head.strip()) if t):
                return e.key
        return None

    def _push_recorded_by(self, full: str) -> str | None:
        """The key of the newest close whose `pushed:` receipt names a prefix of ``full`` (CE-176)."""
        return self._receipt_names(full, "pushed")

    @staticmethod
    def _unsaid_tasks(tasks: str | None, rows: str) -> list[str]:
        """The named tasks (a `tasks:` line) that ``rows`` does not name (CE-112, DEC-127; at rest DEC-128)."""
        said = set(ID_RE.findall(rows))
        return [rid for rid in dict.fromkeys(ID_RE.findall(tasks or "")) if rid not in said]

    def _task_states(self, ids: list[str]) -> list[tuple[str, str]]:
        """(id, its board state, or `missing` when no record has the id) for each id."""
        out = []
        for rid in ids:
            try:
                out.append((rid, str(self.store.get(rid).doc.get("state") or "?")))
            except Refusal:
                out.append((rid, "missing"))
        return out

    def branch_lines(self, session: str | None, current_only: bool = False) -> list[str]:
        """What to say of the local branches (CE-400, DEC-518): the current one's task is closed or
        not one the session named, or the branch is behind the main branch with nothing of its own;
        then, unless ``current_only``, the merged branches of closed tasks. It only suggests: no
        switch, delete, write or network call, and any failure gives no line.

        Not checked: squash or rebase merges, a stale fetch, remote-only branches, and git older
        than 2.23 (no `worktreepath`, so quiet)."""
        try:
            out = L._git(self.root, "for-each-ref", "--format=%(HEAD)%09%(refname)%09%(refname:short)%09%(objectname)%09%(symref)%09%(symref:short)%09%(worktreepath)",
                         "refs/heads", "refs/remotes/origin/HEAD", "refs/remotes/origin/main", "refs/remotes/origin/master")
            refs = {r[1]: r for r in (line.split("\t", 6) for line in (out or "").split("\n")) if len(r) == 7}
            prefixes = [self.store.config.kind(k).prefix for k in self._board()]
            local = {ref.removeprefix("refs/heads/"): r for ref, r in refs.items() if ref.startswith("refs/heads/")}
            ids = {name: rid for name in local if (rid := _branch_id(name, prefixes))}
            main = next((refs[r] for r in ("refs/remotes/origin/HEAD", "refs/remotes/origin/main", "refs/remotes/origin/master",
                                           "refs/heads/main", "refs/heads/master") if r in refs), None)
            if not ids or main is None:
                return []
            _, refname, short, tip, target, target_short, _ = main
            full, base = target or refname, target_short or short  # git's short form: longer where a tag has the same name
            merged_out = L._git(self.root, "for-each-ref", f"--merged={full}", "--format=%(refname)", "refs/heads")
            if merged_out is None or not PLAIN_REF_RE.fullmatch(base):
                return []
            merged = {ref.removeprefix("refs/heads/") for ref in merged_out.split("\n")}
            lines: list[str] = []
            current = next((name for name in ids if local[name][0] == "*"), None)
            if current:
                rid = ids[current]
                state = self._task_states([rid])[0][1]
                mine = self.read_ledger().get(session) if session else None
                named = ID_RE.findall(mine.field(L.TASKS) or "") if mine else []
                still = [i for i, s in self._task_states(named) if s == "open"]
                why = ""
                if rid in named and still:  # one branch serving a batch
                    pass
                elif state == "closed":
                    why = f"names {rid}, which is closed"
                elif state == "open" and still:
                    why = f"names {rid}, not a task of this session"
                if why:
                    lines.append(f"- `{current}` {why}: start new work on its own branch, {self._switch_to(still, local, full, base)}")
                elif state == "open" and current in merged and local[current][3] != tip:
                    how = (f"start new work on a new branch, `git switch --merge --no-track -c {_free_name(current, local)} {base}`{CARRIED}"
                           if self._carries(full) else f"`git merge --ff-only {base}` before new work")
                    lines.append(f"- `{current}` holds nothing {base} lacks and is behind it: {how}")
            if not current_only:
                closed = [name for name, rid in ids.items()
                          if not local[name][6] and name in merged and self._task_states([rid])[0][1] == "closed"]
                if closed:
                    more = f" (+{len(closed) - BRANCHES_SHOWN} more)" if len(closed) > BRANCHES_SHOWN else ""
                    lines.append(f"- merged, their tasks closed: `git branch -d {' '.join(closed[:BRANCHES_SHOWN])}`{more}")
            return lines
        except Exception:
            return []

    def _switch_to(self, still: list[str], local: dict[str, list[str]], full: str, base: str) -> str:
        """How to put new work on its own branch, for the session's first open named task, else the
        first NOW task. A local branch so named is switched to, or, where a worktree has it, named
        without a command git would refuse (CE-400)."""
        rid = still[0] if still else next((r.id for r in self._open_board() if r.kind.name == self.w.task and r.doc.get("pri") == "NOW"), None)
        name = _branch_name(rid, str(self.store.get(rid).doc.get("title") or "")) if rid else "<task-id>-<short-name>"
        taken = next((b for b in local if b.lower() == name), None)
        if taken and local[taken][6]:
            return f"`{taken}`, which another worktree has checked out: work there (`git worktree list`)"
        carries = self._carries(f"refs/heads/{taken}" if taken else full)
        what = taken or f"--no-track -c {_free_name(name, local)} {base}"
        return f"`git switch {'--merge ' if carries else ''}{what}`{CARRIED if carries else ''}"

    def _carries(self, ref: str) -> bool:
        """Whether an uncommitted change is to a file ``ref`` has otherwise than HEAD: git then refuses
        a plain switch or fast-forward to it, as it does over an open session's ledger (CE-400).
        Not checked: an untracked file ``ref`` also has, which git refuses with or without `--merge`."""
        diff = ("--no-optional-locks", "diff", "--name-only", "--no-renames", "-z", "HEAD")
        dirty, moved = (set((L._git(self.root, *diff, *to, "--") or "").split("\0")) - {""} for to in ((), (ref,)))
        return bool(dirty & moved)

    def session_tasks(self, ids: list[str], *, session: str, actor: str) -> str:
        """Name the board items the owner asked this session for (FRAMEWORK §6.2 item 7, CE-112, DEC-127):
        each must be an existing item of a board kind; they are added to the stub's `tasks:` line
        (a union, first-named first), so "every task asked for is done" is read from the record,
        not from memory. With no ids, only reports. Either way the reply says each one's state and
        whether every one is closed, which is when the session closes (§6.3); `session close`
        refuses rows that do not name each one (G-W6 at rest).

        Not checked: that an id is one the owner really named, or that a closed item's work is
        what the owner asked for."""
        self._check(session, actor)
        ids = list(dict.fromkeys(i.strip() for i in ids if i.strip()))
        board = self._board()
        for rid in ids:
            kind = self.store.config.kind_for_id(rid)
            if not ID_RE.fullmatch(rid):  # the line is read back with ID_RE: another form would drop out of every check unseen
                raise Refusal(f"{rid} is not read back from a `{L.TASKS}:` line, which reads ids of capital letters, a hyphen and digits", "say in the close's rows how it ended without the check; a board prefix of capital letters only makes it checkable")
            if kind.name not in board:
                raise Refusal(f"{rid} is a {kind.name}, not a board item", f"name the task the owner asked for; file one first with `task new` if the request has none ({', '.join(board)})")
            self.store.find(rid)
        stub = self.read_ledger().get(session)
        if stub is None or stub.kind != "open":
            raise Refusal(f"session {session} has no open ledger stub", "run `session start` first and pass its key")
        named = ID_RE.findall(stub.field(L.TASKS) or "")
        if ids:
            path = self._path("ledger")
            with self.store.lock():
                led = self.read_ledger()
                stub = led.get(session)
                if stub is None or stub.kind != "open":
                    raise Refusal(f"session {session} closed while its tasks were being named", "name them in the close's rows")
                already = ID_RE.findall(stub.field(L.TASKS) or "")
                named = already + [i for i in ids if i not in already]
                text = re.sub(rf"^- \*\*{L.TASKS}:\*\*.*(?:\n  .*)*\n?", "", stub.text, flags=re.MULTILINE)
                stub.text = text.rstrip("\n") + "\n" + L.bullet(L.TASKS, ", ".join(named))
                self.store.write_text(path, led.render())
                self.store.log("session.tasks", session, path, session, actor, [L.TASKS])
        if not named:
            return f"no tasks named for {session}: at intake, name the board items the owner asked for with `session tasks <ids>`"
        states = self._task_states(named)
        still = [rid for rid, state in states if state != "closed"]
        head = f"{session} tasks: " + ", ".join(f"{rid} ({state})" for rid, state in states)
        branch = "".join("\n" + line for line in self.branch_lines(session, current_only=True))  # CE-400: said where the task is named
        if still:
            return head + f"; {len(still)} of {len(states)} still open ({', '.join(still)}): close the session when every one is closed" + branch
        return head + "; every named task is closed: do the clean close now (close eagerly)" + (branch and "; after it:" + branch)

    def newer_own_session(self, session: str) -> str:
        """The newest open stub keyed after ``session``'s that the same actor opened, else "": words
        written under ``session`` may have been said in that one (CE-358). Only an open ``session``.

        Not checked: a key the ledger lacks, and two live sessions of one model."""
        if not self.w.ledger or not (self.root / self.w.ledger).is_file():  # the write is done: never refuse for the note
            return ""
        led = self.read_ledger()
        stubs = {e.key: committed_actor((e.field("opened") or "").partition(" by ")[2].strip()) for e in led.entries if e.kind == "open"}
        mine = stubs.get(session)
        newer = [k for k, a in stubs.items() if mine and a == mine and key_order(k) > key_order(session)]
        return max(newer, key=key_order) if newer else ""

    def staleness(self, keys: list[str]) -> dict[str, tuple[int, str]]:
        """For each key, how many other sessions closed or paused after its last activity, and when
        that was (``last_active``): DEC-29's window (CE-124). The op log is read in order, so a
        close counts only when its line comes after the key's newest line, and, when the key's
        newest activity is a commit, only when its line is not in the op log that commit carries
        (CE-129: op log position, not a date, so a skewed clock or a rebase that rewrote the
        committer date does not move the window). A live session resets the count by doing
        anything. A commit whose op log cannot be read (it is gone, or it carries none) falls back
        to its date; a stub with neither an op line nor a commit (written by hand) counts from
        its `opened` time.

        Not checked: a close written to the working op log before that commit but not carried by
        it (another session's close it left uncommitted) counts as after it, so the window can
        close one session early; which activity is newest is still chosen by time
        (``last_active``)."""
        seen = self.last_active(keys)
        want = set(keys)
        last: dict[str, int] = {}
        closes: list[tuple[int, str, str, str]] = []
        log = self.root / self.store.config.oplog
        lines = log.read_bytes().decode("utf-8", errors="replace").splitlines() if log.is_file() else []
        for n, ln in enumerate(lines):
            try:
                o = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(o, dict):
                continue
            if o.get("session") in want:
                last[str(o["session"])] = n
            if o.get("op") in ("session.close", "session.pause"):
                closes.append((n, str(o.get("session")), str(o.get("at") or ""), ln.strip()))

        def when(at: str) -> dt.datetime | None:
            try:
                t = dt.datetime.fromisoformat(at.strip())
            except ValueError:
                return None
            return t if t.tzinfo else t.astimezone()

        led = self.read_ledger()
        out: dict[str, tuple[int, str]] = {}
        for k in keys:
            at, what = seen.get(k, ("", ""))
            if not at and led.get(k) is not None:  # no op line and no commit: count from its stub's `opened`
                at, what = (led.get(k).field("opened") or "").split(" by ")[0], "opened"
            carried = self._carried_log(what.split()[1]) if what.startswith("commit ") else None
            floor = when(at) if carried is None and (what.startswith("commit") or what == "opened") else None

            def after(line: str, a: str) -> bool:
                if carried is not None:
                    return line not in carried
                return floor is None or ((w := when(a)) is not None and w >= floor)

            n = sum(1 for i, s, a, line in closes if i > last.get(k, -1) and s != k and after(line, a))
            out[k] = (n, at or "never")
        return out

    def _carried_log(self, sha: str) -> set[str] | None:
        """The op log lines commit ``sha`` carries (CE-129), or None when git cannot show it."""
        text = L._git(self.root, "show", f"{sha}:./{self.store.config.oplog}")
        if not text:
            return None
        return {ln.strip() for ln in text.splitlines() if ln.strip()}

    def stale_stubs(self, session: str | None = None) -> list[tuple[str, int, str]]:
        """(key, closes or pauses since its last activity, that time) for every other session's
        open stub past DEC-29's window (``ABANDON_AFTER``)."""
        others = [e.key for e in self.read_ledger().entries if e.kind == "open" and e.key != session]
        st = self.staleness(others)
        return [(k, *st[k]) for k in others if k in st and st[k][0] >= ABANDON_AFTER]

    def session_touch(self, *, session: str, actor: str) -> str:
        """A live session that only reads says it is alive (CE-6, DEC-29): one `session.touch` op line, its id and session this session's key,
        its path the ledger, no fields, and no file written. ``staleness`` counts closes after a
        session's newest op line, so the touch resets it to 0, and neither `session abandon
        --stale` nor G-W11 takes the stub. Refused unless this session's stub is `kind: open`.

        Not checked: the line is committed only with the session's next commit (the commit policy:
        it is no milestone), so another clone or CI does not see it until then; a read-only
        session that wants it seen commits the op log (`context-engine commit -m ...`)."""
        self._check(session, actor)
        path = self._path("ledger")
        with self.store.lock():
            entry = self.read_ledger().get(session)
            if entry is None or entry.kind != "open":
                what = f"`kind: {entry.kind}`" if entry is not None else f"not in {self.w.ledger}"
                how = {
                    "close": f"it is closed: for more work, `session start --follows {session}`",
                    "pause": "it is paused: `session start`, then resume its pause record (`pause resume <id>`, orient lists it)",
                    "abandoned": "it was abandoned: `session start`, then do the baton it was abandoned with (orient lists it)",
                }.get(entry.kind if entry is not None else "", "`session start`, and work in the session it opens")
                raise Refusal(f"this session's stub is {what}, so there is no live stub to touch", how)
            self.store.log("session.touch", session, path, session, actor, [])
        at = self.last_active([session]).get(session, ("?", ""))[0]
        return f"{session}: touched; last active {at}"

    @_milestone
    def session_abandon(self, key: str = "", *, session: str, actor: str, force: bool = False, stale: bool = False) -> str:
        """Mark another session's stale stub `kind: abandoned` (CE-124, DEC-69 amending DEC-29):
        its lines kept, an `abandoned:` line added, and a baton filed for what it left in flight
        (its op log lines HEAD lacks, and the open board items whose `updated` or `moved` names it,
        CE-131). ``stale`` does it for every stub past the window, which
        start-of-session housekeeping runs without the owner's word: by then the stub was shown to
        the owner at every one of those sessions. A single ``key`` short of the window is refused
        unless ``force`` (the owner's word); the session's own key is always refused."""
        self._check(session, actor)
        if bool(key) == bool(stale):
            raise Refusal("name one stub to abandon, or pass --stale for every stale one", "`session abandon <key>`, or `session abandon --stale` (housekeeping)")
        if stale and force:
            raise Refusal("--force with --stale", "--stale takes only stubs past the window; to abandon one short of it on the owner's word, name it: `session abandon <key> --force`")
        if stale:
            done = [line for _, line in self._hk_abandon_stale(session=session, actor=actor)[0]]
            return "\n".join(done) if done else f"no stale stubs (none has {ABANDON_AFTER} or more closes or pauses since its last activity)"
        if key == session:
            raise Refusal(f"{key} is this session's own key", "close or pause this session instead (`session close`, `session pause`)")
        entry = self.read_ledger().get(key)
        if entry is None or entry.kind != "open":
            raise Refusal(f"{key} has no open stub in {self.w.ledger}" + (f" (it is `kind: {entry.kind}`)" if entry else ""), "name another session's `kind: open` stub, as orient lists them")
        n, last = self.staleness([key]).get(key, (0, "?"))
        if n < ABANDON_AFTER and not force:
            raise Refusal(f"{key} is not stale: it last did anything at {last}, and {n} closes or pauses came after (the window is {ABANDON_AFTER}, DEC-29)",
                          f"if its conversation goes on here (the machine restarted, say), keep its key: set CE_SESSION={key} and work or close under it; "
                          f"if the owner says it is dead, --force; otherwise leave it: housekeeping abandons it after {ABANDON_AFTER - n} more closes or pauses")
        return self._abandon(key, n, last, session=session, actor=actor, forced=n < ABANDON_AFTER)

    def _hk_abandon_stale(self, *, session: str, actor: str, dry: bool = False) -> tuple[list[tuple[str, str]], list[str]]:
        """`session abandon --stale` as housekeeping's plan and its run (``hk_run``): ``([(the
        operation, its line)], [notes])``; with ``dry``, the plan alone, nothing written."""
        acts = []
        for k, n, last in self.stale_stubs(session):
            if dry:
                line = f"{k}: {n} closes or pauses since its last activity, {last}"
            else:
                with self.store.milestone():  # another session's stub abandoned is a milestone (DEC-36), as `session abandon` is
                    line = self._abandon(k, n, last, session=session, actor=actor, forced=False)
            acts.append((f"session abandon {k}", line))
        return acts, []

    def derived_digest(self, key: str) -> str:
        """What a dead session left, derived from git and the op log (CE-6), so a conversation that
        died without a close loses only its prose judgement: the
        commits in HEAD's history whose `Session:` trailer names ``key`` (newest first), the ids
        their `Closes:` trailers name, and how many op log lines it wrote. One `git log`, filtered
        to the trailer as git parses it.

        Not checked: commits on another branch, and commits whose trailer is not in the last
        paragraph (git does not read them as trailers; they are that session's all the same)."""
        rows = L.log_rows(self.root, ("%h", SESSION_TRAILERS, CLOSES_TRAILERS), "-F", f"--grep=Session: {key}", "HEAD")
        commits: list[str] = []
        closes: list[str] = []
        for sha, who, ids in rows or []:
            if key not in [x.strip() for x in who.split(",")]:
                continue
            commits.append(sha)
            closes += [x.strip() for x in L.one_line(ids).split(",") if x.strip() and x.strip() not in closes]
        log = self.root / self.store.config.oplog
        lines = 0
        for ln in (log.read_bytes().decode("utf-8", errors="replace").splitlines() if log.is_file() else []):
            if key not in ln:
                continue  # a cheap skip before the parse
            try:
                o = json.loads(ln)
            except ValueError:
                continue
            lines += isinstance(o, dict) and o.get("session") == key
        shown = ", ".join(commits[:8]) + (f" (+{len(commits) - 8} more)" if len(commits) > 8 else "")
        made = f"{len(commits)} commit{'s' if len(commits) != 1 else ''} with `Session: {key}`" + (f" ({shown})" if commits else "")
        return f"{made}; `Closes:` {', '.join(closes) if closes else 'none'}; {lines} op log line{'s' if lines != 1 else ''}"

    def _abandon(self, key: str, n: int, last: str, *, session: str, actor: str, forced: bool) -> str:
        path = self._path("ledger")
        oplog = self.store.config.oplog
        with self.store.batch():
            with self.store.lock():
                led = self.read_ledger()
                entry = led.get(key)
                if entry is None or entry.kind != "open":
                    raise Refusal(f"{key} is no longer an open stub", "re-read the ledger; another session closed or abandoned it")
                why = f"{session}: never closed or paused; last active {last}, {n} closes or pauses since" + ("; on the owner's word (--force)" if forced else "")
                entry.text = (entry.text.replace(f"## {key} · kind: open", f"## {key} · kind: abandoned", 1).rstrip("\n") + "\n"
                              + L.bullet("abandoned", why) + L.bullet("derived digest", self.derived_digest(key)))
                entry.kind = "abandoned"
                self.store.write_text(path, led.render())
                self.store.log("session.abandon", key, path, session, actor, ["kind"])
                self._entitle(f"Abandon {key}")
            head = L._git(self.root, "show", f"HEAD:./{oplog}") or ""
            log = self.root / oplog
            fresh = C.new_lines(log.read_bytes().decode("utf-8", errors="replace"), head) if log.is_file() else []
            left = []
            for ln in fresh:
                try:
                    o = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(o, dict) and o.get("session") == key and o.get("path") != self.w.ledger:  # this commit carries the ledger's
                    left += C.op_paths(o) or [f"{o.get('op')} {o.get('id')}"]  # `id.reserve` names no path
            # CE-131: the open board items it was working on, as the board records it (the last
            # session to write or move each), so a task it took up is not left looking owned
            claimed = [r.id for r in self._open_board() if key in (str(r.doc.get("updated") or ""), str(r.doc.get("moved") or ""))]
            baton = ""
            if (left or claimed) and self.w.baton:
                parts = []
                if left:
                    files = list(dict.fromkeys(left))
                    parts.append(f"{len(left)} uncommitted op line{'s' if len(left) != 1 else ''} naming "
                                 f"{', '.join(files[:5])}{' (+' + str(len(files) - 5) + ' more)' if len(files) > 5 else ''}: review them, then commit them "
                                 f"with `context-engine commit --sweep`, or undo them by hand")
                if claimed:
                    parts.append(f"open item{'s' if len(claimed) != 1 else ''} it last wrote or moved, "
                                 f"{', '.join(claimed[:8])}{' (+' + str(len(claimed) - 8) + ' more)' if len(claimed) > 8 else ''}: "
                                 f"check each one's state and log, then take it up, re-rank it or comment on it")
                step = f"Settle what {key} left in flight: " + "; and ".join(parts)
                baton = "; " + self.baton_add(step, f"session {key} was abandoned by {session} (never closed or paused)", session=session, actor=actor).split(":")[0] + " filed for what it left in flight"
        return f"{key}: abandoned ({n} closes or pauses since its last activity, {last}){baton or '; it left nothing uncommitted and no open item it last wrote'}"

    @_milestone
    def session_pause(self, key: str, *, actor: str, rows: str, deferred: str, tool_use: str | None = None) -> str:
        """A three-line ``kind: pause`` entry over the stub (FRAMEWORK §6.4, AC-11). Its commit
        takes every lane of the session (CE-126): a subagent's lines left uncommitted go with it.
        Refused unless the session has an open pause record of its own (``pause_open`` first, CE-293):
        a paused session with none can be neither resumed nor closed nor followed."""
        self.store.commit_every_lane = True
        self._check(key, actor, closed_ok=True)
        if not rows.strip() or not deferred.strip():
            raise Refusal("a pause needs both `rows` (the items touched) and `deferred` (the steps skipped)", "name the items touched and the steps deferred (the gate, the commit, ...)")
        if self.w.pause and not any(r.doc.get("session") == key and r.doc.get("state") == "open" for r in self.store.heads(self.w.pause)):
            raise Refusal(f"{key} has no open pause record of its own, so a pause could not be resumed (CE-293)",
                          "run `pause open --in-flight ... --resume ...` first (procedures § Pause: the pause record, then the ledger entry); nothing was written")
        measured = self._measured(key, self._open_entry(self.read_ledger(), key), tool_use)  # CE-392: the resuming session has a new key
        self._finalise(key, actor, lambda e: L.render_pause(key, rows, deferred, e.field(L.START_HEAD), e.field(L.FOLLOWS), e.field(L.TASKS), e.field(L.CONTINUES)), "session.pause",
                       data=lambda: self._close_record(key, measured, None, {}))
        self.store.commit_title = cut(f"Pause {key}: {deferred}", C.TITLE_MAX)
        return f"session {key} paused: ledger entry written"

    # -- the board (FRAMEWORK §5.2) -----------------------------------------------------

    def _now_short(self, open_: list[Record]) -> str | None:
        """G-W5's NOW rule: while any task not at HOLD is open, NOW holds exactly its cap (a board
        of held items only may leave NOW empty, CE-188). The failure's message when ``open_``
        breaks it, else None (read by G-W5, by `close` and by `session close`, CE-36, CE-191).
        Only open tasks require a NOW item (CE-352): an owner question waits on the owner, not on a
        rank, as in ``rerank_due``, so a board of questions alone may leave NOW empty; more than the
        cap at NOW is still short, whatever sits there."""
        cap = self.w.caps.get("NOW")
        if cap is None or not _unheld(open_):
            return None
        holders = [r.id for r in open_ if r.doc.get("pri") == "NOW"]
        if len(holders) < cap and not _unheld([r for r in open_ if r.kind.name != self.w.question]):
            return None
        return None if len(holders) == cap else f"NOW holds {len(holders)} ({_one(holders)}); the cap is exactly {cap}"

    # -- a held task's time (US-22, DEC-513) ---------------------------------------------

    def _not_before(self, doc: Any) -> tuple[dt.datetime | None, bool]:
        """The item's `not_before` as an instant (None when unset or unreadable), and whether it is
        still to come by ``Engine.now``; an equal instant is due."""
        when = G.instant(doc.get(NOT_BEFORE))
        return when, when is not None and self.now() < when

    def _held_until(self, doc: Any) -> str | None:
        """The time still to come that refuses the item's leaving HOLD or closing, else None; off with G-W5."""
        if "G-W5" in self.store.config.guards.off or not self._not_before(doc)[1]:
            return None
        return str(doc.get(NOT_BEFORE))

    def _wait_check(self, rid: str, doc: Any) -> None:
        if until := self._held_until(doc):
            raise Refusal(f"{rid} is held until {until} (`{NOT_BEFORE}`)",
                          f"wait until then, or to do or drop it early remove the time first: `task set {rid} --unset {NOT_BEFORE}`")

    def _hold_remedy(self, rec: Record) -> str:
        """How an item comes to carry a time still to come: only an open task at HOLD does."""
        if rec.kind.name != self.w.task:
            return f"only a task waits for a time: leave it out, or `task set {rec.id} --unset {NOT_BEFORE}`" + (
                f"; `ask later {rec.id}` puts a question off" if rec.kind.name == self.w.question else "")
        if rec.doc.get("state") != "open":
            return f"`task reopen {rec.id}` it first"
        allowed = rec.kind.enums.get("pri", ())
        if allowed and HOLD not in allowed:
            return _hold_hint(rec.kind.name)
        return f"`task promote {rec.id} {HOLD}` first, or `task set {rec.id} --unset {NOT_BEFORE}`"

    def _waits_at_hold(self, rec: Record) -> bool:
        return rec.kind.name == self.w.task and rec.doc.get("state") == "open" and rec.doc.get("pri") == HOLD

    def held_due(self) -> list[str]:
        """Orient's line for each open task at HOLD whose `not_before` has come, longest due first; it
        moves nothing. A value that is no instant is passed over (lint G-W5 reports it)."""
        due = []
        for r in self._open_board():
            when, waiting = self._not_before(r.doc)
            if self._waits_at_hold(r) and when is not None and not waiting:
                due.append((when, int(r.id.rsplit("-", 1)[1]), r))
        return [f"- {r.id} (due since {r.doc.get(NOT_BEFORE)}) {r.doc.get('title')}: `task promote {r.id} <tier>`"
                for _, _, r in sorted(due, key=lambda x: x[:2])]

    def _cap_check(self, pri: str, kind: str, exclude: str | None = None) -> None:
        """Refuse a tier at its cap. Below NOW, owner questions and other items are counted apart,
        each against the cap; NOW counts both together (CE-243)."""
        cap = self.w.caps.get(pri)
        if cap is None:
            return
        asks = kind == self.w.question
        holders = [r.id for r in self._open_board() if r.doc.get("pri") == pri and r.id != exclude
                   and (pri == "NOW" or (r.kind.name == self.w.question) == asks)]
        if len(holders) >= cap:
            apart = asks and pri != "NOW"
            remedy = f"demote one with `task promote <id> LATER` first" + ("; a question at LATER is raised only when it is overdue" if apart else "")
            raise Refusal(f"{pri} already holds {len(holders)} of {cap}{' owner questions' if apart else ''} ({_one(holders)})", remedy)

    def new(self, kind: str, title: str, *, session: str, actor: str, pri: str = "LATER", brief: str = "", deps: list[str] | None = None, body: str = "", extra: dict[str, Any] | None = None, rid: str = "", goals: list[str] | None = None, capped: bool = True, compare: Callable[[], str] | None = None, labels: list[str] | None = None) -> Record:
        """File a board item with the next free id, or with ``rid`` when an import keeps a number
        (`Q8` becomes ASK-8, FRAMEWORK §11.4): an id of the kind's series that was never used.
        An item of the `[guards] task_goals` kind names the charter goals it serves (``goals``,
        G-I1's write-time twin, CE-99); ``goals=None`` skips that check, for housekeeping, which
        makes no judgement call (an expired baton's task is then G-I1's to flag). ``capped=False``
        skips the tier cap, for an item closed before the operation returns (an answered question,
        CE-111): it never holds a place in its tier.

        Refused, before the write, a body citing a record id or `<id> § <heading>` that lint G-D3 would
        fail (``guards.new_text_refs``, CE-213), and where `[guards] links` reads the item a
        `file::symbol` it would fail (``guards.board_code_refs``, CE-307); off with G-D3. Not
        checked: the `## Log`, which lint skips. ``compare`` runs after the checks above, just before
        the write: it may refuse, and the line it returns opens the item's `## Log` (CE-326)."""
        self._check(session, actor)
        self._no_scratch([("title", title), ("brief", brief), ("body", body)])
        if kind not in self._board():
            raise Refusal(f"{kind!r} is not a board kind", f"use one of {', '.join(self._board())}")
        if goals is not None:
            self._task_goal_check(kind, goals)
        if len(brief) > BRIEF_MAX:
            raise _brief_refusal(brief)
        for d in deps or []:
            self.store.find(d)
        if labels:
            extra = {**(extra or {}), "labels": clean_labels(labels)}
        if capped:
            self._cap_check(pri, kind)
        if pri in ("NOW", "NEXT") and deps:  # CE-336: a blocked task is not filed into NEXT or NOW (DEC-374)
            self._blocked_check("the new item", {"deps": list(deps), "labels": (extra or {}).get("labels")})
        fields: dict[str, Any] = {"title": title}
        if brief:
            fields["brief"] = brief
        fields.update(pri=pri, state="open", deps=list(deps or []))
        if goals:
            fields["goals"] = list(goals)
        fields.update(source=f"session {session}", created=self.today(), moved=session, updated=session)
        fields.update(extra or {})
        text = body if body.strip() else TASK_BODY.format(summary=title + ".")
        if "G-D3" not in self.store.config.guards.off:  # CE-213: what lint G-D3 would fail in the body, refused before the write
            k = self.store.config.kind(kind)
            own = rid.strip() or f"{k.prefix}-{self.store.next_number(k)}"  # the id `store.new` will take
            self._board_cites_refuse(f"{kind} body", G.new_text_refs(self, text, self._cite_allow(session, own)))
            self._board_cites_refuse(f"{kind} body", G.board_code_refs(self, f"{k.dir}/{own}.md", text), BOARD_CODE_REMEDY)
        if rid:
            k = self.store.config.kind(kind)
            if not k.id_re.match(rid.strip()):
                raise Refusal(f"{rid} is not an id of the {k.name} series", f"give an id of the form {k.prefix}-n, or none for the next free one")
            if compare:
                self.store.check_new_id(k, rid.strip(), session)
        if compare and (log := compare()):
            text = self._log_line(session, actor, log)(text)
        if rid:
            return self.store.create_many(kind, [(rid.strip(), fields, text)], session=session, actor=actor, op="new")[0]
        return self.store.new(kind, fields, text, session=session, actor=actor)

    def alike(self, kinds: tuple[str, ...], title: str, brief: str = "", body: str = "") -> tuple[list[tuple[DU.Match, Record]], str]:
        """The items of the board ``kinds`` that share a word with the text, most alike first, and
        what a reply says of those that do not parse: one never blocks a filing (CE-326)."""
        skipped: list[str] = []
        recs = {r.id: r for k in kinds for r in self.store.records(k, skipped)}
        texts = {i: DU.terms(str(r.doc.get("title") or ""), str(r.doc.get("brief") or ""), r.doc.body) for i, r in recs.items()}
        said = f"not compared (does not parse): {', '.join(skipped)}" if skipped else ""
        return [(m, recs[m.id]) for m in DU.rank(DU.terms(title, brief, body), texts)], said

    def dup_check(self, kind: str, title: str, brief: str, body: str, not_dup: list[str]) -> tuple[str, str]:
        """Refuse a new board item that reads like one of its kind (US-37, CE-326), before any write.
        Returns the Log line for the matches ``not_dup`` names, and what the reply says of near and
        of unreadable ones.

        Not checked: meaning (a reworded duplicate can score low), and other kinds."""
        for rid in not_dup:
            self.store.find(rid)
        log = f"compared with {', '.join(not_dup)} (--not-dup): not a duplicate" if not_dup else ""
        limit = self.w.dup_threshold
        if not limit:
            return log, ""
        ranked, unread = self.alike((kind,), title, brief, body)
        found = [(m, r) for m, r in ranked if m.id not in not_dup]
        if dups := [(m, r) for m, r in found if DU.is_dup(m, limit)]:
            ids = ",".join([*not_dup, *(m.id for m, _ in dups)])
            raise Refusal("the new item reads like " + "; ".join(f"{m.id} ({m.score:.2f}, {r.doc.get('state')}: {r.doc.get('title')})" for m, r in dups),
                          f"read each: if one is the same task, file nothing and `task comment` it (`task reopen` a closed one); if none is, rerun with `--not-dup {ids}`, which the item's Log records (the score is shared wording, not meaning: [working] dup_threshold)")
        near = [f"{m.id} {m.score:.2f}" for m, _ in found[:3] if m.score >= DU.NEAR]
        said = f"; reads like {', '.join(near)}: if it is one of them, comment there and close this" if near else ""
        return log, said + (f"; {unread}" if unread else "")

    def import_board(self, path: str, *, kind: str = "task", session: str, actor: str) -> str:
        """Import a legacy board from a JSON Lines file (FRAMEWORK §11.4, CE-178): one object per
        line, `{"id": ..., "fields": {...}, "body": "..."}` (`body` optional), every id kept. A
        string under a key the kind types `date`, `int` or `key` is converted as the CLI converts
        it, so a plain date in a session-key field (`moved: 2026-07-29`) is refused, naming its
        line and id, never converted. All or nothing (`Store.create_many`), and each record's op
        line keeps the `moved`, `updated`, `closed` and `last_asked` values it was written with
        (``keep_history``), so G-W7 checks the file against them. Nothing is invented: no
        `moved`, `updated`, `source` or body a record lacks, and no tier-cap, deps or goals check
        (lint reports those on the result)."""
        self._check(session, actor)
        if kind not in self._board():
            raise Refusal(f"{kind!r} is not a board kind", f"use one of {', '.join(self._board())}")
        k = self.store.config.kind(kind)
        src = Path(path) if Path(path).is_absolute() else self.root / path
        if not src.is_file():
            raise Refusal(f"no file {path}", 'give the path of the JSON Lines file, one record per line: {"id": ..., "fields": {...}, "body": "..."}')
        rows: list[tuple[int, Any]] = []
        bad: list[str] = []
        for n, line in enumerate(src.read_bytes().decode("utf-8-sig").split("\n"), 1):  # not splitlines: a JSON string may hold U+2028
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                bad.append(f"line {n}: does not parse as JSON")
                continue
            if not isinstance(row, dict) or "id" not in row or "fields" not in row:
                bad.append(f"line {n}: not an object with id, fields and body")
            elif extra := sorted(set(row) - {"id", "fields", "body"}):
                bad.append(f'line {n}: unknown key "{extra[0]}"')
            elif not isinstance(row["id"], str):
                bad.append(f"line {n}: id is not a string")
            elif not isinstance(row["fields"], dict):
                bad.append(f"line {n}: fields is not an object")
            elif not isinstance(row.get("body", ""), str):
                bad.append(f"line {n}: body is not a string")
            else:
                rows.append((n, row))
        if bad:
            raise Refusal(f"{path} has {len(bad)} {'line' if len(bad) == 1 else 'lines'} that {'is not a record' if len(bad) == 1 else 'are not records'} ({'; '.join(bad)})",
                          'each non-blank line is one JSON object, {"id": "<id>", "fields": {...}, "body": "<text>"} (body optional, no other key): fix the lines named, then import again')
        if not rows:
            raise Refusal(f"{path} holds no records", 'write one JSON object per line, {"id": "<id>", "fields": {...}, "body": "<text>"}')
        items: list[tuple[str, dict[str, Any], str]] = []
        for n, row in rows:
            fields: dict[str, Any] = {}
            for key, value in row["fields"].items():
                if isinstance(value, str) and k.types.get(key) in ("date", "int", "key"):
                    try:
                        value = coerce(k, key, value)
                    except Refusal as r:
                        raise Refusal(f"line {n} ({row['id']}): {r.message}",
                                      f"{r.remedy}. An import keeps a legacy value only where the schema takes it (moved, updated, closed and last_asked are session keys: a date and letters): "
                                      f"keep any other in a key of the repo's own, e.g. `legacy_{key}`, then import again") from None
                fields[key] = value
            items.append((row["id"], fields, row.get("body", "")))
        recs = self.store.create_many(kind, items, session=session, actor=actor, op="import", keep_history=True)
        kept = sum(1 for r in recs if any(r.doc.get(x) not in (None, "") for x in SESSION_OWNED))
        return f"imported {len(recs)} {kind} records into {k.dir}, history kept on {kept} of them (an import is not a milestone: commit it by path)"

    def reserve(self, kind: str, count: int = 1, *, session: str, actor: str) -> str:
        """Reserve the next ``count`` ids of a kind's series for this session (CE-105, CE-119), so
        a batch of records that cite each other, or a draft that cites a record not yet written,
        cites ids that will exist instead of a guess or a `DEC-<NEW>` placeholder; each is then
        written with its operation's ``id``. Only kinds an operation creates with a chosen id: the
        board's and the append-only ones."""
        self._check(session, actor)
        k = self.store.config.kind(kind)
        if kind not in self._board() and k.mode != "append-only":
            makers = [*self._board(), *(n for n, x in self.store.config.kinds.items() if x.mode == "append-only")]
            raise Refusal(f"{kind!r} is a {k.mode} kind no operation creates with a chosen id", f"reserve ids of {', '.join(makers)}")
        ids = self.store.reserve(kind, count, session=session, actor=actor)
        how = "ask new --id" if kind == self.w.question else "task new --id" if kind in self._board() else "record new --id"
        return f"reserved {', '.join(ids)} for session {session}: cite them, then write each with `{how}`"

    def _task_goal_check(self, kind: str, goals: list[str]) -> None:
        """Refuse a task of the `[guards] task_goals` kind whose `goals` are not goals of the
        charter, spelled as the charter spells them (G-I1 at write time). Quiet for other kinds and while G-I1
        is off or has no charter to read."""
        g = self.store.config.guards
        if kind != g.task_goals or "G-I1" in g.off:
            return
        known, bad = G.known_goals(self)
        if known is None:
            return
        if not known:
            raise Refusal(f"no task's goals can be checked against the charter: {bad[0].path}: {bad[0].message}", bad[0].remedy)
        problems = G.goal_problems(goals, known, legacy=False)
        if problems:
            raise Refusal(f"the task {problems[0]}" + (f" (and {len(problems) - 1} more)" if len(problems) > 1 else ""), f"pass `--goals` naming the charter goals it serves, as the charter spells them ({', '.join(sorted(known, key=G.goal_number))}); a goal the charter lacks is an owner question (FRAMEWORK §3.1)")

    def _board_set(self, rid: str, changes: dict[str, Any], *, session: str, actor: str, unset: tuple[str, ...] = (), body: Callable[[str], str] | None = None, check: Callable[[Record], None] | None = None, mechanical: bool = False, op: str = "set", as_: dict[str, str] | None = None) -> Record:
        kind = self.store.config.kind_for_id(rid)
        if kind.name not in self._board():
            raise Refusal(f"{rid} is a {kind.name}, not a board item", "use the operation for that kind")
        changes = {**changes, "updated": session}
        return self.store.set(rid, changes, session=session, actor=actor, unset=unset, body=body, check=check, mechanical=mechanical, op=op, as_=as_)

    def _log_line(self, session: str, actor: str, text: str) -> Callable[[str], str]:
        line = log_line(session, actor, text)
        return lambda body: okf.append_to_section(body, "Log", line)

    def set(self, rid: str, raw: dict[str, str], *, session: str, actor: str, unset: tuple[str, ...] = (), mechanical: bool = False) -> str:
        """Set fields from CLI strings, coerced by the kind's declared types."""
        self._check(session, actor)
        owned = [k for k in (*raw, *unset) if k in BOARD_OWNED]
        if owned:
            raise Refusal(f"`{owned[0]}` is changed by an operation", f"use {BOARD_OWNED[owned[0]]}")
        if "brief" in raw and len(raw["brief"]) > BRIEF_MAX:
            raise _brief_refusal(raw["brief"])
        if not mechanical:
            self._no_scratch([(name, raw[name]) for name in ("title", "brief") if name in raw])
        kind = self.store.config.kind_for_id(rid)
        changes = {k: coerce(kind, k, v) for k, v in raw.items()}
        self._stale_after_check(changes, can_unset=True)
        timed = NOT_BEFORE in changes and "G-W5" not in self.store.config.guards.off
        if timed and G.instant(changes[NOT_BEFORE]) is None:
            raise Refusal(f"`{NOT_BEFORE}={raw[NOT_BEFORE]}` is not a timestamp with its offset (G-W5)",
                          f"write it as e.g. `2027-01-05T09:00:00+08:00` or `...Z` (a bare date is not one), or `--unset {NOT_BEFORE}`")
        if "goals" in changes or "goals" in unset:
            self._task_goal_check(kind.name, [] if "goals" in unset else list(changes.get("goals") or []))
        if changes.get("review") is not None:
            self._review_triggers(changes["review"])
        review = None if "review" in unset else changes.get("review")
        dropped: list[str] = []
        due: list[str] = []

        def check(rec: Record) -> None:
            if NOT_BEFORE in changes:  # CE-394: judged on the record read inside the store's lock
                when, waiting = self._not_before(changes)
                if timed and waiting and not self._waits_at_hold(rec):
                    raise Refusal(f"{rid} is not an open task at {HOLD}, so a `{NOT_BEFORE}` still to come is refused (G-W5)", self._hold_remedy(rec))
                if when is not None and not waiting and self._waits_at_hold(rec):
                    due.append("; that time has come: it is due now")
            if "review" in changes or "review" in unset:
                if not review:
                    self._review_kept(rec)
                else:
                    self._review_ready_at_now(rec, rec.doc.body, review)
            if ALIASES in changes or ALIASES in unset:  # `aliases=` replaces the list: say which old ids stop resolving
                keep = set(D.as_list(None if ALIASES in unset else changes.get(ALIASES)))
                dropped.extend(a for a in D.as_list(rec.doc.get(ALIASES)) if a not in keep)

        self._board_set(rid, changes, session=session, actor=actor, unset=unset, check=check, mechanical=mechanical)
        return f"{rid}: set {_one([*raw, *unset])}" + "".join(due) + (f"; dropped alias {', '.join(dropped)}, which no longer resolves" if dropped else "")

    def promote(self, rid: str, pri: str, *, session: str, actor: str) -> str:
        self._check(session, actor)
        kind = self.store.config.kind_for_id(rid)
        allowed = kind.enums.get("pri", ())
        if allowed and pri not in allowed:
            hint = ""
            if pri == HOLD and kind.name == self.w.task:  # CE-188: the held tier is optional; say how to enable it
                hint = f"; {_hold_hint(kind.name)}"
            raise Refusal(f"priority {pri!r}", f"use one of {', '.join(allowed)}{hint}")
        old: list[str] = []

        def check(rec: Record) -> None:
            if rec.doc.get("state") != "open":
                raise Refusal(f"{rid} is closed", "reopen it first")
            old.append(str(rec.doc.get("pri")))
            if old[-1] == HOLD and pri != HOLD:
                self._wait_check(rid, rec.doc)
            self._cap_check(pri, kind.name, exclude=rid)
            if pri == "NOW" and rec.doc.get("review"):
                self._review_ready(rid, rec.doc.body, rec.doc.get("review"))
            if pri in ("NOW", "NEXT"):
                self._blocked_check(rid, rec)
            elif rec.doc.get("pri") in ("NOW", "NEXT"):
                self._dependents_check(rid, pri)

        self._board_set(rid, {"pri": pri, "moved": session}, session=session, actor=actor, check=check, op="promote")
        return f"{rid}: {old[0]} -> {pri}{self._now_left(old)}"

    def _open_deps(self, rec: Record | dict[str, Any] | okf.Document, heads: dict[str, Record] | None = None) -> list[str]:
        """The deps of `rec` that are open board items (a closed dep no longer blocks, CE-275)."""
        heads = heads if heads is not None else {r.id: r for r in self.board_heads()}
        return [d for d in (str(x) for x in D.as_list((rec.doc if isinstance(rec, Record) else rec).get("deps"))) if d not in heads or heads[d].doc.get("state") == "open"]

    def _blocked_check(self, rid: str, rec: Record | dict[str, Any]) -> None:
        """DEC-374 (CE-275, CE-336): a blocked task is not in NEXT or NOW unless each open blocker is in NOW or
        NEXT. An epic is exempt: PROVISIONAL, a task carrying the label `epic` (its job is to do other tasks).
        A dict of `deps` and `labels` stands for a record not yet written (`new`, `dep --add`: the deps it adds).

        Not checked: a dep that is no board item (lint's to report)."""
        fields = rec if isinstance(rec, dict) else rec.doc
        if any(str(x).strip().lower() == EPIC_LABEL for x in D.as_list(fields.get("labels"))):
            return
        heads = {r.id: r for r in self.board_heads()}
        low = [f"{d} ({heads[d].doc.get('pri')})" for d in self._open_deps(fields, heads) if d in heads and heads[d].doc.get("pri") not in ("NOW", "NEXT")]
        if low:
            raise Refusal(f"{rid} waits on {', '.join(low)}, below NEXT: a blocked task is not in NEXT or NOW unless its blocker is (DEC-374)",
                          f"promote the blocker first (`task promote <dep> NEXT`), drop the dep (`task dep {rid} --remove <dep>`), or label {rid} `epic` if its job is to do other tasks")

    @staticmethod
    def _is_epic(rec: Record) -> bool:
        return any(str(x).strip().lower() == EPIC_LABEL for x in D.as_list(rec.doc.get("labels")))

    def _dependents_check(self, rid: str, pri: str) -> None:
        """DEC-374 (CE-336): a blocker is not demoted below NEXT while a non-epic open task in NOW or NEXT waits on it."""
        waiting = [r.id for r in self.board_heads() if r.id != rid and r.doc.get("state") == "open" and r.doc.get("pri") in ("NOW", "NEXT")
                   and rid in (str(x) for x in D.as_list(r.doc.get("deps"))) and not self._is_epic(r)]
        if waiting:
            raise Refusal(f"{rid} cannot go to {pri}: {', '.join(waiting)} in NOW or NEXT wait on it (DEC-374)",
                          f"move {waiting[0]} down first (`task promote {waiting[0]} LATER`), drop the dep (`task dep {waiting[0]} --remove {rid}`), or label the dependent `epic` if its job is to do other tasks")

    def dep(self, rid: str, *, session: str, actor: str, add: list[str] = (), remove: list[str] = ()) -> str:
        self._check(session, actor)
        for d in add:
            if d == rid:
                raise Refusal(f"{rid} cannot depend on itself", "name another item")
            self.store.find(d)
        if not add and not remove:
            raise Refusal("no dependency named", "pass --add or --remove")

        def check(rec: Record) -> dict[str, Any]:
            deps = [str(d) for d in (rec.doc.get("deps") or [])]
            if rec.doc.get("pri") in ("NOW", "NEXT") and add:  # CE-336: the deps it adds must not sit below NEXT
                self._blocked_check(rid, {"deps": list(add), "labels": rec.doc.get("labels")})
            return {"deps": [d for d in deps if d not in remove] + [d for d in add if d not in deps]}

        rec = self._board_set(rid, {}, session=session, actor=actor, check=check, op="dep")
        return f"{rid}: deps [{', '.join(map(str, rec.doc.get('deps')))}]"

    def comment(self, rid: str, text: str, *, session: str, actor: str, mechanical: bool = False) -> str:
        """Append a dated entry to ``## Log``, refusing an id with no record or ids run together unless
        ``mechanical`` (CE-312). Not checked: `file::symbol` spans, since lint does not read a
        board item's Log (CE-307)."""
        self._check(session, actor)
        if not mechanical:
            self._no_scratch([("comment", text)])
        if not text.strip():
            raise Refusal("empty comment", "say what happened")
        if not mechanical:
            self._log_ids_known([(f"comment on {rid}", text)], session)
        self._board_set(rid, {}, session=session, actor=actor, body=self._log_line(session, actor, text), mechanical=mechanical, op="comment")
        return f"{rid}: comment added to ## Log"

    def touch(self, rid: str, *, session: str, actor: str, mechanical: bool = False) -> str:
        """Progress was made: bump `moved` (a mechanical touch bumps only `updated`)."""
        self._check(session, actor)
        self._board_set(rid, {} if mechanical else {"moved": session}, session=session, actor=actor, mechanical=mechanical, op="touch")
        return f"{rid}: {'updated' if mechanical else 'moved'} {session}"

    @_milestone
    def close(self, rid: str, msg: str, *, session: str, actor: str, body: str = "", residuals: list[str] | None = None, verdict: str = "", mechanical: bool = False, paths: list[str] | None = None) -> str:
        """``state: closed`` and the derived OKF ``status: deprecated``, in place (AC-12). A
        milestone: its commit is titled ``<id>: close; <msg>`` and carries ``Closes: <id>``
        (DEC-22), and ``body`` goes in its message (the `Sabotage:` and receipt lines, DEC-11).

        ``residuals`` is the close's answer to "did this work leave a residual risk?" (CE-120, DEC-108,
        FRAMEWORK §7.4): ``["none"]``, or one ``<risk> | rung: | why: | control: | affects:`` line (DEC-109)
        per risk, each filed in the register as its next id (created on first use) with the
        design review's. Logged either way, so the record tells a "none" from a question skipped;
        where a register is configured, a close that states nothing (and has no review) says so.

        ``verdict`` (CE-108) is ``<KILL|PASS|VOID>: <evidence>``, judged against the item's
        pre-registered ``## Kill bar``: a verdict needs the bar, and an item carrying a bar closes
        only with one. It goes in the item's Log, the reply and the close's commit message, so
        the bar and its verdict are linked where an audit reads them.

        An item labelled `hazard` (``is_hazard``, FRAMEWORK §7.4, CE-29) closes only with its
        resolution stated: a risk line (confirmed, so filed in the register), ``none`` (fixed or
        dismissed, the message saying which), or a design review that lists a residual. A
        mechanical close gets no exemption: housekeeping never resolves a hazard.

        ``mechanical`` is housekeeping's close (``hk_close``, CE-6), which has checked its
        evidence first; G-W9 re-checks every mechanical close in the stored files.

        ``paths`` is the work's (CE-375): the close's commit carries them, titled ``<id>: <msg>``,
        under every commit policy, and every check of that commit runs before anything is written
        (``_may_join``)."""
        self._check(session, actor)
        if not mechanical:
            self._no_scratch([("close's message", msg or ""), ("close's verdict", verdict or ""), *(("close's residual", r) for r in residuals or [])])
        if not msg or not msg.strip():
            raise Refusal(f"closing {rid} without a message", "say why it is closed, e.g. `done in <commit>` or `superseded by CE-n`")
        stated = self._stated_residuals(rid, residuals or [])
        none = [g.strip().lower() for g in residuals or [] if g and g.strip()] == ["none"]
        verdict = " ".join((verdict or "").split())
        if verdict and not VERDICT_RE.fullmatch(verdict):
            raise Refusal(f"the verdict {verdict[:60]!r} is not `<{'|'.join(VERDICTS)}>: <evidence>`", f"lead with the outcome against the kill bar ({', '.join(VERDICTS)}), then a colon and the evidence, e.g. `KILL: best AUC 0.629 < 0.7 (results.md § 3)`")
        if self.w.question and self.store.config.kind_for_id(rid).name == self.w.question:
            # FRAMEWORK §5.3: a question is closed only by an owner answer (audit finding A20)
            raise Refusal(
                f"{rid} is an owner question, which closes only on the owner's answer (FRAMEWORK §5.3)",
                f"record the owner's words with `ask answer {rid} \"<owner words>\" --title \"<decision title>\"`; if the owner said later, `ask later {rid}`",
            )

        rels = None if paths is None else self._may_join(rid, paths, bool(stated), session)

        filed: list[str] = []
        before: list[str] = []
        was: list[str] = []

        def check(rec: Record) -> None:
            if rec.doc.get("state") == "closed":
                raise Refusal(f"{rid} is already closed", "nothing to do; `reopen` it if it is not done")
            self._wait_check(rid, rec.doc)  # CE-394: housekeeping's close comes through here too
            self._plans_frozen(rec.id)
            was.append(str(rec.doc.get("pri")))
            self._against_bar(rec, verdict)
            review = R.read(rec.doc.body)[0] if rec.doc.get("review") else None
            if none and review is not None and review.residuals:
                # `none` would log a "none" while the review's risks are filed (review of CE-120, DEC-110)
                n = len(review.residuals)
                raise Refusal(
                    f"closing {rid} with `--residual none`, but its design review lists {n} residual risk{'s' if n != 1 else ''}",
                    f"close without `--residual none` (the close files the review's residuals); add `--residual \"{RESIDUAL_FORM}\"` only for a risk the review does not list",
                )
            if is_hazard(rec.doc) and not none and not stated and not (review is not None and review.residuals):
                # a hazard row's close resolves it (FRAMEWORK §7.4, CE-29); housekeeping's too
                raise Refusal(
                    f"{rid} is labelled `{HAZARD_LABEL}`, and its close states no resolution of the hazard (FRAMEWORK §7.4)",
                    f"confirmed: file it with `--residual \"{RESIDUAL_FORM}\"`; fixed or dismissed: `--residual none`, the message naming the fix's commit or why it is dismissed",
                )
            if rec.doc.get("review") or stated:
                before.extend(self._filed_before(rec, [*(review.residuals if review else []), *stated]))
                filed.extend(self._file_residuals(rec, session, actor, stated or None))

        def log(text: str) -> str:  # after check(), so it can name the register ids filed
            ids = [", ".join(filed)] if filed else []
            if before:
                ids.append(f"already in the register: {', '.join(before)}")
            said = f"\nresidual risk: {'; '.join(ids)}" if ids else ("\nresidual risk: none" if none else "")
            judged = f"\nverdict against the {KILL_BAR.lower()}: {verdict}" if verdict else ""
            return self._log_line(session, actor, f"closed: {msg.strip()}{judged}{said}")(text)

        changes = {"state": "closed", "status": "deprecated", "closed": session, "moved": session}
        self._board_set(rid, changes, session=session, actor=actor, check=check, body=log, op="close", mechanical=mechanical)
        # set after the write, so a close refused partway never commits a `Closes:` (the batch of
        # `_milestone` commits when the operation ends)
        lead = f"{rid}: " if rels else f"{rid}: close; "  # with the work, it is the work's commit
        title = lead + _short(msg, C.TITLE_MAX - len(lead))
        whole = msg.strip()
        said = "\n\n".join(x for x in (whole if len(whole.splitlines()) > 1 or whole.splitlines()[0].strip() not in title else "", f"Verdict: {verdict} (against {rid}'s ## {KILL_BAR})" if verdict else "", body.strip()) if x)
        self._close_message(rid, title, said)
        if rels:
            self.store.commit_given = tuple(rels)  # only here: a close refused partway commits its write alone
        moved =f"; residuals filed as {', '.join(filed)}" if filed else ""
        if not none and not stated and self.w.register and not self.store.get(rid).doc.get("review"):
            moved = f"; residual risk not stated: say `--residual none` at a close, or file each risk with `--residual \"{RESIDUAL_FORM}\"` (one missed now goes in by hand, docs/runbooks/manual-mode/task-close.md)"
        judged = f"; verdict {verdict.split(':')[0]} against its {KILL_BAR.lower()}" if verdict else ""
        return f"{rid}: closed ({msg.strip().splitlines()[0][:80]}){judged}{moved}{self._now_left(was)}"

    def _may_join(self, rid: str, paths: list[str], stated: bool, session: str) -> list[str]:
        """``paths``, ready to join the close's commit, or a refusal before anything is written (CE-375):
        a change to commit, an open item, the gate, lint, and all the commit itself refuses for. It
        cannot foresee a hook's refusal, a missing git identity, or a change made while the hooks run."""
        try:
            if not paths:
                raise Refusal("--paths with no path", "name the work's paths, or leave --paths out")
            rels = [self._commit_path(x) for x in paths]
            if not C._in_git_tree(self.root):
                raise Refusal(f"{self.root} is not inside a git work tree, so there is nothing to commit", "close without --paths")
            if not self._git("status", "--porcelain", "--ignored", "--untracked-files=all", "--", *rels).strip():
                raise Refusal("no path given has a change: its work is committed already", "close without --paths")
            rec = self.store.get(rid)
            if rec.doc.get("state") == "closed":
                raise Refusal(f"{rid} is already closed", "nothing to do; `reopen` it if it is not done")
            also = [rec.path.relative_to(self.root).as_posix()]
            if (stated or rec.doc.get("review")) and self.w.register and (self.root / self.w.register).is_file():
                also.append(self.w.register)
            oplog, lane = self.store.config.oplog, self.store.lane
            named = C.named_paths(self.root, oplog, session, tuple(rels), False, lane)
            GATE.check_commit(self.root, self.store.config.gate, rels, tuple(self.store.config.guards.tests), named=named)
            self._lint_carried([*rels, *also], session, False, lane)
            if note := self.store.check_commit([*rels, *also], session):
                raise Refusal(f"the commit would be refused: {note}", "fix what it names and close again")
        except Refusal as r:
            raise Refusal(f"{rid} is not closed: {r.message}", f"{r.remedy}; nothing was written") from r
        return rels

    def _close_message(self, rid: str, title: str, body: str) -> None:
        """Set the batch's commit message for a close of ``rid``. One close titles the commit
        ``<id>: close; <msg>``; a second close in the same batch (a housekeeping run closing
        several items, whose ops each run in one batch that commits once) makes it
        ``housekeeping: close <id>, <id>``, keeps each close's title and body as a paragraph,
        and adds its own `Closes:` trailer to the ones already there, so the one commit names
        every item it closed (CE-6, AC-169)."""
        st = self.store
        trailer = f"Closes: {rid}"
        closed = [t.split(": ", 1)[1] for t in st.commit_trailers if t.startswith("Closes: ")]
        if not closed or not st.commit_title:
            st.commit_title, st.commit_body, st.commit_trailers = title, body, [trailer]
            return
        if rid in closed:
            return
        first = [] if len(closed) > 1 else [st.commit_title]  # the first close's title becomes a paragraph
        st.commit_body = "\n\n".join(x for x in (*first, st.commit_body, title, body) if x and x.strip())
        st.commit_title = C._fit("housekeeping: close ", [*closed, rid], C.TITLE_MAX)
        st.commit_trailers = [*st.commit_trailers, trailer]

    def _against_bar(self, rec: Record, verdict: str) -> None:
        """CE-108, DEC-111: a verdict is judged against a bar written down before the
        run, so the close refuses a verdict with no ``## Kill bar``, and an item whose bar is
        written closes only with a verdict against it.

        A bar under a heading that differs only in case or spacing (``## Kill Bar``) is refused,
        not read as no bar, so a close cannot pass it by unseen.

        Not checked: that the bar was written before the run, or left alone after it: an open
        item's bar may be rewritten or emptied, and only its `section` op lines, in the op log,
        say when; and whether the verdict follows from the evidence. Both are the reviewer's."""
        found = okf.get_section(rec.doc.body, KILL_BAR)
        bar = (found or "").strip()
        if found is None:
            near = [h for h in re.findall(r"^##[ \t]+(.+?)[ \t]*$", rec.doc.body.replace("\r\n", "\n"), re.MULTILINE) if " ".join(h.split()).lower() == KILL_BAR.lower()]
            if near:
                raise Refusal(f"{rec.id} has a `## {near[0]}` heading, which is not `## {KILL_BAR}`, so the close cannot judge it as the kill bar", f"write the bar under `## {KILL_BAR}` with `task section {rec.id} \"{KILL_BAR}\" \"<the bar>\"`, and take the other heading out by hand; then close with `--verdict`")
        if verdict and not bar:
            raise Refusal(f"{rec.id} has no `## {KILL_BAR}`, so there is no pre-registered bar to judge the verdict against", f"write the bar before the run with `task section {rec.id} \"{KILL_BAR}\" \"<the measure, the threshold, what fires it>\"`; or close without `--verdict`")
        if bar and not verdict:
            raise Refusal(f"{rec.id} carries a pre-registered `## {KILL_BAR}`, and the close gives no verdict against it", f"close with `--verdict \"<{'|'.join(VERDICTS)}>: <evidence>\"`; VOID when the run cannot judge the bar (an invalid measurement)")

    def _stated_residuals(self, rid: str, given: list[str]) -> list[R.Risk]:
        """The residual risks a close states (CE-120): ``none`` alone, or well-formed risk lines."""
        given = [g.strip() for g in given if g and g.strip()]
        for g in given:
            if "\n" in g or "\r" in g:
                raise Refusal(f"the residual {g[:60]!r} runs over more than one line", "give each risk its own `--residual`, on one line")
        if any(g.lower() == "none" for g in given):
            if len(given) > 1:
                raise Refusal(f"closing {rid} with `--residual none` and a residual risk", "give `none` alone, or only the risks")
            return []
        out = []
        for g in given:
            rv = R.parse(f"- residual: {g}")
            # the review's checks on one residual line; its `affects` stands in for the review's,
            # and F.A.M.E. belongs to a design review, not to a risk stated at close
            probs = rv.bad or R.problems(R.Review(affects=rv.risks[0].fields.get("affects"), risks=rv.risks, fame=dict.fromkeys(R.FAME, "-")))
            if probs:
                probs = [p.replace("no `affects:` line naming who can be hurt", "no `affects:` field naming who can be hurt") for p in probs]
                raise Refusal(f"the residual {g[:60]!r} is not well-formed: {'; '.join(probs)}", f"write it as `{RESIDUAL_FORM}`, its rung one of {', '.join(r for r in R.RUNGS if r != 'eliminate')}; e.g. {RESIDUAL_EXAMPLE}")
            out.append(rv.risks[0])
        return out

    def _filed_before(self, rec: Record, risks: list[R.Risk]) -> list[str]:
        """The register ids of ``risks`` already in the register from ``rec`` (a re-close), so the
        close's Log names them rather than writing an empty answer."""
        path = (self.root / self.w.register) if self.w.register else None
        if path is None or not path.exists() or not risks:
            return []
        want = {R.key(rec.id, r.text) for r in risks}
        return [e.id for e in R.entries(path.read_bytes().decode("utf-8")) if R.key(e.source, e.risk) in want]

    def _plans_frozen(self, *rids: str) -> None:
        """CE-27 (FRAMEWORK §6.7: an ACTIVE-PLAN doc freezes when its item closes): refuse to close
        the last open items an ACTIVE-PLAN doc names, one or several at once (CE-209), which would
        turn G-D4 red on that doc. Off with G-D4 (`[guards] off`)."""
        if "G-D4" in self.store.config.guards.off:
            return
        left = [rel for rel, named in G.active_plans(self) if any(r in named for r in rids) and not any(o for i, o in named.items() if i not in rids)]
        rid = _one(rids)
        if left:
            docs = ", ".join(left)
            given, _ = G.given(self)  # CE-95: `doc freeze` refuses a doc whose liveness config gives
            steps = [f"set its `[guards] liveness_given` entry ({given[d][1]}) to FROZEN in {CONFIG_NAME} for {d}" if d in given else f"`doc freeze {d}`" for d in left]
            raise Refusal(
                f"{rid} is the last open item that ACTIVE-PLAN {'doc' if len(left) == 1 else 'docs'} {docs} {'names' if len(left) == 1 else 'name'}, so closing it would turn G-D4 red (FRAMEWORK §6.7: a plan freezes when its item closes)",
                f"freeze {'it' if len(left) == 1 else 'each'} first: {'; '.join(steps)}; then close {rid} again (its commit carries the freeze)",
            )

    def _now_left(self, was: list[str]) -> str:
        """CE-36: taking an item off NOW (`close`, `ask answer`, a demoting `promote`) can leave NOW
        below its cap while tasks not at HOLD stay open, which fails G-W5 at the next gate. Say so in the op's
        reply, with the remedy; never refuse, never promote: the next NOW item is the owner's call.
        Quiet when G-W5 is off, and when NOW is still at or over its cap (refilling is then not
        the remedy; G-W5 says what is)."""
        if was != ["NOW"]:
            return ""
        left = self._now_refill()
        return f"; {left}" if left else ""

    def _now_refill(self) -> str:
        """G-W5's message and remedy for a NOW below its cap while tasks not at HOLD stay open,
        without the leading "; ", or "" when there is nothing to say (CE-36, CE-191, CE-188): G-W5
        is off, [working] names no board kinds (`_board` would refuse, and `session_close` calls
        this after it has written), there is no NOW cap, NOW is at or over its cap, or only
        held items and questions are open (`_now_short`). Shared by
        `_now_left` (which op emptied NOW) and `session_close` (the board as the close leaves it),
        so the two cannot drift. Both call it after they have written, so it never refuses: a
        board record that does not parse (a hand edit in progress, legal under G-5) is passed
        over, as lint's G-W5 passes over it (``Store.skipping_unreadable``)."""
        if "G-W5" in self.store.config.guards.off or not self.w.board:
            return ""
        with self.store.skipping_unreadable():  # after the write: a refusal here would refuse a done op (CE-191 verifier r2, D2)
            open_ = self._open_board()
        cap = self.w.caps.get("NOW")
        if cap is None or sum(r.doc.get("pri") == "NOW" for r in open_) >= cap:
            return ""
        short = self._now_short(open_)
        if not short:
            return ""
        nxt = [r.id for r in open_ if r.doc.get("pri") == "NEXT"]
        where = f"NEXT holds {_one(nxt)}" if nxt else "NEXT is empty; `task list` shows the rest"
        return f"G-W5 is red until NOW is refilled: {short}; ask the owner which item to `task promote <id> NOW` ({where})"

    # -- design review and the residual-risk register (FRAMEWORK §5.2, §7.4) ------------

    def _review_ready(self, rid: str, body: str, review: list) -> None:
        """Refuse unless ``body`` holds a design review that passes (the gate on NOW, AC-26)."""
        _, probs = R.check(body)
        if probs:
            raise Refusal(
                f"{rid} is above the review threshold ({', '.join(map(str, review))}) and its design review is not ready: {'; '.join(probs)}",
                f"write it with `task section {rid} \"{R.SECTION}\" \"<text>\"` from the template in docs/runbooks/manual-mode/task-promote.md",
            )

    def _review_ready_at_now(self, rec: Record, body: str, review: list | None) -> None:
        """The same gate for a write to an item already at NOW (`task set review=`, `task section`)."""
        if review and rec.doc.get("state") == "open" and rec.doc.get("pri") == "NOW":
            self._review_ready(rec.id, body, review)

    def _review_kept(self, rec: Record) -> None:
        """Refuse to drop `review` from an item whose design review lists residuals: its close
        would then file nothing, and G-W13 would not look at it."""
        rv, _ = R.read(rec.doc.body)
        if rec.doc.get("review") and rv is not None and rv.residuals:
            raise Refusal(
                f"{rec.id}'s design review lists {len(rv.residuals)} residual risks, so removing `review` would skip filing them on close",
                f"close it to file them, or first take the residual lines out of `## {R.SECTION}` with `task section {rec.id} \"{R.SECTION}\" \"<text>\"`",
            )

    def _review_triggers(self, values: list[str]) -> None:
        allowed = self.w.review_triggers
        bad = [str(v) for v in values if str(v) not in allowed]
        if bad:
            raise Refusal(f"review trigger {bad[0]!r} is not configured", f"use one of {_one(allowed)} (`review_triggers` in [working] of context.toml)")

    def _file_residuals(self, rec: Record, session: str, actor: str, stated: list[R.Risk] | None = None) -> list[str]:
        """Inside the close's lock: append the review's residuals, and those the close states
        (``stated``, CE-120), to the register, creating it on first use (idempotent)."""
        rv = R.Review()
        if rec.doc.get("review"):
            rv, probs = R.check(rec.doc.body)
            if probs:
                raise Refusal(f"{rec.id}'s design review is not ready, so its residuals cannot be filed: {'; '.join(probs)}", f"fix `## {R.SECTION}` with `task section {rec.id} \"{R.SECTION}\" \"<text>\"`, then close")
        rv = R.Review(affects=rv.affects, risks=[*rv.residuals, *(stated or [])])
        if not rv.residuals:
            return []
        if not self.w.register:
            raise Refusal(f"{rec.id} has {len(rv.residuals)} residual risks and no register is configured", "set `register = \"<repo-relative path>\"` in [working] of context.toml (FRAMEWORK §10: docs/invariants.md)")
        path = self.root / self.w.register
        text = path.read_bytes().decode("utf-8") if path.exists() else None
        floor, logged = self._register_issued()
        new, added = R.append(text, rv, rec.id, session, floor=floor, logged=logged)
        if added:
            path.parent.mkdir(parents=True, exist_ok=True)
            self.store.write_text(path, new)
            self.store.log("register.append", rec.id, path, session, actor, added)
        return added

    def _register_issued(self) -> tuple[int, str]:
        """The highest number any `register.append` op has handed out, whatever its prefix, so an
        entry deleted from the register does not give its number to another risk (§7.4: never
        reused); and the prefix of the last id handed out, which a register made again takes
        (DEC-233). (0, "") when none was."""
        log = self.root / self.store.config.oplog
        if not log.exists():
            return 0, ""
        top, last = 0, ""
        for ln in log.read_bytes().decode("utf-8").splitlines():
            if '"register.append"' not in ln:
                continue
            try:
                entry = json.loads(ln)
            except ValueError:
                continue
            if entry.get("op") == "register.append":
                for f in entry.get("fields") or []:
                    if re.fullmatch(r"[A-Z]+-\d+", str(f)):
                        last, _, num = str(f).rpartition("-")
                        top = max(top, int(num))
        return top, last

    def register_show(self, engine: bool = False) -> str:
        """The register's entries: this repo's, or with ``engine`` the one shipped in the package.
        A configured register no residual has been filed in yet is empty, not an error (CE-120:
        the file is created by the first `task close` that files one)."""
        if engine:
            path, where = R.packaged(), f"engine {__version__}"
        else:
            if not self.w.register:
                raise Refusal("[working] has no `register` path", "set `register = \"<repo-relative path>\"` in [working], or pass --engine for the engine's own")
            path, where = self.root / self.w.register, self.w.register
        if not path.exists():
            if not engine:
                return f"register {where}: 0 residual risks (no file yet: the first `task close` that files a residual, from a design review or `--residual`, creates it)"
            raise Refusal(f"no register at {path}", "reinstall the engine: its REGISTER.md is package data")
        return R.summary(path.read_bytes().decode("utf-8"), where)

    def register_retire(self, rid: str, why: str = "", into: str = "", *, session: str, actor: str) -> str:
        """CE-196: retire a register entry in place (FRAMEWORK §7.4: an id is never reused, so it
        is never deleted): its heading gains ``(retired <session>: <why>)`` and its block a last
        ``retired:`` line (``review.py::retire``, INV-97's hand form). With ``into`` it is merged
        into that live entry, which gains or extends one ``merged:`` line, and the reason reads
        ``merged into <into>[, <why>]``. Final: an entry already retired is refused. Not a
        milestone (DEC-257): the next commit carries it."""
        self._check(session, actor)
        if not self.w.register:
            raise Refusal("[working] has no `register` path", "set `register = \"<repo-relative path>\"` in [working] of context.toml; the engine's own register is retired in the engine's repo")
        why = why.strip()
        if any(c in why for c in "\r\n()"):
            raise Refusal(f"the reason {why[:60]!r} holds a line break or a round bracket", "give it as one line without brackets, e.g. `a duplicate of INV-95, DEC-162`: the heading's `(retired <session>: <why>)` is read by its brackets")
        if not why and not into:
            raise Refusal(f"retiring {rid} gives no reason", f"pass `--why \"<why it is no longer live, e.g. a duplicate of INV-95, DEC-162>\"`, or `--into <id>` to merge it into a live entry")
        path, rel = self.root / self.w.register, self.w.register
        listed = "`context-engine register show` lists its entries"
        with self.store.lock():
            if not path.exists():
                raise Refusal(f"{rid} is not in {rel}: it has no file yet", "the first `task close` that files a residual creates it")
            text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
            es = {e.id: e for e in R.entries(text)}
            e = es.get(rid)
            if e is None:
                raise Refusal(f"{rid} is not in {rel}", listed)
            if e.retired or e.marked:
                raise Refusal(f"{rid} is already retired ({e.fields.get('retired') or e.head})", "a retirement is final: there is nothing to do")
            if into:
                t = es.get(into)
                if into == rid:
                    raise Refusal(f"{rid} cannot be merged into itself", "name the live entry it is merged into, or retire it with --why alone")
                if t is None:
                    raise Refusal(f"{into}, the entry to merge {rid} into, is not in {rel}", listed)
                if t.retired or t.marked:
                    raise Refusal(f"{into} is retired, so {rid} cannot be merged into it", f"merge it into a live entry ({listed}, the retired ones marked), or retire it with --why alone")
            note = (f"merged into {into}" + (f", {why}" if why else "")) if into else why
            self.store.write_text(path, R.retire(text, rid, note, session, actor, into))
            self.store.log("register.retire", rid, path, session, actor, ["retired"])
            if into:
                self.store.log("register.retire", into, path, session, actor, ["merged"])
        return f"{rid}: retired in {rel} ({note}); kept so its id is never reused"

    def _engine_register_line(self) -> str | None:
        """Orient's pointer at the engine's register, in a repo that is not the engine's own.

        It never reads the file (only stats it), so orient does not depend on the register's content
        and the register can stay outside the `code` gate scope (CE-297)."""
        pkg = R.packaged()
        if not pkg.exists():
            return None
        if self.w.register and (self.root / self.w.register).resolve() == pkg.resolve():
            return None
        return f"Engine register ({__version__}): `context-engine register show --engine`"

    def lint_review(self) -> list[Failure]:
        """G-W12: an open NOW item above the threshold has a valid design review. G-W13: every
        closed reviewed item's residuals are in the register, and every entry is well-formed."""
        out: list[Failure] = []
        reviewed = [r for r in self.board_heads() if r.doc.get("review")]
        reg = (self.root / self.w.register) if self.w.register else None
        text = reg.read_bytes().decode("utf-8") if reg is not None and reg.exists() else ""
        es = R.entries(text)
        have = {R.key(e.source, e.risk) for e in es}
        for h in reviewed:
            rel = h.path.relative_to(self.root).as_posix()
            if h.doc.get("state") == "open" and h.doc.get("pri") == "NOW":
                _, probs = R.check(self.store.get(h.id).doc.body)
                if probs:
                    out.append(Failure("G-W12", rel, f"{h.id} is at NOW above the review threshold, and its design review is not ready: {probs[0]}", f"fix `## {R.SECTION}` (template: docs/runbooks/manual-mode/task-promote.md), or demote it"))
            elif h.doc.get("state") == "closed":
                rv, _ = R.read(self.store.get(h.id).doc.body)
                missing = [r.text for r in (rv.residuals if rv else []) if R.key(h.id, r.text) not in have]
                if missing:
                    where = self.w.register or "no register configured"
                    out.append(Failure("G-W13", rel, f"{h.id} is closed but {len(missing)} of its residuals are not in the register ({where}): {missing[0][:60]!r}", "copy each into the register as its next id (docs/runbooks/manual-mode/task-close.md)"))
        for p in R.entry_problems(es):
            if "retired" in p:  # the heading's marker and the `retired:` line disagree (CE-196)
                out.append(Failure("G-W13", self.w.register, p, "a retired entry carries both: `## <id>: (retired <session>: <why>) <risk>` and a last `- **retired:** session <session> (<actor>): <why>; kept so its id is never reused` line; a live one carries neither (docs/runbooks/manual-mode/register-retire.md)"))
                continue
            out.append(Failure("G-W13", self.w.register, p, "give every entry `affects`, `why not eliminated`, `control` and `from` lines and its own id, one number each"))
        return out

    def _answered_remedy(self, rid: str, answered: Any) -> str:
        """`answered_remedy` for the decision that stands now: follow `superseded_by` from the
        owner's answer, so a remedy never says to supersede a decision already superseded. A
        one-off grant (CE-190) has no decision: ``grant_remedy``."""
        if _is_grant(answered):
            return grant_remedy(rid)
        was = dec = _answered_by(answered)
        seen = {dec}
        while True:
            try:
                later = D.superseded_ids(self.store.get(dec).doc.get("superseded_by"))
            except (Refusal, OSError, UnicodeDecodeError):  # missing or unreadable: name what `answered:` says
                break
            if not later or str(later[-1]) in seen:
                break
            dec = str(later[-1])
            seen.add(dec)
        return answered_remedy(rid, dec, was)

    def reopen(self, rid: str, msg: str, *, session: str, actor: str) -> str:
        self._check(session, actor)
        if not msg or not msg.strip():
            raise Refusal(f"reopening {rid} without a message", "say why it is open again")
        self._no_scratch([("reopen's message", msg)])

        def check(rec: Record) -> None:
            if rec.doc.get("state") != "closed":
                raise Refusal(f"{rid} is not closed", "nothing to reopen")
            answered = rec.doc.get("answered")
            if self.w.question and rec.kind.name == self.w.question and answered:
                # CE-31: refuse, never clear `answered:` (that would orphan the decision whose
                # `answers:` names this question). A question closed without an answer (a
                # pre-CE-20 `task close`, audit A20) carries no `answered:` and may reopen.
                raise Refusal(f"{rid} was answered by the owner, and an answered question never reopens (FRAMEWORK §5.3)", self._answered_remedy(rid, answered))
            if self.w.question and rec.kind.name == self.w.question and rec.doc.get("agent_decided"):
                # CE-218: reopening would leave an open question beside the live PROVISIONAL decision that closed it
                raise Refusal(f"{rid} was decided by the agent as {_decided_by(rec.doc.get('agent_decided'))}, and a decided question never reopens (FRAMEWORK §5.3)",
                              f"overturn it with `ask answer {rid} --file <words.md> --title \"<title>\"`, or confirm it with `decision accept {_decided_by(rec.doc.get('agent_decided'))}`")
            try:  # CE-103: a closed task is not read by G-I1, so it may lack goals; open, it is read
                self._task_goal_check(rec.kind.name, D.as_list(rec.doc.get("goals")))
            except Refusal as r:
                raise Refusal(f"reopening {rid} would leave an open task G-I1 fails: {r.message}",
                              f"name the charter goals it serves first, as the charter spells them, `task set {rid} --set goals=[GOAL-n,...]` (a closed task takes it), then reopen it") from None

        self._board_set(rid, {"state": "open", "closed": None, "moved": session}, session=session, actor=actor, unset=("status",), check=check, body=self._log_line(session, actor, f"reopened: {msg.strip()}"), op="reopen")
        return f"{rid}: reopened"

    # -- housekeeping: closes on recorded evidence, `last_asked` from receipts (FRAMEWORK §6.11, CE-6)

    def _closes_trailers(self, sha: str) -> list[str] | None:
        """The ids in commit ``sha``'s ``Closes:`` trailers, as git parses them (only the
        message's last paragraph is trailers), or None when git cannot show the commit."""
        out = L._git(self.root, "log", "-1", f"--format={CLOSES_TRAILERS}", sha, "--")
        if out is None:
            return None
        return [x.strip() for x in out.replace("\n", ",").split(",") if x.strip()]

    def _ledger_evidence(self, rec: Record, key: str) -> str:
        """The close message when session ``key``'s ledger entry is evidence that ``rec`` is done:
        it exists, is not a stub, its `rows:` line says the item closed, and the item's log shows
        no reopen since (no close from that session, no reopen from a later one). Refuses
        otherwise, naming which."""
        rid = rec.id
        entry = self.read_ledger().get(key)
        if entry is None or entry.kind == "open" or not L.closed_in_rows(entry.field("rows") or "", rid):
            raise Refusal(f"the ledger has no finished entry {key} whose `rows:` names {rid} closed",
                          f"housekeeping closes only on that evidence; close it as this session's own judgement with `task close {rid} -m \"<why>\"`")
        outweighed = G.ledger_close_outweighed(rec.doc.body, rid, key)
        if outweighed:
            raise Refusal(outweighed, f"a reopen outweighs the old ledger rows: close it with `task close {rid}` when it is done again")
        return f"closed in session {key} (its ledger entry's rows name it closed)"

    def _commit_evidence(self, rec: Record, commit: str) -> str:
        """The close message when ``commit`` is evidence that ``rec`` is done: it is in HEAD's
        history, git reads `Closes: <id>` in its trailers, the item was not already closed in
        that commit's own tree (an engine close commit, whose close is done), and the item's log
        does not cite it yet (the item was reopened after a close on it, or a comment named it:
        either way it is not new). Refuses otherwise, naming which."""
        rid = rec.id
        full = (L._git(self.root, "rev-parse", "--verify", "-q", f"{commit}^{{commit}}") or "").strip()
        if not full:
            raise Refusal(f"git knows no commit {commit!r}", f"name a commit in this repo's history that carries `Closes: {rid}` (`git log --grep \"Closes: {rid}\"`)")
        short = full[:7]
        if L._git(self.root, "merge-base", "--is-ancestor", full, "HEAD") is None:
            raise Refusal(f"{short} is not in HEAD's history", "close only on a commit that is in this branch's history")
        if rid not in (self._closes_trailers(full) or []):
            raise Refusal(f"{short} does not carry `Closes: {rid}` as a trailer (git reads trailers only from a message's last paragraph)",
                          f"housekeeping closes only on that evidence; close it as this session's own judgement with `task close {rid} -m \"<why>\"`")
        rel = rec.path.relative_to(self.root).as_posix()
        then = L._git(self.root, "show", f"{full}:./{rel}")
        if then is None:
            raise Refusal(f"{rid} is not in {short}'s tree ({rel})", f"a commit made before {rid} existed is no evidence that it is done")
        if okf.parse(then).get("state") == "closed":
            raise Refusal(f"{rid} was already closed in {short} (its close commit), and has been reopened since", f"a reopen outweighs the old trailer: close it with `task close {rid}` when it is done again")
        if any(full.startswith(m) for m in L.SHA_RE.findall(rec.doc.body)):
            raise Refusal(f"{rid}'s log already cites {short}, so it is not new evidence (a close on it was reopened since, or a comment named it)", f"close it with `task close {rid}` as this session's own judgement when it is done")
        return f"done in {short} (its `Closes: {rid}` trailer, checked in git)"

    def hk_close(self, rid: str = "", commit: str = "", *, ledger: str = "", scan: bool = False, session: str, actor: str) -> str:
        """Housekeeping's close (FRAMEWORK §6.11, G-W9, AC-20, DEC-129): close an open board item only on
        recorded evidence, mechanical, its message citing the evidence. The evidence is a commit
        in HEAD's history whose `Closes:` trailer names the item (a commit made outside the engine
        that finished it, §6.10 item 1), checked in git, never on the caller's word; or a session's
        ledger entry whose `rows:` names the item closed. ``scan`` closes every open task some
        commit's trailer names, and lists each one that evidence could not close, with why.

        Not checked: whether the work is really done (the trailer is someone's recorded word that
        it is); an owner question (it closes only on the owner's answer, and a scan skips it)."""
        self._check(session, actor)
        if scan:
            if rid or commit or ledger:
                raise Refusal("--scan with an item or evidence", "`hk close --scan` alone, or `hk close <id> --commit <sha>` (or `--ledger <key>`)")
            acts, skipped = self._hk_close_scan(session=session, actor=actor)
            lines = [line for _, line in acts] + skipped
            return "\n".join(lines) if lines else "no open task is named by a `Closes:` trailer in HEAD's history"
        if not rid or bool(commit) == bool(ledger):
            raise Refusal("name the item and exactly one piece of evidence", "`hk close <id> --commit <sha>` (a commit carrying `Closes: <id>`) or `hk close <id> --ledger <key>` (a session whose rows name it closed); `hk close --scan` for every trailer")
        rec = self.store.get(rid)
        if commit:
            msg = self._commit_evidence(rec, commit)
        else:
            msg = self._ledger_evidence(rec, ledger)
        return self.close(rid, msg, session=session, actor=actor, mechanical=True)

    def _hk_close_scan(self, *, session: str, actor: str, dry: bool = False) -> tuple[list[tuple[str, str]], list[str]]:
        """`hk close --scan` as housekeeping's plan and its run: each open task a `Closes:` trailer
        in HEAD's history names, unless its `not_before` is still to come, closed on its newest commit that is evidence
        (``_commit_evidence``), and each one no commit could close, with why. With ``dry``, the
        plan alone: the evidence is checked, nothing is written.

        Not checked, with ``dry``: a close that the evidence allows but `close` itself would refuse
        (a plan not frozen, a kill bar's verdict owed, a hazard row's unstated resolution), which the run then lists as not closed."""
        rows = L.log_rows(self.root, ("%H", CLOSES_TRAILERS), "-F", "--grep=Closes:", "HEAD")
        if rows is None:
            raise Refusal("git cannot read this repo's history", "run it in a git checkout with at least one commit")
        open_tasks = {r.id for r in self._open_board() if not (self.w.question and r.kind.name == self.w.question)}
        named: dict[str, list[str]] = {}
        for sha, ids in rows:
            for i in (x.strip() for x in ids.replace("\n", ",").split(",")):
                if i in open_tasks:
                    named.setdefault(i, []).append(sha)  # newest first
        done: list[tuple[str, str]] = []
        skipped: list[str] = []
        for i, shas in named.items():
            why = ""
            rec = self.store.get(i)
            if until := self._held_until(rec.doc):  # CE-394: before the evidence, so the dry plan says it too
                skipped.append(f"{i}: not closed (held until {until})")
                continue
            for sha in shas:
                try:
                    msg = self._commit_evidence(rec, sha)
                    done.append((f"hk close {i}", f"{i}: would close ({msg})" if dry else self.close(i, msg, session=session, actor=actor, mechanical=True)))
                    break
                except Refusal as r:
                    why = r.message
            else:
                skipped.append(f"{i}: not closed ({why})")
        return done, skipped

    def _hk_gitkeep(self, *, session: str, actor: str, dry: bool = False) -> tuple[list[tuple[str, str]], list[str]]:
        """The close's `.gitkeep` sweep (CE-357): removes the empty, committed `.gitkeep` of a
        directory `init` made, once HEAD holds another file under it that is still on disk, so no
        checkout loses the directory and git can restore what went.

        Not checked: a directory the config maps elsewhere; a `.gitkeep` with text in it."""
        tracked = (L._git(self.root, "ls-tree", "-r", "-z", "--name-only", "HEAD", "--", *K.KEEP) or "").split("\0")
        done: list[tuple[str, str]] = []
        for d in K.KEEP:
            rel = f"{d}/.gitkeep"
            keep = self.root / rel
            if rel not in tracked or not keep.is_file() or keep.stat().st_size:
                continue
            if not any(p != rel and p.startswith(f"{d}/") and (self.root / p).is_file() for p in tracked):
                continue
            if not dry:
                keep.unlink()
                self.store.log("hk.gitkeep", rel, keep, session, actor, ["removed"], True)
            done.append((f"hk gitkeep {rel}", f"{rel}: {'would be removed' if dry else 'removed'}, since {d}/ holds other files"))
        return done, []

    def stamp_asked(self, *, session: str, actor: str) -> str:
        """Housekeeping (FRAMEWORK §6.11 tier 0, CE-6, DEC-130): stamp each open question's `last_asked`
        with the newest finished ledger entry whose `asked` receipt opens with its id (`ledger.py::asked_ids`,
        CE-266: `none raised: ASK-30 still to be raised` names none), where that is newer
        than the stamp it has (an `asked:` receipt written by hand, or given to `session close
        --asked` without `ask raised`). Each write is mechanical, and its op line records the
        stamped key under `as`, which G-W7 checks the field against.

        Not checked: whether the question really was raised in that session (the receipt is that
        session's word); open stubs (a live session's `ask raised` stamps as it goes)."""
        self._check(session, actor)
        done = [line for _, line in self._hk_stamp(session=session, actor=actor)[0]]
        return "\n".join(done) if done else "no open question is named by an `asked` receipt newer than its `last_asked`"

    def _hk_stamp(self, *, session: str, actor: str, dry: bool = False) -> tuple[list[tuple[str, str]], list[str]]:
        """`hk stamp` as housekeeping's plan and its run; with ``dry``, the plan alone."""
        role = self._role("question")
        newest: dict[str, str] = {}
        for e in self.read_ledger().entries:
            if e.kind == "open":
                continue
            for q in L.asked_ids(e.receipt("asked")) + L.asked_ids(e.field("asked")):
                if q not in newest or key_order(e.key) > key_order(newest[q]):
                    newest[q] = e.key
        done = []
        for r in self._open_board():
            k = newest.get(r.id)
            if r.kind.name != role or k is None:
                continue
            cur = str(r.doc.get("last_asked") or "")
            if cur and key_order(cur) >= key_order(k):
                continue
            if not dry:
                self._board_set(r.id, {"last_asked": k}, session=session, actor=actor, mechanical=True, op="hk.stamp_asked", as_={"last_asked": k})
            done.append((f"hk stamp {r.id}", f"{r.id}: last_asked {k} (was {cur or 'empty'})"))
        return done, []

    # -- hk comment: commits become dated task comments (FRAMEWORK §6.11, CE-6, DEC-137) --------

    @staticmethod
    def leading_ids(subject: str) -> list[str]:
        """The ids a commit title leads with (DEC-22: `CE-n: what changed`, `CE-a, CE-b: ...`): the
        comma-separated ids before its first colon, or none when anything else is there."""
        head, colon, _ = subject.partition(":")
        parts = [p.strip() for p in head.split(",")]
        return parts if colon and parts and all(re.fullmatch(r"[A-Z]+-\d+", p) for p in parts) else []

    def _comment_problem(self, rec: Record, full: str, closes: list[str], text: str, *, session: str, actor: str) -> str:
        """Why housekeeping may not comment ``text`` about commit ``full`` on ``rec``, or ''."""
        rid, short = rec.id, full[:7]
        if self.w.question and rec.kind.name == self.w.question:
            return f"{rid} is an owner question: housekeeping comments only on tasks"
        if rec.kind.name not in self._board():
            return f"{rid} is a {rec.kind.name}, not a task: housekeeping comments only on tasks"
        if rec.doc.get("state") != "open":
            return f"{rid} is closed"
        if rid in closes:
            return f"{short} carries `Closes: {rid}`: left for hk close (`hk close {rid} --commit {short}`)"
        body = self.store.read(rec.path).body
        if any(full.startswith(m) for m in L.SHA_RE.findall(body)):
            return f"{rid}'s log already cites {short}"
        raw = rec.path.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")
        old = body.replace("\r\n", "\n")
        new = self._log_line(session, actor, text)(old)
        try:
            self._refuse_prose(rec.path, (raw[: len(raw) - len(old)] if raw.endswith(old) else "") + new, f"the comment on {rid}")
        except Refusal as r:
            return f"refused prose: {r.message}"
        return ""

    def _commit_facts(self, commit: str) -> tuple[str, str, list[str], bool]:
        """(full hash, subject, the ids its `Closes:` trailers name, whether it has a `Session:`
        line) of ``commit``, refusing one git does not know or that is not in HEAD's history."""
        full = (L._git(self.root, "rev-parse", "--verify", "-q", f"{commit}^{{commit}}") or "").strip()
        if not full:
            raise Refusal(f"git knows no commit {commit!r}", "name a commit in this repo's history (`git log --oneline`)")
        if L._git(self.root, "merge-base", "--is-ancestor", full, "HEAD") is None:
            raise Refusal(f"{full[:7]} is not in HEAD's history", "comment only on a commit that is in this branch's history")
        subject, closes, msg = (L.log_rows(self.root, ("%s", CLOSES_TRAILERS, "%B"), "-1", full, "--") or [["", "", ""]])[0]
        return full, L.one_line(subject).strip(), [x.strip() for x in closes.replace("\n", ",").split(",") if x.strip()], bool(re.search(r"^Session:", msg, re.MULTILINE))

    def _hk_comment_range(self, session: str, since: str) -> tuple[str | None, str]:
        """``(baseline, end)`` a scan reads: ``since``..HEAD when given, else this session's
        foreign-commit range (``ledger.foreign_range``: after the newest start head of a session
        keyed before it, up to its own start head, CE-65), which partitions HEAD's history."""
        if since:
            full = (L._git(self.root, "rev-parse", "--verify", "-q", f"{since}^{{commit}}") or "").strip()
            if not full:
                raise Refusal(f"git knows no commit {since!r}", "pass `--since <rev>`, a commit in this repo's history")
            return full, "HEAD"
        led = self.read_ledger()
        if led.get(session) is None:
            raise Refusal(f"{session} has no ledger entry, so its range of commits is unknown", "pass `--since <rev>`: the scan then reads <rev>..HEAD")
        return L.foreign_range(self.root, led, session, self.w.ledger)

    def _records_only(self, full: str, subject: str) -> bool:
        """Whether a commit is the engine's own of records: it is titled as one, and changed only the op log
        and files its op lines name."""
        if not RECORDS.match(subject):
            return False
        log = self.store.config.oplog
        named = {log}
        for ln in (L._git(self.root, "show", "--format=", "--unified=0", full, "--", log) or "").splitlines():
            if ln.startswith("+{"):
                try:
                    named.update(C.op_paths(json.loads(ln[1:])))
                except ValueError:
                    return False
        files = L._git(self.root, "show", "--format=", "--name-only", "--relative", "-z", full) or ""
        return {f for f in files.strip("\n").split("\0") if f} <= named

    def hk_comment_plan(self, *, session: str, actor: str, since: str = "") -> tuple[list[tuple[str, str, str]], list[str]]:
        """What `hk comment --scan` would write, and what it skips: ``([(id, short sha, text)],
        [skip lines])``, oldest commit first. Writes nothing. Each commit in the range
        (``_hk_comment_range``) that carries a `Session:` line comments each open task its title
        leads with (``leading_ids``) as ``<short sha>: <subject>``, unless that task's log already
        cites it, its `Closes:` trailers name it (left for `hk close`), or the comment's prose is
        refused. A commit with no `Session:` line whose title leads with an open task's id is
        foreign: listed, and left to § Reconciling foreign commits (tier 1). A commit with a
        `Session:` line whose title names an open task other than among its leading ids gets a
        `tier 1:` skip line for that task (a judgement: `hk comment <id> --commit <sha> --text`),
        unless its `Closes:` names the task or the task's log already cites the hash; commit
        bodies are not read for ids (DEC-303)."""
        base, end = self._hk_comment_range(session, since)
        rows = L.log_rows(self.root, ("%H", "%s", CLOSES_TRAILERS, "%B"), "--reverse", f"{base}..{end}" if base else end)
        if rows is None:
            raise Refusal("git cannot read this repo's history", "run it in a git checkout with at least one commit")
        heads = {r.id: r for r in self.board_heads()}
        todo: list[tuple[str, str, str]] = []
        skipped: list[str] = []
        for full, subject, closes_raw, msg in rows:
            subject = L.one_line(subject).strip()
            lead = [i for i in self.leading_ids(subject) if i in heads]
            named = [i for i in dict.fromkeys(ID_RE.findall(subject)) if i in heads and i not in lead]
            if not lead and named and self._records_only(full, subject):
                continue  # it records words about the task; it did nothing for it (CE-363)
            if not lead and not named:
                continue
            if not re.search(r"^Session:", msg, re.MULTILINE):
                if lead:
                    skipped.append(f"{full[:7]}: foreign: reconcile (no `Session:` line; procedures § Reconciling foreign commits)")
                continue
            closes = [x.strip() for x in closes_raw.replace("\n", ",").split(",") if x.strip()]
            text = f"{full[:7]}: {subject}"
            for rid in dict.fromkeys(lead):
                rec = heads[rid]
                if rec.doc.get("state") != "open" or (self.w.question and rec.kind.name == self.w.question):
                    continue  # not a task housekeeping comments on: nothing to say
                why = self._comment_problem(rec, full, closes, text, session=session, actor=actor)
                if why:
                    skipped.append(f"{full[:7]} {rid}: skipped ({why})")
                else:
                    todo.append((rid, full[:7], text))
            for rid in named:  # tier 1's (FRAMEWORK §6.11): listed for a judgement, never written here
                rec = heads[rid]
                if rec.doc.get("state") != "open" or (self.w.question and rec.kind.name == self.w.question):
                    continue
                if rid in closes or any(full.startswith(m) for m in L.SHA_RE.findall(self.store.read(rec.path).body)):
                    continue  # left for hk close, or already in the log
                skipped.append(f"{full[:7]} {rid}: tier 1: the title names {rid} but does not lead with it "
                               f"(`hk comment {rid} --commit {full[:7]} --text \"<what it did for {rid}>\"`, or nothing): {_short(subject, 80)}")
        return todo, skipped

    def hk_comment(self, rid: str = "", commit: str = "", *, text: str = "", scan: bool = False, since: str = "", session: str, actor: str) -> str:
        """Housekeeping's comment (FRAMEWORK §6.11 tier 0, CE-6, DEC-137): a commit becomes a dated,
        mechanical comment on the task its title leads with (DEC-22), so the item's log shows its
        history without reading git. One item: ``rid`` and ``commit``, which must be in HEAD's
        history; with no ``text`` the comment is ``<short sha>: <subject>`` and the title must lead
        with ``rid``; a given ``text`` is tier 1's (a model wrote it), is logged as ``<short sha>:
        <text>`` unless it already cites a prefix of the hash (DEC-304), so the cited-hash check
        below sees it, and passes the same prose checks. Refused, each with its remedy: an owner question, a record that is not on the
        board, a closed item, a commit whose `Closes:` trailers name the item (`hk close` closes on
        it, and a log citing it would block that), and a hash the item's log already cites. ``scan`` comments every such commit in
        this session's range (``hk_comment_plan``) and lists what it skipped, a title that names an
        item other than by leading with its id among them, as a `tier 1:` line for a judgement.

        Not checked: a commit outside the range (a session that never scans leaves its range
        uncommented); whether a tier-1 text says what the commit did for the item (a model's
        judgement); an id named only in a commit's body."""
        self._check(session, actor)
        if scan:
            if rid or commit or text:
                raise Refusal("--scan with an item, a commit or a text", "`hk comment --scan [--since <rev>]` alone, or `hk comment <id> --commit <sha> [--text ...]`")
            acts, skipped = self._hk_comment_scan(session=session, actor=actor, since=since)
            lines = [line for _, line in acts] + skipped
            return "\n".join(lines) if lines else "no commit in this session's range leads with an open task's id"
        if since:
            raise Refusal("--since without --scan", "`hk comment --scan --since <rev>`, or `hk comment <id> --commit <sha>`")
        if not rid or not commit:
            raise Refusal("name the item and the commit", "`hk comment <id> --commit <sha> [--text ...]`, or `hk comment --scan`")
        rec = self.store.get(rid)
        full, subject, closes, _ = self._commit_facts(commit)
        if not text.strip():
            if rid not in self.leading_ids(subject):
                raise Refusal(f"{full[:7]}'s title does not lead with {rid} ({subject[:60]!r})",
                              f"a derived comment needs a title that leads with the id (`{rid}: ...`); with a judgement of your own, pass `--text`, or `task comment {rid}`")
            text = f"{full[:7]}: {subject}"
        text = text.strip()
        if not any(full.startswith(m) for m in L.SHA_RE.findall(text)):  # DEC-304: the cited-hash check then sees it
            text = f"{full[:7]}: {text}"
        why = self._comment_problem(rec, full, closes, text, session=session, actor=actor)
        if why:
            remedy = (f"close it on the commit: `hk close {rid} --commit {full[:7]}`" if "left for hk close" in why
                      else "nothing to do: it is already in the log" if "already cites" in why
                      else "fix the text and run it again" if why.startswith("refused prose")
                      else "comment only on an open task")
            raise Refusal(f"not commenting on {rid}: {why}", remedy)
        return self._hk_comment_write(rid, full[:7], text, session=session, actor=actor)

    def _hk_comment_scan(self, *, session: str, actor: str, dry: bool = False, since: str = "") -> tuple[list[tuple[str, str]], list[str]]:
        """`hk comment --scan` as housekeeping's plan and its run; with ``dry``, the plan alone."""
        todo, skipped = self.hk_comment_plan(session=session, actor=actor, since=since)
        return [(f"hk comment {r} {s}", f"{r}: would comment {_short(t, 100)}" if dry else self._hk_comment_write(r, s, t, session=session, actor=actor)) for r, s, t in todo], skipped

    def _hk_comment_write(self, rid: str, short: str, text: str, *, session: str, actor: str) -> str:
        self.comment(rid, text, session=session, actor=actor, mechanical=True)
        return f"{rid}: comment {_short(text, 100)}"

    def hk_reconcile(self, commits: list[str] | None = None, text: str = "", *, session: str, actor: str) -> str:
        """Write the `kind: foreign` ledger entry for foreign commits orient lists: every one, or
        those ``commits`` names (7 to 40 hex). The ledger is read again under the lock, so no
        commit is named by two entries (CE-322). Not a milestone: it goes with the next commit.

        Not checked: a hex word in a subject or ``text`` that starts like another commit's hash
        makes `ledger.reconciled` count that commit as named."""
        self._check(session, actor)
        found = [c for _, cs in self._foreign_found(session) for c in cs]
        picked = list(dict.fromkeys(found))
        if wanted := [h.strip().lower() for h in commits or []]:
            missing = [h for h in wanted if not re.fullmatch(r"[0-9a-f]{7,40}", h) or not any(c[0].startswith(h) for c in picked)]
            if missing:
                raise Refusal(f"{missing[0]!r} is no foreign commit this session owes",
                              "give 7 to 40 hex of a commit orient lists as foreign: one is absent when it is already reconciled, carries a `Session:` line, or is in another session's range")
            picked = [c for c in picked if any(c[0].startswith(h) for h in wanted)]
        text = " ".join(text.split())
        if text and len(picked) != 1:
            raise Refusal(f"`--text` says what one commit changed, and {len(picked)} are picked", "name one hash with it: `hk reconcile <sha> --text \"<what changed>\"`")
        if text:
            self._log_ids_known([("--text", text)], session)
            self._no_scratch([("--text", text)])
        path = self._path("ledger")
        with self.store.lock():
            led = self.read_ledger()
            named = L.reconciled(led)
            picked = [c for c in picked if not any(c[0].startswith(n) for n in named)]
            if not picked:
                return "no foreign commits to reconcile"
            b = self.banner()
            key = L.next_key(L.newest([*led.keys(), b.key if b else None]), self.today())
            shorts = [(L._git(self.root, "rev-parse", "--short=7", sha) or sha[:7]).strip() for sha, _, _ in picked]
            what = "; ".join(f"{short} {author}: {text or '`' + subject.replace('`', chr(39)) + '`'}" for short, (_, author, subject) in zip(shorts, picked))
            led.entries.insert(0, L.Entry(key, "foreign", L.render_foreign(key, what, session)))
            try:
                self._refuse_prose(path, led.render(), "this foreign entry")
            except Refusal as r:
                raise Refusal(r.message, f"{r.remedy}; where a commit's subject is what trips it, say it yourself: `hk reconcile <sha> --text \"<what changed>\"`") from None
            self.store.write_text(path, led.render())
            self.store.log("hk.reconcile", key, path, session, actor, ["kind"], mechanical=True)
        return (f"{key}: foreign entry for {len(shorts)} commit{'s' if len(shorts) != 1 else ''} ({', '.join(shorts)}); still yours: "
                "a task or a comment for what they made stale, and a record of any intent they state (procedures.md § Reconciling foreign commits)")

    def _hk_unlogged(self, *, session: str, actor: str, dry: bool = False) -> tuple[list[tuple[str, str]], list[str]]:
        """The records and criterion rows added in this session's commit range (``_hk_comment_range``)
        that no `new`, `import` or `criterion.new` op line creates, as notes; writes nothing, and with
        no baseline commit lists nothing. Ranges partition HEAD, so history is never listed (CE-234)."""
        base, end = self._hk_comment_range(session, "")
        if not base:
            return [], []
        logged = {str(op["id"]) for _, op in G._ops(self) if isinstance(op, dict) and op.get("op") in ("new", "import", "criterion.new") and op.get("id")}

        def records(rev: str) -> dict[str, str]:
            """id -> path of each record file at ``rev``."""
            found: dict[str, str] = {}
            for kind in self.store.config.kinds.values():
                dirs = [kind.dir, *kind.extra_dirs]
                for path in (L._git(self.root, "ls-tree", "-r", "-z", "--name-only", rev, "--", *dirs) or "").split("\0"):
                    rid = self.store._id_of(kind, Path(path)) if path.endswith(".md") else None
                    if rid:
                        found[rid] = path
            return found

        def rows(rev: str) -> set[str]:
            text = L._git(self.root, "show", f"{rev}:./{self.w.criteria}") if self.w.criteria else None
            return {r.id for r in G.criteria_rows((text or "").replace("\r\n", "\n"))[0]}

        try:
            before = records(base)
            added = [(rid, path) for rid, path in records(end).items() if rid not in before]
            added += [(cid, self.w.criteria) for cid in rows(end) - rows(base)]
        except UnicodeError:
            return [], []
        unlogged = sorted(((rid, path) for rid, path in added if rid not in logged), key=lambda x: G.key_order_id(x[0]))
        notes = [f"{rid} ({path}) was added with no op line that creates it: append the line by hand as "
                 "docs/runbooks/manual-mode/write-oplog.md says, with the session that wrote it" for rid, path in unlogged[:20]]
        if len(unlogged) > 20:
            notes.append(f"and {len(unlogged) - 20} more added with no op line")
        return [], notes

    # -- hk run: tier-0 housekeeping in one entry point (FRAMEWORK §6.11, CE-6, DEC-136) ----------

    def _hk_steps(self, phase: str) -> list[tuple[str, Callable[..., tuple[list[tuple[str, str]], list[str]]]]]:
        """The sub-operations `hk run <phase>` runs, in order (procedures § Housekeeping): each one
        `(name, fn)`, ``fn(session=, actor=, dry=)`` returning ``([(operation, line)], [notes])``."""
        if phase == "start":
            return [("session abandon --stale", self._hk_abandon_stale),
                    *([("hk stamp", self._hk_stamp)] if self.w.question else []),
                    ("hk comment --scan", self._hk_comment_scan),
                    ("unlogged records", self._hk_unlogged)]
        if phase == "close":
            return [("baton expire", self._hk_expire), ("hk close --scan", self._hk_close_scan), ("gitkeep", self._hk_gitkeep)]
        raise Refusal(f"no housekeeping phase {phase!r}", "`hk run start` (after `session start`) or `hk run close` (before `session close`)")

    def hk_run(self, phase: str, *, check: bool = False, anyway: bool = False, session: str, actor: str) -> str:
        """Tier-0 housekeeping in one call (FRAMEWORK §6.11, CE-6, DEC-136): `start`, after `session
        start`, runs `session abandon --stale`, `hk stamp` and `hk comment --scan`, then lists the records
        and criterion rows of the session's commit range that no op line creates; `close`, before
        `session close`, runs `baton expire`, `hk close --scan` and the `.gitkeep` sweep, which has no
        command of its own (no decision index since CE-185: none is stored). Each other one is what its command runs,
        with its actor (the caller's, else `process:housekeep`) and its marks (an abandon is not
        mechanical; the rest are). ``check`` lists the plan, one line per operation, and writes
        nothing; the run lists what it did, the same way. Then the rows of procedures §
        Housekeeping that `hk run` does not do, and last G-W10's count: the operations it made and
        the op log lines it added (no model is called, so no tokens). Where `[housekeeping]
        max_writes` is set, a run whose plan makes more operations refuses before any write,
        unless ``anyway`` (the owner's word). The run is one batch, so it commits once, at its
        end, when one of its writes is a milestone (an abandon, a close: DEC-36); otherwise its
        writes go with the session's next commit.

        Not checked, with ``check``: what a sub-operation's write would refuse once its evidence
        is checked (`hk close` on a plan that is not frozen); and, between the plan and the run,
        another session's write (the run takes the lock; the plan is a read)."""
        self._check(session, actor)
        steps = self._hk_steps(phase)
        cap = self.store.config.housekeeping.max_writes
        log = self.root / self.store.config.oplog

        def lines() -> int:
            return log.read_bytes().count(b"\n") if log.is_file() else 0

        out = [f"hk run {phase}{' --check' if check else ''}:"]
        with self.store.batch():
            if cap and not check and not anyway:  # G-W10: the plan is counted before any write
                planned = sum(len(fn(session=session, actor=actor, dry=True)[0]) for _, fn in steps)
                if planned > cap:
                    raise Refusal(f"hk run {phase} would make {planned} writes, cap {cap} (`[housekeeping] max_writes`, G-W10)",
                                  f"show the owner the plan (`hk run {phase} --check`); on the owner's word, `hk run {phase} --anyway`; or raise `[housekeeping] max_writes`")
            before = lines()
            made = 0
            for name, fn in steps:
                acts, notes = fn(session=session, actor=actor, dry=check)
                made += len(acts)
                out.append(f"- {name}: {len(acts)} operation{'s' if len(acts) != 1 else ''}" + ("" if acts else " (nothing owed)"))
                out += [f"  - {op}: {line}" for op, line in acts]
                out += [f"  - not done: {n}" for n in notes]
            added = lines() - before
        if left := self._hk_left(phase, session):
            out.append(f"not done by hk run (do these rows of procedures § Housekeeping yourself): {'; '.join(left)}")
        w = f"{made} write{'s' if made != 1 else ''}"
        if check:
            out.append(f"hk run {phase} --check: {w} planned" + (f", cap {cap}" if cap else "") + "; nothing written; no model (0 tokens)")
        else:
            out.append(f"hk run {phase}: {w}, {added} op log line{'s' if added != 1 else ''}; no model (0 tokens)")
        return "\n".join(out)

    def _hk_left(self, phase: str, session: str) -> list[str]:
        """The rows of procedures § Housekeeping that `hk run` leaves to the session and that are
        owed now (CE-358): at `start`, foreign commits and an open pause record; at `close`,
        append-only records not stamped.

        Not checked: whether a pause record's paths are all committed yet."""
        if phase == "start":
            left = ["foreign commits (hk reconcile, then § Reconciling foreign commits)"] if self.foreign_lines(session) else []
            if any(r.kind.name == self.w.pause for r in self._carried()):
                left.append("a pause record whose paths are all committed (`pause resume <id>`)")
            return left
        ids = [r.id for name, k in self.store.config.kinds.items() if k.mode == "append-only" for r in self.store.records(name, []) if not r.doc.get("body_sha")]
        return [f"stamp {D.compact_ids(ids)} (record stamp), once their text is final"] if ids else []

    def housekeeping_owed(self) -> list[str]:
        """Orient's keyless "Housekeeping owed" lines (DEC-136): every stale `kind: open` stub, the
        caller's own included (orient from the SessionStart hook holds no key), and every open
        question an `asked` receipt opens with more newly than its `last_asked`. Cheap: no commit
        range and no `Closes:` scan, which need a key and git. [] when nothing is owed."""
        out = []
        stale = self.stale_stubs(None)
        if stale:
            keys = ", ".join(k for k, *_ in stale)
            out.append(f"- {len(stale)} stale stub{'s' if len(stale) != 1 else ''} ({keys}; if one is yours, `session touch`)")
        if self.w.question:
            stamps = [op.split()[-1] for op, _ in self._hk_stamp(session="", actor="", dry=True)[0]]
            if stamps:
                out.append(f"- {len(stamps)} unstamped asked receipt{'s' if len(stamps) != 1 else ''} ({', '.join(stamps)})")
        return out + ["run `hk run start`"] if out else []

    def section(self, rid: str, name: str, text: str, *, session: str, actor: str) -> str:
        """Replace one named body section (`section.set`, FRAMEWORK §8.0.2). Refused: a citation the
        new text adds that lint G-D3 would fail (``guards.added_refs``, CE-213; a `file::symbol` by
        ``guards.board_code_refs``, CE-307), unless G-D3 is off or the item is closed (lint skips it)."""
        self._check(session, actor)
        if name == "Log":
            raise Refusal("## Log is appended to, never replaced", "use `comment`")
        if name == OWNER_WORDS and self.w.question and self.store.config.kind_for_id(rid).name == self.w.question:  # CE-208
            raise Refusal(f"`## {OWNER_WORDS}` on a question holds the owner's words, which only `ask comment` appends, and they are never replaced",
                          f"record more words with `ask comment {rid}`; a note of yours goes in `task comment {rid}`")
        if name == GRANT and self.w.question and self.store.config.kind_for_id(rid).name == self.w.question:  # CE-190
            raise Refusal(f"`## {GRANT}` on a question holds the owner's words of a one-off permission, which only `ask answer --grant` writes, and they are never edited",
                          f"a note goes in `task comment {rid}`; a new grant is a new question (`ask new ... --answered-file <words.md> --grant`)")

        def check(rec: Record) -> None:
            had = G.scratch_cites(okf.get_section(rec.doc.body, name) or "")  # CE-370: only what this write adds
            self._no_scratch([(f"`## {name}` of {rid}", " ".join(p for p in G.scratch_cites(text) if p not in had))])
            if name == KILL_BAR and rec.doc.get("state") == "closed":  # CE-108: the bar was judged at close
                raise Refusal(f"{rid} is closed, and its `## {KILL_BAR}` was judged by its close's verdict", f"a bar is not rewritten after its verdict: `task comment {rid}` with the correction, or reopen it and run again")
            after = okf.set_section(rec.doc.body, name, text)
            self._review_ready_at_now(rec, after, rec.doc.get("review"))
            if "G-D3" not in self.store.config.guards.off and rec.doc.get("status") != "deprecated":  # CE-213; lint skips a closed item
                self._board_cites_refuse(f"`## {name}` of {rid}", G.added_refs(self, rec.doc.body, after, self._cite_allow(session)))
                at = self.store._rel(rec.path)
                self._board_cites_refuse(f"`## {name}` of {rid}", G.fresh(G.board_code_refs(self, at, rec.doc.body), G.board_code_refs(self, at, after)), BOARD_CODE_REMEDY)

        self._board_set(rid, {}, session=session, actor=actor, body=lambda b: okf.set_section(b, name, text), check=check, op="section")
        return f"{rid}: ## {name} replaced"

    def list(self, *, state: str | None = "open", pri: str | None = None, label: str | None = None, kinds: tuple[str, ...] | None = None) -> list[str]:
        """One line per record, read from frontmatter only, sorted by tier then id (AC-13)."""
        tiers = list(self.store.config.kind(self._board()[0]).enums.get("pri", ())) or ["NOW", "NEXT", "LATER", "SOMEDAY"]
        rows = []
        heads = {r.id: r for r in self.board_heads()}
        for r in self.board_heads(kinds):
            d = r.doc
            if state and d.get("state") != state:
                continue
            if pri and d.get("pri") != pri:
                continue
            if label and label.strip().lower() not in (x.strip().lower() for x in D.as_list(d.get("labels"))):
                continue
            rows.append(r)
        rows.sort(key=lambda r: (tiers.index(r.doc.get("pri")) if r.doc.get("pri") in tiers else len(tiers), r.kind.prefix, int(r.id.rsplit("-", 1)[1])))
        out = []
        for r in rows:
            deps = self._open_deps(r, heads)
            line = f"{str(r.doc.get('pri')):<7} {r.id:<7} {r.doc.get('title')}"
            if r.doc.get("state") != "open":
                line += f"  ({r.doc.get('state')} {r.doc.get('closed') or ''})".rstrip()
            if labels := D.as_list(r.doc.get("labels")):
                line += f"  [{', '.join(labels)}]"
            if r.doc.get("state") == "open" and r.doc.get(NOT_BEFORE) is not None:
                line += f"  [not before {r.doc.get(NOT_BEFORE)}]"
            out.append(line + (f"  [deps: {', '.join(map(str, deps))}]" if deps else ""))
        return out

    def show(self, rid: str, section: str | None = None, head: int = SHOW_LOG_HEAD) -> str:
        rid, alias = self.store.resolve(rid)
        rec = self.store.get(rid)
        d = rec.doc
        top = _resolved(alias, rid) + f"{rid} · {d.get('pri')} · {d.get('state')} · {d.get('title')}\n"
        if d.get(ALIASES):
            top += f"aliases: {', '.join(D.as_list(d.get(ALIASES)))}\n"
        if d.get("brief"):
            top += f"brief: {d.get('brief')}\n"
        if labels := D.as_list(d.get("labels")):
            top += f"labels: {', '.join(labels)}\n"
        if d.get("state") == "open" and d.get(NOT_BEFORE) is not None:
            top += f"{NOT_BEFORE}: {d.get(NOT_BEFORE)}\n"
        open_deps = self._open_deps(rec)
        if open_deps:
            top += f"deps: {', '.join(open_deps)}\n"
        closed_deps = [str(x) for x in D.as_list(d.get("deps")) if str(x) not in open_deps]
        if closed_deps:
            top += f"closed deps: {', '.join(closed_deps)}\n"
        if d.get("state") == "open" and (old := self._superseded_cites(rec)):
            top += f"superseded since: {', '.join(old)}\n"
        body = d.body.replace("\r\n", "\n")
        if section:
            text = okf.get_section(body, section)
            if text is None:
                raise Refusal(f"{rid} has no `## {section}`", "show the record without a section to see its headings")
            return top + f"\n## {section}\n\n{text}\n"
        log = okf.get_section(body, "Log")
        if log is not None:
            entries = re.split(r"\n(?=- )", log.strip()) if log.strip() else []
            shown = entries[::-1][: head or None]
            note = f"showing {len(shown)} of {len(entries)} log entries, newest first (head=0 for all)\n" if len(shown) < len(entries) else ""
            body = okf.set_section(body, "Log", (note + "\n".join(shown)) if entries else "")
        return top + body

    # -- owner questions (FRAMEWORK §5.3) -----------------------------------------------

    def ask_new(self, title: str, *, session: str, actor: str, pri: str = "NEXT", brief: str = "", body: str = "", blocks: list[str] | None = None, rid: str = "") -> Record:
        """File an open owner question. Its body states the three parts (FRAMEWORK §5.3, CE-44):
        context, two or more options, and a recommendation with its why (``guards.ask_problems``);
        a body that lacks one is refused before anything is written, and so is no body (the
        template, which only names the parts: DEC-104). G-W4 re-checks an open question's stored body, so
        it fails one filed another way (`task new --kind question`) or emptied by a later edit."""
        self._check(session, actor)
        extra: dict[str, Any] = {"last_asked": None}
        if blocks:
            extra["blocks"] = list(blocks)
        text = body if body.strip() else f"**Question:** {title}\n\n**Context:**\n\n**Why owner-only:**\n\n**Options:**\n\n**Recommendation:** <the option, and why in a line; or \"none (too costly): <why>\" or \"none (needs human judgement): <why>\" (FRAMEWORK §5.3)>\n\n**Blocks:** {_one(blocks or [])}\n\n## Log\n"
        if "G-W4" not in self.store.config.guards.off and (bad := G.ask_problems(text)):
            raise Refusal(f"the question {bad[0]}" + (f" (and {len(bad) - 1} more: {'; '.join(bad[1:])})" if len(bad) > 1 else "") + " (FRAMEWORK §5.3)",
                          G.ASK_REMEDY + "; write the body to a file and pass it with `--body-file`")
        return self.new(self._role("question"), title, session=session, actor=actor, pri=pri, brief=brief, body=text, extra=extra, rid=rid)

    @_waits
    def ask_answered(self, question: str, words: str, *, title: str, session: str, actor: str, pri: str = "NEXT", brief: str = "", body: str = "", blocks: list[str] | None = None, rid: str = "", ruling: str = "", ruled_by: str = "", grant: bool = False) -> str:
        """CE-111: file a question the owner already answered in chat (one put through a chat
        question tool, with no ask record behind it) and record the answer, in one milestone:
        the question as ``ask_new`` files it, then ``ask_answer`` on its id, so the decision is the
        one `ask answer` writes (``words`` verbatim, `actor: owner`, `answers:`; ``ruling`` and
        ``ruled_by`` for a delegated ruling). What ``ask_answer`` would refuse is refused before
        the question is written, so a refusal leaves nothing behind. The question is never open,
        so it takes no place in its tier (``capped=False``). The flags are DEC-99, the skipped cap
        DEC-100, and its exemption from the three-part body check DEC-101. With ``grant`` (CE-190),
        the answer is a one-off permission, as `ask answer --grant` records it: no decision, so no
        title, and ``_grant_check``'s refusals are met before the question is written.

        Not checked: that the words answer this question (only the caller saw the chat)."""
        self._check(session, actor)
        if not words.strip():
            raise Refusal("an answered question with no owner words", "pass the owner's answer verbatim with `--answered` (or `--answered-file`); a question still waiting on the owner takes none")
        if grant:
            self._grant_check(words, title, ruling, ruled_by, session)  # refuse before anything is written
        elif not title.strip():
            raise Refusal("an answered question with no decision title", "name the decision the answer makes with `--decision-title`, as `ask answer --title` does; for a one-off permission, which makes no decision, pass `--grant` instead")
        else:
            self._answer_decision("<the new question>", words, title, ruling, ruled_by, session, actor)  # refuse before anything is written
        extra: dict[str, Any] = {"last_asked": None}
        if blocks:
            extra["blocks"] = list(blocks)
        how = "ask new --answered --grant" if grant else "ask new --answered"
        text = body if body.strip() else f"**Question:** {question}\n\nAsked in chat and answered there, so it was never open on the board; recorded with `{how}`.\n\n**Blocks:** {_one(blocks or [])}\n\n## Log\n"
        rec = self.new(self._role("question"), question, session=session, actor=actor, pri=pri, brief=brief, body=text, extra=extra, rid=rid, capped=False)
        out = self.ask_answer(rec.id, words, title=title, ruling=ruling, ruled_by=ruled_by, grant=grant, session=session, actor=actor)
        if grant:
            return out.replace(f"{rec.id}: granted by the owner (", f"{rec.id}: filed as granted in chat (", 1)
        return out.replace(f"{rec.id}: answered", f"{rec.id}: filed as answered in chat, recorded", 1)

    def _grant_check(self, words: str, title: str, ruling: str, ruled_by: str, session: str) -> str:
        """The refusals of a one-off grant (CE-190, DEC-249), met before anything is written, or
        the words as the `## Grant` section quotes them (CRLF read as LF, outer whitespace
        stripped). ``ask_answered`` calls it too, before it writes its question."""
        if title.strip():
            raise Refusal("a grant with a decision title: a grant mints no decision",
                          "drop `--title` (`--decision-title` with `ask new --answered`); for an answer that makes a choice, drop `--grant` instead")
        if ruling.strip() or ruled_by.strip():
            raise Refusal("a grant with a ruling: a ruling made on the owner's delegation is a call, and a call is recorded as a decision",
                          "drop `--grant`, and record it with `--title`, `--ruling` and `--ruled-by`")
        text = words.replace("\r\n", "\n").strip()
        if not text:
            raise Refusal("a grant with no owner words", "pass the owner's words of permission verbatim (as the argument, or with `--file`)")
        if re.search(r"^## ", text, re.MULTILINE):
            raise Refusal("the owner's words hold a `## ` heading line, which would end the `## Grant` section and leave the words after it outside its hash",
                          "a grant's words hold no heading line; an answer that needs one is a decision: drop `--grant` and pass `--title`")
        if not self.w.ledger:
            raise Refusal("a grant, but [working] ledger names no ledger, and a grant's words are quoted in its session's close summary",
                          f"set [working] ledger in {CONFIG_NAME}, or record the answer as a decision with `--title`")
        stub = self.read_ledger().get(session)
        if stub is None or stub.kind != "open":
            raise Refusal(f"session {session} has no open ledger stub, where a grant writes its `granted:` line for the close to check",
                          "run `session start` first and pass its key")
        return text

    def _grant_words(self, rid: str) -> str | None:
        """The owner's words in ``rid``'s `## Grant` section, as ``GRANT_RE`` reads them, or None
        when the section is missing or not in the form `ask answer --grant` writes (CE-190)."""
        sec = okf.get_section(self.store.get(rid).doc.body, GRANT)
        m = GRANT_RE.fullmatch(sec) if sec is not None else None
        return m.group("words") if m and m.group("id") == rid else None

    def _answer_decision(self, rid: str, words: str, title: str, ruling: str, ruled_by: str, session: str, actor: str, *,
                         accept: bool = False, among: tuple[str, ...] = ()) -> tuple[dict[str, Any], str]:
        """The decision ``ask_answer`` writes for ``rid``, as (fields, body), or the refusal of
        what it refuses in the owner's words, the ruling and G-I3. ``ask_answered`` calls it too,
        before it writes its question. ``among``: the ids one reply answered; ``accept``: copy the
        question's recommendation, outside the owner's quote (CE-209)."""
        ruling, ruled_by = ruling.strip("\n"), committed_actor(ruled_by.strip())
        if not words.strip():
            raise Refusal("no owner words", "pass the owner's answer verbatim" + ("; for a delegated ruling, the words in which the owner delegated it" if ruling.strip() else ""))
        if bool(ruling.strip()) != bool(ruled_by):
            given, missing = ("a ruling", "`ruled_by`") if ruling.strip() else ("`ruled_by`", "a ruling")
            raise Refusal(f"{given} without {missing}: a ruling made on the owner's delegation is recorded with both (FRAMEWORK §5.3)",
                          f"pass the ruling (`--ruling` or `--ruling-file`) and who made it (`--ruled-by`: the agent that ruled, or your own actor `{actor}` if you did), with the owner's delegating words as the words; for the owner's own answer, pass neither")
        fields: dict[str, Any] = {"title": title, "actor": "owner", "decided": self.today(), "session": session, D.STATUS_KEY: self._born_status({"actor": "owner"}), "answers": rid}
        if re.search(rf"^[ ]{{0,3}}##[ \t]+{ACCEPTED}\b", words, re.MULTILINE | re.IGNORECASE):
            raise Refusal(f"the owner's words hold a `## {ACCEPTED}` line, which would read as the engine's copy of a recommendation",
                          "drop the heading from the words; `--accepts-recommendation` writes that section itself")
        quote = f'Owner, answering {rid}: *"{words.strip()}"*'
        body = f"{quote}\n"
        if len(among) > 1:
            body += f"\nThe same reply answered {', '.join(among[:-1])} and {among[-1]}.\n"
        if accept:
            body += f"\n{self._accepted(rid)}"
        if ruled_by:  # the ruler's call, not the owner's: PROVISIONAL until `decision accept` (CE-187)
            fields = {**fields, "actor": G.DELEGATED_ACTOR, G.RULED_BY: ruled_by, D.STATUS_KEY: D.PROVISIONAL}
            quote = f'Owner, answering {rid} by delegating the ruling to {ruled_by}: *"{words.strip()}"*'
            body = (f"{quote}\n\n"
                    f"## Ruling\n\nRuled by {ruled_by} on the owner's delegation; only the quote above is the owner's words.\n\n{ruling}\n")
        said = okf.get_section(self.store.get(rid).doc.body, OWNER_WORDS) if ID_RE.fullmatch(rid) else None
        if said:  # CE-208: the decision cites the words `ask comment` recorded while the question was open
            who = _one(dict.fromkeys(re.findall(r"^- (\S+) \(", said, re.MULTILINE)))
            n = len(re.findall(r"^- \S+ \(", said, re.MULTILINE))
            # after the whole quote, never inside it: the owner's words may run over several lines (`--file`)
            head, tail = quote, body[len(quote) + 1:]
            body = f"{head}\n\nEarlier owner words on {rid}, recorded while it was open: {rid} § {OWNER_WORDS} ({n} {'entry' if n == 1 else 'entries'}, {who}).\n{tail}"
        if amends := G.amendments_in_new_text(body):  # whatever `[guards] off` says (CE-147)
            raise Refusal(f"the decision answering {rid} {amends}",
                          "neither the owner's words nor the ruling holds a `## Amendments` line; once the decision exists, a later note goes in with `record amend <id> \"<text>\"`")
        if "G-I3" not in self.store.config.guards.off and (bad := G.delegation_problems(fields, body)):
            raise Refusal(f"the decision answering {rid} {bad[0]}" + (f" (and {len(bad) - 1} more)" if len(bad) > 1 else ""),
                          "a ruling made on the owner's delegation goes in `--ruling`, with `--ruled-by` naming who made it (never `owner`, in any case); the owner's words hold no `## Ruling` heading")
        self._cites_known(body, f"decision answering {rid}", session)  # G-D3's twin (CE-183): `<the new question>` holds no id
        return fields, body

    def _accepted(self, rid: str) -> str:
        """The `## Accepted recommendation` section of ``rid``'s decision: the question's
        Recommendation part, each line quoted so a heading in it opens no section (CE-209)."""
        lines = G.ask_parts(self.store.get(rid).doc.body.replace("\r\n", "\n")).get("recommendation", "").split("\n")
        while lines and not lines[0].strip():
            del lines[0]
        while lines and not lines[-1].strip():
            del lines[-1]
        said = G._said("\n".join(lines))
        if not said or G.ASK_NONE_RE.match(said):
            raise Refusal(f"{rid} has no recommendation to accept", "answer it without --accepts-recommendation; --title says what the owner chose")
        quoted = "".join(f"> {ln}\n" if ln.strip() else ">\n" for ln in lines)
        return (f"## {ACCEPTED}\n\nThe Recommendation part of {rid}, copied as it stood when the owner answered; "
                f"only the quote above is the owner's words.\n\n{quoted}")

    def _answerable(self, rid: str) -> Record:
        """``rid``'s record, refused when it cannot take an answer: closed, or already answered."""
        q = self.store.get(rid)
        if q.kind.name not in self._board():
            raise Refusal(f"{rid} is a {q.kind.name}, not a board item", "use the operation for that kind")
        if q.doc.get("state") != "open":
            raise Refusal(f"{rid} is already closed", "record a new decision instead")
        if q.doc.get("answered"):
            # CE-31: open and answered is a by-hand reopen (G-W4); a second answer would make two
            # decisions answer one question and hide the G-W4 failure.
            raise Refusal(f"{rid} was already answered by the owner ({_answered_by(q.doc.get('answered'))}), so it takes no second answer (FRAMEWORK §5.3)",
                          f"restore `state: closed` and `status: deprecated` from git; {self._answered_remedy(rid, q.doc.get('answered'))}")
        return q

    def _is_question(self, rid: str) -> None:
        if self.store.config.kind_for_id(rid).name != self._role("question"):
            raise Refusal(f"{rid} is not an owner question", f"use an id from the {self.w.question} series")

    def ask_raised(self, ids: list[str], *, session: str, actor: str) -> str:
        """Stamp `last_asked` and write the `asked:` receipt into the session's ledger stub."""
        self._check(session, actor)
        if not ids:
            raise Refusal("no questions named", "pass the ids raised in chat")
        for rid in ids:
            self._is_question(rid)
            if not ID_RE.fullmatch(rid):  # the line is read back through `asked_ids`, whose id pattern is ID_RE's: another form would drop out of every check unseen (CE-152)
                raise Refusal(f"{rid} is not read back from an `asked:` line, which reads ids of capital letters, a hyphen and digits", "say in the close's digest that it was raised; a question prefix of capital letters only makes it checkable")
        led = self.read_ledger()
        stub = led.get(session)
        if stub is None or stub.kind != "open":
            raise Refusal(f"session {session} has no open ledger stub", "run `session start` first and pass its key")
        for rid in ids:
            self._board_set(rid, {"last_asked": session}, session=session, actor=actor, op="ask.raised")
        path = self._path("ledger")
        with self.store.lock():
            led = self.read_ledger()
            stub = led.get(session)
            if stub is None or stub.kind != "open":
                raise Refusal(f"session {session} closed while its questions were being raised", "record the receipt by hand in the ledger entry")
            already = L.asked_ids(stub.field("asked"))
            named = already + [i for i in ids if i not in already]
            text = re.sub(r"^- \*\*asked:\*\*.*(?:\n  .*)*\n?", "", stub.text, flags=re.MULTILINE)
            stub.text = text.rstrip("\n") + "\n" + L.bullet("asked", ", ".join(named))
            self.store.write_text(path, led.render())
            self.store.log("ask.raised", session, path, session, actor, ["asked"])
        return f"raised {', '.join(ids)}: last_asked {session}, asked receipt in the {session} stub"

    def ask_later(self, rid: str, *, session: str, actor: str) -> str:
        """The owner said "later": re-stamp, never treat it as an answer (FRAMEWORK §5.3)."""
        self._check(session, actor)
        self._is_question(rid)
        self._board_set(rid, {"last_asked": session}, session=session, actor=actor, body=self._log_line(session, actor, "owner said later; still open"), op="ask.later")
        return f"{rid}: deferred by the owner, last_asked {session}, still open"

    @_waits
    def ask_comment(self, rid: str, words: str, *, session: str, actor: str) -> str:
        """The owner spoke on a question without answering it (CE-208): their ``words`` go verbatim,
        as a blockquoted, dated entry, under `## Owner words` (level 2, above the Log, so the
        Log stays last), and the question stays open. A milestone: the words are costly to lose.
        Like `ask later` it re-stamps `last_asked` (the question was in front of the owner), and
        the one-line Log entry carries the hash of the words as written. Refused: a question not
        open, empty words, and a body whose other parts the new section would change
        (``guards.ask_parts``: a question that writes its parts as `#` headings would read the
        level-2 section into its last part). `ask answer` then cites the section from its decision.

        Not checked: a hand edit to an entry under `## Owner words` (the item is unstamped; git
        history and the hash in the Log line are what show it, INV-278), and that the words
        belong to this question."""
        self._check(session, actor)
        self._is_question(rid)
        text = words.replace("\r\n", "\n").strip()
        if not text:
            raise Refusal("no owner words", "pass the owner's words verbatim, as the argument or with `--file`")
        if self.store.get(rid).doc.get("state") != "open":
            raise Refusal(f"{rid} is not open", f"an answered question's further words go through its decision (`record amend <DEC-n> --speaker owner`); one an agent decided is overturned with `ask answer {rid}`")
        sha = okf.body_sha(text).split(":", 1)[1][:12]
        quote = "\n".join("  > " + ln if ln else "  >" for ln in text.split("\n"))
        entry = f"- {session} ({self.today()}), the owner's words, verbatim (recorded by {actor}):\n\n{quote}"

        def body(b: str) -> str:
            current = okf.get_section(b, OWNER_WORDS)
            b = okf.set_section(b, OWNER_WORDS, (current + "\n\n" if current else "") + entry)
            return self._log_line(session, actor, f"owner words recorded under ## {OWNER_WORDS} (sha256 {sha}); still open")(b)

        def check(rec: Record) -> None:
            before, after = G.ask_parts(rec.doc.body), G.ask_parts(body(rec.doc.body))
            moved = [p for p in before if p != OWNER_WORDS.lower() and before[p] != after.get(p)]
            if moved:
                raise Refusal(f"a `## {OWNER_WORDS}` section would change the part `{moved[0]}` of {rid}, which this question writes at level 1 (`#`)",
                              f"rewrite its parts at level 2 (`task section {rid} ...`, or `## `/bold labels), then record the words; nothing was written")

        self._board_set(rid, {"last_asked": session}, session=session, actor=actor, body=body, check=check, op="ask.comment")
        return f"{rid}: the owner's words recorded under ## {OWNER_WORDS}, last_asked {session}, still open"

    def no_ids_as_words(self, words: str) -> None:
        """Refuse question ids where the CLI's `ask answer` takes the owner's words as an argument: a space in
        an id list makes the second id the words. Words from a file or over MCP are not split, so not asked (CE-385)."""
        series = self.store.config.kind(self._role("question")).id_re
        if (named := [t for t in re.split(r"[,\s]+", words) if t]) and all(series.match(t) for t in named):
            raise Refusal(f"the owner's words are nothing but question ids ({_one(named)})",
                          "several ids are one argument, with commas and no spaces (ASK-1,ASK-2), then the owner's words; if the owner's whole answer is an id, write it to a file and pass `--file`")

    @_waits
    def ask_answer(self, rid: str, words: str, *, title: str | list[str] = "", ruling: str = "", ruled_by: str = "", grant: bool = False, accept: bool = False, session: str, actor: str) -> str:
        """Record the owner's words verbatim as a decision (`actor: owner`), close the question,
        and report what it unblocked. When the owner delegated the ruling (CE-113), ``words`` are
        the owner's delegating words, ``ruling`` the ruling and ``ruled_by`` who made it: the
        decision is `actor: owner asked` with `ruled_by`, the owner's words quoted above a `##
        Ruling` section holding the ruling, so the ruling never reads as the owner's own. Without
        ``grant``, an empty ``title`` is refused (DEC-250).

        ``rid`` may name several questions, split on commas and spaces, one ``title`` each: one
        reply answers them all, or none (CE-209). ``accept`` copies each question's recommendation
        into its decision, outside the owner's quote.

        With ``grant`` (CE-190, DEC-162, DEC-247 to DEC-249), the words are a one-off permission
        and mint no decision: they go verbatim into the question's `## Grant` section
        (``_grant_text``), its `answered:` holds that section's ``okf.body_sha`` under `grant`
        (no `decision`), and the session's stub gets a `granted:` line, which `session close`
        carries as a receipt and checks its summary against (the words must be quoted there).

        Not checked: a grant followed by a session pause or abandon (a pause entry carries no
        receipts or summary; the question still holds the hashed words), and whether the words
        really are a one-off permission."""
        self._check(session, actor)
        ids = [i for i in re.split(r"[,\s]+", rid) if i]
        if len(ids) > 1:
            return self._answer_several(ids, words, title, ruling, ruled_by, grant, accept, session, actor)
        rid = ids[0] if ids else rid
        if isinstance(title, list):
            if len(title) > 1:
                raise Refusal(f"{len(title)} titles for one question", "give one --title per id")
            title = title[0] if title else ""
        self._is_question(rid)
        ruled_by = committed_actor(ruled_by.strip())  # DEC-324: a `<harness>/<model>` ruler is committed by its normalized name
        if accept and grant:
            raise Refusal(f"--accepts-recommendation with a grant on {rid}: a grant mints no decision", "drop one of the two")
        if accept and (ruling.strip() or ruled_by):
            raise Refusal(f"--accepts-recommendation with a ruling on {rid}: a delegated ruling is not the recommendation the owner accepted",
                          "drop `--ruling` and `--ruled-by`, or drop the flag")
        overturn = self._overturned(rid)
        if overturn and grant:
            raise Refusal(f"a grant on {rid}, which an agent decided: a grant mints no decision, so it cannot overturn one",
                          "drop `--grant`, and overturn it with `--title` naming the decision the owner's words make")
        if grant:
            text = self._grant_check(words, title, ruling, ruled_by, session)
        elif not title.strip():
            raise Refusal(f"an answer to {rid} with no decision title",
                          "name the decision the answer makes with `--title`; for a one-off permission, which makes no decision, pass `--grant` instead")
        else:
            fields, body = self._answer_decision(rid, words, title, ruling, ruled_by, session, actor, accept=accept)
        if overturn:  # CE-218: the owner's answer to a question an agent decided
            return self._overturn(rid, fields, body, ruled_by, session, actor)
        q = self._answerable(rid)
        self._plans_frozen(rid)  # CE-95: the answer closes the question, so a plan naming it freezes first
        was: list[str] = []

        def check(rec: Record) -> None:
            was.append(str(rec.doc.get("pri")))

        closing = {"state": "closed", "status": "deprecated", "closed": session, "last_asked": session}
        if grant:
            section = _grant_text(rid, text)
            answered = {"on": self.today(), "session": session, "grant": okf.body_sha(section)}
            log = self._log_line(session, actor, "granted by the owner, a one-off permission: no decision")
            self._board_set(rid, {**closing, "answered": answered}, session=session, actor=actor, check=check,
                            body=lambda b: log(okf.set_section(b, GRANT, section)), op="ask.answer")
            self._stub_granted(rid, session=session, actor=actor)
            return (f"{rid}: granted by the owner (a one-off permission, its words under ## {GRANT}; no decision), closed; "
                    f"{self._unblocked([rid], [q], was)}; quote the words in this session's close summary")
        dec = self.store.new_and_set(self._role("decision"), [(fields, body, rid, self._answering(ruled_by, was, session, actor))],
                                     session=session, actor=actor, op="ask.answer")[0]
        whose = f" (ruled by {ruled_by} on the owner's delegation; actor: {G.DELEGATED_ACTOR})" if ruled_by else ""
        return f"{rid}: answered as {dec.id}{whose}, closed; {self._unblocked([rid], [q], was)}"

    def _answering(self, ruled_by: str, was: list[str], session: str, actor: str):
        """The link ``Store.new_and_set`` closes an answered question with; ``was`` takes its tier."""

        def link(dec: str, q: Record) -> tuple[dict[str, Any], Callable[[str], str]]:
            was.append(str(q.doc.get("pri")))
            answered = {"on": self.today(), "session": session, "decision": dec, **({G.RULED_BY: ruled_by} if ruled_by else {})}
            how = f"answered on the owner's delegation, ruled by {ruled_by}" if ruled_by else "answered by the owner"
            changes = {"state": "closed", "status": "deprecated", "closed": session, "last_asked": session, "answered": answered, "updated": session}
            return changes, self._log_line(session, actor, f"{how}: {dec}")

        return link

    def _answer_several(self, ids: list[str], words: str, title: str | list[str], ruling: str, ruled_by: str, grant: bool, accept: bool, session: str, actor: str) -> str:
        """One reply over several questions (CE-209): every id is checked before any write and all
        that is wrong is said at once; then one decision per question, all or none."""
        if twice := sorted({i for i in ids if ids.count(i) > 1}):
            raise Refusal(f"{_one(twice)} named twice", "name each question once")
        if grant or ruling.strip() or ruled_by.strip():
            raise Refusal("a grant or a delegated ruling over several questions", "answer it one question at a time")
        titles = title if isinstance(title, list) else [title] if title else []
        if len(titles) != len(ids):
            raise Refusal(f"{len(titles)} title{'' if len(titles) == 1 else 's'} for {len(ids)} questions", "give one --title per id, in the same order")
        if not words.strip():
            raise Refusal("no owner words", "pass the owner's answer verbatim")
        wrong: list[Refusal] = []
        good: list[tuple[str, str, Record]] = []
        for rid, name in zip(ids, titles):
            before = len(wrong)
            _gather(wrong, self._is_question, rid)
            if len(wrong) > before:
                continue
            decided = _gather(wrong, self._overturned, rid, default="")
            if len(wrong) > before:
                continue
            if decided:
                wrong.append(Refusal(f"{rid} was decided by an agent", f"answer it alone, which overturns the agent's decision ({rid})"))
                continue
            if (q := _gather(wrong, self._answerable, rid)) is None:
                continue
            if not name.strip():
                wrong.append(Refusal(f"an answer to {rid} with no decision title", "name the decision each answer makes with its own `--title`"))
                continue
            good.append((rid, name, q))
        among = tuple(rid for rid, _, _ in good)  # a refused id is left out, so its own refusal is not repeated as an unknown citation
        made = [_gather(wrong, functools.partial(self._answer_decision, rid, words, name, "", "", session, actor, accept=accept, among=among)) for rid, name, _ in good]
        _gather(wrong, self._plans_frozen, *ids)
        if wrong:
            raise _all_of(wrong)
        was: list[str] = []
        decs = self.store.new_and_set(self._role("decision"), [(fields, body, rid, self._answering("", was, session, actor)) for rid, (fields, body) in zip(ids, made)],
                                      session=session, actor=actor, op="ask.answer")
        qs = [q for _, _, q in good]
        return f"{_one(ids)}: answered as {_one(d.id for d in decs)}, closed; {self._unblocked(ids, qs, was)}"

    def _overturned(self, rid: str) -> str:
        """The agent decision ``rid`` stands closed on when it carries `agent_decided:` and no
        `answered:` (CE-218), which `ask answer` overturns; "" for any other question. Refuses a
        question whose `agent_decided:` names no decision, before any write."""
        doc = self.store.get(rid).doc
        if doc.get("state") != "closed" or doc.get("answered") or not doc.get("agent_decided"):
            return ""
        dec = _decided_by(doc.get("agent_decided"))
        try:
            return self._decision(dec)[0]
        except Refusal:
            raise Refusal(f"{rid}'s `agent_decided:` names {dec}, which is not a decision (G-W4)", "restore it from git; an agent decision is never edited out") from None

    def _overturn(self, rid: str, fields: dict[str, Any], body: str, ruled_by: str, session: str, actor: str) -> str:
        """The owner's answer to a question an agent decided (CE-218): the owner's decision as
        ``ask_answer`` writes it, `answered:` on the question (it stays closed), and the agent's
        decision superseded by the owner's, all in the caller's one milestone."""
        agent_dec = self._overturned(rid)
        dec = self.store.new(self._role("decision"), fields, body, session=session, actor=actor)
        answered = {"on": self.today(), "session": session, "decision": dec.id, **({G.RULED_BY: ruled_by} if ruled_by else {})}
        how = f"overturned on the owner's delegation, ruled by {ruled_by}" if ruled_by else "overturned by the owner"
        self._board_set(rid, {"answered": answered, "last_asked": session}, session=session, actor=actor, body=self._log_line(session, actor, f"{how}: {dec.id} supersedes {agent_dec}"), op="ask.answer")
        self.supersede(agent_dec, dec.id, session=session, actor=actor)
        return f"{rid}: overturned by the owner as {dec.id}, which supersedes {agent_dec}; still closed"

    def _unblocked(self, rids: list[str], qs: list[Record], was: list[str]) -> str:
        """`unblocked <ids>` for the questions just closed, and ``_now_left``'s warning: open items
        whose deps include one and are now all closed, plus everything in their `blocks`."""
        closed = {r.id for r in self.board_heads() if r.doc.get("state") == "closed"}
        freed = [r.id for r in self._open_board() if any(i in (r.doc.get("deps") or []) for i in rids) and all(str(d) in closed for d in r.doc.get("deps"))]
        for q in qs:
            freed += [str(b) for b in (q.doc.get("blocks") or []) if str(b) not in freed]
        return f"unblocked {_one(freed)}{self._now_left(['NOW'] if 'NOW' in was else [])}"

    def _owner_record(self, ref: str, goals: set[str] | None) -> tuple[str | None, bool]:
        """(the id ``ref`` names, whether it is the owner's): a charter goal (in ``goals``), a live
        story (a record of the stories' kind, whatever keys another carries), the owner's words where they are
        kept apart (``_owner_words``), or the owner's own decision that stands (``decisions.owners_own``, not SUPERSEDED or
        REJECTED or DEFERRED). (None, False) when it names no record or goal. The test `ask decide` applies to its
        sources and `decision accept --covered-by` to its record (CE-218, CE-237)."""
        if goals is not None and ref in goals:
            return ref, True
        try:
            sid, _ = self.store.resolve(ref)
            srec = self.store.get(sid)
        except Refusal:
            return None, False
        d = srec.doc
        if srec.kind.name == self.store.config.guards.words:  # the owner's words, kept apart from the stories (CE-349)
            return sid, self._owner_words(sid)
        if G.statements(self) and srec.kind.name == self.store.config.guards.stories:  # an agent's statement: only through the words it cites
            return sid, str(d.get("story_status")) == "live" and not d.get("invented") and any(self._owner_words(str(w)) for w in D.as_list(d.get("words")))
        if self._holds_stories(srec.kind) and str(d.get("story_status")) == "live":
            return sid, True
        return sid, srec.kind.name == self._role("decision") and D.owners_own(d) and str(d.get(D.STATUS_KEY)) not in ("SUPERSEDED", "REJECTED", "DEFERRED")

    def _holds_stories(self, kind: Kind) -> bool:
        """Whether ``kind`` holds the stories: the one `[guards] stories` names, or, where that is unset, one of type
        `Story` or that declares a `story_status`. A `story_status` on any other record proves nothing (CE-349)."""
        if stories := self.store.config.guards.stories:
            return kind.name == stories
        return kind.type == "Story" or "story_status" in (*kind.enums, *kind.required)

    def _apart_hint(self) -> str:
        """What a refusal of an owner record adds where the owner's words are kept apart (CE-349); "" elsewhere."""
        return ("; a story counts only through owner words it cites, an invented one never does, and a words record stops counting once every story citing it is retired (where that message also asks for something else, add its id by hand to `words` of a standing story that asks for it)"
                if G.statements(self) else "")

    def _owner_words(self, ref: str, *, withdrawing: bool = False) -> bool:
        """Whether ``ref`` names a record that holds the owner's words (CE-349, FRAMEWORK §3.2): an owner's decision that
        stands, or a words record of the owner's, not deprecated, that no retired story cites unless a story that is
        neither retired nor invented cites it too. ``withdrawing`` (`record retire`) leaves the citing stories out, so one
        message may withdraw several stories. A cited story is never followed, so one citing itself ends here."""
        try:
            sid, _ = self.store.resolve(ref)
            srec = self.store.get(sid)
        except Refusal:
            return False
        if srec.kind.name == self.store.config.guards.words:
            if not D.owners_own(srec.doc) or G.words_status_problem(srec.doc):
                return False
            if withdrawing or not G.statements(self):
                return True
            citing = [s for _, _, s in G._stories(self) if sid in map(str, D.as_list(s.get("words")))]
            retired = [s for s in citing if s.get("story_status") == "retired"]
            return not retired or any(s.get("story_status") != "retired" and not s.get("invented") for s in citing)
        if srec.kind.name == self._role("decision"):
            return self._owner_record(ref, None)[1]
        return False

    def _deferred_owner_decision(self, ref: str) -> str | None:
        """The id ``ref`` names when it is an owner's own decision the owner deferred (CE-344,
        DEC-460 call 4): no decision stands on the question, so it is no source for `ask decide`
        and no cover for `decision accept --covered-by` (``_owner_record``); else None."""
        try:
            sid, _ = self.store.resolve(ref)
            srec = self.store.get(sid)
        except Refusal:
            return None
        d = srec.doc
        return sid if srec.kind.name == self.w.decision and D.owners_own(d) and str(d.get(D.STATUS_KEY)) == "DEFERRED" else None

    @staticmethod
    def _deferred_routes(named: Iterable[tuple[str, Any]]) -> str:
        """``DEFERRED_YES`` for each (id, frontmatter) that is an owner's DEFERRED decision, to end a remedy (CE-353)."""
        return "".join(f"; {i}: " + DEFERRED_YES.replace("{id}", i) for i, d in named if str(d.get(D.STATUS_KEY)) == "DEFERRED" and D.owners_own(d))

    @staticmethod
    def _deferred_remedy(did: str) -> str:
        """What to do about a deferred decision named as a source: poke the owner to resolve it (DEC-460 call 4)."""
        return (f"treat {did} as no decision and ask the owner to resolve it (`decision show {did}`, then `ask new` it as a question, or put it to the owner in chat); "
                "an agent may still weigh its stated opinion, but only another owner record is a source; " + DEFERRED_YES.replace("{id}", did)
                + f"; on a no, `record amend {did} --speaker owner`, then `decision set` REJECTED")

    def _open_questions(self, refs: list[Any]) -> list[str]:
        """The ids in ``refs`` that name an open owner question (`[working] question`, `state: open`); none when no question kind is set (CE-237)."""
        if not self.w.question:
            return []
        out: list[str] = []
        for ref in refs:
            try:
                if self.store.config.kind_for_id(str(ref)).name != self.w.question:
                    continue
                rid, _ = self.store.resolve(str(ref))
                if self.store.get(rid).doc.get("state") == "open":
                    out.append(rid)
            except Refusal:
                continue
        return out

    @_waits
    def ask_decide(self, rid: str, why: str, *, title: str, sources: list[str], opinion: str, opinion_by: str, session: str, actor: str) -> str:
        """Close the open owner question ``rid`` with the agent's own PROVISIONAL decision, derived
        from owner-authored ``sources`` and checked by one second opinion (CE-218, US-24,
        DEC-325, FRAMEWORK §5.3). ``why`` is the agent's reasoning; ``opinion`` is the arbiter's
        reply (FRAMEWORK §6.6) verbatim, and ``opinion_by`` who gave it.

        The decision is `actor: agent (<model-id>)`, derived from the caller's ``actor``, never the
        owner's or `owner asked`; it is PROVISIONAL, its `refs` name the question and every
        source, and it carries no `answers:` (that key is the owner's). Its body holds ``why``, a
        `Derived from:` line and the opinion under `## Second opinion`. The question closes (`state:
        closed`, `status: deprecated`) with `agent_decided: {on, session, decision}`, which `ask
        answer` overturns (the owner's decision supersedes the agent's) and `decision accept`
        confirms; `task reopen` refuses it. The session's stub gets a `decided:` line, which
        `session close` carries as a receipt and checks its summary against, so the owner's digest
        names every question closed this way.

        Any session holding an open stub may decide; it need not be the one that raised the
        question. Every refusal is met before the first write.

        Not checked: whether the question really is derivable from the sources, and whether the
        opinion agrees with the decision (judgement: the opinion sits verbatim in the body for the
        owner's review); a decide followed by a session pause or abandon (the question and the
        decision still hold the record, but the close's summary line is then the next closer's to
        write)."""
        self._check(session, actor)
        self._no_scratch([("reasoning", why)])
        self._is_question(rid)
        if actor_model(actor) is None:
            raise Refusal(f"{actor!r} is not an agent actor, so its call cannot be recorded as an agent decision",
                          f"an owner's answer is `ask answer {rid}`; an agent passes its own actor, `<harness>/<model-id>`")
        by = f"agent ({actor.split('/', 1)[1]})"  # never owner-shaped: `agent (...)` is neither `owner`, `human:<id>` nor `owner asked`
        title, why, opinion, opinion_by = title.strip(), why.replace("\r\n", "\n").strip(), opinion.replace("\r\n", "\n").strip(), committed_actor(opinion_by.strip())  # DEC-324, only a `<harness>/<model>` value
        if not title:
            raise Refusal(f"a decision closing {rid} with no title", "name the decision with `--title`")
        if not why:
            raise Refusal(f"a decision closing {rid} with no reasoning", "pass the why (as the argument, or with `--file`): the call, the options and what it follows from")
        if not opinion or not opinion_by:
            raise Refusal(f"a decision closing {rid} without the second opinion, or without who gave it",
                          "ask the arbiter (FRAMEWORK §6.6) for one opinion and pass it verbatim with `--opinion` or `--opinion-file`, and its model id with `--opinion-by`; a question not worth an opinion is not decided here")
        if re.search(r"[\r\n]", opinion_by):
            raise Refusal("the opinion's author holds a line break, which would put its own lines into the decision's body", "pass one line, the arbiter's model id, with `--opinion-by`")
        if self._owner_shaped(opinion_by):
            raise Refusal(f"the opinion is by {opinion_by!r}, which reads as the owner: the owner's words are never a second opinion", f"for the owner's answer, use `ask answer {rid}`")
        for name, text in (("reasoning", why), ("opinion", opinion)):
            if re.search(r"^## ", text, re.MULTILINE):
                raise Refusal(f"the {name} holds a `## ` heading line, which would split the decision's sections", f"remove it from the {name}; the decision's own sections are written for it")
        sources = list(dict.fromkeys(s.strip() for s in sources if s.strip()))
        if not sources:
            raise Refusal(f"a decision closing {rid} derived from nothing", "name the records it follows from with `--from`, at least one owner story, owner decision or charter goal")
        goals = G.known_goals(self)[0]
        owner_sourced = False
        for src in sources:
            sid, own = self._owner_record(src, goals)
            if sid is None:
                raise Refusal(f"the source {src} names no record or charter goal", "name each source by its id")
            if sid == rid:
                raise Refusal(f"{rid} is listed as its own source", "a question is not what it was derived from")
            owner_sourced = owner_sourced or own
        if not owner_sourced:
            if deferred := [d for s in sources if (d := self._deferred_owner_decision(s))]:  # CE-344
                raise Refusal(f"{', '.join(deferred)} is the owner's decision but DEFERRED, so it settles nothing and is no source for {rid}",
                              self._deferred_remedy(deferred[0]))
            raise Refusal(f"none of the sources {', '.join(sources)} is the owner's (a live story, an owner decision that stands, or a charter goal)",
                          "an agent's own earlier call is not what a question is derived from; ask the owner, or add the owner's record it follows from" + self._apart_hint())
        q = self.store.get(rid)
        if q.doc.get("state") != "open":
            raise Refusal(f"{rid} is already closed", "record a new decision instead")
        if q.doc.get("answered"):
            raise Refusal(f"{rid} was already answered by the owner ({_answered_by(q.doc.get('answered'))}), so it takes no decision of an agent (FRAMEWORK §5.3)",
                          f"restore `state: closed` and `status: deprecated` from git; {self._answered_remedy(rid, q.doc.get('answered'))}")
        if q.doc.get("agent_decided"):
            raise Refusal(f"{rid} is open but carries `agent_decided:` ({_decided_by(q.doc.get('agent_decided'))}) (G-W4)",
                          f"restore `state: closed` and `status: deprecated` from git; overturn it with `ask answer {rid}`")
        if not self.w.ledger:
            raise Refusal("an agent decision, but [working] ledger names no ledger, and the decision is named in its session's close summary",
                          f"set [working] ledger in {CONFIG_NAME}, or ask the owner")
        stub = self.read_ledger().get(session)
        if stub is None or stub.kind != "open":
            raise Refusal(f"session {session} has no open ledger stub, where a decision writes its `decided:` line for the close to check", "run `session start` first and pass its key")
        today = self.today().isoformat()
        body = (f"Agent decision closing {rid}, PROVISIONAL until it is reviewed, by the arbiter under FRAMEWORK §6.5's list (recorded as `accepted_by`, never as the owner's agreement) or by the owner (`decision accept` on this decision), or overturned (`ask answer {rid}`).\n\n"
                f"{why}\n\nDerived from: {', '.join(sources)}.\n\n## Second opinion\n\n{opinion_by}, {today}, verbatim:\n\n{opinion}\n")
        if amends := G.amendments_in_new_text(body):  # the composed body, whatever its parts say or `[guards] off` names (CE-147)
            raise Refusal(f"the decision deciding {rid} {amends}", "the decision's own sections are written for it; a later note goes in with `record amend <id> \"<text>\"`")
        self._cites_known(body, f"decision deciding {rid}", session)
        self._plans_frozen(rid)  # the decision closes the question, so a plan naming it freezes first
        was: list[str] = []

        def check(rec: Record) -> None:
            was.append(str(rec.doc.get("pri")))

        fields: dict[str, Any] = {"title": title, "actor": by, "decided": self.today(), "session": session, D.STATUS_KEY: D.PROVISIONAL, "refs": list(dict.fromkeys([rid, *sources]))}
        dec = self.store.new(self._role("decision"), fields, body, session=session, actor=actor)
        decided = {"on": self.today(), "session": session, "decision": dec.id}
        self._board_set(rid, {"state": "closed", "status": "deprecated", "closed": session, "last_asked": session, "agent_decided": decided}, session=session, actor=actor, check=check,
                        body=self._log_line(session, actor, f"decided by the agent, PROVISIONAL until it is reviewed (`decision accept`) or overturned (`ask answer`): {dec.id}"), op="ask.decide")
        self._stub_decided(rid, session=session, actor=actor)
        return (f"{rid}: decided by the agent as {dec.id} (PROVISIONAL), closed; {self._unblocked([rid], [q], was)}; "
                f"put `{_decided_line(rid, dec.id)}` in this session's close summary")

    @staticmethod
    def _owner_shaped(who: str) -> bool:
        """``who`` reads as the owner's own or the owner's delegation, never an agent's (CE-218)."""
        return D.owners_own({"actor": who}) or who.strip().lower() == G.DELEGATED_ACTOR

    def _stub_decided(self, rid: str, *, session: str, actor: str) -> None:
        """Add ``rid`` to the `decided:` line of the session's stub (CE-218), as ``_stub_granted``
        writes `granted:`: `session close` carries it as a receipt and refuses a summary that does
        not name the question with its decision."""
        path = self._path("ledger")
        with self.store.lock():
            led = self.read_ledger()
            stub = led.get(session)
            if stub is None or stub.kind != "open":
                raise Refusal(f"session {session} closed while {rid} was being decided, so its stub has no `decided:` line",
                              f"{rid} is closed with `agent_decided:`: name it with its decision in the session's close summary by hand")
            already = [x for x in re.split(r"[,\s]+", stub.field("decided") or "") if x]
            named = already + ([rid] if rid not in already else [])
            text = re.sub(r"^- \*\*decided:\*\*.*(?:\n  .*)*\n?", "", stub.text, flags=re.MULTILINE)
            stub.text = text.rstrip("\n") + "\n" + L.bullet("decided", ", ".join(named))
            self.store.write_text(path, led.render())
            self.store.log("ask.decide", session, path, session, actor, ["decided"])

    def _stub_granted(self, rid: str, *, session: str, actor: str) -> None:
        """Add ``rid`` to the `granted:` line of the session's stub (CE-190), as `ask raised`
        writes `asked:`: `session close` carries it as a receipt and refuses a summary that does
        not quote the words."""
        path = self._path("ledger")
        with self.store.lock():
            led = self.read_ledger()
            stub = led.get(session)
            if stub is None or stub.kind != "open":
                raise Refusal(f"session {session} closed while {rid} was being granted, so its stub has no `granted:` line",
                              f"{rid} is closed with the words under `## {GRANT}`: quote them in the session's close summary by hand")
            already = [x for x in re.split(r"[,\s]+", stub.field("granted") or "") if x]
            named = already + ([rid] if rid not in already else [])
            text = re.sub(r"^- \*\*granted:\*\*.*(?:\n  .*)*\n?", "", stub.text, flags=re.MULTILINE)
            stub.text = text.rstrip("\n") + "\n" + L.bullet("granted", ", ".join(named))
            self.store.write_text(path, led.render())
            self.store.log("ask.answer", session, path, session, actor, ["granted"])

    # -- batons and pauses (FRAMEWORK §5.4) ---------------------------------------------

    @_milestone
    def baton_add(self, step: str, why: str, *, session: str, actor: str) -> str:
        self._check(session, actor)
        self._no_scratch([("baton's step", step), ("baton's why", why)])
        if not step.strip():
            raise Refusal("an empty baton", "name the skipped step")
        title = _short(step, 100)
        fields = {"title": title, "session": session, "state": "open", "created": self.today(), "why": why.strip()}
        rec = self.store.new(self._role("baton"), fields, f"{step.strip()}\n\n**Why skipped:** {why.strip() or 'not given'}\n", session=session, actor=actor)
        self._entitle(f"Baton {rec.id}: {title}")
        return f"{rec.id}: baton added for the next session"

    def _entitle(self, title: str) -> None:
        """Title the batch's commit, unless the operation this one runs inside has titled it (CE-351)."""
        if self.store.commit_title is None:
            self.store.commit_title = cut(title, C.TITLE_MAX)

    def _end(self, rid: str, role: str, state: str, fields: dict[str, Any], *, session: str, actor: str, op: str, mechanical: bool = False) -> None:
        if self.store.config.kind_for_id(rid).name != self._role(role):
            raise Refusal(f"{rid} is not a {role}", f"use an id from the {getattr(self.w, role)} series")

        def check(rec: Record) -> None:
            if rec.doc.get("state") != "open":
                raise Refusal(f"{rid} is already {rec.doc.get('state')}", "nothing to do")

        self.store.set(rid, {"state": state, **fields}, session=session, actor=actor, check=check, op=op, mechanical=mechanical)

    def baton_done(self, rid: str, evidence: str, *, session: str, actor: str) -> str:
        self._check(session, actor)
        if not evidence.strip():
            raise Refusal("a baton closed without evidence", "name the commit, file or ledger entry that shows the step done")
        self._end(rid, "baton", "done", {"done": session, "evidence": evidence.strip()}, session=session, actor=actor, op="baton.done")
        return f"{rid}: done ({evidence.strip()[:80]})"

    def commit(self, paths: list[str], message: str, *, session: str, actor: str, sweep: bool = False, co_author: str = "", model: str = "") -> str:
        """The session's own commit (FRAMEWORK §5.5 rule 4): ``paths`` by path, with the op log
        lines HEAD lacks that name a path it carries (any session's or lane's, and the paths
        those name in turn, CE-335) and the files they name, so a record is never committed
        without its op line, nor a line without its record; the session's other lines stay
        uncommitted and the reply names them, apart from the rest (CE-335). With no paths it takes
        this session's lines of its lane (CE-126: a subagent's lane, ``store.lane``; none is the
        coordinator's), and another session's stay out unless they name a file it carries
        (CE-125); ``sweep``
        takes every line, for a session known dead. Whatever the policy. It runs no gate: the
        session runs the gate first, as before any commit (a code path needs a green whole-gate
        or `gate run --tests` run, CE-306). The message ends in one trailer
        paragraph with ``Session:`` and ``Co-Authored-By:`` (CE-197): ``co_author``
        (``<name> <email>``, or ``none``) or ``model`` (a Claude model id) names the second, over
        ``CE_CO_AUTHOR`` and the actor's model (``commit.co_author``)."""
        self._check(session, actor, closed_ok=True)  # clean close step 7 commits after the close (CE-310)
        if co_author and model:
            raise Refusal("both --co-author and --model", "give one: --model derives the line that --co-author gives whole")
        co = C.co_author(actor, given=co_author or None, model=model or None)
        if not message.strip():
            raise Refusal("a commit with no message", "give one (`-m` on the CLI) whose title leads with the task id (FRAMEWORK §6.10); the engine adds the `Session:` and `Co-Authored-By:` trailers")
        other = [k for k in C.session_trailers(message) if k != session]
        if other:
            raise Refusal(f"the message's `Session:` trailer names {other[0]}, not this session ({session})", "drop the trailer, and the engine adds this session's")
        rels = [self._commit_path(x) for x in paths]
        lane = self.store.lane  # a subagent's commit takes its own lane's lines (CE-126; set by `ops.Op.call`)
        named = C.named_paths(self.root, self.store.config.oplog, session, tuple(rels), sweep, lane)  # read outside the lock, as `_lint_carried` is
        GATE.check_commit(self.root, self.store.config.gate, rels, tuple(self.store.config.guards.tests), named=named)  # a code path needs a green gate run, or a `--tests` run, on its scope (CE-78, CE-306, CE-211)
        self._lint_carried(rels, session, sweep, lane)
        out = self.store.commit_paths(message, rels, session, sweep=sweep, co_author=co, lane=lane)
        if not out.sha:
            raise Refusal(f"not committed: {out.note or 'git made no commit'}",  # the note names any lines left behind
                          "fix what it names and run it again; by hand: docs/runbooks/manual-mode/commit.md")
        extra = []
        if out.carried:
            extra.append(f"including op lines that {', '.join(out.carried)} left uncommitted")
        if out.left_out:
            extra.append(f"left out as gitignored: {', '.join(out.left_out)}")
        if out.left:
            extra.append(C.left_behind(out.left, C.label(session, lane)))
        extra += [C.banner_kept(p) for p in out.banner_only]  # the orientation note's banner only (CE-175)
        if out.gone:
            extra.append(f"WARNING: {out.gone}")
        if out.warn:
            extra.append(f"WARNING: {out.warn}")
        n = len(out.paths)
        return f"committed {out.sha}: {n} path{'s' if n != 1 else ''}" + (f" ({'; '.join(extra)})" if extra else "")

    def _lint_carried(self, rels: list[str], session: str, sweep: bool, lane: str | None = None) -> None:
        """Refuse a commit when lint fails on a path it would carry: a given path, a file under a
        given directory, or a path its op lines name (CE-63). A failure on any other path is not this commit's, and lint in the gate
        still reports it. Read without the lock: a write landing meanwhile is checked by the next
        commit, or the gate."""
        oplog = self.store.config.oplog
        pick = C.chosen(self.root, oplog, session, tuple(rels), sweep, lane, waiting=False)  # owner words that wait never refuse a commit of paths (CE-363)
        carried = {*pick.given, *pick.named(oplog)}
        dirs = tuple(r.rstrip("/") + "/" for r in rels)
        takes = lambda p: p in carried or p.startswith(dirs) and p not in pick.held
        fails = self.lint()
        git = C._Git(self.root)
        gone = {f: m[1] for f in fails if f.path == oplog and (m := _GONE_FILE.search(f.message))}
        # a hand removal or rename it carries is a failure of the commit even with no line of its own to take (CE-377)
        bad = [f for f in fails if takes(f.path) or f in gone and takes(gone[f])]
        # a missing file whose removal this commit does not carry is no failure of the commit, unless HEAD lacks it already
        bad = [f for f in bad if f not in gone or takes(gone[f]) or not pick.leaves(gone[f]) and not C.at_head(git, gone[f])]
        if any(_unparseable_oplog(f, oplog) for f in bad):
            # G-W7's parse failure is for the working op log; the commit leaves out another
            # session's broken line, so refuse only for one it would take, and name it (CE-128)
            taken = C.unparseable(pick.taken)
            named = []
            if taken:
                lines = (self.root / oplog).read_bytes().decode("utf-8", errors="replace").splitlines()
                n = next((i for i, ln in enumerate(lines, 1) if ln.strip() == taken[0].strip()), 0)
                k = len(taken)
                named = [Failure("G-W7", oplog,
                                 f"{k} op line{'s' if k != 1 else ''} this commit would take {'do' if k != 1 else 'does'} not parse as JSON "
                                 f"(line {n}: {taken[0].strip()[:120]})",
                                 "repair the line by hand, or redo the operation that wrote it and delete the line; the op log is written only by the engine")]
            bad = named + [f for f in bad if not _unparseable_oplog(f, oplog)]
        if bad:
            f = bad[0]
            more = f" (and {len(bad) - 1} more: `context-engine lint`)" if len(bad) > 1 else ""
            remedy = f"{f.remedy}; {C.gone_note(git, 'HEAD', pick)}" if pick.gone else f.remedy
            if f in gone:  # it carries the removal: how to bring the file back
                remedy = C.restore_note(git, "HEAD", {gone[f]: C._gone(self.root, pick.taken).get(gone[f], [])})
            raise Refusal(f"lint fails on what this commit carries: {f.guard} {f.path}: {f.message}{more}", f"{remedy}; then commit again (nothing was committed)")

    def _commit_path(self, given: str) -> str:
        """A path for ``commit``, relative to the root with forward slashes. The whole root and
        pathspec magic are refused: a commit names its paths (never the whole tree)."""
        raw = str(given).strip()
        if not raw or raw.startswith(":"):
            raise Refusal(f"path {given!r} is empty or pathspec magic", "name each file or directory to commit")
        q = Path(raw.replace("\\", "/"))
        try:
            rel = (q if q.is_absolute() else self.root / q).resolve().relative_to(self.root).as_posix()
        except (ValueError, OSError):  # outside the root: `..`, another drive, a junction out
            raise Refusal(f"{given} is outside this repo's root ({self.root})", "name paths under the root; commit anything else with git itself") from None
        if rel in (".", ""):
            raise Refusal(f"{given!r} is the whole repo", "name the paths to commit: by path, never the whole tree (FRAMEWORK §5.5)")
        return rel

    def _git(self, *args: str) -> str:
        try:
            p = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        except FileNotFoundError:
            raise Refusal("git is not installed", "install git, or write the pause record by hand") from None
        if p.returncode != 0:
            raise Refusal(f"`git {' '.join(args)}` failed: {p.stderr.strip()[:200]}", "run the engine inside a git checkout and fix the git error")
        return p.stdout

    def pause_open(self, in_flight: str, resume_step: str, *, session: str, actor: str, evidence: str = "", deferred: list[str] | None = None) -> str:
        """A pause record carrying the branch and uncommitted paths from git itself, committed
        by path at once (FRAMEWORK §5.4, §5.5 rule 4; AC-14)."""
        self._check(session, actor)
        self._no_scratch([("pause's evidence", evidence)])
        if not in_flight.strip() or not resume_step.strip():
            raise Refusal("a pause needs what was in flight and the exact resume step", "pass both")
        branch = self._git("rev-parse", "--abbrev-ref", "HEAD").strip()
        dirty = []
        # the pause's own commit carries the op log's uncommitted lines and the files they name,
        # so they are not left uncommitted (INV-45); the list holds what stays so. It takes every
        # lane of the session (CE-126), as a close does
        carried = C.pending(self.root, self.store.config.oplog, session, lane=C.EVERY_LANE)
        # -z: a path as it is on disk, never quoted, so it matches the carried set (CE-66)
        for path in status_paths(self._git("status", "--porcelain=v1", "-z", "--untracked-files=all")):
            if path not in carried:
                dirty.append(path)
        fields = {
            "title": _short(in_flight, 100),
            "session": session,
            "state": "open",
            "created": self.today(),
            "branch": branch,
            "uncommitted": dirty,
            "resume_step": resume_step.strip(),
            "evidence": evidence.strip() or "none",
            "deferred": list(deferred or []),
        }
        body = f"**In flight:** {in_flight.strip()}\n\n**Resume step:** {resume_step.strip()}\n"
        # The store commits the record with its op line when the batch ends (CE-45), under the
        # pause's own title and whatever the policy, `"off"` included: a pause is always committed
        # at once (AC-14). Through `ops` the batch is the operation's, which reports the commit.
        with self.store.batch():
            rec = self.store.new(self._role("pause"), fields, body, session=session, actor=actor)
            self.store.commit_title = f"pause {rec.id} ({session}): {fields['title'][:60]}"
            self.store.commit_always = True
            self.store.commit_every_lane = True
        return f"{rec.id}: pause recorded on {branch} ({len(dirty)} uncommitted paths){self.store.last_commit.line()}"

    def pause_resume(self, rid: str, *, session: str, actor: str) -> str:
        """Mark the pause record resumed, and say which of the paused session's tasks are still open
        that this session has not named. It names them, never applies them: housekeeping also resumes
        a pause whose paths all landed, and that session is not taking up the owner's request, so
        the procedures § Resume step stays the one that runs `session tasks` (CE-152)."""
        self._check(session, actor)
        self._end(rid, "pause", "done", {"resumed": session}, session=session, actor=actor, op="pause.resume")
        out = f"{rid}: resumed by {session}"
        paused = str(self.store.get(rid).doc.get("session") or "")
        led = self.read_ledger()
        entry, mine = led.get(paused), led.get(session)
        if entry is None:
            return out
        named = set(ID_RE.findall(mine.field(L.TASKS) or "")) if mine is not None else set()
        theirs = [i for i in dict.fromkeys(ID_RE.findall(entry.field(L.TASKS) or "")) if i not in named]
        left = [i for i, state in self._task_states(theirs) if state != "closed"]
        if not left:
            return out
        return f"{out}; {paused} named tasks still open that this session does not: {', '.join(left)} (if you take up its request, `session tasks {' '.join(left)}`)"

    def _carried(self) -> list[Record]:
        return [r for role in ("baton", "pause") if getattr(self.w, role) for r in self.store.heads(getattr(self.w, role)) if r.doc.get("state") == "open"]

    def expire_batons(self, *, session: str, actor: str = HOUSEKEEPER) -> str:
        """Housekeeping: turn every baton or pause older than the configured age into a task (G-W3, AC-15)."""
        self._check(session, actor)
        made = [line for _, line in self._hk_expire(session=session, actor=actor)[0]]
        return f"expired {len(made)}: {_one(made)}"

    def _hk_expire(self, *, session: str, actor: str, dry: bool = False) -> tuple[list[tuple[str, str]], list[str]]:
        """`baton expire` as housekeeping's plan and its run (each line `<baton>-><task>`); with
        ``dry``, the plan alone."""
        led = self.read_ledger()
        made = []
        for r in self._carried():
            if self._age(led, r.doc.get("session")) < self.w.baton_max_age:
                continue
            if dry:
                made.append((f"baton expire {r.id}", f"{r.id}->a new LATER task"))
                continue
            body = TASK_BODY.format(summary=f"Expired {r.id} from session {r.doc.get('session')}: {r.doc.get('title')}. Converted by housekeeping (G-W3); read {r.path.relative_to(self.root).as_posix()}.")
            task = self.store.new(self._role("task"), {"title": _short(f"Expired {r.id}: {r.doc.get('title')}", 120), "pri": "LATER", "state": "open", "deps": [], "source": r.id, "created": self.today(), "moved": session, "updated": session}, body, session=session, actor=actor, mechanical=True)
            self._end(r.id, "baton" if r.kind.name == self.w.baton else "pause", "expired", {"expired_to": task.id}, session=session, actor=actor, op="hk.expire_batons", mechanical=True)
            made.append((f"baton expire {r.id}", f"{r.id}->{task.id}"))
        return made, []

    # -- append-only records (G-D10) ----------------------------------------------------

    @_waits
    def record_new(self, kind: str, title: str, body: str, raw: dict[str, str], *, session: str, actor: str, rid: str = "") -> Record:
        """A new decision or story, stamped when it is created, with the next free id or ``rid``
        (one this session reserved, or a never-used id of the series). A required key the caller left out
        is filled when its only possible value is the present: a date-typed key with today, a key-typed one with this session."""
        self._check(session, actor)
        k = self.store.config.kind(kind)
        if k.mode != "append-only" and not (G.statements(self) and kind == self.store.config.guards.stories):  # a statement is the one replaced record `record new` makes (CE-349)
            raise Refusal(f"{kind!r} is a {k.mode} kind", "use `task new` for board items; `record new` is for decisions and stories")
        if not body.strip():
            raise Refusal("an empty body", "pass the owner's words verbatim (for a story) or the decision and its reason")
        fields: dict[str, Any] = {"title": title}
        fields.update({key: coerce(k, key, v) for key, v in raw.items()})
        for key in ("actor", G.RULED_BY):  # DEC-324: an agent named `<harness>/<model>` is committed by its normalized name
            if isinstance(fields.get(key), str):
                fields[key] = committed_actor(fields[key])
        for key in k.required:
            if key not in fields and k.types.get(key) == "date":
                fields[key] = self.today()
            elif key not in fields and k.types.get(key) == "key":
                fields[key] = session
        if kind == self.w.decision and "actor" in k.required and fields.get("actor") in (None, ""):  # never a default: `actor` is fixed at creation (CE-321)
            raise Refusal("the decision has no `actor`: who decided is never guessed",
                          f"the owner's own words or choice: `--set actor=owner`; your own call: `--set \"actor={committed_actor(actor)}\"`, born {D.PROVISIONAL} (over MCP, the `actor` key of `fields`)")
        if kind != self.store.config.guards.words and not _owner_actor(fields.get("actor")):
            self._no_scratch([("title", title), *((f"`{key}`", str(v)) for key, v in raw.items()), ("body", body)])
        self._stale_after_check(fields, can_unset=False)
        if kind == self.store.config.guards.stories:
            self._story_checks(fields)  # after the defaults: a story recorded today needs no `--set date`
        if kind == self.store.config.guards.words and "G-I2" not in self.store.config.guards.off and (bad := G.words_problems(fields)):
            raise Refusal(f"the words record {bad[0]}", G.words_remedy(bad[0], new=True))
        if kind == self.w.decision:
            self._born_checks(fields)
        if kind == self.w.decision and self.w.board and D.as_list(fields.get("tasks")):
            fields["tasks"] = self._task_links(fields["tasks"], session)
        if kind == self.w.decision:
            for field in ("refs", "creates", "amends", "retires"):
                if D.as_list(fields.get(field)):
                    fields[field] = self._id_links(field, fields[field], session)
        if amends := G.amendments_in_new_text(body):  # every append-only kind, whatever `[guards] off` says (CE-147, DEC-125)
            raise Refusal(f"the {kind} {amends}", f"record the {kind}'s text without that line; once it exists, a later note goes in with `record amend <id> \"<text>\"`")
        self._cites_known(body, kind, session, own=rid.strip())  # G-D3's twin (CE-183)
        if kind == self.w.decision:  # no guard's twin, so on whatever `[guards] off` says (CE-149, DEC-126): only `decision supersede` makes a decision history
            preset = "`status`" if "status" in fields else "`decision_status: SUPERSEDED`" if str(fields.get(D.STATUS_KEY)) == "SUPERSEDED" else ""
            if preset:
                raise Refusal(f"the decision would be created with {preset}, which only `decision supersede` writes (a decision not superseded has no `status`; G-W4)",
                              f"record it with a `decision_status` that stands (not SUPERSEDED) and no `status`; then, if a later decision replaces it, `decision supersede <id> <new>` writes `{D.STATUS_KEY}: SUPERSEDED`, `status: deprecated` and both links together")
            if links := [f"`{k}`" for k in ("supersedes", "superseded_by") if k in fields]:  # CE-151: a link set here is one-sided, which G-D3 then fails
                raise Refusal(f"the decision would be created with {' and '.join(links)}, which only `decision supersede` writes, on both decisions at once (a one-sided link fails G-D3)",
                              "record it without `supersedes` or `superseded_by`; then `decision supersede <old> <new>` marks <old> SUPERSEDED and writes `superseded_by` on it and `supersedes` on <new> together")
        if kind == self.w.decision and "G-I3" not in self.store.config.guards.off and (bad := G.delegation_problems(fields, body)):
            raise Refusal(f"the decision {bad[0]}" + (f" (and {len(bad) - 1} more)" if len(bad) > 1 else ""),
                          f"for a ruling made on the owner's delegation (FRAMEWORK §6.5): `--set ruled_by=<who ruled>` (never `owner`, in any case) and an actor that is not the owner alone (`--set \"actor={G.DELEGATED_ACTOR}\"`), the body the owner's delegating words verbatim, then a `## Ruling` section holding the ruling; the owner's own decision has neither `ruled_by` nor `## Ruling`")
        if rid.strip():
            return self.store.create_many(kind, [(rid.strip(), fields, body.strip("\n") + "\n")], session=session, actor=actor, op="new")[0]
        return self.store.new(kind, fields, body.strip("\n") + "\n", session=session, actor=actor)

    def _accepts(self) -> bool:
        """The decision kind's `decision_status` enum holds ACCEPTED, or it declares none. A repo
        whose context.toml predates CE-187 lacks it: its owner decisions are born PROVISIONAL, as
        before, until the upgrade adds it (G-D0 names the line)."""
        allowed = self.store.config.kind(self._decision_kind()).enums.get(D.STATUS_KEY)
        return allowed is None or D.ACCEPTED in allowed

    def _born_status(self, fields: dict[str, Any]) -> str:
        """The `decision_status` a new decision is born with (CE-187, DEC-162): ACCEPTED for the
        owner's own (``decisions.owners_own``), where the enum allows it; else PROVISIONAL."""
        return D.ACCEPTED if D.owners_own(fields) and self._accepts() else D.PROVISIONAL

    def _born_checks(self, fields: dict[str, Any]) -> None:
        """`record new decision`'s status at birth (CE-187): none given is the born status
        (``_born_status``); PROVISIONAL on the owner's own decision is refused (it means an
        agent's call awaiting review, and an owner's word awaits nothing), and so is ACCEPTED on
        an agent's call (only `decision accept` marks a call reviewed, and logs it). BUILT,
        DEFERRED and REJECTED are taken as given: they say what became of the decision."""
        status = fields.get(D.STATUS_KEY)
        if status in (None, ""):
            fields[D.STATUS_KEY] = self._born_status(fields)
            return
        own = D.owners_own(fields)
        if str(status) == D.PROVISIONAL and own and self._accepts():
            raise Refusal(f"the decision is the owner's own (`actor: {fields.get('actor')}`, no `ruled_by`) but would be created PROVISIONAL, which means an agent's call awaiting review (DEC-162)",
                          f"drop `--set {D.STATUS_KEY}=PROVISIONAL`: an owner's decision is born {D.ACCEPTED}; pass BUILT, DEFERRED or REJECTED only if that is what became of it; an agent's own call takes the agent's actor (P8)")
        if str(status) == D.ACCEPTED and not own:
            ruled = f", `ruled_by: {fields.get(G.RULED_BY)}`" if fields.get(G.RULED_BY) is not None else ""
            raise Refusal(f"the decision is an agent's call (`actor: {fields.get('actor')}`{ruled}) but would be created {D.ACCEPTED}, which only a review gives it",
                          f"record it {D.PROVISIONAL} (or leave `{D.STATUS_KEY}` out); once it has been reviewed, `decision accept <id>` marks it {D.ACCEPTED} and logs who did")
        if str(status) == D.BUILT and not own and fields.get("actor") and not fields.get("imported_from"):
            raise Refusal(f"the decision is an agent's call (`actor: {fields.get('actor')}`) but would be created {D.BUILT}, which only a review and a closed task give it",
                          f"record it {D.PROVISIONAL}; once its task is closed and verified, `decision accept <id> --built` marks it {D.BUILT} and logs who reviewed it (DEC-388)")

    def _cites_known(self, text: str, what: str, session: str, own: str = "") -> None:
        """The write-time twin of G-D3's record citations (CE-183, DEC-205): refuse, before
        anything is written, append-only ``text`` that cites an id no record or alias has, or a
        `<id> § <heading>` its target lacks, as guards.py::record_refs would fail it at rest,
        since a stamped text is never edited. ``own``, the id being written, passes, and so do the
        ids this session reserved (DEC-206); another session's do not. Off with G-D3."""
        if "G-D3" in self.store.config.guards.off:
            return
        self._cites_refuse(what, G.new_text_refs(self, text, self._cite_allow(session, own)))

    def _cite_allow(self, session: str, own: str = "") -> frozenset[str]:
        """The ids the write-time twin of G-D3 lets pass beyond lint's set (DEC-206): ``own``, the id
        being written, and the ids this session reserved, not another session's."""
        allow = {own} if own else set()
        allow |= {rid for rid, s in self.store.reserved_ids().items() if s == session}
        return frozenset(allow)

    @staticmethod
    def _board_cites_refuse(what: str, bad: list[str], remedy: str = BOARD_CITES_REMEDY) -> None:
        """The refusal of a board item's citation lint G-D3 would fail (CE-213); the item is not stamped, so it says so."""
        if bad:
            raise Refusal(f"the {what} cites {bad[0]}" + (f" (and {len(bad) - 1} more)" if len(bad) > 1 else ""), remedy)

    @staticmethod
    def _cites_refuse(what: str, bad: list[str]) -> None:
        if bad:
            raise Refusal(f"the text of the {what}, at {bad[0]}" + (f" (and {len(bad) - 1} more)" if len(bad) > 1 else ""), CITES_REMEDY)

    def _no_scratch(self, texts: list[tuple[str, str]]) -> None:
        """Refuse, before anything is written, a (what, text) pair an agent writes that cites a
        scratch file (``guards.scratch_cites``): a record cites what every clone holds, a repo
        directory called `scratchpad` with a tracked file in it included (CE-370). A pause's in-flight
        text, resume step, deferred steps and rows are not read: a pause describes this machine's
        own tree, where the file is, and a refusal there can cost the pause (CE-376)."""
        for what, text in texts:
            if paths := [p for p in G.scratch_cites(text or "") if not self._tracked_scratchpad(p)]:
                raise Refusal(f"the {what} cites a scratch file, {paths[0]}" + (f" (and {len(paths) - 1} more)" if len(paths) > 1 else ""), SCRATCH_REMEDY)

    def _tracked_scratchpad(self, path: str) -> bool:
        """Whether ``path``, relative to the root, lies in a `scratchpad` directory that holds a tracked file."""
        m = re.match(r"(?!/|[A-Za-z]:)(.*?/scratchpad)/", path.replace("\\", "/"))
        return bool(m and L._git(self.root, "--literal-pathspecs", "ls-files", "--", m[1]))

    def _log_ids_known(self, texts: list[tuple[str, str]], session: str) -> None:
        """Refuse, before anything is written, a (what, text) pair bound for a log or ledger entry
        that holds an id with no record, or ids run together (CE-312). Off with G-D3."""
        if "G-D3" in self.store.config.guards.off:
            return
        allow = self._cite_allow(session)
        for what, text in texts:
            if bad := G.log_id_problems(self, text, allow):
                raise Refusal(f"the {what} {bad[0]}" + (f" (and {len(bad) - 1} more)" if len(bad) > 1 else ""), LOG_CITES_REMEDY)

    def _entry_cites_known(self, what: str, session: str, actor: str, *, entry: bool = True) -> BodyCheck | None:
        """G-D3's write-time twin for a write to a stored record's body (CE-183): the check
        store.py::Store.amend, ::Store.correct and ::Store.update run on the body as the write would
        leave it, before anything is written, refusing a citation that body adds and lint G-D3 would
        fail at rest (guards.py::added_refs): the amendment as it stands under its
        `- **<key> (<actor>):** ` prefix, or the correction in place with its `corrected:` entry, which
        echoes the anchor. With ``entry``, line 1 is the new amendment's first line; without (a
        correction), the text's first line. None when G-D3 is off."""
        if "G-D3" in self.store.config.guards.off:
            return None
        allow = self._cite_allow(session)
        head = f"\n- **{session} ({actor}):** "  # store.py::amended's entry, whose later lines are indented

        def check(rid: str, before: str, after: str) -> None:
            if entry and head in after:
                first = after[: after.rfind(head) + 1].count("\n") + 1
            else:  # the text's first line, as `record new` counts it: a body is written below a blank line
                first = len(after) - len(after.lstrip("\n")) + 1
            self._cites_refuse(what, G.added_refs(self, before, after, allow, first, appendonly=True))
        return check

    def _stale_after_check(self, fields: dict[str, Any], *, can_unset: bool) -> None:
        """G-D4's freshness half at write time (CE-155, DEC-203, DEC-204; FRAMEWORK §9.3): a
        `stale_after` being written must be an absolute instant (``guards.instant``) that has not
        passed by ``Engine.now``, the reading ``guards.stale`` makes, so a write never leaves G-D4
        red. Only the key being written is read, whatever the record's liveness; off with G-D4."""
        if G.STALE_AFTER not in fields or "G-D4" in self.store.config.guards.off:
            return
        value = fields[G.STALE_AFTER]
        gone = "`--unset stale_after`" if can_unset else "leave it out"
        if value is None:
            raise Refusal("an empty `stale_after` would be written as null, which is not an absolute instant (G-D4)",
                          f"give a timestamp with its offset, e.g. `2026-12-01T00:00:00Z` (our profile, FRAMEWORK §9.3.1: OKF v0.3 reads a bare date as midnight UTC), or {gone}")
        when = G.instant(value)
        if when is None:
            raise Refusal(f"`stale_after: {value}` is not an absolute instant, so G-D4 would be red on it",
                          f"write it as a timestamp with its offset, e.g. `2026-12-01T00:00:00Z` (our profile, FRAMEWORK §9.3.1: OKF v0.3 reads a bare date as midnight UTC), or {gone}")
        now = self.now()
        if now > when:
            raise Refusal(f"`stale_after: {value}` has already passed (now is {now.isoformat(timespec='seconds')}), so G-D4 would be red on it",
                          f"give an instant still to come, e.g. `2026-12-01T00:00:00Z`, by which what it rests on is to be re-checked (FRAMEWORK §9.3), or {gone}")

    def _story_checks(self, fields: dict[str, Any]) -> None:
        """The write-time twins of G-I2 and G-I1, by the same checks: a story's provenance from the
        vocabulary, and goals that are the charter's, in the standard id form (`G-n`)."""
        off = self.store.config.guards.off
        new = G.statements(self)  # the owner's words kept apart: the story is an agent's statement (CE-349)
        problems = [] if "G-I2" in off else G.statement_problems(self, fields) if new else G.story_problems(fields)
        if "G-I2" not in off:
            if new:  # not read at rest: a retirement or a deprecation would turn another story red with no edit to blame
                gone = [str(w) for w in D.as_list(fields.get("words")) if (k := self.store.series_of(str(w))) and k.name == self.store.config.guards.words and not self._owner_words(str(w))]
                problems += [f"cites {w}, which no longer counts as the owner's words (every story citing it is retired, or it is not in its live state): to bring a withdrawn intent back, record the owner's new message and cite that; where {w} withdrew one thing and asks for another, add {w} by hand to `words` of a standing story that asks for it, and it counts again" for w in gone if not any(w in p for p in problems)]
            if str(fields.get("story_status")) == "retired":
                problems.insert(0, "would be created as `retired`, which only `record retire` sets (it records who retired a story and why)")
            preset = [f"`{k}`" for k in G.RETIRE_KEYS if k in fields] + (["`status: deprecated`"] if str(fields.get("status")) == "deprecated" else [])
            if preset:
                problems.insert(0, f"would be created with {preset[0]}, which only `record retire` writes")
            status = str(fields.get("story_status"))
            if not new and status in G.CONFIRMED and G.AGENT_ACTOR_RE.fullmatch(str(fields.get("actor") or "")):
                problems.insert(0, f"would be created `{status}` with an agent's actor, but an agent's reconstruction is created `unconfirmed` and only `record confirm` moves it on, with the owner's words")
        known, bad = G.known_goals(self)
        if known is not None and "G-I1" not in off:
            if not known:  # the charter is missing or yields no goal: no story's goals can be checked
                raise Refusal(f"no story can be checked against the charter: {bad[0].path}: {bad[0].message}", bad[0].remedy)
            problems += G.goal_problems(fields.get("goals"), known, legacy=False)  # the charter's own failures are lint's (G-I1)
        if problems:
            raise Refusal(f"the story {problems[0]}" + (f" (and {len(problems) - 1} more)" if len(problems) > 1 else ""), "pass `--set \"actor=agent (<who wrote it>)\"`, a `date` as YYYY-MM-DD or none for today, `story_status` from live, unspecified, unconfirmed (`retired`, `status: deprecated`, `supersedes` and `superseded_by` are set only by `record retire`), `--set words=[<id>, ...]` naming the words records or decisions the statement rests on (`record new words` first, when the owner's words are not recorded; or `--set invented=\"<the idea>\"` for an invented story), and `goals=[G-n, ...]` naming goals of the charter; a goal the charter lacks is an owner question (FRAMEWORK §6.2 step 2)" if new else "pass `--set actor=owner` (or `human:<id>`), a `date` as YYYY-MM-DD or none for today, `story_status` from live, unspecified, unconfirmed (`unconfirmed` for an agent's reconstruction, which only `record confirm` moves on; `retired`, `status: deprecated`, `supersedes` and `superseded_by` are set only by `record retire`), and `goals=[G-n, ...]` naming goals of the charter; a goal the charter lacks is an owner question (FRAMEWORK §6.2 step 2)")

    def stamp(self, ids: list[str], *, session: str, actor: str) -> str:
        """Freeze each record's body hash, once; all ids are checked before any is written."""
        self._check(session, actor)
        if not ids:
            raise Refusal("no ids to stamp", "name the decisions or stories whose text is final")
        for rid in ids:
            rec = self.store.get(rid)
            if rec.kind.mode != "append-only":
                raise Refusal(f"{rid} is a {rec.kind.mode} record", "only append-only records carry body_sha")
            if rec.doc.get("body_sha"):
                raise Refusal(f"{rid} is already stamped", "a stamp is never replaced; record changes with `context-engine record amend`")
        for rid in ids:
            self.store.stamp(rid, session=session, actor=actor)
        return f"stamped {len(ids)}: {_one(ids)}"

    @_waits
    def amend(self, rid: str, text: str | None, *, session: str, actor: str, speaker: str = "", see: str = "") -> str:
        """Append a dated entry under ``## Amendments``; the text above it never changes.

        ``speaker`` (CE-278, DEC-377, DEC-420): `owner` or `human:<id>` (``G.CONFIRM_BY_RE``, as `record
        confirm`'s `by`), whose words ``text`` is, verbatim. The header actor stays the agent that recorded
        it (true provenance); the engine writes the lead `owner's words (by owner): ` before the text and
        the `amend` op line records `speaker`. The decision-accept sweep (``decisions.hand_amendments``) does
        not count such an entry, lint (guards.py::spoken_entries) fails one with no op line, and the close
        digest quotes each one made this session (``_spoken_this_session``). The caller's word, logged with
        its actor, like `record confirm --by owner`: an agent never claims the owner for words it wrote.
        Refused when ``speaker`` is anything else, or when ``text`` already opens with the lead.

        On an owner's own decision (``decisions.owners_own``) an agent's amendment is refused (CE-286, DEC-377 (ii),
        DEC-403): an agent's call is its own decision (`record new decision ... --set refs=[<id>]`). Allowed there: an
        owner actor's amendment, ``speaker`` (the owner's words), and ``see`` (a decision id, `record amend --see`): the
        engine writes the whole entry, `see <id> (a call recorded as its own decision)`, no free text, refused unless that
        decision exists and its `refs` include ``rid``; the op line carries `see`, lint (guards.py::see_entries) checks it."""
        self._check(session, actor)
        if (wk := self.store.config.guards.words) and self.store.config.kind_for_id(rid).name == wk:
            raise Refusal(f"{rid} holds a message of the owner's, and a later message is its own record",
                          "record it with `record new <words kind>`, then add its id to `words:` of the story it bears on; a slip in this one is `record correct`")
        speaker = speaker.strip()
        see = (see or "").strip()
        if see:
            if speaker or (text or "").strip():
                raise Refusal("`--see` takes no text and no --speaker", "the entry is the engine's fixed pointer; record the call itself as a new decision with refs=[" + rid + "]")
            rec = self.store.get(rid)
            if rec.kind.name != self._role("decision"):
                raise Refusal(f"{rid} is not a decision", "`--see` points an owner's decision at the decision that carries an agent's call")
            sid, _ = self._decision(see)
            if rid not in D.link_ids(self.store.get(sid).doc, "refs"):
                raise Refusal(f"{sid} does not ref {rid}", f"`--see {sid}` points {rid} at a decision whose `refs` include it: record the call as a new decision with `--set refs=[{rid}]` first")
            self.store.amend(rid, okf.see_text(sid), session=session, actor=actor, see=sid, check=self._entry_cites_known(f"amendment to {rid}", session, actor))
            return f"{rid}: pointer to {sid} added under ## Amendments" + self._citers_note(rec.id)
        text = text or ""
        if okf.SPOKEN_LEAD_RE.match(text.lstrip()):
            raise Refusal("the text opens with the engine's owner's-words lead", "`--speaker` writes that lead itself; pass the words without it (and never write it by hand: lint fails an entry with no op line)")
        if okf.SEE_LEAD_RE.match(text.strip()):
            raise Refusal("the text is the engine's pointer entry", "`--see <id>` writes that entry itself; never type it (lint fails an entry with no op line)")
        rec = self.store.get(rid)
        if rec.kind.name == self._role("decision") and D.owners_own(rec.doc) and not speaker and not D.owners_own({"actor": actor}):
            raise Refusal(f"{rid} is the owner's own decision: an agent's call is never written as an amendment to it (DEC-377)",
                          f"record the call as a new decision with refs=[{rid}] (`record new decision ... --set refs=[{rid}]`), then `record amend {rid} --see <that decision>`; or, for the owner's words, `--speaker owner`")
        if not speaker and not _owner_actor(actor):
            self._no_scratch([("amendment", text or "")])
        if speaker and not G.CONFIRM_BY_RE.fullmatch(speaker):
            raise Refusal(f"`speaker: {speaker}` is neither `owner` nor `human:<id>`",
                          "--speaker says whose words the amendment is: `owner` or `human:<id>`, with their words verbatim; an agent's own call is amended without --speaker (or recorded as its own decision), never under the owner's name")
        self.store.amend(rid, text, session=session, actor=actor, speaker=speaker, check=self._entry_cites_known(f"amendment to {rid}", session, actor))  # G-D3's twin (CE-183)
        said = f" (the words of {speaker}; the close digest quotes them)" if speaker else ""
        return f"{rid}: amendment added under ## Amendments" + said + self._citers_note(rec.id)  # "" for a record that is no decision

    def correct(self, rid: str, after: str, text: str, *, session: str, actor: str) -> str:
        """A bracketed insertion into an append-only record (DEC-13): insert-only and logged; the
        stamp is kept, since it pins the words as typed."""
        self._check(session, actor)
        check = self._entry_cites_known(f"correction to {rid}, as its body would read with it", session, actor, entry=False)  # G-D3's twin (CE-183)
        _, inserted = self.store.correct(rid, after, text, session=session, actor=actor, check=check)
        return f"{rid}: inserted {inserted!r} after {after[-40:]!r}; `corrected:` logged under ## Amendments; body_sha unchanged (the words as typed)"

    def waive(self, rid: str, guard: str, text: str, reason: str, *, session: str, actor: str) -> str:
        """Sign off one exact text that one guard fails in one stamped append-only record (DEC-347, CE-239): a
        `waived:` amendment and a `waive` op line, after which lint skips that text for that guard in that
        record, on the lines up to the entry only (guards.py::record_waivers). Refused, writing nothing, when the
        guard cannot be waived, is off here, or fails nothing that the text holds, or when the entry's own line
        would add a red. Not owner words, so not a milestone: like `correct`, it goes into the next commit. The
        write-time twin of G-D3 (``_entry_cites_known``) is not run: the entry echoes the red text and would
        refuse itself."""
        self._check(session, actor)
        if guard not in G.WAIVABLE:
            raise Refusal(f"{guard} cannot be waived", f"only {', '.join(sorted(G.WAIVABLE))} reads append-only bodies at rest; fix what the guard names")
        if guard in self.store.config.guards.off:
            raise Refusal(f"{guard} is off here ([guards] off), so lint fails nothing to waive", "turn it on first, or leave the record as it is")
        pending = G.waiver_ops(self)
        pending[(rid, session, guard, text)] += 1
        left: list[str] = []

        def check(rid_: str, before: str, after: str) -> None:
            # G-D3 is the only member of G.WAIVABLE; a later guard adds a branch here
            old = set(G.one_record_cites(self, rid_, G.CITE_STUB + before, G.waiver_ops(self)))
            new = G.one_record_cites(self, rid_, G.CITE_STUB + after, pending)
            if not old - set(new):
                raise Refusal(f"{guard} fails nothing in {rid_} that {text!r} holds", WAIVE_COPY_REMEDY + "; a waiver signs off only a text the guard fails")
            entry_line = (G.CITE_STUB + after).count("\n")  # the entry is the last line: `after` ends in a newline
            mine = [p for p in new if p not in old and p.startswith(f"line {entry_line}:")]
            if mine:
                raise Refusal(f"the waiver's own line would add {mine[0]}", CITES_REMEDY)
            left[:] = new

        rec, count = self.store.waive(rid, guard, text, reason, session=session, actor=actor, check=check)
        return f"{rid}: waived {guard} on {text!r} ({count} in the body above it); `waived:` logged under ## Amendments; {guard} left in {rid}: {len(left)}"

    @_waits
    def retire(self, rid: str, why: str, *, by: str, superseded_by: str = "", session: str, actor: str) -> str:
        """Retire a story (FRAMEWORK §3.2): `story_status: retired` with the derived OKF
        `status: deprecated`, `superseded_by` on it and `supersedes` on its successor when one
        replaces it, and the reason as an amendment, all in one write. ``by`` says whose call it
        is: `owner` or `human:<id>`, whose words ``why`` is, or `agent`, only when a replacement
        story exists (``superseded_by``, a new record with the same words as typed). A retirement is
        never undone, nor redone: a story that a logged `retire` retired is refused, whatever its
        frontmatter says now. A story retired by hand, with no logged `retire`, may be retired here
        to record who and why."""
        self._check(session, actor)
        kind = self.store.config.guards.stories
        if not kind:
            raise Refusal("no kind holds the stories ([guards] stories is unset)", "set `stories` in [guards] of context.toml to the kind holding the stories (the kit's is `story`); `record retire` retires a story")
        prefix = self.store.config.kind(kind).prefix
        not_story = f"`record retire` retires a story ({prefix}-n); a decision is replaced with `decision supersede`, a criterion is retired in the criteria file"
        if self.store.config.kind_for_id(rid).name != kind:
            raise Refusal(f"{rid} is not a story", not_story)
        by, why, new = by.strip(), why.strip("\n"), superseded_by.strip()
        if not G.RETIRE_BY_RE.fullmatch(by):
            raise Refusal(f"`by: {by}` is none of `owner`, `human:<id>` or `agent`", "say whose call it is: `owner` (or `human:<id>`), with their words verbatim in `why`; or `agent`, with `superseded_by` naming the replacement story (a new record with the same words)")
        if not why.strip():
            raise Refusal("no reason", "pass `why`: the owner's words verbatim (`by owner`), or what was wrong with the story (`by agent`)")
        if by == "agent" and not new:
            raise Refusal(f"an agent retires a story only in favour of a replacement story (a new record with the same words), and no `superseded_by` names one for {rid}",
                          f"record the replacement story with `record new story` (the owner's words as they are, the right fields), then pass `superseded_by`; withdrawing {rid} is the owner's call: `by owner` with their words")
        apart = G.statements(self)  # the owner's words kept apart: a statement has no words of its own to compare (CE-349)
        cited: list[str] = []
        ignored: list[str] = []
        if apart and by != "agent":
            lead = LEADING_IDS_RE.match(why)  # only these: a later id may name words that still hold
            for ref in dict.fromkeys(ID_RE.findall(lead[1]) if lead else ()):
                if self._owner_words(ref, withdrawing=True):
                    cited.append(self.store.resolve(ref)[0])
                else:
                    ignored.append(ref)
            if not cited:
                raise Refusal(f"the owner's withdrawal of {rid} names no record holding their words",
                              f"record the words first (`record new <words kind> --set actor=owner`, or an owner decision), then open `--why` with the id and a colon, e.g. `--why \"SAID-n: <what they said>\"` (`SAID-n, SAID-m: ...` for several); an id after the colon is not taken")
        if new:
            if new == rid:
                raise Refusal(f"{rid} cannot supersede itself", "name the story that replaces it")
            if self.store.config.kind_for_id(new).name != kind:
                raise Refusal(f"{new} is not a story, so it cannot replace {rid}", f"name the {prefix}-n story that replaces it")

        line_keys: dict[str, dict[str, Any]] = {}

        def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
            o = recs[rid].doc
            done = G.logged_retires(self).get(rid)
            if done is not None:  # final, even when a hand edit has since undone it (G-I2 fails that)
                now = o.get("story_status")
                if now == "retired":
                    raise Refusal(f"{rid} is already retired (`record retire` in session {done.get('session')})", "a retirement is final: to bring the intent back, record it as a new story (`record new story`) with the owner's words")
                raise Refusal(f"{rid} was retired by `record retire` in session {done.get('session')}, and a hand edit has since made it `{now}`",
                              "a retirement is never undone: restore `story_status: retired` and `status: deprecated` from git (`git log -p` on the file); to bring the intent back, record a new story (`record new story`)")
            if cited and set(cited) <= set(map(str, D.as_list(o.get("words")))):
                raise Refusal(f"{', '.join(cited)} is what {rid} already rests on, so it does not withdraw it",
                              "record the owner's withdrawing words as their own record (`record new <words kind> --set actor=owner`) and name that id in `--why`")
            if new:
                n = recs[new].doc
                if n.get("story_status") == "retired":
                    raise Refusal(f"{new} is retired, so it cannot replace {rid}", "name a story that stands, or record the new story first (`record new story`)")
                if apart and by == "agent":
                    if n.get("invented"):  # an invented story carries no owner words on, so those would stop counting (``_owner_words``)
                        held = [str(w) for w in D.as_list(o.get("words"))]
                        raise Refusal(f"{new} is an invented story, so it cannot replace {rid} on an agent's call" + (f": {', '.join(held)} would stop counting as the owner's words" if held else ""),
                                      f"name a successor that is not invented and cites what {rid} cites, or edit {rid}'s statement by hand; withdrawing {rid} is the owner's call: `by owner` with their words")
                    missing = [w for w in D.as_list(o.get("words")) if str(w) not in [str(x) for x in D.as_list(n.get("words"))]]
                    if missing:
                        raise Refusal(f"{new} does not cite {', '.join(str(m) for m in missing)}, which {rid} rests on, so it is not {rid} recorded again", f"add {', '.join(str(m) for m in missing)} to `words` of {new} by hand (`context-engine commit <path>`), or retire {rid} `by owner` with their words")
                elif by == "agent" and not _same_words(o, n):
                    raise Refusal(f"{new} does not carry {rid}'s words as typed, so it is not {rid} recorded again with the same words, and an agent retires a story only for that",
                                  f"record {rid} again with its body as it is (`record new story --file`, the right fields; redo any `record correct`), or, if the owner withdrew it or replaced it with new words, `by owner` with their words")
            o.set("story_status", "retired")
            o.set("status", "deprecated")
            keys = {rid: ["story_status", "status"]}
            if apart:  # what lint compares a later hand edit with (G-I2, CE-391)
                held = [*dict.fromkeys([*(str(w) for w in D.as_list(o.get("words"))), *cited])]
                line_keys[rid] = {"words": held, "kept": G.words_kept(self, G._stories(self), held, but=rid)}
            if cited:  # the words that withdrew it are what `why` finds it by
                o.set("words", line_keys[rid]["words"])
                keys[rid].append("words")
            if new:
                o.set("superseded_by", D.superseded_path(recs[new].path, recs[rid].path))
                n.set("supersedes", [*dict.fromkeys([*D.as_list(n.get("supersedes")), rid])])
                keys = {new: ["supersedes"], rid: [*keys[rid], "superseded_by"]}
            return keys

        head = f"retired (by {by}" + (f"; superseded by {new}" if new else "") + "): "
        # the successor first: its `supersedes` is idempotent, so if the story's write fails, a
        # retry (no story `retire` line logged yet) completes both
        self.store.update([*([new] if new else []), rid], mutate, session=session, actor=actor, op="retire", extra=line_keys, **({"log": {rid: head + why}} if apart else {"amend": {rid: head + why}}),
                          check=self._entry_cites_known(f"reason for retiring {rid}", session, actor))  # G-D3's twin (CE-183)
        tail = f"; took {', '.join(cited)} as the withdrawing words" if cited else ""
        tail += f"; ignored {', '.join(ignored)}: no record of the owner's words that stands" if ignored else ""
        tail += f"; superseded by {new}, which now supersedes {rid}" if new else ""
        return f"{rid}: retired by {by} (status: deprecated){tail}; the reason is under {'## Log' if apart else '## Amendments'}"

    @_waits
    def confirm(self, rid: str, words: str, *, by: str = "owner", status: str = "live", session: str, actor: str) -> str:
        """Confirm a story an agent reconstructed (FRAMEWORK §3.2, §11.4): `story_status:
        unconfirmed` becomes ``status`` (`live`, or `unspecified` while no criterion comes from it),
        with the confirmer's words as an amendment, in one write. ``by`` is `owner` or `human:<id>`,
        whose words ``words`` are, verbatim: an agent never confirms intent. The `actor` stays the
        agent's: provenance is never rewritten. A confirmation is not redone: a story that a logged
        `confirm` confirmed is refused, whatever its frontmatter says now. A reconstruction made
        `live` or `unspecified` by hand, with no logged `confirm`, may be confirmed here to record
        whose words confirmed it. A successor is confirmed in new words: words that confirmed a
        story it supersedes, directly or down the chain, are refused (DEC-66)."""
        self._check(session, actor)
        kind = self.store.config.guards.stories
        if not kind:
            raise Refusal("no kind holds the stories ([guards] stories is unset)", "set `stories` in [guards] of context.toml to the kind holding the stories (the kit's is `story`); `record confirm` confirms a story")
        prefix = self.store.config.kind(kind).prefix
        if self.store.config.kind_for_id(rid).name != kind:
            raise Refusal(f"{rid} is not a story", f"`record confirm` confirms a story ({prefix}-n) an agent reconstructed; a decision's status is `decision set`")
        if G.statements(self):
            raise Refusal(f"`record confirm` is not used where the owner's words are kept apart ({rid} is an agent's statement)",
                          f"record the owner's words with `record new <words kind> --set actor=owner`, add the new id to `words:` of {rid}, and set `story_status: live` by hand (`context-engine commit <path>`); lint (G-I2) checks it")
        by, words, status = by.strip(), words.strip("\n"), status.strip()
        if not G.CONFIRM_BY_RE.fullmatch(by):
            raise Refusal(f"`by: {by}` is neither `owner` nor `human:<id>`", "a story is confirmed in the words of the owner (or of a human the charter names): pass `by` as `owner` or `human:<id>`, with their words verbatim; an agent never confirms intent")
        if not words.strip():
            raise Refusal("no words", "pass the owner's words verbatim: what they said when they confirmed the story")
        if status not in G.CONFIRMED:
            raise Refusal(f"`status: {status}` is neither `live` nor `unspecified`", "confirm a story as `live`, or as `unspecified` while no criterion comes from it yet (G-T1)")

        def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
            d = recs[rid].doc
            now = str(d.get("story_status") or "")
            done = G.logged_confirms(self).get(rid)
            if done is not None:
                if now == "unconfirmed":
                    raise Refusal(f"{rid} was confirmed by `record confirm` in session {done.get('session')}, and a hand edit has since made it `unconfirmed`",
                                  "a confirmation stands: restore `story_status` from git (`git log -p` on the file); if the owner withdrew the story, `record retire` it with their words")
                raise Refusal(f"{rid} is already confirmed (`record confirm` in session {done.get('session')})", "nothing to do; more of the owner's words go in with `record amend`")
            if now == "retired":
                raise Refusal(f"{rid} is retired", "a retirement is final: to bring the intent back, record it as a new story (`record new story`) with the owner's words")
            who = str(d.get("actor") or "")
            if not G.AGENT_ACTOR_RE.fullmatch(who):
                raise Refusal(f"{rid}'s actor is `{who}`, not an agent's reconstruction, so there is nothing to confirm",
                              "`record confirm` confirms a story an agent reconstructed (`actor: agent (reconstructed from ...)`); an owner's story is recorded `live` at `record new`")
            if now not in ("unconfirmed", *G.CONFIRMED):
                raise Refusal(f"{rid} is `story_status: {now}`, none of unconfirmed, live, unspecified", "restore `story_status` from git (`git log -p` on the file)")
            # a successor is re-confirmed by asking the owner again, never by quoting the words that
            # confirmed a story it replaces, however far back the `supersedes` chain (DEC-66, CE-102);
            # the guard and its remedy for an owner who repeats themselves are DEC-98
            said = " ".join(words.split())
            seen, todo = {rid}, [str(s) for s in D.as_list(d.get("supersedes"))]
            while todo:
                pid = todo.pop(0)
                if pid in seen:
                    continue
                seen.add(pid)
                try:
                    old = self.store.get(pid).doc
                except Refusal:
                    continue  # a dangling link is G-I2's to report, not a reason to refuse here
                if said in confirmation_words(old.body):
                    raise Refusal(f"these are the words that confirmed {pid}, which {rid} replaces",
                                  f"a replaced reconstruction is confirmed by asking the owner again, never by quoting their earlier confirmation (FRAMEWORK §3.2): ask them to confirm {rid} and pass their new words; if they answer with the very same words, quote them with when and where they said them")
                todo += [str(s) for s in D.as_list(old.get("supersedes"))]
            d.set("story_status", status)
            return {rid: ["story_status"]}

        head = f"confirmed (by {by}" + ("; unspecified" if status == "unspecified" else "") + "): "
        self.store.update([rid], mutate, session=session, actor=actor, op="confirm", amend={rid: head + words},
                          check=self._entry_cites_known(f"confirmation of {rid}", session, actor))  # G-D3's twin (CE-183)
        return f"{rid}: confirmed by {by} (story_status: {status}); their words are under ## Amendments"

    # -- decisions (FRAMEWORK §6.5, CE-5) -----------------------------------------------

    def _decision_kind(self) -> str:
        return self._role("decision")

    def _is_decision(self, rid: str) -> None:
        if self.store.config.kind_for_id(rid).name != self._decision_kind():
            raise Refusal(f"{rid} is not a decision", f"name a {self.store.config.kind(self._decision_kind()).prefix}-n record")

    @_waits
    def supersede(self, old: str, new: str, *, session: str, actor: str) -> str:
        """``new`` replaces ``old``: both directions are written under one lock, and ``old``
        becomes SUPERSEDED with the derived OKF ``status: deprecated``. An owner's own decision is
        replaced only by the owner's own words or a ruling on their delegation (CE-360)."""
        self._check(session, actor)
        (old, was_old), (new, was_new) = self._decision(old), self._decision(new)
        if old == new:
            raise Refusal(f"{old} cannot supersede itself", "name the decision that replaces it")

        def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
            o, n = recs[old].doc, recs[new].doc
            have = D.superseded_ids(o.get("superseded_by"))
            if new in have:
                raise Refusal(f"{old} is already superseded by {new}", "nothing to do")
            if have:
                raise Refusal(f"{old} is already superseded by {have[0]}, and OKF v0.3 `superseded_by` names one replacement",
                              f"supersede that one instead (`decision supersede {have[0]} {new}`), or link {new} with `decision link {new} {old} --rel relaxes`")
            if str(n.get(D.STATUS_KEY)) in ("SUPERSEDED", "REJECTED"):
                raise Refusal(f"{new} is {n.get(D.STATUS_KEY)}, so it cannot replace anything", "supersede with a decision that stands, or record a new one first")
            if str(n.get(D.STATUS_KEY)) == "DEFERRED" and str(o.get(D.STATUS_KEY)) not in ("DEFERRED", "REJECTED"):
                raise Refusal(f"{new} is DEFERRED, so it settles nothing and cannot replace {old}",
                              f"{old} stands until a decision that stands replaces it; if the owner withdrew it, record those words as a decision of their own and supersede with that")
            if G.key_order_id(old) > G.key_order_id(new):  # CE-315: ids are issued in order, so a higher number is the newer decision
                raise Refusal(f"{old} is newer than {new}: the arguments look swapped (`decision supersede OLD NEW`, NEW replaces OLD)",
                              f"`decision supersede {new} {old}` if {old} replaces {new}; to undo a supersede already made, use the rollback (CE-215)")
            if D.owners_own(o) and not D.owners_own(n) and (n.get(G.RULED_BY) is None or G.delegation_problems(n.data, n.body)):
                raise Refusal(f"{old} is the owner's own decision and {new} is not, so {new} cannot make it stop counting",
                              f"if the owner changed their mind, record their words (`record new decision \"<title>\" --file <words.md> --set actor=owner`, or `ask answer`) "
                              f"and supersede {old} with that; if not, {old} stands: leave {new} as an agent's call with `refs=[{old}]`, or ask the owner (`ask new`)")
            o.set(D.STATUS_KEY, "SUPERSEDED")
            o.set("status", "deprecated")
            o.set("superseded_by", D.superseded_path(recs[new].path, recs[old].path))
            n.set("supersedes", [*dict.fromkeys([*D.as_list(n.get("supersedes")), old])])
            return {old: [D.STATUS_KEY, "status", "superseded_by"], new: ["supersedes"]}

        self.store.update([old, new], mutate, session=session, actor=actor, op="supersede")
        via = "".join(f" ({a} is an alias of {i})" for a, i in ((was_old, old), (was_new, new)) if a)
        return f"{old}: SUPERSEDED by {new} (status: deprecated); {new} supersedes {old}{via}" + self._citers_note(old)

    MIGRATIONS = ("superseded_by",)

    def migrate(self, key: str, *, apply: bool = False, session: str, actor: str) -> str:
        """`record migrate <key>` (CE-269, DEC-372): rewrite the one key OKF v0.3 changed the shape of,
        `superseded_by`, from the old list of ids to the replacement's file name, in every kind's records
        that hold it so. A dry run (the default) says each rewrite and writes nothing. ``apply`` makes
        them in one write, all validated before any is written, one `migrate` op line per file; the
        body and `body_sha` are never touched. Refused whole, before any byte, for another key, a value
        that names no id or two or more, an id naming no record of the same kind (aliases resolve), a
        target whose file name does not lead with its own id, or (apply) a kind still typing the key `list`."""
        self._check(session, actor)
        if key not in self.MIGRATIONS:
            raise Refusal(f"only `superseded_by` has a migration (OKF v0.3, CE-269), not `{key}`", "`record migrate superseded_by`")
        st = self.store
        amap = st.alias_map()
        files: dict[str, dict[str, Path]] = {}  # kind -> id -> path
        for kind in st.config.kinds.values():
            files[kind.name] = {rid: path for path in st._files(kind) if (rid := st._id_of(kind, path))}
        by_hand = "do it by hand (docs/runbooks/manual-mode/record-migrate.md): name the one replacement's file name in the record"
        plan: list[tuple[str, str, Path, Path, str, str]] = []  # id, kind, path, target path, old text, new value
        for kind in st.config.kinds.values():
            for rid, path in sorted(files[kind.name].items(), key=lambda kv: G.key_order_id(kv[0])):
                try:
                    value = st.read(path).get(key)
                except Exception:
                    continue  # the schema check reports an unreadable record
                if not (isinstance(value, list) and value or isinstance(value, str) and D._BARE_ID.match(value)):
                    continue
                ids = [str(v) for v in value] if isinstance(value, list) else D.superseded_ids(value)  # the one place the old list is still read (CE-271)
                if len(ids) != 1:
                    raise Refusal(f"{rid} `{key}` names {len(ids)} records ({', '.join(ids)}), and an OKF v0.3 path names one replacement", by_hand)
                ref = ids[0]
                hits = [ref] if ref in files[kind.name] else [h for h in amap.get(ref, []) if h in files[kind.name]]
                if len(hits) != 1:
                    raise Refusal(f"{rid} `{key}` names {ref}, which is no {kind.name} record", f"fix the link first; {by_hand}")
                target = files[kind.name][hits[0]]
                if D.superseded_ids(target.name) != [hits[0]]:
                    raise Refusal(f"{rid} `{key}` would name {target.name}, whose file name does not lead with its own id {hits[0]}", "rename the file to start with its id first")
                plan.append((rid, kind.name, path, target, ", ".join(ids) if isinstance(value, list) else str(value), D.superseded_path(target, path)))
        if not plan:
            return f"nothing to migrate: no record holds `{key}` as a list of ids"
        lines = [f"{rid}: {key} [{old}] -> {new}" for rid, _, _, _, old, new in plan]
        listed = sorted({k for _, k, *_ in plan if st.config.kind(k).types.get(key) == "list"})
        if not apply:
            tail = [f"set `{key} = \"path\"` in [kinds.{k}] types of context.toml before --apply" for k in listed]
            return "dry run, nothing written:\n" + "\n".join([*lines, *tail, f"run `record migrate {key} --apply` to write {len(plan)} record(s)"])
        if listed:
            raise Refusal(f"[kinds.{listed[0]}] types still types `{key}` as `list`, which the rewritten value is not", f"set `{key} = \"path\"` in [kinds.{listed[0]}] types of context.toml, then run it again")
        new_of = {rid: new for rid, _, _, _, _, new in plan}

        def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
            for rid, new in new_of.items():
                recs[rid].doc.set(key, new)
            return {rid: [key] for rid in new_of}

        with self.store.milestone():
            self.store.update(list(new_of), mutate, session=session, actor=actor, op="migrate")
        return f"migrated {len(plan)} record(s): " + "; ".join(lines)

    def decision_set(self, rid: str, raw: dict[str, str], *, session: str, actor: str, unset: tuple[str, ...] = ()) -> str:
        """Set or unset a decision's own frontmatter (`decision.set`, CE-32): `decision_status`
        (never to or from SUPERSEDED; never PROVISIONAL on the owner's own, CE-353), `reopen_if` (a REJECTED decision only), `tags`, `title`,
        `description` and keys no operation owns. Links, provenance and `answers` belong to other
        operations. An owner's own decision goes to REJECTED or DEFERRED only as ``_may_end`` allows (CE-367)."""
        self._check(session, actor)
        self._is_decision(rid)
        owned = [k for k in (*raw, *unset) if k in DECISION_OWNED]
        if owned:
            raise Refusal(f"`decision set` does not change a decision's `{owned[0]}`", DECISION_OWNED[owned[0]])
        kind = self.store.config.kind_for_id(rid)
        changes = {k: coerce(kind, k, v) for k, v in raw.items()}
        self._stale_after_check(changes, can_unset=True)
        if str(changes.get(D.STATUS_KEY)) == "SUPERSEDED":
            raise Refusal(f"`decision set` does not mark {rid} SUPERSEDED", f"use `decision supersede {rid} <new>`: it writes `superseded_by`, `supersedes` and `status: deprecated` with it")
        if str(changes.get(D.STATUS_KEY)) == D.ACCEPTED:
            if did := self._deferred_owner_decision(rid):
                raise Refusal(f"{rid} is the owner's decision but DEFERRED, so there is nothing to review", DEFERRED_YES.replace("{id}", did))
            raise Refusal(f"`decision set` does not mark {rid} {D.ACCEPTED}", f"use `decision accept {rid}`: it checks the decision is PROVISIONAL and logs the review (CE-187), and takes many ids and ranges in one call")

        if str(changes.get(D.STATUS_KEY)) == D.BUILT and not D.owners_own(self.store.get(rid).doc):
            raise Refusal(f"`decision set` does not mark {rid}, an agent's call, {D.BUILT}", f"use `decision accept {rid} --built` once its task is closed and verified: it records the reviewer and checks the task (DEC-388)")

        if str(changes.get(D.STATUS_KEY)) == D.PROVISIONAL and self._accepts() and D.owners_own(self.store.get(rid).doc):
            raise Refusal(f"`decision set` does not mark {rid}, the owner's own decision, {D.PROVISIONAL}: that means an agent's call awaiting review",
                          f"leave its status; if the owner changed their mind, record their words as a new decision and `decision supersede {rid} <new>`")

        def check(rec: Record) -> None:
            was = str(rec.doc.get(D.STATUS_KEY))
            if was == "SUPERSEDED" and (D.STATUS_KEY in changes or D.STATUS_KEY in unset):
                later = ", ".join(D.superseded_ids(rec.doc.get("superseded_by"))) or "<DEC>"
                raise Refusal(f"{rid} is SUPERSEDED by {later}, so its status is kept as history and does not change", f"a superseded decision stays superseded; to bring it back, record a new decision and `decision supersede {later} <new>`")
            now = str(changes.get(D.STATUS_KEY))
            if now in ("REJECTED", "DEFERRED") and now != was and D.owners_own(rec.doc) and not self._may_end(rec, was, session, actor):
                raise Refusal(f"{rid} is the owner's own decision, and nothing recorded this session says the owner ended it, so it is not marked {now}",
                              f"if the owner said so, record their words first: `record amend {rid} \"<their words>\" --speaker owner`, then run this again; "
                              f"if they decided something else instead, `record new decision \"<title>\" --file <words.md> --set actor=owner` (or `ask answer`), "
                              f"then `decision supersede {rid} <new>`; if they said neither, {rid} stands: ask them (`ask new`)")
            if "reopen_if" in changes or D.STATUS_KEY in changes or D.STATUS_KEY in unset:
                status = None if D.STATUS_KEY in unset else changes.get(D.STATUS_KEY, rec.doc.get(D.STATUS_KEY))
                reopen = None if "reopen_if" in unset else changes.get("reopen_if", rec.doc.get("reopen_if"))
                if reopen not in (None, "") and str(status) != "REJECTED":
                    if "reopen_if" in changes:
                        raise Refusal(f"`reopen_if` is for a REJECTED decision, and {rid} would be {status}", "set it with `decision_status=REJECTED`; a live decision's caveat is an amendment (`record amend`)")
                    raise Refusal(f"{rid} carries `reopen_if`, which only a REJECTED decision has", "unset it in the same call (`--unset reopen_if`): it named what would reopen a rejection that no longer stands")

        self.store.set(rid, changes, session=session, actor=actor, unset=unset, check=check)
        return f"{rid}: set {_one([*raw, *unset])}"

    def _may_end(self, rec: Record, was: str, session: str, actor: str) -> bool:
        """Whether an owner's own decision may be marked REJECTED or DEFERRED (CE-367): an owner actor, owner
        words recorded on it this session, or an import of this session still BUILT.

        Not checked: that the words really end the decision."""
        if D.owners_own({"actor": actor}):
            return True
        if any(rid == rec.id for rid, _, _ in self._spoken_this_session(session)):
            return True
        return bool(rec.doc.get("imported_from")) and str(rec.doc.get("session")) == session and was == D.BUILT

    def decision_accept(self, ids: list[str], *, owners: bool = False, covered_by: str = "", gap: bool = False, built: bool = False, session: str, actor: str) -> str:
        """Mark PROVISIONAL decisions reviewed: each becomes ACCEPTED (`decision.accept`, CE-187,
        DEC-162). ``ids`` are ids, aliases or ranges (`DEC-86..90`); ``owners`` adds every
        PROVISIONAL decision that is the owner's own (``decisions.owners_own``): the born-ACCEPTED
        rule applied to decisions recorded before it, except one whose `## Amendments` hold
        hand-written text (``decisions.hand_amendments``: not `corrected:`, `waived:` or an imported
        heading note): an amendment's actor is whoever recorded it, so the engine cannot tell an
        agent's call from owner words there. Such a decision stays PROVISIONAL and the reply names
        each one (id, how many amendments, by whom); an id given by name is accepted as ever, the
        caller's word that it was read (CE-251). All are checked before any is written, and
        the write logs ONE op line (`accept`, every id in ``ids`` and every file in ``paths``).

        It writes `accepted_by` (the caller's ``actor``) on each decision, so an acceptance names
        who made it and a reviewer's never reads as the owner's agreement, and `covered_by` (the
        owner record ``covered_by`` names, or `gap`) when either is given (CE-237, DEC-342,
        FRAMEWORK §6.5). A caller that is not the owner (its actor is not `human:<id>`) accepting
        an agent's call gives ``covered_by`` (a live story, a charter goal, or an owner's decision
        that stands, the test `ask decide` applies to its sources) or ``gap`` (no record covers
        the call and it is cheap to undo).

        ``built`` (CE-237, DEC-388) is the one path to BUILT for an agent's call: the decisions go to
        BUILT instead of ACCEPTED, from PROVISIONAL (reviewed and built in one write) or ACCEPTED
        (reviewed earlier). Ids only (not ``owners``), and never an owner's own decision (it moves on the
        owner's words: `record amend`, then `decision set`). Every decision must list at least one task in
        its `tasks`, and every task it lists must be closed by a close that is not housekeeping's
        (``mechanical``). A non-owner caller needs ``covered_by`` or ``gap`` for a call PROVISIONAL or
        ACCEPTED with no `accepted_by` (its basis was never checked), not for one ACCEPTED with it; an
        existing `covered_by` is never overwritten (a different one is refused); the open-question refusal
        applies to every call. `accepted_by` is the reviewer: the caller's actor from PROVISIONAL, kept
        as is on an ACCEPTED call, and for a pre-key ACCEPTED call the actor of the latest logged
        `accept` line naming it (none: refused). Who marked it BUILT is the op line's actor.
        Not checked under ``built``: that the task's work was verified (the caller's word, as
        *reviewed* is), and a task closed as dropped (indistinguishable from one finished): the caller
        answers for both.

        Refused, writing nothing: no id and no ``owners``; an id that names no decision; a
        decision that is not PROVISIONAL (named with its status: SUPERSEDED is history, BUILT a
        task carried out, ACCEPTED already reviewed); a decision kind whose enum lacks ACCEPTED;
        ``owners`` alone finding nothing, or finding only owner decisions held back (below); both ``covered_by`` and ``gap``; a ``covered_by`` that
        names no record or is not the owner's; a caller that is not the owner accepting an
        agent's call with neither; such a caller when the call's `refs` name an open question.
        Not checked: that a human reviewed the calls (only the caller knows; the op line and
        `accepted_by` record who said so), that the reviewer is not the maker, and that a `human:`
        caller really is the owner. Not a milestone (DEC-36 names none like it, and `decision
        set`, which it replaces for this, is none): its line rides along."""
        self._check(session, actor)
        if not ids and not owners:
            raise Refusal("no decisions to accept", "name the PROVISIONAL decisions reviewed, as ids or ranges (`DEC-86..90`), or pass `--owners` for every owner's decision still PROVISIONAL")
        if built and owners:
            raise Refusal("`--built` takes ids: the owner's decisions are not reviewed calls", "name the reviewed calls by id (`decision accept DEC-9 --built`); an owner's decision moves to BUILT on the owner's words (`record amend`, then `decision set`)")
        kind = self._decision_kind()
        if not self._accepts():
            raise Refusal(f"the {kind} kind's `{D.STATUS_KEY}` enum in context.toml has no {D.ACCEPTED}",
                          f"add {D.ACCEPTED} to the `{D.STATUS_KEY}` list in `enums` under [kinds.{kind}] (the kit's context.toml.template has the line; kit README § Upgrade)")
        heads = sorted(self.store.heads(kind), key=lambda r: int(r.id.rsplit("-", 1)[1]))
        known = {r.id for r in heads}
        named: list[str] = []
        missing: list[str] = []
        for ref in D.expand_ids(ids):
            rid, _ = self._decision(ref)
            (named if rid in known else missing).append(rid)
        if missing:
            raise Refusal(f"no decision {D.compact_ids(missing)}", "check the ids (`decision find`); a range must not span a number no decision has")
        named = list(dict.fromkeys(named))
        swept: list[str] = []
        held: list[str] = []  # CE-251: owner decisions whose amendments hold hand-written text, listed and left PROVISIONAL
        if owners:
            backing = G.amendment_backing(self)  # CE-286: an op-owned lead with no op line behind it is hand-written
            for r in heads:
                if str(r.doc.get(D.STATUS_KEY)) == D.PROVISIONAL and D.owners_own(r.doc) and r.id not in named:
                    (held if D.hand_amendments(self.store.get(r.id).doc.body, backing.get(r.id, collections.Counter())) else swept).append(r.id)
            if not swept and not named:
                if held:
                    raise Refusal(f"no owner's decision without amendments is PROVISIONAL; {self._held_said(held)}",
                                  "read each one's amendments (`decision show <id> --section Amendments`), then `decision accept <ids>` those whose amendments are the owner's words or reviewed calls")
                raise Refusal("no owner's decision is PROVISIONAL", "nothing to accept: an owner's decision recorded since CE-187 is born ACCEPTED")
        todo = named + swept
        docs = {r.id: r.doc for r in heads}
        covered_by = covered_by.strip()
        if covered_by and gap:
            raise Refusal("both `--covered-by` and `--gap`",
                          "give one: `--covered-by <owner record>` when a live story, a charter goal or an owner's decision that stands covers the calls, `--gap` when none does and they are cheap to undo (FRAMEWORK §6.5)")
        basis = D.GAP if gap else ""
        if covered_by:
            sid, own = self._owner_record(covered_by, G.known_goals(self)[0])
            if sid is None:
                raise Refusal(f"`--covered-by {covered_by}` names no record or charter goal", "name the owner record the acceptance rests on by its id")
            if not own and self._deferred_owner_decision(covered_by):  # CE-344
                raise Refusal(f"`--covered-by {covered_by}` is the owner's decision but DEFERRED, so it covers nothing", self._deferred_remedy(sid))
            if not own:
                raise Refusal(f"`--covered-by {covered_by}` is not an owner record (a live story, a charter goal, or an owner's decision that stands)",
                              "an agent's call covers nothing: cite the owner's record the calls follow from, or `--gap` when there is none and they are cheap to undo; otherwise ask the owner (FRAMEWORK §6.5)" + self._apart_hint())
            basis = sid
        calls = [i for i in todo if not D.owners_own(docs[i])]
        reviewers: dict[str, str] = {}
        if built:
            owned = [i for i in todo if D.owners_own(docs[i])]
            if owned:
                raise Refusal(f"`--built` does not take the owner's own decision{'s' if len(owned) > 1 else ''} {D.compact_ids(owned)}",
                              "an owner's decision moves to BUILT on the owner's words: `record amend` them, then `decision set <id> --set decision_status=BUILT`" + self._deferred_routes((i, docs[i]) for i in owned))
            self._built_tasks_closed(todo, docs)
            reviewers = self._built_reviewers(todo, docs, actor)
            for i in todo:
                had = docs[i].get(D.COVERED_BY)
                if basis and had and str(had) != basis:
                    raise Refusal(f"{i} is already covered by {had}, not {basis}", "drop `--covered-by`/`--gap`: an acceptance's basis is not overwritten when the call is marked BUILT")
        # the calls whose basis was never checked: PROVISIONAL, or (under --built) ACCEPTED with no `accepted_by`
        unbased = [i for i in calls if not built or not (str(docs[i].get(D.STATUS_KEY)) == D.ACCEPTED and docs[i].get(D.ACCEPTED_BY))]
        if calls and not D.owners_own({"actor": actor}):
            if unbased and not basis:
                raise Refusal(f"accepting the agent's call{'s' if len(unbased) > 1 else ''} {D.compact_ids(unbased)} as {actor}, who is not the owner, needs `--covered-by` or `--gap`",
                              "name the owner record that covers them with `--covered-by <id>` (an acceptance the owner gave in chat: record their words first, then cite that decision), or `--gap` for a cheap-to-undo call no record covers (FRAMEWORK §6.5)")
            waiting = [(i, q) for i in calls for q in self._open_questions(D.as_list(docs[i].get("refs")))]
            if waiting:
                raise Refusal("; ".join(f"{i} refs the open question {q}" for i, q in waiting) + ", so it waits for the owner's answer",
                              f"answer it first (`ask answer {waiting[0][1]}`); `decision accept` takes the call once the question is closed")

        def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
            ok = {D.PROVISIONAL, D.ACCEPTED} if built else {D.PROVISIONAL}
            wrong = [(i, str(recs[i].doc.get(D.STATUS_KEY))) for i in todo if str(recs[i].doc.get(D.STATUS_KEY)) not in ok]
            if wrong:
                said = "; ".join(f"{i} is {st}" + (f" (by {', '.join(D.superseded_ids(recs[i].doc.get('superseded_by')))})" if st == "SUPERSEDED" else "") for i, st in wrong)
                raise Refusal(f"only a {'PROVISIONAL or ACCEPTED' if built else 'PROVISIONAL'} decision is {'marked BUILT' if built else 'accepted'}: {said}",
                              "drop those ids and run it again: a SUPERSEDED decision is history, a BUILT one a task carried out, " + ("a DEFERRED or REJECTED one was not carried out" if built else "an ACCEPTED one already reviewed (`--built` marks it BUILT once its task is closed)") + self._deferred_routes((i, recs[i].doc) for i, _ in wrong))
            out: dict[str, list[str]] = {}
            for i in todo:
                doc = recs[i].doc
                doc.set(D.STATUS_KEY, D.BUILT if built else D.ACCEPTED)
                doc.set(D.ACCEPTED_BY, reviewers[i] if built else actor)
                if basis and not doc.get(D.COVERED_BY):
                    doc.set(D.COVERED_BY, basis)
                out[i] = [D.STATUS_KEY, D.ACCEPTED_BY, *([D.COVERED_BY] if basis and (not built or not docs[i].get(D.COVERED_BY)) else [])]
            return out

        self.store.update(todo, mutate, session=session, actor=actor, op=D.ACCEPT_OP, one_line=D.compact_ids(todo))
        said = f"{'built' if built else 'accepted'} {len(todo)}: {D.compact_ids(todo)} (one `{D.ACCEPT_OP}` op line)"
        return said + (f"; {self._held_said(held)}; accept each by id once read" if held else "")

    def decision_unaccept(self, ids: list[str], *, session: str, actor: str) -> str:
        """Take an agent's acceptance back (`decision.unaccept`, CE-282, DEC-397): each decision goes
        ACCEPTED -> PROVISIONAL and loses `accepted_by` and `covered_by`, which named a reviewer and a
        basis for an acceptance that no longer stands. ``ids`` are ids, aliases or ranges. It also takes
        a PROVISIONAL decision that still carries either key (a `decision set` back to PROVISIONAL
        left them: G-W4 fails it), which is the repair. One write, ONE op line (`unaccept`, every
        id in ``ids``, every file in ``paths``); the latest `accept` or `unaccept` line naming a decision
        is what G-W4 reads.

        Refused, writing nothing: no id; an id that names no decision; the owner's own decision
        (``decisions.owners_own``: it was never an agent's call awaiting review); a decision BUILT (a
        task carried it out), SUPERSEDED (history) or in any status but ACCEPTED, or PROVISIONAL with
        a stale key; a PROVISIONAL decision carrying neither key (nothing to undo). Not checked: why
        the acceptance is withdrawn (the caller's word). Not a milestone."""
        self._check(session, actor)
        if not ids:
            raise Refusal("no decisions to unaccept", "name the ACCEPTED decisions whose review no longer holds, as ids or ranges (`DEC-86..90`)")
        kind = self._decision_kind()
        known = {r.id for r in self.store.heads(kind)}
        named: list[str] = []
        missing: list[str] = []
        for ref in D.expand_ids(ids):
            rid, _ = self._decision(ref)
            (named if rid in known else missing).append(rid)
        if missing:
            raise Refusal(f"no decision {D.compact_ids(missing)}", "check the ids (`decision find`); a range must not span a number no decision has")
        todo = list(dict.fromkeys(named))

        def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
            bad: list[str] = []
            for i in todo:
                doc = recs[i].doc
                st = str(doc.get(D.STATUS_KEY))
                if D.owners_own(doc):
                    raise Refusal(f"{i} is the owner's own decision, never an agent's call awaiting review", "an owner's word is born ACCEPTED and nothing takes it back: record new words (`record amend`, or a decision that supersedes it)")
                if st == D.ACCEPTED or (st == D.PROVISIONAL and (doc.get(D.ACCEPTED_BY) or doc.get(D.COVERED_BY))):
                    continue
                bad.append(f"{i} is {st}" + ("" if st != D.PROVISIONAL else " with no `accepted_by` or `covered_by`, so there is nothing to undo"))
            if bad:
                raise Refusal("only an ACCEPTED decision (or a PROVISIONAL one still carrying `accepted_by`/`covered_by`) is unaccepted: " + "; ".join(bad),
                              "drop those ids and run it again: a BUILT decision a task carried out, a SUPERSEDED one is history")
            out: dict[str, list[str]] = {}
            for i in todo:
                doc = recs[i].doc
                doc.set(D.STATUS_KEY, D.PROVISIONAL)
                for key in (D.ACCEPTED_BY, D.COVERED_BY):
                    if doc.get(key) is not None:
                        doc.delete(key)
                out[i] = [D.STATUS_KEY, D.ACCEPTED_BY, D.COVERED_BY]
            return out

        self.store.update(todo, mutate, session=session, actor=actor, op=D.UNACCEPT_OP, one_line=D.compact_ids(todo))
        return f"unaccepted {len(todo)}: {D.compact_ids(todo)} (back to {D.PROVISIONAL}, `{D.ACCEPTED_BY}` and `{D.COVERED_BY}` removed; one `{D.UNACCEPT_OP}` op line)"

    def _built_tasks_closed(self, todo: list[str], docs: dict[str, Any]) -> None:
        """`decision accept --built`'s task check (CE-237, DEC-388): each decision lists at least one task
        in `tasks`, and each task it lists is `state: closed` with a latest `close` op line that is not
        housekeeping's (``mechanical``: it checked a commit's trailer, not the work). Refused naming the
        decision and the task; nothing is written."""
        last: dict[str, bool] = {}
        for _, op in G._ops(self):
            if isinstance(op, dict) and op.get("op") == "close" and op.get("id"):
                last[str(op["id"])] = op.get("mechanical") is True
        bad: list[str] = []
        for i in todo:
            tasks = [str(t) for t in D.as_list(docs[i].get("tasks"))]
            if not tasks:
                bad.append(f"{i} lists no task in `tasks`")
            for t in tasks:
                try:
                    tid, _ = self.store.resolve(t)
                    state = str(self.store.get(tid).doc.get("state"))
                except Refusal:
                    bad.append(f"{i} lists {t}, which is no task")
                    continue
                if state != "closed":
                    bad.append(f"{i}'s task {tid} is {state}, not closed")
                elif last.get(tid):
                    bad.append(f"{i}'s task {tid} was closed by housekeeping (`mechanical`), which verifies nothing")
        if bad:
            raise Refusal("only a call whose task is closed and verified is marked BUILT: " + "; ".join(bad),
                          "close and verify the task first (`task close`, with a verifier's pass), and link it (`decision link <id> <task>`); housekeeping's close does not count; a call no task carried out stays ACCEPTED")

    def _built_reviewers(self, todo: list[str], docs: dict[str, Any], actor: str) -> dict[str, str]:
        """Who reviewed each call being marked BUILT (``accepted_by``, CE-237, DEC-388): the caller from
        PROVISIONAL; the existing `accepted_by` of an ACCEPTED call (kept: the reviewer is not whoever
        marks it built); for one ACCEPTED with none (accepted before the key), the actor of the latest
        `accept` op line naming it. None found: refused, since G-W4 is already red on it."""
        out: dict[str, str] = {}
        by_line: dict[str, str] = {}
        for _, op in G._ops(self):
            if isinstance(op, dict) and op.get("op") == D.ACCEPT_OP and op.get("actor"):
                for n in (op.get("ids") if isinstance(op.get("ids"), list) else [op.get("id")]):
                    by_line[str(n)] = str(op["actor"])
        for i in todo:
            st, had = str(docs[i].get(D.STATUS_KEY)), docs[i].get(D.ACCEPTED_BY)
            if st == D.ACCEPTED and had:
                out[i] = str(had)
            elif st == D.ACCEPTED:
                if i not in by_line:
                    raise Refusal(f"no logged `accept` names {i}, so there is no reviewer to keep as `accepted_by`", f"G-W4 is already red on {i}: `decision unaccept {i}`, then run `decision accept {i} --built`")
                out[i] = by_line[i]
            else:
                out[i] = actor
        return out

    def _accepts_this_session(self, key: str) -> tuple[list[str], list[str]]:
        """(the agent calls this session's non-owner `accept` op lines took, their actors), in first-seen
        order (CE-237, DEC-391). A line is this session's by its `session`, an owner's by ``decisions.owners_own``
        on its `actor`; an owner's own decision, a record gone, or a call accepted `--covered-by` an owner
        record (not `gap`) is not a silent agent call and is left out (CE-284)."""
        if not self.w.decision:
            return [], []
        ids: list[str] = []
        actors: list[str] = []
        for _, op in G._ops(self):
            if not isinstance(op, dict) or op.get("op") != D.ACCEPT_OP or op.get("session") != key or D.owners_own({"actor": op.get("actor")}):
                continue
            for n in (op.get("ids") if isinstance(op.get("ids"), list) else [op.get("id")]):
                try:
                    doc = self.store.get(str(n)).doc
                except Refusal:
                    continue
                cov = doc.get(D.COVERED_BY)
                if cov and cov != D.GAP:  # covered by an owner record: the owner already holds the words, so it is not silent (CE-284)
                    continue
                if not D.owners_own(doc) and str(n) not in ids:
                    ids.append(str(n))
                    if str(op.get("actor")) not in actors:
                        actors.append(str(op.get("actor")))
        return ids, actors

    def _spoken_this_session(self, key: str) -> list[tuple[str, str, str]]:
        """(id, who, words) of each owner-spoken amendment this session's `amend` op lines (`speaker` set)
        recorded (CE-278, DEC-420), in log order: the words are read back from the entry under `## Amendments`
        (its header's session is ``key``), whitespace collapsed. A record gone, or an op line whose entry is no
        longer there (lint's, ``guards.py::spoken_entries``), is skipped."""
        out: list[tuple[str, str, str]] = []
        seen: set[str] = set()
        for _, op in G._ops(self):
            if not isinstance(op, dict) or op.get("op") != "amend" or op.get("session") != key or not op.get("speaker"):
                continue
            rid = str(op.get("id"))
            if rid in seen:
                continue
            seen.add(rid)
            try:
                body = self.store.get(rid).doc.body
            except Refusal:
                continue
            for m in AMENDMENT_ENTRY_RE.finditer(okf.get_section(body, "Amendments") or ""):
                if not m.group(0).startswith(f"- **{key} ("):
                    continue
                if c := okf.SPOKEN_LEAD_RE.match(m.group(1)):
                    out.append((rid, c.group(0)[len("owner's words (by "):].split("):", 1)[0], " ".join(m.group(1)[c.end():].split())))
        return out

    def _held_said(self, held: list[str]) -> str:
        """`held M with amendments to review: <id> (<k> by <actors>), ...`: every held id, never a count alone (CE-251)."""
        parts = []
        backing = G.amendment_backing(self)
        for i in held:
            labels = D.hand_amendments(self.store.get(i).doc.body, backing.get(i, collections.Counter()))
            parts.append(f"{i} ({len(labels)} by {', '.join(D.amendment_actors(labels))})")
        return f"held {len(held)} with amendments to review: {', '.join(parts)}"

    def _link_rel(self, target: str) -> str:
        if "::" in target or "/" in target:
            return "code"
        if ID_RE.fullmatch(target):
            try:
                kind = self.store.config.kind_for_id(target).name
            except Refusal:
                kind = None
            if kind in (self.w.board or ()):
                return "tasks"
            if kind == self._decision_kind():
                raise Refusal(f"{target} is a decision", "use `decision supersede` for a decision this one replaces, `--rel relaxes` for one it narrows (it also writes the other's `narrowed_by`), or `--rel refs` for one it only relates to")
        raise Refusal(f"cannot tell how {target!r} is linked", f"pass --rel, one of {', '.join(LINK_RELS)}")

    def _not_board(self, ref: str) -> bool:
        """``ref`` is no id of a `[working] board` kind; False where no board is set (CE-329)."""
        if not self.w.board:
            return False
        try:
            return self.store.config.kind_for_id(ref).name not in self.w.board
        except Refusal:
            return True

    @staticmethod
    def _not_board_refusal(ref: str) -> Refusal:
        return Refusal(f"{ref} is not a board item, and `tasks` links the work that carried a decision out",
                       "link a task or question id; for another record pass --rel refs (or creates, amends, retires), for code --rel code")

    def _task_links(self, value: Any, session: str) -> list[str]:
        """A new decision's `tasks` as stored: each a board item that exists, or an id this session reserved (CE-329)."""
        out: list[str] = []
        for ref in D.as_list(value):
            rid, _ = self.store.resolve(str(ref), strict=False)
            if self._not_board(rid):
                raise self._not_board_refusal(rid)
            if rid not in self._cite_allow(session):
                self.store.find(rid)
            out.append(rid)
        return list(dict.fromkeys(out))

    def _id_links(self, field: str, value: Any, session: str) -> list[str]:
        """A new decision's ``field`` as stored: each what `decision link` takes, or an id this session reserved (CE-368)."""
        out: list[str] = []
        for ref in D.as_list(value):
            rid, _ = self._resolve_target(str(ref))
            if rid not in self._cite_allow(session):
                if not ID_RE.fullmatch(rid):
                    raise Refusal(f"{rid!r} is not an id", f"`{field}` takes a list of ids like CE-3, US-2 or AC-7 (`--set {field}=[CE-3]`)")
                self._link_known(rid)
            out.append(rid)
        return list(dict.fromkeys(out))

    def _code_exists(self, target: str) -> None:
        """A `file` or `file::symbol` link names code: a repo file inside the root, case-exact, that
        names each part of the symbol (guards.py::code_link_problem, the rule G-T3 applies)."""
        problem = G.code_link_problem(G.Files(self.root), target)
        if problem:
            raise Refusal(*problem)

    def _criteria_read(self) -> tuple[set[str], list[tuple[str, str]]]:
        """The criterion ids of ``[working] criteria`` as lint reads them (``guards.criteria_rows``: the
        id leading each row of a table with `status` and source columns, indented or not, outside fenced
        code), and the problems that stop a row being read; both empty with no file (CE-150)."""
        path = self.root / self.w.criteria if self.w.criteria else None
        if path is None or not path.is_file():
            return set(), []
        rows, problems = G.criteria_rows(G._text(path))
        return {r.id for r in rows}, problems

    def _criteria(self) -> set[str]:
        """The criterion ids `decision link` and `why` accept: ``_criteria_read``'s."""
        return self._criteria_read()[0]

    # -- criteria rows (FRAMEWORK §3.3, §6.2 step 3, CE-42) ----------------------------------

    def _criteria_file(self) -> tuple[str, Path]:
        rel = self.w.criteria
        if not rel:
            raise Refusal("no `[working] criteria` file is set, so there is no criteria table to write", "set `criteria = \"docs/criteria.md\"` in [working] of context.toml (the kit ships docs/criteria.md)")
        p = self.root / rel
        if not p.is_file():
            raise Refusal(f"[working] criteria names {rel}, which does not exist", "fix the path, or create the file from the kit's docs/criteria.md")
        return rel, p

    @staticmethod
    def _cell(value: str, what: str) -> str:
        value = value.strip()
        if not value:
            raise Refusal(f"no {what} given", f"give the {what}")
        problem = CR.cell_problem(value, what)
        if problem:
            raise Refusal(problem, "write it on one line; a `|` is written `\\|`")
        return value

    def _criterion_checks(self, cid: str, *, status: str | None, source: str | None) -> tuple[str, list[str]]:
        """The write-time twins of the rest-time guards, calling the same checks (CE-25's design
        review, M): a status from G-T2's vocabulary, and `tested` or `manual` only for an id G-T2's
        claim scan finds claimed (``guards.claim_lines``); a source naming a story or decision
        (G-T6, ``guards.source_problems``). A twin whose guard is off is skipped as the guard is:
        with `[guards] tests` unset no claim is looked for, and with `[guards] stories` unset the
        source need only name an id (DEC-119). `manual` also needs an open board item naming the id
        (G-T8, CE-206). Returns (a note for the reply on what went unchecked, or '';
        the files claiming the id, each once, or [])."""
        g = self.store.config.guards
        note, files = "", []
        if status is not None:
            if status not in G.CRITERION_STATUSES:
                raise Refusal(f"`{status}` is not a criterion status", f"use one of {', '.join(G.CRITERION_STATUSES)} (FRAMEWORK §3.3)")
            if status in G.CLAIMED:
                if not g.tests:
                    note = "; claim not checked: [guards] tests is unset, so G-T2 is off"
                else:
                    found, _ = G.claim_lines(self)
                    if cid not in found:
                        raise Refusal(f"{cid} cannot be `{status}`: no test or driver under {', '.join(g.tests)} claims it (G-T2)",
                                      f"claim it in the test that checks it (the [guards] claim pattern; in pytest `@pytest.mark.criterion(\"{cid}\")`) once that test has been seen red with the behaviour broken (P7), then run this again; until then leave it `planned`")
                    files = list(dict.fromkeys(path for path, _ in found[cid]))
            if status == "manual" and "G-T8" not in g.off and self.w.board and G.unnamed_on_board(self, [cid]):
                raise Refusal(f"{cid} cannot be `manual`: no open board item names it (G-T8)",
                              f"`task new` the work that automates its driver and name {cid} in it, or name {cid} in a comment on the open task that will, then run this again")
        if source is not None:
            if not g.stories:
                if not G.ID_RE.search(source):
                    raise Refusal(f"{cid}'s source `{source}` names no id", "name the story or decision it comes from (FRAMEWORK §3.3)")
            else:
                known, names = G.source_ids(self)
                problems = G.source_problems(cid, source, known, names)
                if problems:
                    raise Refusal(problems[0][0] + " (G-T6)", problems[0][1])
        return note, files

    def _criterion_ids(self, raw: str) -> tuple[set[str], set[str]]:
        """(every id leading a body row of any table of the criteria file outside fenced code, indented or
        not, a criteria table or not (``guards.table_blocks``, the one table parser): a superset of the rows
        lint reads, so a row lint cannot read still holds its id (CE-150); every id a logged `criterion.new`
        line created): an id in either is never handed out again (P3)."""
        logged = {str(op.get("id")) for _, op in G._ops(self) if isinstance(op, dict) and op.get("op") == "criterion.new"}
        rows = {cells[0] for t in G.table_blocks(raw.replace("\r\n", "\n")) for _, cells in t.body if cells and G.ROW_ID_RE.fullmatch(cells[0])}
        return rows, logged

    @staticmethod
    def _criterion_prefixes(raw: str) -> list[str]:
        """The id prefixes leading the criteria tables' rows, sorted (one, or none, in a file the ops wrote)."""
        rows = [cells[0] for p in CR.places(raw) for _, cells in p.table.body if cells and G.ROW_ID_RE.fullmatch(cells[0])]
        return sorted({r.rsplit("-", 1)[0] for r in rows})

    def _next_criterion(self, raw: str) -> str:
        """The next criterion id: the rows' prefix (AC with none), above every row and every logged
        `criterion.new` (DEC-118)."""
        prefixes = self._criterion_prefixes(raw)
        if len(prefixes) > 1:
            raise Refusal(f"the criteria rows use {len(prefixes)} id prefixes ({', '.join(prefixes)}), so the next id is not clear", "pass --id with the next free id of the series you mean")
        prefix = prefixes[0] if prefixes else CR.PREFIX
        rows_all, logged = self._criterion_ids(raw)
        nums = [int(i.rsplit("-", 1)[1]) for i in rows_all | logged if i.rsplit("-", 1)[0] == prefix]
        return f"{prefix}-{max(nums, default=0) + 1}"

    def _free_criterion(self, cid: str, raw: str) -> None:
        if not re.fullmatch(G.ID_FORM, cid):
            raise Refusal(f"{cid!r} is not an id (a capital prefix, a dash, a number without a leading zero)", "give an id like AC-12, or leave --id out for the next free one")
        try:
            kind = self.store.config.kind_for_id(cid)
        except Refusal:
            kind = None
        if kind is not None:
            raise Refusal(f"{cid} is in the {kind.name} series ({kind.prefix}-n), not a criterion id", "give a criterion id, or leave --id out for the next free one")
        prefixes = self._criterion_prefixes(raw)  # CE-160: a second prefix leaves `criterion new` with no next id
        if prefixes and cid.rsplit("-", 1)[0] not in prefixes:
            raise Refusal(f"{cid} is outside the criteria rows' series ({', '.join(f'{x}-n' for x in prefixes)}): a row with a second prefix leaves every later `criterion new` without --id refused",
                          f"give an id of the rows' series ({', '.join(f'{x}-n' for x in prefixes)}), or leave --id out for the next free one")
        rows, logged = self._criterion_ids(raw)
        if cid in rows:
            raise Refusal(f"{cid} already leads a row of {self.w.criteria}", "ids are never reused (P3): leave --id out for the next free one; to change that row, `criterion set`")
        if cid in logged:
            raise Refusal(f"{cid} was created by an earlier `criterion new` (the op log says so), though no row has it now", "ids are never reused (P3): leave --id out for the next free one, or restore the row from git")

    def _criterion_write(self, p: Path, rel: str, raw: str, new: str, cid: str, want: dict[str, str]) -> None:
        """Write ``new`` over the criteria file, after reading it back as lint reads it
        (``guards.criteria_rows``): exactly one row ``cid``, with the cells ``want`` names (`source`,
        `status`), and every other row as it was; then refuse what G-D1, G-D5 or G-D8 would fail
        (CE-63). A row the op wrote that lint cannot read is refused, writing nothing."""
        before = [r for r in G.criteria_rows(raw.replace("\r\n", "\n"))[0] if r.id != cid]
        after = G.criteria_rows(new.replace("\r\n", "\n"))[0]
        mine = [r for r in after if r.id == cid]
        others = [r for r in after if r.id != cid]
        shift = lambda rows: [(r.id, r.source, r.status) for r in rows]
        if len(mine) != 1 or shift(others) != shift(before) or any(getattr(mine[0], k) != v for k, v in want.items()):
            raise Refusal(f"the row {cid} as written would not read back as one criterion row of {rel} with those cells", "nothing was written: write the row by hand (docs/runbooks/manual-mode/criterion-new.md) and report the table's shape as an engine bug")
        self._refuse_prose(p, new, f"the row {cid}")
        self.store.write_text(p, new)

    def criterion_new(self, text: str, source: str, *, status: str = "planned", under: str = "", rid: str = "", session: str, actor: str) -> str:
        """FRAMEWORK §6.2 step 3: append one criterion row, `| <id> | <text> | <source> | <status> |`
        in the table's own column order (other columns empty, a `claimed by` column filled with the
        claim found), to a criteria table of `[working] criteria`: the one under the heading
        ``under``, or the file's only one (never guessed, and rows only: DEC-117). Under the lock, with one `criterion.new` op line; every
        other byte of the file is unchanged. The id is ``rid``, or the next of the rows' series
        above every row and every logged `criterion.new` (`--id` from a block handed out by hand
        when sessions in separate worktrees draft at once: G-D2 and the duplicate-row check catch
        a clash after the merge). Refused, writing nothing: no criteria table led by an `id`
        column there (a heading or a table header is written by hand), several tables and no
        ``under``, a cell that would break the table, a source that is not a story or decision
        (G-T6), a status outside the vocabulary, `tested` or `manual` with no claim G-T2 finds, `manual`
        with no open board item naming the id (G-T8), an id already used or in a record series, a row that would not read back as one, and what
        G-D1, G-D5 or G-D8 would fail. Not a milestone: the next commit carries it (DEC-116).

        Not checked: that the criterion follows from its source (judgement, at intake); that a
        `retired` row names the decision that retired it, a `deviates` row its deviation entry,
        and that a story marked `sign-off: required` keeps its criteria `planned` (FRAMEWORK
        §3.3: no guard reads them yet); a `file::symbol` or an id the text cites (G-D3 and G-T3,
        in lint)."""
        self._check(session, actor)
        rel, p = self._criteria_file()
        text, source = self._cell(text, "criterion"), self._cell(source, "source")
        status = (status or "planned").strip()
        with self.store.lock():
            raw = self._utf8(p, rel)
            place = CR.target(raw, under)
            src, st, txt = place.columns
            if txt in (0, src, st):
                raise Refusal(f"the table at line {place.table.head} of {rel} has no column for the criterion's words", "give it a `criterion` column by hand, then run it again")
            if rid.strip():
                cid = rid.strip()
                self._free_criterion(cid, raw)
            else:
                cid = self._next_criterion(raw)
            note, files = self._criterion_checks(cid, status=status, source=source)
            cells = [""] * len(place.table.header)
            cells[0], cells[txt], cells[src], cells[st] = cid, text, source, status
            if files and CR.CLAIMED_BY in place.table.header:
                cells[place.table.header.index(CR.CLAIMED_BY)] = files[0]
            new = CR.append(raw, place, cells)
            self._criterion_write(p, rel, raw, new, cid, {"source": source, "status": status})
            self.store.log("criterion.new", cid, p, session, actor, ["row"])
        where = f" under `{place.heading}`" if place.heading else ""
        return f"{cid}: {status} row added to {rel}{where} (from {source}){note}"

    def criterion_set(self, cid: str, *, status: str = "", text: str = "", source: str = "", claimed_by: str = "", session: str, actor: str) -> str:
        """Rewrite the given cells (status, text, source) of the one row ``cid`` leads in a criteria
        table of `[working] criteria`, under the lock, with one `criterion.set` op line naming the
        columns changed: only those cells change, and a `claimed by` cell. That cell takes
        ``claimed_by``, a file claiming the id, on a `tested` or `manual` row; without it, a row
        becoming one keeps a cell naming a claiming file, else gets the first (CE-314). The row keeps its other bytes and its
        line ending, and every other line is unchanged. The checks are `criterion new`'s, on the
        values that change; refused too for an id that leads no row or two, and when nothing would
        change (a status is compared as lint reads it, so `**Planned**` is already `planned`). Not
        a milestone.

        Not checked: as `criterion new`; and which status moves are sensible (a `retired` row set
        back to `planned` is not refused: ids are never reused, so the row is the only place it
        can come back)."""
        self._check(session, actor)
        rel, p = self._criteria_file()
        cid = cid.strip()
        given: dict[str, str] = {}
        if status.strip():
            given["status"] = status.strip()
        if text.strip():
            given["text"] = self._cell(text, "criterion")
        if source.strip():
            given["source"] = self._cell(source, "source")
        claimed_by = self._cell(claimed_by.replace("\\", "/"), "claiming file") if claimed_by.strip() else ""
        if not given and not claimed_by:
            raise Refusal("nothing to set", "pass --status, --text, --from or --claimed-by")
        with self.store.lock():
            raw = self._utf8(p, rel)
            found = CR.rows_of(raw, cid)
            if not found:
                raise Refusal(f"{cid} leads no row of a criteria table in {rel}", "name a criterion that is a row; a new one is `criterion new`")
            if len(found) > 1:
                raise Refusal(f"{cid} leads {len(found)} rows of {rel} (lines {', '.join(str(n) for _, n, _ in found)})", "ids are never reused (P3): give the later row the next free id by hand, then run this again")
            place, n, cells = found[0]
            src, st, txt = place.columns
            column = {"status": st, "text": txt, "source": src}
            changes: dict[int, str] = {}
            for k, v in given.items():
                c = column[k]
                have = cells[c] if c < len(cells) else None
                same = have is not None and (have.strip("`*").strip().lower() == v if k == "status" else have == v)
                if not same:
                    changes[c] = v
            if not changes and not claimed_by:
                raise Refusal(f"{cid} already says that (line {n})", "nothing to do")
            by = place.table.header.index(CR.CLAIMED_BY) if CR.CLAIMED_BY in place.table.header else None
            have = cells[by].strip("`") if by is not None and by < len(cells) else None
            now = changes.get(st)
            if claimed_by:
                now = given.get("status") or (cells[st].strip("`*").strip().lower() if st < len(cells) else "")
                if by is None:
                    raise Refusal(f"the table of {cid} in {rel} has no `{CR.CLAIMED_BY}` column", "add the column by hand, then run it again")
                if now not in G.CLAIMED:
                    raise Refusal(f"{cid} is `{now}`, and only a {' or '.join(f'`{s}`' for s in G.CLAIMED)} row names a claiming file", "pass --status tested or manual too")
            note, files = self._criterion_checks(cid, status=now, source=changes.get(src))
            if claimed_by:
                if self.store.config.guards.tests and claimed_by not in files:
                    raise Refusal(f"{claimed_by} does not claim {cid}", f"name a file that does: {', '.join(files)}")
                if have != claimed_by:
                    changes[by] = claimed_by
                if not changes:
                    raise Refusal(f"{cid} already says that (line {n})", "nothing to do")
            elif files and by is not None:
                if have not in files:
                    changes[by] = have = files[0]
                if others := [f for f in files if f != have]:
                    note += f"; also claimed in {', '.join(others)} (--claimed-by <file> chooses)"
            new = CR.rewrite(raw, n, changes)
            want = {k: v for k, v in (("status", changes.get(st)), ("source", changes.get(src))) if v is not None}
            self._criterion_write(p, rel, raw, new, cid, want)
            self.store.log("criterion.set", cid, p, session, actor, [place.table.header[c] for c in sorted(changes)])
        was = cells[st].strip("`*").strip().lower() if st < len(cells) else ""
        said = [f"status {was} -> {changes[st]}" if c == st else f"{CR.CLAIMED_BY} {changes[c]}" if place.table.header[c] == CR.CLAIMED_BY else f"{place.table.header[c]} rewritten" for c in sorted(changes)]
        return f"{cid}: {'; '.join(said)} ({rel} line {n}){note}"

    def link(self, rid: str, target: str, rel: str = "", *, session: str, actor: str) -> str:
        """Link a decision to a task, story, criterion, `file::symbol` or another record
        (`decision.link`). `relaxes` also writes the backlink `narrowed_by` on the other decision."""
        self._check(session, actor)
        rid, was = self._decision(rid)
        target, was_t = self._resolve_target(target)
        rel = rel or self._link_rel(target)
        if rel not in LINK_RELS:
            raise Refusal(f"--rel {rel!r} is not a link this operation writes", f"use one of {', '.join(LINK_RELS)}; `supersedes` is `decision supersede`")
        if rel == "tasks" and self._not_board(target):
            raise self._not_board_refusal(target)
        if rel == "code":
            self._code_exists(target)
        elif not ID_RE.fullmatch(target):
            raise Refusal(f"{target!r} is not an id", f"--rel {rel} links an id like CE-3, US-2 or AC-7")
        else:
            if rel == "relaxes":
                self._is_decision(target)
                if target == rid:
                    raise Refusal(f"{rid} cannot relax itself", "name the decision it narrows")
            self._link_known(target)
        ids = [rid, target] if rel == "relaxes" else [rid]

        def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
            d = recs[rid].doc
            have = D.as_list(d.get(rel))
            if target in have:
                raise Refusal(f"{rid} already has {target} in `{rel}`", "nothing to do")
            d.set(rel, [*have, target])
            changed = {rid: [rel]}
            if rel == "relaxes":
                t = recs[target].doc
                t.set("narrowed_by", [*dict.fromkeys([*D.as_list(t.get("narrowed_by")), rid])])
                changed[target] = ["narrowed_by"]
            return changed

        self.store.update(ids, mutate, session=session, actor=actor, op="link")
        via = "".join(f" ({a} is an alias of {i})" for a, i in ((was, rid), (was_t, target)) if a)
        return f"{rid}: {rel} + {target}" + (f"; {target}: narrowed_by + {rid}" if rel == "relaxes" else "") + via

    def _link_known(self, target: str) -> None:
        """Refuse an id that is neither a record nor a criterion row, as `decision link` and `record new` take it."""
        try:
            kind = self.store.config.kind_for_id(target)
        except Refusal:
            kind = None
        if kind is not None:
            self.store.find(target)  # refuses an id that is not a record
        elif target not in self._criteria():
            crit = f" or a criterion in {self.w.criteria}" if self.w.criteria else " (no `[working] criteria` file is set, so no criterion id can be checked)"
            unread = self._criteria_read()[1]
            hint = f"; lint cannot read part of {self.w.criteria} ({unread[0][0]})" if unread else ""
            series = ", ".join(k.prefix + "-n" for k in self.store.config.kinds.values())
            raise Refusal(f"{target} is not a record{crit}{hint}", f"link an id that exists: a record ({series}) or a criterion row of the criteria file")

    def unlink(self, rid: str, target: str, *, session: str, actor: str) -> str:
        """Remove one entry of a decision's `tasks` (`decision.unlink`), whether or not it names a record
        (CE-329), or a REJECTED decision's `code:` link that names no code any more (CE-393). No other
        link moves, and the body is untouched."""
        self._check(session, actor)
        rid, was = self._decision(rid)
        target = target.strip()
        gone, rel = target, "tasks"

        def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
            nonlocal gone, rel
            d = recs[rid].doc
            have = D.as_list(d.get("tasks"))
            if target not in have and target in D.as_list(d.get("code")):
                rel = "code"
                self._dead_code_link(rid, d, target)
                left = [v for v in D.as_list(d.get("code")) if v != target]
                if left:
                    d.set("code", left)
                else:
                    d.delete("code")
                return {rid: ["code"]}
            gone = target if target in have else self._resolve_target(target)[0]
            if gone not in have:
                field = next((f for f in D.LINK_FIELDS if gone in D.link_ids(d, f)), None)
                if field:
                    raise Refusal(f"{rid} links {gone} in `{field}`, not `tasks`", "only a `tasks` link, or a REJECTED decision's `code:` link to removed code, is taken out; any other link stays as history")
                raise Refusal(f"{rid} has no `tasks` link {target!r}", f"name one of its `tasks` ({', '.join(have) or 'it has none'})" + (f", or one of its `code:` links ({', '.join(code)})" if (code := D.as_list(d.get("code"))) and str(d.get(D.STATUS_KEY)) == "REJECTED" else ""))
            left = [v for v in have if v != gone]
            if str(d.get(D.STATUS_KEY)) == D.BUILT and not D.owners_own(d):
                which = "only task" if not left else "only closed task" if self._closed_task(gone) and not any(map(self._closed_task, left)) else ""
                if which:
                    raise Refusal(f"{gone} is the {which} of {rid}, an agent's call marked {D.BUILT}, which rests on a closed task (DEC-388)", f"link the task that built it first: `decision link {rid} <task>`")
            if left:
                d.set("tasks", left)
            else:
                d.delete("tasks")
            return {rid: ["tasks"]}

        self.store.update([rid], mutate, session=session, actor=actor, op="unlink")
        return f"{rid}: {rel} - {gone}" + (f" ({was} is an alias of {rid})" if was else "")

    def _dead_code_link(self, rid: str, d: Any, link: str) -> None:
        """Refuse to take ``link`` out of `code:` unless ``d`` is REJECTED and the link fails G-T3's rule, so
        no operation hides code that stands, or a decision that stands without its code (CE-393)."""
        if d.get("status") == "deprecated":
            raise Refusal(f"{rid} is superseded, so its links are kept as history and do not change", "nothing to do: G-T3 does not check them")
        if str(d.get(D.STATUS_KEY)) != "REJECTED":
            raise Refusal(f"{rid} is {d.get(D.STATUS_KEY)}, and a `code:` link is removed only from a REJECTED decision",
                          f"if the code moved, `decision relink {rid} {link} <file::symbol>`; if what it did is gone, `decision supersede {rid} <new>`")
        if G.code_link_problem(G.Files(self.root), link) is None:
            raise Refusal(f"{rid} is REJECTED but the code it links, {link}, still exists", "the link shows that code a rejected decision asked for still stands: remove the code first, or keep the link")

    def _closed_task(self, ref: str) -> bool:
        """``ref`` names a board item that is closed (CE-368)."""
        try:
            return str(self.store.get(self.store.resolve(ref, strict=False)[0]).doc.get("state")) == "closed"
        except Refusal:
            return False

    def _resolve_target(self, target: str) -> tuple[str, str | None]:
        """A link or `why` target with an alias resolved to its record. A `file::symbol`, a path
        and a criterion id are taken as given; so is anything no record carries as an alias."""
        target = target.strip()
        if "::" in target or "/" in target or target in self._criteria():
            return target, None
        return self.store.resolve(target, strict=False)

    def relink(self, rid: str, old: str, new: str, *, session: str, actor: str) -> str:
        """Replace one `code:` link of a current decision with another when the code moves
        (`decision.relink`, CE-35): in place, the new link checked as `link` checks it. Only
        `code:` moves: id links never do (ids are never reused), and a superseded decision's
        links are history."""
        self._check(session, actor)
        self._is_decision(rid)
        old, new = old.strip(), new.strip()
        if old == new:
            raise Refusal(f"the old and new link are the same ({old!r})", "nothing to do")
        self._code_exists(new)

        def mutate(recs: dict[str, Record]) -> dict[str, list[str]]:
            d = recs[rid].doc
            if d.get("status") == "deprecated":
                later = D.superseded_ids(d.get("superseded_by")) or ["<successor>"]
                cmds = " or ".join(f"`decision link {s} {new}`" for s in later)
                raise Refusal(f"{rid} is superseded, so its links are kept as history and do not change", f"link the code to the decision that replaced it: {cmds}")
            have = D.as_list(d.get("code"))
            if old not in have:
                field = next((f for f in D.LINK_FIELDS if old in D.link_ids(d, f)), None)
                if field:
                    raise Refusal(f"{rid} links {old} in `{field}`, not `code`", "only a `code:` link moves; an id is never reused, so an id link never goes stale")
                raise Refusal(f"{rid} has no `code:` link {old!r}", f"name one of its `code:` links ({', '.join(have) or 'it has none'}), or add a link with `decision link {rid} {new}`")
            d.set("code", list(dict.fromkeys(new if v == old else v for v in have)))
            return {rid: ["code"]}

        self.store.update([rid], mutate, session=session, actor=actor, op="relink")
        return f"{rid}: code {old} -> {new}"

    def _row(self, r: Record) -> str:
        d = r.doc
        who = ", ".join(str(x) for x in (d.get("actor"), d.get("decided")) if x)
        tags = D.as_list(d.get("tags"))
        return f"{r.id:<7} {str(d.get(D.STATUS_KEY)):<11} {d.get('title')}" + (f" ({who})" if who else "") + (f"  [{', '.join(tags)}]" if tags else "")

    @staticmethod
    def _links_to(d: Any, target: str) -> list[str]:
        """The link fields of ``d`` that name ``target``. A file matches its own `file::symbol`
        links, and `file::symbol` matches a link to the whole file."""
        out = []
        for f in (*D.LINK_FIELDS, "answers"):
            for v in D.link_ids(d, f):
                if v == target or ("::" in target and v == target.split("::")[0]) or ("::" not in target and v.startswith(target + "::")):
                    out.append(f)
                    break
        return out

    def find(self, text: str = "", tag: str = "", status: str = "", links_to: str = "") -> list[str]:
        """Decisions matching every filter given, one line each, by id (`decision.find`)."""
        kind = self._decision_kind()
        out = []
        alias = None
        if links_to:
            links_to, alias = self._resolve_target(links_to)
        recs = self.store.records(kind) if text else self.store.heads(kind)
        for r in sorted(recs, key=lambda r: int(r.id.rsplit("-", 1)[1])):
            d = r.doc
            if status and str(d.get(D.STATUS_KEY)).upper() != status.upper():
                continue
            if tag and tag not in D.as_list(d.get("tags")):
                continue
            if links_to and not self._links_to(d, links_to):
                continue
            if text and text.lower() not in " ".join(str(x) for x in (r.id, *D.as_list(d.get(ALIASES)), d.get("title"), d.get("description") or "", d.body)).lower():
                continue
            out.append(self._row(r))
        if alias:
            return [_resolved(alias, links_to).rstrip("\n"), *(out or ["no matching decisions"])]
        return out

    def _decision(self, ref: str) -> tuple[str, str | None]:
        """A decision named by its id or an alias; a refusal names the alias it followed."""
        rid, alias = self.store.resolve(ref)
        try:
            self._is_decision(rid)
        except Refusal as r:
            if alias:
                raise Refusal(f"{alias} is an alias of {rid}, which is not a decision", f"{r.remedy}; `task show {alias}` shows it") from None
            raise
        return rid, alias

    def decision_show(self, rid: str, section: str | None = None) -> str:
        """One decision: a head line, its links, then its body or one `## section` (`decision.show`)."""
        rid, alias = self._decision(rid)
        rec = self.store.get(rid)
        d = rec.doc
        top = _resolved(alias, rid) + f"{rid} · {d.get(D.STATUS_KEY)} · {d.get('title')}\n"
        top += "".join(f"{k}: {d.get(k)}\n" for k in ("actor", "decided", "session") if d.get(k))
        top += "".join(f"{k}: {', '.join(D.link_ids(d, k))}\n" for k in (ALIASES, *D.LINK_FIELDS, "tags", "answers") if D.link_ids(d, k))
        hand = D.hand_amendments(d.body, G.amendment_backing(self).get(rid, collections.Counter())) if D.owners_own(d) else []
        if hand:  # CE-251: an owner's acceptance covers its own words, not agent text under `## Amendments`
            top += f"amendments: {len(hand)} by {', '.join(D.amendment_actors(hand))} (not covered by an owner's acceptance)\n"
        body = d.body.replace("\r\n", "\n")
        if section:
            got = okf.get_section(body, section)
            if got is None:
                raise Refusal(f"{rid} has no `## {section}`", "show the decision without a section to see its headings")
            return top + f"\n## {section}\n\n{got}\n"
        return top + body

    def why(self, target: str) -> list[str]:
        """The decisions that link ``target`` (a task, story, criterion, decision or
        `file::symbol`), one line each with the field that links it (`why()`)."""
        target = target.strip()
        if not target:
            raise Refusal("no target given", "name a task, criterion, decision or `file::symbol`")
        target, alias = self._resolve_target(target)
        out = []
        for r in sorted(self.store.heads(self._decision_kind()), key=lambda r: int(r.id.rsplit("-", 1)[1])):
            via = self._links_to(r.doc, target)
            if via:
                out.append(f"{self._row(r)}  via {', '.join(via)}")
        if self.store.config.guards.words:  # the owner's words kept apart: the stories and tasks that cite the record too (CE-349)
            out += self._cited_by(target)
        if alias:
            return [_resolved(alias, target).rstrip("\n"), *(out or [f"no record links {target}" if self.store.config.guards.words else f"no decision links {target}"])]
        return out

    def _cited_by(self, target: str) -> list[str]:
        """The stories whose `words` hold ``target`` and the tasks whose `source:` holds it as a whole word (CE-349)."""
        out = []
        g = self.store.config.guards
        if g.stories and G.statements(self):
            for rid, _, doc in G._stories(self):
                if target in [str(w) for w in D.as_list(doc.get("words"))]:
                    out.append(f"{rid:<7} {str(doc.get('story_status')):<11} {doc.get('title')}  via words")
        word = re.compile(rf"(?<![\w-]){re.escape(target)}(?![\w-])")
        for r in sorted(self.board_heads(), key=lambda r: r.id):
            src = r.doc.get("source")
            if src and word.search(" ".join(str(x) for x in D.as_list(src)) if isinstance(src, list) else str(src)):
                out.append(f"{r.id:<7} {str(r.doc.get('state')):<11} {r.doc.get('title')}  via source")
        return out

    def decision_index(self) -> str:
        """The decision listing (FRAMEWORK §6.5), printed on demand and never stored (CE-185):
        grouped by status, then first tag, one line per decision, each link relative to the root."""
        name = self._decision_kind()
        rows = self.store.decision_rows(self.root)
        return D.render_index(rows, self.store.config.kind(name).enums.get(D.STATUS_KEY, ()))

    def deprecated_config(self) -> list[str]:
        """Orient's notice for config the engine no longer reads (CE-185, DEC-160): it still
        loads, so an adopter's upgrade breaks nothing, and this says what to remove."""
        out = []
        if self.w.decision_index:
            stored = (self.root / self.w.decision_index).exists()
            idx = Path(self.w.decision_index)
            meta = idx.name == "index.md" and idx.parent.as_posix() in self.store.bundle_dirs()  # a bundle's own index.md (OKF §8.1, CE-269)
            gone = (f" and replace the listing in {self.w.decision_index} with the bundle metadata (`okf_version`, `title`, `description`), which is no longer kept current"
                    if meta else f" and `git rm {self.w.decision_index}`, which is no longer kept current")
            out.append(f"- `[working] decision_index` is set, but the engine no longer writes a decision index (CE-185): "
                       f"delete the key from {CONFIG_NAME}" + (gone if stored else "")
                       + "; `context-engine decision index` prints the listing and `context-engine site build <dir>` publishes it")
        out += G.control_notices(self)  # a control byte in a stamped body that no edit can remove (CE-247)
        return out

    def mcp_mark(self) -> Path | None:
        """Where the MCP server marks this clone as seen (CE-177, DEC-258): ``mcp-seen`` in the
        lockfile's directory, which is never tracked. None when the lockfile sits at the root, so
        there is nowhere untracked to put it. Creates nothing. Not checked: that the file there was
        written by the server, not by hand."""
        d = (self.root / self.store.config.lockfile).parent
        return None if d == self.root else d / MCP_MARK

    def mark_mcp(self) -> None:
        """Write the MCP mark once (DEC-259): one line, the UTC time and the engine interpreter's
        posix path. Machine state, so not op-logged, and a failure to write it is swallowed: it
        must never fail the tool call that wrote it (DEC-263). Not checked: that the interpreter
        named is still the one registered."""
        try:
            path = self.mcp_mark()
            if path is None or path.exists():
                return
            self.store.private_dir()
            stamp = self.now().astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            path.write_text(f"{stamp} {Path(sys.executable).as_posix()}\n", encoding="utf-8", newline="\n")
        except OSError:
            pass

    def _plugin_key(self) -> str:
        """The ``enabledPlugins`` key ``context-engine@<marketplace>`` that enables the plugin here
        (CE-280), or ``""``: looked up in the repo's ``.claude/settings.local.json``, then
        ``.claude/settings.json``, then the user's ``settings.json`` (``CLAUDE_CONFIG_DIR``, else
        ``~/.claude``); the first file naming it decides, so a ``false`` there wins. Local files only;
        an unreadable or malformed file reads as not naming it."""
        user = claude_home()
        for f in (self.root / ".claude" / "settings.local.json", self.root / ".claude" / "settings.json", user / "settings.json"):
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
                plugins = doc.get("enabledPlugins") if isinstance(doc, dict) else None
                named = [(k, v) for k, v in plugins.items() if k.split("@")[0] == "context-engine"] if isinstance(plugins, dict) else []
            except (OSError, ValueError, RecursionError):
                continue
            if named:
                return named[0][0] if named[0][1] is True else ""
        return ""

    def plugin_enabled(self) -> bool:
        """Whether Claude Code's settings enable the context-engine plugin here (``_plugin_key``).
        Not checked: that the plugin is installed (``_plugin_installed``), or that its server starts."""
        return bool(self._plugin_key())

    def _plugin_installed(self, key: str) -> bool | None:
        """Whether Claude Code's install list (``installed_plugins.json``, version 2, under
        ``CLAUDE_CODE_PLUGIN_CACHE_DIR`` else ``<CLAUDE_CONFIG_DIR or ~/.claude>/plugins``) holds
        ``key`` for this clone (CE-359, DEC-475): a user or managed record, or a project or local one
        for this root, a parent of it, or the main checkout of this worktree. ``None`` is "cannot tell"
        (no alarm): an odd key or list, ``@synced``, a seed directory, a record of another scope, or a
        marketplace added from a local path, which Claude Code loads unrecorded. Not checked: that
        the install path exists, or that the plugin loads."""
        if not PLUGIN_KEY.fullmatch(key) or key.endswith("@synced") or os.environ.get("CLAUDE_CODE_PLUGIN_SEED_DIR"):
            return None
        top = Path(os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR") or claude_home() / "plugins")

        def norm(p: Path) -> str:
            return os.path.normcase(str(p.resolve()))

        try:
            doc = json.loads((top / "installed_plugins.json").read_text(encoding="utf-8"))
            if doc["version"] != 2:
                return None
            here = {norm(self.root)}
            m = re.match(r"gitdir: (.+)", (self.root / ".git").read_text(encoding="utf-8")) if (self.root / ".git").is_file() else None
            g = (self.root / m[1].strip()).resolve() if m else None
            if g and g.parent.name == "worktrees" and g.parents[1].name == ".git":
                here.add(norm(g.parents[2]))
            unsure = False
            for e in doc["plugins"].get(key, []):
                if e["scope"] in ("user", "managed"):
                    return True
                if e["scope"] not in ("project", "local"):
                    unsure = True
                    continue
                at = norm(Path(e["projectPath"]))
                if any(h == at or h.startswith(at.rstrip(os.sep) + os.sep) for h in here):
                    return True
            if unsure:
                return None
            known = top / "known_marketplaces.json"
            src = json.loads(known.read_text(encoding="utf-8")).get(key.split("@")[1], {}).get("source", {}).get("source") if known.is_file() else None
            return None if src in ("directory", "file") else False
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
            return None

    def plugin_missing(self) -> list[str]:
        """Orient's notice (CE-359, DEC-475) when the settings enable the plugin but the install list
        has no entry for this clone, so Claude Code may not load it. Empty when it cannot tell."""
        key = self._plugin_key()
        if not key or self._plugin_installed(key) is not False:
            return []
        return [f"- Claude Code's settings enable the plugin `{key}`, but this machine's install list has no entry for this repo, so Claude Code may not load it "
                f"(no MCP tools, hooks or `context-engine:` types): ask the owner to run `claude plugin install {key} --scope local` here and restart Claude Code; "
                "until then use the CLI, and the types in `.claude/agents/` by their bare names"]

    def mcp_unseen(self) -> list[str]:
        """Orient's notice while no MCP tool call has reached this clone (DEC-155, CE-177). With the
        plugin enabled (``plugin_enabled``) it says the server has not been called yet, with the
        install command only when the install list cannot rule it out (CE-280, CE-359), and nothing
        where ``plugin_missing`` speaks; otherwise it recommends the plugin, with its command. Not
        checked: a plugin enabled whose server fails to start reads as enabled."""
        path = self.mcp_mark()
        if path is None or path.exists():
            return []
        key = self._plugin_key()
        if key:
            installed = self._plugin_installed(key)
            if installed is False:
                return []
            hint = f"; if it was never installed on this machine, `claude plugin install {key} --scope local`" if installed is None and PLUGIN_KEY.fullmatch(key) and not key.endswith("@synced") else ""
            return ["- the context-engine plugin is enabled, but no MCP tool of it has run in this clone yet: the first call clears this; "
                    f"if its tools are missing, restart Claude Code (see `MCP_TIMEOUT`, kit README § Claude Code plugin){hint}; the CLI carries every operation meanwhile"]
        return [f"- no context-engine MCP tool has run in this clone: the plugin is recommended, `{K.PLUGIN_INSTALL}` "
                "(then restart Claude Code); the CLI carries every operation without it"]


    def import_log(self, path: str, *, session: str, actor: str, dry_run: bool = False) -> str:
        """Import a single-file decision log (FRAMEWORK §11.4): every entry keeps its number and
        its text, stamped, an id in another prefix taking the kind's with its old id as an alias;
        the rejected table's rows become REJECTED records. All or nothing; the dry run checks the
        aliases as the import does and prints the id map as a doc to save."""
        self._check(session, actor)
        kind = self.store.config.kind(self._decision_kind())
        src = Path(path) if Path(path).is_absolute() else self.root / path
        if not src.is_file():
            raise Refusal(f"no file {path}", "give the path of the single-file log (a copy, for a trial)")
        try:
            source = src.resolve().relative_to(self.root).as_posix()
        except ValueError:
            source = src.name
        amap = self.store.alias_map()
        before = {str(r.doc.get("title")): r.id for r in self.store.heads(kind.name) if r.doc.get("imported_from") and str(r.doc.get(D.STATUS_KEY)) == "REJECTED"}
        planned, notes, parsed = D.plan_import(src.read_bytes().decode("utf-8-sig"), kind.prefix, self.store.ids_in_use(kind), source, amap, before)
        for e in planned:  # the rule every write applies (G-D2), checked here so the dry run says what the import would
            for msg, _ in self.store.alias_problems(e.id, e.fields.get(ALIASES) or [], amap):
                raise Refusal(f"the log's entry {e.old} would become {e.id}, whose old id {msg.removeprefix('has alias ')}", "the old id cannot stay an alias: rename the entry in the copy (or, if the prefix is a kind's here, change that kind's prefix), then import again")
        items = []
        by_id = {e.id: e for e in planned}
        for e in planned:
            f = e.fields
            fields: dict[str, Any] = {"title": f["title"], "actor": f["actor"], "decided": f["decided"], "session": session, D.STATUS_KEY: f["decision_status"]}
            if f["decision_status"] == "SUPERSEDED":
                fields["status"] = "deprecated"
            fields.update({k: e.links[k] for k in D.LINK_FIELDS if e.links.get(k)})
            if e.links.get("superseded_by"):  # OKF v0.3: one path, the replacement's file name (CE-269); plan_import refused two
                fields["superseded_by"] = self.store.file_name(e.links["superseded_by"][0], {"title": by_id[e.links["superseded_by"][0]].fields["title"]})
            fields.update({k: f[k] for k in ("attribution", "imported_from", ALIASES) if f.get(k)})
            body = amended(e.body, f"imported heading note: {e.note}", session, actor) if e.note else e.body
            items.append((e.id, fields, body))
        review = [n for n in notes if "BUILT by default" in n]
        summary = "; ".join(n for n in notes if n not in review)
        after = "".join(f". {n}" for n in review)
        if dry_run:
            doc = (
                f"# Decision id map: {source} into {kind.dir}\n\nFROZEN. Printed by `context-engine decision import --dry-run` on "
                f"{self.today().isoformat()}, session {session}; the import gives each record below its id, and the old id, where "
                f"there was one, stays in its `{ALIASES}` (FRAMEWORK §11.4). Line numbers are those of {source}, the file this import read.\n\n{D.id_map(planned)}\n{D.layout(parsed)}"
            )
            return f"dry run, nothing written: would import {summary} into {kind.dir}{after}\n\nSave everything below this line as the id map's evidence doc, then import:\n\n{doc}"
        # each op line says whether the import wrote a heading note (CE-286): only a `note: true` line backs one (guards.py::amendment_backing)
        self.store.create_many(kind.name, items, session=session, actor=actor, op="import", extra={e.id: {"note": bool(e.note)} for e in planned})
        return f"imported {summary} into {kind.dir}, each stamped" + after

    # -- docs: freeze and archive (FRAMEWORK §6.7, §7.2, §7.3, CE-27) --------------------

    def _doc(self, path: str, markdown: bool = True) -> tuple[str, Path]:
        """A hand-written `.md` doc inside the root, as (repo-relative path, path): not a record,
        whose liveness is its state (§6.7: a closed item stays in place). `markdown=False` takes
        any other file too (`doc archive` moves other material unchanged, CE-96)."""
        raw = str(path).strip().replace("\\", "/")
        q = Path(raw)
        try:
            rel = (q if q.is_absolute() else self.root / q).resolve().relative_to(self.root.resolve()).as_posix()
        except (ValueError, OSError):
            raise Refusal(f"{path} is outside this repo's root ({self.root})", "give a path relative to the repo root") from None
        p = self.root / rel
        if not raw or not p.is_file():
            raise Refusal(f"there is no file {rel or path!r}", "give the doc's path relative to the repo root")
        if markdown and p.suffix.lower() != ".md":
            raise Refusal(f"{rel} is not a markdown doc", "freeze only `.md` docs (G-D4 reads no other); other material is archived whole with `doc archive`, unchanged")
        for k in self.store.config.kinds.values():
            if G._under(rel, (k.dir, *k.extra_dirs)):
                raise Refusal(f"{rel} is a {k.name} record, not a doc", "a record stays where it is (FRAMEWORK §6.7: a closed item keeps its file); its state is changed by its own operations")
        return rel, p

    @staticmethod
    def _utf8(p: Path, rel: str) -> str:
        try:
            return p.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            raise Refusal(f"{rel} is not UTF-8", "save it as UTF-8, then retry") from None

    def doc_freeze(self, path: str, note: str = "", *, session: str, actor: str) -> str:
        """FRAMEWORK §6.7 and §7.2: put `FROZEN <date> (session <key>): <note>` above the doc's
        liveness declaration, so G-D4 reads it as FROZEN; nothing else in it changes. A doc with
        no declaration in G-D4's window takes the line where `archive.opening` puts it (after its
        title, else first after its frontmatter, else as its first line, CE-172), and is refused,
        written nothing, if G-D4 would not then read it there. Refused for a doc already FROZEN,
        one declared by a frontmatter `liveness:` key, and one `[guards] liveness_given` declares
        (its opening lines are not this repo's to edit)."""
        self._check(session, actor)
        rel, p = self._doc(path)
        g = self.store.config.guards
        given, _ = G.given(self)
        if rel in given:
            raise Refusal(f"{rel}'s liveness is given in config ([guards] liveness_given {given[rel][1]} = {given[rel][0]}): its opening lines are not this repo's to edit", "change the `liveness_given` entry instead, if the owner of that file agrees")
        today = self.today().isoformat()
        with self.store.lock():
            text = self._utf8(p, rel)
            flat = text.replace("\r\n", "\n")
            own = G.declared(flat, g.liveness_lines)
            if own.problem:
                raise Refusal(f"{rel}: {own.problem}", "fix the declaration by hand first (G-D4)")
            if own.word is None:  # CE-172 (DEC-200..202): write the declaration, where G-D4 will read it
                at, where = A.opening(text)
                new = A.freeze(text, at, A.frozen_line(today, session, note.strip() or "below, the doc as it stood"))
                got = G.declared(new.replace("\r\n", "\n"), g.liveness_lines)
                if (got.word, got.line) != ("FROZEN", at):
                    raise Refusal(f"{rel} declares no liveness in its first {g.liveness_lines} lines, and a FROZEN line at line {at} would fall outside them", f"write `FROZEN {today} (session {session}): <why>` by hand within the first {g.liveness_lines} lines (docs/runbooks/manual-mode/doc-freeze.md), or raise [guards] liveness_lines")
                self.store.write_text(p, new)
                self.store.log("doc.freeze", rel, p, session, actor, ["liveness"])
                return f"{rel}: FROZEN {today} written on line {at}, {where}; it declared no liveness before, so G-D4 now reads it as FROZEN"
            if own.word == "FROZEN":
                raise Refusal(f"{rel} is already FROZEN (line {own.line})", "nothing to do: a frozen doc is never edited (FRAMEWORK §7.2)")
            if G.FM_LIVENESS_RE.match(flat.lstrip("\ufeff").split("\n")[own.line - 1]) and flat.lstrip("\ufeff").startswith("---"):
                raise Refusal(f"{rel} declares {own.word} in its frontmatter (`liveness:`, line {own.line}), where no line can go above it", f"set `liveness: FROZEN` by hand, and say when and why in the body (docs/runbooks/manual-mode/doc-freeze.md)")
            named = list(G._named(flat, g.liveness_lines, G._board_ids(self))) if self.w.board else []
            why = note.strip() or (f"{_one(named)} closed; below, the plan as it stood" if own.word == "ACTIVE-PLAN" and named else "below, the doc as it stood")
            self.store.write_text(p, A.freeze(text, own.line, A.frozen_line(today, session, why)))
            self.store.log("doc.freeze", rel, p, session, actor, ["liveness"])
        return f"{rel}: FROZEN {today} written on line {own.line}, above its {own.word} line; G-D4 now reads it as FROZEN"

    def doc_archive(self, path: str, to: str = "", why: str = "", lines: str = "", *, session: str, actor: str) -> str:
        """FRAMEWORK §7.3: move a tracked, committed doc, unrepaired, into the archive directory
        (`to`, else `[working] archive`), opened with `ARCHIVED <date>` (first after its
        frontmatter, whose `liveness:` key becomes FROZEN, or which opens with `liveness: FROZEN`
        when it has no such key and runs past G-D4's window: CE-154), and add its row to that directory's
        redirect table (`README.md`, made by the first archive there). Material that is not
        markdown moves byte for byte, with no ARCHIVED line: its row dates it. With `lines`
        (`A-B`), prune instead (CE-96): cut those lines of a markdown doc and append them
        unchanged to `<dir>/<stem>-pruned.md` under `## Pruned from <doc> on <date>`, with a row.
        Not a milestone (DEC-36): nothing is staged, and the next commit carries the writes with
        their op lines (a whole move shows in git as a rename). Nothing outside the archive is
        rewritten: the reply names each pointer G-D3 newly reports, to repoint by hand. The
        engine's own control files, `context.toml` and the op log, are refused (CE-158); so are
        a table or archive file with an uncommitted change no op line names, and a doc, archive
        file or table that changed while the archive ran (CE-154)."""
        self._check(session, actor)
        rel, p = self._doc(path, markdown=False)
        # CE-158 (CE-153, DEC-162): since CE-96 took other material, nothing refused the engine's own control files
        control = {CONFIG_NAME: "the engine's config", PurePosixPath(self.store.config.oplog.strip().replace("\\", "/")).as_posix(): "the engine's op log ([engine] oplog)"}
        if rel in control:
            raise Refusal(f"{rel} is {control[rel]}: moved, every later command would go on without it (no config, or a new op log)", "leave it where it is, since the engine reads it there; to keep an old copy, copy it by hand into the archive with its row (docs/runbooks/manual-mode/doc-archive.md)")
        md = p.suffix.lower() == ".md"
        span = _line_span(lines, rel) if str(lines).strip() else None
        if span and not md:
            raise Refusal(f"{rel} is not a markdown doc, so no passage of it is pruned", "archive it whole (drop --lines), or cut the passage by hand (docs/runbooks/manual-mode/doc-archive.md)")
        where = (to or self.w.archive).strip().replace("\\", "/").strip("/")
        if not where:
            raise Refusal("no archive directory given, and [working] has no `archive`", "pass --to <directory>, or set `archive = \"docs/archive\"` in [working] of context.toml")
        try:
            dest_dir = (self.root / where).resolve().relative_to(self.root.resolve()).as_posix()
        except (ValueError, OSError):
            raise Refusal(f"{where} is outside this repo's root ({self.root})", "archive into a directory inside the repo") from None
        if dest_dir in (".", ""):
            raise Refusal("the archive directory is the repo root", "archive into a directory of its own, e.g. docs/archive")
        for k in self.store.config.kinds.values():
            if G._under(dest_dir, (k.dir, *k.extra_dirs)):
                raise Refusal(f"{dest_dir} holds {k.name} records", "archive into a directory of its own, e.g. docs/archive")
        if PurePosixPath(rel).parent.as_posix() == dest_dir:
            raise Refusal(f"{rel} is already in the archive directory {dest_dir}", "nothing to do: nothing in an archive is moved again (FRAMEWORK §7.3)")
        if p.name == A.REDIRECTS and not span:
            raise Refusal(f"{rel} has the name of an archive's redirect table ({A.REDIRECTS})", f"archive it by hand under another name (docs/runbooks/manual-mode/doc-archive.md)")
        base = f"{p.stem}-pruned.md" if span else p.name
        dest = self.root / dest_dir / base
        today = self.today().isoformat()
        name = PurePosixPath(dest_dir, base).as_posix()
        table = self.root / dest_dir / A.REDIRECTS
        with self.store.lock():
            # AC-83: every check and every read before the first write, so a refusal writes nothing
            if dest.exists() and not span:
                raise Refusal(f"{dest_dir}/{p.name} exists already", "archive into another directory with --to, or by hand under a dated name (docs/runbooks/manual-mode/doc-archive.md)")
            if not self._git("ls-files", "--", rel).strip():
                raise Refusal(f"{rel} is not tracked by git", "commit it first (an archive moves tracked material, `git mv`, so its history follows it), or delete it if it was never worth keeping")
            if self._git("status", "--porcelain=v1", "--", rel).strip():
                raise Refusal(f"{rel} has uncommitted changes", "commit them, or undo them, first: an archive moves the material as it stands in git, never repaired (FRAMEWORK §7.3)")
            # CE-154 (DEC-227): the table and the archive file it appends to may carry only what an
            # uncommitted op line names (an earlier archive's own writes), never a hand edit
            others = [f"{dest_dir}/{A.REDIRECTS}"] + ([name] if span else [])
            made = C.pending(self.root, self.store.config.oplog)
            for x in status_paths(self._git("status", "--porcelain=v1", "-z", "--untracked-files=all", "--", *others)):
                if x not in made:
                    raise Refusal(f"{x} has uncommitted changes no op line names",
                                  "commit them, or undo them, first: an archive appends its row (and a pruned passage) to the file as it stands, so a hand edit would ride into the archive's commit unseen")
            # CE-154 (DEC-228): what is read here is re-read before the first write
            seen = {q: (q.read_bytes() if q.is_file() else None) for q in (p, dest, table)}
            text = self._utf8(p, rel) if md else ""
            old = self._utf8(table, f"{dest_dir}/{A.REDIRECTS}") if table.exists() else None
            if span:
                kept, done = self._prune(rel, text, span, dest, name, today, session)
                row = A.redirect_row(f"{rel} lines {span[0]}-{span[1]}", base, today, session, why)
                how = ""
            elif md:
                window = self.store.config.guards.liveness_lines
                moved = A.archived(text, today, session, rel, window)
                if A.frontmatter(text) is None:
                    how = f"first line ARCHIVED {today}"
                elif A.frontmatter(moved) != A.frontmatter(text):  # CE-154 (DEC-226): a FROZEN key inserted
                    how = f"ARCHIVED {today} first after its frontmatter, which now opens with `liveness: FROZEN`"
                else:
                    how = f"ARCHIVED {today} first after its frontmatter" + (", whose `liveness:` is now FROZEN" if A.thawed_keys(text) else "")
                got = G.declared(moved.replace("\r\n", "\n"), window)
                if got.word != "FROZEN":
                    raise Refusal(f"{rel}'s archived copy would read as {got.word or 'no liveness'} to G-D4, not FROZEN: its frontmatter runs past G-D4's first {window} lines with its `liveness:` key outside them",
                                  "move the `liveness:` key to the top of the frontmatter by hand and commit it, then archive; or archive it by hand (docs/runbooks/manual-mode/doc-archive.md)")
                row = A.redirect_row(rel, base, today, session, why)
            else:
                how = "moved unchanged: not markdown, so no ARCHIVED line; its row dates it"
                row = A.redirect_row(rel, base, today, session, why)
            redirects = A.redirects(old, dest_dir, row)
            before = self._pointer_reds()
            for q, was in seen.items():  # a hand or another session may have written while G-D3 ran
                if (q.read_bytes() if q.is_file() else None) != was:
                    raise Refusal(f"{q.relative_to(self.root).as_posix()} changed while it was being archived",
                                  "nothing was written: run it again, and with --lines check the range against the doc as it is now")
            dest.parent.mkdir(parents=True, exist_ok=True)
            if span:
                self.store.write_text(dest, done)
                self.store.write_text(p, kept)
            elif md:
                self.store.write_text(dest, moved)
                p.unlink()
            else:
                self.store.write_bytes(dest, p.read_bytes())
                p.unlink()
            self.store.write_text(table, redirects)
            self.store.log("doc.archive", rel, p, session, actor, ["pruned" if span else "moved"])
            self.store.log("doc.archive", rel, dest, session, actor, ["archived"])
            self.store.log("doc.archive", rel, table, session, actor, ["redirect"])
            reds = _new_reds(before, self._pointer_reds(), {rel, name})
        if span:
            out = f"{rel}: lines {span[0]}-{span[1]} pruned into {name} under `{A.pruned_heading(rel, today)}`, row added to {dest_dir}/{A.REDIRECTS}"
        else:
            cfg = (self.root / CONFIG_NAME).read_text(encoding="utf-8") if (self.root / CONFIG_NAME).exists() else ""
            warn = f"; context.toml still names {rel}: point it at {name} or drop it, or lint is red (G-R1, G-D4)" if _names_path(cfg, rel) else ""
            out = f"{rel}: archived as {name} ({how}), row added to {dest_dir}/{A.REDIRECTS}{warn}"
        return out + _pointer_note(reds, name)

    def _prune(self, rel: str, text: str, span: tuple[int, int], dest: Path, name: str, today: str, session: str) -> tuple[str, str]:
        """`doc archive --lines`: (the doc without the passage, the archive file with the passage
        appended under its dated heading), after every check a prune makes, before any write
        (AC-148, DEC-123). Refused: a range past the doc's end, the whole doc (archive it whole), a range
        cutting into the frontmatter, a FROZEN doc (never edited, §7.2), a cut that changes what
        G-D4 reads in the doc itself (a declaration where it declared none included, whatever
        `[guards] liveness_given` gives it: CE-154, DEC-225), and a blank passage."""
        first, last = span
        n = A.line_count(text)
        if last > n:
            raise Refusal(f"{rel} has {n} lines, so --lines {first}-{last} runs past its end", "name lines the doc has, numbered from 1 as an editor numbers them")
        if first == 1 and last == n:
            raise Refusal(f"--lines {first}-{last} is the whole of {rel}", "archive it whole: drop --lines")
        fm = A.frontmatter(text)
        if fm is not None and first <= fm + 1:
            raise Refusal(f"--lines {first}-{last} cuts into {rel}'s frontmatter (lines 1-{fm + 1})", "prune lines below the frontmatter")
        given, _ = G.given(self)
        window = self.store.config.guards.liveness_lines
        own = G.declared(text.replace("\r\n", "\n"), window)
        if own.word == "FROZEN" or given.get(rel, ("",))[0] == "FROZEN":
            raise Refusal(f"{rel} is FROZEN", "nothing to do: a frozen doc is never edited (FRAMEWORK §7.2); archive it whole if it is in the way")
        kept, passage = A.cut(text, first, last)
        after = G.declared(kept.replace("\r\n", "\n"), window)
        if after.word != own.word:  # a cut never changes what the doc itself declares (CE-154, DEC-225)
            if own.word:
                raise Refusal(f"--lines {first}-{last} would leave G-D4 reading {after.word or 'no liveness'} in {rel}, which declares {own.word} on line {own.line}",
                              "keep the declaration, and the line that opens its block (a blank line, a heading or the frontmatter), out of the range")
            # a word in passing made a declaration, whatever liveness_given gives the doc
            also = f", and [guards] liveness_given ({given[rel][1]}) gives it {given[rel][0]}" if rel in given else ""
            raise Refusal(f"--lines {first}-{last} would make line {after.line} of {rel} a liveness declaration ({after.word}) where it declares none in its first {window} lines{also}",
                          f"choose a range that leaves that line where it opens no block in the first {window} lines (keep the line above it), or prune another passage")
        if not passage.strip():
            raise Refusal(f"--lines {first}-{last} of {rel} are blank", "name the passage to prune")
        prior = self._utf8(dest, name) if dest.exists() else None
        return kept, A.pruned(prior, passage, rel, today, session)

    def _pointer_reds(self) -> list[tuple[str, str]]:
        """G-D3's failures as (doc, message), in G-D3's order; none when `[guards] off` names G-D3.
        What a write adds to them (``_new_reds``) is what it left pointing at a path or heading
        that is gone (CE-96, DEC-121)."""
        if "G-D3" in self.store.config.guards.off:
            return []
        return [(f.path, f.message) for f in G.links(self)]

    # -- write-time prose checks (CE-63, INV-60) --------------------------------------------

    def _refuse_prose(self, path: Path, text: str, what: str) -> None:
        """Refuse to store ``text`` at ``path`` when it would add a failure that lint's G-D1, G-D5
        or G-D8 does not already report on the stored file (CE-63, INV-60): the same functions lint calls (``guards.prose_failures``), run on the text
        before it is written, so a write never stores what lint then rejects. A failure the file
        has already (a hand edit, a cap crossed before) is lint's to report, not this write's:
        failures are matched by guard and message with their numbers blanked, as a multiset.

        Not checked: what the other guards would say (lint, in the gate); a failure this write
        makes worse without adding one (a long note growing longer)."""
        rel = path.relative_to(self.root).as_posix()
        now = path.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n") if path.is_file() else None
        key = lambda f: (f.guard, re.sub(r"\d+", "#", f.message))
        had = collections.Counter(key(f) for f in G.prose_failures(self, rel, now)) if now is not None else collections.Counter()
        new = []
        for f in G.prose_failures(self, rel, text.replace("\r\n", "\n")):
            if had[key(f)]:
                had[key(f)] -= 1
            else:
                new.append(f)
        if new:
            f = new[0]
            more = f" (and {len(new) - 1} more)" if len(new) > 1 else ""
            raise Refusal(f"{what} would make {rel} fail {f.guard}: {f.message}{more}", f"{f.remedy}; nothing was written, so fix the text and run it again")

    # -- banner (FRAMEWORK §5.5 rule 2) -------------------------------------------------

    def _banner_note(self, text: str, seen_hash: str, session: str, *, cites: bool = True) -> tuple[str, L.Banner | None]:
        """The orientation note with ``text`` as its banner, and the banner it replaces; refused,
        writing nothing, for an empty text, a ``seen_hash`` that is not the banner's now, or a
        note lint would fail (CE-63). `banner set` and `session close --banner` both use it."""
        if not text.strip():
            raise Refusal("an empty banner", "write what is true now")
        path = self._path("handoff")
        note = path.read_bytes().decode("utf-8") if path.exists() else ""
        now = L.find_banner(note)  # None: the first banner, which `seen` = "none" vouches for
        if (now.sha if now else L.NO_BANNER) != seen_hash:
            where = f"now {now.sha}, key {now.key}" if now else f"there is no banner yet, so pass --seen {L.NO_BANNER}"
            raise Refusal(f"the banner changed since you read it ({where})", "re-read it with `banner show`, merge, and pass the new hash")
        if cites:  # the close checks it up front and skips it after its housekeeping, which may have expired a cited baton or pause
            self._refuse_banner_cites(text, "this banner", "drop each such line or rewrite it without the id (cite the decision that holds the rule), keep durable lines only, then pass the banner again")  # G-W14 (CE-324, DEC-444)
        new_note = L.replace_banner(note, session, text)
        self._refuse_prose(path, new_note, "this banner")  # CE-63: refuse what lint would fail, before writing
        return new_note, now

    def _refuse_banner_cites(self, text: str, what: str, remedy: str) -> None:
        """G-W14 (CE-324, DEC-444): refuse, writing nothing, a banner ``text`` with a line naming a closed
        task, question, baton or pause. Checked on the whole text, not only on what it adds (unlike
        ``_refuse_prose``): a stale line carried over from the old banner is refused too. Silent while
        `[guards] off` names G-W14."""
        if bad := G.banner_closed_cites(self, text):
            lines = "; ".join(f"banner line {k}: {', '.join(f'{i} ({s})' for i, s in hits)}" for k, hits in bad)
            raise Refusal(f"{what} names closed board items, which lint fails (G-W14): {lines}", f"{remedy}; nothing was written")

    @_milestone
    def banner_set(self, text: str, seen_hash: str, *, session: str, actor: str, cites: bool = True) -> str:
        """Replace the banner only if it is unchanged since ``seen_hash`` was read (AC-16). Under a closed
        key too: the clean close's step 3 sets the banner after the close (procedures Clean close, CE-310)."""
        self._check(session, actor, closed_ok=True)
        path = self._path("handoff")
        with self.store.lock():
            new_note, now = self._banner_note(text, seen_hash, session, cites=cites)
            path.parent.mkdir(parents=True, exist_ok=True)
            self.store.write_text(path, new_note)
            self.store.log("banner.set", session, path, session, actor, ["banner"])
            self._entitle(f"Banner: {text.strip().splitlines()[0].lstrip('-* ')}")
        new = self.banner()
        was, has = (len(now.text.splitlines()) if now else 0), len(new.text.splitlines())
        out = f"banner {'replaced' if now else 'written (the first)'} (lines {was} -> {has}), key {session}, new hash {new.sha}"
        # CE-76: say so when most of a long banner goes. JUDGEMENT: 10 lines
        # is a banner that holds more than the state of one session; wrong if real shrinks of
        # durable text slip under it, or routine closes trip it
        if now and was >= 10 and has * 2 < was:
            out += f"; WARNING: {was - has} of the old banner's {was} lines are gone from {self.w.handoff}: move any durable fact they held into a tracked doc (git history has the old text if it was committed)"
        try:
            cut = f"the rest: {BANNER_REST}]" in self.orient(session)
        except Refusal:  # orient needs what banner set does not (a ledger); the banner is written either way
            cut = False
        if cut:
            out +=f"; orient cuts this banner at its cap ({self.w.orient_max_bytes} bytes, after the must-act parts): trim it, or the rest is read only with `banner show`"
        return out

    def eol_lines(self) -> list[str]:
        """Orient's line-ending warning, only where a gate is set, since its content ids are what
        CRLF stales; it writes nothing (CE-318, DEC-270)."""
        gate = self.store.config.gate
        return [f"- {w}" for w in K.eol_warnings(self.root)] if gate.command or gate.parts else []

    # -- orient (FRAMEWORK §6.1) --------------------------------------------------------

    def waiting_lines(self) -> list[str]:
        """The owner words and decisions no commit holds yet: how many, which, whose, for how long, what
        takes them and what stops it now (CE-363)."""
        lines = C.waiting(self.root, self.store.config.oplog)
        ids = waiting_ids(lines)
        if not ids:
            return []
        ages = [waited(o) for o in lines]
        age = "of an unknown age" if None in ages else f"the oldest for {int(max(ages) // 60)} min"
        whose = ", ".join(dict.fromkeys(C.label(o["session"], C._lane(o)) for o in lines))
        out = [f"- {len(ids)} not committed: {ids_text(ids)} ({whose}), {age}; taken by the next commit of that session (`context-engine commit -m`), the next `session start`, "
               f"the plugin's hook when a turn ends in this checkout, or an engine write once the oldest has waited {WAIT_MAX // 60} min"]
        if why := C.blocked(self.root):
            out.append(f"- none of these can commit now: {why}")
        return out

    def gone_lines(self) -> list[str]:
        """The files that uncommitted op lines of any session name and the tree lacks, with what waits for them and
        the way back (``commit.gone_note``): every commit leaves them, so they stay in sight here."""
        log = self.root / self.store.config.oplog
        if not log.is_file() or not C._gone(self.root, log.read_bytes().decode("utf-8", errors="replace").splitlines()):
            return []  # no git process while every file is there
        pick = C.chosen(self.root, self.store.config.oplog, "", sweep=True)
        note = C.gone_note(C._Git(self.root), "HEAD", pick)
        return [f"- {note}; then `context-engine commit <each file named here> -m \"...\"` takes their op lines, whoever wrote them"] if note else []

    def undone_lines(self) -> list[str]:
        """The commits that put older versions back while the tree holds the newer, with the files and the way back (``commit.undone``, CE-371)."""
        out = []
        for sha, title, paths in C.undone(self.root, self.store.config.oplog):
            shown, more = paths[:8], len(paths) - 8
            names = shlex.join(shown)
            rest = f" and {more} more (`git show --stat {sha}` lists them)" if more > 0 else ""
            out.append(f"- {sha} {_short(title, 60)} put back older versions of {', '.join(shown)}{rest}, while the files here still hold the newer ones "
                       f"(a plain commit made from a stale index?): compare with `git diff HEAD -- {names}`; `context-engine commit {names} -m \"...\"` "
                       f"commits the work again; if it was meant, make these files match HEAD")
        return out

    def orient(self, session: str | None = None) -> str:
        """The session-start read in one response, never over ``orient_max_bytes`` (AC-17)."""
        led = self.read_ledger()
        b = self.banner()
        # Shown in this order; the cap's bytes go to the must-act parts (`first`) before the rest,
        # and the banner, last in line, takes what is left (CE-75, F29: docs/evidence/adhoc-dryrun-2026-10-14.md).
        # Only `Last close` comes after it (CE-195): a copy of a ledger entry, whole in the ledger,
        # never cuts the durable lines the banner now holds
        sections: list[Part] = []
        sections.append(Part(f"Banner ({b.key})" if b else "Banner", b.text if b else "no banner", BANNER_REST, rank=BANNER_RANK))
        sections.append(Part("Batons and pauses: do these first", "\n".join(self.carried_lines(session)) or "none", "`context-engine baton list`", rank=0))

        if gone := self.gone_lines():  # CE-363: no commit takes these until the file is back
            sections.append(Part("Files deleted by hand: their op lines are not committed", "\n".join(gone), "`git diff HEAD -- " + self.store.config.oplog + "`", rank=0))

        if undone := self.undone_lines():  # CE-371
            sections.append(Part("Commits that undid others' work", "\n".join(undone), "`git show --stat <the commit>`", rank=0))

        waiting = self.waiting_lines()
        if waiting:  # CE-363
            sections.append(Part("Owner words not committed yet", "\n".join(waiting), "`git diff HEAD -- " + self.store.config.oplog + "`", rank=0))

        others = [e for e in led.entries if e.kind == "open" and e.key != session]
        seen = self.last_active([e.key for e in others])
        sections.append(Part("Other open sessions: show the owner, one line each", "\n".join(f"- {e.key}, opened {e.field('opened')}" + _link_note(e) + (f"; last active {seen[e.key][0]} ({seen[e.key][1]})" if e.key in seen else "") for e in others) or "none", f'`grep -n "kind: open" {self.w.ledger}`', rank=0))
        mine = led.get(session) if session else None
        followed = mine.field(L.FOLLOWS) if mine else None
        continued = mine.field(L.CONTINUES) if mine else None
        if followed:  # CE-84: a follow-up session starts from what the closed one left
            sections.append(Part(f"Follows {followed}: what it closed with", "\n".join(self.follows_lines(led, followed)), f"the `## {followed}` entry in {self.w.ledger}", rank=1))
        elif continued:  # CE-195: the next turn of the same conversation starts from the last one's close
            lines = [f"- thread: {' > '.join([*L.thread(led, continued), session])}", *self.follows_lines(led, continued)]
            sections.append(Part(f"Continues {continued}: what it closed with", "\n".join(lines), f"the `## {continued}` entry in {self.w.ledger}", rank=1))
        closes = [e for e in led.entries if e.kind == "close"]
        last = max(closes, key=lambda e: key_order(e.key)) if closes else None
        if last is not None and last.key not in (followed, continued):  # CE-195, DEC-163: the digest is read here, not copied into the banner
            chain = L.thread(led, last.key)
            lines = ([f"- thread: {' > '.join(chain)}"] if len(chain) > 1 else []) + self.follows_lines(led, last.key)
            sections.append(Part(f"Last close {last.key}: what it closed with", "\n".join(lines), f"the `## {last.key}` entry in {self.w.ledger}", rank=LAST_CLOSE_RANK))
        named = ID_RE.findall(mine.field(L.TASKS) or "") if mine else []
        if named:  # CE-112: what the owner asked for, so the close is not judged from memory
            states = self._task_states(named)
            still = [rid for rid, state in states if state != "closed"]
            lines = [f"- {rid}: {state}" for rid, state in states]
            lines.append(f"- {len(still)} of {len(states)} still open" if still else "- every one is closed: do the clean close now")
            sections.append(Part("Tasks the owner asked for: close when every one is closed", "\n".join(lines), "`context-engine session tasks`", rank=0))

        work = tuple(k for k in self._board() if k != self.w.question)  # CE-243: a question is shown once, in the raise part
        sections.append(Part("Board: NOW and NEXT", "\n".join(self.list(pri="NOW", kinds=work) + self.list(pri="NEXT", kinds=work)) or "empty", "`context-engine task list`", rank=1))
        if held := self.held_due():  # CE-394: rank 1, so it never pushes a must-act part out of the cap
            sections.append(Part("Held tasks now due", "\n".join(held), "`context-engine task list --pri HOLD`", rank=1))
        due = self.rerank_due()
        if due:
            sections.append(Part("Rerank due: tell the owner", "\n".join(f"- {d}" for d in due) + "\n" + RERANK_HOW, RERANK_REST, rank=1))
        deferred = self.deferred_owner_decisions()
        if deferred:  # CE-344
            sections.append(Part("Deferred decisions: ask the owner to resolve them", "\n".join(deferred) + "\n" + DEFERRED_HOW, "`context-engine decision index`", rank=1))
        parked = self.parked_deps()
        if parked:  # CE-116
            sections.append(Part("Next work waits on parked items: tell the owner", "\n".join(parked), "`context-engine task show <id>`", rank=1))
        plans = self.plans_to_freeze()
        if plans:  # CE-97
            sections.append(Part("Plans to freeze: their items are closed", "\n".join(plans), "`context-engine lint` (G-D4)", rank=1))
        stories = self.unspecified_stories()
        if stories:  # CE-48
            sections.append(Part("Unspecified stories and the items G-T1 counts", "\n".join(stories), "`context-engine lint` (G-T1)", rank=2))
        owed = self.housekeeping_owed()
        if owed:  # CE-6, DEC-136: the hook only shows what is owed; the session runs it
            sections.append(Part("Housekeeping owed", "\n".join(owed), "`context-engine hk run start --check`", rank=1))
        foreign = self.foreign_lines(session)
        if foreign:  # CE-101
            sections.append(Part("Foreign commits to reconcile", "\n".join(foreign), "procedures.md § Reconciling foreign commits", rank=2))
        templates = self.unfilled_templates()
        if templates:  # CE-121
            sections.append(Part("Templates still unfilled: ask the owner", "\n".join(templates), "kit README § 2a", rank=2))
        charter = self.unconfirmed_charter()
        if charter:  # CE-136
            sections.append(Part("Charter unconfirmed: ask the owner", "\n".join(charter), "FRAMEWORK §11.4", rank=2))
        deprecated = self.deprecated_config()
        if deprecated:  # CE-185: config that still loads but is no longer read
            sections.append(Part("Deprecated config: tell the owner", "\n".join(deprecated), "FRAMEWORK §6.5", rank=2))
        eol = self.eol_lines()
        if eol:
            sections.append(Part("Line endings: tell the owner", "\n".join(eol), "kit README § 2a", rank=2))
        missing = self.plugin_missing()
        if missing:  # CE-359: enabled is not installed, and the mark of an earlier install does not clear it
            sections.append(Part("Plugin enabled but not installed: tell the owner", "\n".join(missing), "kit README § Claude Code plugin", rank=2))
        unseen = self.mcp_unseen()
        if unseen:  # CE-177, DEC-155: setup registers the MCP server; the first tool call clears this
            sections.append(Part("MCP server not seen: plugin enabled, not called yet" if self.plugin_enabled() else "MCP server not seen: the plugin is recommended", "\n".join(unseen), "kit README § Claude Code plugin", rank=2))
        branch = self.branch_lines(session)
        if branch:  # CE-400
            sections.append(Part("Branch", "\n".join(branch), "procedures.md § Push and CI", rank=2))
        upstream = self.upstream_lines()
        if upstream:  # CE-114
            sections.append(Part("Upstream", "\n".join(upstream), "`git status -sb`; `git reflog show @{upstream}`", rank=2))
        owed_ci = self.ci_owed_lines()
        if owed_ci:  # CE-267: the verdict on the last push is the next session's to record
            sections.append(Part("CI verdict owed", "\n".join(owed_ci), "`git reflog show @{upstream}`; procedures.md § Push and CI", rank=1))

        pending, overdue = self._pending_asks(led)
        qs = {q.id: q for q in self._questions()}
        raise_ = [f"- {i}: {qs[i].doc.get('title')} (last asked {qs[i].doc.get('last_asked') or 'never'}{', overdue' if i in overdue else ''})" for i in dict.fromkeys(pending + overdue)]
        asks = f"the {self.store.config.kind(self.w.question).prefix}- items in `context-engine task list`" if self.w.question else "`context-engine task list`"
        rest = [f"{q.id} {q.doc.get('pri')}" for i, q in qs.items() if i not in pending + overdue]
        body = "\n".join(raise_) or "none"
        if rest:  # CE-243: every other open question is still shown, once
            body += f"\n(open, not due: do not raise now: {', '.join(rest)})"
        sections.append(Part("Raise in chat now, one line each", body, asks, rank=0))

        if line := xrepo.overdue_line(self):  # CE-28, FRAMEWORK §5.6
            sections.append(Part("Other repos' overdue questions: one line to the owner", line, f"`{self.w.question_index}`", rank=2))

        now = [r for r in self._open_board() if r.doc.get("pri") == "NOW"]
        if now:
            rec = self.store.get(now[0].id)
            body = rec.doc.body.replace("\r\n", "\n")
            parts = [f"brief: {rec.doc.get('brief') or 'none'}"]
            for name in ("Traps", "Read first"):
                parts.append(f"{name}:\n{okf.get_section(body, name) or 'none'}")
            sections.append(Part(f"Top item: {rec.id} {rec.doc.get('title')}", "\n\n".join(parts), f"`context-engine task show {rec.id}`", rank=2))
        else:
            sections.append(Part("Top item", "no NOW item" + (": rerank due (above)" if due else ""), "`context-engine task list`", rank=2))
        pointer = self._engine_register_line()
        if pointer:
            sections.append(Part("Engine register", pointer, "`context-engine register show --engine`", rank=2))
        if (beta := K.framework()).endswith(K.BETA):  # DEC-480: said until the version is frozen
            body = "the framework's contract may still change under this version; when it is frozen, this repo copies it once more at its next upgrade. Nothing to do now"
            sections.append(Part(f"Framework {beta}: not frozen yet", body, "kit README § 4", rank=2))
        # G-D0 first (CE-38): run by the SessionStart hook, orient is where a missing or stale
        # contract import is said out loud: what Claude Code does with a missing import is not
        # documented (docs/evidence/claude-code-hooks-2026-10-13.md), so nothing else may say it
        if "G-D0" not in self.store.config.guards.off and (bad := self.lint_contract()):
            sections.insert(0, Part("Contract: fix this first", "\n".join(f"- {f.path}: {f.message}. Remedy: {f.remedy}" for f in bad), "`context-engine lint`", rank=0))
        head = f"# orient {session or '(no session)'}\n"
        out = fit(head, sections, self.w.orient_max_bytes)
        if f"the rest: {BANNER_REST}]" in out and (past := [p for p in sections if p.rank == LAST_CLOSE_RANK]):
            # CE-195: the heading and cut note can cut a banner that filled the cap, so the past digest,
            # whole in the ledger, gives way
            out = fit(head, [p for p in sections if p not in past], self.w.orient_max_bytes)
        return out

    def follows_lines(self, led: L.Ledger, key: str) -> list[str]:
        """What the closed session ``key`` left, for the session that follows it up (CE-84): its
        rows, its owner digest and what it still owed, as its ledger entry says them.

        Not checked: that the entry is still `kind: close` (`session start --follows` checked it,
        and a closed entry never changes)."""
        entry = led.get(key)
        if entry is None:
            return [f"- {key} is no longer in the ledger"]
        out = [f"- rows: {entry.field('rows') or 'none'}"]
        out += [f"- digest: {s}" for s in L.items(entry, "summary")]
        out += [f"- still owed: {s}" for s in L.items(entry, "Still owed")]
        if line := self._gate_line(led, entry):
            out.append(line)
        v = self._closes_data().get(key, {}).get("v")
        if type(v) is int and v > L.KNOWN:  # CE-392: read what is known, and say the rest was not
            out.append(f"- the close of {key} is format v{v}; this engine reads v{L.KNOWN}")
        return out

    def _gate_line(self, led: L.Ledger, entry: L.Entry) -> str | None:
        """Orient's `- gate:` line for a closed session (CE-309, DEC-443): its tier, the code closes since the
        last whole-green close, that id, and, at or past `[working] whole_gate_every`, that the whole gate is
        owed. None for a close with no tier.

        Not checked: the run ledger (orient never hashes the tree, FRAMEWORK §8.5)."""
        guards = entry.receipt("guards")
        t = L.tier(guards)
        if not t:
            return None
        ci_stop = self._ci_green_stop(led) if self.store.config.gate.ci else None
        n, stop, whole = L.code_closes(led, upto=entry.key, ci_stop=ci_stop)
        m = L.GREEN_RE.search(" ".join((guards or "").split()))
        green = f"{m.group('id')}" + (f" (commit {m.group('head')})" if m.group("head") else "") if m else "none on record"
        out = f"- gate: closed {t}; {n} code closes since the last whole-green close ({stop or 'none'}); whole gate last green at {green}"
        every = self.w.whole_gate_every
        if every and n >= every:
            how = ("push the commit to its CI branch (CI is the whole gate here) and record the verdict with `--ci`" if self.store.config.gate.ci
                   else "run `context-engine gate run --detach`, then close `whole`")
            out += f"; WHOLE GATE OWED (whole_gate_every = {every}): {how}"
        return out

    def last_active(self, keys: list[str]) -> dict[str, tuple[str, str]]:
        """When each session in ``keys`` last did anything, and what (CE-104): the newest of its op log lines, committed or
        not (``op <op>``), and of the commits whose ``Session:`` trailer names it (``commit
        <sha>``), so a session that died without a close shows how long it has been quiet. Its
        stub's own `session.start` line counts, so only a key with no line and no commit at all
        is left out. One read of the op log and one ``git log``, bounded to commits since the
        oldest key's day.

        Not checked: work a session did outside the engine and git (an edit not yet committed,
        a test run); a commit made without the trailer (a foreign commit, CE-101); a committer
        clock so skewed that `git log --since` stops before an older commit."""
        want = set(keys)
        if not want:
            return {}
        best: dict[str, tuple[dt.datetime, str, str]] = {}

        def note(key: str, at: str, what: str) -> None:
            try:
                when = dt.datetime.fromisoformat(at.strip())
            except ValueError:
                return
            if when.tzinfo is None:
                when = when.astimezone()
            if key not in best or when > best[key][0]:
                best[key] = (when, at.strip(), what)

        log = self.root / self.store.config.oplog
        if log.is_file():
            for ln in log.read_bytes().decode("utf-8", errors="replace").splitlines():
                if not any(k in ln for k in want):
                    continue  # a cheap skip before the parse
                try:
                    o = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(o, dict) and o.get("session") in want and o.get("at"):
                    note(str(o["session"]), str(o["at"]), f"op {o.get('op')}")
        since = min(keys, key=key_order)[:10]
        for sha, at, who in L.log_rows(self.root, ("%h", "%cI", SESSION_TRAILERS), f"--since={since}T00:00:00") or []:
            for k in (x.strip() for x in who.split(",")):
                if k in want:
                    note(k, at, f"commit {sha}")
        return {k: (at, what) for k, (_, at, what) in best.items()}

    def rerank_due(self) -> list[str]:
        """Why a full rerank of the board is due (procedures § Rerank; FRAMEWORK §5.2; CE-99,
        DEC-64, as amended): NEXT holds no task while tasks not at HOLD are
        open (the sprint is done). NOW does not count, and neither do owner questions on the
        board (they wait on the owner, not on a rank) or held tasks (HOLD, CE-188: the rerank
        never reads them). Orient flags it; nothing here runs it. The charter's
        `Last rerank:` line, where `[guards] charter` is set, is only quoted, never a trigger."""
        task = self.w.task
        open_tasks = _unheld([r for r in self._open_board() if r.kind.name == task]) if task else []
        if not open_tasks or any(r.doc.get("pri") == "NEXT" for r in open_tasks):
            return []
        line = f"NEXT holds no task, {len(open_tasks)} open: the sprint is done"
        rel = self.store.config.guards.charter
        path = self.root / rel if rel else None
        if path is not None and path.is_file() and (last := G.last_rerank(path.read_text(encoding="utf-8"))):
            line += f" (last rerank: {last})"
        return [line]

    def deferred_owner_decisions(self) -> list[str]:
        """One line per owner's decision whose status is DEFERRED (CE-344, DEC-460 call 4): it settles no
        question at triage, so the owner is asked to resolve it. Orient says it at every session
        start until the owner has (`decision set`, or a decision that supersedes it).

        Not checked: whether any open question waits on it (a deferred decision is named whether or not one does)."""
        if not self.w.decision:
            return []
        with self.store.skipping_unreadable():
            heads = self.store.heads(self.w.decision)
        return [f"- {r.id}: {r.doc.get('title')}" for r in heads if D.owners_own(r.doc) and str(r.doc.get(D.STATUS_KEY)) == "DEFERRED"]

    def plans_to_freeze(self) -> list[str]:
        """Each ACTIVE-PLAN doc G-D4 reads whose named board items are all closed, with how to
        freeze it (CE-97): `task close` refuses to close a plan's last item, but a close by hand
        or before CE-27 leaves the plan unfrozen, and lint says so only when the gate runs; orient
        says it at session start. Off with G-D4.

        Not checked: a plan that names no board item at all (G-D4 reports it)."""
        if "G-D4" in self.store.config.guards.off:
            return []
        given, _ = G.given(self)
        out = []
        for rel, named in G.active_plans(self):
            if named and not any(named.values()):
                how = f"set its `[guards] liveness_given` entry ({given[rel][1]}) to FROZEN in {CONFIG_NAME}" if rel in given else f"`context-engine doc freeze {rel}`"
                out.append(f"- {rel}: ACTIVE-PLAN, but {_one(sorted(named, key=key_order))} {'is' if len(named) == 1 else 'are all'} closed; freeze it: {how}")
        return out

    def parked_deps(self) -> list[str]:
        """Each item the session may take up next whose `deps` it cannot meet (CE-116): the open
        NOW and NEXT items and the board ids a banner line holding the word "next" names, each
        dep that is an open SOMEDAY item (parked) or an open HOLD item (held, CE-188).

        Not checked: a dep that is open at LATER (work not yet done, not parked); a dep that is
        no board item (lint's to report); a "next" the banner names without the word on its line."""
        heads = {r.id: r for r in self.board_heads()}
        wanted = [r.id for r in self._open_board() if r.doc.get("pri") in ("NOW", "NEXT")]
        b = self.banner()
        named_next = [i for ln in (b.text.splitlines() if b else []) if re.search(r"\bnext\b", ln, re.IGNORECASE) for i in ID_RE.findall(ln) if i in heads]
        out = []
        for rid in dict.fromkeys([*wanted, *named_next]):
            rec = heads[rid]
            if rec.doc.get("state") != "open":
                continue
            why = []
            for d in (str(x) for x in D.as_list(rec.doc.get("deps"))):
                dep = heads.get(d)
                if dep is not None and dep.doc.get("state") == "open" and dep.doc.get("pri") in ("SOMEDAY", HOLD):
                    why.append(f"{d}, which is {dep.doc.get('pri')} ({'held' if dep.doc.get('pri') == HOLD else 'parked'})")
            if why:
                where = f"{rec.doc.get('pri')}" + (", named next in the banner" if rid in named_next else "")
                out.append(f"- {rid} ({where}) waits on {'; '.join(why)}: drop the dep, promote it, or re-rank {rid}")
        return out

    def unspecified_stories(self) -> list[str]:
        """Each `unspecified` story with the open board items that name it, the ones G-T1 counts
        (CE-48, from CE-25's review): lint prints only failures, so a passing mention that keeps
        G-T1 green is visible only here, where the session reads it at intake. Off while `[guards]
        stories` is unset.

        Not checked: whether the item is the task to specify the story (the session's judgement)."""
        if not self.store.config.guards.stories:
            return []
        board = [(r.id, r.path.read_bytes().decode("utf-8", errors="replace")) for r in self._open_board()]
        out = []
        for rid, _rel, doc in G._stories(self):
            if doc.get("story_status") != "unspecified":
                continue
            pat = re.compile(rf"(?<![\w-]){re.escape(rid)}(?![\w-])")
            by = [i for i, text in board if pat.search(text)]
            out.append(f"- {rid}: named by {_one(by)}; G-T1 counts {'it' if len(by) == 1 else 'them'}: check one is the task to specify {rid}" if by
                       else f"- {rid}: no open board item names it (G-T1 is red): `task new` the work to specify it")
        return out

    def unfilled_templates(self) -> list[str]:
        """The charter (`[guards] charter`, else the kit's `docs/charter.md`) and criteria file
        (`[working] criteria`, else `docs/criteria.md`) when still
        the kit's template, or still holding one of its `*(...)*` placeholders (CE-121). Orient asks
        at every session start until they are filled; lint does not fail them, since every repo
        starts from the templates (kit README § 2a: init, then fill the charter).

        Not checked: a template filled with words that say nothing."""
        out = []
        for rel, kit in ((self.store.config.guards.charter or "docs/charter.md", "docs/charter.md"), (self.w.criteria or "docs/criteria.md", "docs/criteria.md")):
            p = self.root / rel if rel else None
            if p is None or not p.is_file() or not (K.KIT / kit).is_file():
                continue
            have = p.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n").strip()
            tmpl = (K.KIT / kit).read_text(encoding="utf-8").replace("\r\n", "\n").strip()
            left = [ph for ph in dict.fromkeys(re.findall(r"\*\([^()\n]*\)\*", tmpl)) if ph in have]
            if have == tmpl:
                out.append(f"- {rel} is still the kit's template: fill it with the owner (kit README § 2a, step 1)")
            elif left:
                out.append(f"- {rel} still holds the template's {_one([f'`{x}`' for x in left])}: replace {'it' if len(left) == 1 else 'them'} with the owner's words")
        return out

    def unconfirmed_charter(self) -> list[str]:
        """The charter (`[guards] charter`) when its `charter_status` is `unconfirmed`: an agent's
        reconstruction the owner has not reviewed (FRAMEWORK §3.1, §11.4; CE-136, DEC-120). Orient asks at
        every session start until it is confirmed; lint does not fail it, since a migrated repo
        starts there. Off while `charter` is unset or G-I1 is off.

        Not checked: a value outside the vocabulary (G-I1 reports it), and a charter with no
        frontmatter (the kit's: the owner gives its words in chat, §6.9)."""
        g = self.store.config.guards
        path = self.root / g.charter if g.charter else None
        if path is None or "G-I1" in g.off or not path.is_file():
            return []
        doc = G.charter_head(path.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n"))
        if doc is None or str(doc.get(G.CHARTER_STATUS)) != "unconfirmed":
            return []
        return [f"- {g.charter} is `{G.CHARTER_STATUS}: unconfirmed`, an agent's reconstruction: bring it to the owner for review as an owner question, record their answer as a decision, then set `{G.CHARTER_STATUS}: confirmed` (FRAMEWORK §3.1)"]

    def _session_windows(self) -> list[tuple[dt.datetime, dt.datetime | None]]:
        """When each session in the op log was open: its `session.start` to its close, pause or
        abandon (None while it is still open)."""
        log = self.root / self.store.config.oplog
        start: dict[str, dt.datetime] = {}
        end: dict[str, dt.datetime] = {}
        for ln in (log.read_bytes().decode("utf-8", errors="replace").splitlines() if log.is_file() else []):
            try:
                o = json.loads(ln)
                at = dt.datetime.fromisoformat(str(o["at"]).strip())
            except (ValueError, KeyError, TypeError):
                continue
            at = at if at.tzinfo else at.astimezone()
            op = o.get("op")
            if op == "session.start":
                start.setdefault(str(o.get("session")), at)
            elif op in ("session.close", "session.pause"):
                end[str(o.get("session"))] = at
            elif op == "session.abandon":
                end[str(o.get("id"))] = at
        return [(s, end.get(k)) for k, s in start.items()]

    def _unpushed(self) -> str:
        """The close's warning that commits of HEAD are on no remote-tracking ref, or "" (CE-366). Local
        git only, never the network; quiet with no git, no commit or no remote.

        Not checked: other branches; a push this clone keeps no remote-tracking ref for (by URL, or in a
        single-branch clone), which still counts; the close's own commit when everything else is pushed."""
        if not (L._git(self.root, "remote") or "").strip():
            return ""
        n = (L._git(self.root, "rev-list", "--count", "HEAD", "--not", "--remotes") or "").strip()
        if n in ("", "0"):
            return ""
        are = "1 commit of HEAD is" if n == "1" else f"{n} commits of HEAD are"
        return f"{are} on no remote (as this clone last saw it), and neither is this close's own: push the branch, or say so in the owner digest"

    def upstream_lines(self) -> list[str]:
        """HEAD against its upstream branch, and the upstream's last push: its commit and time
        (CE-195: the push state, which the banner no longer carries by hand), and whether it came
        while no session was open (CE-114). The push time is the local
        reflog's `update by push` entry for the upstream ref. Empty with no upstream or no git.
        A flagged push stops being flagged once a close's `pushed:` receipt names a prefix of its
        hash (``_push_recorded_by``; CE-176, DEC-237): the line then names that close. A push of a
        commit whose last paragraph holds a `Session:` trailer naming a closed session is that
        session's close commit, pushed after its close: it is attributed, not flagged
        (``_pushed_close``; CE-267).

        Not checked: a push from another clone (this reflog never sees it; the counts show it
        after a fetch); a push inside a session that the session's close did not record; that a
        `pushed:` receipt's note is true; that the close a trailer names is the session that pushed it."""
        up = (L._git(self.root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}") or "").strip()
        if not up:
            return []
        counts = (L._git(self.root, "rev-list", "--left-right", "--count", "HEAD...@{upstream}") or "").split()
        out = []
        if len(counts) == 2:
            ahead, behind = counts
            out.append(f"- HEAD is {ahead} commit{'s' if ahead != '1' else ''} ahead of {up} and {behind} behind (as of the last fetch)")
        last = self._last_push(up)
        if last is None:
            return out
        sha, full, t, at = last
        if any(s <= at and (e is None or at <= e) for s, e in self._session_windows()):
            out.append(f"- the last push to {up}: {sha}, at {t}")  # CE-195, DEC-163: the push state is read here, not hand-written into the banner
        elif closer := self._pushed_close(full):  # CE-267: a close commit's own push, named by its trailer
            out.append(f"- the last push to {up}: {sha}, at {t} (the close commit of {closer})")
        elif by := self._push_recorded_by(full):  # CE-176, DEC-239
            out.append(f"- the last push to {up}: {sha}, at {t} (while no session was open; recorded in {by}'s close)")
        else:
            out.append(f"- the last push to {up}, at {t} ({sha}), came while no session was open: tell the owner, and record it in this session's close: "
                       f'`session close ... --pushed "{sha}: <what was pushed, and whether the gate ran first>"`')
        return out

    def _last_push(self, up: str) -> tuple[str, str, str, dt.datetime] | None:
        """The newest `update by push` reflog row of the upstream ref: its short hash, full hash,
        time as the reflog wrote it, and that time parsed; None with no such row or no readable
        time (CE-267: factored out of ``upstream_lines``, which ``ci_owed_lines`` shares)."""
        ref = (L._git(self.root, "rev-parse", "--symbolic-full-name", "@{upstream}") or "").strip()
        log = L._git(self.root, "reflog", "show", "--date=iso-strict", "--format=%gd%x09%h%x09%H%x09%gs", ref) if ref else None
        for row in (log or "").splitlines():
            sel, sha, full, subject = (row.split("\t", 3) + ["", "", ""])[:4]
            if not subject.startswith("update by push"):
                continue
            m = re.search(r"@\{(.+)\}$", sel)
            try:
                at = dt.datetime.fromisoformat(m.group(1)) if m else None
            except ValueError:
                at = None
            if at is None:
                return None
            return sha, full, m.group(1), (at if at.tzinfo else at.astimezone())  # the newest push only
        return None

    def _ci_owed(self) -> tuple[str, str, str, str] | None:
        """The upstream's last push when no close's `ci:` receipt names it: the upstream ref, its short and
        full hash and its time; None when nothing is owed (CE-267)."""
        up = (L._git(self.root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}") or "").strip()
        last = self._last_push(up) if up else None
        return None if last is None or self._receipt_names(last[1], "ci") else (up, *last[:3])

    def ci_owed_lines(self) -> list[str]:
        """One line when the upstream's last push has no CI verdict recorded: no close's `ci:` receipt
        names a prefix of its hash (``_receipt_names``; CE-267). Every last push counts, one made inside
        a session too; a `red` verdict clears it as a `green` one does (the fix is a session started
        `--follows` the pusher). Empty with no upstream, no git or no push.

        Not checked: that the verdict is true, or that the run exists."""
        owed = self._ci_owed()
        if owed is None:
            return []
        up, sha, full, t = owed
        key = self._pushed_close(full) or "<the key of the session that pushed it, if one did>"
        return [f"- CI verdict owed for {sha} (the last push to {up}, at {t}): find its runs by that hash, tell the owner, and record it in this session's close: "
                f'`session close ... --ci "{sha}: green|red, <run>"`; a red run is fixed by a session started `--follows {key}`']

    def _pushed_close(self, full: str) -> str | None:
        """The key of a `kind: close` ledger entry named by a `Session:` trailer of commit ``full``
        (its last paragraph only, never its title: ``commit.session_trailers``), the first such
        trailer winning, or None (CE-267). A pause, an open stub or an unknown key attributes nothing.

        Not checked: that the close named is the session that pushed it (a later session may)."""
        msg = L._git(self.root, "log", "-1", "--format=%B", full) or ""
        led = self.read_ledger()
        for k in C.session_trailers(msg):
            e = led.get(k)
            if e is not None and e.kind == "close":
                return k
        return None

    def foreign_lines(self, session: str | None, limit: int = 8) -> list[str]:
        """The foreign commits this session reconciles (``ledger.foreign_commits``: its range,
        less those a `kind: foreign` entry names), and those of the newest abandoned sessions'
        ranges, which no one else will (CE-101; FRAMEWORK §6.10), at most ``limit`` lines each.

        Not checked: the ranges of sessions abandoned before the newest five."""
        out = []
        for k, found in self._foreign_found(session):
            whose = "this session's range" if k == session else f"abandoned {k}'s range"
            for sha, author, subject in found[:limit]:
                out.append(f"- {sha[:7]} {_short(subject, 70)} ({author}; {whose})")
            if len(found) > limit:
                out.append(f"- (+{len(found) - limit} more in {whose})")
        return out

    def _foreign_found(self, session: str | None) -> list[tuple[str, list[tuple[str, str, str]]]]:
        """``(key, [(sha, author, subject)])`` for ``session`` and the newest five abandoned
        sessions whose ranges hold a foreign commit (`ledger.foreign_commits`)."""
        led = self.read_ledger()
        keys = ([session] if session else []) + [e.key for e in led.entries if e.kind == "abandoned"][:5]
        return [(k, found) for k in keys if (found := L.foreign_commits(self.root, led, k, self.w.ledger))]

    def carried_lines(self, session: str | None = None, why: bool = False) -> list[str]:
        """The open batons and pauses, ``session``'s own first, then pauses (work in flight, on a
        branch) before batons, each pause with its resume step; ``why`` adds a baton's reason:
        orient's must-act section, and `baton list` in full (CE-75)."""
        pause = self.w.pause
        carried = sorted(self._carried(), key=lambda r: (r.doc.get("session") != session, r.kind.name != pause, r.kind.prefix, int(r.id.rsplit("-", 1)[1])))
        lines = []
        for r in carried:
            own = " (yours)" if session and r.doc.get("session") == session else ""
            line = f"- {r.id} from {r.doc.get('session')}{own}: {r.doc.get('title')}"
            if r.doc.get("resume_step"):
                line += f"\n  resume: {r.doc.get('resume_step')} (branch {r.doc.get('branch')})"
            if why and r.doc.get("why"):
                line += f"\n  why: {r.doc.get('why')}"
            lines.append(line)
        return lines

    # -- working-state guards (FRAMEWORK §8.4) ------------------------------------------

    def lint(self, working: bool = False) -> list[Failure]:
        """Every guard (`working`: the working-state guards alone), less those `[guards] off` names."""
        with self.store.skipping_unreadable():  # a record that does not parse is a schema failure, never a crash (CE-161)
            found = self.store.lint(unreadable_only=True) + self.lint_working() + G.tool_owned(self) + G.mechanical_closes(self) if working else self.store.lint() + self.lint_working() + self.lint_routes() + self.lint_contract() + G.lint(self)
        off = set(self.store.config.guards.off)
        return [f for f in found if f.guard not in off]

    # -- routing (FRAMEWORK §2) ---------------------------------------------------------

    def routes(self) -> str:
        """Where each framework component lives and how it may change, one line each."""
        rs = self.store.config.routes
        if not rs:
            return "no [[routes]] in context.toml"
        lines = []
        for r in rs:
            where = f"{r.path.rstrip('/')}/{r.pattern}" if r.pattern else r.path
            lines.append(f"{r.component}: {where} ({r.mode})" + (f"; {r.note}" if r.note else ""))
        return "\n".join(lines)

    def lint_routes(self) -> list[Failure]:
        """G-R1: every routed path exists, so the table never points at a file that moved.

        Not checked: a route marked optional; that the path holds the component it is routed as;
        and the path's case, on a filesystem that ignores case."""
        return [
            Failure("G-R1", "context.toml", f"route {r.component!r} points at {r.path}, which does not exist", "fix the path in [[routes]], or restore the file")
            for r in self.store.config.routes
            if not r.optional and not (self.root / r.path).exists()
        ]

    def lint_contract(self, version: str = __version__) -> list[Failure]:
        """G-D0 (DEC-23): every `framework:` line in the contract, and the version in its kit
        block's begin marker, equal the installed engine's major.minor. `0.5.*` is a synonym of
        `0.5`. A missing contract, a contract with no `framework:` line, or a value that is not
        `major.minor` fails too: the pin is what says which engine the repo's rules assume. The `-beta`
        label (DEC-480) is the kit contract's alone, never part of this pin.

        The kit block (CE-38): a kit block of the engine's version holds exactly the text of the
        kit's `kit/bootloader.md` (a block from before it that inlines the rules, or a hand edit, is
        red), and every file it
        `@`-imports exists and equals the installed engine's ``kit/contract.md``, line endings
        aside, since the framework owns that file and Claude Code loads nothing from a missing one.
        Not checked: a contract with no kit block (a hand-written contract, like the engine repo's
        own), whether Claude Code actually loaded the import, and the machine-local SessionStart
        hook, which lint cannot see."""
        rel = self.store.config.contract
        m = VERSION_RE.match(version)
        assert m, f"engine version {version!r} has no major.minor"
        want = f"{m['major']}.{m['minor']}"
        path = self.root / rel if rel else None
        if path is None or not path.is_file():
            return [Failure("G-D0", rel or "context.toml", f"the contract {rel or '([engine] contract is empty)'} does not exist", f"create it with a `framework: {want}` line, or point `contract` in [engine] of context.toml at the repo's contract")]
        try:  # orient runs this too, from the SessionStart hook: a crash there would be silent
            text = path.read_bytes().decode("utf-8-sig")
        except UnicodeDecodeError as e:
            return [Failure("G-D0", rel, f"is not UTF-8 ({e.reason} at byte {e.start}), so its pin cannot be read", "save it as UTF-8")]
        out: list[Failure] = []
        pins = K.FRAMEWORK_LINE_RE.findall(text)
        if not pins:
            out.append(Failure("G-D0", rel, "has no `framework:` line, so nothing says which framework version its rules assume", f"add `framework: {want}` on a line of its own (the installed engine is {version})"))
        for value in pins:
            v = PIN_RE.fullmatch(value)
            if not v:
                out.append(Failure("G-D0", rel, f"`framework: {value}` is not a major.minor version", f"write it as `framework: {want}` (or `{want}.*`): the framework has no patch number (DEC-23), and only its own contract carries a `-beta` label (DEC-480)"))
            elif (have := f"{v['major']}.{v['minor']}") != want:
                out.append(Failure("G-D0", rel, f"`framework: {value}` does not match the installed engine {version} (framework {want})", f"if the repo has moved to framework {want}, follow the upgrade procedure (FRAMEWORK §8.0; kit README § Upgrade) and set `framework: {want}`; otherwise run an engine {have}.x"))
        for marker in ANY_BEGIN.findall(text):
            if marker != want:
                out.append(Failure("G-D0", rel, f"holds the kit {marker} block, but the installed engine is framework {want}", f"replace the block between its markers with the engine's kit/bootloader.md block (kit README § Upgrade), or run an engine {marker}.x"))
        block = K.kit_block(text)
        if block and block[0] == want:  # a block of another version is red above
            out += self._bootloader(rel, path, want, block[1])
            out += self._kit_runbooks()
            out += self._accepted_enum()
        for ph in K.gate_placeholders():  # CE-71: the Gate stub left unfilled
            if ph in text:
                out.append(Failure("G-D0", rel, f"still holds the kit's placeholder `{ph}`, so its gate names no command to run", f"replace it with the repo's own test command, keeping `&& context-engine lint` after it (kit README § 2a, step 2)"))
        return out

    def _accepted_enum(self) -> list[Failure]:
        """G-D0's config half for CE-187 (DEC-162): the decision kind's `decision_status` enum,
        where it declares one, holds ACCEPTED, the status the installed kit's contract gives an
        owner's decision at birth. `init` never edits an existing context.toml, so a repo
        upgraded from a kit before it lacks the value, and its owner decisions are born
        PROVISIONAL and `decision accept` refuses, while its contract says otherwise. Run only
        for a repo with a kit block of this engine's version and a `[working] decision` kind.

        Not checked: the enum's order, and a status the repo added of its own."""
        if not self.w.decision:
            return []
        try:
            kind = self.store.config.kind(self.w.decision)
        except Refusal:
            return []  # the config check names a missing kind
        if self._accepts():
            return []
        return [Failure("G-D0", CONFIG_NAME, f"the {kind.name} kind's `{D.STATUS_KEY}` enum has no {D.ACCEPTED}, the status the kit's contract gives an owner's decision at birth (CE-187)",
                        f"add {D.ACCEPTED} to `{D.STATUS_KEY}` in `enums` under [kinds.{kind.name}], as the engine's kit/context.toml.template has it (kit README § Upgrade); then `decision accept --owners` accepts the owner's decisions recorded PROVISIONAL before")]

    def _kit_runbooks(self) -> list[Failure]:
        """G-D0's runbook half (CE-50, closing INV-36's gap): every runbook the installed kit ships
        (``bootstrap.FILES`` under `docs/runbooks/`) is in the repo and a `[[routes]]` entry covers
        it (its own path, or a directory above it). `init` never edits an existing context.toml,
        so a repo upgraded to a kit with a new runbook got neither, while its contract names it.
        Run only for a repo with a kit block of this engine's version and at least one route.

        Not checked: that the repo's copy matches the kit's (a repo may merge its own edits); a
        repo with no `[[routes]]` at all, which has left G-R1 nothing to check either."""
        if not self.store.config.routes:
            return []
        routes = [r.path.strip("/") for r in self.store.config.routes]
        fix = "copy its `[[routes]]` entry from the engine's kit/context.toml.template into context.toml, then run `context-engine init`, which writes a missing runbook (kit README § 4, step 2)"
        out = []
        parts = f"{M.DIR}/"  # CE-325: one file per operation, reported once as a directory, not ~90 times
        parted = [d for d in K.FILES.values() if d.startswith(parts)]
        for dst in [d for d in K.FILES.values() if d.startswith("docs/runbooks/") and d not in parted] + ([M.DIR] if parted else []):
            if not any(dst == r or dst.startswith(r + "/") for r in routes):
                out.append(Failure("G-D0", CONFIG_NAME, f"no [[routes]] entry covers {dst}, a runbook the installed kit ships", fix))
        missing = [d for d in K.FILES.values() if d.startswith("docs/runbooks/") and d not in parted and not (self.root / d).is_file()]
        out += [Failure("G-D0", d, "does not exist, but the installed kit ships it and the contract names it", fix) for d in missing]
        absent = [d for d in parted if not (self.root / d).is_file()]
        if absent:
            out.append(Failure("G-D0", M.DIR, f"{len(absent)} of the {len(parted)} files the installed kit ships here are missing (first: {absent[0].rsplit('/', 1)[1]}), and manual-mode.md is their stitch", fix))
        return out

    def _bootloader(self, rel: str, path: Path, want: str, body: str | None) -> list[Failure]:
        """G-D0's kit-block half: the kit block's text, and every file it imports."""
        if body is None:
            return [Failure("G-D0", rel, f"has the kit {want} begin marker but no end marker after it", "restore the block from the engine's kit/bootloader.md, both markers included")]
        out: list[Failure] = []
        imports = K.IMPORT_RE.findall(body)
        if body != K.bootloader_body():
            if not imports:
                out.append(Failure("G-D0", rel, f"holds a kit {want} block that copies the framework's rules instead of importing them", f"move its gate command to `## Gate` below the end marker, replace the text between the markers with the engine's kit/bootloader.md block, then run `context-engine init`, which writes {K.CONTRACT_DEST} (kit README § Upgrade)"))
            else:
                out.append(Failure("G-D0", rel, f"the text between the kit {want} markers is not the engine's kit/bootloader.md block", "copy the block from the engine's kit/bootloader.md; this repo's own rules go outside the markers"))
        want_text = (K.KIT / K.CONTRACT).read_text(encoding="utf-8").replace("\r\n", "\n")
        for target in imports:
            p = path.parent / target  # Claude Code resolves an import against the file that holds it
            try:
                shown = p.resolve().relative_to(self.root.resolve()).as_posix()
            except ValueError:
                shown = target
            if not p.is_file():
                fix = f"copy the engine's kit/contract.md to {shown}"  # init writes only the root's copy
                out.append(Failure("G-D0", rel, f"imports @{target}, which does not exist, so the framework's rules are not loaded", f"run `context-engine init`, which writes it, or {fix}" if shown == K.CONTRACT_DEST else fix))
                continue
            try:
                have = p.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
            except UnicodeDecodeError:
                have = None  # not UTF-8, so not the kit's text: the red below
            if have != want_text:
                new = K.framework()
                state = "a beta, so the text may change again" if new.endswith(K.BETA) else "frozen"
                which = f"its framework version is {K.framework(have or '') or 'none'}, the engine's is {new}: {state}"
                out.append(Failure("G-D0", shown, f"is not the installed engine's kit/contract.md, and the framework owns this file ({which})", f"copy the engine's kit/contract.md over it (an upgrade replaces it whole); this repo's own rules go in {rel}, outside the kit markers"))
        return out

    @staticmethod
    def _banner_kept(close: L.Entry | None, key: str, data: dict[str, dict]) -> bool:
        """Whether the close ``close`` says it kept the banner of ``key`` (`kept <key>`, CE-195,
        DEC-163; ``ledger.py::banner_said`` on ``data``, ``_closes_data``): a close that left the banner as
        it is, which G-W1 accepts."""
        said = L.banner_said(close, data)
        return said == [L.BANNER_KEPT, key]  # nothing after the key: only a hand edit puts words there

    @staticmethod
    def _banner_cut(closes: list[L.Entry], key: str, data: dict[str, dict]) -> bool:
        """Whether the banner ``key`` was written under CE-195: one of ``closes``
        says `banner: set`, or one kept this banner (which it could only do once one had said
        `set`). Until then a close cannot keep the banner, nor G-W1 accept `kept`: a banner from
        before CE-195 may hold the NOW, NEXT and push lines orient now generates, so a repo's
        first close under CE-195 writes it (`--banner-file`, or `banner set` first)."""
        return any(L.banner_said(e, data) in ([L.BANNER_SET], [L.BANNER_KEPT, key]) for e in closes)

    def lint_working(self) -> list[Failure]:
        """G-W1 to G-W6 and G-W11 on the stored files, then G-W12 and G-W13 (``lint_review``), and G-W14 (the banner names no closed board item, ``guards.banner_cites``): the banner
        key against the newest close, unless that close says it kept this banner (G-W1, CE-195); the run of pauses since the last close (G-W2); carried
        batons and pause records by age (G-W3); stale `kind: open` stubs (G-W11,
        ``_stale_stub_failures``); each board item's ``state`` against its OKF
        ``status``, an open question carrying ``answered:``, a one-off grant's `## Grant` words
        against the hash its ``answered:`` holds (CE-190), and each decision's ``decision_status``
        against its ``status`` (G-W4, ``_decision_status_failures``); the tier caps and each open
        item's ``not_before`` (G-W5, CE-394); and
        the newest close's ``guards:`` and ``rows:`` lines, and its ``guards:`` line
        against ``[working] gate_receipt`` (G-W6).

        Not checked: any close but the newest, and the ``asked:`` receipt, which ``session close``
        checks when it writes the entry; the state key against ``status`` on stories (G-I2 checks
        a retired story) and the charter; and a ledger, orientation note or board that
        ``[working]`` does not configure."""
        out: list[Failure] = []
        led = self.read_ledger() if self.w.ledger else None
        ledger_rel = self.w.ledger
        if led is not None:
            closes = [e for e in led.entries if e.kind == "close"]
            b = self.banner() if self.w.handoff else None
            if closes and self.w.handoff:
                newest_close, data = max((e.key for e in closes), key=key_order), self._closes_data()
                if b is None:  # a session closed, so a banner is owed: a missing or renamed heading fails
                    out.append(Failure("G-W1", self.w.handoff, f"no `## Banner (<key>)` heading, but {newest_close} closed", "write it at clean close (`banner set`, with `--seen none` for the first)"))
                elif (key_order(b.key) < key_order(newest_close) and self._banner_kept(led.get(newest_close), b.key, data)
                      and not self._banner_cut([e for e in closes if e.key != newest_close], b.key, data)):  # CE-195
                    out.append(Failure("G-W1", self.w.handoff, f"the newest close {newest_close} kept banner {b.key}, but no close before it wrote the banner under CE-195 (`banner: set`), so it may hold lines orient now generates",
                                       "cut the banner to its durable lines and write it: `banner set`, then close, or the next close with `--banner-file`"))
                elif key_order(b.key) < key_order(newest_close) and not self._banner_kept(led.get(newest_close), b.key, data):
                    kept = L.banner_said(led.get(newest_close), data)
                    why = (f"; that close kept the banner of {kept[1]}, not this one" if kept[:1] == [L.BANNER_KEPT] and len(kept) > 1 and kept[1] != b.key
                           else "; its `banner:` receipt has words after the key, which `session close` never writes" if kept[:2] == [L.BANNER_KEPT, b.key] else "")
                    out.append(Failure("G-W1", self.w.handoff, f"banner key {b.key} is older than the newest close {newest_close}, which does not say it kept this banner{why}",
                                       "replace the banner (`banner set`) if a durable line changed; a close made by `session close` records `banner: kept <key>` when it leaves the banner as it is, and that passes"))
            run = 0
            for e in led.entries:
                if e.kind == "pause":
                    run += 1
                elif e.kind == "close":
                    break
            if run > self.w.max_pauses:
                out.append(Failure("G-W2", ledger_rel, f"{run} consecutive pause entries (at most {self.w.max_pauses})", "do a clean close: the gate, then `session close` (the ledger entry; the banner only if a durable line changed)"))
            if closes:
                last = closes[0]
                if not last.receipt("guards"):
                    out.append(Failure("G-W6", ledger_rel, f"the newest close ({last.key}) has no `guards:` receipt", "receipts are written by `session close`; add the missing line"))
                elif bad := self._gate_receipt_problem(last.receipt("guards")):
                    out.append(Failure("G-W6", ledger_rel, f"the newest close ({last.key}): {bad}", "add the gate's pass count to the `guards:` line, or say the gate was not run and why, or open it with its tier; or, for a gate that prints no pass count, fit [working] gate_receipt to its result line ('' turns the check off)"))
                if not last.field("rows"):
                    out.append(Failure("G-W6", ledger_rel, f"the newest close ({last.key}) has no `rows:` line", "name the items the session touched"))
                elif unsaid := self._unsaid_tasks(last.field(L.TASKS), last.field("rows")):  # CE-112, DEC-128
                    out.append(Failure("G-W6", ledger_rel, f"the newest close ({last.key}) names {_one(unsaid)} in its `{L.TASKS}:` line (what the owner asked for) but not in its `rows:` line",
                                       "add each to `rows:` with how it ended"))
            for r in self._carried():
                if self._age(led, r.doc.get("session")) >= self.w.baton_max_age:
                    out.append(Failure("G-W3", r.path.relative_to(self.root).as_posix(), f"{r.id} from {r.doc.get('session')} has outlived {self.w.baton_max_age} sessions", "do it and mark it done, or let housekeeping turn it into a task (`baton expire`)"))
            out += self._stale_stub_failures(led)
        out += G.banner_cites(self)  # G-W14, whenever [working] handoff is set (ledger or not)
        if self.w.board:
            open_ = []
            for r in self.board_heads():
                state, status = r.doc.get("state"), r.doc.get("status")
                rel = r.path.relative_to(self.root).as_posix()
                if (state == "closed") != (status == "deprecated"):
                    out.append(Failure("G-W4", rel, f"state {state!r} disagrees with OKF status {status!r}", "close and reopen set both; for a closed item set `status: deprecated`"))
                if state == "open" and r.doc.get("answered") and r.kind.name == self.w.question:
                    # CE-31: nothing is open and answered at once (a by-hand reopen of an answered question)
                    dec = _answered_by(r.doc.get("answered"))
                    out.append(Failure("G-W4", rel, f"{r.id} is open but carries `answered:` ({dec})", f"restore `state: closed` and `status: deprecated` from git: {self._answered_remedy(r.id, r.doc.get('answered'))}"))
                if r.kind.name == self.w.question and isinstance(ans := r.doc.get("answered"), dict) and ans.get("grant"):
                    # CE-190: a one-off grant's owner words are hashed into `answered: {grant}`, so they never drift
                    sec = okf.get_section(self.store.read(r.path).body, GRANT)
                    if sec is None or okf.body_sha(sec) != str(ans.get("grant")):
                        why = f"has no `## {GRANT}` section" if sec is None else f"has a `## {GRANT}` section that is not the words its hash was taken of"
                        out.append(Failure("G-W4", rel, f"{r.id}'s `answered:` holds a one-off grant, but it {why}",
                                           f"restore it from git; owner words are never edited; a note goes in `task comment {r.id}`"))
                if r.kind.name == self.w.question and r.doc.get("agent_decided") is not None:
                    out += self._agent_decided_failures(r, rel, state)
                if state == "open" and r.kind.name == self.w.question and (bad := G.ask_problems(self.store.read(r.path).body)):
                    # CE-44: an open question states context, options and a recommendation; `ask new` refuses one that does not
                    more = f" (and {len(bad) - 1} more: {'; '.join(bad[1:])})" if len(bad) > 1 else ""
                    out.append(Failure("G-W4", rel, f"{r.id} is open but {bad[0]}{more}", f"{G.ASK_REMEDY}: edit its body (not owner words), or `task section {r.id} <part> \"<text>\"` for a `## <part>` section"))
                if state == "open" and NOT_BEFORE in r.doc.data:  # CE-394: time passing only turns this green
                    when, waiting = self._not_before(r.doc)
                    if when is None:
                        out.append(Failure("G-W5", rel, f"{r.id}'s `{NOT_BEFORE}` is not a timestamp with its offset: {r.doc.get(NOT_BEFORE)}",
                                           f"`task set {r.id} --set {NOT_BEFORE}=2027-01-05T09:00:00+08:00` (your own instant), or `task set {r.id} --unset {NOT_BEFORE}`"))
                    elif waiting and not self._waits_at_hold(r):
                        out.append(Failure("G-W5", rel, f"{r.id} is not a task at {HOLD}, but its `{NOT_BEFORE}` ({r.doc.get(NOT_BEFORE)}) is still to come",
                                           self._hold_remedy(r)))
                if state == "open":
                    open_.append(r)
            for pri, cap in self.w.caps.items():
                holders = [r.id for r in open_ if r.doc.get("pri") == pri]
                if pri == "NOW":
                    shorts = [self._now_short(open_)]  # shared with `close`'s warning (CE-36)
                else:  # CE-243: owner questions and other items are counted apart
                    asks = [r.id for r in open_ if r.doc.get("pri") == pri and r.kind.name == self.w.question]
                    groups = (("", [i for i in holders if i not in asks]), (" owner questions", asks))
                    shorts = [f"{pri} holds {len(ids)}{what} ({_one(ids)}); the cap is at most {cap}" for what, ids in groups if len(ids) > cap]
                for short in filter(None, shorts):
                    # CE-70: a fresh board's first `task new` lands at LATER, so name the step, not just the verb
                    fill = pri == "NOW" and len(holders) < cap
                    one = "which open item is worked on now" if cap == 1 else f"which open items are worked on now (NOW holds exactly {cap})"
                    remedy = f"ask the owner {one}, then `task promote <id> NOW`" if fill else "re-rank with `promote`"
                    out.append(Failure("G-W5", self.store.config.kind(self.w.board[0]).dir, short, remedy))
            out += self.lint_review()
        return out + self._decision_status_failures()

    def _stale_stub_failures(self, led: L.Ledger) -> list[Failure]:
        """G-W11 (FRAMEWORK §8.4; DEC-29, DEC-69, DEC-138): one failure per `kind: open` stub, any
        session's, with ``ABANDON_AFTER`` or more closes or pauses after its last activity
        (``stale_stubs``, the window `session abandon --stale` uses). Its remedy asks the owner first,
        since a live session that only reads looks the same until it runs `session touch`.

        Not checked: a shallow clone (a `--depth` clone; CI fetches full history, AC-180), where
        the commits that are a session's last activity may be cut off, so a live session would look
        stale: there G-W11 reports nothing. The window of 3 is provisional and unmeasured."""
        if not any(e.kind == "open" for e in led.entries):
            return []
        if (L._git(self.root, "rev-parse", "--is-shallow-repository") or "").strip() == "true":
            return []
        return [Failure("G-W11", self.w.ledger,
                        f"{k} never closed or paused; last active {at}, {n} closes or pauses since (window {ABANDON_AFTER}, DEC-29/DEC-69)",
                        f"ask the owner whether {k} is live: if it is, `session touch` from its own conversation; otherwise `session abandon --stale` (`hk run start`)")
                for k, n, at in self.stale_stubs(None)]

    def _agent_decided_failures(self, r: Record, rel: str, state: Any) -> list[Failure]:
        """G-W4 on a question carrying `agent_decided:` (CE-218): it is closed, names a decision,
        that decision is not the owner's or `owner asked`, and its `refs` name the question. Not
        checked: that an `answered:` decision on an overturned question supersedes the agent's (the
        op writes both together)."""
        remedy = f"restore it from git; overturn the agent's decision with `ask answer {r.id}`"
        ad = r.doc.get("agent_decided")
        dec = ad.get("decision") if isinstance(ad, dict) else None
        out: list[Failure] = []
        if state == "open":
            out.append(Failure("G-W4", rel, f"{r.id} is open but carries `agent_decided:` ({_decided_by(ad)})", f"restore `state: closed` and `status: deprecated` from git; {remedy}"))
        if not dec:
            return out + [Failure("G-W4", rel, f"{r.id}'s `agent_decided:` names no decision", remedy)]
        try:
            d = self.store.get(self._decision(str(dec))[0]).doc
        except (Refusal, OSError, UnicodeDecodeError):
            return out + [Failure("G-W4", rel, f"{r.id}'s `agent_decided:` names {dec}, which is not a decision", remedy)]
        if D.owners_own(d) or self._owner_shaped(str(d.get("actor") or "")):
            out.append(Failure("G-W4", rel, f"{r.id}'s `agent_decided:` names {dec}, whose actor is {d.get('actor')!r}: an agent's decision is never the owner's", remedy))
        if r.id not in D.as_list(d.get("refs")):
            out.append(Failure("G-W4", rel, f"{r.id}'s `agent_decided:` names {dec}, whose `refs` do not name the question", remedy))
        return out

    def _decision_status_failures(self) -> list[Failure]:
        """G-W4 on decisions (CE-137, DEC-112): a decision is `status: deprecated` exactly when its
        `decision_status` is SUPERSEDED (FRAMEWORK §9.3.1). `decision supersede` and `decision
        import` write the two together, and `record new` refuses either key preset with `--set`
        (CE-149), so a disagreement is a hand edit; a `status: deprecated` on
        a decision not SUPERSEDED would hide it from the doc guards and G-I3, which read a
        deprecated decision as history. Off while `[working] decision` is unset.

        An agent's call (``decisions.owners_own`` false) that is ACCEPTED was accepted by a
        logged `decision accept` (CE-187): its id is in an `accept` op line's ``ids``. `decision
        set` refuses ACCEPTED and `record new` refuses it on an agent's call, so one without the
        line is a hand edit that skipped the review's record. The owner's own decision is born
        ACCEPTED and needs no line. It also carries `accepted_by` (CE-237, DEC-342): who accepted
        it, so a reviewer's acceptance never reads as the owner's agreement; `decision set`
        refuses the key, so one without it is a hand edit. Exempt: a decision named by an `accept`
        line whose `fields` lack `accepted_by`, written by an engine before the key existed.

        An agent's call BUILT (decided on or after ``decisions.BUILT_REVIEW_FROM``, not imported) carries `accepted_by` too (DEC-388): `decision accept --built` writes it, and `decision set` and `record new` refuse BUILT on an agent's call.

        Not checked: an unreadable record (the schema check reports it); that whoever ran
        `decision accept` reviewed the calls; `covered_by` (checked at the write, because an owner
        record may later be retired); an accept line hand-edited to drop `accepted_by` from its
        `fields`, which exempts its ids."""
        if not self.w.decision:
            return []
        st = self.store
        kind = st.config.kind(self.w.decision)
        out: list[Failure] = []
        accepted: set[str] | None = None  # read from the op log the first time it is needed
        legacy: set[str] = set()  # the ids of an `accept` line written before `accepted_by` existed
        for path in st._files(kind):
            try:
                doc = st.read(path)
            except Exception:
                continue  # the schema check reports an unreadable record
            rid, ds, status = st._id_of(kind, path), str(doc.get(D.STATUS_KEY)), doc.get("status")
            rel = st._rel(path)
            if ds == D.ACCEPTED and not D.owners_own(doc):
                if accepted is None:
                    accepted = set()
                    for _, op in G._ops(self):  # in log order: the latest of `accept` and `unaccept` naming an id stands (CE-282)
                        if isinstance(op, dict) and op.get("op") in (D.ACCEPT_OP, D.UNACCEPT_OP):
                            named = {str(i) for i in (op.get("ids") if isinstance(op.get("ids"), list) else [op.get("id")])}
                            if op.get("op") == D.UNACCEPT_OP:
                                accepted -= named
                                legacy -= named
                                continue
                            accepted |= named
                            if D.ACCEPTED_BY not in (op.get("fields") or []):
                                legacy |= named  # written by an engine before CE-237, which wrote no `accepted_by`
                            else:
                                legacy -= named
                if rid not in accepted:
                    out.append(Failure("G-W4", rel, f"{rid} is an agent's call (`actor: {doc.get('actor')}`) and {D.ACCEPTED}, but no `decision accept` of it is logged, so nothing records that it was reviewed",
                                       f"if it was reviewed, `git checkout` the file if a hand edit changed it, else `decision unaccept {rid}` (sets {D.PROVISIONAL}, clears `{D.ACCEPTED_BY}` and `{D.COVERED_BY}`) and, if it was reviewed, run `decision accept {rid}`; if not reviewed, `decision unaccept {rid}`"))
                elif not doc.get(D.ACCEPTED_BY) and rid not in legacy:
                    out.append(Failure("G-W4", rel, f"{rid} is an agent's call (`actor: {doc.get('actor')}`) and {D.ACCEPTED}, but carries no `{D.ACCEPTED_BY}`, so nothing on it says who accepted it: the owner, or a reviewer",
                                       f"restore `{D.ACCEPTED_BY}` from git (`git checkout` the file): `decision accept` writes it from the caller's actor, and `decision set` refuses it"))
            if ds == D.PROVISIONAL and (doc.get(D.ACCEPTED_BY) or doc.get(D.COVERED_BY)):
                stale = " and ".join(f"`{k}`" for k in (D.ACCEPTED_BY, D.COVERED_BY) if doc.get(k))
                out.append(Failure("G-W4", rel, f"{rid} is {D.PROVISIONAL} but carries {stale}, which name a reviewer and a basis for an acceptance that no longer stands (CE-282)",
                                   f"run `decision unaccept {rid}`: it removes both with an op line (`decision set` refuses them)"))
            if ds == D.BUILT and not D.owners_own(doc) and not doc.get(D.ACCEPTED_BY) and not doc.get("imported_from") and str(doc.get("decided")) >= D.BUILT_REVIEW_FROM:
                out.append(Failure("G-W4", rel, f"{rid} is an agent's call (`actor: {doc.get('actor')}`) and {D.BUILT}, but carries no `{D.ACCEPTED_BY}`, so nothing says who reviewed it before a task carried it out (DEC-388)",
                                   f"restore it from git (`git checkout` the file), or `decision unaccept {rid}` and run `decision accept {rid} --built` once its task is closed"))
            if ds != "SUPERSEDED" and status == "deprecated":
                out.append(Failure("G-W4", rel, f"{rid} is `status: deprecated` but `{D.STATUS_KEY}: {ds}`, so a decision not superseded reads as history and the doc guards and G-I3 skip it",
                                   f"drop the `status` key (`git checkout` the file if a hand edit added it; a decision not superseded has none); a decision becomes history only through `decision supersede {rid} <new>`, which sets both keys"))
            elif ds == "SUPERSEDED" and status != "deprecated":
                out.append(Failure("G-W4", rel, f"{rid} is SUPERSEDED but its OKF `status` is {status!r}, not `deprecated`",
                                   f"set `status: deprecated` (`git checkout` the file if a hand edit dropped it), or, if {rid} was never superseded, set `{D.STATUS_KEY}` back: `decision supersede` writes both keys together"))
        return out


# DEC-29 (owner, 2026-10-13a), amended by DEC-69: a stub is stale after this many closes or pauses
# since its last activity. Provenance: JUDGEMENT, the owner's; wrong if a live session idles that long.
ABANDON_AFTER = 3


# Branches (CE-400, DEC-518): what `Engine.branch_lines` reads and suggests.
ASSIGNED_BRANCHES = ("claude/", "ci/")  # a harness's and CI's own names: never spoken about
BRANCH_NAME_MAX = 40  # a suggested name, in characters
BRANCHES_SHOWN = 3  # deletable branches named before the count
CARRIED = " (it brings your uncommitted changes along: where it marks a conflict, keep both sides, then `git add` the file)"
PLAIN_REF_RE = re.compile(r"(?!-)[A-Za-z0-9._/-]+")  # a ref name that is safe unquoted in a shell command


def _branch_id(name: str, prefixes: list[str]) -> str | None:
    """The board id a branch's name leads with (after any folders), else None. A name it reads is
    plain (`PLAIN_REF_RE`), so it can be printed inside a command (CE-400)."""
    if name.startswith(ASSIGNED_BRANCHES) or not PLAIN_REF_RE.fullmatch(name):
        return None
    spelt = {p.lower(): p for p in prefixes}
    m = re.fullmatch(rf"(?:[A-Za-z0-9._-]+/)*({'|'.join(map(re.escape, prefixes))})-([0-9]+)(?:[-_./].*)?", name, re.I | re.A)
    return f"{spelt[m[1].lower()]}-{m[2]}" if m else None


def _branch_name(rid: str, title: str) -> str:
    """The id in lower case, then the title's ASCII words while the whole fits `BRANCH_NAME_MAX`."""
    name = rid.lower()
    for word in re.findall(r"[a-z0-9]+", title.lower()):
        if len(name) + 1 + len(word) > BRANCH_NAME_MAX:
            break
        name += "-" + word
    return name


def _free_name(name: str, local: Iterable[str]) -> str:
    """``name``, or with the first of `-2`, `-3`... that no local branch has or sits under as a folder."""
    held = [b.lower() for b in local]
    names = itertools.chain([name], (f"{name}-{n}" for n in itertools.count(2)))
    return next(c for c in names if not any(b == c.lower() or b.startswith(c.lower() + "/") for b in held))


class Part(NamedTuple):
    """One orient section: its heading, its body, where the rest is when the body is cut, and its
    claim on the cap (lower ``rank`` is served first)."""

    title: str
    body: str
    rest: str
    rank: int = 0


TOML_STRING_RE = re.compile(r'"((?:[^"\\]|\\.)*)"|\'([^\']*)\'')  # a basic or a literal TOML string


_GONE_FILE = re.compile(r"\) (?:names|and \d+ more names?) (.+), which is not in the tree: ")  # the file G-W7 misses (guards.py::op_records)


def _unparseable_oplog(f: Failure, oplog: str) -> bool:
    """``f`` is G-W7's failure for op log lines that do not parse (guards.py::tool_owned)."""
    return f.guard == "G-W7" and f.path == oplog and G.UNPARSEABLE in f.message


def _names_path(cfg: str, rel: str) -> bool:
    """Whether a TOML string in ``cfg`` names the repo-relative path ``rel`` (CE-95): in either
    kind of quotes, with a leading `./`, a trailing space or Windows separators. Whole-line
    comments are skipped. Not checked: a path spelled with a TOML escape (`\\u002f`); a glob that
    matched it (lint says if it now matches nothing); a quoted path in a trailing comment counts,
    so the warning can be one too many."""
    for line in cfg.splitlines():
        if line.lstrip().startswith("#"):
            continue
        for m in TOML_STRING_RE.finditer(line):
            s = m.group(1).replace("\\\\", "\\") if m.group(1) is not None else m.group(2)
            if s.strip().replace("\\", "/").removeprefix("./") == rel:
                return True
    return False


LINES_RE = re.compile(r"^\s*(\d+)\s*(?:-\s*(\d+)\s*)?$")  # `doc archive --lines A-B` (or `A`)


def _line_span(lines: str, rel: str) -> tuple[int, int]:
    """`--lines A-B` (or `A`) as (first, last), numbered from 1 (CE-96)."""
    m = LINES_RE.match(str(lines))
    first, last = (int(m[1]), int(m[2] or m[1])) if m else (0, 0)
    if first < 1 or last < first:
        raise Refusal(f"--lines {lines} is not a range of {rel}'s lines", "give `A-B` (or `A`): the passage's first and last lines, numbered from 1 as an editor numbers them")
    return first, last


def _new_reds(before: list[tuple[str, str]], after: list[tuple[str, str]], moved: set[str]) -> list[tuple[str, str]]:
    """The G-D3 failures of ``after`` (as (doc, message)) that ``before`` does not account for,
    sorted (CE-154, DEC-224). Matched as a multiset, by doc and by message with its leading
    `line N: ` blanked, since a cut or an ARCHIVED line above a pointer already red moves it; and
    the docs in ``moved`` (the doc and its archived copy) count as one doc, since the write moved
    lines between them."""

    def key(f: tuple[str, str]) -> tuple[str | None, str]:
        return (None if f[0] in moved else f[0], G.LINE_AT_RE.sub("", f[1]))

    had = collections.Counter(key(f) for f in before)
    out = []
    for f in after:
        if had[key(f)] > 0:
            had[key(f)] -= 1
        else:
            out.append(f)
    return sorted(out)


def _pointer_note(reds: list[tuple[str, str]], name: str) -> str:
    """What `doc archive` adds to its reply for the G-D3 failures it caused (``reds``, as (doc,
    message)): each doc and line, never rewritten (CE-96, DEC-121). A living doc's pointer is repointed
    by hand; the archived copy's own pointers are never repaired (FRAMEWORK §7.3)."""

    def where(items: list[tuple[str, str]]) -> str:
        at = [f"{path} {msg.split(':', 1)[0]}" if msg.startswith("line ") else path for path, msg in items]
        return ", ".join(at[:6]) + (f" and {len(at) - 6} more" if len(at) > 6 else "")

    own = [r for r in reds if r[0] == name]
    rest = [r for r in reds if r[0] != name]
    out = f"; G-D3 now reports pointers to what moved, none rewritten: {where(rest)}; point each at {name} by hand" if rest else ""
    if own:
        out += f"; G-D3 reads {name}, whose own pointers the move broke ({where(own)}): an archive is never repaired, so take it out of [guards] links and paths"
    return out


def _size(s: str) -> int:
    return len(s.encode("utf-8"))


def fit(head: str, sections: list[Part], cap: int) -> str:
    """Join the sections, in the order given, in at most ``cap`` UTF-8 bytes. Every heading
    appears; a body that does not fit is cut between items and ends in a note saying where the
    rest is. Each section is first given its heading and its cut note (or its whole body, when
    that is smaller); the bytes left over then go to the sections by rank, lowest first, and
    within a rank smallest first. So a long banner (ranked last) never cuts a section a session
    must act on, and one long must-act list cannot crowd out a short one.

    Should the headings and cut notes alone pass the cap, the notes go first from the
    lowest-ranked sections; only the headings themselves can then pass it. Text UTF-8 cannot
    encode (a lone surrogate from a record) is replaced first, so what is counted is what prints."""
    head = _printable(head)
    heads = [_printable(f"\n## {p.title}\n") for p in sections]
    texts = [_printable(p.body.rstrip("\n") + "\n") for p in sections]
    notes = [_printable(_cut_note(p.rest)) for p in sections]
    floor = [_size(h) + min(_size(t), _size(n)) for h, t, n in zip(heads, texts, notes)]
    order = sorted(range(len(sections)), key=lambda i: (sections[i].rank, _size(texts[i]), i))
    spare = cap - _size(head) - sum(floor)
    for i in reversed(order):  # over the cap on headings and notes alone: drop notes, last-served first
        if spare >= 0:
            break
        spare += floor[i] - _size(heads[i])
        floor[i] = _size(heads[i])
    out = [""] * len(sections)
    for i in order:
        budget = floor[i] + max(spare, 0) - _size(heads[i])
        text = texts[i] if _size(texts[i]) <= budget else _cut(texts[i], notes[i], budget)
        out[i] = heads[i] + text
        spare -= _size(out[i]) - floor[i]
    return head + "".join(out)


def _printable(s: str) -> str:
    return s.encode("utf-8", "replace").decode("utf-8")


def _cut(text: str, note: str, budget: int) -> str:
    """``text``'s leading items that fit ``budget`` bytes with ``note`` after them, or nothing
    when the note alone does not fit. An item is a line and the indented lines under it, so a
    pause is never shown without its resume step."""
    items = re.split(r"(?<=\n)(?=[^ \t\r\n])", text)
    keep, size = [], _size(note)
    for item in items:
        if size + _size(item) > budget:
            break
        keep.append(item)
        size += _size(item)
    return "".join(keep) + note if size <= budget else ""


def _cut_note(rest: str) -> str:
    return f"[cut at the orient cap; the rest: {rest}]\n"
