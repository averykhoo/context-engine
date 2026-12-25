"""tools/token_weeks.py: one reply counts once, in its own week, folder and model (CE-380)."""

import json
import os
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "token_weeks.py"


def _reply(mid: str, when: str, out: int, model: str = "m") -> str:
    usage = {"input_tokens": 1, "cache_creation_input_tokens": 2, "cache_read_input_tokens": 3, "output_tokens": out}
    return json.dumps({"type": "assistant", "cwd": "C:\\work\\repo", "timestamp": when, "message": {"id": mid, "model": model, "usage": usage}})


def test_a_reply_repeated_over_lines_and_files_counts_once_in_its_week(tmp_path):
    main = tmp_path / ".claude" / "projects" / "p" / "s.jsonl"
    sub = main.parent / "s" / "subagents" / "a.jsonl"
    sub.parent.mkdir(parents=True)
    main.write_text("\n".join([
        _reply("a", "2026-12-20T23:59:00.000Z", 5),  # a Sunday
        _reply("b", "2026-12-21T00:00:00.000Z", 7),
        _reply("b", "2026-12-21T00:00:01.000Z", 7),
        '{"usage": broken',
    ]) + "\n", encoding="utf-8")
    sub.write_text(_reply("b", "2026-12-21T00:00:01.000Z", 7) + "\n" + _reply("c", "2026-12-22T00:00:00.000Z", 11) + "\n", encoding="utf-8")
    env = {**os.environ, "HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}
    run = subprocess.run([sys.executable, str(TOOL)], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    assert run.stdout.splitlines()[1:] == ["2026-12-14,repo,m,1,1,2,3,5", "2026-12-21,repo,m,2,2,4,6,18"]
