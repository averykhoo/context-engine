"""The engine commits its writes by path, at milestones (FRAMEWORK §5.5 rule 4, DEC-36).

``[engine] commit`` says when (``store.Store._commit``): at a milestone (task close, a baton or
pause, session close or pause, the banner), after every write, or
never but a pause. A write that is not a milestone stays uncommitted and goes into the next
commit, which carries it whole; one of owner words is marked ``waits``, and any commit of its session,
the turn's end, a 30-minute cap or `session start` takes it (``store.Store.flush_waiting``, CE-363). The session's own commits go through ``commit`` too
(``context-engine commit <paths> -m ...``), so they never split a record from its op line.

A commit carries **op log lines that HEAD lacks, every file those lines name, and the op log
itself**: with paths given (CE-335), the lines, any session's or lane's, that name a path it carries
(to a fixed point over the paths they name, and over the new records those files cite, ``_needs``) and the session's own that wait, so its other lines wait for a commit with no
paths or the close; at a milestone but the session's close or pause (CE-343), its own call's lines, the session's
that wait, and any line on the same files; with no path, the session's own lines of its lane, and what they cite (CE-377). So the op log at HEAD never runs ahead of, or behind, the records
it names, and a clean checkout of any commit passes G-W7 on its own. With no paths, another session's
uncommitted lines (it is still working, its commit failed, it died, or it ran by hand or on an
older engine) stay out by default (CE-125, superseding CE-45's sweep for the default): with two live sessions on one tree, a sweep commits one session's half-done work
under the other's name. Two kinds go in anyway: another session's line naming a file this
commit carries (the file holds that write, so its line goes with it, or G-W7 fails at HEAD),
and a line that does not parse unless its text names another session (``session_of``; then it
stays out with that session's lines, CE-128). The reply names the lines left behind,
whose and how many; ``sweep`` takes every line, for a session known dead. When lines are left
behind, the op log at HEAD is HEAD's own lines plus the taken ones, in working order, built in
a temporary index; the working file is never rewritten, and once nothing is left behind a commit
carries it whole again, so the two converge. Before the first commit every line goes in (there
is no HEAD to build on); a HEAD that lacks the op log is built on, as an empty one (CE-133). The message and the reply say whose lines went in.

Within a session, lines are split by **lane** too (CE-126, DEC-84). A subagent working one task
under the coordinator's key writes its lines with ``lane``, its task id (``CE_AGENT``, the CLI's
``--agent``, the MCP ``agent``), and its commits take only its own lane's lines; a line with no
lane, every line written before CE-126 included, is the coordinator's, and the coordinator's
commits take only those. The session's close, pause and pause record take every lane of the
session (``EVERY_LANE``), never another session's lines. The rules above hold lane for lane: a
line naming a carried path goes in, an unparseable line's lane is read from its text
(``lane_of``), and ``sweep`` takes every line. A reply names a lane's lines ``<key> lane <lane>``.

It runs while the engine lock is held, so no engine operation is half-written in the tree when
it reads. With no line left behind it runs ``git commit --only`` on those paths (with lines left, a
temporary index, below), after a ``git add`` only for paths git
has never seen (undone if the commit fails). What another session staged on other paths stays
staged; nothing is unstaged, reset or stashed; hooks run.

No commit, a close or a pause included, carries the deletion of a file nobody named: a
record, or a file an op line names, that is gone from the tree by no operation of the engine stays at HEAD,
and its lines wait with all that needs it; the reply names it and the way back (``_choose``, CE-363).

It never undoes the write it follows. When it cannot commit, the operation's reply says why, and
the session commits those paths by hand (docs/runbooks/manual-mode/common.md):
- it says nothing when the root is not inside a git work tree (no ``.git`` in it or above it), or
  the policy makes no commit now (the session's own commit says so instead: it was asked for);
- otherwise the reply reads "not committed: ...". That covers: a ``.git`` directory present but
  no git executable; git refusing the repo; a merge, rebase, cherry-pick, revert or bisect in
  progress; a detached HEAD; ``GIT_DIR``-style variables set (inside a git hook);
  ``context.toml`` not tracked by the enclosing repo; the op log gitignored, or missing lines HEAD has; a named record whose
  frontmatter does not parse (a hand edit in progress); a file whose bytes or mode git would change unasked
  (``_unasked``, CE-355); another commit landing during a commit by the temporary index (CE-364); and git refusing the commit (a hook,
  the identity, ``index.lock`` held past its retries, a timeout before the commit landed).

A timeout after the commit landed (a slow ``post-commit`` hook: HEAD moved to this commit before
git was stopped) is a commit, not a failure (CE-127): the reply says ``committed <sha>`` with a
WARNING, the real index's entries for the committed paths are reset to HEAD's (the partial
commit's own reset never ran, and a ``git add`` of a new file is not taken back), and a failed
reset names the command to run by hand.

Output, the message and the paths go through temporary files, never pipes. On Windows a hook's
child process can hold a pipe open after git is killed, so a timeout would not bound the time
the engine lock is held.

Deliberately not handled: a path named by a line that another session is still editing by hand,
when the half-edit still parses. It is committed as it stands, and nothing is lost from the
tree; the reply names the other session whose lines were carried. Under the milestone policy a
record stays uncommitted until the next milestone, whoever makes it, so that window is wide; a
half-edit that breaks the frontmatter stops the commit instead (INV-42).

The orientation note (``[working] handoff``) is the exception (CE-175, DEC-292..295): it is the one
file the engine writes that sessions also edit by hand, and its banner is written inside a milestone
the session does not choose (``session close --banner``). So when a commit carries the note only
because op lines name it, and every one of those lines is ``banner.set``, it carries HEAD's note
with the working banner grafted in (``banner_only``), built in the temporary index; hand edits
outside the banner stay uncommitted, and the reply says so. A path given to the session's own
commit goes whole; so does the note when HEAD lacks it, when it has no banner, or when the graft
equals the working file. Records still go whole (INV-42 is unchanged).

Every commit the engine makes ends in one trailer paragraph: a task close's ``Closes:``, then
``Session:``, then a ``Co-Authored-By:`` line naming the agent that made the writes (CE-197,
DEC-170), so no agent commit goes without it. ``co_author`` resolves that line, first hit wins: an
explicit ``--co-author "<name> <email>"`` (or ``none``) or ``--model <id>`` on the session's own
commit; ``CE_CO_AUTHOR`` in the environment (same forms); then the actor's model, read from
``<harness>/<model>`` (``claude-code/claude-opus-5-5`` is ``Claude Opus 5.5
<noreply@anthropic.com>``; a Claude harness with a model the engine cannot read is plain
``Claude``). An actor with no ``/`` (``human:<id>``, ``process:<id>``) gets none: a person's commit
never claims an agent co-wrote it. A ``Co-Authored-By:`` line with the same address already in the
message's last paragraph wins, so a line written by hand is never doubled.
"""

from __future__ import annotations

import dataclasses
import functools
import hashlib
import json
import os
import re
import shlex
import subprocess
import tempfile
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import actors, okf
from .errors import Refusal
from .subject import subject

TITLE_MAX = 72
OPS_MAX = 400  # characters of the `Ops:` line naming the op log lines a commit carries, when its title does not
CLOSED = ("session.close ", "session.pause ")  # what `Ops:` always names, first (`message`)
TRAILER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*: \S")  # `Token: value`, as git reads a trailer
CO_AUTHOR_ENV = "CE_CO_AUTHOR"  # `<name> <email>`, or `none`: the Co-Authored-By line, over the actor's (CE-197)
ANTHROPIC = "noreply@anthropic.com"
CO_AUTHOR_RE = re.compile(r"^[^<>\n:]*[^<>\s:][^<>\n:]* <[^<>\s@]+@[^<>\s@]+>$")  # `Name <a@b>`
CO_AUTHOR_OFF = ("none", "off")
# A trailer key that makes a last paragraph the closing trailer one the engine adds to. A last
# paragraph of other `Token: value` lines (`Sabotage:`, sabotage.md step 5) is body: the engine
# opens a paragraph after it rather than turn it into trailers (CE-197).
CLOSING_KEYS = ("session", "closes")  # and every `<who>-by` key: Co-Authored-By, Signed-off-by, Reviewed-by
CLAUDE_ALIASES = ("opus", "sonnet", "haiku", "fable")  # a model alias Claude Code accepts for a model id
NOTHING = ("nothing to commit", "no changes added to commit", "nothing added to commit")  # git's own words
# Seconds. Provenance: JUDGEMENT, a hook may run a check. Wrong if a normal hook takes longer. It is
# longer than the engine lock's own 30 s default, so a hook slower than that makes another
# session's write refuse (before it writes anything) while this one waits.
GIT_TIMEOUT = 120
LOCK_RETRIES = 10  # git's own index.lock or HEAD ref lock, held for a moment by a session's own git command
BUSY = ("index.lock", "cannot lock ref")
STATUS_CHUNK = 200  # paths per `git status` call: it has no --pathspec-from-file, and Windows caps a command line
# Commits of HEAD that `undone` looks back over (CE-371). Provenance: JUDGEMENT. Wrong if more than this land
# between the undoing commit and the next orient.
UNDONE_SCAN = 200
CONFIG = "context.toml"
# Set by git for a hook, or by hand: a commit would use that repo or index, not this tree's.
GIT_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY")
IN_PROGRESS = (
    ("MERGE_HEAD", "a merge"),
    ("rebase-merge", "a rebase"),
    ("rebase-apply", "a rebase or `git am`"),
    ("CHERRY_PICK_HEAD", "a cherry-pick"),
    ("REVERT_HEAD", "a revert"),
    ("BISECT_LOG", "a bisect"),
)
SHA_RE = re.compile(r"^\[.*?\b([0-9a-f]{4,64})\](?: |$)", re.MULTILINE)  # `[main (root-commit) abc1234] title`, as short as `core.abbrev` allows; a branch name may hold `]`, never a space
BEGAN = "{what} began while this commit was being made, so nothing was committed: when it is done, run it again"
MOVED = "another commit landed while this one was being made, and this one would have undone it, so nothing was committed"
EVERY_LANE = "*"  # select's lane for a commit that takes every lane of its session (a close, a pause); `store.LANE_RE` never matches it
LANE_LABEL = " lane "  # in a label (`label`): `<key> lane <lane>`


@dataclass
class Outcome:
    """What the commit after a write did. ``sha`` is set when it committed and ``note`` when it
    could not (the note names the by-hand step); both are empty when there was nothing to do or
    no git repo. ``left_out`` lists named paths that git ignores, and ``carried`` lists the other
    sessions whose lines went in."""

    sha: str = ""
    note: str = ""
    paths: tuple[str, ...] = field(default_factory=tuple)
    left_out: tuple[str, ...] = field(default_factory=tuple)
    carried: tuple[str, ...] = field(default_factory=tuple)
    left: tuple[tuple[str, int], ...] = field(default_factory=tuple)  # (session or `<key> lane <lane>`, op lines) left uncommitted (CE-125, CE-126)
    waits: bool = False  # nothing was committed yet: the write waits for the next commit or the turn's end (CE-363); ``note`` says what stops one now
    own: str | None = None  # the committer's label, when the commit was narrowed: the lines of it left are named apart (CE-343)
    warn: str = ""  # committed, but something after it failed and needs a hand step
    banner_only: tuple[str, ...] = field(default_factory=tuple)  # the orientation note, committed as HEAD's plus the banner (CE-175)
    gone: str = ""  # what was left out because a file op lines name is gone from the tree, and the remedy (``gone_note``)
    held: tuple[str, ...] = field(default_factory=tuple)  # the paths left out for it

    def line(self) -> str:
        """The suffix for the operation's one-line reply."""
        if self.sha:
            extra = []
            if self.carried:
                extra.append(f"including op lines that {', '.join(self.carried)} left uncommitted")
            if self.left_out:
                extra.append(f"left out as gitignored: {', '.join(self.left_out)}")
            if self.left:
                extra.append(left_behind(self.left, self.own))
            extra += [banner_kept(p) for p in self.banner_only]
            if self.gone:
                extra.append(f"WARNING: {self.gone}")
            if self.warn:
                extra.append(f"WARNING: {self.warn}")
            return f"; committed {self.sha}" + (f" ({'; '.join(extra)})" if extra else "")
        if self.note and self.waits:
            return f"; not committed: {self.note}; it waits in the working tree for the first commit, turn's end or `session start` after that"
        if self.note:
            return f"; not committed: {self.note}"
        return WAITS if self.waits else ""


# What the reply of a write that waits says: that it waits, and everything that ends the wait (CE-363)
WAITS = ("; uncommitted: your next commit takes it, or the plugin's hook when a turn ends in this checkout (without the plugin, end the turn with "
         "`context-engine commit -m \"<what>\"`)")


def waits(line: str, o: dict) -> bool:
    """An op line written to wait for a commit (``store.Store.waiting``, CE-363)."""
    return o.get("waits") is True


def left_behind(left: tuple[tuple[str, int], ...], own: str | None = None) -> str:
    """What a reply says of the lines a commit left out: whose (a session, or ``<key> lane
    <lane>``, ``label``), how many, and how to take them. ``own`` is the committer's own label
    (CE-335): its lines are named apart, as lines of this session on files the commit does not carry, taken
    by a commit with no paths or the close; none of the rest names it."""
    mine = sum(n for k, n in left if k == own) if own is not None else 0
    if mine:
        rest = tuple((k, n) for k, n in left if k != own)
        head = (f"left uncommitted: {mine} op line{'s' if mine != 1 else ''} of this session on other files; "
                f"`context-engine commit -m` with no paths or the close takes them")
        return f"{head}; {left_behind(rest)}" if rest else head
    each = ", ".join(f"{n} op line{'s' if n != 1 else ''} of {k}" for k, n in left)
    if not _any_lane(left):
        return (f"left uncommitted: {each}, with the files they name; that session commits them, "
                f"or once it is known dead, `context-engine commit --sweep` takes them")
    return (f"left uncommitted: {each}, with the files they name; the agent working each lane commits its own, "
            f"its session's close takes every lane, and once a session is known dead, `context-engine commit --sweep` takes them")


def banner_kept(path: str) -> str:
    """What a reply says of an orientation note committed with its banner only (CE-175)."""
    return f"{path}: its banner only, so the hand edits beside it stay uncommitted, for whoever made them to commit {path} by path"


def banner_only(head: str, working: str) -> str | None:
    """HEAD's orientation note with the working note's banner in it, in HEAD's newline style, or
    None when the working note has no banner (CE-175). Pure."""
    from . import ledger as L  # here, not at the top: ledger imports store, which imports this module

    b = L.find_banner(working)
    if b is None:
        return None
    return L.replace_banner(head, b.key, b.text)


def _banner_grafts(git: "_Git", root: Path, handoff: str | None, ops: list[dict], paths: list[str],
                   given: tuple[str, ...], rev: str = "HEAD") -> dict[str, bytes]:
    """``{handoff: blob}`` when the commit is to carry the orientation note with its banner only
    (CE-175): the note is carried, not given; every op line taken that names it is ``banner.set``;
    HEAD has it and the working note has a banner; and the graft differs from the working note,
    CRLF read as LF. Else empty: the note goes whole, as before. ``rev`` is the HEAD the commit is
    built on."""
    if not handoff or handoff not in paths or handoff in given:
        return {}
    if any(o.get("op") != "banner.set" for o in ops if handoff in op_paths(o)):
        return {}
    f = root / handoff
    if not f.is_file():
        return {}
    with tempfile.TemporaryFile() as out:  # the raw blob: `_Git.run` decodes with replacement
        p = subprocess.run(["git", "show", f"{rev}:./{handoff}"], cwd=root, stdin=subprocess.DEVNULL, stdout=out,
                           stderr=subprocess.DEVNULL, timeout=GIT_TIMEOUT, env=git.env)
        out.seek(0)
        raw = out.read()
    if p.returncode != 0:
        return {}  # HEAD lacks the note: the first commit of it goes whole
    try:
        head, working = raw.decode("utf-8"), f.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return {}
    graft = banner_only(head, working)
    if graft is None or graft.replace("\r\n", "\n") == working.replace("\r\n", "\n"):
        return {}
    return {handoff: graft.encode("utf-8")}


def label(session: object, lane: str | None) -> str:
    """Whose lines a reply names: the session key, or ``<key> lane <lane>`` for a subagent's (CE-126)."""
    return str(session) if not lane else f"{session}{LANE_LABEL}{lane}"


def _any_lane(left: tuple[tuple[str, int], ...]) -> bool:
    return any(LANE_LABEL in str(k) for k, _ in left)


def op_paths(o: dict) -> list[str]:
    """Every file an op line names: its ``path``, then each of its ``paths`` (a line that stands
    for several records, CE-187: `decision accept`), in order, once each."""
    out = [str(o["path"])] if o.get("path") else []
    more = o.get("paths")
    if isinstance(more, list):
        out += [str(p) for p in more if p]
    return list(dict.fromkeys(out))


def select(lines: list[str], session: str, given: tuple[str, ...] = (), sweep: bool = False,
           lane: str | None = None, only: Callable[[str, dict], bool] | None = None, waiting: bool = True,
           needs: Callable[[str], set[str]] | None = None, held: frozenset[str] | set[str] = frozenset()) -> tuple[list[str], list[str]]:
    """Split uncommitted op lines into those a commit by ``session`` takes and those it leaves.

    With ``given`` paths (``context-engine commit <paths>``, CE-335) it takes only the lines,
    any session's or lane's, that name a path it carries: a ``given`` path, a file under a given
    directory, or a path a taken line names in turn (to a fixed point); and, unless ``waiting``
    is False, its own lines that wait for a commit (``waits``, CE-363), with their files. The
    session's other lines, and a line that does not parse, stay out for a commit with no paths
    or the close.

    With ``only`` (CE-363) it takes its own lines for which ``only(line, parsed)`` holds, and to the
    same fixed point every line naming a file one of them names; a line that does not parse stays.
    ``needs`` (``_needs``) names the files a carried one cannot do without; every form but the sweep takes
    their lines too (CE-377), and no form takes a line naming a ``held`` path (``_choose``).

    With no ``given`` path (CE-125) it takes its own lines; to the same fixed point another session's
    line naming a path a taken line names, since that file holds the write; and a line that does not parse,
    unless its text names another session (``session_of``), whose line it is then (CE-128).
    With ``sweep``, every line.

    Its own lines are those of its ``lane`` too (CE-126): a subagent's commit takes its lane's,
    the coordinator's (``lane`` None) those with no lane, every legacy line included, and
    ``EVERY_LANE`` (a close, a pause) every lane of the session. An unparseable line naming a
    session is read for its lane the same way (``lane_of``)."""
    parsed = []
    for ln in lines:
        try:
            o = json.loads(ln)
        except ValueError:
            o = None
        parsed.append(o if isinstance(o, dict) else None)

    keys = [o.get("session") if o is not None else session_of(ln) for ln, o in zip(lines, parsed)]

    def lane_ok(x: str | None) -> bool:
        return lane == EVERY_LANE or x == lane

    def own(o: dict | None, key: object = None, ln: str = "") -> bool:
        if o is not None:
            return o.get("session") == session and lane_ok(_lane(o))
        if key is None:
            return True  # names no session: it goes in (CE-128)
        return key == session and lane_ok(lane_of(ln))

    at = [op_paths(o) if o is not None else [] for o in parsed]
    out = [not held.isdisjoint(ps) for ps in at]
    if sweep:
        return [ln for ln, x in zip(lines, out) if not x], [ln for ln, x in zip(lines, out) if x]
    under = tuple(g.rstrip("/") + "/" for g in given)
    if given or only:  # a path commit (CE-335) or a narrowed one (CE-363) starts from its seeds
        seed = only or (waits if waiting else lambda ln, o: False)
        took = [o is not None and not x and own(o) and seed(ln, o) for ln, o, x in zip(lines, parsed, out)]
    else:
        took = [not x and own(o, k, ln) for ln, o, k, x in zip(lines, parsed, keys, out)]
    paths = set(given) | {p for ps, t in zip(at, took) if t for p in ps}
    grew, asked = True, set()
    while grew:  # to a fixed point over the paths the taken lines name, and the records those files cite
        grew = False
        while needs and (new := paths - asked):
            asked |= new
            paths |= {q for p in new for q in needs(p)}
        for i, ps in enumerate(at):
            if not took[i] and not out[i] and any(p in paths or p.startswith(under) for p in ps):
                took[i] = True
                paths |= set(ps)
                grew = True
    return [ln for ln, t in zip(lines, took) if t], [ln for ln, t in zip(lines, took) if not t]


SESSION_FIELD = re.compile(r'"session"\s*:\s*"([^"\\]+)"')
LANE_FIELD = re.compile(r'"lane"\s*:\s*"([^"\\]+)"')


def _lane(o: dict) -> str | None:
    """A parsed op line's lane, or None for the coordinator's: no ``lane`` key, an empty or
    blank one, or one that is not a string (G-W7 reds a malformed one, CE-126)."""
    v = o.get("lane")
    return v if isinstance(v, str) and v.strip() else None


def lane_of(line: str) -> str | None:
    """The lane an op log line names: its ``lane`` field, read from the text when the line does
    not parse as JSON (a write cut short; the engine writes ``lane`` right after ``session``, so
    a cut line keeps both), or None for the coordinator's (CE-126)."""
    try:
        o = json.loads(line)
    except ValueError:
        m = LANE_FIELD.search(line)
        return m.group(1) if m else None
    return _lane(o) if isinstance(o, dict) else None


def session_of(line: str) -> str | None:
    """The session an op log line names: its ``session`` field, read from the text when the line
    does not parse as JSON (a write cut short, a hand edit), or None when it names none (CE-128)."""
    try:
        o = json.loads(line)
    except ValueError:
        m = SESSION_FIELD.search(line)
        return m.group(1) if m else None
    return str(o.get("session")) if isinstance(o, dict) and o.get("session") is not None else None


def unparseable(lines: list[str]) -> list[str]:
    """The lines of ``lines`` that do not parse as an op log entry (a JSON object)."""
    out = []
    for ln in lines:
        try:
            ok = isinstance(json.loads(ln), dict)
        except ValueError:
            ok = False
        if not ok:
            out.append(ln)
    return out


def _whose(lines: list[str]) -> tuple[tuple[str, int], ...]:
    """(label, count) for each session, or session and lane (``label``), with a line in
    ``lines``; a line ``select`` left names one, parsed or not."""
    c: Counter = Counter(label(session_of(ln), lane_of(ln)) for ln in lines)
    return tuple(sorted(c.items()))


def _in_git_tree(root: Path) -> bool:
    """A cheap look for ``.git`` (a directory, or a worktree's file) in root or a parent, so a
    target that is not a repo costs no git process."""
    return any((p / ".git").exists() for p in (root, *root.parents))


class _Git:
    def __init__(self, root: Path):
        self.root = root
        self.env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        self.gitdir: Path | None = None  # set by ``commit``

    def run(self, *args: str, stdin: bytes = b"") -> subprocess.CompletedProcess:
        """Git with ``stdin`` (none by default) and its output in temporary files. A pipe held open by a
        hook's child would make ``subprocess.run`` wait past its timeout on Windows."""
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err, tempfile.TemporaryFile() as inp:
            inp.write(stdin)
            inp.seek(0)
            p = subprocess.run(["git", *args], cwd=self.root, stdin=inp if stdin else subprocess.DEVNULL, stdout=out, stderr=err, timeout=GIT_TIMEOUT, env=self.env)
            out.seek(0)
            err.seek(0)
            dec = lambda f: f.read().decode("utf-8", errors="replace")
            return subprocess.CompletedProcess(p.args, p.returncode, dec(out), dec(err))

    def write(self, *args: str, base: str = "") -> subprocess.CompletedProcess:
        """A command that takes git's ``index.lock`` (and for a commit, HEAD's ref lock), retried
        while another git command holds it. With ``base``, no attempt starts once HEAD is another
        commit (``args`` is then ``head-moved``)."""
        for attempt in range(LOCK_RETRIES):
            if base and _rev(self, "HEAD") != base:
                return subprocess.CompletedProcess("head-moved", 1, "", "")
            p = self.run(*args)
            if p.returncode == 0 or not any(b in p.stderr for b in BUSY):
                return p
            time.sleep(0.05 * (attempt + 1))
        return p


def _in_progress(gitdir: Path) -> str:
    """The merge, rebase, cherry-pick, revert or bisect under way in ``gitdir``, or ""."""
    return next((what for name, what in IN_PROGRESS if (gitdir / name).exists()), "")


def _unmerged(git: _Git) -> set[str]:
    """The conflicted paths of the real index, from the top of the work tree."""
    return {e.split("\t", 1)[1] for e in git.run("ls-files", "-u", "-z", "--full-name", "--", ":/").stdout.split("\0") if e}


def _first_error(p: subprocess.CompletedProcess) -> str:
    """git's own `fatal:` or `error:` line if it printed one, else the first line (a hook's)."""
    lines = [ln.strip() for ln in (p.stderr + "\n" + p.stdout).splitlines()]
    useful = [ln for ln in lines if ln and not ln.startswith("warning: in the working copy")]
    own = [ln for ln in useful if ln.startswith(("fatal:", "error:"))]
    return ((own or useful)[0] if useful else f"exit {p.returncode}")[:200]


def new_lines(working: str, head: str) -> list[str]:
    """The op log lines in ``working`` that ``head`` lacks, as a multiset difference in working
    order (a line written twice is new twice). ``splitlines`` drops CRLF and LF endings alike,
    so a CRLF checkout does not make every line new."""
    have = Counter(ln for ln in head.splitlines() if ln.strip())
    out = []
    for ln in working.splitlines():
        if not ln.strip():
            continue
        if have[ln]:
            have[ln] -= 1
        else:
            out.append(ln)
    return out


def _own(o: dict, session: str, lane: str | None) -> bool:
    """A parsed op line is the committer's own: its session, and its lane (``select``, CE-126)."""
    return o.get("session") == session and (lane == EVERY_LANE or _lane(o) == lane)


def _parts(lines: list[dict], session: str, lead: tuple[str, ...] = (), lane: str | None = None) -> list[str]:
    """``<op> <id>`` for the session's own lines of its lane (a mechanical index line only when
    it is alone), the ones this operation wrote (``lead``) first."""
    own = [o for o in lines if _own(o, session, lane)] or lines
    named = [o for o in own if o.get("op") != "index"] or own
    keys = list(dict.fromkeys(f"{o.get('op')} {o.get('id')}" for o in named))
    return list(dict.fromkeys([*(k for k in lead if k in keys), *keys]))


def _fit(head: str, parts: list[str], limit: int) -> str:
    """``head`` and as many parts as fit in ``limit``, then ``(+n more)``."""
    out = head
    for n, p in enumerate(parts):
        more = f" (+{len(parts) - n} more)"
        sep = ", " if n else ""
        if len(out) + len(sep) + len(p) + (len(more) if n < len(parts) - 1 else 0) > limit:
            return out + more
        out += sep + p
    return out


def model_name(model: str) -> str | None:
    """A Claude model id's name, as its Co-Authored-By line gives it: ``claude-opus-5-5`` is
    ``Claude Opus 5.5``, ``claude-sonnet-4-5-20250929`` ``Claude Sonnet 4.5``, ``claude-3-5-haiku``
    ``Claude 3.5 Haiku``, ``claude-opus-4`` ``Claude Opus 4``, an alias (``opus``) ``Claude Opus``.
    A date, a ``[1m]`` context suffix, a ``@<date>`` or ``-v1:0`` version and a provider prefix
    (``us.anthropic.``) are dropped; an id with any other part reads as plain ``Claude``. None
    for a model that is not Claude's. It reads either form (DEC-171, DEC-324): the API id and the
    committed name (``opus-5.5`` is ``Claude Opus 5.5``, ``3.5-haiku`` ``Claude 3.5 Haiku``)."""
    tokens = actors.model_tokens(model, keep_claude=True)
    if tokens[:1] != ["claude"] and any(t in CLAUDE_ALIASES for t in tokens):
        tokens = ["claude", *tokens]
    if tokens[:1] != ["claude"]:
        return None
    out, num = ["Claude"], []
    for t in tokens[1:]:
        if re.fullmatch(r"\d{8}|v\d+(:\d+)?|latest", t):
            continue
        if re.fullmatch(r"\d{1,2}", t):
            num.append(t)
            continue
        if not re.fullmatch(r"[a-z]+", t):
            return "Claude"
        if num:
            out.append(".".join(num))
            num = []
        out.append(t.capitalize())
    if num:
        out.append(".".join(num))
    return " ".join(out)


def _given_co_author(value: str, where: str) -> str | None:
    """``<name> <email>`` as given, or None for ``none``; anything else is refused."""
    v = value.strip()
    if v.lower() in CO_AUTHOR_OFF:
        return None
    if not CO_AUTHOR_RE.match(v):
        raise Refusal(f"{where} is {value!r}, not `<name> <email>`",
                      "give it as `Name <address>` (e.g. `Claude Opus 5.5 <noreply@anthropic.com>`), or `none` for no Co-Authored-By line")
    return v


def co_author(actor: str | None, given: str | None = None, model: str | None = None, *, strict: bool = True) -> str | None:
    """The ``Co-Authored-By:`` value an engine commit by ``actor`` carries, or None for none
    (CE-197). First hit wins: ``given`` (``<name> <email>``, or ``none``), ``model`` (a Claude
    model id, ``model_name``), ``CE_CO_AUTHOR``, then the actor's own model. An actor with no
    ``/`` (``human:<id>``, ``process:<id>``) gets none; ``<harness>/<model>`` with a Claude model gets that model's
    name, and a harness named ``claude...`` with any other model plain ``Claude``. ``strict``
    refuses a bad ``CE_CO_AUTHOR``; a milestone commit, which follows a write it cannot undo,
    passes False and reads the actor instead."""
    if given:
        return _given_co_author(given, "--co-author")
    if model:
        name = model_name(model)
        if name is None:
            raise Refusal(f"--model {model!r} is not a Claude model id", "give the line itself: `--co-author \"<name> <email>\"`")
        return f"{name} <{ANTHROPIC}>"
    env = os.environ.get(CO_AUTHOR_ENV, "").strip()
    if env:
        try:
            return _given_co_author(env, CO_AUTHOR_ENV)
        except Refusal:
            if strict:
                raise
    harness, sep, mod = (actor or "").strip().partition("/")
    if not sep:
        return None
    name = model_name(mod)
    if name:
        return f"{name} <{ANTHROPIC}>"
    return f"Claude <{ANTHROPIC}>" if harness.lower().startswith("claude") else None


def _address(value: str) -> str:
    m = re.search(r"<([^<>]*)>\s*$", value)
    return (m.group(1) if m else value).strip().lower()


def _has_co_author(para: str, value: str) -> bool:
    """``para`` has a ``Co-Authored-By:`` line (in any case) naming ``value``'s address."""
    want = _address(value)
    return any(_address(ln.split(":", 1)[1]) == want for ln in para.split("\n") if ln.lower().startswith("co-authored-by:"))


def _carried_by(lines: list[dict], session: str, lane: str | None = None) -> str:
    others = _others(lines, session, lane)
    if not others:
        return ""
    n = sum(not _own(o, session, lane) for o in lines)
    return (f"Also carries {n} op log line{'s' if n != 1 else ''} left uncommitted by "
            f"session{'s' if len(others) != 1 else ''} {', '.join(others)}, with the files they name.")


def message(lines: list[dict], session: str, title: str | None, *, lead: tuple[str, ...] = (), body: str = "", trailers: tuple[str, ...] = (),
            co_author: str | None = None, lane: str | None = None, title_of: Callable[[str], str] = lambda path: "") -> str:
    """An engine commit's message. Its title is the operation's own (a pause, a task close), else
    what its lines did in words (``subject.subject``, ``title_of`` giving a path's record title), else
    ``Records: <op> <id>, ...``, naming the session's own ops, this operation's first (with none, a flush's,
    the words that waited: never a record they only cite). An ``Ops:``
    line names them when the title does not name each: with two or more, and always, first, for a session's
    close or pause, by which its commit is found (``working.Engine._ci_green_stop``). Then the
    operation's ``body``, a paragraph naming any other session (or lane, ``lane``) whose uncommitted
    lines go in, then ``trailers``, the ``Session:`` trailer and the ``Co-Authored-By:`` one
    (``co_author``, when there is one), in one block."""
    own = [o for o in lines if _own(o, session, lane)] or lines
    lead = lead or tuple(f"{o.get('op')} {o.get('id')}" for o in own if waits("", o))
    parts = _parts(lines, session, lead, lane)
    paras = []
    if not title:
        title = subject([o for o in own if f"{o.get('op')} {o.get('id')}" in lead] or own, title_of, TITLE_MAX)
    listed = not title
    if listed:
        title = _fit("Records: ", parts, TITLE_MAX)
    if (len(parts) > 1 or parts and parts[0].startswith(CLOSED)) and not (listed and title.endswith(parts[-1])):
        paras.append(_fit("Ops: ", sorted(parts, key=lambda p: not p.startswith(CLOSED)), OPS_MAX))
    if body.strip():
        paras.append(body.strip())
    if _carried_by(lines, session, lane):
        paras.append(_carried_by(lines, session, lane))
    paras.append("\n".join([*trailers, f"Session: {session}", *([f"Co-Authored-By: {co_author}"] if co_author else [])]))
    return "\n\n".join([title, *paras]) + "\n"


def _title(path: Path) -> str:
    """A record's title, or "" when there is none to read: a subject is never worth a commit."""
    try:
        return str(okf.read_head(path).get("title") or "")
    except Exception:
        return ""


def _paragraphs(text: str) -> list[str]:
    paras, cur = [], []
    for ln in text.replace("\r\n", "\n").split("\n"):
        if ln.strip():
            cur.append(ln.rstrip())
        elif cur:
            paras.append("\n".join(cur))
            cur = []
    if cur:
        paras.append("\n".join(cur))
    return paras


def _is_trailers(para: str) -> bool:
    """A paragraph git reads as trailers: ``Token: value`` lines, a line led by whitespace
    continuing the one before."""
    lines = para.split("\n")
    return bool(TRAILER_RE.match(lines[0])) and all(TRAILER_RE.match(ln) or ln[:1].isspace() for ln in lines[1:])


def _closing(para: str) -> bool:
    """``para`` is a closing trailer paragraph: trailer-shaped, with a line whose key (in any case)
    is one of ``CLOSING_KEYS`` or ends in ``-by``."""
    keys = [ln.split(":", 1)[0].lower() for ln in para.split("\n") if not ln[:1].isspace()]
    return _is_trailers(para) and any(k in CLOSING_KEYS or k.endswith("-by") for k in keys)


def session_trailers(text: str) -> list[str]:
    """The key of every ``Session:`` trailer in a commit message: in its last paragraph, the only
    one git reads as trailers, and never its title."""
    paras = _paragraphs(text)
    if len(paras) < 2 or not _is_trailers(paras[-1]):
        return []
    return [ln.split(":", 1)[1].strip() for ln in paras[-1].split("\n") if ln.startswith("Session:")]


def session_message(text: str, lines: list[dict], session: str, co_author: str | None = None, lane: str | None = None) -> str:
    """A session's own commit message as it wrote it, plus what the engine carries: an ``Ops:``
    line naming the uncommitted op log lines it takes in, and the paragraph naming other sessions, both
    before the closing trailer paragraphs; and in the last paragraph, where ``git
    interpret-trailers`` reads them, a ``Session:`` trailer unless the message has one already,
    then ``Co-Authored-By: <co_author>`` unless that paragraph names its address already. A last
    paragraph that holds no closing trailer (``_closing``: ``Sabotage:`` lines, say) stays
    body: the engine's trailers open a paragraph of their own after it."""
    paras = _paragraphs(text)
    tail = len(paras)
    while tail > 1 and _is_trailers(paras[tail - 1]):
        tail -= 1
    ours = []
    if lines:
        ours.append(_fit("Ops: ", _parts(lines, session, lane=lane), OPS_MAX))
    if _carried_by(lines, session, lane):
        ours.append(_carried_by(lines, session, lane))
    paras[tail:tail] = ours
    ends_in_trailers = tail + len(ours) < len(paras) and _closing(paras[-1])
    add = [] if session_trailers(text) else [f"Session: {session}"]
    if co_author and not (ends_in_trailers and _has_co_author(paras[-1], co_author)):
        add.append(f"Co-Authored-By: {co_author}")
    if add:
        if ends_in_trailers:
            paras[-1] += "\n" + "\n".join(add)
        else:
            paras.append("\n".join(add))
    return "\n\n".join(paras) + "\n"


def _others(lines: list[dict], session: str, lane: str | None = None) -> tuple[str, ...]:
    """Whose lines, of the parsed ``lines`` a commit takes, are not the committer's own: another
    session's, or another lane's of its own session (``label``)."""
    return tuple(sorted({label(o.get("session"), _lane(o)) for o in lines if not _own(o, session, lane)}))


def commit(root: Path, oplog: str, session: str, *, title: str | None = None, lead: tuple[str, ...] = (), body: str = "",
           trailers: tuple[str, ...] = (), text: str | None = None, paths: tuple[str, ...] = (), sweep: bool = False,
           co_author: str | None = None, lane: str | None = None, handoff: str | None = None,
           only: Callable[[str, dict], bool] | None = None, wrote: frozenset[str] | set[str] = frozenset(), check: bool = False, finish: str = "") -> Outcome:
    """Commit ``session``'s uncommitted op lines of ``lane`` (``select``: None is the
    coordinator's, ``EVERY_LANE`` every lane; with ``sweep``, every line) with the files they
    name; with ``only``, those of them it holds for (``select``). ``wrote``: the lines of the operation this
    commit is for, which goes in with all of them or not at all (``_choose``). Call it holding the lock.

    An engine commit's message is built from ``title``, ``lead``, ``body`` and ``trailers``
    (``message``). The session's own commit passes its message as ``text`` and its own
    ``paths``, relative to ``root`` (``session_message``); then every case that commits nothing
    says why, since a commit was asked for. ``co_author`` is the resolved ``Co-Authored-By:``
    value (``co_author()``), None for none. ``handoff`` is the orientation note's path
    (``[working] handoff``): carried for ``banner.set`` lines alone, it goes with its banner only
    (``_banner_grafts``, CE-175). With ``check`` it writes nothing and returns no ``sha``: an empty
    ``note`` means the commit may run, as far as can be told before the write (CE-375). ``finish``: the remedy a refusal names in place of
    the by-hand commit, for a write that is not made again (CE-385)."""
    asked = text is not None
    remedy = (f"commit by hand: `git commit -o {oplog} <the paths its uncommitted lines name>` with a "
              f"last trailer paragraph of `Session: {session}` and, for an agent, its `Co-Authored-By:` "
              f"(docs/runbooks/manual-mode/commit.md)")
    remedy = finish or remedy
    set_env = [v for v in GIT_ENV if os.environ.get(v)]
    if set_env:
        return Outcome(note=f"{', '.join(set_env)} is set (inside a git hook?), so a commit would go to that repo or index; outside it, {remedy}")
    if not _in_git_tree(root):
        return Outcome(note=f"{root} is not inside a git work tree") if asked else Outcome()
    git = _Git(root)
    try:
        p = git.run("rev-parse", "--absolute-git-dir", "--show-prefix")
    except FileNotFoundError:
        return Outcome(note=f"git is not installed; {remedy}")
    except subprocess.TimeoutExpired:
        return Outcome(note=f"git did not answer in {GIT_TIMEOUT}s; {remedy}")
    if p.returncode != 0:
        if "not a git repository" in p.stderr:
            # a `.git` above that is not a repo of this tree: nothing to commit to
            return Outcome(note=f"{root} is not inside a git work tree") if asked else Outcome()
        return Outcome(note=f"git refuses this repo ({_first_error(p)}); {remedy}")
    gitdir, prefix = (p.stdout.splitlines() + ["", ""])[:2]
    gitdir = Path(gitdir.strip())
    if what := _in_progress(gitdir):
        return Outcome(note=f"{what} is in progress; when it is done, {remedy}")
    git.gitdir = gitdir
    if _detached(git, gitdir):
        return Outcome(note=f"HEAD is detached, so a commit would belong to no branch; on a branch, {remedy}")
    started = time.time()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:  # a killed hook may still hold a file
        try:
            how = dict(title=title, lead=tuple(lead), body=body, trailers=tuple(trailers), co_author=co_author, lane=lane, title_of=lambda p: _title(root / p))
            return _commit(git, root, oplog, session, prefix.strip(), Path(tmp), remedy, how, text, tuple(paths), sweep, handoff, only, wrote, check, bool(finish))
        except subprocess.TimeoutExpired:
            lock = gitdir / "index.lock"
            left = f"; it left {lock} behind: remove it once no git command is running" if lock.exists() and lock.stat().st_mtime >= started - 1 else ""
            return Outcome(note=f"git took over {GIT_TIMEOUT}s (a hook?){left}; {remedy}")


def _head_oplog(git: _Git, oplog: str, rev: str = "HEAD") -> str | None:
    """The op log's text at HEAD (at ``rev``, once a commit has read HEAD): empty when HEAD lacks it, None only when there is no HEAD (no
    commit yet). Only then does a commit take every line, having no HEAD to build a partial op
    log on; a HEAD whose op log is missing or empty is built on like any other (CE-133)."""
    p = git.run("show", f"{rev}:./{oplog}")
    if p.returncode == 0:
        return p.stdout
    return "" if _rev(git, rev) else None


def _pathspec(tmp: Path, name: str, paths: list[str]) -> str:
    f = tmp / name
    f.write_bytes(b"\0".join(p.encode("utf-8") for p in paths))
    return str(f)


def pending(root: Path, oplog: str, session: str | None = None, lane: str | None = None) -> set[str]:
    """The paths, from the top of the work tree as `git status` gives them, that the next
    commit carries: the op log and every path its lines HEAD lacks name (with ``session``, only
    the lines that session's commit of ``lane`` takes, ``select``). Empty when
    there is no git, or nothing is uncommitted. A pause reads it to leave those paths out of its
    own list of uncommitted paths, since its commit carries them (INV-45)."""
    log = root / oplog
    if not log.exists() or not _in_git_tree(root):
        return set()
    git = _Git(root)
    try:
        top = git.run("rev-parse", "--show-prefix")
        head = _head_oplog(git, oplog) if top.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return set()
    if top.returncode != 0:
        return set()
    prefix = top.stdout.strip()
    fresh = new_lines(log.read_bytes().decode("utf-8", errors="replace"), head or "")
    if session is not None and head is not None:
        fresh = _choose(git, root, "HEAD", oplog, session, fresh, lane=lane).taken
    if not fresh:
        return set()
    out = {prefix + oplog}
    for ln in fresh:
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if isinstance(o, dict):
            out |= {prefix + p for p in op_paths(o)}
    return out


ID_RE = re.compile(r"(?<![\w-])[A-Za-z]+-[0-9]+(?![\w-])")
LEAD_ID_RE = re.compile(r"(?<![\w-])[A-Za-z]+-[0-9]+(?!\d)")  # an id alone or opening a record's file name
PAIR_RE = re.compile(r"^supersede(?:s|d_by):.*(?:\n(?:[ \t]|- ).*)*", re.MULTILINE)  # the frontmatter keys that link two records both ways
RECORD_FILE = re.compile(r"([A-Za-z]+-\d+)(?:-|\.md$)")  # as ``store.Store._id_of`` reads a record's file name


def _needs(git: _Git, root: Path, head: str, lines: list[str], lost: set[str] | frozenset[str] = frozenset()) -> Callable[[str], set[str]]:
    """A path -> the record files among the uncommitted ``lines`` that the record there (or each record
    below it, a directory) cites and HEAD cannot answer for: a record HEAD lacks, or one cited by a
    section. Without them a clean checkout of the commit fails G-D3 (CE-363). For a criteria file an
    uncommitted `criterion.` line names: the new records its rows cite, and the records that name a
    criterion such a line left `manual` (G-T8, CE-206). Of the ``lost`` files (``_choose``), also each it
    supersedes or is superseded by: that link is on both records or on neither."""
    files: dict[str, str] = {}
    criteria: dict[str, set[str]] = {}  # the criteria file -> the ids the uncommitted lines wrote in it
    for ln in lines:
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        for rel in op_paths(o) if isinstance(o, dict) else []:
            if m := RECORD_FILE.match(rel.rpartition("/")[2]):
                files[m[1]] = rel
            elif str(o.get("op")).startswith("criterion."):
                criteria.setdefault(rel, set()).add(str(o.get("id")))
    if not files:
        return lambda rel: set()
    from .guards import cited_ids, criteria_rows  # it imports this module

    def read(path: Path) -> str:
        return path.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n") if path.is_file() else ""

    names, there = list(files.values()), set()
    for i in range(0, len(names), STATUS_CHUNK):
        there |= set(git.run("ls-tree", "-z", "--name-only", head, "--", *names[i:i + STATUS_CHUNK]).stdout.split("\0"))

    def of(rel: str) -> set[str]:
        path, out = root / rel, set()
        if rel in criteria:
            text = read(path)
            out |= {files[i] for i in ID_RE.findall(text) if i in files and files[i] not in there}
            manual = {r.id for r in criteria_rows(text)[0] if r.status == "manual"} & criteria[rel]
            return out | {f for f in names if manual.intersection(ID_RE.findall(read(root / f)))}
        for p in path.glob("**/*.md") if path.is_dir() else [path]:
            if RECORD_FILE.match(p.name) and p.is_file():
                text = read(p)
                ids, headed = cited_ids(text)
                out |= {files[i] for i in ids & files.keys() if files[i] not in there or i in headed}
                if lost:
                    out |= {files[i] for m in PAIR_RE.finditer(text) for i in LEAD_ID_RE.findall(m[0]) if files.get(i) in lost}
        return out

    return of


# the operations that take a file away, and what their op line says of it (``Engine.doc_archive``, ``_hk_gitkeep``)
REMOVES = {"doc.archive": "moved", "hk.gitkeep": "removed"}


def _gone(root: Path, lines: list[str]) -> dict[str, list[dict]]:
    """Each path the op ``lines`` name that is not in the tree, with those lines, unless
    the newest of them is the operation that took it away (``REMOVES``)."""
    did: dict[str, list[dict]] = {}
    removed: dict[str, bool] = {}
    for ln in lines:
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        for rel in op_paths(o) if isinstance(o, dict) else []:
            did.setdefault(rel, []).append(o)
            removed[rel] = REMOVES.get(str(o.get("op"))) in (o.get("fields") or ())
    return {rel: ops for rel, ops in did.items() if not removed[rel] and not (root / rel).exists()}


def _below(git: _Git, root: Path, head: str, given: tuple[str, ...], oplog: str, fresh: list[str],
           absent: dict[str, list[dict]]) -> tuple[tuple[str, ...], dict[str, list[dict]], set[str]]:
    """``given``, the lost files below a directory of it as ``_gone`` gives them, and the files that carry a lost
    record's id under another name. Lost is a record file, or a file an op line names, that no operation took
    away; a record HEAD holds that was only renamed by hand is not. With one, or any file ``absent`` from the
    tree, each directory of ``given`` becomes its changed files without the lost ones."""
    dirs = [g for g in given if not (root / g).is_file()]
    listed = lambda *args: [p for p in git.run(*args, "--", *dirs).stdout.split("\0") if p]  # noqa: E731
    diff = ("diff", "--name-only", "-z", "--no-renames", "--relative")
    removed = listed(*diff, "--diff-filter=D", head) if dirs else []
    deleted = [p for p in removed if p not in given and not (root / p).exists()]
    under = tuple(d.rstrip("/") + "/" for d in dirs)
    lost = {p: ops for p, ops in absent.items() if p.startswith(under)}
    if not deleted and not (dirs and absent):
        return given, {}, set()
    log = (root / oplog).read_bytes().decode("utf-8", errors="replace").splitlines() if (root / oplog).is_file() else []
    rid = lambda p: (m := RECORD_FILE.match(p.rpartition("/")[2])) and p.endswith(".md") and m[1]  # noqa: E731
    for p in deleted:
        if p in lost:
            continue
        name = json.dumps(p, ensure_ascii=False)
        lines = [ln for ln in log if name in ln]
        renamed = rid(p) and any(rid(q.name) == rid(p) for q in (root / p).parent.glob("*.md"))
        if not renamed and (p in _gone(root, lines) if lines else rid(p)):
            lost[p] = []
    if not lost and not absent:
        return given, {}, set()
    ids = {rid(p) for p in lost} - {None, False}
    named = [p for ln in fresh for p in _paths_of(ln) if p.startswith(under) and (root / p).exists()]
    files = [p for p in [*listed(*diff, head), *listed("ls-files", "-o", "-z", "--exclude-standard"), *named] if p not in lost]
    twins = {p for p in files if rid(p) in ids}
    return tuple(dict.fromkeys([*(g for g in given if g not in dirs or g in removed), *(p for p in files if p not in twins)])), lost, twins


def _paths_of(line: str) -> list[str]:
    """``op_paths`` of an op log line; none when it does not parse."""
    try:
        o = json.loads(line)
    except ValueError:
        return []
    return op_paths(o) if isinstance(o, dict) else []


@dataclass
class Choice:
    """What a commit takes (``_choose``): the op lines, those it leaves, and the paths given it carries."""

    taken: list[str]
    left: list[str]
    given: tuple[str, ...] = ()
    gone: dict[str, list[dict]] = field(default_factory=dict)  # the files this commit would have deleted unasked (``_gone``)
    held: set[str] = field(default_factory=set)  # those, and every path that cannot go in without them
    stuck: tuple[str, ...] = ()  # the held paths this commit was asked for: it commits nothing
    unmet: tuple[str, ...] = ()  # a close's or a pause's: files its records cite that it does not carry (CE-377)

    def leaves(self, rel: str) -> bool:
        """Whether a line left uncommitted names ``rel``."""
        return any(rel in _paths_of(ln) for ln in self.left)

    def named(self, oplog: str) -> set[str]:
        """The op log, when a line is taken, and every path the taken lines name."""
        return ({oplog} if self.taken else set()) | {p for ln in self.taken for p in _paths_of(ln)}


def _choose(git: _Git, root: Path, head: str, oplog: str, session: str, fresh: list[str], given: tuple[str, ...] = (), sweep: bool = False,
            lane: str | None = None, only: Callable[[str, dict], bool] | None = None, waiting: bool = True,
            wrote: frozenset[str] | set[str] = frozenset()) -> Choice:
    """``select`` for a commit built on ``head``, which never carries the deletion of a file its caller did not
    name: a file ``_gone`` or lost ``_below`` is held, with its lines and all that needs it, and the rest goes
    in. When what was asked for (a file ``given``, a line this operation ``wrote``) is held too, it is ``stuck``;
    a close's or a pause's own lines go in whatever they cite, since that commit is never put off. Every commit
    but the sweep takes the records its files cite (``_needs``); a close or pause leaves out a cited file it
    cannot carry, gone or not parsing, and names it in ``unmet`` (CE-377)."""
    asked, lost, twins = given, {}, set()
    absent = {p: ops for p, ops in _gone(root, fresh).items() if p not in asked}
    if given:
        given, lost, twins = _below(git, root, head, given, oplog, fresh, absent)
    narrow = bool(asked or only)
    if sweep and not narrow and not absent:
        return Choice(*select(fresh, session, (), sweep, lane))
    needs = cites = _needs(git, root, head, fresh, absent.keys())
    if lane == EVERY_LANE:  # another session's half-edited record is left out, never a reason for no close
        needs = lambda rel: {q for q in cites(rel) if not (root / q).is_file() or _reads(root / q)}
    keep = {p for ln in wrote for p in _paths_of(ln)} - set(absent) if lane == EVERY_LANE else set()

    def pick(held: set[str]) -> tuple[list[str], list[str]]:
        if asked and not given and not sweep:
            return [], fresh
        return select(fresh, session, given, sweep, lane, only, waiting, needs, held)

    taken, left = pick(set())
    lost |= {p: absent[p] for ln in taken for p in _paths_of(ln) if p in absent}
    held = set(lost) | twins
    while held:
        given = tuple(g for g in given if g not in held)
        taken, left = pick(held)
        carried = {*given, *(p for ln in taken for p in _paths_of(ln))}
        more = {p for p in carried if not held.isdisjoint(needs(p))}
        more |= {p for ln in left if not held.isdisjoint(ps := _paths_of(ln)) for p in ps if p in carried}
        more -= keep
        if not more:
            break
        held |= more
    stuck = {p for p in asked if p in held}
    if held and lane != EVERY_LANE:
        stuck |= {p for ln in left if ln in wrote and not held.isdisjoint(ps := _paths_of(ln)) for p in ps}
    unmet: set[str] = set()
    if lane == EVERY_LANE and not sweep:
        carried = {*given, *(p for ln in taken for p in _paths_of(ln))}
        unmet = {q for p in carried for q in cites(p)} - carried
    return Choice(taken, left, given, lost, held, tuple(sorted(stuck)), tuple(sorted(unmet)))


def _reads(path: Path) -> bool:
    """Whether the file's frontmatter parses, as a commit that carries it requires."""
    try:
        okf.read_head(path)
    except Exception:  # a Refusal from the YAML, or bytes that are not UTF-8
        return False
    return True


def chosen(root: Path, oplog: str, session: str, given: tuple[str, ...] = (), sweep: bool = False, lane: str | None = None,
           waiting: bool = True) -> Choice:
    """What a commit by ``session`` (of ``lane``) of ``given`` would take now, with ``waiting`` False leaving out
    what only waits for a commit (CE-363). Read without git's help when there is no git or no HEAD: every line."""
    log, head = root / oplog, None
    git = _Git(root)
    if _in_git_tree(root):
        try:
            head = _head_oplog(git, oplog)
        except (OSError, subprocess.TimeoutExpired):
            pass
    fresh = new_lines(log.read_bytes().decode("utf-8", errors="replace"), head or "") if log.exists() else []
    if head is None:
        return Choice(fresh, [], given)
    return _choose(git, root, "HEAD", oplog, session, fresh, given, sweep, lane, waiting=waiting)


def at_head(git: _Git, rel: str, head: str = "HEAD") -> bool:
    """Whether ``head`` holds a file at ``rel``; False where git does not answer."""
    try:
        return git.run("cat-file", "-e", f"{head}:./{rel}").returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


# The operations a restored file takes again, whose second op line lint reads like the first. Any other
# (an amendment, an answer, a retirement; a link or a supersession, whose other record may hold its half) is put back by hand under the line already logged.
AGAIN = frozenset({"set", "comment", "touch", "promote", "dep", "section", "close", "reopen", "unlink", "relink", "accept", "unaccept",
                   "correct", "waive", "stamp", "baton.done", "pause.resume", "ask.raised", "ask.later"})


def _entry(o: dict) -> str:
    """The amendment an `amend` op line logged, as it stood, but for words the line does not hold."""
    text = okf.see_text(str(o["see"])) if o.get("see") else (okf.spoken_lead(str(o["speaker"])) if o.get("speaker") else "") + "<the same words>"
    return f"`- **{o.get('session')} ({o.get('actor')}):** {text}`"


def _put_back(ops: list[dict]) -> str:
    """What HEAD's copy of a file lacks of its op lines ``ops``, and how to put each back so that lint passes."""
    name = lambda o: f"{o.get('op')} {o.get('id')}"  # noqa: E731
    hand, again = [o for o in ops if o.get("op") not in AGAIN], [o for o in ops if o.get("op") in AGAIN]
    words = list(dict.fromkeys(_entry(o) for o in hand if o.get("op") == "amend"))
    other = list(dict.fromkeys(f"{name(o)}: {'+'.join(map(str, o.get('fields') or ['?']))}, session {o.get('session')}" for o in hand if o.get("op") != "amend"))
    out = ""
    if words:
        out += (f", then type back by hand under its `## Amendments` (last in the file; add it if it is not there; an entry's later lines are indented two spaces), with no second `record amend` (its op line stands and lint checks the words against it), "
                f"{' and '.join(words)}")
    if other:
        out += f", then make by hand the change its op line already records, logging nothing ({_fit('', other, 300)}; steps: docs/runbooks/manual-mode/)"
    if again:
        out += f", then do again what its uncommitted op lines record ({_fit('', list(dict.fromkeys(map(name, again))), 120)})"
    return out


def restore_note(git: _Git, head: str, gone: dict[str, list[dict]]) -> str:
    """How to bring back each file of ``gone``: HEAD's copy and what it lacks (``_put_back``), or, where no commit
    holds it, the file written again. Its op line stands, so no commit of its removal would lint (G-W7)."""
    out = []
    for rel, ops in gone.items():
        if at_head(git, rel, head):
            out.append(f"bring back HEAD's copy with `git checkout HEAD -- {shlex.quote(rel)}`{_put_back(ops)}")
        else:
            out.append(f"no commit holds {rel}: put a copy back, or write it again at that path by hand (docs/runbooks/manual-mode/record-new.md, or task-new.md)")
    return "; ".join(out)


def gone_note(git: _Git, head: str, c: Choice) -> str:
    """What a reply says of the files ``c`` would not delete, what waits with them, and the remedy; "" for none."""
    if not c.gone:
        return ""
    many = len(c.gone) > 1
    also = sorted(c.held - set(c.gone))
    return (f"{', '.join(sorted(c.gone))} {'are' if many else 'is'} gone (deleted by hand?), so {'their' if many else 'its'} removal is not committed"
            + (f", nor is what needs {'them' if many else 'it'} ({', '.join(also)})" if also else "") + f": {restore_note(git, head, c.gone)}")


def blocked(root: Path) -> str:
    """Why no commit can be made here now (a merge or the like in progress, a detached HEAD, git's own
    environment), or "": what ``commit`` would refuse for before it reads any line."""
    if any(os.environ.get(v) for v in GIT_ENV):
        return "git's own environment is set (inside a git hook?)"
    git = _Git(root)
    try:
        p = git.run("rev-parse", "--absolute-git-dir")
        if p.returncode != 0:
            return f"git refuses this repo ({_first_error(p)})"
        gitdir = Path(p.stdout.strip())
        if what := _in_progress(gitdir):
            return f"{what} is in progress"
        return "HEAD is detached, so a commit would belong to no branch" if _detached(git, gitdir) else ""
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"git does not answer ({type(exc).__name__})"


def waiting(root: Path, oplog: str) -> list[dict]:
    """The op lines HEAD lacks that wait for a commit (``waits``, CE-363), any session's or lane's, in
    order; none where there is no op log, no git work tree or no commit yet. An op log with no such
    line costs one read and no git process. Where git cannot say what HEAD holds, the newest such
    line alone, so that committing it is tried and says why it fails."""
    log = root / oplog
    if not log.is_file():
        return []
    text = log.read_bytes().decode("utf-8", errors="replace")
    if '"waits": true' not in text or not _in_git_tree(root):
        return []
    git = _Git(root)
    try:
        head = _head_oplog(git, oplog)
        known = head is not None or git.run("rev-parse", "--git-dir").returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        head, known = None, False
    fresh = new_lines(text, head) if head is not None else [] if known else [ln for ln in text.splitlines() if '"waits": true' in ln][-1:]
    out = []
    for ln in fresh:
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if isinstance(o, dict) and waits(ln, o) and isinstance(o.get("session"), str):
            out.append(o)
    return out


def undone(root: Path, oplog: str) -> list[tuple[str, str, list[str]]]:
    """(short hash, subject, paths) of each commit among HEAD's newest ``UNDONE_SCAN`` that put older
    versions back while the tree still holds the newer, as a plain commit of a stale index does,
    newest first (CE-371). Read from the state alone: a revert makes the tree match HEAD, so it is
    not named, and the name goes once the work is committed again or the files match HEAD.

    A commit of one parent is certain when, for a file, it is the newest change, it put back what an
    earlier one replaced, and the tree holds exactly what it replaced; or, for the op log, when lines
    it took out are missing at HEAD and still here. Not named: one that undid only op lines naming no
    file, a file no op line names that was edited again since, and one older than the scan. Any
    failure of git reads as nothing to name."""
    if not _in_git_tree(root):
        return []
    try:
        return _undone(_Git(root), root, oplog)
    except (OSError, subprocess.TimeoutExpired):
        return []


def _undone(git: _Git, root: Path, oplog: str) -> list[tuple[str, str, list[str]]]:
    p = git.run("log", "--first-parent", "-m", "-n", str(UNDONE_SCAN), "--raw", "--no-abbrev", "--no-renames", "--relative", "-z",
                "--no-show-signature", "--format=%H%x1f%P")  # no subject: it may hold any byte but NUL (CE-383)
    if p.returncode != 0:
        return []
    commits: list[list[str]] = []  # hash, parents; newest first
    changes: dict[str, list[tuple[int, str, str]]] = {}  # path: (commit, blob before, blob after), newest first
    fields = iter(p.stdout.split("\0"))
    for f in fields:
        f = f.lstrip("\n")
        if f.startswith(":"):  # a change; the field after it is its path, whatever bytes that holds
            _, _, before, after, _ = f.split()
            changes.setdefault(next(fields), []).append((len(commits) - 1, before, after))
        elif f:
            commits.append(f.split("\x1f"))

    def put_back(path: str, k: int) -> bool:
        """Change ``k`` of ``path``, by a commit of one parent, gave it what an older change replaced."""
        c, before, after = changes[path][k]
        return len(commits[c][1].split()) == 1 and before != after and any(o[1] == after for o in changes[path][k + 1:])

    back = [path for path in changes if path != oplog and put_back(path, 0)]
    logged = [k for k in range(len(changes.get(oplog, ()))) if put_back(oplog, k)]
    if not back and not logged:
        return []
    top = git.run("rev-parse", "--show-prefix")
    if top.returncode != 0:
        return []
    prefix, changed = top.stdout.strip(), set()
    asked = back + ([oplog] if logged else [])
    for i in range(0, len(asked), STATUS_CHUNK):
        st = git.run("--literal-pathspecs", "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all", "--", *asked[i:i + STATUS_CHUNK])
        if st.returncode != 0:
            return []
        changed |= {e[3:][len(prefix):] for e in st.stdout.split("\0") if len(e) > 3}
    back = [path for path in back if path in changed]
    certain = set()
    files = [path for path in back if (root / path).is_file() and not (root / path).is_symlink()]
    for i in range(0, len(files), STATUS_CHUNK):  # as arguments, so the path's filters apply below the top too
        h = git.run("hash-object", "--", *files[i:i + STATUS_CHUNK])
        if h.returncode != 0:
            return []
        for path, blob in zip(files[i:i + STATUS_CHUNK], h.stdout.split()):
            c, before, _ = changes[path][0]
            if blob == before:
                certain.add(c)
    for path in back:
        c, before, _ = changes[path][0]
        if not before.strip("0") and not (root / path).exists() and not (root / path).is_symlink():
            certain.add(c)
    log = root / oplog
    if logged and log.is_file():
        here = log.read_bytes().decode("utf-8", errors="replace")
        at_head_text = _head_oplog(git, oplog) or ""
        for k in logged:
            c, before, _ = changes[oplog][k]
            if before.strip("0"):
                lost = new_lines(git.run("cat-file", "blob", before).stdout, at_head_text)
                if lost and not new_lines("\n".join(lost), here):
                    certain.add(c)
    out = []
    for c in sorted(certain):
        paths = sorted(path for path in back if changes[path][0][0] == c)
        if paths:
            short, _, subject = git.run("log", "-1", "--no-show-signature", "--format=%h%x1f%s", commits[c][0]).stdout.rstrip("\n").partition("\x1f")
            out.append((short or commits[c][0], "".join(ch if ch.isprintable() else " " for ch in subject), paths))
    return out


def carried_paths(root: Path, oplog: str, session: str, given: tuple[str, ...] = (), sweep: bool = False,
                  lane: str | None = None, waiting: bool = True) -> set[str]:
    """The paths, relative to ``root``, a commit by ``session`` (of ``lane``) of ``given`` would carry: those,
    and when it takes any op line, the op log and the paths its taken lines name (``select``).
    Read without git's help when there is no git or no HEAD (then every line counts)."""
    c = chosen(root, oplog, session, given, sweep, lane, waiting)
    return set(c.given) | c.named(oplog)


def named_paths(root: Path, oplog: str, session: str, given: tuple[str, ...] = (), sweep: bool = False,
                lane: str | None = None, waiting: bool = True) -> set[str]:
    """The paths the op lines such a commit takes bring along: the op log, when it takes any line, and
    the paths those lines name (``select``), whether or not ``given`` holds them. Empty when it takes none."""
    return chosen(root, oplog, session, given, sweep, lane, waiting).named(oplog)


def taken_lines(root: Path, oplog: str, session: str, given: tuple[str, ...] = (), sweep: bool = False,
                lane: str | None = None, waiting: bool = True) -> list[str]:
    """The uncommitted op log lines a commit by ``session`` (of ``lane``) of ``given`` would take (``select``).
    Read without git's help when there is no git or no HEAD (then every line counts). ``waiting``
    False leaves out what only waits for a commit (CE-363), so it cannot refuse one it has no part in.

    ``unparseable(taken_lines(...))`` empty means the op log this commit puts at HEAD parses,
    though the working file may not: a line that does not parse and names another session is
    left in the tree with that session's lines (CE-128), so the lint before a commit
    (``working.Engine._lint_carried``) need not refuse for it."""
    return chosen(root, oplog, session, given, sweep, lane, waiting).taken


def _detached(git: _Git, gitdir: Path) -> bool:
    """HEAD names no branch. Read from the worktree's own HEAD file, which saves a git process
    on every write; the reftable backend's placeholder HEAD file is asked of git instead."""
    try:
        text = (gitdir / "HEAD").read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        text = ""
    if text.startswith("ref: ") and text != "ref: refs/heads/.invalid":
        return False
    return git.run("symbolic-ref", "-q", "HEAD").returncode != 0


def _commit(git: _Git, root: Path, oplog: str, session: str, prefix: str, tmp: Path, remedy: str, how: dict,
            text: str | None, given: tuple[str, ...], sweep: bool = False, handoff: str | None = None,
            only: Callable[[str, dict], bool] | None = None, wrote: frozenset[str] | set[str] = frozenset(), check: bool = False, finish: bool = False) -> Outcome:
    lane = how.get("lane")
    log = root / oplog
    fresh: list[str] = []
    left: list[str] = []
    head_text = ""
    pick = Choice([], [], given)
    base = _rev(git, "HEAD")  # before anything is read from HEAD: a partial commit is built on this commit alone (CE-364)
    if log.exists():
        head = _head_oplog(git, oplog, base or "HEAD")
        head_text = head or ""
        working = log.read_bytes().decode("utf-8", errors="replace")
        lost = new_lines(head_text, working)
        if lost:
            return Outcome(note=(f"{oplog} lacks {len(lost)} line{'s' if len(lost) != 1 else ''} HEAD has, so a commit would "
                                 f"break G-W7 at HEAD; restore them (`git show HEAD:./{oplog}`), then {remedy}"))
        fresh = new_lines(working, head_text)
        if head is not None:  # before the first commit every line goes in: no HEAD to build a partial op log on (CE-133)
            pick = _choose(git, root, base or "HEAD", oplog, session, fresh, given, sweep, lane, only, wrote=wrote)
            fresh, left = pick.taken, pick.left
    whole, given = given, pick.given
    whose = _whose([ln for ln in left if pick.held.isdisjoint(_paths_of(ln))])  # the rest are ``gone``'s
    gone = gone_note(git, base or "HEAD", pick)
    if gone and (pick.stuck or not fresh and not given):
        first = f"{', '.join(pick.stuck)} cannot go in alone: " if pick.stuck else ""
        return Outcome(note=first + gone, left=whose, gone=gone, held=tuple(sorted(pick.held)))
    if not fresh and not given:
        if text is None:
            return Outcome(left=whose)
        if left:
            whom = "another session's or another lane's" if _any_lane(whose) else "another session's"
            return Outcome(note=f"nothing to commit: every uncommitted line in {oplog} is {whom}, and no path was given ({left_behind(whose)})", left=whose)
        return Outcome(note=f"nothing to commit: {oplog} has no line HEAD lacks, and no path was given")
    ops: list[dict] = []
    for ln in fresh:
        try:
            o = json.loads(ln)
        except ValueError:
            continue  # G-W7 reports it; the line still goes in with the op log
        if isinstance(o, dict):
            ops.append(o)
    wanted = list(dict.fromkeys([oplog, *(p for o in ops for p in op_paths(o))])) if fresh else []
    codes: dict[str, str] = {}
    asked = [CONFIG, *wanted, *(g for g in given if g not in wanted)]
    for i in range(0, len(asked), STATUS_CHUNK):
        st = git.run("status", "--porcelain=v1", "-z", "--ignored", "--untracked-files=all", "--", *asked[i:i + STATUS_CHUNK])
        if st.returncode != 0:
            return Outcome(note=f"`git status` failed ({_first_error(st)}); {remedy}")
        for entry in st.stdout.split("\0"):
            if len(entry) > 3 and entry[2] == " ":
                codes[entry[3:]] = entry[:2]  # porcelain paths are from the top of the work tree
    if fresh and CONFIG not in given and (codes.get(prefix + CONFIG) in ("??", "!!") or not (root / CONFIG).exists()):
        where = f" (this target is {prefix.rstrip('/')} inside a larger repo)" if prefix else ""
        return Outcome(note=(f"{CONFIG} is not committed in this repo{where}, so a clean checkout would lack it; "
                             f"commit the kit's files by path first (procedures § Bootstrap), then {remedy}"))
    if fresh and codes.get(prefix + oplog) == "!!":
        return Outcome(note=(f"{oplog} is gitignored, so no commit can carry it and G-W7 fails on every clone; "
                             f"un-ignore it, or set `[engine] commit = \"off\"` and commit by hand"))
    paths, untracked, left_out = [], [], []
    for rel in wanted:
        code = codes.get(prefix + rel)
        if code == "!!":
            left_out.append(rel)  # ignored: the repo keeps it out of git on purpose
            continue
        if code is None and not (root / rel).exists():
            continue  # gone, and git never knew it
        paths.append(rel)
        if code == "??":
            untracked.append(rel)
    for rel in paths:  # a record the commit carries must parse, or a clean checkout of the commit would not lint
        if rel.endswith(".md") and (root / rel).is_file():
            try:
                okf.read_head(root / rel)
            except Exception as exc:  # a Refusal from the YAML, or bytes that are not UTF-8
                why = exc.message if hasattr(exc, "message") else type(exc).__name__
                return Outcome(note=(f"{rel} does not parse ({why}): a hand edit in progress? A commit would carry it as it "
                                     f"stands; finish or undo that edit, and the next commit carries it, or {remedy}"))
    for rel in given:  # the session's own paths go to git as given; a new file is added first
        if rel in wanted:
            continue
        code = codes.get(prefix + rel)
        if code == "!!":
            return Outcome(note=f"{rel} is gitignored; drop it, or `git add -f -- {rel}` first if it belongs in git")
        paths.append(rel)
        if code == "??" and (root / rel).is_file():
            untracked.append(rel)
        elif (root / rel).is_dir():  # git status lists a directory's new files, never the directory
            under = prefix + rel + "/"
            untracked += [k[len(prefix):] for k, v in codes.items() if v == "??" and k.startswith(under)]
    untracked = list(dict.fromkeys(untracked))
    grafts = _banner_grafts(git, root, handoff, ops, paths, whole, base or "HEAD")  # the orientation note's banner only (CE-175)
    partial = bool(left or grafts)  # a temporary index: a partial op log, or a grafted note
    msg = tmp / "message"
    msg.write_bytes((session_message(text, ops, session, how["co_author"], lane) if text is not None else message(ops, session, **how)).encode("utf-8"))
    before = base if partial else _rev(git, "HEAD")
    from_tree = [p for p in paths if p not in grafts and not (partial and p == oplog)]
    why, by_hand = _unasked(git, root, tmp, from_tree, untracked, before)
    if why:
        return Outcome(note=f"{why}; {by_hand or remedy}", paths=tuple(paths), left=whose)
    if check:
        return Outcome(paths=tuple(paths))
    try:
        if partial:  # another session's lines, or hand edits beside a banner, stay out: a temporary index
            c = _commit_partial(git, tmp, prefix, oplog, head_text, fresh, paths, msg, base, grafts)
            if isinstance(c, Outcome):
                return dataclasses.replace(c, note=_again(c.note, remedy, finish), left=whose)
        else:
            if untracked:
                a = git.write("add", f"--pathspec-from-file={_pathspec(tmp, 'add', untracked)}", "--pathspec-file-nul")
                if a.returncode != 0:
                    return Outcome(note=f"`git add` failed ({_first_error(a)}); {remedy}")
            conflicts = _unmerged(git)
            if what := _in_progress(git.gitdir):  # git itself lets this form end a revert (CE-383)
                _unstage(git, tmp, untracked)
                return Outcome(note=_again(BEGAN.format(what=what), remedy, finish), left=whose)
            c = git.write("commit", "--only", "-F", str(msg), f"--pathspec-from-file={_pathspec(tmp, 'commit', paths)}", "--pathspec-file-nul")
    except subprocess.TimeoutExpired:
        sha = "" if partial else _landed(git, before, msg)  # `_commit_partial` looked for its own
        if not sha:  # it timed out before HEAD moved: nothing was committed
            if not partial:
                _unstage(git, tmp, untracked)
            raise
        # HEAD moved to this commit, then git was stopped (a post-commit hook): committed (CE-127)
        warn = _late()
        r = _reset(git, tmp, prefix, paths)
        if r:
            warn += f"; {r}"
        c = subprocess.CompletedProcess("landed", 0, f"[{sha}]", warn)
    if c.returncode != 0:
        if not partial:
            _unstage(git, tmp, untracked)
        if any(n in c.stdout for n in NOTHING):
            return Outcome(note="nothing to commit: no path given has a change", paths=tuple(paths), left=whose)
        return Outcome(note=f"`git commit` failed ({_first_error(c)}); {remedy}", paths=tuple(paths), left=whose)
    m = SHA_RE.search(c.stdout)
    sha = m.group(1) if m else git.run("rev-parse", "--short", "HEAD").stdout.strip()
    warn = c.stderr if c.args == "landed" else ""
    if not partial and (ended := _unmerged(git) - conflicts) and not _in_progress(git.gitdir):
        warn = "; ".join(x for x in (warn, _ended(git, sha, ended)) if x)
    if pick.unmet:
        said = (f"it cites what it leaves out ({', '.join(pick.unmet)}: gone, or a hand edit that does not parse), "
                "so lint at this commit fails G-D3 until a commit carries it")
        warn = f"{warn}; {said}" if warn else said
    if text is not None:  # the session's own commit reports what git committed, not what it was given
        shown = git.run("show", "--no-show-signature", "--name-only", "-z", "--format=", sha).stdout
        paths = [x.strip("\n") for x in shown.split("\0") if x.strip("\n")]
    return Outcome(sha=sha, paths=tuple(paths), left_out=tuple(left_out), carried=_others(ops, session, lane), left=whose, warn=warn,
                   banner_only=tuple(grafts), own=label(session, lane) if only else None, gone=gone, held=tuple(sorted(pick.held)))


def _unasked(git: _Git, root: Path, tmp: Path, paths: list[str], untracked: list[str], head: str) -> tuple[str, str]:
    """Why a commit of ``paths`` must not run, and the way round it; both empty when it may (CE-355).
    Git records the paths in a temporary index made from HEAD, as ``git commit --only`` does, and two
    kinds are refused: a file with no edit since it was staged whose blob or mode would change (the mode
    of an edited one too, where git does not read it from the disk), and a binary whose line endings would. It reads the real index and never writes it. A check git cannot
    finish refuses too: the work stays in the tree."""
    index: dict[str, tuple[str, str, str]] = {}  # path: tag, mode, blob in the real index
    edited = set()
    for i in range(0, len(paths), STATUS_CHUNK):
        p = git.run("ls-files", "-v", "-s", "-c", "-m", "-z", "--", *paths[i:i + STATUS_CHUNK])
        if p.returncode != 0:
            return f"`git ls-files` failed ({_first_error(p)})", ""
        for entry in p.stdout.split("\0")[:-1]:
            meta, rel = entry.split("\t", 1)
            tag, mode, blob, _ = meta.split()
            if tag.upper() == "C":
                edited.add(rel)
            else:
                index[rel] = (tag, mode, blob)
    # --only passes over a skip-worktree entry (S); links, submodules and what is under a link convert nothing
    names = [r for r in dict.fromkeys([*index, *untracked]) if index.get(r, "?")[0].upper() != "S" and (root / r).is_file()
             and not any((root / q).is_symlink() for q in (r, *Path(r).parents[:-1]))]
    if not names:
        return "", ""
    alt = _Git(root)
    alt.env = {**git.env, "GIT_INDEX_FILE": str(tmp / "check-index")}
    quiet = ("-c", f"core.hooksPath={tmp / 'no-hooks'}", "-c", "core.splitIndex=false")
    for args, stdin in ((("read-tree", head or "--empty"), b""),
                        (("update-index", "--add", "--replace", "-z", "--stdin"), b"".join(n.encode("utf-8") + b"\0" for n in names))):
        p = alt.run(*quiet, *args, stdin=stdin)
        if p.returncode != 0:
            return f"`git {args[0]}` failed in a check of what the commit would record ({_first_error(p)})", ""
    changed, binary, restage, not_head = [], [], [], None

    @functools.cache
    def unread_bit() -> bool:
        """core.filemode=false: git never reads the disk's executable bit, so an edit cannot have changed it."""
        return git.run("config", "--type=bool", "core.filemode").stdout.strip() == "false"

    for i in range(0, len(names), STATUS_CHUNK):
        p = alt.run("ls-files", "-s", "--eol", "-z", "--", *names[i:i + STATUS_CHUNK])
        if p.returncode != 0:
            return f"`git ls-files --eol` failed ({_first_error(p)})", ""
        for entry in p.stdout.split("\0")[:-1]:
            stage, eol, rel = entry.split("\t", 2)
            (mode, blob, _), on_disk = stage.split(), eol.split()[1]
            tag, was_mode, was = index.get(rel, ("?", mode, blob))
            if on_disk != "w/-text" and (mode, blob) == (was_mode, was):
                continue
            data = (root / rel).read_bytes()
            raw = _blob_id(data, len(blob))
            if on_disk == "w/-text" and blob != raw and blob == _blob_id(data.replace(b"\r\n", b"\n"), len(blob)):
                if not_head is None:
                    d = alt.run("diff-index", "--cached", "--name-only", "--relative", "-z", head) if head else None
                    not_head = set(d.stdout.split("\0") if d and d.returncode == 0 else names)
                if rel in not_head:  # HEAD's own blob again is no change
                    binary.append(rel)
                    restage += [rel] if rel in index and was != raw else []
                    continue
            clean = tag == "H" and rel not in edited
            if tag in ("H", "h") and blob != was and (clean or raw == was):
                changed.append((rel, "content"))
            elif mode != was_mode and (clean or tag == "H" and {mode, was_mode} == {"100644", "100755"} and unread_bit()):
                changed.append((rel, f"mode {was_mode} to {mode}"))
    why, by_hand = [], []
    if binary:
        again = f", then `git add --renormalize -- {shlex.join(restage)}`" if restage else ""
        why.append(f"the line-ending rules in .gitattributes would change the bytes of binary files: {', '.join(binary)}")
        by_hand.append(f"first fix .gitattributes (`* text=auto` in place of `* text`, or `<pattern> binary` for these){again}, and run this again")
    if changed:
        why.append(f"git would record these otherwise than they are staged, though nobody changed that: {', '.join(f'{r} ({w})' for r, w in changed)}")
        by_hand.append(
            "to keep staged files as they are, `git add` any edited since and commit them with a plain `git commit`, then the rest here without them; it takes everything staged, so first see "
            "that `git diff --cached --name-only` lists no record, no op log and nothing of another session's. For a record, or to accept git's "
            f"line endings: `git add --renormalize -- {shlex.join(r for r, _ in changed)}`, and run this again (docs/runbooks/manual-mode/commit.md)")
    return "; ".join(why), "; ".join(by_hand)


def _blob_id(data: bytes, width: int) -> str:
    """The id git gives a blob of ``data``, unconverted; ``width`` tells SHA-1 (40) from SHA-256."""
    return hashlib.new("sha1" if width == 40 else "sha256", b"blob %d\0" % len(data) + data).hexdigest()


def _commit_partial(git: _Git, tmp: Path, prefix: str, oplog: str, head_text: str, taken: list[str], paths: list[str], msg: Path,
                    base: str, grafts: dict[str, bytes] | None = None):
    """The commit when another session's lines stay out (CE-125), or the orientation note goes
    with its banner only (``grafts``, CE-175). In a temporary index made from ``base`` (HEAD as
    ``_commit`` first read it): ``paths`` as they are in the tree, the op log as its lines there plus
    ``taken``, and each graft's path as its blob. Then ``git commit`` of that index, so hooks run, and the real index's entries for those paths are
    set to what was committed, as ``git commit --only`` leaves them. The working op log is never
    touched, and the real index not until the commit has landed, so a failure leaves nothing to
    undo. Returns git's commit process, or an Outcome naming the step that failed.

    A commit another process lands meanwhile is not undone (CE-364): no attempt starts on another HEAD
    than ``base``, git refuses when HEAD moves after that, and a commit that still landed on another
    parent is taken back by compare-and-swap, which cannot drop anyone else's, and refused. Not
    guaranteed: once another commit is on top ours stays, and the reply's WARNING names what it undid; a
    hook's tag or push of ours stays, and is named. A merge begun as git starts is ended by ours without
    its content: ours stays, with a WARNING. A cherry-pick or revert is looked for again just before git
    commits, and refused; one begun later is ended by ours, and named when it left new conflicts in the
    real index, never restored (CE-372). Not seen: one with no conflicts left, or one ended by a commit
    of ours that was then taken back.
    The real index is stale for our paths until ``_reset``: a plain ``git commit`` that reads it before
    then undoes ours, named in the reply when it lands before our last look at HEAD, else by orient
    (``undone``, CE-371), so others in the tree commit with ``git commit -o <paths>`` or the engine. ``_reset`` unstages what others staged on
    these same paths meanwhile (the tree keeps it), and what a hook itself commits or adds through
    our index stays stale in the real one."""
    alt = _Git(git.root)
    alt.env = {**git.env, "GIT_INDEX_FILE": str(tmp / "index")}
    r = alt.run("read-tree", base)
    if r.returncode != 0:
        return Outcome(note=f"`git read-tree` failed ({_first_error(r)})")
    grafts = grafts or {}
    rest = [p for p in paths if p != oplog and p not in grafts]
    if rest:
        a = alt.write("add", f"--pathspec-from-file={_pathspec(tmp, 'add', rest)}", "--pathspec-file-nul")
        if a.returncode != 0:
            return Outcome(note=f"`git add` failed ({_first_error(a)})")
    blob = tmp / "oplog"
    start = head_text if not head_text or head_text.endswith("\n") else head_text + "\n"
    blob.write_bytes((start + "".join(ln + "\n" for ln in taken)).encode("utf-8"))
    h = alt.run("hash-object", "-w", "--no-filters", str(blob))
    if h.returncode != 0:
        return Outcome(note=f"`git hash-object` failed ({_first_error(h)})")
    u = alt.run("update-index", "--add", "--cacheinfo", f"100644,{h.stdout.strip()},{prefix}{oplog}")  # from the top of the work tree
    if u.returncode != 0:
        return Outcome(note=f"`git update-index` failed ({_first_error(u)})")
    for n, (rel, data) in enumerate(grafts.items()):  # HEAD's note with the new banner, never the working file (CE-175)
        g = tmp / f"graft-{n}"
        g.write_bytes(data)
        h = alt.run("hash-object", "-w", "--no-filters", str(g))
        if h.returncode != 0:
            return Outcome(note=f"`git hash-object` failed ({_first_error(h)})")
        u = alt.run("update-index", "--add", "--cacheinfo", f"100644,{h.stdout.strip()},{prefix}{rel}")
        if u.returncode != 0:
            return Outcome(note=f"`git update-index` failed ({_first_error(u)})")
    warn = []
    before = _unmerged(git)  # read ahead of the look for an operation, so a conflict between the two is refused
    if what := _in_progress(git.gitdir):
        return Outcome(note=BEGAN.format(what=what))
    try:
        c = alt.write("commit", "-F", str(msg), base=base)
        if c.args == "head-moved":
            return Outcome(note=f"{MOVED}: run it again")
        if c.returncode != 0:
            return c
        m = SHA_RE.search(c.stdout)
        found = m.group(1) if m else _own_commit(git, base, msg)
    except subprocess.TimeoutExpired:
        found = _own_commit(git, base, msg)
        if not found:
            raise
        warn.append(_late())
    ours, *parents = git.run("rev-list", "--parents", "-n1", found).stdout.split() if found else [""]
    if not ours:
        warn.append("git did not say which commit it made, so a commit it may have undone is not checked for: see `git log -3 --stat`")
    elif len(parents) > 1:  # git made ours the end of a merge begun meanwhile; its state is used up, so nothing is taken back
        merged = [p[:12] for p in parents if p != base]
        again = ", then ".join(f"`git diff --binary {base[:12]}...{m} | git apply --3way`" for m in merged)
        warn.append(f"a merge begun at the same moment was ended by this commit without its content, and git now counts {', '.join(merged)} as merged. If `git status` "
                    f"still shows the merge's changes, resolve any conflict and commit them; if not, run {again} at the top of the work tree, and commit the result")
    elif parents != [base]:
        parent = "".join(parents)
        lost = ", ".join(_changed_again(git, base, parent, ours)) if parent else ""
        try:
            git.write("update-ref", "-m", "context-engine: take back a commit made on a stale index", "HEAD", parent, ours)
        except subprocess.TimeoutExpired:
            pass  # a hook's; HEAD itself says whether it moved
        if git.run("merge-base", "--is-ancestor", ours, "HEAD").returncode == 1:
            held = ", ".join(git.run("for-each-ref", "--count=5", "--format=%(refname)", "--contains", ours).stdout.split())
            still = f"; {ours[:12]} is off this branch, but {held} still holds it (a hook's tag or push?)" if held else ""
            still += f", and it undoes {parent[:12]}'s work in {lost}" if held and lost else ""
            return Outcome(note=f"{MOVED}{still}: run it again")
        warn.append(f"it landed on {parent[:12]}, a commit made meanwhile, and could not be taken back, so it undid that commit's work in: "
                    f"{lost}; compare each with `git diff {parent[:12]} -- <path>` and commit it again" if lost else
                    "it did not land on the commit it was built on (HEAD was switched, or an empty commit was made, meanwhile), but undid nothing: check `git log -3 --all`")
    if len(parents) <= 1 and (ended := _unmerged(git) - before) and not _in_progress(git.gitdir):  # before `_reset` clears ours
        warn.append(_ended(git, ours, ended))
    r = _reset(git, tmp, prefix, [oplog, *rest, *grafts])
    if r:
        warn.append(r)
    now = _rev(git, "HEAD")
    gone = _changed_again(git, base, ours, now) if ours and now != ours else []
    if gone:
        warn.append(f"HEAD has moved on to {now[:12]}, which holds these otherwise than this commit: {', '.join(gone)}; "
                    "compare each with `git diff HEAD -- <path>`, and commit it again if its work is missing")
    return subprocess.CompletedProcess("landed", 0, f"[{found}]", "; ".join(warn))


def _again(note: str, remedy: str, finish: bool) -> str:
    """``note`` with ``remedy``: beside its "run it again", or in place of it where the command cannot
    be run twice (a close that is already written, ``finish``)."""
    if not note.endswith("run it again"):
        return f"{note}; {remedy}"
    return note.removesuffix("run it again") + remedy if finish else f"{note}, or {remedy}"


def _ended(git: _Git, ours: str, conflicted: set[str]) -> str:
    """The warning for a cherry-pick, revert or merge that our commit ended, its conflicts left behind."""
    said = (f"a cherry-pick, revert or merge begun at the same moment was ended by this commit: git no longer knows of it, and its conflicts are still in "
            f"{', '.join(sorted(conflicted))} (the conflict markers name the commit it was applying). Resolve them, `git add` them and commit; "
            "if more commits were to follow, then run its `--continue`")
    author = git.run("log", "-1", "--no-show-signature", "--format=%an <%ae>", ours).stdout.strip() if ours else ""
    if author and not git.run("var", "GIT_AUTHOR_IDENT").stdout.startswith(f"{author} "):
        said += f"; this commit carries that commit's author, {author}"
    return said


def _late() -> str:
    return f"git took over {GIT_TIMEOUT}s after the commit landed (a post-commit hook?) and was stopped"


def _own_commit(git: _Git, base: str, msg: Path) -> str:
    """The newest commit HEAD has and ``base`` lacks whose message is ``msg``: ours, wherever it
    landed and whatever is on top of it. Empty when there is none, or a hook rewrote the message."""
    try:
        log = git.run("log", "-z", "--no-show-signature", "--format=%h%n%B", f"{base}..HEAD").stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    want = _norm(msg.read_bytes().decode("utf-8"))
    return next((sha for sha, _, body in (e.partition("\n") for e in log.split("\0")) if sha and _norm(body) == want), "")


def _changed_again(git: _Git, a: str, b: str, c: str) -> list[str]:
    """The paths, from the top of the work tree, that differ from ``a`` to ``b`` and again from ``b`` to ``c``."""
    first, then = (set(git.run("diff-tree", "-r", "--name-only", "-z", x, y).stdout.split("\0")) for x, y in ((a, b), (b, c)))
    return sorted(first & then - {""})


def _reset(git: _Git, tmp: Path, prefix: str, paths: list[str]) -> str:
    """Set the real index's entries for ``paths`` to HEAD's, as ``git commit --only`` leaves
    them. Empty when it did; else the warning naming the command to run by hand, since the real
    index still holds the old entries and a plain commit would undo the work."""
    try:
        r = git.write("reset", "-q", "HEAD", f"--pathspec-from-file={_pathspec(tmp, 'reset', paths)}", "--pathspec-file-nul")
        why = _first_error(r) if r.returncode != 0 else ""
    except subprocess.TimeoutExpired:
        why = f"`git reset` took over {GIT_TIMEOUT}s"
    if not why:
        return ""
    return f"the index was not updated ({why}): before any other commit, run `git reset -q HEAD -- {' '.join(prefix + p for p in paths)}`"


def _rev(git: _Git, rev: str) -> str:
    """The full hash ``rev`` names, or empty when it names none (no commit yet)."""
    p = git.run("rev-parse", "-q", "--verify", f"{rev}^{{commit}}")
    return p.stdout.strip() if p.returncode == 0 else ""


def _norm(text: str) -> str:
    """A commit message as git may have cleaned it: line endings, trailing spaces and outer blank lines aside."""
    return "\n".join(ln.rstrip() for ln in text.replace("\r\n", "\n").strip().split("\n"))


def _landed(git: _Git, before: str, msg: Path) -> str:
    """After a commit timed out: HEAD's short hash when HEAD moved to this commit (its parent is
    ``before`` and its message is ``msg``), so git was stopped after it landed; else empty."""
    try:
        now = _rev(git, "HEAD")
        if not now or now == before or _rev(git, "HEAD^") != before:
            return ""
        body = git.run("log", "-1", "--no-show-signature", "--format=%B", "HEAD").stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if _norm(body) != _norm(msg.read_bytes().decode("utf-8")):
        return ""  # another commit moved HEAD meanwhile
    try:
        short = git.run("rev-parse", "--short", now).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        short = ""
    return short or now


def _unstage(git: _Git, tmp: Path, untracked: list[str]) -> None:
    """Take back the ``git add`` of paths git had never seen, so a later plain ``git commit`` by
    anyone cannot carry a record without its op line."""
    if untracked:
        try:
            git.run("rm", "-q", "--cached", "--ignore-unmatch", f"--pathspec-from-file={_pathspec(tmp, 'unstage', untracked)}", "--pathspec-file-nul")
        except subprocess.TimeoutExpired:
            pass
