"""The cross-repo owner-question index (FRAMEWORK §5.6, CE-28).

Each repo publishes a snapshot (a *shard*) of its own open owner questions to a directory outside
the repo, and re-renders one markdown index from every shard there. Orient reads the other
shards, never another repo's board or config (those may run another engine version), and says
in one line how many questions are overdue in other repos. Each repo's board stays the source of
truth; the shards and the index are generated and disposable, like ``site.build``'s output.

Off by default: ``[working] question_index`` is empty, and then nothing is written or read outside
the repo. Given ``~/.claude/owner-questions.md`` the shards live beside it, in
``~/.claude/owner-questions.d/<folder>-<hash of the root>.json``.

Writing is best effort: an ``OSError`` is caught and returned as a warning for the op's reply, and
nothing is refused, locked, logged or committed.

Not checked: a repo that never runs a session after its questions change (its shard ages; the days
rule is re-applied at read time, the sessions rule is not); clock skew between repos; two repos
publishing the index in the same instant (the last writer wins, both shards survive, and the next
publish heals the index)."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import __version__

if TYPE_CHECKING:
    from .working import Engine

SHARD_KEYS = ("repo", "root", "questions")
QUESTION_KEYS = ("id", "last_asked")
MAX_IDS = 8  # ids the orient line names before it cuts and points at the index


def index_paths(e: "Engine") -> tuple[Path, Path] | None:
    """(the index file, the shard directory) under ``[working] question_index``, or None when it is off."""
    raw = e.w.question_index.strip()
    if not raw:
        return None
    index = Path(os.path.expanduser(raw))
    return index, index.with_name(index.stem + ".d")


def _posix(root: Path) -> str:
    return root.resolve().as_posix()


def shard_name(root: Path) -> str:
    """One shard file per repo root: the folder name plus a hash of the resolved root, so two
    clones that share a folder name keep apart."""
    resolved = root.resolve()
    return f"{resolved.name}-{hashlib.sha256(resolved.as_posix().encode('utf-8')).hexdigest()[:8]}.json"


def _natural(rid: str) -> tuple[str, int]:
    """``ASK-10`` after ``ASK-9``."""
    head, _, num = rid.rpartition("-")
    return head, int(num) if num.isdigit() else 0


def snapshot(e: "Engine", session: str) -> dict[str, Any]:
    """This repo's shard: its open owner questions as the board holds them now."""
    led = e.read_ledger()
    return {
        "repo": e.root.resolve().name,
        "root": _posix(e.root),
        "generated": dt.datetime.now().isoformat(timespec="seconds"),
        "session": session,
        "engine": __version__,
        "overdue_days": e.w.ask_overdue_days,
        "questions": [
            {"id": q.id, "title": str(q.doc.get("title") or ""), "pri": str(q.doc.get("pri") or ""), "last_asked": str(q.doc.get("last_asked") or ""), "overdue": e.overdue(q, led)}
            for q in sorted(e._questions(), key=lambda q: _natural(q.id))
        ],
    }


def _write(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` through a temp file in the same directory and ``os.replace``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load(shard_dir: Path) -> tuple[list[dict[str, Any]], int]:
    """Every readable shard in ``shard_dir`` whose repo still exists, and how many files were
    unreadable (not JSON, or without the keys). A shard whose root is gone is skipped, uncounted."""
    shards: list[dict[str, Any]] = []
    bad = 0
    try:
        files = sorted(shard_dir.glob("*.json"))
    except OSError:
        return [], 0
    for f in files:
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
            if not (isinstance(s, dict) and all(k in s for k in SHARD_KEYS) and isinstance(s["questions"], list)
                    and isinstance(s["repo"], str) and isinstance(s["root"], str)
                    and all(isinstance(q, dict) and all(k in q for k in QUESTION_KEYS) for q in s["questions"])):
                raise ValueError("shape")
        except (OSError, ValueError):
            bad += 1
            continue
        if not Path(s["root"]).exists():  # a deleted or moved repo
            continue
        shards.append(s)
    return shards, bad


def render_index(shards: list[dict[str, Any]], generated: str = "") -> str:
    """The index markdown: a header, then one section per repo, sorted by name."""
    out = [
        "# Owner questions across repos",
        "",
        f"Generated by context-engine (FRAMEWORK §5.6){' at ' + generated if generated else ''}; disposable, for agents. "
        "Each repo's board is the source of truth: answer there, not here.",
    ]
    for s in sorted(shards, key=lambda s: (s["repo"], s["root"])):
        out += ["", f"## {s['repo']} ({s['root']}; as of session {s.get('session', '?')})", ""]
        qs = s["questions"]
        if not qs:
            out.append("none open")
        for q in qs:
            out.append(f"- {q['id']} ({q.get('pri', '')}): {q.get('title', '')}; last asked {q.get('last_asked') or 'never'}{'; overdue' if q.get('overdue') else ''}")
    return "\n".join(out) + "\n"


def publish(e: "Engine", session: str) -> str:
    """Write this repo's shard and re-render the index from every shard. Returns "" (also when the
    index is off) or the warning for the op's reply; never raises for a failed write."""
    paths = index_paths(e)
    if paths is None:
        return ""
    index, shard_dir = paths
    try:
        snap = snapshot(e, session)
        _write(shard_dir / shard_name(e.root), json.dumps(snap, indent=2, ensure_ascii=False) + "\n")
        shards, _ = _load(shard_dir)
        _write(index, render_index(shards, snap["generated"]))
    except OSError as err:
        return f"warning: question index not written ({err.__class__.__name__}: {err})"
    return ""


def read_others(e: "Engine") -> tuple[list[dict[str, Any]], int]:
    """The other repos' shards (this repo's own, by root, left out) and the count of unreadable ones."""
    paths = index_paths(e)
    if paths is None:
        return [], 0
    shards, bad = _load(paths[1])
    mine = _posix(e.root)
    return [s for s in shards if s["root"] != mine], bad


def _is_overdue(e: "Engine", s: dict[str, Any], q: dict[str, Any]) -> bool:
    """Stored overdue, never asked, or the days rule re-applied today: a shard ages between its repo's sessions."""
    last = str(q.get("last_asked") or "")
    if q.get("overdue") or not last:
        return True
    days = s.get("overdue_days")
    days = days if isinstance(days, int) and not isinstance(days, bool) else e.w.ask_overdue_days
    try:
        return (e.today() - dt.date.fromisoformat(last[:10])).days >= days
    except ValueError:
        return False


def overdue_line(e: "Engine") -> str:
    """Orient's one line, or "" when no other repo has an overdue question: a count with repo
    and ids, never question text, cut after ``MAX_IDS`` ids with a pointer to the index."""
    paths = index_paths(e)
    if paths is None:
        return ""
    shards, bad = read_others(e)
    groups = [(s["repo"], [q["id"] for q in s["questions"] if _is_overdue(e, s, q)]) for s in sorted(shards, key=lambda s: (s["repo"], s["root"]))]
    groups = [(r, ids) for r, ids in groups if ids]
    n = sum(len(ids) for _, ids in groups)
    if not n:
        return ""
    left, parts = MAX_IDS, []
    for repo, ids in groups:
        if left <= 0:
            break
        take = ids[:left]
        left -= len(take)
        parts.append(f"{repo} {', '.join(str(i) for i in take)}")
    line = f"also {n} overdue question{'s' if n != 1 else ''} in other repos: {'; '.join(parts)}"
    if n > MAX_IDS:
        line += f" (+{n - MAX_IDS} more: {paths[0]})"
    if bad:
        line += f"; {bad} shards unreadable"
    return line
