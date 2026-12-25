"""Tokens per week, folder and model from this machine's Claude Code transcripts, as CSV (CE-380).

Read-only and stdlib only, so it can be pasted into a session on another machine. A transcript repeats one
reply's usage over several lines, so each message id counts once. It sees only transcripts still on disk.
"""
import json, pathlib, collections, datetime as dt
seen = {}
for f in (pathlib.Path.home() / ".claude" / "projects").rglob("*.jsonl"):
    for line in open(f, encoding="utf-8", errors="replace"):
        if '"usage"' not in line: continue
        try: d = json.loads(line)
        except ValueError: continue
        m = d.get("message")
        if d.get("type") != "assistant" or not isinstance(m, dict) or not m.get("id"): continue
        repo = pathlib.PurePath((d.get("cwd") or "?").replace("\\", "/")).name
        day = dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).date()
        seen[m["id"]] = (str(day - dt.timedelta(days=day.weekday())), repo, m.get("model"), m.get("usage") or {})
t = collections.defaultdict(lambda: [0] * 5)
for week, repo, model, u in seen.values():
    r = t[week, repo, model]; r[0] += 1
    for i, k in enumerate(("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"), 1): r[i] += u.get(k) or 0
print("week(Mon UTC),folder,model,replies,input,cache_write,cache_read,output")
for k in sorted(t): print(*k, *t[k], sep=",")
