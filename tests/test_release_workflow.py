"""The release and ci-cleanup workflows (CE-365, DEC-481): their triggers and permissions are pinned, and their steps run
for real against a temporary origin."""

import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
from pathlib import Path

import pytest
from ruamel.yaml import YAML

from context_engine import ci

REPO = Path(__file__).resolve().parents[1]
WORKFLOWS = REPO / ".github" / "workflows"
GATE = ".github/workflows/gate.yml"
INPUTS = {"VERSION": "${{ inputs.version }}", "SHA": "${{ inputs.sha }}"}


def _load(name: str) -> dict:
    return YAML(typ="safe").load((WORKFLOWS / name).read_text(encoding="utf-8"))


def _tool(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(cwd, *args, ok=True) -> str:
    p = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, capture_output=True, text=True)
    assert p.returncode == 0 or not ok, (args, p.stderr)
    return p.stdout.strip()


def _refs(origin) -> dict[str, str]:
    lines = _git(origin, "for-each-ref", "--format=%(refname) %(objectname)").splitlines()
    return dict(line.split() for line in lines)


@pytest.fixture
def world(tmp_path):
    """A bare origin and a clone of it: main holds versions 1.2.0b1 (old) then 1.2.0 (new); 1.3.0 (side) is not on main."""
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(tmp_path, "clone", "-q", str(origin), str(work))
    _git(work, "checkout", "-q", "-B", "main")
    (work / "context.toml").write_text(f'[gate.ci]\nworkflow = "{GATE}"\n', encoding="utf-8")
    shas = {}
    for name, version in (("old", "1.2.0b1"), ("new", "1.2.0"), ("side", "1.3.0")):
        if name == "side":
            _git(work, "checkout", "-q", "-b", "side")
        (work / "pyproject.toml").write_text(f'[project]\nname = "x"\nversion = "{version}"\n', encoding="utf-8")
        _git(work, "add", "-A")
        _git(work, "commit", "-q", "-m", version)
        shas[name] = _git(work, "rev-parse", "HEAD")
    _git(work, "push", "-q", "origin", "main", "side")
    _git(work, "checkout", "-q", "main")
    return origin, work, shas


# -- release: the read-only checks -----------------------------------------------------------------

REVIEWED = {"protection_rules": [{"type": "required_reviewers", "reviewers": [{"type": "User"}]}]}


def _check(monkeypatch, capsys, world, runs=({},), http=200, environment=(200, REVIEWED), **env):
    """Run the check job's script on ``world`` with GitHub's two answers faked: (exit code, output). Each of ``runs`` is what
    that run changes in a green push run."""
    _, work, shas = world
    env = {"VERSION": "1.2.0", "SHA": shas["new"], "GITHUB_REF": "refs/heads/main", "GITHUB_REPOSITORY": "o/r", **env}
    run = {"id": 1, "head_sha": env["SHA"], "path": GATE, "status": "completed", "conclusion": "success",
           "event": "push", "head_repository": {"full_name": "o/r"}}

    def get(url, headers):
        if "/actions/runs?" in url:
            return http, {}, json.dumps({"workflow_runs": [{**run, **change} for change in runs]}).encode()
        assert url == "https://api.github.com/repos/o/r/environments/release", url
        if isinstance(environment, Exception):
            raise environment
        return environment[0], {}, json.dumps(environment[1]).encode()

    monkeypatch.setattr(ci, "_get", get)
    before = _refs(world[0])
    code = _tool("release_check").main(work, env)
    assert _refs(world[0]) == before, "the check writes nothing"
    return code, capsys.readouterr().out


def test_the_release_check_passes_a_green_commit_on_main_with_its_version(monkeypatch, capsys, world):
    shas = world[2]
    assert _check(monkeypatch, capsys, world) == (0, f"ok: {shas['new']} may be tagged v1.2.0\n")
    assert _check(monkeypatch, capsys, world, SHA=shas["old"], VERSION="1.2.0b1")[0] == 0, "an older commit on main"


def test_the_release_check_refuses_a_commit_not_on_main(monkeypatch, capsys, world):
    code, out = _check(monkeypatch, capsys, world, SHA=world[2]["side"], VERSION="1.3.0")
    assert code == 1 and "is not a commit on main" in out, out


def test_the_release_check_refuses_a_hash_that_names_a_tag_object_not_a_commit(monkeypatch, capsys, world):
    _git(world[1], "tag", "-a", "note", "-m", "note", world[2]["new"])
    code, out = _check(monkeypatch, capsys, world, SHA=_git(world[1], "rev-parse", "note"))
    assert code == 1 and "is not a commit on main" in out, out


@pytest.mark.parametrize("bad", ["short", "upper", "newline", "main", ""])
def test_the_release_check_refuses_anything_but_a_full_hash(monkeypatch, capsys, world, bad):
    new = world[2]["new"]
    sha = {"short": new[:12], "upper": "A" * 40, "newline": new + "\n"}.get(bad, bad)
    code, out = _check(monkeypatch, capsys, world, SHA=sha)
    assert code == 1 and "is not a full 40-character" in out, out


@pytest.mark.parametrize("bad", ["1.2", "v1.2.0", "1.2.0.dev0", "1.2.0\n", "1.2.0 --force", '1.2.0"; exit 0; "', ""])
def test_the_release_check_refuses_a_version_outside_the_pattern(monkeypatch, capsys, world, bad):
    code, out = _check(monkeypatch, capsys, world, VERSION=bad)
    assert code == 1 and "is not N.N.N" in out, out


def test_the_release_check_refuses_another_version_than_the_commit_s(monkeypatch, capsys, world):
    code, out = _check(monkeypatch, capsys, world, SHA=world[2]["old"])
    assert code == 1 and "says version 1.2.0b1, not 1.2.0" in out, out


def test_the_release_check_refuses_a_tag_origin_already_has(monkeypatch, capsys, world):
    origin, _, shas = world
    _git(origin, "tag", "v1.2.0", shas["old"])  # on origin only, as another session's tag is
    code, out = _check(monkeypatch, capsys, world)
    assert code == 1 and "tag v1.2.0 already exists" in out, out


def test_the_release_check_refuses_a_commit_whose_workflow_files_are_not_main_s(monkeypatch, capsys, world):
    """GitHub is reported to refuse that tag from the job's token, after the owner approved it."""
    _, work, shas = world
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "gate.yml").write_text("on: push\n", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "workflow")
    tip = _git(work, "rev-parse", "HEAD")
    _git(work, "push", "-q", "origin", "main")
    _git(work, "reset", "-q", "--hard", shas["new"])  # origin's main decides, not the checkout
    code, out = _check(monkeypatch, capsys, world)
    assert code == 1 and "(.github/workflows/gate.yml)" in out and "reported, not proven" in out, out
    assert f"git tag v1.2.0 {shas['new']} && git push origin v1.2.0" in out, out
    assert _check(monkeypatch, capsys, world, SHA=tip)[0] == 0, "the tip has main's own"


@pytest.mark.parametrize("runs,state", [
    ([{"conclusion": "failure"}], "red"),
    ([], "absent"),
    ([{"status": "in_progress", "conclusion": None}], "running"),
    ([{"event": "pull_request"}], "absent"),
    ([{"conclusion": "failure"}, {"id": 2, "event": "pull_request"}], "red"),
], ids=["red", "none", "running", "pull-request", "pull-request-after-red"])
def test_the_release_check_refuses_a_commit_ci_is_not_green_on(monkeypatch, capsys, world, runs, state):
    code, out = _check(monkeypatch, capsys, world, runs=runs)
    assert code == 1 and f"CI is {state} on" in out, out


def test_the_release_check_takes_a_run_started_by_hand_and_ignores_a_pull_request_s(monkeypatch, capsys, world):
    runs = [{"event": "workflow_dispatch"}, {"id": 2, "event": "pull_request", "conclusion": "failure"}]
    assert _check(monkeypatch, capsys, world, runs=runs)[0] == 0


def test_the_release_check_refuses_when_ci_cannot_be_read(monkeypatch, capsys, world):
    code, out = _check(monkeypatch, capsys, world, http=500)
    assert code == 1 and "CI could not be read (HTTP 500)" in out, out


@pytest.mark.parametrize("answer,says", [
    ((404, {}), "HTTP 404"),
    ((403, REVIEWED), "HTTP 403"),
    ((200, {"protection_rules": []}), "no required reviewer"),
    ((200, {"protection_rules": [{"type": "branch_policy"}]}), "no required reviewer"),
    ((200, {"protection_rules": [{"type": "required_reviewers", "reviewers": []}]}), "no required reviewer"),
    (TimeoutError("slow"), "TimeoutError"),
], ids=["missing", "forbidden", "unprotected", "branches-only", "no-names", "offline"])
def test_the_release_check_refuses_an_environment_without_a_required_reviewer(monkeypatch, capsys, world, answer, says):
    """GitHub creates an environment a job names and nobody made, with no protection: the tag job would then run unapproved."""
    code, out = _check(monkeypatch, capsys, world, environment=answer)
    assert code == 1 and says in out, out


def test_the_release_check_refuses_a_run_started_from_another_branch(monkeypatch, capsys, world):
    code, out = _check(monkeypatch, capsys, world, GITHUB_REF="refs/heads/side")
    assert code == 1 and "start the workflow from main" in out, out


# -- release: the tag step, and the file -----------------------------------------------------------


def _bash() -> str:
    """Git's own bash on Windows, where a bare `bash` may be WSL's; `bash` elsewhere."""
    own = Path(_git(REPO.parent, "--exec-path")).parents[2] / "bin" / "bash.exe"
    return str(own) if own.exists() else "bash"


def _tag(world, sha: str, version="1.2.0"):
    """Run the tag job's shell step as the runner does (`bash -e <file>`) in the clone."""
    step = _load("release.yml")["jobs"]["tag"]["steps"][-1]
    script = world[1].parent / "step.sh"
    script.write_text(step["run"], encoding="utf-8", newline="\n")
    env = {**os.environ, "VERSION": version, "SHA": sha}
    return subprocess.run([_bash(), "-e", str(script)], cwd=world[1], env=env, capture_output=True, text=True)


def test_the_tag_step_creates_the_tag_on_that_commit_and_nothing_else(world):
    origin, _, shas = world
    before = _refs(origin)
    p = _tag(world, shas["old"])
    assert p.returncode == 0, p.stderr
    assert _refs(origin) == {**before, "refs/tags/v1.2.0": shas["old"]}


@pytest.mark.parametrize("at", ["old", "new"])
def test_the_tag_step_refuses_a_tag_made_while_it_waited_for_approval(world, at):
    """Even on the same commit, where a push would answer that everything is up to date."""
    origin, _, shas = world
    _git(origin, "tag", "v1.2.0", shas[at])
    before = _refs(origin)
    p = _tag(world, shas["new"])
    assert p.returncode == 1 and "refused: tag v1.2.0 exists" in p.stdout, (p.stdout, p.stderr)
    assert _refs(origin) == before


def test_the_tag_step_refuses_when_origin_cannot_be_read(world):
    _git(world[1], "remote", "set-url", "origin", str(world[1].parent / "gone.git"))
    p = _tag(world, world[2]["new"])
    assert p.returncode == 1 and "origin could not be read" in p.stdout, (p.stdout, p.stderr)


def test_the_release_workflow_starts_by_hand_only_and_writes_only_in_the_approved_job():
    wf = _load("release.yml")
    assert set(wf["on"]) == {"workflow_dispatch"}, wf["on"]
    assert wf["run-name"] == "release ${{ toJSON(inputs.version) }} at commit ${{ toJSON(inputs.sha) }}", "quoted, on the approval page"
    inputs = wf["on"]["workflow_dispatch"]["inputs"]
    assert {k: v["required"] for k, v in inputs.items()} == {"version": True, "sha": True}
    assert wf["permissions"] == {} and wf["concurrency"] == {"group": "release", "cancel-in-progress": False}
    check, tag = wf["jobs"]["check"], wf["jobs"]["tag"]
    assert set(wf["jobs"]) == {"check", "tag"}
    assert check["permissions"] == {"contents": "read", "actions": "read"} and "environment" not in check
    assert tag["permissions"] == {"contents": "write"} and tag["environment"] == "release" and tag["needs"] == "check"
    assert [s["run"] for s in check["steps"] if "run" in s] == ["python tools/release_check.py"]
    assert check["steps"][-1]["env"] == {**INPUTS, "GITHUB_TOKEN": "${{ github.token }}", "PYTHONPATH": "src"}


def test_the_job_that_can_tag_runs_git_alone():
    """The released commit may be main's tip, so no file of the checkout runs beside the write token."""
    checkout, step = _load("release.yml")["jobs"]["tag"]["steps"]
    assert checkout["uses"].startswith("actions/checkout@") and step["env"] == INPUTS
    words = {line.split()[0] for line in step["run"].splitlines()}
    assert words == {'tag="v$VERSION"', "found=0", "git", "if", "echo", "exit", "fi"}, words
    assert "--force" not in step["run"] and "+" not in step["run"]


# -- cleanup ---------------------------------------------------------------------------------------


def test_the_cleanup_deletes_only_ci_branches_whose_head_is_on_main(world, capsys):
    origin, work, shas = world
    keep = {"release/x": "old", "cix": "old", "x/ci/y": "old", "x/refs/heads/ci/y": "old", "ci/side": "side"}
    for name, at in {**keep, f"ci/{shas['old']}": "old", "ci/tip": "new"}.items():
        _git(origin, "update-ref", f"refs/heads/{name}", shas[at])
    _git(origin, "tag", "ci/tag", shas["old"])
    before = _refs(origin)
    assert _tool("ci_cleanup").main(work) == 0
    assert set(before) - set(_refs(origin)) == {f"refs/heads/ci/{shas['old']}", "refs/heads/ci/tip"}, capsys.readouterr().out


def test_the_cleanup_reads_origin_s_main_not_the_checkout(world):
    """Run by hand from another branch, it must not take that branch's commits for main's."""
    origin, work, shas = world
    _git(origin, "update-ref", "refs/heads/ci/side", shas["side"])
    _git(work, "checkout", "-q", "side")
    _git(work, "branch", "-q", "-f", "main", "side")
    assert _tool("ci_cleanup").main(work) == 0
    assert _refs(origin)["refs/heads/ci/side"] == shas["side"]


@pytest.mark.parametrize("now", ["vanished", "moved"])
def test_the_cleanup_copes_with_a_branch_that_vanished_or_moved_since_it_was_listed(world, monkeypatch, capsys, now):
    origin, work, shas = world
    for name in ("ci/a", "ci/b"):
        _git(origin, "update-ref", f"refs/heads/{name}", shas["old"])
    tool = _tool("ci_cleanup")
    listed = tool.ci_branches(work)
    answers = iter([listed])
    real = tool.ci_branches
    monkeypatch.setattr(tool, "ci_branches", lambda root: next(answers, None) or real(root))
    if now == "vanished":
        _git(origin, "update-ref", "-d", "refs/heads/ci/a")
    else:
        _git(origin, "update-ref", "refs/heads/ci/a", shas["side"])
    assert tool.main(work) == 0, capsys.readouterr().out
    left = _refs(origin)
    assert "refs/heads/ci/b" not in left and left.get("refs/heads/ci/a") == (shas["side"] if now == "moved" else None)


def test_the_cleanup_is_red_when_a_merged_branch_cannot_be_deleted(world, capsys):
    origin, work, shas = world
    _git(origin, "update-ref", "refs/heads/ci/a", shas["old"])
    _git(origin, "config", "receive.denyDeletes", "true")
    assert _tool("ci_cleanup").main(work) == 1
    assert "could not delete refs/heads/ci/a" in capsys.readouterr().out


@pytest.mark.parametrize("odd", [
    "a\u2028b".encode(), "a\u0085b".encode(),
    pytest.param(b"a\xffb", marks=pytest.mark.skipif(os.name == "nt", reason="an argument is UTF-16 there")),
], ids=["line-separator", "next-line", "not-utf-8"])
def test_the_cleanup_handles_a_strange_branch_name_and_the_others(world, odd):
    """The strange branches are packed refs, as a file system may refuse the name. Output is strict UTF-8, as in most locales."""
    origin, work, shas = world
    old = shas["old"].encode()
    _git(origin, "update-ref", "refs/heads/ci/z", shas["old"])
    (origin / "packed-refs").write_bytes(old + b" refs/heads/ci/" + odd + b"\n" + old + b" refs/heads/" + odd + b"\n")
    out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="strict")
    with contextlib.redirect_stdout(out):
        assert _tool("ci_cleanup").main(work) == 0
    left = subprocess.run(["git", "for-each-ref", "--format=%(refname)"], cwd=origin, capture_output=True, check=True).stdout
    assert set(left.split(b"\n")) == {b"", b"refs/heads/main", b"refs/heads/side", b"refs/heads/" + odd}


def test_the_cleanup_workflow_runs_on_a_push_to_main_only():
    wf = _load("ci-cleanup.yml")
    assert wf["on"] == {"push": {"branches": ["main"]}} and wf["permissions"] == {}
    (job,) = wf["jobs"].values()
    assert job["permissions"] == {"contents": "write"}
    assert [s["run"] for s in job["steps"] if "run" in s] == ["python tools/ci_cleanup.py"]
    assert wf["concurrency"] == {"group": "ci-cleanup", "cancel-in-progress": False}


# -- both ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["release.yml", "ci-cleanup.yml"])
def test_no_expression_reaches_a_script_and_the_actions_are_gate_yml_s(name):
    """An expression in `run:` is pasted into the script before the shell reads it: values come through `env:` only."""
    pinned = {s["uses"] for job in _load("gate.yml")["jobs"].values() for s in job["steps"] if "uses" in s}
    for job in _load(name)["jobs"].values():
        assert job["timeout-minutes"] and not {"if", "continue-on-error"} & set(job)
        for step in job["steps"]:
            assert "${{" not in step.get("run", "") and not {"if", "continue-on-error", "shell"} & set(step), step
            assert step.get("uses") is None or step["uses"] in pinned, step
        checkout = job["steps"][0]["with"]
        assert checkout["fetch-depth"] == 0 and "ref" not in checkout, "main's own copy, with its history"
        assert checkout["persist-credentials"] is (job["permissions"]["contents"] == "write"), "only a job that writes keeps the token"


@pytest.mark.parametrize("where", ["docs/runbooks", "src/context_engine/kit/docs/runbooks"])
def test_the_runbooks_name_the_workflows_as_optional_and_keep_the_by_hand_commands(where):
    release = (REPO / where / "release.md").read_text(encoding="utf-8")
    assert "`git tag <name> <sha>`" in release and "`git push origin <name>`" in release
    (row,) = [ln for ln in release.splitlines() if "release workflow" in ln]
    for part in ("(optional)", "gh workflow run", "same permission", "with a required reviewer, before its first run", "with no protection"):
        assert part in row, part
    assert "reported (not proven) to refuse a tag" in release and "a job's own token starts no other workflow" in release
    push = (REPO / where / "procedures.md").read_text(encoding="utf-8").split("\n## Push and CI (§6.8)\n", 1)[1].split("\n## ", 1)[0]
    assert "`git push origin --delete ci/<sha>` (where the repo has a cleanup workflow" in push
    assert re.search(r"release workflow, if it has one, where a tag cannot be pushed\)", push)
