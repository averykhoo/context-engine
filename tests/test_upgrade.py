"""``upgrade --dry-run`` on fixture repos (CE-242). Each test builds a small adopted repo and a small
engine clone (``U.CHECKOUT``), so none reads this repo's own notes, history or records; that the
parser reads the real notes is pinned in test_release_notes.py."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from context_engine import bootstrap as B
from context_engine import upgrade as U
from context_engine.cli import run
from context_engine.errors import Refusal

from conftest import sign_commits

BLOCK = f"{B.BEGIN}{B.bootloader_body()}{B.END}"
OLD_BLOCK = "<!-- context-engine kit 0.5 begin -->\nframework: 0.5\n\n@docs/framework/contract.md\n<!-- context-engine kit 0.5 end -->"


def git(root: Path, *args: str) -> str:
    p = subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *args], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


def commit(root: Path, msg: str) -> str:
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", msg)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture(scope="module")
def clone_tpl(tmp_path_factory):
    """An engine clone, built once: a base commit, the first step's, the pin, the second step's; the
    notes list both steps, newest first, and quote the form in a code span."""
    root = tmp_path_factory.mktemp("tpl") / "engine"
    root.mkdir()
    git(root, "init", "-q")
    base, one, pin, two = (commit(root, f"CE-{n}: step") for n in range(4))
    notes = root / U.NOTES
    notes.parent.mkdir(parents=True)
    notes.write_text(
        f"# Notes\n\nQuoted `**Upgrade (at {two[:7]}):**`.\n\n## 0.6\n\n"
        f"- **New thing.** Why. **Upgrade (at {two[:7]}):** do the\n  new `x` thing.\n"
        f"- **Quoting.** A step opens `**Upgrade (at {two[:7]}):**`.\n\n"
        f"## 0.5\n\n- **Old thing.** Why.\n  **Upgrade (at {one[:7]}):** do the old thing.\n",
        encoding="utf-8",
    )
    commit(root, "notes")
    return {"root": root, "base": base, "one": one, "pin": pin, "two": two}


@pytest.fixture(scope="module")
def repo_tpl(tmp_path_factory, clone_tpl):
    """A repo adopted at the pin under kit 0.5, built once: an old kit block and contract, no ACCEPTED in
    the decision enum, one runbook of the old kit's, one edited, one missing, and the pinned env."""
    root = tmp_path_factory.mktemp("tpl") / "repo"
    root.mkdir()
    git(root, "init", "-q")
    B.init(root, {"task": "TK"})
    claude = root / "CLAUDE.md"
    claude.write_text(claude.read_text(encoding="utf-8").replace(BLOCK, OLD_BLOCK).replace(B.GATE_PLACEHOLDER, "pytest"), encoding="utf-8")
    (root / B.CONTRACT_DEST).write_text("# old contract\n", encoding="utf-8")
    cfg = root / "context.toml"
    text = cfg.read_text(encoding="utf-8")
    assert '"ACCEPTED", ' in text
    cfg.write_text(text.replace('"ACCEPTED", ', ""), encoding="utf-8")
    site = root / B.ENGINE_ENV / "Lib" / "site-packages"
    info = site / "context_engine-0.5.0.dev0.dist-info"
    info.mkdir(parents=True)
    (info / "direct_url.json").write_text(json.dumps({"url": "https://x", "vcs_info": {"vcs": "git", "commit_id": clone_tpl["pin"]}}), encoding="utf-8")
    old = site / "context_engine" / "kit" / "docs" / "runbooks"
    old.mkdir(parents=True)
    for name in ("gate.md", "sabotage.md"):
        (old / name).write_text(f"LIVING. The old {name}.\n", encoding="utf-8")
    (root / "docs/runbooks/gate.md").write_text("LIVING. The old gate.md.\n", encoding="utf-8")  # the old kit's own text
    (root / "docs/runbooks/sabotage.md").write_text("LIVING. Our own sabotage.md.\n", encoding="utf-8")  # edited here
    (root / "docs/runbooks/release.md").unlink()
    old_agents = site / "context_engine" / "kit" / "agents"  # CE-359: the old kit's agent types, one still in the repo, one edited, one deleted
    old_agents.mkdir(parents=True)
    for name in ("worker.md", "reader.md", "watcher.md"):
        (old_agents / name).write_text(f"The old {name}.\n", encoding="utf-8")
    (root / ".claude/agents/worker.md").write_text("The old worker.md.\n", encoding="utf-8")
    (root / ".claude/agents/reader.md").write_text("Our own reader.md.\n", encoding="utf-8")
    (root / ".claude/agents/watcher.md").unlink()
    commit(root, "adopt")
    return root


def _copies(tmp_path, clone_tpl, repo_tpl, monkeypatch):
    """Own copies of both templates, with this module's engine clone pointed at the copy."""
    clone = {**clone_tpl, "root": tmp_path / "engine"}
    shutil.copytree(clone_tpl["root"], clone["root"])
    shutil.copytree(repo_tpl, tmp_path / "repo")
    monkeypatch.setattr(U, "CHECKOUT", clone["root"])
    return clone, tmp_path / "repo"


@pytest.fixture
def clone(tmp_path, clone_tpl, repo_tpl, monkeypatch):
    return _copies(tmp_path, clone_tpl, repo_tpl, monkeypatch)[0]


@pytest.fixture
def repo(tmp_path, clone_tpl, repo_tpl, monkeypatch, clone):
    return tmp_path / "repo"


@pytest.fixture(scope="module")
def shared(tmp_path_factory, clone_tpl, repo_tpl):
    """One report and one plain lint over an unchanged copy, for the tests that only read them."""
    tmp = tmp_path_factory.mktemp("shared")
    with pytest.MonkeyPatch.context() as mp:
        _, repo = _copies(tmp, clone_tpl, repo_tpl, mp)
        return {"clone": clone_tpl, "report": report(repo), "now": run(["--root", str(repo), "lint"])[1]}


def report(root: Path, *more: str) -> tuple[int, str]:
    return run(["--root", str(root), "upgrade", "--dry-run", *more])


def tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.mark.criterion("AC-276")
def test_it_names_only_the_steps_the_pin_lacks(shared, repo, clone):
    assert clone["pin"] == shared["clone"]["pin"]
    clone = shared["clone"]
    code, out = shared["report"]
    assert code == 0 and out.startswith(f"upgrade (dry run): {clone['pin'][:9]} (")
    assert "Release-note steps the pin lacks: 1\n" in out
    assert f"- at {clone['two'][:7]} (" in out and "): New thing.\n  do the new `x` thing.\n" in out
    assert "old thing" not in out and "warning:" not in out
    assert "Release-note steps the pin lacks: 2\n" in report(repo, "--from", clone["base"][:8])[1]
    assert "Release-note steps the pin lacks: 1\n" in report(repo, "--from", clone["one"])[1], "a pin at a step's own commit is past it"


@pytest.mark.criterion("AC-276")
def test_lint_is_the_one_the_upgraded_repo_will_have(shared):
    now = shared["now"]
    assert "enum has no ACCEPTED" not in now and "holds the kit 0.5 block" in now
    out = shared["report"][1].split("Lint under this engine: ")[1]
    assert "enum has no ACCEPTED" in out and "Remedy: add ACCEPTED" in out
    assert "holds the kit 0.5 block" not in out and "is not the installed engine's kit/contract.md" not in out


def test_kit_files_are_sorted_into_replaced_added_and_merge_by_hand(shared):
    out = shared["report"][1]
    assert "- CLAUDE.md: the kit 0.5 block is replaced\n" in out
    assert f"- {B.CONTRACT_DEST}: replaced whole\n" in out
    assert "- 1 runbook file(s) replaced with the kit's: docs/runbooks/gate.md\n" in out
    assert "- 1 runbook file(s) added by `context-engine init`: docs/runbooks/release.md\n" in out
    assert "- 1 runbook file(s) edited by this repo, merge by hand: docs/runbooks/sabotage.md\n" in out


def test_agent_types_are_sorted_like_the_runbooks_and_lint_stays_silent_about_them(shared):
    """CE-359: an unchanged copy of the old kit's is replaced, the repo's own is left for a merge by hand, a
    missing one is added; the kit's other three are already the repo's."""
    out = shared["report"][1]
    assert "- 1 agent type file(s) replaced with the kit's: .claude/agents/worker.md\n" in out
    assert "- 1 agent type file(s) added by `context-engine init`: .claude/agents/watcher.md\n" in out
    assert "- 1 agent type file(s) not the old kit's copy (changed here, or copied by hand), merge by hand: .claude/agents/reader.md\n" in out
    assert "agents" not in shared["now"], shared["now"]


@pytest.mark.criterion("AC-276")
def test_it_writes_nothing(repo):
    status = git(repo, "status", "--short", "--ignored")
    before = tree(repo)
    report(repo)
    assert tree(repo) == before
    assert git(repo, "status", "--short", "--ignored") == status


def test_an_ignored_file_makes_no_false_failure(repo):
    """The copy lints lack what git ignores; a routed path that exists only there is no failure."""
    (repo / ".gitignore").write_text((repo / ".gitignore").read_text(encoding="utf-8") + "local/\n", encoding="utf-8")
    (repo / "local").mkdir()
    (repo / "local" / "notes.md").write_text("LIVING. Local.\n", encoding="utf-8")
    cfg = repo / "context.toml"
    cfg.write_text(cfg.read_text(encoding="utf-8") + '\n[[routes]]\ncomponent = "Local"\npath = "local/notes.md"\nmode = "replaced"\n', encoding="utf-8")
    assert "local/notes.md" not in report(repo)[1]


def test_deprecated_config_and_an_empty_gate_are_named(repo):
    cfg = repo / "context.toml"
    text = cfg.read_text(encoding="utf-8")
    cfg.write_text(text.replace("\n[working]\n", '\n[working]\ndecision_index = "docs/idx.md"\n'), encoding="utf-8")
    out = report(repo)[1]
    assert "Config this engine no longer reads:\n- `[working] decision_index` is set" in out
    assert "sets no `[gate] command`" in out


def test_a_config_the_engine_refuses_leaves_a_partial_report_and_exits_1(repo):
    cfg = repo / "context.toml"
    cfg.write_text("[engine]\nno_such_key = 1\n" + cfg.read_text(encoding="utf-8").replace("[engine]\n", "", 1), encoding="utf-8")
    code, out = report(repo)
    assert code == 1 and "NOT CHECKED, because this engine refuses context.toml: " in out and "no_such_key" in out
    assert "Release-note steps the pin lacks: 1\n" in out
    assert "\nFramework " in out, "said even when the config is refused"


@pytest.mark.criterion("AC-297")
def test_the_report_says_whether_the_new_framework_is_beta_or_frozen(repo, tmp_path, monkeypatch):
    real = B.KIT

    def at(value):
        kit = tmp_path / f"kit-{value}"
        shutil.copytree(real, kit, dirs_exist_ok=True)
        p = kit / B.CONTRACT
        text, n = re.subn(r"(?m)^framework:.*$", f"framework: {value}", p.read_text(encoding="utf-8"))
        assert n == 1
        p.write_text(text, encoding="utf-8", newline="\n")
        monkeypatch.setattr(B, "KIT", kit)

    def said(copy):
        (repo / B.CONTRACT_DEST).write_text(f"# old contract\n\n{copy}\n", encoding="utf-8")
        out = report(repo)[1]
        [line] = [x for x in out.splitlines() if x.startswith(f"- {B.CONTRACT_DEST}: replaced whole")]
        return out.splitlines()[1], line.removeprefix(f"- {B.CONTRACT_DEST}: replaced whole")

    at("0.7-beta")
    second = "Framework 0.7-beta: a beta, so its contract may still change in place, and a repo on it copies the contract once more when it is frozen"
    assert said("framework: 0.7") == (second, " (0.7 -> 0.7-beta)")
    assert said("framework: 0.7-beta") == (second, "")
    at("0.7")
    assert said("framework: 0.7-beta") == ("Framework 0.7: frozen, so its contract changes only with a new version", " (0.7-beta -> 0.7)")


@pytest.mark.parametrize("case", ["installed", "shallow", "no pin", "unknown pin", "not adopted", "no flag"])
def test_what_it_cannot_answer_it_refuses_with_a_remedy(repo, clone, tmp_path, monkeypatch, case):
    argv = ["--root", str(repo), "upgrade", "--dry-run"]
    if case == "installed":
        monkeypatch.setattr(U, "CHECKOUT", repo / B.ENGINE_ENV / "Lib")
        want = "installed package"
    elif case == "shallow":
        git(tmp_path, "clone", "-q", "--depth", "1", clone["root"].as_uri(), "shallow")
        monkeypatch.setattr(U, "CHECKOUT", tmp_path / "shallow")
        want = "shallow"
    elif case == "no pin":
        next((repo / B.ENGINE_ENV).rglob("direct_url.json")).unlink()
        want = "names no engine commit"
    elif case == "unknown pin":
        argv += ["--from", "deadbeef"]
        want = "the pin deadbeef is no commit"
    elif case == "not adopted":
        (repo / "context.toml").unlink()
        want = "no adopted repo to upgrade"
    else:
        argv.remove("--dry-run")
        want = "only `upgrade --dry-run` is built"
    with pytest.raises(Refusal) as e:
        run(argv)
    assert want in e.value.message and e.value.remedy


def test_a_pin_outside_the_new_history_is_a_warning(repo, clone):
    git(clone["root"], "checkout", "-q", "-b", "side", clone["one"])
    side = commit(clone["root"], "side")
    git(clone["root"], "checkout", "-q", "-")
    assert "\nwarning: the pin is not in " in report(repo, "--from", side)[1]


def test_a_signed_engine_commit_is_dated_where_git_shows_signatures(clone, tmp_path_factory):
    sign_commits(clone["root"], tmp_path_factory.mktemp("gpg") / "gpg")
    assert re.fullmatch(r"\d{4}-\d\d-\d\d", U._date("HEAD"))
