"""The Claude Code plugin's hooks that run on an event of the session: `pre-tool-use`, below, and `stop`
(``turn_end``), which commits the owner words that wait when a turn ends (CE-363, FRAMEWORK §5.5 rule 4).

The PreToolUse hook (CE-261, DEC-358, FRAMEWORK §6.6): every subagent, at every
depth, starts as the plugin's default type, `context-engine:worker`, which leaves out the tools only the
top-level session uses.

    python -m context_engine.hook pre-tool-use      (the event on stdin, the answer on stdout)

The plugin's launcher (`plugin/scripts/ce-engine`, mode `pre-tool-use`) runs it with the repo's pinned
engine for every `Agent` (also named `Task`) and `Workflow` call, the session's own and every subagent's:

- an Agent call on the harness's general type (`general-purpose`, `claude`), on an empty one or on none
  is rewritten to start as `context-engine:worker`. Claude Code's `updatedInput` replaces the call's
  input, so every field is copied. No `permissionDecision` is sent: an `allow` would skip the session's
  permission rules and prompts, and the rewrite needs none. It ignores `agent_id`/`agent_type`, so a
  subagent's own call is rewritten the same way, which is what makes it hold at every depth.
- a Workflow call whose script (its `script`, or the file its `scriptPath` names, which wins) holds an
  `agent()` call naming no `agentType` is denied, with a reason that says how to fix it. It never
  answers `allow` for Workflow: that would skip the owner's review of a dynamic workflow. A call with
  only `name` or `resumeFromRunId`, or a `scriptPath` that cannot be read, passes silently. Its reason
  names the default type and the plugin's role types a workflow agent can take.

It always exits 0 and writes one JSON object or nothing: Claude Code blocks a tool call on exit 2, and
the hook must never block on its own failure. It imports only the standard library, since it starts on
every such call (`stop` loads the engine only when words wait). It is not an operation: it writes nothing
and logs nothing.

The Workflow check reads JavaScript with a mask, not a parser: comments and the contents of string
and template literals turn to spaces (so `agent(` in a prompt string does not count, and `agentType`
mentioned in a string does not type a call; a string whose whole content is `agentType`, a quoted
key, is kept), then each `agent(` call's parenthesised arguments must name `agentType`. Its known
limits, accepted (CE-261): a regex literal holding a quote can desynchronise the mask; an `agent()` inside a template's
`${...}` is not seen; an untyped call wrapping a typed one reads as typed; options passed only by a
variable or a spread (`agent(p, opts)`), and a local `function agent(`, are refused (the remedy says to
name `agentType` inline); a workflow `name` is not resolved to its file.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

WORKER = "context-engine:worker"  # the plugin's name and its agent's: a bare `worker` is not found
DEFAULT_TYPES = frozenset({"", "general-purpose", "claude"})
AGENT_TOOLS = frozenset({"Agent", "Task"})
# The plugin's role types a workflow agent can take (FRAMEWORK §6.6), each with only its role's tools; not its
# lead, which needs the Agent tool a workflow agent never gets.
ROLE_TYPES = ("context-engine:reader", "context-engine:builder", "context-engine:verifier", "context-engine:watcher")
REASON = (
    "context-engine: the agent() call on {word} {lines} of this workflow names no agentType, so its agent "
    "would start with every tool of the top-level session, the Remote Control bridge's among them. Name a "
    "type in each call's options, agent(prompt, {{ agentType: '" + WORKER + "' }}): the default, or a role "
    "type with only its role's tools (" + ", ".join(f"'{t}'" for t in ROLE_TYPES) + "), or another type "
    "such as 'Explore'; then run the workflow again."
)

_CALL = re.compile(r"(?<![\w$.])agent\s*\(")
_TYPED = re.compile(r"(?<![\w$])agentType(?![\w$])")


def agent_rewrite(tool_input: dict) -> dict | None:
    """The Agent call's input started as the worker, or None when its type is one to keep."""
    t = tool_input.get("subagent_type")
    if t is None or (isinstance(t, str) and t.strip() in DEFAULT_TYPES):
        return {**tool_input, "subagent_type": WORKER}
    return None


def mask(script: str) -> str:
    """`script` with comments and the contents of its string and template literals turned to spaces,
    the same length and every newline kept, so offsets and line numbers survive. A literal whose whole
    content is `agentType` keeps it."""
    out = list(script)
    n, i = len(script), 0

    def blank(a: int, b: int) -> None:
        for k in range(a, b):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        c = script[i]
        if script.startswith("//", i):
            j = script.find("\n", i)
            j = n if j < 0 else j
            blank(i, j)
            i = j
        elif script.startswith("/*", i):
            j = script.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blank(i, j)
            i = j
        elif c in "'\"`":
            j = i + 1
            while j < n:
                d = script[j]
                if d == "\\":
                    j += 2
                    continue
                if d == c or (d == "\n" and c != "`"):
                    break
                j += 1
            end = min(j, n)  # the closing quote, a newline, or the end of the text
            if script[i + 1:end] != "agentType":
                blank(i + 1, end)
            i = end + 1 if end < n and script[end] == c else end
        else:
            i += 1
    return "".join(out)


def untyped_agent_calls(script: str) -> list[int]:
    """The 1-based line of every `agent(` call whose arguments name no `agentType`, in order."""
    m = mask(script)
    lines = []
    for call in _CALL.finditer(m):
        start = call.end()
        depth, j = 1, start
        while j < len(m) and depth:
            if m[j] == "(":
                depth += 1
            elif m[j] == ")":
                depth -= 1
            j += 1
        args = m[start:j - 1] if depth == 0 else m[start:]
        if not _TYPED.search(args):
            lines.append(m.count("\n", 0, call.start()) + 1)
    return lines


def workflow_script(tool_input: dict, cwd: Path) -> str | None:
    """The workflow's script text: the file `scriptPath` names (relative to `cwd`) when it is given,
    else `script`; None when there is none or the file cannot be read."""
    path = tool_input.get("scriptPath")
    if isinstance(path, str) and path.strip():
        p = Path(path)
        try:
            return (p if p.is_absolute() else cwd / p).read_text(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            return None
    script = tool_input.get("script")
    return script if isinstance(script, str) else None


def _cwd(event: dict, cwd: Path | None) -> Path:
    if cwd is not None:
        return cwd
    c = event.get("cwd")
    if isinstance(c, str) and c and Path(c).is_dir():
        return Path(c)
    return Path.cwd()


def respond(event: dict, cwd: Path | None = None) -> dict | None:
    """The hook's answer to one PreToolUse event, or None for no output."""
    if not isinstance(event, dict) or event.get("hook_event_name") != "PreToolUse":
        return None
    tool, tool_input = event.get("tool_name"), event.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    if tool in AGENT_TOOLS:
        new = agent_rewrite(tool_input)
        if new is None:
            return None
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": new}}
    if tool == "Workflow":
        script = workflow_script(tool_input, _cwd(event, cwd))
        lines = untyped_agent_calls(script) if script else []
        if not lines:
            return None
        reason = REASON.format(word="lines" if len(lines) > 1 else "line", lines=", ".join(map(str, lines)))
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}
    return None


def _may_wait(root: Path) -> bool:
    """Whether an op line that waits may be uncommitted: a cheap look, in the standard library and one git
    process, that spares a turn with none the engine's start (``turn_end`` then asks the engine)."""
    import tomllib

    log = tomllib.loads((root / "context.toml").read_text(encoding="utf-8")).get("engine", {}).get("oplog", "docs/ledger/ops.jsonl")
    path = root / log
    lines = [ln for ln in path.read_text(encoding="utf-8", errors="replace").splitlines() if '"waits": true' in ln] if path.is_file() else []
    if not lines:
        return False
    head = subprocess.run(["git", "show", f"HEAD:./{log}"], cwd=root, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    return head.returncode != 0 or not set(lines) <= set(head.stdout.decode("utf-8", "replace").splitlines())


def turn_end(root: Path) -> dict | None:
    """The end of a turn: commit the owner words that wait, each session's under its own key
    (``store.Store.flush_waiting``, CE-363). None, or a message for the user when some could not be
    committed; never a decision, so it neither blocks the turn's end nor starts another. Words left
    waiting are tried again at the next turn's end, commit, or `session start`."""
    if not _may_wait(root):
        return None
    try:
        from .store import Store

        why = [o.note or "git made no commit" for o in Store(root).flush_waiting() if not o.sha]
    except Exception as exc:
        why = [f"{type(exc).__name__}: {exc}"]
    if not why:
        return None
    return {"systemMessage": f"context-engine: owner words are not committed, and wait in the working tree: {'; '.join(dict.fromkeys(why))}"}


def main(argv: list[str] | None = None) -> int:
    """Always 0: the answer, if any, is the one JSON object on stdout."""
    try:
        mode = sys.argv[1:] if argv is None else argv
        if mode == ["stop"]:
            out = turn_end(Path.cwd())  # the launcher starts it at the project's root
        elif mode == ["pre-tool-use"]:
            out = respond(json.loads(sys.stdin.buffer.read().decode("utf-8")))
        else:
            return 0
        if out is not None:
            sys.stdout.buffer.write(json.dumps(out).encode("ascii"))
            sys.stdout.buffer.flush()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
