"""One function per operation (FRAMEWORK §8.0.2, AC-18). The CLI (``cli.run``) and the MCP
server (``mcp``) both look the operation up in ``OPS`` and run it with ``Op.call``, so neither
holds its own copy of what an operation does (nor of the commit that follows a write): they only
turn their arguments into the parameters below.

Each function takes the engine, the ``Caller`` (session key and actor), then plain parameters
(str, int, bool, lists, a str->str dict) that both entry points can supply. It returns
``(exit code, text)``: a write's text is one line (AC-19), a read's text is uncapped here and
capped by the MCP server, which points at ``Op.rest`` for what was cut.

Deliberately not here: argument parsing, reading ``--file`` paths, and printing.
"""

from __future__ import annotations

import inspect
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import actors
from . import bootstrap
from . import gate as G
from . import guards as GD
from . import ledger as L
from . import msg as M
from . import okf
from . import upgrade as UP
from .commit import Outcome
from .errors import Refusal
from .store import SESSION_RE, check_lane
from .working import OWNER_WORDS, TASK_BODY, Engine


@dataclass
class Caller:
    """Who is calling. ``session_start`` fills ``session`` in, so the MCP server can remember it.
    ``lane`` is a subagent's, under the coordinator's key (CE-126, DEC-84): the task id it works on,
    from CE_AGENT, the CLI's --agent or the MCP `agent`; None is the coordinator. It rides on the
    Store (``Op.call`` sets it), not through the Engine's signatures, so ``kw`` leaves it out."""

    session: str | None = None
    actor: str | None = None
    lane: str | None = None
    tool_use: str | None = None  # the MCP call's tool-use id, "" when it sent none, None from the CLI (CE-392)

    @property
    def kw(self) -> dict[str, str | None]:
        return {"session": self.session, "actor": self.actor}


# The coordinator's own operations: a session's start, close, pause and pause record. Called with a
# lane they refuse, before anything is written (CE-126): a close or pause takes every lane's lines
COORDINATOR_ONLY = frozenset({"session_start", "session_close", "session_pause", "pause_open"})


@dataclass(frozen=True)
class Op:
    name: str  # the MCP tool name: `<group>_<verb>`, underscored (DEC-15)
    fn: Callable[..., tuple[int, str]]
    write: bool
    rest: str = ""  # reads: where to get what the MCP cap cut
    engine: bool = True  # False: the function takes the repo root (a Path) instead of an Engine, as `init` does
    mcp: bool = True  # False: no MCP tool, only the CLI (gate runs are out of the MCP's scope, FRAMEWORK §8.0.2)

    def target(self, root) -> "Engine | Path":
        """What the function's first parameter gets: an Engine on ``root``, or the root itself."""
        return Engine(root) if self.engine else Path(root)

    def call(self, target: "Engine | Path", c: "Caller", /, **kw) -> tuple[int, str]:
        """Run the operation on ``target`` (from ``self.target``), as the CLI and the MCP server
        both do. A write runs in one store batch, so whatever commit the policy makes after it
        (FRAMEWORK §5.5 rule 4: at a milestone, after every write, or only a pause's) is made
        once, by path, with its op log lines, and its reply says what the commit did; what the
        operation deferred to the batch's end (``Store.after_batch``) ends the reply's first line. A dry run
        writes nothing, so it takes no batch: the batch's lock would create the lock file (CE-98).
        The caller's actor is normalized first (DEC-324, ``actors.committed_actor``); what a direct
        ``Engine`` call is given is kept as given. The caller's lane (CE-126) is checked next, before any read or write, and set on the
        Store: every op line it writes carries it, and its commits take only its lane's lines."""
        c.lane = check_lane(c.lane)
        if c.lane and self.name in COORDINATOR_ONLY:
            raise Refusal(f"{self.name} is the coordinator's, but it was called with agent lane {c.lane}",
                          "a lane is a subagent's; the session's start, close, pause and pause record are the coordinator's: "
                          "unset CE_AGENT (or drop --agent, or the MCP `agent` parameter)")
        exact = c.actor or ""
        if c.actor:  # DEC-324: every committed record names the model by its normalized name; the exact id is kept uncommitted
            c.actor = actors.committed_actor(c.actor)
        if self.engine:
            target.store.lane = c.lane
        if not (self.write and self.engine) or kw.get("dry_run") or kw.get("apply") is False:  # `apply=False`: a dry run (`record migrate`)
            return self.fn(target, c, **kw)
        store = target.store
        store.last_commit = Outcome()
        try:
            with store.batch():
                code, text = self.fn(target, c, **kw)
                actors.remember_exact(store, c.session or "", c.lane, exact, c.actor or "")
        except Refusal as r:
            # refused after a write: what it wrote is committed too (the op log at HEAD must not
            # lag the files it names), and the refusal says what became of it
            line = "" if getattr(r, "reports_commit", False) else store.last_commit.line()
            wrote = f" (what it wrote before the refusal was{line[1:]})" if line else ""
            if wrote or store.flushed:
                raise Refusal(r.message, r.remedy + wrote + (f" ({store.flushed[2:]})" if store.flushed else "")) from r
            raise
        if store.after_text:  # what ran after the batch (a close's gate readers, CE-298) ends the reply's first line
            line, nl, rest = text.partition("\n")
            text = line + store.after_text + nl + rest
        return code, text + store.last_commit.line() + store.flushed

    @property
    def params(self) -> list[inspect.Parameter]:
        """The operation's own parameters, after the engine and the caller."""
        return list(inspect.signature(self.fn, eval_str=True).parameters.values())[2:]


OPS: dict[str, Op] = {}


def op(*, write: bool, rest: str = "", engine: bool = True, mcp: bool = True):
    def register(fn):
        OPS[fn.__name__] = Op(fn.__name__, fn, write, rest, engine, mcp)
        return fn

    return register


def _rel(e: Engine, path) -> str:
    return path.relative_to(e.root).as_posix()


# -- bootstrap (FRAMEWORK §6.9) -----------------------------------------------------------


@op(write=True, engine=False)
def init(root: Path, c: Caller, prefix: dict[str, str] | None = None, dry_run: bool = False, merge_settings: bool = False, skip_settings: bool = False, keep_transcripts: str = "") -> tuple[int, str]:
    """Write the adoption kit's missing files into the repo (config, kit block, contract, hook, skeletons, `.context-engine/` appended to the repo's .gitignore, and the op log's merge=union line to its .gitattributes); never overwrites. `prefix` maps kind -> id prefix, 2 to 5 capitals; on a repo with no context.toml it must name task (init refuses without it; a dry run warns). An existing .claude/settings.local.json without the hook refuses until the owner chooses: merge_settings (yes) or skip_settings (no). `keep_transcripts` (month, year or forever) is the owner's answer to how long Claude Code keeps transcripts, never your guess: it is the one thing init writes outside the repo (`cleanupPeriodDays` in the user's own Claude Code settings, for every project on this machine); without it nothing outside the repo is written."""
    return 0, bootstrap.init(root, prefix or {}, dry_run=dry_run, merge_settings=merge_settings, skip_settings=skip_settings, keep_transcripts=keep_transcripts)


@op(write=False, engine=False, mcp=False)  # CLI only: it runs from the new engine's clone, never the installed engine an MCP server is
def upgrade(root: Path, c: Caller, dry_run: bool = False, pin: str = "") -> tuple[int, str]:
    """What moving this repo's engine pin to the running engine will ask, writing nothing: the release-note steps the pin lacks, the kit files to replace, lint as it will be once they are, and the config no longer read. `pin`: the current pin, when `.context-engine/env/` does not name it. Exits 1 when this engine refuses context.toml, since the report is then partial."""
    if not dry_run:
        raise Refusal("only `upgrade --dry-run` is built (CE-242)", "pass --dry-run to see what an upgrade asks; do the upgrade by hand, kit README § 4")
    return UP.dry_run(root, pin)


# -- sessions (FRAMEWORK §6.1, §6.3, §6.4) ---------------------------------------------


@op(write=True)
def session_start(e: Engine, c: Caller, follows: str = "", continues: str = "") -> tuple[int, str]:
    """Open a framework session: mint its key and write the ledger stub. Call it first, every session. `continues`: the key of the closed session of this same conversation (the owner replied after its eager close); `follows`: the key of a closed session this one follows up (more work found after its close); one or neither. The stub records it, and orient shows what that session left (and, for `continues`, the thread). A closed session is never reopened."""
    c.session = e.session_start(actor=c.actor, follows=follows, continues=continues, tool_use=c.tool_use)
    link = f"; follows {follows.strip()}" if follows.strip() else f"; continues {continues.strip()}" if continues.strip() else ""
    out = f"session {c.session} opened (stub written to {e.w.ledger}{link}); pass --session {c.session} or set CE_SESSION={c.session}"
    other = e.actor_spellings(c.actor or "")
    if other:  # CE-122: one agent keeps one spelling, so a query for it finds all its lines
        tied = [a for a, n in other if n == other[0][1]]  # CE-317: equal counts name every tied spelling, not the one that sorts first
        known = ", ".join(f"`{a}` ({n} op line{'s' if n != 1 else ''})" for a, n in other[:3])
        out += (f"\nwarning: the op log already signs this agent as {known}, not `{c.actor}`; unless this is another model, "
                f"set CE_ACTOR to this model's id (it is committed as {' or '.join(f'`{a}`' for a in tied[:3])}; or pass --actor) for this session's writes")
    if warn := getattr(e, "actor_warning", ""):  # CE-317: the actor names no model id
        out += f"\n{warn}"
    if warn := getattr(e, "publish_warning", ""):  # CE-28: the question index is best effort
        out += f"\n{warn}"
    return 0, out


@op(write=True)
def session_close(e: Engine, c: Caller, summary: list[str], rows: str = "", guards: str = "", read: str = "", asked: str = "", pushed: str = "", ci: str = "", owed: list[str] | None = None,
                  banner: str = "", seen: str = "", housekeeping: bool = True, settled: list[str] | None = None) -> tuple[int, str]:
    """Clean close in one call: close housekeeping (`hk run close`, unless `housekeeping` is false), then this session's ledger entry over its stub, then the banner only when `banner` is given (with `seen`, the hash banner_show printed); one commit. `summary` is the owner digest, at most 7 lines; it and `owed` are all a usual close passes. Left out, `rows` is written from this session's op lines and the tasks the owner asked for, and `guards`, where [gate] require is set, from the run ledger (refused where it takes a judgement: a red gate, or code no run covers). `read` is ignored. Without `banner` the banner is kept, and the close's op line says so: its lines are durable, and orient generates the rest; refused until some close has written the banner (`banner: set`), so a repo's first close under CE-195 passes one. When the close leaves NOW below its cap while tasks not at HOLD stay open (G-W5 red), its reply's first line ends in a WARNING with G-W5's message and the `task promote <id> NOW` remedy, for the digest; the close is never refused for it. Commits of HEAD on no remote are warned of the same way (local git only, quiet with no remote). `pushed` records a push orient flagged as made while no session was open (`<sha>: what was pushed, and whether the gate ran first`), which clears that flag. `ci` records the CI verdict on a pushed commit orient lists as owed (`<sha>: green|red, <the run's id or URL>`), which clears that line; left out where [gate.ci] is set, the engine asks CI once and records a finished run. Where [gate] require is set, `guards` opens with its gate tier (`whole:`, `targeted:`, `red:`, `partial:`, `not run`), refused if the run ledger does not bear it out or `not run` follows a commit of this session in the scope; `red`/`partial` need a Still owed line and an open `whole gate` baton; the engine appends the last whole-green id and, past [working] whole_gate_every code closes with no `whole` one, a `whole gate owed` Still owed line and a WARNING (never a refusal, DEC-443). `asked` names the question ids it opens with (`ASK-5, ASK-6 raised in chat`); one that opens with any other word (`none ...`) names none. Agent calls a non-owner accepted this session (not those accepted `--covered-by` an owner record, CE-284; `--gap` ones count) are counted in an `accepted:` receipt (flagged: a summary line names the id; silent: not); when any are silent the summary needs a line holding `<S> accepted silently`, and the refusal gives it. `settled`: the ids (`msg_list`) of the owner's messages with nothing more to record; refused while a message since the last close is neither taken whole nor named there; where the transcript cannot be read the reply says `owner messages not checked` and why."""
    receipts = {"guards": guards, "asked": asked, "pushed": pushed, "ci": ci}
    return 0, e.session_close(c.session, actor=c.actor, rows=rows, summary=summary, receipts=receipts, owed=owed or [], banner=banner or "", seen=seen or "", housekeeping=housekeeping, settled=settled or [], tool_use=c.tool_use)


@op(write=True)
def session_tasks(e: Engine, c: Caller, ids: list[str] | None = None) -> tuple[int, str]:
    """Intake: name the board items the owner asked this session for (added to the stub's `tasks:` line), so "every task asked for is done" is read from the record; with no ids, only reports. The reply gives each one's state and whether every one is closed: then close the session (close eagerly). `session close` refuses rows that do not name each one."""
    return 0, e.session_tasks(ids or [], **c.kw)


@op(write=True)
def session_pause(e: Engine, c: Caller, rows: str, deferred: str) -> tuple[int, str]:
    """Pause: write a pause entry instead of a clean close; `deferred` names what was skipped. Refused unless this session has an open pause record of its own: run `pause open` first, so the paused session can be resumed."""
    return 0, e.session_pause(c.session, actor=c.actor, rows=rows, deferred=deferred, tool_use=c.tool_use)


@op(write=True)
def session_abandon(e: Engine, c: Caller, key: str = "", force: bool = False, stale: bool = False) -> tuple[int, str]:
    """Mark another session's stale `kind: open` stub `kind: abandoned`, keep its lines, add the `abandoned:` line and file a baton for what it left uncommitted. `stale`: every stub with 3 or more closes or pauses since its last activity (start-of-session housekeeping; list what it did in the close digest). A single `key` short of that is refused unless `force`, on the owner's word; the session's own key always is."""
    return 0, e.session_abandon(key, session=c.session, actor=c.actor, force=force, stale=stale)


@op(write=True)
def session_touch(e: Engine, c: Caller) -> tuple[int, str]:
    """A live session that only reads says it is alive: one `session.touch` op line and no file written, so its staleness is 0 and neither `session abandon --stale` nor G-W11 takes its stub (DEC-29). Refused unless this session's stub is `kind: open`. The line is committed with the session's next commit."""
    return 0, e.session_touch(**c.kw)


# -- reads ------------------------------------------------------------------------------


@op(write=False)
def orient(e: Engine, c: Caller) -> tuple[int, str]:
    """The session-start read in one capped response: banner, batons and pauses, the board's NOW and NEXT, questions to raise, the top item."""
    return 0, e.orient(c.session).rstrip("\n")


@op(write=False, rest="`context-engine routes` in a shell")
def routes(e: Engine, c: Caller) -> tuple[int, str]:
    """Where each framework component lives and how it may change, one line each."""
    return 0, e.routes()


@op(write=False, rest="`context-engine coverage` in a shell")
def coverage(e: Engine, c: Caller) -> tuple[int, str]:
    """FRAMEWORK's components, procedures, guards and operations, each with its build status (built, deferred, open work, done, ...), generated on demand from the spec, the newest coverage map, the board, the guards lint reports and the operations the engine registers; never stored."""
    return 0, GD.render_status(e).rstrip("\n")


@op(write=False, rest="`context-engine lint` in a shell")
def lint(e: Engine, c: Caller, working: bool = False, headroom: bool = False) -> tuple[int, str]:
    """Failures only, each with its remedy; `working` runs the working-state guards alone.
    `headroom` also prints the G-D1 headroom warnings (a routed doc at or over 95% of its
    line or byte cap) after the failures; a warning never fails lint (CE-231)."""
    failures = e.lint(working=working)
    out = "\n".join(map(str, failures)) or "lint: clean"
    notices = GD.control_notices(e) if not working else []
    if notices:
        out += "\n" + "\n".join(notices)
    if headroom:
        warnings = GD.headroom(e)
        if warnings:
            out += "\n" + "\n".join(warnings)
    return (1 if failures else 0), out


@op(write=False, rest="`context-engine plan check <path>` in a shell")
def plan_check(e: Engine, c: Caller, path: str) -> tuple[int, str]:
    """Before a build (FRAMEWORK §6.6's build ladder): every backticked repo path and `file::symbol` the plan at `path` (from the repo root, or absolute) cites outside fenced code exists, by G-D3's resolution (case-exact; a bare file name anywhere in the repo; each dotted part of a symbol a word in the file; a path from the plan's own directory when the plan is in the repo). Put ` (new)` right after the span of a path or `file::symbol` the plan creates: it, and every other citation of it or of what is under it, is not checked; a marked path that exists is not new, so its mark exempts nothing and fails (mark each new `file::symbol` a plan adds to a file). Lists each citation that names nothing, or names files whose texts differ, by line; exits 1 when any does, or when the plan cites nothing; a plan that fails goes back to its planner. Writes nothing."""
    return GD.plan_check(e.root, path)


# -- the owner's messages (FRAMEWORK §6.2, CE-397) -----------------------------------------


@op(write=False, rest="`context-engine msg list [<id>]` in a shell")
def msg_list(e: Engine, c: Caller, id: str = "", unscreened: bool = False) -> tuple[int, str]:
    """The owner's messages in this session's own conversation since its last close that are not recorded or settled yet, read from Claude Code's transcript: id, time, length, opening words, tagged quotes (`#1`), flags. `id`: that message whole (or `<id>#<n>`, a quote), as a record would hold it. `unscreened`: the messages nobody has screened, whole, as many as fit one reply; one too long to show is named, never cut. Pass `session`: it says whose conversation."""
    if c.session and not SESSION_RE.match(c.session):
        raise Refusal(f"session key {c.session!r} is not like 2026-10-08a", "pass the key `session start` gave this session")
    seen, known = e.owner_messages(c.session or "")
    if id.strip():
        return 0, M.one(seen, known, id)
    return 0, M.unscreened(seen, known, e.w.read_max_bytes) if unscreened else M.listing(seen, known)


@op(write=True)
def msg_screen(e: Engine, c: Caller, ids: list[str], omit: list[str] | None = None, quote: list[str] | None = None) -> tuple[int, str]:
    """Say what must be left out of the owner's messages before one is recorded. `omit`: `<label>: <exact text>` for each private detail, the label one of name, contact, key, link, path, other; every place it stands is left out. `quote`: each passage worth recording on its own, copied exactly; it is then taken as `<id>#<n>`. With neither, `ids` (several allowed) are marked as read and holding nothing private. Screening again only adds. Writes no text and no op line, only positions, in an untracked file."""
    e._check(c.session, c.actor)
    ids = [i.strip().lower() for i in ids if i.strip()]
    if not ids or len(ids) > 1 and (omit or quote):
        raise Refusal("`omit` and `quote` are of one message" if ids else "no message id", "give one id with them; several ids only to say that nothing in them is private")
    private = e.store.private_dir()
    if private is None:
        raise Refusal("this repo has no private directory to keep a screening in ([engine] lockfile is at the root)", M.BY_FILE)
    with e.store.lock():
        seen, known = e.owner_messages(c.session or "")
        new = [M.screen(M.pick(seen, i), known.get(i, M.Mark()), omit or [], quote or []) for i in dict.fromkeys(ids)]
        M.write(private, new)
        known = M.marks(private)
    out = []
    for i in dict.fromkeys(ids):
        k = known[i]
        labels = f" ({', '.join(dict.fromkeys(label for *_, label in k.omit))})" if k.omit else ""
        out.append(f"{i}: screened, {len(k.omit)} left out{labels}, {len(k.quotes)} quote{'' if len(k.quotes) == 1 else 's'}")
    return 0, "; ".join(out)


def _owner_text(e: Engine, c: Caller, given: str | None, msg: str, what: str) -> tuple[str, Callable[[str], None]]:
    """The owner's words an operation records, given as text or as a message's id, never both, and what marks the
    message taken by a record: run at the batch's end, so an operation that is refused marks nothing (CE-397)."""
    if not msg.strip():
        if given is None:
            raise Refusal(f"got no {what}", f"pass the {what}, or `msg`, the id `msg list` gives the owner's message")
        return given, lambda rid: None
    if given:
        raise Refusal(f"got the {what} twice, as text and as message {msg.strip()}", "give them one way")
    private = e.store.private_dir()
    if private is None:
        raise Refusal("this repo has no private directory to keep a screening in ([engine] lockfile is at the root)", M.BY_FILE)
    seen, known = e.owner_messages(c.session or "")
    text, m, n = M.take(seen, known, msg)

    def taken(rid: str) -> None:
        def mark() -> str:
            with e.store.lock():
                M.write(private, [{"id": m.id, "as": rid, **({"quote": n} if n else {})}])
            return f"; from message {m.id}" + (" (still listed until settled)" if n else "")

        e.store.after_batch.append(mark)

    return text, taken


# -- the board (FRAMEWORK §5.2) -----------------------------------------------------------


@op(write=True)
def task_new(e: Engine, c: Caller, title: str, kind: str = "task", pri: str = "LATER", brief: str = "", deps: list[str] | None = None, body: str = "", id: str = "", goals: list[str] | None = None, not_dup: list[str] | None = None, label: list[str] | None = None, msg: str = "") -> tuple[int, str]:
    """File a board item. `brief` is a constraint, not a summary (at most 120 characters). `id` is one this session reserved (`id_reserve`), or keeps an imported number (a never-used id of the kind's series); none takes the next. `goals` names the charter goals (G-n) a task serves; required where `[guards] task_goals` names the kind. An item that reads like one of its kind, open or closed, is refused (`[working] dup_threshold`): `not_dup` names every match read and found to be a different task. `label` gives its labels, one word each, stored lowercase: `bug` says what exists does something wrong and changes no rule. `msg`: a screened message of the owner's (`msg_list`), whole by its id or a quote as `<id>#<n>`, copied under `## Owner words`."""
    near, taken = [], None
    if msg.strip():
        words, taken = _owner_text(e, c, None, msg, "words")
        body = body if body.strip() else TASK_BODY.format(summary=title + ".")
        earlier = okf.get_section(body, OWNER_WORDS)  # kept: the message goes after it
        quoted = "\n".join(f"> {ln}" if ln.strip() else ">" for ln in words.replace("\r\n", "\n").strip("\n").split("\n"))
        body = okf.set_section(body, OWNER_WORDS, (earlier + "\n\n" if earlier else "") + quoted)

    def compare() -> str:
        log, said = e.dup_check(kind, title, brief, body, not_dup or [])
        near.append(said)
        return log

    rec = e.new(kind, title, pri=pri, brief=brief, deps=deps or [], body=body, rid=id, goals=goals or [], compare=compare, labels=label or [], **c.kw)
    if taken:
        taken(rec.id)
    return 0, f"{rec.id}: created at {pri} ({_rel(e, rec.path)}){''.join(near)}"


@op(write=True)
def task_import(e: Engine, c: Caller, path: str, kind: str = "task") -> tuple[int, str]:
    """Import a legacy board: `path` is a JSON Lines file, one `{"id": ..., "fields": {...}, "body": "..."}` object per line (`body` optional, no other key), of the board kind `kind`. Every id and value kept, nothing defaulted; all or nothing. Each record's op line keeps the moved/updated/closed/last_asked values it was written with, so G-W7 checks them; a value the schema does not take (a plain date in a session-key field) is refused, naming its line: keep it in a key of the repo's own. Not a milestone: commit it by path."""
    return 0, e.import_board(path, kind=kind, **c.kw)


@op(write=True)
def task_set(e: Engine, c: Caller, id: str, fields: dict[str, str] | None = None, unset: list[str] | None = None, mechanical: bool = False) -> tuple[int, str]:
    """Set or unset frontmatter fields the operations do not own (e.g. brief, labels, `aliases`: the item's earlier ids, e.g. aliases=[1h]). `not_before` (a timestamp with its offset) holds an open task at HOLD until that time: before it the task neither leaves HOLD nor closes unless the field is unset."""
    return 0, e.set(id, fields or {}, unset=tuple(unset or ()), mechanical=mechanical, **c.kw)


@op(write=True)
def task_promote(e: Engine, c: Caller, id: str, pri: str) -> tuple[int, str]:
    """Move an item to another tier; NOW holds exactly one, NEXT at most five, owner questions counted apart from the rest. Moving the NOW item down while tasks not at HOLD stay open: the reply warns that G-W5 is red until the owner picks one to promote."""
    return 0, e.promote(id, pri, **c.kw)


@op(write=True)
def task_dep(e: Engine, c: Caller, id: str, add: list[str] | None = None, remove: list[str] | None = None) -> tuple[int, str]:
    """Add or remove dependencies by id."""
    return 0, e.dep(id, add=add or [], remove=remove or [], **c.kw)


@op(write=True)
def task_comment(e: Engine, c: Caller, id: str, text: str, mechanical: bool = False) -> tuple[int, str]:
    """Append one dated line to the item's ## Log."""
    return 0, e.comment(id, text, mechanical=mechanical, **c.kw)


@op(write=True)
def task_touch(e: Engine, c: Caller, id: str, mechanical: bool = False) -> tuple[int, str]:
    """Mark the item as moved this session without changing anything else."""
    return 0, e.touch(id, mechanical=mechanical, **c.kw)


@op(write=True)
def task_close(e: Engine, c: Caller, id: str, msg: str = "", body: str = "", residual: list[str] | None = None, verdict: str = "", paths: list[str] | None = None) -> tuple[int, str]:
    """Close an item; `msg` says what finished it and is required. A milestone: the engine commits it with `Closes: <id>`, and `body` goes in that commit's message (the `Sabotage:` and receipt lines). `residual` answers "did this work leave a residual risk?": ["none"], or one `<risk> | rung: <rung> | why: <why> | control: <control> | affects: <who>` per risk, each filed in the register as its next id (the register is created on first use, its ids `RISK-n`); required on an item labelled `hazard`. `verdict` is `<KILL|PASS|VOID>: <evidence>` against the item's pre-registered `## Kill bar` (written with task_section before the run): required when the bar exists, refused without one. Closing the NOW item while tasks not at HOLD stay open: the reply warns that G-W5 is red until the owner picks one to promote. `paths` names the work's files, not yet committed: then one commit, titled `<id>: <msg>`, holds them and the close, whatever the commit policy; every check of it (a change to commit, the gate, lint, what git would refuse) runs before anything is written. Without it, commit the work first, then close."""
    return 0, e.close(id, msg, body=body, residuals=residual, verdict=verdict, paths=paths, **c.kw)


@op(write=True)
def task_reopen(e: Engine, c: Caller, id: str, msg: str = "") -> tuple[int, str]:
    """Reopen a closed item; `msg` says why. An answered owner question never reopens: change its decision, or `ask_new`."""
    return 0, e.reopen(id, msg, **c.kw)


@op(write=True)
def task_section(e: Engine, c: Caller, id: str, name: str, text: str) -> tuple[int, str]:
    """Replace one named ## section of the item's body (not ## Log: use task_comment)."""
    return 0, e.section(id, name, text, **c.kw)


@op(write=False, rest="narrow it with `pri`, `state` or `label`")
def task_list(e: Engine, c: Caller, state: str = "open", pri: str | None = None, label: str | None = None) -> tuple[int, str]:
    """The board, one line per item, by tier then id. `state` is open, closed or all."""
    rows = e.list(state=None if state == "all" else state, pri=pri, label=label)
    return 0, "\n".join(rows) or "no matching items"


@op(write=False, rest="give a smaller head, or more specific words")
def task_find(e: Engine, c: Caller, text: str, head: int = 10) -> tuple[int, str]:
    """Board items most like `text`, best first, by shared wording: look before `task_new`. A low score never means there is no duplicate."""
    if not text.strip():
        raise Refusal("`task find` got no text", "give the words to look for, e.g. the title you mean to file")
    found, unread = e.alike(e._board(), text)
    rows = [f"{m.score:.2f}  {r.id:<7} {r.doc.get('pri')!s:<7} {r.doc.get('title')}" + (f"  (closed {r.doc.get('closed')})" if r.doc.get("state") == "closed" else "")
            for m, r in found[: head if head > 0 else None]]
    return 0, "\n".join([*(rows or ["no matching items"]), *([unread] if unread else [])])


@op(write=False, rest="ask for one `section`, or a smaller `head`")
def task_show(e: Engine, c: Caller, id: str, section: str | None = None, head: int = 5) -> tuple[int, str]:
    """One item: its head line, then its body or one `section`; ## Log shows the newest `head` entries (0 for all). `id` may be an alias (an earlier id); the reply says which record it named."""
    return 0, e.show(id, section=section, head=head).rstrip("\n")


# -- ids (FRAMEWORK §8.3 G-D2, CE-105, CE-119) -----------------------------------------------


@op(write=True)
def id_reserve(e: Engine, c: Caller, kind: str, count: int = 1) -> tuple[int, str]:
    """Reserve the next `count` ids (1 to 20) of a board or append-only kind's series for this session, before writing a batch of records that cite each other, or a draft that cites a record not yet written: cite the ids, then write each with `task_new`, `ask_new` or `record_new` `id=`. No other write hands a reserved id out, and another session's `id=` is refused; one never written stays a gap (ids are never reused). Never cite a guessed id or a `DEC-<NEW>` placeholder."""
    return 0, e.reserve(kind, count, **c.kw)


# -- owner questions (FRAMEWORK §5.3) -----------------------------------------------------


@op(write=True)
def ask_new(e: Engine, c: Caller, title: str, pri: str = "NEXT", brief: str = "", blocks: list[str] | None = None, body: str = "", id: str = "", answered: str = "", decision_title: str = "", ruling: str = "", ruled_by: str = "", grant: bool = False) -> tuple[int, str]:
    """File an owner question (ASK-n); raise it in chat this session. `body` states the context, two or more options (one list item or `###` heading each, or one bold-led line each where it has neither) and a recommendation with its why, or `none (too costly): <why>` or `none (needs human judgement): <why>`; a body lacking one is refused (FRAMEWORK §5.3). `id` is one this session reserved (`id_reserve`), or keeps an imported number (Q8 as ASK-8; then `task_set` aliases=[Q8]). `answered`: the owner already answered it in chat (a question with no ask record behind it): their words, verbatim; the question is filed closed and the words recorded as a decision titled `decision_title`, as ask_answer does (with `ruling` and `ruled_by` for a delegated ruling), in one milestone. With `grant` (and `answered`, no `decision_title`), the words were a one-off permission: recorded as ask_answer's `grant` records them, minting no decision."""
    if answered or decision_title or ruling or ruled_by or grant:
        return 0, _whose(e, c, e.ask_answered(title, answered, title=decision_title, pri=pri, brief=brief, body=body, blocks=blocks or [], rid=id, ruling=ruling, ruled_by=ruled_by, grant=grant, **c.kw))
    rec = e.ask_new(title, pri=pri, brief=brief, body=body, blocks=blocks or [], rid=id, **c.kw)
    return 0, f"{rec.id}: question created at {pri}; raise it in chat this session"


def _whose(e: Engine, c: Caller, line: str) -> str:
    """``line``, a write of an owner's words, noting a newer open session of this actor (CE-358)."""
    key = e.newer_own_session(c.session)
    return line + (f"; NOTE: recorded under {c.session}, but you also have a newer open session, {key}: if the owner said this there, set CE_SESSION={key} for what follows" if key else "")


@op(write=True)
def ask_raised(e: Engine, c: Caller, ids: list[str]) -> tuple[int, str]:
    """Record that these questions were raised in chat this session."""
    return 0, e.ask_raised(ids, **c.kw)


@op(write=True)
def ask_comment(e: Engine, c: Caller, id: str, words: str) -> tuple[int, str]:
    """The owner spoke on a question without answering it: record their words verbatim, blockquoted and dated, under the question's `## Owner words`, and leave it open (it counts as asked this session, as `ask later` does). `ask answer` later cites them. Not for an answer: that closes it (`ask answer`)."""
    return 0, _whose(e, c, e.ask_comment(id, words, **c.kw))


@op(write=True)
def ask_later(e: Engine, c: Caller, id: str) -> tuple[int, str]:
    """The owner deferred the question: stop it counting as overdue for now."""
    return 0, e.ask_later(id, **c.kw)


@op(write=True)
def ask_answer(e: Engine, c: Caller, id: str, words: str | None = None, title: str | list[str] = "", ruling: str = "", ruled_by: str = "", grant: bool = False, accepts_recommendation: bool = False, msg: str = "") -> tuple[int, str]:
    """Record the owner's answer, verbatim, as a decision titled `title`, and close the question. If the owner delegated the ruling, `words` are their delegating words, `ruling` the ruling and `ruled_by` who made it (both or neither): the decision is `actor: owner asked` with `ruled_by`, and the ruling sits under `## Ruling`, apart from the owner's words. Answering a question at NOW while tasks not at HOLD stay open: the reply warns that G-W5 is red until the owner picks one to promote. `title` is required unless `grant`. With `grant`, the words are a one-off permission (the owner said yes to one thing, making no choice to keep): no decision is minted and no `title`, `ruling` or `ruled_by` is taken; the words go verbatim under the question's `## Grant`, hashed into its `answered:`, the session stub gets a `granted:` line, and `session_close` refuses a summary that does not quote the words. One reply to several questions: `id` takes their ids with commas (`ASK-1,ASK-2`) and `title` one title each, in the same order; each gets its own decision with the whole quote, all or nothing. `accepts_recommendation` (the owner said yes to the recommendation) copies each question's Recommendation, which is agent text, under `## Accepted recommendation`, outside the owner's quote; a question with none is refused. `msg` in place of `words`: a screened message of the owner's (`msg_list`), whole by its id or a quote as `<id>#<n>`."""
    words, taken = _owner_text(e, c, words, msg, "words")
    line = _whose(e, c, e.ask_answer(id, words, title=title, ruling=ruling, ruled_by=ruled_by, grant=grant, accept=accepts_recommendation, **c.kw))
    taken(id)
    return 0, line


@op(write=True)
def ask_decide(e: Engine, c: Caller, id: str, why: str, title: str = "", sources: list[str] | None = None, opinion: str = "", opinion_by: str = "") -> tuple[int, str]:
    """Close an open owner question with the caller's own PROVISIONAL decision (`actor: agent (<model-id>)`, never the owner's), titled `title`, when it follows from owner-authored records. `why` is the reasoning; `sources` the record ids it is derived from (at least one a live story, an owner decision that stands, or a charter goal); `opinion` the arbiter's one second opinion, verbatim, and `opinion_by` its model id. The decision's refs name the question and every source, and its body holds the why, a `Derived from:` line and the opinion under `## Second opinion`. The question closes with `agent_decided:`; the owner overturns it with ask_answer (their decision supersedes the agent's) or confirms the decision with decision_accept, and task_reopen refuses it. The session stub gets a `decided:` line, and `session_close` refuses a summary that does not name the question and its decision."""
    return 0, e.ask_decide(id, why, title=title, sources=sources or [], opinion=opinion, opinion_by=opinion_by, **c.kw)


# -- batons and pauses (FRAMEWORK §5.4) --------------------------------------------------


@op(write=False, rest="open the records in the baton and pause directories (`state: open`)")
def baton_list(e: Engine, c: Caller) -> tuple[int, str]:
    """The open batons and pause records, the caller's own first, then pauses, each pause with its resume step and each baton with why it was skipped: orient's must-act section in full."""
    return 0, "\n".join(e.carried_lines(c.session, why=True)) or "no open batons or pauses"


@op(write=True)
def baton_add(e: Engine, c: Caller, step: str, why: str = "") -> tuple[int, str]:
    """Hand a skipped step to the next session."""
    return 0, e.baton_add(step, why, **c.kw)


@op(write=True)
def baton_done(e: Engine, c: Caller, id: str, evidence: str) -> tuple[int, str]:
    """Close a baton (any session may); `evidence` says how it was done."""
    return 0, e.baton_done(id, evidence, **c.kw)


@op(write=True)
def hk_expire_batons(e: Engine, c: Caller) -> tuple[int, str]:
    """Housekeeping: turn batons and pauses older than two sessions into tasks."""
    return 0, e.expire_batons(session=c.session, actor=c.actor or "process:housekeep")


@op(write=True)
def hk_close(e: Engine, c: Caller, id: str = "", commit: str = "", ledger: str = "", scan: bool = False) -> tuple[int, str]:
    """Housekeeping: close an open item only on recorded evidence, mechanically, citing it (G-W9): `commit`, a commit in HEAD's history whose `Closes:` trailer names it (checked in git), or `ledger`, a session key whose ledger entry's rows name it closed. `scan`: every open task some commit's trailer names; each it cannot close is listed with why. Never on the caller's word: anything else is the session's own `task_close`."""
    return 0, e.hk_close(id, commit, ledger=ledger, scan=scan, session=c.session, actor=c.actor or "process:housekeep")


@op(write=True)
def hk_comment(e: Engine, c: Caller, id: str = "", commit: str = "", text: str = "", scan: bool = False, since: str = "") -> tuple[int, str]:
    """Housekeeping: a commit becomes a dated, mechanical comment on the open task its title leads with (`CE-n: ...`): `id` and `commit` (in HEAD's history; the comment is `<short sha>: <subject>`, or, with `text` (tier 1's judgement), `<short sha>: <text>` unless the text already cites the hash), or `scan`: every commit with a `Session:` line in this session's range (or `since`..HEAD), listing what it skipped; a title that names an open task other than by leading with its id is listed as a `tier 1:` line, for a judgement and nothing written. A commit whose `Closes:` names the item is left for `hk_close`; a hash the item's log cites is not commented twice."""
    return 0, e.hk_comment(id, commit, text=text, scan=scan, since=since, session=c.session, actor=c.actor or "process:housekeep")


@op(write=True)
def hk_reconcile(e: Engine, c: Caller, commits: list[str] | None = None, text: str = "") -> tuple[int, str]:
    """Housekeeping: write the `kind: foreign` ledger entry for the foreign commits orient lists (made with no `Session:` line): every one, or the `commits` named (7 to 40 hex). `text` says what one commit changed, in place of its subject. What they made stale, and any intent they state, stay yours to record."""
    return 0, e.hk_reconcile(commits or [], text, session=c.session, actor=c.actor or "process:housekeep")


@op(write=True)
def hk_run(e: Engine, c: Caller, phase: str, check: bool = False, anyway: bool = False) -> tuple[int, str]:
    """Housekeeping's tier-0 run in one call: `phase` `start` (after session_start: session_abandon stale, hk_stamp_asked, hk_comment scan) or `close` (before session_close: hk_expire_batons, hk_close scan, empty .gitkeep files), each sub-operation as its own tool does it, with the hk_ actor rule. `check`: the plan, one line per operation, and nothing written. The reply lists every operation, the procedures rows it does not do, then its writes and op log lines (G-W10). Where `[housekeeping] max_writes` is set, a bigger plan is refused before any write unless `anyway` (the owner's word)."""
    return 0, e.hk_run(phase, check=check, anyway=anyway, session=c.session, actor=c.actor or "process:housekeep")


@op(write=True)
def hk_stamp_asked(e: Engine, c: Caller) -> tuple[int, str]:
    """Housekeeping: stamp each open question's `last_asked` from the newest finished ledger entry whose `asked` receipt opens with its id (`none raised: ASK-30 ...` names none), where that is newer (a receipt written by hand, or given to `session close` without `ask raised`)."""
    return 0, e.stamp_asked(session=c.session, actor=c.actor or "process:housekeep")


@op(write=True)
def pause_open(e: Engine, c: Caller, in_flight: str, resume: str, evidence: str = "", deferred: list[str] | None = None) -> tuple[int, str]:
    """Write a pause record (branch and dirty paths from git) and commit it."""
    return 0, e.pause_open(in_flight, resume, evidence=evidence, deferred=deferred or [], **c.kw)


@op(write=True)
def pause_resume(e: Engine, c: Caller, id: str) -> tuple[int, str]:
    """Pick a pause back up and mark it done."""
    return 0, e.pause_resume(id, **c.kw)


# -- append-only records (FRAMEWORK §8.0.1) ----------------------------------------------


@op(write=True)
def record_new(e: Engine, c: Caller, kind: str, title: str, body: str | None = None, fields: dict[str, str] | None = None, id: str = "", msg: str = "") -> tuple[int, str]:
    """A new decision or story, stamped when it is created, with the next free id or `id` (one this session reserved with `id_reserve`). Owner words go in `body` verbatim; set actor=owner in `fields`. Where the owner's words are kept apart (`[guards] words` set, stories `replaced`): `record new <words kind>` records one whole message of the owner's, verbatim, with actor `owner` or `human:<id>`; a story is an agent's statement (actor `agent (<who>)`), its `words` naming the words records or decisions it rests on, created with no hash. A ruling made on the owner's delegation: `ruled_by` (who ruled) and an actor that is not the owner alone (`owner asked`) in `fields`, and a body of the owner's delegating words verbatim, then a `## Ruling` section holding the ruling. `msg` in place of `body`: a screened message of the owner's (`msg_list`), whole by its id or a quote as `<id>#<n>`; then the actor is `owner` or `human:<id>`. A words record takes the whole message only, never a quote."""
    if msg.strip() and not _is_owner((fields or {}).get("actor")):
        raise Refusal("a message of the owner's would be recorded under another actor", "set `actor=owner` (or `human:<id>`); your own words go in as text")
    if "#" in msg and kind == e.store.config.guards.words:  # a words record is one whole message (FRAMEWORK §3.2, DEC-465)
        raise Refusal("a words record holds one whole message, not a quote of it",
                      f"give the whole message (`msg {msg.strip().partition('#')[0] or '<id>'}`); a quote goes into a decision, an amendment, an answer or a task")
    body, taken = _owner_text(e, c, body, msg, "body")
    rec = e.record_new(kind, title, body, fields or {}, rid=id, **c.kw)
    taken(rec.id)
    line = f"{rec.id}: created{' and stamped' if rec.doc.get('body_sha') else ''} ({_rel(e, rec.path)})"
    return 0, _whose(e, c, line) if _is_owner(rec.doc.get("actor")) else line


def _is_owner(actor: object) -> bool:
    """Whether ``actor`` is the owner or a person, alone: not `owner asked`, whose ruling is another's."""
    actor = str(actor or "").strip().lower()
    return actor == "owner" or actor.startswith("human:")


@op(write=True)
def record_stamp(e: Engine, c: Caller, ids: list[str]) -> tuple[int, str]:
    """Stamp `body_sha` on unstamped append-only records; all or nothing."""
    return 0, e.stamp(ids, **c.kw)


@op(write=True)
def record_amend(e: Engine, c: Caller, id: str, text: str = "", speaker: str = "", see: str = "", msg: str = "") -> tuple[int, str]:
    """Append a dated entry under ## Amendments: the only change an append-only body takes. With `speaker` (`owner` or `human:<id>`, CE-278, DEC-420), `text` is that person's words, verbatim: the entry keeps the recording agent in its header and opens with the engine-written lead `owner's words (by owner): `, the op line records `speaker`, `decision accept --owners` does not hold the decision back for it, lint fails the lead with no op line, and the session close digest must quote it. Without it the entry is the agent's own call, which an owner's own decision refuses (CE-286, DEC-377): record the call as a new decision with `refs` naming this one, then `see` (a decision id whose `refs` include `id`) writes the engine's fixed pointer entry `see <id> (a call recorded as its own decision)`: no text, no `speaker`. The op line carries a hash of the entry's text, which lint checks. `msg` in place of `text`, only with `speaker`: a screened message of the owner's (`msg_list`), whole by its id or a quote as `<id>#<n>`."""
    if msg.strip() and not speaker.strip():
        raise Refusal("a message of the owner's with no `speaker`", "pass `speaker` (`owner` or `human:<id>`): the entry then says whose words they are")
    text, taken = _owner_text(e, c, text or "", msg, "text")  # none with `see`
    line = e.amend(id, text, speaker=speaker, see=see, **c.kw)
    taken(id)
    return 0, _whose(e, c, line) if speaker else line


@op(write=True)
def record_correct(e: Engine, c: Caller, id: str, after: str, text: str) -> tuple[int, str]:
    """Insert `[text]` right after the one place `after` occurs in a stamped record's text; insert-only and logged; body_sha keeps pinning the words as typed. A change of meaning is record_amend."""
    return 0, e.correct(id, after, text, **c.kw)


@op(write=True)
def record_waive(e: Engine, c: Caller, id: str, guard: str, text: str, reason: str) -> tuple[int, str]:
    """Sign off one exact text that one guard (G-D3) fails in one stamped append-only record, with the reason: a `waived:` entry under ## Amendments and its op line. Lint then skips that text, for that guard, in that record, on the lines above the entry only; never a whole guard, never text added later. Copy the text from the record, not from lint's line. An agent may waive; the close digest names it."""
    return 0, e.waive(id, guard, text, reason, **c.kw)


@op(write=True)
def record_retire(e: Engine, c: Caller, id: str, why: str, by: str, superseded_by: str = "") -> tuple[int, str]:
    """Retire a story: story_status retired, status deprecated, `why` as an amendment. `by` is `owner` or `human:<id>` (then `why` is their words, verbatim) or `agent` (only with `superseded_by`, the replacement story, a new record with the same words; it gets `supersedes`). A retirement is final: it is never undone. Where the owner's words are kept apart (`[guards] words` set, stories `replaced`): by owner, `why` must open with the id of a record holding their words and a colon (`SAID-n: ...`), which is added to the story's `words`, and an id after the colon is not taken (the reply names each leading id it ignored); by agent, the successor is not invented and its `words` include the story's; the reason goes under ## Log."""
    return 0, e.retire(id, why, by=by, superseded_by=superseded_by, **c.kw)


@op(write=True)
def record_confirm(e: Engine, c: Caller, id: str, words: str, by: str = "owner", status: str = "live") -> tuple[int, str]:
    """Confirm a story an agent reconstructed: story_status unconfirmed to `status` (`live`, or `unspecified` while no criterion comes from it), the confirmer's `words` verbatim as an amendment. `by` is `owner` or `human:<id>`; an agent never confirms. Refused where the owner's words are kept apart: record them with `record new <words kind>` and cite the id in the story's `words`. Not redone once logged. A successor is confirmed in new words, never those that confirmed a story it replaces."""
    return 0, e.confirm(id, words, by=by, status=status, **c.kw)


@op(write=True)
def record_migrate(e: Engine, c: Caller, key: str, apply: bool = False) -> tuple[int, str]:
    """Rewrite a key whose OKF shape changed: only `superseded_by` (a list of ids to the replacement's file name; OKF v0.3). A dry run by default, which writes nothing; `apply` writes every record in one write, one `migrate` op line each; bodies and `body_sha` are untouched. A second run finds nothing."""
    return 0, e.migrate(key, apply=apply, **c.kw)


# -- decisions (FRAMEWORK §6.5) -----------------------------------------------------------


@op(write=True)
def decision_supersede(e: Engine, c: Caller, old: str, new: str) -> tuple[int, str]:
    """`new` replaces `old`: writes supersedes/superseded_by both ways and marks `old` SUPERSEDED. Either may be an alias (an earlier id). Refused when `old` is the owner's own decision and `new` is neither the owner's nor a ruling on their delegation."""
    return 0, e.supersede(old, new, **c.kw)


@op(write=True)
def decision_set(e: Engine, c: Caller, id: str, fields: dict[str, str] | None = None, unset: list[str] | None = None) -> tuple[int, str]:
    """Set or unset a decision's own frontmatter: decision_status (not SUPERSEDED: decision_supersede), reopen_if (REJECTED only), tags, title, description. REJECTED or DEFERRED on the owner's own decision needs their words recorded this session (record_amend with speaker). Links, provenance (actor, decided, session, attribution, imported_from, generated, ruled_by, verified), accepted_by, covered_by and answers are refused."""
    return 0, e.decision_set(id, fields or {}, unset=tuple(unset or ()), **c.kw)


@op(write=True)
def decision_unaccept(e: Engine, c: Caller, ids: list[str] | None = None) -> tuple[int, str]:
    """Take an agent's acceptance back: each ACCEPTED decision goes back to PROVISIONAL and loses `accepted_by` and `covered_by`, in one write and ONE `unaccept` op line; `ids`: ids, aliases or ranges (`DEC-86..90`). Also repairs a PROVISIONAL decision that still carries either key (what `decision set` back to PROVISIONAL leaves, which lint G-W4 fails). Refused: no id, an id that names no decision, the owner's own decision, a BUILT or SUPERSEDED one, a PROVISIONAL one with neither key. Not checked: why the acceptance is withdrawn."""
    return 0, e.decision_unaccept(list(ids or []), **c.kw)


@op(write=True)
def decision_accept(e: Engine, c: Caller, ids: list[str] | None = None, owners: bool = False, covered_by: str = "", gap: bool = False, built: bool = False) -> tuple[int, str]:
    """Mark PROVISIONAL decisions reviewed: each becomes ACCEPTED with `accepted_by` the caller's actor, in one write and ONE op line. `ids`: ids, aliases or ranges (`DEC-86..90`); `owners`: also every owner's own decision still PROVISIONAL (recorded before owner decisions were born ACCEPTED), except one whose amendments hold hand-written text (not `corrected:`, `waived:`, an imported heading note, an `owner's words (by owner):` entry or a `see` pointer, each exempt only with the op line that wrote it, as G-D10 matches them): it stays PROVISIONAL and the reply names it (id, count, actors); accept it by id once read. A caller that is not the owner accepting an agent's call gives `covered_by` (the owner record it rests on: a live story, a charter goal, or an owner's decision that stands) or `gap` (no record covers it and it is cheap to undo), written as `covered_by`. Refused: an id that names no decision, a decision that is not PROVISIONAL (SUPERSEDED, BUILT, ACCEPTED: each named), both covered_by and gap, neither where one is needed, a covered_by that is not an owner record, and an agent's call whose refs name an open question. `built` marks the calls BUILT instead (the only path to BUILT for an agent's call, DEC-388): ids only, an agent's call only, from PROVISIONAL or ACCEPTED, each listing at least one task and every task closed by a close that is not housekeeping's; `accepted_by` stays the reviewer (the caller from PROVISIONAL), and a non-owner caller needs covered_by or gap for a call whose basis was never checked (PROVISIONAL, or ACCEPTED with no accepted_by). Not checked: that the work was verified, or that the task was not closed as dropped."""
    return 0, e.decision_accept(list(ids or []), owners=owners, covered_by=covered_by, gap=gap, built=built, **c.kw)


@op(write=True)
def decision_link(e: Engine, c: Caller, id: str, target: str, rel: str = "") -> tuple[int, str]:
    """Link a decision to a task, story, criterion or `file::symbol`; `rel` is tasks, creates, amends, retires, relaxes, code or refs (inferred for tasks and code). `tasks` takes a board item (a task or question) only. An alias (an earlier id) is linked as the record it names."""
    return 0, e.link(id, target, rel, **c.kw)


@op(write=True)
def decision_unlink(e: Engine, c: Caller, id: str, target: str) -> tuple[int, str]:
    """Remove one entry from a decision's `tasks`, linked by mistake (the target need not name a record), or a REJECTED decision's `code` link whose code is gone. Refused: a `code` link of any other decision or to code that still exists, a link in another field, and the last task of an agent's BUILT call."""
    return 0, e.unlink(id, target, **c.kw)


@op(write=True)
def decision_relink(e: Engine, c: Caller, id: str, old: str, new: str) -> tuple[int, str]:
    """Replace a current decision's `code:` link `old` with `new` (a `file::symbol` that exists) when the code moves. Only `code:` links move; a superseded decision's links are history."""
    return 0, e.relink(id, old, new, **c.kw)


@op(write=False, rest="narrow it with `status`, `tag`, `links_to` or `text`")
def decision_find(e: Engine, c: Caller, text: str = "", tag: str = "", status: str = "", links_to: str = "") -> tuple[int, str]:
    """Decisions matching every filter given, one line each: `text` searches titles and bodies."""
    return 0, "\n".join(e.find(text, tag, status, links_to)) or "no matching decisions"


@op(write=False, rest="ask for one `section`")
def decision_show(e: Engine, c: Caller, id: str, section: str | None = None) -> tuple[int, str]:
    """One decision: its status, links and text, or one `section` (e.g. Amendments). `id` may be an alias (an earlier id, e.g. D-27); the reply says which record it named."""
    return 0, e.decision_show(id, section).rstrip("\n")


@op(write=False, rest="`context-engine decision find --links-to <target>` in a shell")
def why(e: Engine, c: Caller, target: str) -> tuple[int, str]:
    """The decisions that link a task, story, criterion, decision or `file::symbol`, each with the field that links it. An alias (an earlier id) is looked up as the record it names. Where the owner's words are kept apart (`[guards] words` set), also the stories whose `words` hold the id and the tasks whose `source:` names it."""
    return 0, "\n".join(e.why(target)) or (f"no record links {target}" if e.store.config.guards.words else f"no decision links {target}")


@op(write=False, rest="`context-engine decision index` in a shell, or narrow it with `decision_find`")
def decision_index(e: Engine, c: Caller) -> tuple[int, str]:
    """Every decision, grouped by status then first tag, one line each (id, link, title, actor, date, superseded by): printed from frontmatter on demand, never stored (CE-185)."""
    return 0, e.decision_index().rstrip("\n")


@op(write=True)
def decision_import(e: Engine, c: Caller, path: str, dry_run: bool = False) -> tuple[int, str]:
    """Import a single-file decision log (`### D-n -- title *(actor, date)*`): every text and number kept, stamped; an id in another prefix is renamed to the kind's and keeps its old id in `aliases`; all or nothing. `dry_run` also prints the id map to save as an evidence doc."""
    return 0, e.import_log(path, dry_run=dry_run, **c.kw)


# -- criteria rows (FRAMEWORK §3.3, §6.2 step 3, CE-42) ---------------------------------------


@op(write=True)
def criterion_new(e: Engine, c: Caller, text: str, source: str, status: str = "planned", under: str = "", id: str = "") -> tuple[int, str]:
    """Draft a criterion (intake step 3): append one row to the criteria table under the heading `under` (required when the file has several), with `text`, `source` (the story or decision ids it comes from) and `status` (default planned); every other byte of the file unchanged. `id` is a criterion id never used (a block handed out by hand when sessions in separate worktrees draft at once); none takes the next. `tested` or `manual` only for a criterion a test or driver already claims (G-T2), and `manual` only once an open board item names it (G-T8). Not a milestone: the next commit carries it."""
    return 0, e.criterion_new(text, source, status=status, under=under, rid=id, **c.kw)


@op(write=True)
def criterion_set(e: Engine, c: Caller, id: str, status: str = "", text: str = "", source: str = "", claimed_by: str = "") -> tuple[int, str]:
    """Rewrite cells of one criterion row in place: `status` (`tested` or `manual` only once a test or driver claims it, G-T2; `manual` only once an open board item names it, G-T8), `text`, `source`; only those cells change. `claimed_by` names which claiming file the `claimed by` cell holds, with or without a status change. A rewrite or retirement a criteria census finds (§6.2 step 6) is made here."""
    return 0, e.criterion_set(id, status=status, text=text, source=source, claimed_by=claimed_by, **c.kw)


# -- the session's own commits (FRAMEWORK §5.5 rule 4) --------------------------------------


@op(write=True)
def commit(e: Engine, c: Caller, message: str, paths: list[str] | None = None, sweep: bool = False, co_author: str = "", model: str = "") -> tuple[int, str]:
    """Commit `paths` by path (`git commit -o`) with the op log lines HEAD lacks that name a path it carries (any session's or lane's, and the paths those lines name in turn) and the files they name, so a record never goes without its op line; the session's other lines stay uncommitted, and the reply says how many (a commit with no paths or the close takes them), but its owner words and decisions that wait go in; adds the `Session:` and `Co-Authored-By:` trailers, in one last paragraph. The co-author is `co_author` (`<name> <email>`, or `none`), else the one `model` (a Claude model id) names, else `CE_CO_AUTHOR`, else the actor's model (`claude-code/claude-opus-5-5`: `Claude Opus 5.5 <noreply@anthropic.com>`); an actor with no `/` (`human:<id>`, `process:<id>`) gets none, and a line the message already has for that address stands. With no paths it takes this session's lines of this caller's lane (CE_AGENT, `--agent` or MCP `agent`: a subagent's task id; none: the coordinator's, and every line with no lane) and the files they name, and another session's or another lane's lines stay uncommitted unless they name a file it carries (the session's close and pause take every lane). `sweep` takes every line (for a session known dead). It runs no gate: run the gate first."""
    return 0, e.commit(paths or [], message, sweep=sweep, co_author=co_author, model=model, **c.kw)


# -- the scoped gate (FRAMEWORK §8.5 G-V1, CE-78) ---------------------------------------------


@op(write=False, mcp=False)
def gate_run(e: Engine, c: Caller, readers: bool = False, parts: list[str] | None = None, stale: bool = False, push: bool = False, fresh: bool = False,
             detach: bool = False, run_id: str | None = None, tests: list[str] | None = None) -> tuple[int, str]:
    """Run the repo's gate command ([gate] `command`) and record its result in the run ledger against the id of every gate scope, taken before and after the run (an id whose files moved while it ran is left out of the row; the run counts for nothing only when every id moved). `readers` runs only the scopes' readers, the tests that read files outside a scope. With [gate.parts] it runs every part in declared order, going on past a failure, one row per part as it ends: `parts` names the ones to run, `stale` runs only the parts not fresh on their scope or not covering `require` (none: nothing runs). Exits as the gate did (with parts, 0 only when every part run passed). Refused while another gate run holds this working tree's gate lock (G-V3). `push` is the whole push check: the local gate where no green run covers it (`fresh`: always), then every [gate.push.<name>] check on HEAD's commit (a check of the commit, not the working tree, e.g. CI's job on Linux), under one lock; with [gate.ci] it never runs the local gate (CI's run is the whole gate: `gate_status code+push` reads it), only the [gate.push] checks, and is refused when none is declared; refused while the `require` scope has uncommitted changes. `detach` starts the run as a child that outlives the caller and returns at once with `run <id>`: `gate_status` shows it, `gate_wait` waits for it (`run_id` is the child's own, set by the parent). `tests` (pytest node ids or paths) is a targeted run (CE-306, DEC-428): the command with the readers and those tests, one row that `commit` takes for a code path while the code is unchanged and the ids name every changed test file it carries, and that never makes a scope, `gate_status --require` or the push green. CLI only: a gate run is out of the MCP's scope."""
    return G.run(e.root, e.store.config.gate, readers=readers, parts=parts, stale=stale, push=push, fresh=fresh, detach=detach, run_id=run_id, session=c.session, actor=c.actor, tests=tests)


@op(write=False, mcp=False)
def gate_wait(e: Engine, c: Caller, id: str, timeout: float | None = None) -> tuple[int, str]:
    """Wait for detached gate run `id` (`gate run --detach`) to end, and exit as it did, printing its reply; nonzero when it was refused, is abandoned (its process is gone and it recorded no result), is unknown, or `timeout` seconds pass. Costs no tokens while it waits: run it under the harness's background run, which re-invokes the caller once when it exits. CLI only."""
    return G.wait(e.root, e.store.config.gate, id, timeout)


@op(write=False, rest="`context-engine gate status` in a shell")
def gate_status(e: Engine, c: Caller, require: str = "", rev: str = "") -> tuple[int, str]:
    """Each gate scope's id in the work tree and whether a green run covers it (with [gate.parts]: every part passed on it), and each part fresh or stale; `require` names a scope that must be covered (`code`: what `commit` checks), or a scope with its readers (`code+readers`: after a hand edit to a file the scope leaves out), or with parts a scope and every part fresh (`code+parts`: the close's last check, and the push's), or with [gate.push] `code+push`: the push's whole check (the readers or parts too, every push check passed on HEAD's commit, nothing uncommitted in the scope), or the exit code is 1. With [gate.ci] (the CI workflow that is the whole gate), `code+push` reads CI instead of the local gate: green only when the newest completed run of that workflow on exactly the commit succeeded (no run, a running, failed, cancelled or other-commit run, or an unreachable CI, is never green), every [gate.push] check passed, and the scope has nothing uncommitted; `rev` checks that commit instead of HEAD (the tree is then not looked at). Only `+push` makes a network call. Lists the detached runs (`gate run --detach`) still running or abandoned."""
    return G.status(e.root, e.store.config.gate, require=require, rev=rev)


# -- docs: freeze and archive (FRAMEWORK §6.7, §7.2, §7.3, CE-27) ----------------------------


@op(write=True)
def doc_freeze(e: Engine, c: Caller, path: str, note: str = "") -> tuple[int, str]:
    """Freeze a doc (FRAMEWORK §6.7: an ACTIVE-PLAN doc freezes when its item closes): write `FROZEN <date> (session <key>): <note>` above its liveness line, so G-D4 reads it as FROZEN; nothing else changes. A doc that declares no liveness takes the line after its title, else first after its frontmatter, else as its first line (refused, writing nothing, if that falls outside G-D4's window). Do it before `task_close` of the last open item the plan names, which refuses until then. `note` says why (default: the items it names closed)."""
    return 0, e.doc_freeze(path, note, **c.kw)


@op(write=True)
def doc_archive(e: Engine, c: Caller, path: str, to: str = "", why: str = "", lines: str = "") -> tuple[int, str]:
    """Archive a tracked, committed file (FRAMEWORK §7.3): move it unrepaired into the archive directory `to` (default `[working] archive`) and add a row (old path, new link, date, `why`) to that directory's redirect table, README.md. A `.md` doc opens with `ARCHIVED <date>` (first after any frontmatter, whose `liveness:` key becomes FROZEN); other material moves byte for byte. With `lines` (`A-B`), prune instead: cut those lines of the doc and append them unchanged to `<dir>/<stem>-pruned.md` under `## Pruned from <doc> on <date>`. Not a milestone: the next commit carries the writes (a whole move shows as a rename). Nothing outside the archive is rewritten: the reply names any context.toml entry still on the old path and each pointer G-D3 newly reports."""
    return 0, e.doc_archive(path, to, why, lines, **c.kw)


# -- the residual-risk register (FRAMEWORK §7.4) ------------------------------------------


@op(write=False, rest="read the register file itself")
def register_show(e: Engine, c: Caller, engine: bool = False) -> tuple[int, str]:
    """The residual-risk register's entries; `engine` reads the one shipped with the engine (the risks it hands over to every repo that adopts it)."""
    return 0, e.register_show(engine=engine)


@op(write=True)
def register_retire(e: Engine, c: Caller, id: str, why: str = "", into: str = "") -> tuple[int, str]:
    """Retire a residual-risk register entry in place: its heading gains `(retired <session>: <why>)` and the entry a last `retired:` line; it stays in the file so its id is never reused. `into` merges it into another live entry, which gains (or extends) one `merged:` line, and the reason reads `merged into <into>[, <why>]`. `why` is one line without brackets, empty only with `into`. Final: an entry already retired is refused, and nothing undoes it. Not a milestone: the next commit carries it."""
    return 0, e.register_retire(id, why, into, **c.kw)


# -- the published site (FRAMEWORK §6.5, §9.3, CE-185) ----------------------------------------


@op(write=False, rest="`context-engine site build <dir>` in a shell")
def site_build(e: Engine, c: Caller, outdir: str) -> tuple[int, str]:
    """Build a static HTML site from the records into `outdir` (a new or empty directory, outside the repo or git-ignored in it): the decisions grouped as the index was, each decision, story and board item on its own page, the board by tier, the coverage table and the residual-risk register, record ids as links. Stores nothing in the repo; CI publishes it (.github/workflows/pages.yml)."""
    from . import site

    return 0, site.build(e, outdir)


# -- the banner (FRAMEWORK §5.5) ----------------------------------------------------------


@op(write=False, rest="the orientation note's § Banner")
def banner_show(e: Engine, c: Caller) -> tuple[int, str]:
    """The banner and its hash; pass the hash to banner_set."""
    b = e.banner()
    if b is None:
        why = "no banner yet" if (e.root / e.w.handoff).exists() else f"no note at {e.w.handoff} yet"
        return 0, f"banner none hash {L.NO_BANNER}\n\n{why}: the first `banner set --seen {L.NO_BANNER}` writes it"
    return 0, f"banner {b.key} hash {b.sha}\n\n{b.text}"


@op(write=True)
def banner_set(e: Engine, c: Caller, text: str, seen: str) -> tuple[int, str]:
    """Replace the banner; `seen` is the hash banner_show printed, so another session's banner is never overwritten."""
    return 0, e.banner_set(text, seen, **c.kw)
