import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from context_engine.store import Store
from context_engine.scope_guard import pytest_runtest_makereport, pytest_runtest_protocol  # noqa: F401  (CE-78: a test that reads what the code scope excludes fails)

REPO = Path(__file__).resolve().parents[1]
SESSION = "2026-10-08c"
ACTOR = "claude-code/test"
WORKER = Path(__file__).with_name("_worker.py")
# Who is running the tests is not the tests' business (CE-347): a lead's CE_AGENT makes session_start refuse.
# By name, never by prefix: CE_GATE_PART and CE_SCOPE_GUARD are the scope guard's.
CALLER_ENV = ("CE_SESSION", "CE_ACTOR", "CE_AGENT", "CE_CO_AUTHOR", "CLAUDE_CODE_SESSION_ID")
for _v in CALLER_ENV:
    os.environ.pop(_v, None)
# An owner question's body with the three parts `ask new` requires (FRAMEWORK §5.3, CE-44)
ASK_BODY = """**Question:** which way?

**Context:** a fixture's question, filed to exercise the engine.

**Options:**

- A. this way
- B. that way

**Recommendation:** A, since it is the shorter way round.

## Log
"""

CONFIG = {
    "engine": {"oplog": "ops.jsonl", "lockfile": ".context/engine.lock", "bundles": ["docs/decisions", "tasks"]},
    "kinds": {
        "decision": {
            "type": "Decision",
            "prefix": "DEC",
            "dir": "docs/decisions",
            "mode": "append-only",
            "required": ["title", "decision_status"],
            "enums": {"decision_status": ["BUILT", "PROVISIONAL", "DEFERRED", "SUPERSEDED", "REJECTED"]},
        },
        "task": {
            "type": "Task",
            "prefix": "CE",
            "dir": "tasks",
            "mode": "replaced",
            "required": ["title", "pri", "state"],
            "enums": {"pri": ["NOW", "NEXT", "LATER", "SOMEDAY"], "state": ["open", "closed"]},
            "extra_dirs": ["tasks/closed"],
        },
    },
}


@pytest.fixture(autouse=True)
def _no_machine_git_config(tmp_path_factory, monkeypatch):
    """Git in a test, and in every process a test starts, reads neither the machine's system
    config nor the user's global one (CE-67): a GitHub runner's `/etc/gitconfig` trusts every
    directory (`safe.directory = *`) and Git for Windows' turns on `core.autocrlf`, so a test that
    leans on either is green on one machine and red on the other."""
    empty = tmp_path_factory.getbasetemp() / "gitconfig-global"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))


@pytest.fixture(autouse=True)
def _no_machine_claude_home(tmp_path_factory, monkeypatch):
    """``init`` reads the user's Claude Code settings (CE-382): point it at a directory that does not
    exist, outside a cloud session, so a test answers alike on every machine and never sees theirs."""
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path_factory.getbasetemp() / "no-claude-home"))
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)  # CE-392: a close never counts the real session


@pytest.fixture
def repo(tmp_path):
    """An empty target repo with a context.toml; returns a Store on it."""
    (tmp_path / "context.toml").write_text(_toml(CONFIG), encoding="utf-8")
    return Store(tmp_path)


def _toml(d, prefix=""):
    """Just enough TOML for CONFIG (tables, strings, lists, inline tables of lists)."""
    out, tables = [], []
    for k, v in d.items():
        if isinstance(v, dict) and not (prefix and k == "enums"):
            tables.append((k, v))
        else:
            out.append(f"{_key(k)} = {_val(v)}")
    text = "\n".join(out) + "\n"
    for k, v in tables:
        name = f"{prefix}.{k}" if prefix else k
        text += f"[{name}]\n" + _toml(v, name)
    return text


def _key(k: str) -> str:
    """A bare key where TOML allows one, else a quoted one (`"docs/v0.*.md"`)."""
    return k if all(c.isalnum() or c in "_-" for c in k) else f'"{k}"'


def _val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, list):
        return "[" + ", ".join(_val(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{_key(k)} = {_val(x)}" for k, x in v.items()) + " }"
    return str(v)


def sign_commits(root: Path, program: Path) -> None:
    """From now on every commit in ``root`` is signed, and `git log` shows each check, as a user's own
    settings can ask. ``program`` stands in for gpg: a stub that signs anything and finds it good."""
    program.write_bytes(b"""#!/bin/sh
case "$*" in *--verify*) echo 'gpg: Good signature' >&2; echo '[GNUPG:] GOODSIG 1 x'; exit 0;; esac
cat >/dev/null
echo '[GNUPG:] SIG_CREATED D' >&2
printf '%s\\n' '-----BEGIN PGP SIGNATURE-----' '' x '-----END PGP SIGNATURE-----'
""")
    program.chmod(0o755)
    for key, value in (("gpg.program", program.as_posix()), ("commit.gpgsign", "true"), ("log.showSignature", "true")):
        subprocess.run(["git", "config", key, value], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "signed", "-m", "Session: none"], cwd=root, check=True)
    shown = subprocess.run(["git", "log", "-1", "--format=%s"], cwd=root, check=True, capture_output=True, text=True).stdout
    assert shown != "signed\n" and shown.endswith("signed\n"), shown  # the premise: git does write the check's text


def run_workers(root: Path, jobs: list[list[str]]) -> None:
    """Start one OS process per job, release them together, and require every one to succeed."""
    gate = root / "go"
    procs = [
        subprocess.Popen([sys.executable, str(WORKER), str(root), str(gate), *job], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for job in jobs
    ]
    time.sleep(0.5)  # let every process import and reach the gate
    gate.write_text("go")
    for p in procs:
        out, _ = p.communicate(timeout=120)
        assert p.returncode == 0, out


@pytest.fixture
def workers():
    return run_workers


def _pause_record(eng, paused, actor="claude-code/test"):
    """An open pause record of session ``paused``, written at the store (no git needed). `session pause`
    refuses a session without one (CE-293), so a test that pauses writes this first."""
    return eng.store.new("pause", {"title": "half-built", "session": paused, "state": "open", "created": "2026-10-08", "branch": "main", "resume_step": "run the gate",
                                   "uncommitted": [], "evidence": "none", "deferred": []}, "**In flight:** x\n\n**Resume step:** y\n", session=paused, actor=actor)


@pytest.fixture(autouse=True)
def _no_network_no_credential(monkeypatch):
    """No test reaches GitHub or the machine's credential store (CE-339): `ci._get` raises, `ci._token` finds
    none, and the token variables are unset. A test that needs the CI reader patches `ci._get` itself."""
    from context_engine import ci

    def no_network(url, headers):
        raise AssertionError("a test reached the network")

    monkeypatch.setattr(ci, "_get", no_network)
    monkeypatch.setattr(ci, "_token", lambda: None)
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
