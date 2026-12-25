"""tools/token_days.py: one reply counts once, on its own day, in its folder and model (CE-380)."""

import json
import os
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "token_days.py"


def _reply(mid: str, when: str, out: int, model: str = "m", cwd: str = "C:\\work\\repo") -> str:
    usage = {"input_tokens": 1, "cache_creation_input_tokens": 2, "cache_read_input_tokens": 3, "output_tokens": out}
    return json.dumps({"type": "assistant", "cwd": cwd, "timestamp": when, "message": {"id": mid, "model": model, "usage": usage}})


def _rows(home: Path) -> list[list]:
    """What the tool prints for the transcripts under ``home``, without the time it ran."""
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
    run = subprocess.run([sys.executable, str(TOOL), "here", "s1"], cwd=home, env=env, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    return [r[1:] for r in json.loads(run.stdout)]


def test_an_agent_worktree_counts_under_its_repos_folder(tmp_path):
    log = tmp_path / ".claude" / "projects" / "p" / "s.jsonl"
    log.parent.mkdir(parents=True)
    dirs = ["/work/repo", "/work/repo/.claude/worktrees/agent-1", "C:\\work\\repo\\.claude\\worktrees\\agent-2\\src", "/work/worktrees/other"]
    log.write_text("\n".join(_reply(str(i), "2026-12-20T10:00:00.000Z", 1, cwd=d) for i, d in enumerate(dirs)) + "\n", encoding="utf-8")
    assert [(r[3], r[5]) for r in _rows(tmp_path)] == [("other", 1), ("repo", 3)]


def test_a_reply_repeated_over_lines_and_files_counts_once_on_its_day(tmp_path):
    main = tmp_path / ".claude" / "projects" / "p" / "s.jsonl"
    sub = main.parent / "s" / "subagents" / "a.jsonl"
    sub.parent.mkdir(parents=True)
    main.write_text("\n".join([
        _reply("a", "2026-12-20T23:59:00.000Z", 5),
        _reply("b", "2026-12-21T00:00:00.000Z", 7),
        _reply("b", "2026-12-21T00:00:01.000Z", 7),
        '{"usage": broken',
    ]) + "\n", encoding="utf-8")
    sub.write_text(_reply("b", "2026-12-21T00:00:01.000Z", 7) + "\n" + _reply("c", "2026-12-22T00:00:00.000Z", 11) + "\n", encoding="utf-8")
    assert _rows(tmp_path) == [
        ["2026-12-20", "here", "s1", "repo", "m", 1, 1, 2, 3, 5],
        ["2026-12-21", "here", "s1", "repo", "m", 1, 1, 2, 3, 7],
        ["2026-12-22", "here", "s1", "repo", "m", 1, 1, 2, 3, 11],
    ]
