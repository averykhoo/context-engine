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

The Workflow check reads JavaScript with a mask, not a parser: comments and the contents of string,
template and regex literals turn to spaces (so `agent(` in a prompt string does not count, and `agentType`
mentioned in a string does not type a call; a string whose whole content is `agentType`, a quoted
key, is kept), then each `agent(` call's parenthesised arguments must name `agentType`. A template is
masked whole, the templates and strings inside its `${...}` too. Its known limits, accepted (CE-261): a
regex literal that follows a `)`, a `}`, `<` or an arithmetic operator is read as a division, so a quote
in it can desynchronise the mask; an `agent()` inside a template's `${...}` is not seen; an untyped call
wrapping a typed one reads as typed; options passed only by a variable or a spread (`agent(p, opts)`),
and a local `function agent(`, are refused (the remedy says to name `agentType` inline); a workflow
`name` is not resolved to its file.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from bisect import bisect_left
from pathlib import Path

WORKER = "context-engine:worker"  # the plugin's name and its agent's: a bare `worker` is not found
LOCK_WAIT = 2.0  # seconds a turn's end waits for the engine lock; provenance: JUDGEMENT, wrong if words often miss a turn's end for it (CE-363)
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

# what a `/` follows when it opens a regex literal and does not divide
_REGEX_AFTER = re.compile(r"(?:^|[(,=:\[!&|?{;>]|(?<![\w$.])(?:return|typeof|case|in|of))$")
_CALL = re.compile(r"(?<![\w$.])agent\s*\(")
_TYPED = re.compile(r"(?<![\w$])agentType(?![\w$])")
_PAREN = re.compile(r"[()]")


def agent_rewrite(tool_input: dict) -> dict | None:
    """The Agent call's input started as the worker, or None when its type is one to keep."""
    t = tool_input.get("subagent_type")
    if t is None or (isinstance(t, str) and t.strip() in DEFAULT_TYPES):
        return {**tool_input, "subagent_type": WORKER}
    return None


def _regex_ends(s: str) -> list[int]:
    """For each offset, the offset after the regex literal whose body goes on there, 0 when none closes on
    that line. One pass from the end, so unclosed literals cost no rescans (CE-385)."""
    n = len(s)
    body, cls = [0] * (n + 2), [0] * (n + 2)  # outside a character class, and inside one, where `/` is text
    for i in range(n - 1, -1, -1):
        c = s[i]
        if c == "\n":
            continue
        if c == "\\":
            if s[i + 1:i + 2] != "\n":
                body[i], cls[i] = body[i + 2], cls[i + 2]
            continue
        body[i] = i + 1 if c == "/" else cls[i + 1] if c == "[" else body[i + 1]
        cls[i] = body[i + 1] if c == "]" else cls[i + 1]
    return body


def _token_end(s: str, i: int, regex: list[int]) -> int:
    """The offset after the comment, string, template or regex literal that starts at `i`; `i` when none
    does. `regex` is `_regex_ends(s)`."""
    c, n = s[i], len(s)
    if c in "'\"":
        j = i + 1
        while j < n and s[j] not in (c, "\n"):
            j += 2 if s[j] == "\\" else 1
        return min(j + (s[j:j + 1] == c), n)
    if c == "`":
        return _template_end(s, i, regex)
    if s.startswith("//", i):
        j = s.find("\n", i)
        return n if j < 0 else j
    if s.startswith("/*", i):
        j = s.find("*/", i + 2)
        return n if j < 0 else j + 2
    if c == "/" and regex[i + 1]:
        k = i
        while k and s[k - 1].isspace():
            k -= 1
        if _REGEX_AFTER.search(s[max(0, k - 7):k]):
            return regex[i + 1]
    return i


def _template_end(s: str, i: int, regex: list[int]) -> int:
    """The offset after the template that opens at `i`. It keeps its own stack, so no depth of nesting
    raises: 0 is a template's text, and 1 or more the open braces of a `${...}`."""
    stack, j, n = [0], i + 1, len(s)
    while j < n and stack:
        c = s[j]
        if stack[-1] == 0:
            if s.startswith("${", j):
                stack.append(1)
                j += 2
            else:
                if c == "`":
                    stack.pop()
                j += 2 if c == "\\" else 1
        elif c == "`":
            stack.append(0)
            j += 1
        elif (end := _token_end(s, j, regex)) > j:
            j = end
        else:
            stack[-1] += {"{": 1, "}": -1}.get(c, 0)
            if stack[-1] == 0:
                stack.pop()
            j += 1
    return min(j, n)


def mask(script: str) -> str:
    """`script` with comments and the contents of its string, template and regex literals turned to
    spaces, the same length and every newline kept, so offsets and line numbers survive. A template is one
    literal up to its own closing backtick, whatever its `${...}` holds. A literal whose whole content is
    `agentType` keeps it."""
    out, i, regex = list(script), 0, _regex_ends(script)
    while i < len(script):
        end = _token_end(script, i, regex)
        if end == i:
            i += 1
            continue
        a, b = i, end
        if script[i] in "'\"`":
            a, b = i + 1, end - (end - i > 1 and script[end - 1] == script[i])
        if script[a:b] != "agentType":
            out[a:b] = ["\n" if x == "\n" else " " for x in script[a:b]]
        i = end
    return "".join(out)


def untyped_agent_calls(script: str) -> list[int]:
    """The 1-based line of every `agent(` call whose arguments name no `agentType`, in order. One pass
    pairs the parentheses and counts the lines, so unclosed or nested calls cost no rescans (CE-388)."""
    m = mask(script)
    close, opened = {}, []  # where each `(` closes; one that never does takes the rest of the script
    for p in _PAREN.finditer(m):
        if p[0] == "(":
            opened.append(p.start())
        elif opened:
            close[opened.pop()] = p.start()
    typed = [t.start() for t in _TYPED.finditer(m)]
    lines, line, seen = [], 1, 0
    for call in _CALL.finditer(m):
        line += m.count("\n", seen, call.start())
        seen = call.start()
        first = bisect_left(typed, call.end())
        if first == len(typed) or typed[first] >= close.get(call.end() - 1, len(m)):
            lines.append(line)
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


def _repo_dir(path: Path) -> Path | None:
    """The git directory every worktree of ``path``'s repository shares, read from its files."""
    for p in (path, *path.parents):
        dot = p / ".git"
        if dot.is_dir():
            return dot.resolve()
        if dot.is_file():
            own = (p / dot.read_text(encoding="utf-8").partition("gitdir:")[2].strip()).resolve()
            common = own / "commondir"
            return (own / common.read_text(encoding="utf-8").strip()).resolve() if common.is_file() else own
    return None


def checkouts(project: Path, event: dict) -> list[Path]:
    """Where a turn's words may wait: the project, and the linked worktree of it that the event's ``cwd``
    is in. Another repository is left alone: it may pin another engine, and the turn was not its own."""
    cwd = event.get("cwd")
    if isinstance(cwd, str) and Path(cwd).is_dir():
        here = Path(cwd).resolve()
        for p in (here, *here.parents):
            if (p / "context.toml").is_file():
                same = p != project.resolve() and (common := _repo_dir(p)) is not None and common == _repo_dir(project.resolve())
                return [project, p] if same else [project]
            if (p / ".git").exists():
                break
    return [project]


def _flush(root: Path) -> list[str]:
    """What the user is told of the words waiting in ``root``: nothing where none waits or all are committed."""
    import tomllib

    try:
        if not _may_wait(root):
            return []
    except tomllib.TOMLDecodeError as exc:
        return [f"context.toml does not parse ({exc}), so owner words may wait uncommitted"]
    try:
        from .lock import LockHeld
        from .store import Store

        store = Store(root)
        store.lock_wait = LOCK_WAIT
        try:
            why = [o.note or "git made no commit" for o in store.flush_waiting() if not o.sha]
        except LockHeld:  # an engine write is running: whoever commits next takes the words
            why = ["another engine process holds the lock"] if store.overdue() else []
    except Exception as exc:
        why = [f"{type(exc).__name__}: {exc}"]
    return [f"owner words are not committed, and wait in the working tree: {'; '.join(dict.fromkeys(why))}"] if why else []


def turn_end(*roots: Path) -> dict | None:
    """The end of a turn: commit the owner words that wait in each of ``roots``, each session's under its
    own key (``store.Store.flush_waiting``, CE-363). None, or a message for the user when some could not
    be committed (Claude Code shows it at `Stop` and drops it at the two others); never a decision, so it neither blocks
    the turn's end nor starts another. Words left waiting are tried again at the next turn's end, commit or
    `session start`, and orient shows them."""
    said = [line for root in roots for line in _flush(root)]
    return {"systemMessage": f"context-engine: {'; '.join(dict.fromkeys(said))}"} if said else None


def main(argv: list[str] | None = None) -> int:
    """Always 0: the answer, if any, is the one JSON object on stdout."""
    try:
        mode = sys.argv[1:] if argv is None else argv
        if mode == ["stop"]:
            project = Path.cwd()  # the launcher starts it at the project's root
            try:
                event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
                roots = checkouts(project, event if isinstance(event, dict) else {})
            except (ValueError, OSError):
                roots = [project]
            out = turn_end(*roots)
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
