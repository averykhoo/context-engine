"""The Claude Code plugin (CE-77): procedures as skills that point at their runbook sections, and
the SessionStart hook and MCP server run with each repo's own pinned engine through one launcher
(docs/evidence/plugin-design-2026-10-14.md).

The hook and the server are run here exactly as the manifests say, placeholders filled in, so a
test that passes has run the plugin's own command line, not a copy of it."""

import asyncio
import io
import json
import os
import re
import subprocess
import sys
import sysconfig
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from mcp import Client, StdioServerParameters
from ruamel.yaml import YAML

import context_engine
from context_engine import bootstrap as B
from context_engine import hook
from context_engine import ops
from context_engine.lock import FileLock

from conftest import _toml
from test_mcp import text
from test_working import CONFIG, LEDGER, NOTE

REPO = Path(__file__).resolve().parents[1]
PLUGIN = REPO / "plugin"
LAUNCHER = PLUGIN / "scripts" / "ce-engine"
KIT = REPO / "src" / "context_engine" / "kit"
SRC = os.path.dirname(os.path.dirname(context_engine.__file__))  # the code under test, not an install
# Where a skill's `Runbook:` path is read in the engine repo: a target repo's runbooks are copies
# of the kit's, and the kit README is the installed engine's.
POINTER_ROOTS = {"docs/runbooks/": KIT / "docs" / "runbooks", "kit/": KIT}
RUNBOOK_RE = re.compile(r"^Runbook: `(?P<path>[^`]+)` § (?P<section>.+?)\s*$", re.MULTILINE)
# Frontmatter keys Claude Code reads in a SKILL.md (docs/evidence/claude-code-plugins-2026-10-14.md);
# it ignores any other silently, so a typo would pass unnoticed without this list.
SKILL_KEYS = {"name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation", "user-invocable", "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent", "background", "hooks", "paths", "shell", "metadata", "license", "compatibility"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# procedures.md sections that are not a procedure a skill starts: the map, and session start (the
# hook and the contract carry it; a skill that does not trigger would fail silently)
NOT_SKILLS = ("Where each part of FRAMEWORK §6 is done", "Session start")


def _json(rel: str) -> dict:
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def _hook() -> dict:
    (entry,) = _json("plugin/hooks/hooks.json")["hooks"]["SessionStart"]
    (hook,) = entry["hooks"]
    return hook


def _pre_hook() -> dict:
    """The one PreToolUse hook (CE-261): on the Agent tool, under either of its names, and Workflow."""
    (entry,) = _json("plugin/hooks/hooks.json")["hooks"]["PreToolUse"]
    assert entry["matcher"] == "Agent|Task|Workflow", entry
    (hook,) = entry["hooks"]
    return hook


def _turn_hook(event: str) -> dict:
    """The one hook on an event that ends a turn (CE-363): no matcher, since none of the three takes one."""
    (entry,) = _json("plugin/hooks/hooks.json")["hooks"][event]
    assert set(entry) == {"hooks"}, entry
    (hook,) = entry["hooks"]
    return hook


TURN_ENDS = ("Stop", "StopFailure", "Interrupt")


def _server() -> dict:
    return _json("plugin/.mcp.json")["mcpServers"]["engine"]


def _argv(entry: dict, project: Path) -> list[str]:
    """The entry's command line as Claude Code runs it: the plugin's placeholders filled in, with
    forward slashes as Claude Code substitutes them on Windows; any other `${...}` is an error."""
    fill = {"${CLAUDE_PLUGIN_ROOT}": PLUGIN.as_posix(), "${CLAUDE_PROJECT_DIR}": project.as_posix()}
    out = []
    for a in [entry["command"], *entry["args"]]:
        for k, v in fill.items():
            a = a.replace(k, v)
        assert "${" not in a, f"an unfilled placeholder in {a!r}"
        out.append(a)
    return out


def _env(**extra: str) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CE_", "GIT_DIR", "GIT_WORK_TREE", "CLAUDE_CODE_REMOTE"))}
    env["PYTHONPATH"] = SRC
    return {**env, **extra}


def _run(argv: list[str], cwd: Path, **extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=cwd, env=_env(**extra), capture_output=True, timeout=300)


def _framework_repo(path: Path, python: str | None = sys.executable) -> Path:
    """A repo the engine runs, with `.context-engine/engine-python` naming `python` (none: no
    engine at all)."""
    path.mkdir(parents=True, exist_ok=True)
    (path / "context.toml").write_text(_toml(CONFIG), encoding="utf-8")
    (path / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (path / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    if python:
        (path / ".context-engine").mkdir(exist_ok=True)
        (path / ".context-engine" / "engine-python").write_text(python + "\n", encoding="utf-8")
    return path


def _out(p: subprocess.CompletedProcess) -> str:
    return p.stdout.decode("utf-8", "replace")


# -- the manifests ----------------------------------------------------------------------------


def test_the_marketplace_and_the_plugin_manifest_name_one_plugin_that_exists():
    market = _json(".claude-plugin/marketplace.json")
    assert market["name"] == "context-engine" and market["owner"]["name"]
    (entry,) = market["plugins"]
    assert entry["source"].startswith("./") and (REPO / entry["source"] / ".claude-plugin" / "plugin.json").is_file()
    manifest = _json("plugin/.claude-plugin/plugin.json")
    assert manifest["name"] == entry["name"] == "context-engine" and NAME_RE.match(manifest["name"])
    assert not (PLUGIN / ".claude-plugin" / "hooks").exists(), "only plugin.json goes in .claude-plugin/"


@pytest.mark.parametrize("entry, mode", [(_hook, "orient"), (_server, "mcp"), (_pre_hook, "pre-tool-use"),
                                         *((lambda e=e: _turn_hook(e), "stop") for e in TURN_ENDS)], ids=["hook", "mcp", "pre-tool-use", *TURN_ENDS])
def test_the_hook_and_the_server_run_the_launcher_through_git_in_exec_form(entry, mode, tmp_path):
    """Exec form (`args` present): on Windows only a real executable can be spawned, and `git` is
    one on every machine the framework runs on; it runs the launcher with its own sh."""
    e = entry()
    if mode != "mcp":
        assert e["type"] == "command" and "shell" not in e
    argv = _argv(e, tmp_path)
    assert argv[:4] == ["git", "-c", "alias.ce-run=!sh", "ce-run"]
    assert Path(argv[4]) == LAUNCHER and LAUNCHER.is_file()
    assert argv[5:] == [tmp_path.as_posix(), mode]


def test_the_launcher_keeps_lf_line_endings_on_every_checkout():
    """sh reads a CR as part of the word, so a CRLF checkout (core.autocrlf on Windows) would break
    every line: .gitattributes pins LF, and the file in the tree has no CR."""
    attr = subprocess.run(["git", "check-attr", "eol", "--", "plugin/scripts/ce-engine"], cwd=REPO, capture_output=True, text=True, check=True)
    assert attr.stdout.strip().endswith("eol: lf"), attr.stdout
    assert b"\r" not in LAUNCHER.read_bytes()


# -- the hook ---------------------------------------------------------------------------------


def test_the_hook_runs_orient_with_the_repos_engine(tmp_path):
    root = _framework_repo(tmp_path / "repo")
    p = _run(_argv(_hook(), root), cwd=tmp_path)
    assert p.returncode == 0, p.stderr
    out = _out(p)
    assert out.startswith("# orient") and "## Banner (2026-10-07b)" in out, out


def test_the_hook_does_nothing_where_the_framework_does_not_run(tmp_path):
    p = _run(_argv(_hook(), tmp_path), cwd=tmp_path)
    assert p.returncode == 0 and p.stdout == b"" and p.stderr == b"", p


def _start(root: Path, cwd: Path, event: bytes = b'{"hook_event_name": "SessionStart", "source": "startup"}', remote: str = "true") -> subprocess.CompletedProcess:
    """The manifest's own SessionStart command line, the event on stdin, in a cloud session unless `remote` says else."""
    return subprocess.run(_argv(_hook(), root), cwd=cwd, input=event, env=_env(CLAUDE_CODE_REMOTE=remote), capture_output=True, timeout=300)


linux_only = pytest.mark.skipif(os.name == "nt", reason="the offer is made only in a cloud session, which runs Linux")


@linux_only
def test_a_cloud_session_starting_in_a_repo_without_the_engine_is_told_to_ask_once(tmp_path):
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    for event in (b'{"hook_event_name":"SessionStart","source":"startup"}', b'{\n  "source" : "startup",\n  "cwd": "/x"\n}\n'):
        p = _start(root, tmp_path, event)
        out = _out(p)
        assert p.returncode == 0 and p.stderr == b"" and out.count("\n") == 1, p
        assert out.startswith("context-engine plugin: this repo is not run by context-engine") and "ask them once" in out, out
        assert "On a no, or no answer, do not use the engine or its skills, write nothing for it, and do not raise it again" in out
        for skill in re.findall(r"context-engine:([a-z-]+)", out):
            assert (PLUGIN / "skills" / skill / "SKILL.md").is_file(), skill
        assert {"bootstrap", "adopt"} <= set(re.findall(r"context-engine:([a-z-]+)", out))
    assert [f.name for f in root.iterdir()] == [".git"], "nothing is written"


@linux_only
@pytest.mark.parametrize("event", [
    b"", b"not json", b'{"source": "resume"}', b'{"source": "clear"}', b'{"source": "compact"}', b"{}",
    b'{"source": "resume", "title": "\\"source\\": \\"startup\\""}',
], ids=["empty", "garbage", "resume", "clear", "compact", "no-source", "quoted"])
def test_the_offer_is_made_only_at_startup(event, tmp_path):
    (tmp_path / ".git").mkdir()
    p = _start(tmp_path, tmp_path, event)
    assert p.returncode == 0 and p.stdout == b"" and p.stderr == b"", p


@linux_only
def test_the_offer_is_not_made_on_a_pc_or_outside_a_checkout_or_over_other_checkouts(tmp_path):
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    for remote in ("", "false"):
        assert _start(root, tmp_path, remote=remote).stdout == b"", remote
    assert _start(tmp_path, tmp_path).stdout == b"", "a folder that only holds checkouts is no repo to set up"
    assert _start(root, tmp_path).stdout != b""
    _framework_repo(root / "nested", python=None)
    assert _start(root, tmp_path).stdout == b"", "a checkout inside it is run by the engine"


@linux_only
def test_the_offer_never_hangs_on_a_stdin_that_does_not_end_or_is_a_terminal(tmp_path):
    """An open pipe nobody writes to is given up after 5 seconds; a terminal is never read; a closed stdin is a no."""
    import pty

    (tmp_path / ".git").mkdir()
    argv, env = _argv(_hook(), tmp_path), _env(CLAUDE_CODE_REMOTE="true")
    r, w = os.pipe()
    master, tty = pty.openpty()
    try:
        for stdin, limit in ((r, 60), (tty, 4)):
            p = subprocess.run(argv, cwd=tmp_path, stdin=stdin, env=env, capture_output=True, timeout=limit)
            assert p.returncode == 0 and p.stdout == b"", p
    finally:
        for fd in (r, w, master, tty):
            os.close(fd)
    p = subprocess.run(["sh", "-c", 'exec "$@" <&-', "sh", *argv], cwd=tmp_path, env=env, capture_output=True, timeout=60)
    assert p.returncode == 0 and p.stdout == b"", p


def test_with_no_engine_the_hook_says_so_in_the_sessions_context(tmp_path):
    """stdout reaches the session's context; a failing SessionStart hook's stderr does not."""
    root = _framework_repo(tmp_path / "repo", python=None)
    p = _run(_argv(_hook(), root), cwd=tmp_path)
    out = _out(p)
    assert p.returncode == 0 and out.startswith("context-engine plugin: orient did not run: no engine env at "), p
    assert "Run orient by hand and tell the owner" in out and "kit README § 1" in out
    (root / ".context-engine").mkdir()
    (root / ".context-engine" / "engine-python").write_text((tmp_path / "gone" / "python").as_posix() + "\n", encoding="utf-8")
    out = _out(_run(_argv(_hook(), root), cwd=tmp_path))
    assert "engine-python names '" in out and "which is not a file" in out, out


def test_orient_never_runs_twice_beside_a_settings_hook(tmp_path):
    """Claude Code runs a plugin's hook and a settings file's both: the plugin's stays quiet when the
    repo's settings already run the engine's orient (init's hook), and only then."""
    root = _framework_repo(tmp_path / "repo")
    (root / ".claude").mkdir()
    settings = root / B.SETTINGS
    grant = {"permissions": {"allow": ["Bash(python -m context_engine orient)"]}}
    settings.write_text(json.dumps(grant), encoding="utf-8")
    assert _out(_run(_argv(_hook(), root), cwd=tmp_path)).startswith("# orient"), "a permission grant is not a hook"
    settings.write_text(B.hook_settings(root), encoding="utf-8")
    p = _run(_argv(_hook(), root), cwd=tmp_path)
    assert p.returncode == 0 and p.stdout == b"", p


def _fake_uname(tmp_path: Path, answer: str) -> str:
    """A PATH with a `uname` answering `answer` first (the launcher asks it which OS it runs on)."""
    fake = tmp_path / f"fakebin-{answer}"
    fake.mkdir(exist_ok=True)
    (fake / "uname").write_text(f"#!/bin/sh\necho {answer}\n", encoding="utf-8", newline="\n")
    (fake / "uname").chmod(0o755)
    return os.pathsep.join([str(fake), os.environ["PATH"]])


def _hook_json(command: str) -> str:
    return json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": command}]}]}}, indent=2)


@pytest.mark.criterion("AC-145")
def test_beside_only_a_stale_settings_hook_the_plugin_runs_orient_and_names_it(tmp_path):
    """A settings hook that cannot run here (another machine's interpreter, a moved repo, a program
    not on PATH) fails silently, so the plugin runs orient beside it and says which hook and why
    (CE-146); beside one that can run, it stays quiet, whatever else the settings hold."""
    root = _framework_repo(tmp_path / "repo")
    other = tmp_path / "other"
    other.mkdir()
    (root / ".claude").mkdir()
    py, gone = Path(sys.executable).as_posix(), (tmp_path / "gone" / "python").as_posix()
    stale = {
        f'"{gone}" -m context_engine --root "{root.as_posix()}" orient': f"its program {gone} is not a file on this machine",
        f'"{py}" -m context_engine --root "{other.as_posix()}" orient': f"its --root {other.as_posix()} is not this repo",
        "no-such-program-ce146 -m context_engine orient": "its program no-such-program-ce146 is not on PATH",
    }
    for name in ("settings.json", "settings.local.json"):
        settings = root / ".claude" / name
        for command, why in stale.items():
            settings.write_text(_hook_json(command), encoding="utf-8")
            p = _run(_argv(_hook(), root), cwd=tmp_path)
            first, _, rest = _out(p).partition("\n")
            assert p.returncode == 0 and first == (
                f"context-engine plugin: the SessionStart hook in .claude/{name} runs the engine's orient, but {why}; "
                "a failing SessionStart hook is silent, so the plugin runs orient instead: have the owner fix or remove that hook (kit README § Hook)."
            ), (command, p)
            assert rest.startswith("# orient"), rest
        settings.unlink()
    # one hook that can run is enough, beside a stale one; the command's own spelling of a path
    # (backslashes on Windows, a relative --root) and a program or --root naming a variable or
    # starting with ~ are taken as is: the hook's shell expands them (the portable committed form
    # is --root "$CLAUDE_PROJECT_DIR")
    (root / ".claude" / "settings.json").write_text(_hook_json(next(iter(stale))), encoding="utf-8")
    for command in (
        f'"{py}" -m context_engine --root "{root.as_posix()}" orient',
        f'"{Path(sys.executable)}" -m context_engine --root "{root}" orient',
        f'"{py}" -m context_engine --root . orient',
        '"$CE_PYTHON" -m context_engine orient',
        f'"{py}" -m context_engine --root "$CLAUDE_PROJECT_DIR" orient',
        f'"{py}" -m context_engine --root "${{CLAUDE_PROJECT_DIR}}" orient',
        f'"{py}" -m context_engine --root=%CLAUDE_PROJECT_DIR% orient',
        f'"{py}" -m context_engine --root ~/elsewhere orient',
        "~/no-such-env-ce146/bin/python -m context_engine orient",
    ):
        (root / B.SETTINGS).write_text(_hook_json(command), encoding="utf-8")
        p = _run(_argv(_hook(), root), cwd=tmp_path, PATH=_fake_uname(tmp_path, "Linux"))  # CE-260: on Windows a quoted shell line is stale
        assert p.returncode == 0 and p.stdout == b"", (command, p)
    # a bare program name is looked up on PATH, as the hook's shell would
    exe = Path(sys.executable)
    (root / B.SETTINGS).write_text(_hook_json(f"{exe.stem} -m context_engine orient"), encoding="utf-8")
    p = _run(_argv(_hook(), root), cwd=tmp_path, PATH=os.pathsep.join([str(exe.parent), _fake_uname(tmp_path, "Linux")]))
    assert p.returncode == 0 and p.stdout == b"", p


def _hook_json_exec(command: str, args: list[str], *, args_first: bool = False) -> str:
    hook = {"type": "command", "command": command, "args": args}
    if args_first:
        hook = {"type": "command", "args": args, "command": command}
    return json.dumps({"hooks": {"SessionStart": [{"hooks": [hook]}]}}, indent=2)


@pytest.mark.criterion("AC-145")
def test_exec_form_settings_hooks_are_judged_like_shell_form_ones(tmp_path):
    """An exec-form hook (`command` + `args`, init's form) is judged by its program and the --root in
    its args: stale ones are named with the same first line, runnable ones leave the plugin quiet,
    whichever key comes first."""
    root = _framework_repo(tmp_path / "repo")
    other = tmp_path / "other"
    other.mkdir()
    (root / ".claude").mkdir()
    py, gone = Path(sys.executable).as_posix(), (tmp_path / "gone" / "python").as_posix()
    settings = root / B.SETTINGS
    stale = [
        (gone, ["-m", "context_engine", "--root", root.as_posix(), "orient"], f"its program {gone} is not a file on this machine"),
        (py, ["-m", "context_engine", "--root", other.as_posix(), "orient"], f"its --root {other.as_posix()} is not this repo"),
        (py, ["-m", "context_engine", f"--root={other.as_posix()}", "orient"], f"its --root {other.as_posix()} is not this repo"),
    ]
    for command, args, why in stale:
        settings.write_text(_hook_json_exec(command, args), encoding="utf-8")
        p = _run(_argv(_hook(), root), cwd=tmp_path)
        first, _, rest = _out(p).partition("\n")
        assert p.returncode == 0 and first == (
            f"context-engine plugin: the SessionStart hook in .claude/settings.local.json runs the engine's orient, but {why}; "
            "a failing SessionStart hook is silent, so the plugin runs orient instead: have the owner fix or remove that hook (kit README § Hook)."
        ), (command, args, p)
        assert rest.startswith("# orient"), rest
    for args_first in (False, True):
        for args in (["-m", "context_engine", "--root", root.as_posix(), "orient"], ["-m", "context_engine", f"--root={root.as_posix()}", "orient"]):
            settings.write_text(_hook_json_exec(py, args, args_first=args_first), encoding="utf-8")
            p = _run(_argv(_hook(), root), cwd=tmp_path)
            assert p.returncode == 0 and p.stdout == b"", (args, args_first, p)
    # a program with a space in its path is one word in exec form
    settings.write_text(_hook_json_exec(gone + " x", ["-m", "context_engine", "orient"]), encoding="utf-8")
    assert f"its program {gone} x is not a file" in _out(_run(_argv(_hook(), root), cwd=tmp_path))


@pytest.mark.criterion("AC-145")
def test_a_legacy_shell_form_hook_is_stale_on_windows_only(tmp_path):
    """CE-260: an earlier init's quoted one-line hook fails where Claude Code runs it in PowerShell,
    so on Windows (uname MINGW, faked here) the plugin runs orient beside it and says so; on Linux
    it stays quiet beside it; a hook with an explicit `shell` is the owner's choice, judged as ever."""
    root = _framework_repo(tmp_path / "repo")
    (root / ".claude").mkdir()
    py = Path(sys.executable).as_posix()
    line = f'"{py}" -m context_engine --root "{root.as_posix()}" orient'
    settings = root / B.SETTINGS
    win_path, linux_path = _fake_uname(tmp_path, "MINGW64_NT-10.0"), _fake_uname(tmp_path, "Linux")
    settings.write_text(_hook_json(line), encoding="utf-8")
    p = _run(_argv(_hook(), root), cwd=tmp_path, PATH=win_path)
    first, _, rest = _out(p).partition("\n")
    assert p.returncode == 0 and "it is a shell-form line with a quoted program" in first, p
    assert "orient may appear twice" in first and "init's exec-form entry" in first and rest.startswith("# orient"), p
    for variant in (line, f"& {line}"):  # a leading & is PowerShell syntax: runnable there
        settings.write_text(_hook_json(variant), encoding="utf-8")
        p = _run(_argv(_hook(), root), cwd=tmp_path, PATH=win_path)
        assert (p.stdout == b"") == variant.startswith("&"), (variant, p)
    hook = {"type": "command", "command": line, "shell": "bash"}
    settings.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [hook]}]}}), encoding="utf-8")
    assert _run(_argv(_hook(), root), cwd=tmp_path, PATH=win_path).stdout == b"", "an explicit shell is the owner's choice"
    settings.write_text(_hook_json(line), encoding="utf-8")
    assert _run(_argv(_hook(), root), cwd=tmp_path, PATH=linux_path).stdout == b"", "on Linux the same hook runs in bash: quiet"


def test_the_launcher_hands_the_engine_a_clean_git_environment(tmp_path):
    """Started from inside a linked worktree, git exports that worktree's GIT_DIR into an alias
    (a plain checkout does not) and runs it from the worktree's top level: the engine still sees
    no GIT_DIR, runs in the project, with the project as --root. A stand-in `context_engine`
    package on PYTHONPATH reports what it was given."""
    root = _framework_repo(tmp_path / "repo")
    main, other = tmp_path / "main", tmp_path / "other"
    main.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run([*git, "init", "-q"], cwd=main, check=True)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "x"], cwd=main, check=True)
    subprocess.run([*git, "worktree", "add", "-q", str(other)], cwd=main, check=True)
    shim = tmp_path / "shim" / "context_engine"
    shim.mkdir(parents=True)
    (shim / "__init__.py").write_text("", encoding="utf-8")
    (shim / "__main__.py").write_text("import json, os, sys\nprint(json.dumps({'argv': sys.argv[1:], 'cwd': os.getcwd(), 'git_dir': os.environ.get('GIT_DIR'), 'exe': sys.executable}))\n", encoding="utf-8")
    p = subprocess.run(_argv(_hook(), root), cwd=other, env={**_env(), "PYTHONPATH": str(shim.parent)}, capture_output=True, timeout=300)
    seen = json.loads(_out(p))
    assert seen["git_dir"] is None, seen
    assert seen["argv"][-1] == "orient" and Path(seen["argv"][seen["argv"].index("--root") + 1]) == root
    assert Path(seen["cwd"]).resolve() == root.resolve()


def test_the_pinned_env_inside_the_repo_is_found_without_a_pointer(tmp_path):
    """DEC-41's layout: a venv at `.context-engine/env/` (`bin/python` on posix,
    `Scripts/python.exe` on Windows) runs, not the interpreter that started the test."""
    root = _framework_repo(tmp_path / "repo", python=None)
    env = root / ".context-engine" / "env"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(env)], check=True, timeout=300)
    # the engine's dependencies from the interpreter running the test (on CI a venv itself, whose
    # packages a child venv's --system-site-packages would not see)
    deps = dict.fromkeys(sysconfig.get_paths()[k] for k in ("purelib", "platlib"))
    p = _run(_argv(_hook(), root), cwd=tmp_path, PYTHONPATH=os.pathsep.join([SRC, *deps]))
    assert p.returncode == 0 and _out(p).startswith("# orient"), (p.stdout, p.stderr)
    shim = tmp_path / "shim" / "context_engine"
    shim.mkdir(parents=True)
    (shim / "__init__.py").write_text("", encoding="utf-8")
    (shim / "__main__.py").write_text("import sys\nprint(sys.prefix)\n", encoding="utf-8")
    p = subprocess.run(_argv(_hook(), root), cwd=tmp_path, env={**_env(), "PYTHONPATH": str(shim.parent)}, capture_output=True, timeout=300)
    assert Path(_out(p).strip()).resolve() == env.resolve(), (p.stdout, p.stderr)


# -- the PreToolUse hook (CE-261) -------------------------------------------------------------


def _event(tool_name: str, tool_input, cwd: Path, **extra) -> dict:
    """A PreToolUse event in the shape Claude Code sends on stdin (the CE-261 spike's)."""
    return {
        "session_id": "00000000-0000-0000-0000-000000000000", "transcript_path": (cwd / "t.jsonl").as_posix(),
        "cwd": cwd.as_posix(), "prompt_id": "p1", "permission_mode": "default", "hook_event_name": "PreToolUse",
        "tool_name": tool_name, "tool_input": tool_input, "tool_use_id": "toolu_1", **extra,
    }


def _pre(root: Path, event: dict | bytes, cwd: Path, **env: str) -> subprocess.CompletedProcess:
    """The manifest's own PreToolUse command line, the event on stdin."""
    data = event if isinstance(event, bytes) else json.dumps(event).encode("utf-8")
    return subprocess.run(_argv(_pre_hook(), root), cwd=cwd, input=data, env=_env(**env), capture_output=True, timeout=300)


def _rewritten(tool_input: dict) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": {**tool_input, "subagent_type": "context-engine:worker"}}}


@pytest.mark.criterion("AC-214")
def test_the_agent_hook_starts_a_default_subagent_as_the_plugins_worker(tmp_path):
    """Claude Code's updatedInput replaces the call's input, so every field is copied (an unknown one
    too), and no permission decision goes with it (an `allow` would skip the session's rules). A
    subagent's own call (its event carries agent_id) is rewritten the same way: every depth."""
    root = _framework_repo(tmp_path / "repo")
    top = {"description": "d", "prompt": "Résumé ✓ reply OK", "subagent_type": "general-purpose", "run_in_background": False, "model": "sonnet", "future": [1, {"x": None}]}
    nested = {"description": "leaf", "prompt": "Reply OK."}
    for tool_input, extra in ((top, {}), (nested, {"agent_id": "a8cb19e13a4fa2376", "agent_type": "context-engine:worker"})):
        p = _pre(root, _event("Agent", tool_input, root, **extra), tmp_path)
        assert p.returncode == 0, p
        assert json.loads(p.stdout) == _rewritten(tool_input), p.stdout
    for tool in ("Agent", "Task"):
        for t in ("general-purpose", "claude", "", "  ", None, "absent"):
            ti = {"description": "d", "prompt": "p"} | ({} if t == "absent" else {"subagent_type": t})
            assert hook.respond(_event(tool, ti, tmp_path), tmp_path) == _rewritten(ti), (tool, t)


@pytest.mark.criterion("AC-214")
def test_the_agent_hook_passes_every_other_type_through(tmp_path):
    for t in (
        "Explore", "Plan", "housekeeper", "worker", "context-engine:worker", "General-Purpose", 7, "reader",
        "context-engine:reader", "context-engine:builder", "context-engine:verifier", "context-engine:watcher",
        "context-engine:lead", "context-engine:housekeeper",
    ):
        ti = {"description": "d", "prompt": "p", "subagent_type": t}
        assert hook.respond(_event("Agent", ti, tmp_path), tmp_path) is None, t
    root = _framework_repo(tmp_path / "repo")
    p = _pre(root, _event("Agent", {"description": "d", "prompt": "p", "subagent_type": "Explore"}, root), tmp_path)
    assert p.returncode == 0 and p.stdout == b"", p


@pytest.mark.criterion("AC-214")
def test_the_worker_the_hook_names_is_the_plugins_agent():
    """A plugin's agent is listed as `<plugin name>:<agent name>`; a bare `worker` written by the
    hook is "not found" (the CE-261 spike, q3c), naming a type the model never asked for."""
    plugin = _json("plugin/.claude-plugin/plugin.json")["name"]
    front = _frontmatter((PLUGIN / "agents" / "worker.md").read_text(encoding="utf-8").replace("\r\n", "\n"))
    assert hook.WORKER == f"{plugin}:{front['name']}", (hook.WORKER, plugin, front["name"])


def _deny_lines(out: dict | None) -> str:
    assert out is not None
    spec = out["hookSpecificOutput"]
    assert set(spec) == {"hookEventName", "permissionDecision", "permissionDecisionReason"}, spec
    assert spec["hookEventName"] == "PreToolUse" and spec["permissionDecision"] == "deny", spec
    reason = spec["permissionDecisionReason"]
    assert "agentType" in reason and "context-engine:worker" in reason, reason
    return reason


@pytest.mark.criterion("AC-220")
def test_the_workflow_hooks_remedy_names_the_plugins_types_a_workflow_agent_can_take():
    """The refusal's remedy names the default type and the role types (FRAMEWORK §6.6) as the plugin lists
    them, each one of its agents. It leaves out the lead, which needs the Agent tool a workflow agent lacks."""
    plugin = _json("plugin/.claude-plugin/plugin.json")["name"]
    agents = {p.stem for p in (PLUGIN / "agents").glob("*.md")}
    reason = hook.REASON.format(word="line", lines="1")
    named = re.findall(rf"'{re.escape(plugin)}:([\w-]+)'", reason)
    assert sorted(named) == ["builder", "reader", "verifier", "watcher", "worker"], named
    assert set(named) <= agents, sorted(set(named) - agents)


@pytest.mark.criterion("AC-215")
@pytest.mark.parametrize("script, lines", [
    ('await agent("Reply DONE.")', [1]),
    ('agent("x", { model: "haiku" })', [1]),
    ('const a = await agent("x", { agentType: "context-engine:worker" })\nconst n = 2\nawait agent("y")', [3]),
    ("agent(`t ${x}`)", [1]),
    ('parallel([() => agent("a", {agentType: "w"}), () => agent("b")])', [1]),
    ('agent("mention agentType: here")', [1]),
    ('agent(\n  "p",\n  { label: "a" }\n)', [1]),
    ('agent("a")\nagent("b", {agentType: "w"})\nagent("c")', [1, 3]),
    ("agent(`a ${p ? `, agentType: 'w'` : ''} b`, { label: 'x' })", [1]),
    ("agent(`a ${p ? `it's` : ''} b`)\nagent('b', { agentType: 'w' })", [1]),
    ("const n = a / b; agent('x'); const q = c / 2", [1]),
], ids=["prompt-only", "options-untyped", "third-line", "template", "parallel", "mentioned-in-string", "multiline", "two", "mentioned-in-nested", "nested-then-typed", "between-divisions"])
def test_the_workflow_hook_denies_an_untyped_agent_call_with_the_remedy(script, lines, tmp_path):
    """agent() has a prompt-only form, options as a second argument (the spike's q4a): the hook parses
    calls, not `agent({`. It never answers allow (that would skip the owner's workflow review)."""
    reason = _deny_lines(hook.respond(_event("Workflow", {"script": script}, tmp_path), tmp_path))
    where = ("lines " if len(lines) > 1 else "line ") + ", ".join(map(str, lines))
    assert f"on {where} of this workflow" in reason, reason


@pytest.mark.criterion("AC-215")
def test_the_workflow_hook_denies_through_the_launcher(tmp_path):
    root = _framework_repo(tmp_path / "repo")
    event = _event("Workflow", {"script": 'await agent("Reply DONE.")'}, root)
    p = _pre(root, event, tmp_path)
    assert p.returncode == 0, p
    assert json.loads(p.stdout) == hook.respond(event, root), p.stdout
    _deny_lines(json.loads(p.stdout))


@pytest.mark.criterion("AC-215")
@pytest.mark.parametrize("script", [
    'agent("x", { agentType: "context-engine:worker" })',
    'agent("x", {"agentType": "Explore"})',
    'agent("x", {agentType})',
    "agent('x', {\n  label: 'a',\n  agentType: 'worker',\n})",
    '// agent("x")',
    '/* agent("x") */',
    'const s = "call agent(\\"x\\") later"',
    "log('agent(')",
    'myagent("x")',
    'obj.agent("x")',
    'agent("then call agent(y)", {agentType: "w"})',
    # a template inside another's `${...}`, whose text holds a quote, a parenthesis or a brace
    "const v = (L, n) => agent(`You are ${L.name}. ${common(L.k)} report${L.plan ? `, the plan's ${S}/plan.md` : ''} end.`, { label: `verify:${L.name}:${n}`, agentType: 'w' })",
    "agent(`a ${p ? `1) read` : `x}`} b`, { agentType: 'w' })",
    "agent(`a ${p ? `b ${q ? `c)` : `it's`}` : ''}`, { agentType: 'w' })",
    "agent(`a ${[{a: '}`'}, `)`].length} it's)`, { agentType: 'w' })",
    "agent(`a ${x /* } ` */} b)`, { agentType: 'w' })",
    "agent(`a ${x.replace(/'/g, '`')} b)`, { agentType: 'w' })",
    "agent(`a \\${ \\` it's)`, { agentType: 'w' })",
    "return 1",
    "",
])
def test_the_workflow_hook_is_silent_on_typed_calls_and_on_text_that_only_mentions_agent(script, tmp_path):
    assert hook.respond(_event("Workflow", {"script": script}, tmp_path), tmp_path) is None


@pytest.mark.criterion("AC-215")
@pytest.mark.parametrize("script", [
    *(f"x = y {before} /'/; agent('p')" for before in ("return", "typeof", "case", "in", "of", *"(,=:[!&|?{;>")),
    "/'/.test(x); agent('p')",
    *(f"x = {name} / 2; agent('p'); y = c / 2" for name in ("o.return", "$of", "margin")),
    "s.split(/[/']/); agent('p')",
    "s.split(/[\\]/']/); agent('p')",
    "s.split(/\\/'/); agent('p')",
    "s.split(/[a]'[b]/); agent('p')",
    "x = (/[ / 2; agent('p')",
])
def test_the_workflow_hook_tells_a_regex_literal_from_a_division(script, tmp_path):
    """CE-385: read the wrong way, the quote or the slash hides the untyped call that follows on the line."""
    assert hook.untyped_agent_calls(script) == [1], hook.mask(script)


@pytest.mark.criterion("AC-215")
@pytest.mark.parametrize("script", ["(/[" * 20_000, "(/[" * 20_000 + "]x", "`${" * 20_000 + "1" + "}`" * 20_000], ids=["unclosed", "closed-late", "nested"])
def test_the_workflow_hook_answers_on_a_pathological_script(script, tmp_path):
    """CE-385: no rescans of an unclosed regex literal, and no depth of templates that raises: `main` would
    swallow the error, and the call would start unchecked."""
    began = time.monotonic()
    assert hook.untyped_agent_calls(f"{script}\nagent('p')") == [2]
    assert time.monotonic() - began < 5  # it took 18 s when each start was scanned anew, and takes under 0.1 s


@pytest.mark.criterion("AC-215")
@pytest.mark.parametrize("script", ["x = (/[ab]\nagent('p'); y = c / 2", "x = (/ab\\\nagent('p'); y = c / 2"], ids=["newline", "escaped-newline"])
def test_the_workflow_hook_ends_no_regex_literal_past_its_line(script):
    """CE-385: a `/` on a later line closes nothing, or the untyped call between them is hidden."""
    assert hook.untyped_agent_calls(script) == [2], hook.mask(script)


@pytest.mark.criterion("AC-215")
@pytest.mark.parametrize("script, lines", [
    ("agent(" * 20_000, [1] * 20_000),
    ("agent(\n" * 20_000, list(range(1, 20_001))),
    ("agent(" * 20_000 + ")" * 20_000, [1] * 20_000),
    ("agent(" * 20_000 + "{agentType: 't'}", []),
], ids=["unclosed", "unclosed-lines", "nested", "typed-at-the-end"])
def test_the_workflow_hook_answers_on_thousands_of_unclosed_or_nested_calls(script, lines):
    """CE-388: no call rescans the rest of the script."""
    began = time.monotonic()
    assert hook.untyped_agent_calls(script) == lines
    assert time.monotonic() - began < 5


@pytest.mark.criterion("AC-215")
def test_the_workflow_hook_pairs_each_call_with_its_own_parenthesis():
    script = "f()) ; agent(a(b), {agentType: 't'})\nagent(a(b)); x({agentType: 't'})\nagent(agent('p'), {agentType: 't'})"
    assert hook.untyped_agent_calls(script) == [2, 3]


@pytest.mark.criterion("AC-215")
def test_the_workflow_hook_reads_script_path_and_passes_name_or_resume_alone(tmp_path):
    """scriptPath wins over script (the Workflow tool's own precedence); a file it cannot read, a
    `name` or a `resumeFromRunId` alone carry no script, and pass: the tool reports its own error."""
    untyped, typed = tmp_path / "untyped.js", tmp_path / "typed.js"
    untyped.write_text('await agent("x")\n', encoding="utf-8")
    typed.write_text('await agent("x", { agentType: "context-engine:worker" })\n', encoding="utf-8")
    (tmp_path / "wf").mkdir()
    (tmp_path / "wf" / "a.js").write_text('agent("x")', encoding="utf-8")

    def respond(ti: dict):
        return hook.respond(_event("Workflow", ti, tmp_path), tmp_path)

    _deny_lines(respond({"scriptPath": untyped.as_posix()}))
    _deny_lines(respond({"scriptPath": "wf/a.js"}))
    assert respond({"scriptPath": typed.as_posix(), "script": 'agent("x")'}) is None
    assert respond({"scriptPath": (tmp_path / "missing.js").as_posix()}) is None
    assert respond({"name": "review"}) is None
    assert respond({"resumeFromRunId": "wf_1"}) is None
    _deny_lines(respond({"script": 'agent("x")', "args": {}}))


@pytest.mark.criterion("AC-216")
def test_the_pre_tool_use_hook_never_blocks_a_call(tmp_path, capsysbinary, monkeypatch):
    """Claude Code blocks a tool call on a PreToolUse hook's exit 2, so the hook exits 0 every way:
    no framework, no project, no engine, an engine pinned before the hook (a shim package with no
    `hook` module), one that exits 2, and stdin that is no event for it."""
    agent = _event("Agent", {"description": "d", "prompt": "p", "subagent_type": "general-purpose"}, tmp_path)
    bare = tmp_path / "bare"
    bare.mkdir()
    old = tmp_path / "shim-old" / "context_engine"
    old.mkdir(parents=True)
    (old / "__init__.py").write_text("", encoding="utf-8")
    two = tmp_path / "shim-two" / "context_engine"
    two.mkdir(parents=True)
    (two / "__init__.py").write_text("", encoding="utf-8")
    (two / "hook.py").write_text("import sys; sys.exit(2)\n", encoding="utf-8")
    cases = {
        "no context.toml": (bare, agent, {}),
        "no project": (tmp_path / "nope", agent, {}),
        "no engine": (_framework_repo(tmp_path / "none", python=None), agent, {}),
        "engine without the hook": (_framework_repo(tmp_path / "old"), agent, {"PYTHONPATH": str(old.parent)}),
        "engine exits 2": (_framework_repo(tmp_path / "two"), agent, {"PYTHONPATH": str(two.parent)}),
    }
    root = _framework_repo(tmp_path / "repo")
    cases |= {
        "not json": (root, b"not json", {}),
        "empty stdin": (root, b"", {}),
        "another tool": (root, _event("Read", {"file_path": "x"}, root), {}),
        "another event": (root, {**agent, "hook_event_name": "PostToolUse"}, {}),
        "input not a dict": (root, {**agent, "tool_input": "x"}, {}),
    }
    for name, (project, event, env) in cases.items():
        p = _pre(project, event, tmp_path, **env)
        assert p.returncode == 0 and p.stdout == b"", (name, p)
    # the engine's own exit code, too: the launcher's `|| :` is not the only guard
    assert hook.main(["orient"]) == 0
    assert capsysbinary.readouterr().out == b""
    for raw in (b"not json", b"", b"[1]", b"\xff"):
        out = io.BytesIO()
        # the module's own name for sys, not sys itself (test_portability, AC-80)
        monkeypatch.setattr(hook, "sys", SimpleNamespace(stdin=SimpleNamespace(buffer=io.BytesIO(raw)), stdout=SimpleNamespace(buffer=out), argv=[]))
        assert hook.main(["pre-tool-use"]) == 0 and out.getvalue() == b"", raw


@pytest.mark.criterion("AC-216")
def test_the_hook_module_imports_only_the_standard_library(tmp_path):
    """It starts on every Agent and Workflow call: none of the engine, nor its dependencies."""
    code = "import sys, context_engine.hook; print(sorted(m for m in sys.modules if m.split('.')[0] in ('context_engine', 'ruamel', 'mcp')))"
    p = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=_env(), capture_output=True, text=True, timeout=300)
    assert p.returncode == 0 and p.stdout.strip() == "['context_engine', 'context_engine.hook']", (p.stdout, p.stderr)


# -- the end-of-turn hooks (CE-363) -----------------------------------------------------------


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, env=_env(), check=True, capture_output=True, text=True, encoding="utf-8").stdout


def _waiting_repo(path: Path) -> tuple[Path, str]:
    """A framework repo under git where a session recorded a decision that waits; and its key."""
    root = _framework_repo(path)
    _git(root, "init", "-q", "-b", "main")
    for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("core.autocrlf", "false")):
        _git(root, "config", k, v)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    c = ops.Caller(actor="claude-code/claude-opus-5-5")
    for name, kw in (("session_start", {}), ("record_new", dict(kind="decision", title="Kept", body="Owner words.", fields={"actor": "owner", "decision_status": "BUILT"}))):
        o = ops.OPS[name]
        o.call(o.target(root), c, **kw)
    return root, c.session


def _end_turn(root: Path, cwd: Path, event: str = "Stop", data: bytes | None = None, **env: str) -> subprocess.CompletedProcess:
    """The manifest's own command line for ``event``, the event on stdin."""
    data = json.dumps({"hook_event_name": event, "cwd": root.as_posix(), "stop_hook_active": False}).encode() if data is None else data
    return subprocess.run(_argv(_turn_hook(event), root), cwd=cwd, input=data, env=_env(**env), capture_output=True, timeout=300)


@pytest.mark.criterion("AC-308")
@pytest.mark.parametrize("event", TURN_ENDS)
def test_the_end_of_a_turn_commits_the_words_that_wait_under_their_sessions_key(tmp_path, event):
    root, key = _waiting_repo(tmp_path / "repo")
    p = _end_turn(root, tmp_path, event)
    assert p.returncode == 0 and p.stdout == b"", p
    assert _git(root, "log", "-1", "--format=%s%n%(trailers:key=Session,valueonly)").split("\n")[:2] == ["Record DEC-1: Kept", key]
    assert "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" in _git(root, "log", "-1", "--format=%b")


def test_the_end_of_a_turn_with_nothing_waiting_does_nothing_and_loads_no_engine(tmp_path, monkeypatch):
    root, _ = _waiting_repo(tmp_path / "repo")
    _end_turn(root, tmp_path)
    o = ops.OPS["task_new"]
    o.call(o.target(root), ops.Caller("2026-10-08a", "claude-code/test"), title="A board edit waits for the session's own commit")
    lock = root / ops.OPS["orient"].target(root).store.config.lockfile
    lock.unlink(missing_ok=True)
    before = _git(root, "rev-parse", "HEAD")
    p = _end_turn(root, tmp_path)
    assert (p.returncode, p.stdout, p.stderr) == (0, b"", b"") and _git(root, "rev-parse", "HEAD") == before and not lock.exists(), p
    code = "import sys; from pathlib import Path; from context_engine import hook; hook.turn_end(Path('.')); print([m for m in sys.modules if m.split('.')[0] in ('ruamel', 'context_engine')])"
    p = subprocess.run([sys.executable, "-c", code], cwd=root, env=_env(), capture_output=True, text=True, timeout=300)
    assert p.stdout.strip() == "['context_engine', 'context_engine.hook']", p


@pytest.mark.criterion("AC-310")
def test_words_the_end_of_a_turn_cannot_commit_are_named_to_the_user_and_never_block(tmp_path):
    root, _ = _waiting_repo(tmp_path / "repo")
    (root / ".git" / "MERGE_HEAD").write_text(_git(root, "rev-parse", "HEAD"), encoding="utf-8")
    p = _end_turn(root, tmp_path)
    said = json.loads(p.stdout)
    assert p.returncode == 0 and set(said) == {"systemMessage"}, p  # no `decision`, no `continue`: it never blocks, nor starts a turn
    assert "owner words are not committed" in said["systemMessage"] and "a merge is in progress" in said["systemMessage"], said
    (root / ".git" / "MERGE_HEAD").unlink()
    assert _end_turn(root, tmp_path).stdout == b"" and _git(root, "log", "-1", "--format=%s").strip() == "Record DEC-1: Kept"


@pytest.mark.criterion("AC-308")
def test_the_end_of_a_turn_in_a_linked_worktree_commits_its_words_and_leaves_another_repo_alone(tmp_path):
    """The event's `cwd` picks a worktree of the project beside it; another repository may pin another engine."""
    root, key = _waiting_repo(tmp_path / "repo")
    tree = tmp_path / "tree"
    _git(root, "worktree", "add", "-q", "-b", "side", str(tree))
    other, _ = _waiting_repo(tmp_path / "other")
    o = ops.OPS["record_new"]
    o.call(o.target(tree), ops.Caller(key, "claude-code/claude-opus-5-5"), kind="decision", title="In the tree", body="Owner words.", fields={"actor": "owner", "decision_status": "BUILT"})
    (tree / "sub").mkdir()
    amend = ops.OPS["record_amend"]
    event = lambda cwd: json.dumps({"cwd": str(cwd)}).encode()
    before = _git(other, "rev-parse", "HEAD")
    assert _end_turn(root, tmp_path, data=event(other)).stdout == b"" and _git(other, "rev-parse", "HEAD") == before
    assert _git(root, "log", "-1", "--format=%s").strip() == "Record DEC-1: Kept"  # the project's own go in wherever the turn ends
    assert _git(tree, "log", "-1", "--format=%s").strip() == "base"
    amend.call(amend.target(root), ops.Caller(key, "claude-code/claude-opus-5-5"), id="DEC-1", text="wider", speaker="owner")
    assert _end_turn(root, tmp_path, data=event(tree / "sub")).stdout == b"" and _git(root, "log", "-1", "--format=%s").strip() == "Amend DEC-1: Kept"  # both
    assert _git(tree, "log", "-1", "--format=%s").strip() == "Record DEC-1: In the tree"


@pytest.mark.criterion("AC-310")
def test_the_end_of_a_turn_waits_about_two_seconds_for_the_lock_and_speaks_only_past_the_cap(tmp_path):
    root, _ = _waiting_repo(tmp_path / "repo")
    before = _git(root, "rev-parse", "HEAD")
    cfg = ops.OPS["orient"].target(root).store.config
    with FileLock(root / cfg.lockfile):
        t = time.monotonic()
        p = _end_turn(root, tmp_path)
        took = time.monotonic() - t
        assert (p.returncode, p.stdout) == (0, b"") and 1.5 < took < 10, (took, p)
        log = root / cfg.oplog
        log.write_text(re.sub(r'"at": "[^"]*"', '"at": "2026-10-08T00:00:00+00:00"', log.read_text(encoding="utf-8")), encoding="utf-8")
        assert "another engine process holds the lock" in json.loads(_end_turn(root, tmp_path).stdout)["systemMessage"]
    assert _git(root, "rev-parse", "HEAD") == before
    assert _end_turn(root, tmp_path).stdout == b"" and _git(root, "rev-parse", "HEAD") != before


@pytest.mark.criterion("AC-310")
def test_the_end_of_turn_hook_never_blocks_whatever_fails(tmp_path, capsysbinary, monkeypatch):
    root, _ = _waiting_repo(tmp_path / "repo")
    before = _git(root, "rev-parse", "HEAD")
    two = tmp_path / "shim-two" / "context_engine"
    two.mkdir(parents=True)
    (two / "__init__.py").write_text("", encoding="utf-8")
    (two / "hook.py").write_text("import sys; sys.exit(2)\n", encoding="utf-8")
    bare = tmp_path / "bare"
    bare.mkdir()
    broken = _framework_repo(tmp_path / "broken")
    (broken / "context.toml").write_text("[engine\n", encoding="utf-8")
    for name, project, env in (("no context.toml", bare, {}), ("no project", tmp_path / "nope", {}), ("no engine", _framework_repo(tmp_path / "none", python=None), {}),
                               ("engine exits 2", root, {"PYTHONPATH": str(two.parent)})):
        p = _end_turn(project, tmp_path, **env)
        assert p.returncode == 0 and p.stdout == b"", (name, p)
    p = _end_turn(broken, tmp_path)
    said = json.loads(p.stdout)["systemMessage"]
    assert p.returncode == 0 and said.startswith("context-engine: context.toml does not parse (") and said.count("context.toml") == 1 and "\n" not in said and len(said) < 200, said
    assert _git(root, "rev-parse", "HEAD") == before
    monkeypatch.chdir(root)
    monkeypatch.setattr(hook, "sys", SimpleNamespace(stdin=io.TextIOWrapper(io.BytesIO(b"{}")), stdout=sys.stdout))
    monkeypatch.setattr("context_engine.store.Store.flush_waiting", lambda self: 1 / 0)
    assert hook.main(["stop"]) == 0
    assert "ZeroDivisionError" in json.loads(capsysbinary.readouterr().out)["systemMessage"]
    monkeypatch.undo()
    assert _end_turn(root, tmp_path, data=b"not json").returncode == 0 and _git(root, "rev-parse", "HEAD") != before  # stdin tells it nothing it needs


# -- the MCP server ---------------------------------------------------------------------------


def test_the_plugins_mcp_entry_serves_the_repos_engine_over_stdio(tmp_path):
    root = _framework_repo(tmp_path / "repo")
    cmd, *args = _argv(_server(), root)
    params = StdioServerParameters(command=cmd, args=args, env=_env(), cwd=str(PLUGIN))  # a plugin's server starts in the plugin's root

    async def go():
        async with Client(params) as c:
            tools = {t.name for t in (await c.list_tools()).tools}
            out = text(await c.call_tool("orient", {}))
            return tools, out

    tools, out = asyncio.run(go())
    assert tools == {n for n, o in ops.OPS.items() if o.mcp}  # every operation but the CLI-only ones (CE-78)
    assert out.startswith("# orient") and "## Banner (2026-10-07b)" in out  # the project, not the plugin root


def test_with_no_engine_the_server_fails_saying_why(tmp_path):
    root = _framework_repo(tmp_path / "repo", python=None)
    p = _run(_argv(_server(), root), cwd=PLUGIN)
    assert p.returncode == 1 and p.stdout == b""
    assert p.stderr.decode().startswith("context-engine plugin: the MCP server did not start: no engine env at ")
    p = _run(_argv(_server(), tmp_path), cwd=PLUGIN)
    assert p.returncode == 1 and b"has no context.toml" in p.stderr


# -- the skills -------------------------------------------------------------------------------


def _skills() -> dict[str, str]:
    found = {p.parent.name: p.read_text(encoding="utf-8") for p in sorted((PLUGIN / "skills").glob("*/SKILL.md"))}
    assert found, "no skills found"
    return found


def _frontmatter(text: str) -> dict:
    assert text.startswith("---\n"), "Claude Code reads frontmatter only when `---` is the first line"
    head, _, _ = text[4:].partition("\n---\n")
    return YAML(typ="safe").load(head)


AGENT_MODELS = {"haiku", "sonnet", "opus"}
AGENT_FILES = sorted([*(PLUGIN / "agents").glob("*.md"), *(REPO / ".claude" / "agents").glob("*.md")])


@pytest.mark.criterion("AC-224")
@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: f"{p.parent.parent.name}/{p.name}")
def test_every_agent_definition_names_its_model(path):
    """An agent definition with no `model:` runs on its caller's model, the top-level session's (the most
    tier) for a workflow step or a hook-started worker; that was most of a week's subagent spend
    (docs/evidence/subagent-tiers-fable-2026-11-30.md). So every agent the plugin ships, and every one this
    repo keeps, names its tier's model (DEC-369); which model each role type takes is test_roster's."""
    meta = _frontmatter(path.read_text(encoding="utf-8").replace("\r\n", "\n"))
    assert meta.get("model") in AGENT_MODELS, (path.name, meta.get("model"))


@pytest.mark.parametrize("name", sorted(p.parent.name for p in (PLUGIN / "skills").glob("*/SKILL.md")))
def test_every_skill_has_valid_frontmatter_naming_its_directory(name):
    meta = _frontmatter(_skills()[name])
    assert isinstance(meta, dict) and set(meta) <= SKILL_KEYS, set(meta) - SKILL_KEYS
    assert meta["name"] == name and NAME_RE.match(name) and len(name) <= 64
    d = meta["description"]
    assert isinstance(d, str) and 0 < len(d) <= 1024, len(d)  # the Agent Skills limit; Claude Code cuts the listing at 1536


def _headings(path: Path) -> set[str]:
    """Every level 2 or 3 heading of a markdown file, and the same without a trailing
    parenthesis (`Clean close (§6.3)` is also `Clean close`)."""
    out = set()
    for m in re.finditer(r"^#{2,3} (.+?)\s*$", path.read_text(encoding="utf-8"), re.MULTILINE):
        out.add(m[1])
        out.add(re.sub(r"\s*\([^()]*\)$", "", m[1]))
    return out


def _pointers() -> list[tuple[str, str, str]]:
    return [(name, m["path"], m["section"]) for name, text in _skills().items() for m in RUNBOOK_RE.finditer(text)]


def test_every_skill_points_at_runbook_sections_that_exist():
    """A skill holds no steps: it names the section that does. A renamed or removed heading
    turns this red, not a skill that sends a session nowhere."""
    pointed = {name for name, _, _ in _pointers()}
    assert pointed == set(_skills()), f"skills with no Runbook: line: {set(_skills()) - pointed}"
    for name, path, section in _pointers():
        base = next((POINTER_ROOTS[p] / path[len(p):] for p in POINTER_ROOTS if path.startswith(p)), None)
        assert base is not None and base.is_file(), f"{name}: {path} is not a kit file"
        assert section in _headings(base), f"{name}: {path} has no section {section!r}"


def test_every_procedure_but_session_start_has_a_skill():
    procedures = KIT / "docs" / "runbooks" / "procedures.md"
    sections = {re.sub(r"\s*\([^()]*\)$", "", m[1]) for m in re.finditer(r"^## (.+?)\s*$", procedures.read_text(encoding="utf-8"), re.MULTILINE)}
    wanted = sections - set(NOT_SKILLS)
    assert set(NOT_SKILLS) <= sections, "a section this test leaves out was renamed: update NOT_SKILLS"
    covered = {section for _, path, section in _pointers() if path == "docs/runbooks/procedures.md"}
    assert wanted <= covered, f"procedures with no skill: {sorted(wanted - covered)}"


def test_the_skills_copy_no_runbook_rows():
    """Pointers, not copies (CE-26): no skill carries a runbook table row."""
    for name, text in _skills().items():
        assert not re.search(r"^\|.*\|\s*$", text, re.MULTILINE), f"{name} holds a table"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _section_text(path: Path, section: str) -> str:
    """The text under a heading `_headings` matches, up to the next heading of its level or above."""
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^(#{2,3}) (.+?)\s*$", line)
        if m and section in (m[2], re.sub(r"\s*\([^()]*\)$", "", m[2])):
            level = len(m[1])
            end = next((j for j in range(i + 1, len(lines)) if re.match(rf"^#{{1,{level}}} ", lines[j])), len(lines))
            return "\n".join(lines[i + 1:end])
    raise AssertionError(f"{path} has no section {section!r}")


def _bullets(text: str) -> list[str]:
    """Every list item of a skill, its indented continuation lines joined on."""
    out = []
    for line in text.splitlines():
        if line.startswith("- "):
            out.append(line[2:])
        elif out and line.startswith("  ") and line.strip():
            out[-1] += " " + line.strip()
        elif line.strip():
            out.append(None)  # a paragraph ends the item before it
    return [b for b in out if b is not None]


def test_every_line_a_skill_adds_is_quoted_word_for_word_from_its_sections():
    """Pointers, not copies (CE-26): a skill's list of what sessions miss is quotes, not a
    restatement, so a changed runbook row cannot leave a stale skill line under a green gate.
    Each item, whitespace aside, is one excerpt of a section the skill points at, or several
    joined by ` ... ` that occur in that order in one section."""
    for name, text in _skills().items():
        _, _, body = text[4:].partition("\n---\n")
        assert not re.search(r"^\s*[*+] |^\s+- ", body, re.MULTILINE), f"{name}: a list item this test does not read"
        items = _bullets(body)
        assert items, f"{name} has no list: if that is meant, this test needs no quote check for it"
        sections = []
        for _, path, section in (p for p in _pointers() if p[0] == name):
            base = next(POINTER_ROOTS[p] / path[len(p):] for p in POINTER_ROOTS if path.startswith(p))
            sections.append(_flat(_section_text(base, section)))
        for item in items:
            fragments = [_flat(f) for f in item.split(" ... ")]

            def in_order(sec: str) -> bool:
                at = 0
                for f in fragments:
                    at = sec.find(f, at)
                    if at < 0:
                        return False
                    at += len(f)
                return True

            assert any(in_order(s) for s in sections), f"{name}: not word for word in its sections: {item!r}"


@pytest.mark.criterion("AC-221")
def test_the_close_comes_before_the_push_in_procedures_and_in_both_skills():
    """A push of `main` carries the close commit: § Push and CI says so before its first `git push`,
    and the clean-close and push-and-ci skills each quote it (CE-299)."""
    runbook = KIT / "docs" / "runbooks" / "procedures.md"
    push = _section_text(runbook, "Push and CI")
    at = push.index("run § Clean close first")
    pushes = [m.start() for m in re.finditer("`git push", push)]
    assert pushes and at < min(pushes), "a `git push` comes before the close that it must carry"
    assert "the close comes first and the push carries it" in _flat(_section_text(runbook, "Clean close"))
    for name, quoted in (("clean-close", "the close comes first and the push carries it"), ("push-and-ci", "run § Clean close first")):
        items = _bullets(_skills()[name][4:].partition("\n---\n")[2])
        assert any(quoted in _flat(item) for item in items), f"{name}: no item quotes {quoted!r}"


# -- init beside the plugin -------------------------------------------------------------------


def test_skip_settings_writes_no_hook_when_there_is_no_settings_file(tmp_path):
    """With the plugin carrying the hook, `init --skip-settings` must not write a second one."""
    out = B.init(tmp_path, {"task": "TK"}, skip_settings=True)
    assert not (tmp_path / B.SETTINGS).exists()
    assert (tmp_path / B.SETTINGS_IGNORE).read_bytes() == b"worktrees/\n"
    assert f"{B.SETTINGS} ({B.SKIP_ABSENT})" in out, out
    assert (tmp_path / "context.toml").is_file()
