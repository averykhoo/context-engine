"""plugin/scripts/cloud-setup (CE-387): in a Claude Code cloud session every checkout gets the engine its own CLAUDE.md
pins, from the plugin's launcher or an environment's setup script; it guesses nothing and never stops the session.
`python3` is a stand-in here, so nothing is downloaded: it makes an env whose `python` logs each pip call."""

import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "plugin" / "scripts" / "cloud-setup"
LAUNCHER = REPO / "plugin" / "scripts" / "ce-engine"
KIT_README = REPO / "src" / "context_engine" / "kit" / "README.md"
URL = "git+https://github.com/averykhoo/context-engine@"
SHA, OTHER = "8e253bb06120afb5b8d4afa6890585955ca3fce4", "9f01cf3a" * 5
SAID = "context-engine setup: "
# `python3 -I -m venv --clear <env>`: the env's python logs a pip call and does what $PIP_DOES says; as the engine it says so
PYTHON3 = """#!/bin/sh
for env; do :; done
rm -rf "$env"; mkdir -p "$env/bin"
cat > "$env/bin/python" <<'P'
#!/bin/sh
case " $* " in
  *" pip "*) echo "$*" >> "$PIP_LOG"; eval "$PIP_DOES"
    lib=${0%/bin/python}/lib/python3.12/site-packages/context_engine; mkdir -p "$lib"; : > "$lib/__init__.py" ;;
  *) echo "engine $0 $*" ;;
esac
P
chmod 755 "$env/bin/python"
"""
FAILS = "echo noise; echo 'no such ref'; exit 1"

pytestmark = pytest.mark.skipif(os.name == "nt", reason="a cloud session runs Linux")


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, check=True, capture_output=True, text=True).stdout


def _checkout(root: Path, claude_md: str | None, toml: bool = True) -> Path:
    root.mkdir(parents=True)
    (root / "README").write_text("x\n", encoding="utf-8")
    if toml:
        (root / "context.toml").write_text("", encoding="utf-8")
    if claude_md is not None:
        (root / "CLAUDE.md").write_bytes(claude_md.encode("utf-8"))
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "x")
    return root


def _clean(root: Path) -> bool:
    return _git(root, "status", "--porcelain", "--untracked-files=all") == ""


class Machine:
    """A cloud machine: its HOME, its folder of checkouts, and the stand-in python3 first on PATH."""

    def __init__(self, tmp: Path):
        self.tmp, self.work, self.home, self.log = tmp, tmp / "work", tmp / "home", tmp / "pip.log"
        for d in (self.work, self.home, tmp / "bin"):
            d.mkdir()
        self.fake("python3", PYTHON3)
        self.fake("git", f'#!/bin/sh\n[ "$1" != ls-remote ] || {{ eval "$NET_DOES"; exit; }}\nexec {shutil.which("git")} "$@"\n')
        self.log.write_text("", encoding="utf-8")

    def fake(self, name: str, text: str) -> None:
        (self.tmp / "bin" / name).write_text(text, encoding="utf-8")
        (self.tmp / "bin" / name).chmod(0o755)

    def env(self, **extra: str) -> dict:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CE_", "GIT_DIR", "GIT_WORK_TREE"))}
        path = f"{self.tmp / 'bin'}{os.pathsep}{env['PATH']}"
        return {**env, "PATH": path, "HOME": str(self.home), "PIP_LOG": str(self.log), "PIP_DOES": "", "NET_DOES": "", "GIT_CONFIG_COUNT": "0", "CLAUDE_CODE_REMOTE": "true", **extra}

    def engine(self, pin: str) -> Path:
        return self.home / ".venvs" / f"context-engine-{pin}" / "bin" / "python"

    def pips(self) -> list[str]:
        """The refs installed since the last look."""
        lines = self.log.read_text(encoding="utf-8").splitlines()
        self.log.write_text("", encoding="utf-8")
        assert all(ln.startswith("-I -m pip install ") and f" context-engine @ {URL}" in ln for ln in lines), lines
        return sorted(ln.rsplit("@", 1)[1] for ln in lines)

    def setup(self, cwd: Path | None = None, **extra: str) -> list[str]:
        """The lines the setup script printed by the time it ended, run as an environment runs it: its text, in the
        folder of checkouts. A file takes the output, since a pipe would also wait for what it left running."""
        out, err = self.tmp / "setup.out", self.tmp / "setup.err"
        with out.open("wb") as f, err.open("wb") as e:
            p = subprocess.run(["bash", "-c", SCRIPT.read_text(encoding="utf-8")], cwd=cwd or self.work, env=self.env(**extra), stdout=f, stderr=e, timeout=120)
        assert p.returncode == 0, err.read_text(encoding="utf-8")
        return sorted(out.read_text(encoding="utf-8").splitlines())

    def launch(self, root: Path, mode: str, **extra: str) -> subprocess.CompletedProcess:
        return subprocess.run(["sh", str(LAUNCHER), str(root), mode], cwd=self.tmp, env=self.env(**extra), input='{"source": "startup"}', capture_output=True, text=True, timeout=120)


@pytest.fixture
def cloud(tmp_path) -> Machine:
    return Machine(tmp_path)


def _pointer(root: Path) -> Path:
    return root / ".context-engine" / "engine-python"


# -- the script -------------------------------------------------------------------------------


def test_the_kit_readme_holds_the_script_verbatim_and_an_environment_can_hold_it():
    text = SCRIPT.read_bytes().decode("ascii")
    lines = text.splitlines()
    assert len(lines) <= 100 and max(map(len, lines)) <= 200
    assert all(c == "\n" or " " <= c <= "~" for c in text) and text.endswith("\nexit 0\n")
    assert f"\n```\n{text}```\n" in KIT_README.read_text(encoding="utf-8"), "copy plugin/scripts/cloud-setup into kit README § Cloud sessions"


def test_every_checkout_is_linked_to_its_own_pin_and_nothing_a_repo_tracks_changes(cloud):
    a = _checkout(cloud.work / "a", f'install "context-engine @ {URL}{SHA}"`.\nagain: {URL}{SHA}\n')
    b = _checkout(cloud.work / "b c", f"pip install 'context-engine @ {URL}v0.7.1'.\n")
    c = _checkout(cloud.work / "c", f"{URL}{SHA}\n")
    plain = _checkout(cloud.work / "plain", f"{URL}{SHA}\n", toml=False)
    assert cloud.setup(PIP_DOES="sleep 1") == [f"{SAID}./a: ready at {SHA}", f"{SAID}./b c: ready at v0.7.1", f"{SAID}./c: ready at {SHA}"]
    assert cloud.pips() == [SHA, "v0.7.1"], "one env per pin, shared"
    for root, pin in ((a, SHA), (b, "v0.7.1"), (c, SHA)):
        assert _pointer(root).read_text(encoding="utf-8") == f"{cloud.engine(pin)}\n" and cloud.engine(pin).is_file()
    assert all(_clean(r) for r in (a, b, c, plain)) and not (plain / ".context-engine").exists()


def test_a_fresh_clone_is_linked_without_an_install_and_a_moved_pin_is_followed(cloud):
    a = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    cloud.setup()
    assert cloud.pips() == [SHA]
    b = _checkout(cloud.work / "b", f"{URL}{SHA}\n")
    (a / "CLAUDE.md").write_text(f"{URL}{OTHER}\n", encoding="utf-8")
    assert cloud.setup() == [f"{SAID}./a: ready at {OTHER}", f"{SAID}./b: ready at {SHA}"]
    assert cloud.pips() == [OTHER]
    assert [_pointer(r).read_text(encoding="utf-8").strip() for r in (a, b)] == [str(cloud.engine(OTHER)), str(cloud.engine(SHA))]
    (b / "CLAUDE.md").write_text(f"{URL}{OTHER}\n", encoding="utf-8")
    cloud.setup()
    assert _pointer(b).read_text(encoding="utf-8").strip() == str(cloud.engine(OTHER)) and cloud.pips() == []


@pytest.mark.parametrize("gone", ["engine-pin", "lib/python3.12/site-packages/context_engine/__init__.py"])
def test_an_env_left_half_made_or_without_its_engine_is_built_again(gone, cloud):
    _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    cloud.setup()
    (cloud.engine(SHA).parents[1] / gone).unlink()
    cloud.pips()
    assert cloud.setup() == [f"{SAID}./a: ready at {SHA}"] and cloud.pips() == [SHA]


@pytest.mark.parametrize("claude_md, pin", [
    (f"`<pin>` = `{SHA}`, from the root\n\n    pip install \"context-engine @ {URL}<pin>\"\n", SHA),
    (f"**{URL}{SHA}** and _{URL}{SHA}_ |{URL}{SHA}|\r\n", SHA),
    (f"{URL.replace('engine@', 'engine.git@')}v0.7.0-rc.1.2.\n", "v0.7.0-rc.1.2"),
    (f"{URL}0.7.0b1\n", "0.7.0b1"),
], ids=["pin-equals", "markdown", "rc", "beta"])
def test_a_pin_is_read_in_each_form_a_repo_writes_it(claude_md, pin, cloud):
    _checkout(cloud.work / "a", claude_md)
    assert cloud.setup() == [f"{SAID}./a: ready at {pin}"] and cloud.pips() == [pin]


@pytest.mark.parametrize("claude_md, why", [
    (None, "names no pin"),
    (f"{URL}<tag-or-commit-sha>\n", "names no pin"),
    (f"{URL}{SHA}\n{URL}{OTHER}\n", "names more than one pin"),
    (f"{URL}{SHA}\n`<pin>` = `{OTHER}`\n", "names more than one pin"),
    (f"{URL}main\n", "neither a tag nor a commit id"),
    (f"{URL}{SHA};x\n", "neither a tag nor a commit id"),
    (f"{URL}--upgrade\n", "neither a tag nor a commit id"),
    (f"{URL}main@{SHA}\n", "neither a tag nor a commit id"),
], ids=["no-file", "placeholder", "two", "two-forms", "branch", "tail", "option", "two-ats"])
def test_a_pin_that_is_missing_or_unclear_is_said_and_never_guessed(claude_md, why, cloud):
    root = _checkout(cloud.work / "a", claude_md)
    (line,) = cloud.setup()
    assert line.startswith(f"{SAID}./a: not set up: ") and why in line, line
    assert cloud.pips() == [] and not (root / ".context-engine").exists()


def test_a_failed_install_is_one_line_and_leaves_no_env(cloud):
    a = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    assert cloud.setup(PIP_DOES=FAILS) == [f"{SAID}./a: not set up: installing {SHA} failed: no such ref"]
    assert cloud.setup(PIP_DOES="exit 1") == [f"{SAID}./a: not set up: installing {SHA} failed: no reason given"]
    assert not cloud.engine(SHA).parents[1].exists() and not _pointer(a).exists() and _clean(a)


CHILD_ONLY = f"""#!{sys.executable}
import os, subprocess, sys
os.setpgid(0, 0)
p = subprocess.Popen(sys.argv[4:])
try:
    sys.exit(p.wait(float(sys.argv[3])))
except subprocess.TimeoutExpired:
    p.kill()
    sys.exit(137)
"""


@pytest.mark.parametrize("timeout", [None, CHILD_ONLY], ids=["this-machine's", "kills-its-child-only"])
def test_an_install_that_hangs_is_stopped_and_said_so(timeout, cloud):
    """Even one that ignores SIGTERM, and nothing of it runs on, whichever `timeout` the machine has: its beat stops."""
    if timeout:
        cloud.fake("timeout", timeout)
    _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    beat = cloud.tmp / "beat"
    began = time.monotonic()
    assert cloud.setup(CE_SETUP_LIMIT="1", PIP_DOES=f"trap '' TERM; for i in $(seq 100); do echo >> '{beat}'; sleep 0.2; done") == [f"{SAID}./a: not set up: stopped after 1 seconds"]
    assert time.monotonic() - began < 15
    beats = beat.stat().st_size
    time.sleep(1)
    assert beat.stat().st_size == beats, "the install runs on"
    assert cloud.setup() == [f"{SAID}./a: ready at {SHA}"], "the next run builds it whole"


def test_a_network_that_does_not_answer_is_said_before_any_install(cloud):
    _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    assert cloud.setup(NET_DOES="exit 128") == [f"{SAID}./a: not set up: installing {SHA} failed: github.com does not answer"]
    assert cloud.pips() == []
    began = time.monotonic()
    cloud.setup(NET_DOES="exec sleep 60")
    assert time.monotonic() - began < 50 and cloud.pips() == []


def test_what_an_install_leaves_running_does_not_hold_the_lock(cloud):
    _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    cloud.setup(PIP_DOES="sleep 30 > /dev/null 2>&1 &")
    _checkout(cloud.work / "b", f"{URL}{SHA}\n")
    assert cloud.setup(CE_SETUP_LIMIT="10") == [f"{SAID}./{r}: ready at {SHA}" for r in "ab"]


def test_ready_is_said_only_where_the_launcher_finds_an_engine(cloud):
    """The launcher reads a pointer file first, whatever env lies beside it; a pointer that is a folder it passes over."""
    root = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    env = root / ".context-engine" / "env" / "bin"
    env.mkdir(parents=True)
    (env / "python").write_text("#!/bin/sh\necho own\n", encoding="utf-8")
    (env / "python").chmod(0o755)
    _pointer(root).write_text("/gone/python\n", encoding="utf-8")
    assert cloud.setup() == [f"{SAID}./a: ready at {SHA}"]
    assert _pointer(root).read_text(encoding="utf-8") == f"{cloud.engine(SHA)}\n"
    _pointer(root).unlink()
    _pointer(root).mkdir()
    assert cloud.setup() == [f"{SAID}./a: ready, by its own env"] and cloud.launch(root, "orient").stdout == "own\n"
    shutil.rmtree(env.parent)
    assert cloud.setup() == [f"{SAID}./a: not set up: its .context-engine/engine-python is a folder"]
    assert list(_pointer(root).iterdir()) == []


@pytest.mark.parametrize("name", [".context-engine", ".context-engine/engine-python", ".context-engine/.gitignore"])
def test_nothing_is_written_through_a_symlink(name, cloud):
    root = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    victim = cloud.tmp / "victim"
    victim.mkdir()
    if name != ".context-engine":
        (root / ".context-engine").mkdir()
    (root / name).symlink_to(victim if name == ".context-engine" else victim / "new")
    (line,) = cloud.setup()
    assert line == f"{SAID}./a: not set up: its .context-engine holds a symlink"
    assert list(victim.iterdir()) == [] and cloud.pips() == [] and (root / name).is_symlink()


def test_a_repo_that_tracks_the_pointer_is_left_alone(cloud):
    root = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    (root / ".context-engine").mkdir()
    _pointer(root).write_text("C:/x/python.exe\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "y")
    assert cloud.setup() == [f"{SAID}./a: not set up: it tracks files in .context-engine"]
    assert _clean(root) and cloud.pips() == []


def test_the_start_folder_may_be_the_checkout_and_none_at_all_is_said(cloud):
    assert cloud.setup() == [f"{SAID}no checkout with a context.toml in {cloud.work}"]
    root = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    assert cloud.setup(cwd=root) == [f"{SAID}.: ready at {SHA}"] and _pointer(root).is_file()


OWN_SCRIPT = """touch ran-here; echo first; echo last
mkdir -p engine/.context-engine; command -v sh > engine/.context-engine/engine-python
"""


def _like_the_engines_own(cloud, fails: bool, origin: str) -> None:
    root = _checkout(cloud.work / "engine", f"{URL}{SHA}\n")
    _git(root, "remote", "add", "origin", origin)
    (root / "src" / "context_engine").mkdir(parents=True)
    (root / "tools").mkdir()
    (root / "tools" / "cloud_setup.sh").write_text(OWN_SCRIPT + f"exit {int(fails)}\n", encoding="utf-8")


@pytest.mark.parametrize("fails, origin", [(False, "https://github.com/averykhoo/context-engine"),
                                           (False, "http://local_proxy@127.0.0.1:41234/git/averykhoo/context-engine"),
                                           (True, "ssh://git@github.com/averykhoo/context-engine.git"),
                                           (True, "git@github.com:averykhoo/context-engine.git")])
def test_the_engines_own_repo_runs_its_own_script(fails, origin, cloud):
    _like_the_engines_own(cloud, fails, origin)
    said = "not set up: tools/cloud_setup.sh failed: last" if fails else "ready, from its own source"
    assert cloud.setup() == [f"{SAID}./engine: {said}"] and cloud.pips() == []
    assert (cloud.work / "ran-here").exists()


def test_the_engines_own_script_that_links_nothing_is_not_called_ready(cloud):
    _like_the_engines_own(cloud, False, "https://github.com/averykhoo/context-engine")
    (cloud.work / "engine" / "tools" / "cloud_setup.sh").write_text("exit 0\n", encoding="utf-8")
    assert cloud.setup() == [f"{SAID}./engine: not set up: tools/cloud_setup.sh linked no engine"]


@pytest.mark.parametrize("origin", ["https://github.com/someone/context-engine", "https://github.com/averykhoo/context-engine-x",
                                    "https://example.com/averykhoo/context-engine", "https://github.com/x/averykhoo/context-engine",
                                    "https://example.com/github.com/averykhoo/context-engine", "/srv/averykhoo/context-engine"])
def test_a_repo_only_laid_out_like_the_engines_own_never_has_its_script_run(origin, cloud):
    _like_the_engines_own(cloud, False, origin)
    assert cloud.setup() == [f"{SAID}./engine: ready at {SHA}"]
    assert not (cloud.work / "ran-here").exists()


def test_a_folder_inside_the_engines_clone_is_not_the_engines_repo(cloud):
    _like_the_engines_own(cloud, False, "https://github.com/averykhoo/context-engine")
    inner = cloud.work / "engine" / "engine"
    (inner / "tools").mkdir(parents=True)
    (inner / "context.toml").write_text("", encoding="utf-8")
    (inner / "CLAUDE.md").write_text(f"{URL}{SHA}\n", encoding="utf-8")
    (inner / "tools" / "cloud_setup.sh").write_text(OWN_SCRIPT, encoding="utf-8")
    (cloud.work / "engine" / "context.toml").unlink()
    assert cloud.setup(cwd=cloud.work / "engine") == [f"{SAID}./engine: ready at {SHA}"]


# -- the launcher in a cloud session ----------------------------------------------------------


def test_orient_and_the_server_starting_together_install_once_and_both_run(cloud):
    root = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    with ThreadPoolExecutor(2) as ex:
        orient, mcp = ex.map(lambda m: cloud.launch(root, m, PIP_DOES="sleep 2"), ("orient", "mcp"))
    assert cloud.pips() == [SHA], "one installs, the other waits"
    py = cloud.engine(SHA)
    first, second = orient.stdout.splitlines()
    assert first.startswith(f"context-engine plugin: in this cloud session the engine's interpreter is {py};"), orient
    assert second == f"engine {py} -m context_engine --root {root} orient"
    assert mcp.stdout == f"engine {py} -m context_engine.mcp --root {root}\n", "nothing but the server writes its stdout"
    assert orient.returncode == mcp.returncode == 0 and _clean(root)


def test_a_slow_install_tells_the_session_how_to_get_the_engines_tools(cloud):
    root = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    assert "reconnect the server" not in cloud.launch(root, "orient").stdout
    cloud.fake("date", '#!/bin/sh\nn=$(cat "$HOME/n" 2>/dev/null || echo 0); echo $((n + 30)) | tee "$HOME/n"\n')
    assert f"reconnect the server (/mcp) or use the CLI, {cloud.engine(SHA)} -m context_engine." in cloud.launch(root, "orient").stdout


def test_only_a_cloud_sessions_start_installs(cloud):
    root = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    for mode in ("pre-tool-use", "stop"):
        p = cloud.launch(root, mode)
        assert (p.returncode, p.stdout) == (0, ""), p
    p = cloud.launch(root, "orient", CLAUDE_CODE_REMOTE="")
    assert p.stdout.startswith("context-engine plugin: orient did not run: no engine env at "), p
    assert cloud.launch(root, "mcp", CLAUDE_CODE_REMOTE="").returncode == 1
    assert cloud.pips() == [] and not (root / ".context-engine").exists()


def test_a_failure_gives_the_scripts_reason_and_the_usual_message(cloud):
    root = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    why = f"{SAID}{root}: not set up: installing {SHA} failed: no such ref\n"
    orient, mcp = (cloud.launch(root, m, PIP_DOES=FAILS) for m in ("orient", "mcp"))
    assert orient.returncode == 0 and orient.stdout.startswith(f"{why}context-engine plugin: orient did not run: "), orient
    assert mcp.returncode == 1 and mcp.stdout == "" and mcp.stderr.startswith(f"{why}context-engine plugin: the MCP server did not start: "), mcp


def test_the_launcher_follows_a_moved_pin_but_never_replaces_an_engine_it_did_not_link(cloud):
    root = _checkout(cloud.work / "a", f"{URL}{SHA}\n")
    cloud.launch(root, "orient")
    (root / "CLAUDE.md").write_text(f"{URL}{OTHER}\n", encoding="utf-8")
    failed = cloud.launch(root, "orient", PIP_DOES=FAILS).stdout
    assert "no such ref" in failed and f"engine {cloud.engine(SHA)} " in failed, "a failure keeps the engine that works"
    assert f"engine {cloud.engine(OTHER)} " in cloud.launch(root, "orient").stdout
    own = cloud.tmp / "own-python"
    own.write_bytes(cloud.engine(SHA).read_bytes())
    own.chmod(0o755)
    _pointer(root).write_text(f"{own}\n", encoding="utf-8")
    cloud.pips()
    (root / "CLAUDE.md").write_text(f"{URL}v9.9\n", encoding="utf-8")
    assert cloud.launch(root, "orient").stdout == f"engine {own} -m context_engine --root {root} orient\n"
    assert cloud.setup() == [f"{SAID}./a: ready, by its own pointer"]
    _pointer(root).unlink()
    env = root / ".context-engine" / "env" / "bin"
    env.mkdir(parents=True)
    own.rename(env / "python")
    assert cloud.launch(root, "orient").stdout.startswith(f"engine {env / 'python'} ")
    assert cloud.setup() == [f"{SAID}./a: ready, by its own env"] and cloud.pips() == []


def test_the_hooks_time_limit_outlasts_the_installs():
    (entry,) = json.loads((REPO / "plugin" / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    (hook,) = entry["hooks"]
    assert "limit=${CE_SETUP_LIMIT:-240} " in SCRIPT.read_text(encoding="utf-8") and hook["timeout"] >= 240 + 10 + 30
