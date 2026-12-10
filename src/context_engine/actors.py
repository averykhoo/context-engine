"""Committed actors name the model by a normalized display name (DEC-324, CE-216).

An agent actor is ``<harness>/<model>``. The engine writes the model in one normalized form into
every committed record (op log, ledger, task logs, amendment headers, ``accepted_by``,
``ruled_by``), derived at write time from the model id in ``CE_ACTOR``, never from a table:

1. the model is lowercased; a ``[...]`` suffix and an ``@...`` suffix are dropped; from ``claude-``
   on when the model contains it (drops a provider prefix such as ``us.anthropic.``);
2. it is split on ``-``, ``_`` and ``.``;
3. a leading ``claude`` token is dropped when more tokens follow (a bare ``claude`` stays);
4. a date token (8 digits), a ``v<n>[:<n>]`` token and ``latest`` are dropped (what
   ``commit.model_name`` already drops);
5. runs of 1-2 digit tokens are joined with ``.``, everything else with ``-``.

So ``claude-code/claude-opus-5-5`` commits as ``claude-code/opus-5.5``. The function is idempotent,
and old and new spellings of one model meet in one string, which is how a trial groups them.
``human:``, ``process:``, an actor with no ``/`` and ``owner``-shaped or ``agent (...)`` strings are
returned unchanged. History keeps the ids it was written with; nothing is rewritten.

The exact id the caller gave stays in this clone's uncommitted state (``<private dir>/actors.jsonl``,
``remember_exact``), so a trial can still tell the API ids apart.

Not checked: a non-Claude id whose versioning is not dash-separated digits reads as words; the
exact file is best effort (a race may write a duplicate line, harmless); an ``Engine`` or ``Store``
method called directly (tests, tools) keeps the actor it is given, only ``ops.py::Op.call``
normalizes (the CLI and the MCP server both pass through it); a bare model id with no ``/`` in
free text is never normalized.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

EXACT_FILE = "actors.jsonl"
_AGENT_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._:+-]+$")  # the `<harness>/<model>` shape (store.ACTOR_RE's third branch)
_DROP = re.compile(r"\d{8}|v\d+(:\d+)?|latest")
_NUM = re.compile(r"\d{1,2}")


def model_tokens(model: str, keep_claude: bool = False) -> list[str]:
    """The model's parts after steps 1-4 of the rule; ``keep_claude`` leaves a leading ``claude``."""
    m = re.sub(r"\[[^\]]*\]$", "", model.strip().lower()).split("@")[0]
    m = m[m.index("claude-"):] if "claude-" in m else m
    tokens = [t for t in re.split(r"[-_.]", m) if t]
    if not keep_claude and tokens[:1] == ["claude"] and len(tokens) > 1:
        tokens = tokens[1:]
    return [t for t in tokens if not _DROP.fullmatch(t)]


def committed_model(model: str) -> str:
    """The model's committed form (steps 1-5); the model unchanged when nothing is left of it."""
    tokens = model_tokens(model)
    if not tokens:
        return model
    out: list[str] = []
    num = False  # the last part is a run of digit tokens, to join with `.`
    for t in tokens:
        if _NUM.fullmatch(t) and out and num:
            out[-1] += "." + t
        else:
            out.append(t)
        num = bool(_NUM.fullmatch(t))
    return "-".join(out)


def committed_actor(actor: str) -> str:
    """The actor as it is committed: ``<harness>/<committed_model>`` for an agent, anything else as given."""
    if not _AGENT_RE.match(actor):
        return actor
    harness, model = actor.split("/", 1)
    return f"{harness}/{committed_model(model)}"


def remember_exact(store, session: str, lane: str | None, exact: str, committed: str, at: str = "") -> None:
    """Note the exact id of a normalized actor in ``<private dir>/actors.jsonl``, once per
    (session, lane, exact). Nothing when it was already committed-shaped, or the repo has no
    private directory (a lockfile at the root)."""
    if not exact or exact == committed:
        return
    d = store.private_dir()
    if d is None:
        return
    path = d / EXACT_FILE
    rows = _rows(path)
    if any(r.get("session") == session and r.get("lane") == lane and r.get("exact") == exact for r in rows):
        return
    import datetime as dt
    row = {"at": at or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "session": session, "lane": lane, "actor": committed, "exact": exact}
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    out = []
    for ln in path.read_bytes().decode("utf-8", errors="replace").splitlines():
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if isinstance(o, dict):
            out.append(o)
    return out


def exact_ids(root, config) -> list[dict]:
    """Every (session, lane, exact id, committed actor) row this clone noted, for a trial."""
    return _rows((Path(root) / config.lockfile).parent / EXACT_FILE)
