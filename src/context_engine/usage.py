"""Counts of one session's window, read from Claude Code's transcripts, for a close's `close.stats` (CE-392).

Counts only: no prompt, path, agent name of a user's own, or Claude session id leaves this module. What cannot
be read is null or `unmeasured`, never 0, and nothing here raises to the caller. The format is Claude Code's own."""

from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import time
from importlib import metadata
from pathlib import Path

from .config import claude_home

ID_OK = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,127}")  # a session or tool-use id safe to put in a glob
# a full match only: a gateway's alias can hold an account or team name (CE-392)
MODEL = re.compile(r"claude-(?:\d{1,2}-){0,2}(?:opus|sonnet|haiku|fable|mythos)(?:-\d{1,2}){0,2}(?:-20\d{6})?")
VERSION = re.compile(r"\d+(?:\.\d+){1,3}(?:-[a-z]+(?:\.\d+)?)?")
COUNTS = ("input", "cache_write_5m", "cache_write_1h", "cache_read", "output")
MARKS = ('"type":"assistant"', '"type":"user"', '"compact_boundary"', '"queued_command"', '"type":"derived-from"')
LAUNCHERS = ("Agent", "Task", "Workflow")  # the tools that start subagents
HANDBACKS = ("StructuredOutput", "SubagentHandback")
REFUSED = re.compile(r"refused: .*Remedy: ", re.DOTALL)
IDLE = 300  # a gap between transcript lines counts as at most this many seconds of activity
RECENT = 600  # over MCP, only a transcript changed this recently can hold the call being made


# -- finding the transcripts ---------------------------------------------------------------


def _pick(found: list[Path], root: Path) -> tuple[Path | None, str]:
    """The one file of ``found``, else the one in the project folder named after ``root``, else why not."""
    if len(found) > 1:
        folder = re.sub(r"[^A-Za-z0-9]", "-", str(root))
        found = [p for p in found if p.parent.name == folder] or found
    if len(found) == 1:
        return found[0], ""
    return None, "two-transcripts" if found else "no-transcript"


def locate(root: Path, sid: str) -> tuple[Path | None, str]:
    """The main transcript of Claude session ``sid``, or the reason there is none."""
    if not ID_OK.fullmatch(sid or ""):
        return None, "no-session-id"
    return _pick(sorted(claude_home().glob(f"projects/*/{sid}.jsonl")), root)


def _holds(path: Path, tool_use: str) -> bool:
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if tool_use not in line:
                continue
            try:
                d = json.loads(line)
                if d["type"] == "assistant" and any(c.get("type") == "tool_use" and c.get("id") == tool_use for c in d["message"]["content"]):
                    return True
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return False


def find(root: Path, tool_use: str | None = None) -> tuple[Path | None, str]:
    """This call's main transcript, or the reason. From the CLI (``tool_use`` None) it is the one
    CLAUDE_CODE_SESSION_ID names. Over MCP that variable is stale after `/clear`, so only a recent transcript
    holding the call's own tool-use id counts; the variable's file is merely tried first."""
    own = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    try:
        if tool_use is None:
            return locate(root, own)
        if not ID_OK.fullmatch(tool_use):
            return None, "no-session-id"
        since = time.time() - RECENT
        likely, _ = locate(root, own)
        if likely and likely.stat().st_mtime >= since and _holds(likely, tool_use):
            return likely, ""
        found = [p for p in sorted(claude_home().glob("projects/*/*.jsonl")) if p.stat().st_mtime >= since and _holds(p, tool_use)]
        path, why = _pick(found, root)
        return path, "no-session-id" if why == "no-transcript" else why
    except OSError:
        return None, "unreadable"


def remember(private: Path | None, key: str, sid: str) -> None:
    """Add Claude session ``sid`` to engine session ``key``'s untracked list, so a close reads the
    transcripts from before a `/clear`. Best effort: never raises."""
    if private is None or not ID_OK.fullmatch(sid or ""):
        return
    try:
        if sid not in remembered(private, key):
            (private / "sessions").mkdir(parents=True, exist_ok=True)
            with open(private / "sessions" / key, "a", encoding="utf-8", newline="\n") as f:
                f.write(sid + "\n")
    except OSError:
        pass


def remembered(private: Path | None, key: str) -> list[str]:
    try:
        return list(dict.fromkeys((private / "sessions" / key).read_text(encoding="utf-8").split())) if private else []
    except (OSError, ValueError):
        return []


# -- reading one file ----------------------------------------------------------------------


def _stamp(text: str) -> float:
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def _read(path: Path) -> tuple[list[tuple[float, dict]], list[str], bool]:
    """``(records with their time, the sessions this one was `/clear`ed from, torn)``. A broken last
    line is one still being written; a broken line with more after it makes the count ``torn``."""
    records, cleared, broken, torn = [], [], False, False
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if not any(m in line for m in MARKS):
                continue
            try:
                d = json.loads(line)
            except ValueError:
                broken = True
                continue
            torn, broken = torn or broken, False
            if d.get("type") == "derived-from":
                cleared += [s["id"] for s in d["sessions"] if s.get("via") == "clear" and s["id"] != path.stem]
            elif d.get("timestamp"):
                records.append((_stamp(d["timestamp"]), d))
    return records, list(dict.fromkeys(cleared)), torn


def _clear_start(records: list[tuple[float, dict]]) -> bool:
    return any(d.get("type") == "user" and str((d.get("message") or {}).get("content", "")).startswith("<command-name>/clear</command-name>") for _, d in records[:5])


def _mains(root: Path, paths: list[Path], start: float, end: float) -> tuple[list[tuple[Path, list]], bool]:
    """The given main transcripts plus every one they were `/clear`ed from inside the window, and whether
    one is known or possibly missing."""
    queue, seen, out, short = list(paths), set(), [], False
    while queue:
        path = queue.pop(0)
        if path.stem in seen:
            continue
        seen.add(path.stem)
        records, cleared, torn = _read(path)
        short = short or torn
        out.append((path, records))
        if not records or min(t for t, _ in records) <= start:
            continue
        short = short or (not cleared and _clear_start(records))
        for sid in cleared:
            before = path.parent / f"{sid}.jsonl" if ID_OK.fullmatch(sid) else None
            if not (before and before.is_file()):
                before, _ = locate(root, sid)
            if before:
                queue.append(before)
            else:
                short = True
    return out, short or _left_behind(seen, {p.parent for p, _ in out}, start, end)


def _left_behind(seen: set[str], folders: set[Path], start: float, end: float) -> bool:
    """Whether a transcript not read was `/clear`ed, inside the window, from one that was."""
    for folder in folders:
        for path in folder.glob("*.jsonl"):
            if path.stem in seen or path.stat().st_mtime < start:
                continue
            after, when = False, None
            with open(path, encoding="utf-8", errors="replace") as f:
                for line, _ in zip(f, range(40)):
                    try:
                        d = json.loads(line)
                        if d.get("type") == "derived-from":
                            after = after or any(s.get("via") == "clear" and s.get("id") in seen for s in d["sessions"])
                        elif when is None and d.get("timestamp"):
                            when = _stamp(d["timestamp"])
                    except (ValueError, KeyError, TypeError, AttributeError):
                        continue
            if after and when is not None and start <= when <= end:
                return True
    return False


# -- counting ------------------------------------------------------------------------------


def _n(v) -> int | None:
    return v if type(v) is int and v >= 0 else None


def _add(a: int | None, b: int | None) -> int | None:
    return None if a is None or b is None else a + b


def _usage(u: dict) -> tuple[dict, int | None]:
    """``(one reply's counts, its context size)``; a count the line does not carry is None."""
    total, split = _n(u.get("cache_creation_input_tokens")), u.get("cache_creation")
    if isinstance(split, dict):
        five, hour = _n(split.get("ephemeral_5m_input_tokens")), _n(split.get("ephemeral_1h_input_tokens"))
    else:
        five = hour = 0 if total == 0 else None
    c = {"input": _n(u.get("input_tokens")), "cache_write_5m": five, "cache_write_1h": hour,
         "cache_read": _n(u.get("cache_read_input_tokens")), "output": _n(u.get("output_tokens"))}
    return c, _add(_add(c["input"], total), c["cache_read"])


def _calls(records: list, seen: set[str]) -> list[dict]:
    """One entry per message id not already in ``seen``: its first line's time (so it falls in one
    window only) and its last line's usage. A synthetic reply is no call."""
    found: dict[str, dict] = {}
    for t, d in records:
        if d.get("type") != "assistant" or d["message"].get("model") == "<synthetic>":
            continue
        m = d["message"]
        mid, model = m["id"], m["model"]
        if mid in seen:
            continue
        counts, size = _usage(m["usage"])
        model = model if MODEL.fullmatch(model) else "other"
        found.setdefault(mid, {"t": t})
        found[mid].update(model=model, counts=counts, context=size)
    seen.update(found)
    return list(found.values())


def _total(calls: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for c in calls:
        q = out.setdefault(c["model"], {"calls": 0, **{k: 0 for k in COUNTS}})
        q["calls"] += 1
        for k in COUNTS:
            q[k] = _add(q[k], c["counts"][k])
    return out


def _results(records: list) -> list[tuple[str, dict]]:
    out = []
    for _, d in records:
        content = d["message"].get("content") if d.get("type") == "user" else None
        out += [(x["tool_use_id"], x) for x in content if x.get("type") == "tool_result"] if isinstance(content, list) else []
    return out


def _finished(meta: dict, records: list) -> bool:
    """Whether an agent is done: its meta says so, its last reply ended its turn, or its last line
    answers the call that hands its result back."""
    if meta.get("finished") is True:
        return True
    turns = [d for _, d in records if d.get("type") in ("assistant", "user")]
    if not turns:
        return False
    if turns[-1]["type"] == "assistant":
        return turns[-1]["message"].get("stop_reason") == "end_turn"
    handed = {c.get("id") for d in turns if d["type"] == "assistant" for c in d["message"].get("content") or () if c.get("type") == "tool_use" and c.get("name") in HANDBACKS}
    return any(rid in handed for rid, _ in _results([(0.0, turns[-1])]))


def _meta(path: Path) -> dict:
    try:
        meta = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))
        return meta if isinstance(meta, dict) else {}
    except (OSError, ValueError):
        return {}


def _kind(meta: dict) -> str:
    """An agent's type, kept only for this engine's own and Claude Code's built-ins: a user's own
    agent name can say what they work on."""
    name = meta.get("agentType")
    ok = isinstance(name, str) and (name.startswith("context-engine:") or meta.get("isBuiltIn") is True)
    return name if ok else "other"


def _launched(records: list) -> tuple[set[str], int]:
    """What ``records`` say was started: the agent and workflow-run ids their tool results name, and how many
    launches name none (no answer yet, or one of another shape). A launch that failed started nothing."""
    named, answered = set(), set()
    for _, d in records:
        said = d.get("toolUseResult") if d.get("type") == "user" else None
        ids = {said[k] for k in ("agentId", "runId") if isinstance(said.get(k), str)} if isinstance(said, dict) else set()
        named |= ids
        answered |= {rid for rid, x in _results([(0.0, d)]) if ids or x.get("is_error")}
    calls = {c.get("id") for _, d in records if d.get("type") == "assistant" for c in d["message"].get("content") or ()
             if c.get("type") == "tool_use" and c.get("name") in LAUNCHERS}
    return named, len(calls - answered)


def _answered(run: Path) -> set[str] | None:
    """The agents a workflow run's journal holds a result of, else None when it cannot be read. One only
    started is left out: it can have been stopped before it had a transcript."""
    done, started = set(), False
    try:
        with open(run / "journal.jsonl", encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:  # a line still being written
                    continue
                started = started or d.get("type") == "started"
                done |= {d["agentId"]} if d.get("type") == "result" else set()
    except (OSError, KeyError, TypeError, AttributeError):
        return None
    return done if started else None


def _unread(records: list) -> bool:
    """Whether an agent's transcript holds no reply that is recognized though it must have had one. Only one
    just started has none: every line that is recognized is then its task, and no tool answered it."""
    if any(d.get("type") == "assistant" for _, d in records):
        return False
    return not records or any(d.get("type") != "user" for _, d in records) or bool(_results(records))


def _count(root: Path, paths: list[Path], start: float, end: float, lost: bool) -> tuple[dict, str | None]:
    inside = lambda records: [(t, d) for t, d in records if start <= t <= end]  # noqa: E731
    mains, short = _mains(root, paths, start, end)
    mains.sort(key=lambda m: min((t for t, _ in m[1]), default=end))
    earliest = min((t for _, records in mains for t, _ in records), default=None)
    seen: set[str] = set()
    main_calls, lines, fresh, measured = [], [], {}, set()
    for path, records in mains:
        calls = _calls(records, seen)
        fresh.update({id(c): not any(o["t"] < start for o in calls) for c in calls})
        main_calls += [c for c in calls if start <= c["t"] <= end]
        if here := inside(records):
            measured.add(path.stem)
        lines += here
    main_calls.sort(key=lambda c: c["t"])

    agents = []  # (meta, lines in the window, calls in the window, finished)
    there, unclaimed, heard = set(), [], False  # the ids of the agents and runs found; those of each agent counted; whether one's replies were read
    runs: set[Path] = set()  # the workflow runs at work since the start
    for path, _ in mains:
        runs |= {j.parent for j in (path.with_suffix("") / "subagents").rglob("journal.jsonl") if j.stat().st_mtime >= start}
        for f in sorted((path.with_suffix("") / "subagents").rglob("agent-*.jsonl")):
            ids = {f.stem.removeprefix("agent-"), f.parent.name}
            if f.stat().st_mtime < start:
                there |= ids
                continue
            records, _cleared, torn = _read(f)
            short = short or torn or _unread(records)
            there |= ids if records else set()
            runs |= {f.parent} if f.parent.parent.name == "workflows" else set()
            replies = _calls(records, seen)
            calls = [c for c in replies if start <= c["t"] <= end]
            if here := inside(records):
                measured.add(path.stem)
                meta = _meta(f)
                agents.append((meta, here, calls, _finished(meta, records)))
                unclaimed.append(ids)
                heard = heard or bool(replies)
    agent_calls = [c for _, _, calls, _ in agents for c in calls]
    if not main_calls and not agent_calls:  # `unreadable` only when no reply was found in the whole transcript
        return {"unmeasured": "no-calls" if fresh else "unreadable"}, None
    everything = lines + [x for _, here, _, _ in agents for x in here]
    named, unnamed = _launched(everything)
    journals = [_answered(run) for run in runs]
    short = short or None in journals  # which agents that run had cannot be told
    named = named.union(*(j for j in journals if j))
    # an agent the lines or a run's journal name with no transcript found, or more unnamed launches than agents left to be them
    missing = bool(named - there) or unnamed > sum(not ids & named for ids in unclaimed)
    main_read = bool(main_calls or (fresh and not lines))  # lines but no reply: the replies were not recognized
    agents_read = bool(agent_calls or not missing and (heard or not agents))
    short = short or missing or not main_read or not agents_read

    by: collections.Counter = collections.Counter()
    events, top = [], None
    for meta, here, calls, _ in agents:
        kind = _kind(meta)
        model = collections.Counter(c["model"] for c in calls).most_common(1)[0][0] if calls else None
        depth = _n(meta.get("spawnDepth"))
        by[kind, model, depth] += 1
        events += [(min(t for t, _ in here), 1), (max(t for t, _ in here), -1)]
        if not calls:
            continue
        sums = {k: 0 for k in COUNTS}
        for c in calls:
            sums = {k: _add(sums[k], c["counts"][k]) for k in COUNTS}
        size = sum(v or 0 for v in sums.values())
        if top is None or size > top[0]:
            top = (size, {"type": kind, "model": model, "calls": len(calls), **sums})
    running = peak = 0
    for _, step in sorted(events):
        running += step
        peak = max(peak, running)

    errors = {rid: bool(REFUSED.search(json.dumps(x.get("content"), ensure_ascii=False))) for rid, x in _results(everything) if x.get("is_error")}
    compacted = {d.get("uuid") or t: (d.get("compactMetadata") or {}).get("preTokens") for t, d in lines if d.get("subtype") == "compact_boundary"}
    owner = {d.get("uuid") or t for t, d in lines
             if (((d.get("attachment") or {}).get("type") == "queued_command" and (d["attachment"].get("origin") or {}).get("kind") == "human")
                 or (d.get("type") == "user" and (d.get("origin") or {}).get("kind") == "human"))}
    # with no line saying who sent it anywhere, no owner message found is not none sent
    origins = any((d.get("origin") or (d.get("attachment") or {}).get("origin")) for _, records in mains for _, d in records)
    sizes = [c["context"] for c in main_calls] + list(compacted.values())
    times = sorted(t for t, _ in everything)
    first = main_calls[0] if main_calls else None
    version = max(((t, d["version"]) for t, d in everything if d.get("version")), default=(0, None), key=lambda v: v[0])[1]
    return {
        "main": _total(main_calls) if main_read else None,
        "agents": _total(agent_calls) if agents_read else None,
        "context": {"start": first["context"] if first else None, "fresh": fresh[id(first)] if first else None,
                    "peak": max(sizes) if sizes and all(_n(s) is not None for s in sizes) else None, "compactions": len(compacted) if main_read else None},
        "fan_out": {"n": len(agents), "by": [{"type": k, "model": m, "depth": d, "n": n} for (k, m, d), n in sorted(by.items(), key=str)], "peak": peak,
                    "unfinished": sum(not done for *_, done in agents), "top": top[1] if top else None} if agents or agents_read else None,
        # over both threads, so with one of them unread they are not measured either
        "errors": {"tool": sum(not r for r in errors.values()), "refused": sum(errors.values())} if main_read and agents_read else None,
        "minutes": {"open": round((end - start) / 60), "active": round(sum(min(b - a, IDLE) for a, b in zip(times, times[1:])) / 60) if main_read and agents_read else None},
        "owner_messages": len(owner) if origins else None,
        "transcripts": len(measured),
        "partial": bool(lost or short or earliest is None or earliest > start),
    }, version if isinstance(version, str) and VERSION.fullmatch(version) else None


def _k(n: int | None) -> str:
    """A token count as a person reads it: `144k`, `6.3M`; `?` when it was not measured."""
    return "?" if n is None else f"{n / 1e6:.1f}M" if n >= 999_500 else f"{n / 1e3:.0f}k" if n >= 1000 else str(n)


def used(stats: dict) -> str:
    """``stats`` in one line for the ledger entry: the tokens and calls of the main thread and of the
    agents, and the context's start and peak. A count that was not measured shows as `?`, never 0."""
    if why := stats.get("unmeasured"):
        return f"not measured ({why})"
    said = []
    for part in ("main", "agents"):
        tokens: int | None = 0
        for q in (stats[part] or {}).values():
            for k in COUNTS:
                tokens = _add(tokens, q[k])
        said.append((_k(tokens), sum(q["calls"] for q in (stats[part] or {}).values())))
    (main, calls), (agents, theirs) = said
    fan_out, context = stats["fan_out"], stats["context"]
    n = fan_out["n"] if fan_out else 0
    out = "main not measured" if stats["main"] is None else f"main {main} tokens in {calls} call{'s' if calls != 1 else ''}"
    if stats["agents"] is None:
        out += f"; {n} agent{'s' if n != 1 else ''} not measured" if n else "; agents not measured"
    else:
        out += f"; {n} agent{'s' if n != 1 else ''} {agents} in {theirs}" if n else "; no agents"
    out += f"; context {_k(context['start'])} to {_k(context['peak'])}" if calls else ""
    return out + ("; partial: not all of the session was found or read" if stats["partial"] else "")


def engine_commit() -> str | None:
    """The commit pip installed the running engine from, else None (an editable or index install).
    Only ``vcs_info.commit_id``: the file's `url` can hold a private path or a token."""
    try:
        dist = metadata.distribution("context-engine")
        if Path(dist.locate_file("context_engine")).resolve() != Path(__file__).resolve().parent:
            return None
        sha = json.loads(dist.read_text("direct_url.json"))["vcs_info"]["commit_id"]
        return sha if re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", sha) else None
    except Exception:
        return None


def measure(root: Path, paths: list[Path], start: float, end: float, lost: bool = False) -> tuple[dict, str | None]:
    """``(stats, Claude Code version)`` for the window ``start`` to ``end`` of the main transcripts
    ``paths`` and their subagents'. ``lost``: a transcript of this session is known to be missing."""
    try:
        return _count(Path(root), paths, start, end, lost)
    except Exception:  # an undocumented format: whatever breaks, the close goes on
        return {"unmeasured": "unreadable"}, None


def session(root: Path, private: Path | None, key: str, start: float | None, end: float, tool_use: str | None) -> tuple[dict, str | None]:
    """Engine session ``key``'s ``(stats, Claude Code version)``: this call's transcript and those
    remembered for the key."""
    try:
        current, why = find(Path(root), tool_use)
        if current is None:
            return {"unmeasured": why}, None
        if start is None:
            return {"unmeasured": "unreadable"}, None
        paths, lost = [current], False
        for sid in remembered(private, key):
            if sid != current.stem:
                path, _ = locate(Path(root), sid)
                paths, lost = paths + ([path] if path else []), lost or path is None
        return measure(root, paths, start, end, lost)
    except Exception:
        return {"unmeasured": "unreadable"}, None
