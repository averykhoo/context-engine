"""The MCP server: one tool per operation in ``ops.OPS``, over stdio (FRAMEWORK §8.0.2, CE-3).

``python -m context_engine.mcp [--root DIR]``; the root defaults to the working directory,
which Claude Code sets to the project it started in. Agents see the tools as
``mcp__context-engine__<name>``.

Each tool runs its operation with ``ops.Op.call``, as the CLI does (AC-18): the same function
and, for a write, the same commit (FRAMEWORK §5.5 rule 4). This module only adds the caller and
caps the reads. A write returns its one-line reply; a read longer than
``read_max_bytes`` is cut at a line and says where the rest is (AC-19). A refusal comes back as
a tool error carrying its remedy.

**The caller.** A server process is not a framework session (§8.0.2): it can outlive a
``/clear``. ``session_start`` remembers the key it minted and the actor it was given, and every
later tool uses them unless it is passed ``session`` or ``actor`` itself (a subagent passes its
own ``actor``). Before any ``session_start``, ``CE_SESSION`` and ``CE_ACTOR`` are the fallback.
A subagent also passes ``agent``, its lane (CE-126, DEC-84: the task id it works on), on every
write it makes: it is per call and never remembered, and the server never reads ``CE_AGENT``,
since one server process serves the coordinator and every subagent, so a remembered lane would
label the coordinator's later writes. The session's start, close, pause and pause record take
no ``agent`` (``ops.COORDINATOR_ONLY``).

**The mark** (CE-177, DEC-155). Every tool call that reaches an ``Engine`` first runs
``Engine.mark_mcp``, which writes ``mcp-seen`` in the lockfile's directory once, before the op
runs, so a refused call marks the clone too; orient names the registration step until it exists.
``init`` targets a bare path, so it writes no mark.

Deliberately not here: the ``hk_`` operation FRAMEWORK §8.0.2 names that is not built
(``hk.ratchet``: no ratcheting floor exists until G-V2's; CE-168), and any judgement: a tool
carries out what the caller decided.
"""

from __future__ import annotations

import argparse
import inspect
import os
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import ops
from .errors import Refusal
from .working import Engine

NAME = "context-engine"  # DEC-15
INSTRUCTIONS = (
    "Records and working state for this repo. Start every session with session_start(actor=...), "
    "then orient. Writes return one line; reads are capped and say where the rest is. "
    # DEC-30: asking for a permission is procedure, so it may come from here; a grant may not
    "When a task would go better as a multi-agent workflow and your instructions do not already "
    "approve one, ask the owner to opt in by typing \"ultracode\" (the keyword counts only when "
    "the owner types it)."
)


MEASURED = frozenset({"session_start", "session_close", "session_pause"})  # the calls that need the Claude session
TOOL_USE = "claudecode/toolUseId"  # the `_meta` key Claude Code puts on each tools/call


def cap(text: str, limit: int, rest: str) -> str:
    """``text`` if it fits in ``limit`` bytes, else whole lines up to it plus where the rest is."""
    if len(text.encode()) <= limit:
        return text
    lines = text.splitlines(keepends=True)
    note = f"\n[cut at {limit} bytes, {{shown}} of {len(lines)} lines; the rest: {rest}]"
    budget = limit - len(note.encode()) - 8  # room for the line count
    keep, size = [], 0
    for line in lines:
        if size + len(line.encode()) > budget:
            break
        keep.append(line)
        size += len(line.encode())
    return "".join(keep).rstrip("\n") + note.format(shown=len(keep))


def _caller_params(o: ops.Op) -> list[inspect.Parameter]:
    kw = inspect.Parameter.KEYWORD_ONLY
    extra = [inspect.Parameter("session", kw, default=None, annotation=str | None)] if o.name != "session_start" else []
    if o.write:
        actor = inspect.Parameter("actor", kw, default=None, annotation=str | None)
        extra.append(actor)
        if o.name not in ops.COORDINATOR_ONLY:  # a subagent's lane, per call (CE-126)
            extra.append(inspect.Parameter("agent", kw, default=None, annotation=str | None))
    return extra


def make_tool(o: ops.Op, root: Path, state: ops.Caller):
    """A function with the operation's own parameters plus ``session``/``actor`` (and a write's
    ``agent``), for the SDK to build the tool's schema from."""

    measured = o.name in MEASURED

    def tool(**kw: Any) -> str:
        # the lane is this call's alone: never from `state`, never remembered (CE-126)
        c = ops.Caller(kw.pop("session", None) or state.session, kw.pop("actor", None) or state.actor, kw.pop("agent", None))
        if measured:  # CE-392: the server's own session id is stale after `/clear`; the call's tool-use id is not
            ctx = kw.pop("ctx", None)  # absent when the function is called directly, with no request
            meta = (ctx.request_context.meta if ctx else None) or {}
            c.tool_use = str(meta.get(TOOL_USE) or "")
        try:
            e = o.target(root)  # an Engine, or for `init` the bare root: there may be no context.toml yet
            if isinstance(e, Engine):
                e.mark_mcp()  # CE-177: before the op, so a refused call marks the clone too; never raises
            _, text = o.call(e, c, **kw)  # as the CLI does: the same function, and for a write the same commit
        except Refusal as r:
            raise ToolError(str(r)) from r  # the SDK passes a ToolError's text, remedy and all, to the agent
        if o.name == "session_start":
            state.session, state.actor = c.session, c.actor
        return text if o.write or o.name == "orient" else cap(text, e.w.read_max_bytes, o.rest)

    params = [p.replace(kind=inspect.Parameter.KEYWORD_ONLY) for p in o.params] + _caller_params(o)
    if measured:  # a Context parameter is the SDK's to fill and stays out of the tool's schema
        params.append(inspect.Parameter("ctx", inspect.Parameter.KEYWORD_ONLY, annotation=Context))
    tool.__signature__ = inspect.Signature(params, return_annotation=str)
    tool.__annotations__ = {p.name: p.annotation for p in params} | {"return": str}
    tool.__name__ = o.name
    tool.__doc__ = o.fn.__doc__
    return tool


def server(root: Path | str = ".") -> MCPServer:
    root = Path(root).resolve()
    state = ops.Caller(os.environ.get("CE_SESSION"), os.environ.get("CE_ACTOR"))
    s = MCPServer(name=NAME, instructions=INSTRUCTIONS)
    for o in ops.OPS.values():
        if not o.mcp:
            continue  # CLI only (gate runs, FRAMEWORK §8.0.2)
        s.add_tool(make_tool(o, root, state), name=o.name)
    return s


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="python -m context_engine.mcp")
    ap.add_argument("--root", default=".", help="the repo root (default: the working directory)")
    server(ap.parse_args(argv).root).run("stdio")


if __name__ == "__main__":
    main()
