"""Tokens per day, folder and model from this machine's Claude Code transcripts, as rows for the owner's sheet (CE-380).

    python -I tools/token_days.py "<where: a hostname, or cloud: <title>>" "<session id, or all sessions>"

Read-only and stdlib only, so it can be pasted into a session elsewhere. A transcript repeats one reply's
usage over several lines, so each message id counts once; an agent
worktree counts under its repo's folder. It sees only transcripts still on disk.
"""
import sys, json, pathlib, collections, datetime as dt
where, session = sys.argv[1:3]
seen = {}
for f in (pathlib.Path.home() / ".claude" / "projects").rglob("*.jsonl"):
    for line in open(f, encoding="utf-8", errors="replace"):
        if '"usage"' not in line: continue
        try: d = json.loads(line)
        except ValueError: continue
        m = d.get("message")
        if d.get("type") != "assistant" or not isinstance(m, dict) or not m.get("id"): continue
        folder = pathlib.PurePath((d.get("cwd") or "?").replace("\\", "/").split("/.claude/worktrees/")[0]).name
        seen[m["id"]] = (d["timestamp"][:10], folder, m.get("model") or "?", m.get("usage") or {})
t = collections.defaultdict(lambda: [0] * 5)
for day, folder, model, u in seen.values():
    r = t[day, folder, model]; r[0] += 1
    for i, k in enumerate(("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"), 1): r[i] += u.get(k) or 0
now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
print(json.dumps([[now, day, where, session, folder, model, *v] for (day, folder, model), v in sorted(t.items()) if model != "<synthetic>"]))
