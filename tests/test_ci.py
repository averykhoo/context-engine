"""The CI workflow runs exactly the gate, in chunks on both OSes, at the declared Python floor, on every ci/ push (CE-10, CE-339)."""

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest
from ruamel.yaml import YAML

REPO = Path(__file__).resolve().parents[1]
WORKFLOW = REPO / ".github" / "workflows" / "gate.yml"
CHUNKS = REPO / "tools" / "ci_chunks.py"


def _workflow() -> dict:
    return YAML(typ="safe").load(WORKFLOW.read_text(encoding="utf-8"))


def _pyproject() -> dict:
    return tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))


def _name(req: str) -> str:
    return re.match(r"[A-Za-z0-9_.-]+", req.strip()).group(0).lower().replace("_", "-")


def _jobs() -> dict:
    return _workflow()["jobs"]


def _steps(job: str = "tests") -> list[dict]:
    return _jobs()[job]["steps"]


def _chunk_tool():
    spec = importlib.util.spec_from_file_location("ci_chunks", CHUNKS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _runs() -> list[str]:
    """The tests job's `run` steps but the Windows-only autocrlf one."""
    return [s["run"].strip() for s in _steps() if "run" in s and "core.autocrlf" not in s["run"]]


def _of() -> int:
    """The `--of N` the workflow's chunk step passes."""
    (run,) = [s["run"] for s in _steps() if "ci_chunks.py" in s.get("run", "")]
    return int(re.search(r"--of (\d+)", run).group(1))


def test_the_workflow_runs_on_ci_branch_pushes_and_by_hand_only_with_no_paths_filter():
    """CE-339: main is fast-forwarded to the SHA a `ci/` push tested, so a `main` trigger would test
    nothing new; and no `paths:` filter, since a docs-only push can turn lint red."""
    on = _workflow()["on"]  # YAML 1.2: `on` is a string key, not true
    assert set(on) == {"push", "workflow_dispatch"}, on
    assert on["push"] == {"branches": ["ci/**"]}, (
        "docs/, tasks/ and context.toml are records lint checks: a filtered push can skip a red gate"
    )


def test_the_workflow_python_is_the_declared_floor_in_every_job_that_sets_one():
    floor = re.fullmatch(r">=\s*(\d+\.\d+)", _pyproject()["project"]["requires-python"].strip()).group(1)
    for job in ("lint", "tests"):
        pythons = [s["with"]["python-version"] for s in _steps(job) if str(s.get("uses", "")).startswith("actions/setup-python@")]
        assert pythons == [floor], (job, pythons)


def test_the_workflow_installs_dev_and_runs_exactly_the_gate():
    """The tests job's last step is CLAUDE.md § Gate's command given the files of one chunk, taken
    first into a variable so a failing helper stops the step instead of running every test."""
    gate_section = (REPO / "CLAUDE.md").read_text(encoding="utf-8").split("\n## Gate\n", 1)[1]
    gate = re.search(r"`([^`]+)`", gate_section).group(1).replace("<interpreter>", "python")
    runs = _runs()
    chunk_step = (
        f"files=$(python tools/ci_chunks.py --chunk ${{{{ matrix.chunk }}}} --of {_of()})\n"
        f"{gate} $files"
    )
    assert runs == ['python -m pip install -e ".[dev]"', chunk_step], runs


def test_the_lint_job_runs_lint_on_a_full_clone():
    runs = [s["run"].strip() for s in _steps("lint") if "run" in s]
    assert runs == ["python -m pip install -e .", "python -m context_engine lint"], runs
    assert _jobs()["lint"]["runs-on"] == "ubuntu-latest" and _jobs()["lint"].get("timeout-minutes")


def test_the_tests_job_is_a_matrix_of_both_oses_and_every_chunk_that_never_stops_early():
    job = _jobs()["tests"]
    assert job["strategy"]["fail-fast"] is False, "one red chunk must not hide the others' results"
    matrix = job["strategy"]["matrix"]
    assert set(matrix) == {"os", "chunk"}, matrix
    assert matrix["os"] == ["ubuntu-latest", "windows-latest"], matrix["os"]
    assert job["runs-on"] == "${{ matrix.os }}"
    assert matrix["chunk"] == list(range(1, _of() + 1)), (matrix["chunk"], _of())
    assert job["defaults"]["run"]["shell"] == "bash", "one syntax on both OSes"


def test_every_job_has_a_timeout_and_the_windows_one_is_the_longer():
    for name, job in _jobs().items():
        assert job.get("timeout-minutes"), name
    expr = str(_jobs()["tests"]["timeout-minutes"])
    m = re.fullmatch(r"\$\{\{ matrix\.os == 'windows-latest' && (\d+) \|\| (\d+) \}\}", expr)
    assert m, expr
    windows, linux = int(m.group(1)), int(m.group(2))
    assert 0 < linux < windows <= 60, (linux, windows)


def test_windows_turns_git_autocrlf_off_before_the_checkout():
    """The runner's Git for Windows checks out CRLF; tests compare bytes and the divergence evidence
    (docs/evidence/ci-divergence-2026-10-13.md) is about machine git config."""
    steps = _steps()
    (i,) = [k for k, s in enumerate(steps) if "core.autocrlf false" in s.get("run", "")]
    assert steps[i]["run"].strip() == "git config --global core.autocrlf false"
    assert steps[i]["if"] == "runner.os == 'Windows'"
    assert i < [k for k, s in enumerate(steps) if str(s.get("uses", "")).startswith("actions/checkout@")][0]


def test_the_gate_job_is_green_only_when_every_other_job_is_success():
    jobs = _jobs()
    gate = jobs["gate"]
    assert gate["if"] == "always()", "a skipped aggregate reads as a pass to branch protection"
    assert sorted(gate["needs"]) == sorted(set(jobs) - {"gate"}) == ["lint", "plugin", "tests"], gate["needs"]
    (step,) = gate["steps"]
    assert step["env"]["RESULTS"] == "${{ join(needs.*.result, ' ') }}", step["env"]
    assert '[ "$r" = success ] || ' in step["run"] and "exit 1" in step["run"], step["run"]


def test_the_plugin_job_validates_both_manifests_strictly_with_one_pinned_claude_code():
    """CE-378: an exact version, no updater and no secret; the plugin directory and the marketplace are
    both checked. The placeholder step is there only while plugin.json has no `version`."""
    job = _jobs()["plugin"]
    assert job["runs-on"] == "ubuntu-latest" and job["env"] == {"DISABLE_AUTOUPDATER": "1"}, job
    install, placeholder, *validate = [s["run"].strip() for s in job["steps"] if "run" in s]
    assert re.fullmatch(r"npm install --global @anthropic-ai/claude-code@\d+\.\d+\.\d+", install), install
    manifest = "plugin/.claude-plugin/plugin.json"
    assert placeholder == f"""sed -i '0,/{{/s//{{"version": "0.0.0",/' {manifest}""", placeholder
    assert "version" not in json.loads((REPO / manifest).read_text(encoding="utf-8")), "drop the placeholder step"
    assert validate == ["claude plugin validate --strict plugin", "claude plugin validate --strict ."], validate
    assert (REPO / ".claude-plugin" / "marketplace.json").is_file(), "what validating `.` reads"
    (checkout,) = [s for s in job["steps"] if "uses" in s]
    assert checkout["uses"].startswith("actions/checkout@") and checkout["with"] == {"persist-credentials": False}, checkout
    assert "secrets." not in WORKFLOW.read_text(encoding="utf-8")


def test_claude_md_names_every_job_of_the_workflow():
    gate_section = (REPO / "CLAUDE.md").read_text(encoding="utf-8").split("\n## Gate\n", 1)[1].split("\n## ", 1)[0]
    unnamed = [j for j in _jobs() if j != "tests" and f"`{j}`" not in gate_section]  # tests: "4 chunks"
    assert unnamed == [], unnamed


def test_ci_chunks_split_the_test_files_exactly_once_for_every_n():
    mod = _chunk_tool()
    everything = sorted(p.relative_to(REPO).as_posix() for p in (REPO / "tests").glob("test_*.py"))
    assert mod.test_files(REPO) == everything and len(everything) > 40
    for n in (1, 2, 3, 4, 5, 7, 12):
        parts = mod.chunks(n)
        assert len(parts) == n
        flat = [f for part in parts for f in part]
        assert sorted(flat) == everything and len(flat) == len(set(flat)), n
        assert mod.chunks(n) == parts, "deterministic"
        assert all(part for part in parts), (n, "an empty chunk would make pytest run everything")


def test_the_workflow_s_matrix_chunks_are_the_helper_s_chunks():
    mod = _chunk_tool()
    n = _of()
    union = [f for k in _jobs()["tests"]["strategy"]["matrix"]["chunk"] for f in mod.chunk(k, n)]
    assert sorted(union) == mod.test_files(REPO) and len(union) == len(set(union))
    assert all(mod.chunk(k, n) for k in range(1, n + 1)), "no chunk the matrix runs may be empty"


def test_a_new_test_file_lands_in_exactly_one_chunk_with_no_table_edit(tmp_path):
    mod = _chunk_tool()
    (tmp_path / "tests").mkdir()
    for name, size in (("test_a.py", 5000), ("test_b.py", 4000), ("test_c.py", 300)):
        (tmp_path / "tests" / name).write_text("def test_x():\n    pass\n" + "#" * size + "\n", encoding="utf-8")
    table = {"tests/test_a.py": 5000, "tests/test_b.py": 4000, "tests/test_c.py": 300}
    before = mod.chunks(2, table=table, root=tmp_path)
    (tmp_path / "tests" / "test_new.py").write_text("def test_n():\n    pass\n" + "#" * 4500 + "\n", encoding="utf-8")
    after = mod.chunks(2, table=table, root=tmp_path)
    assert [f for part in before for f in part].count("tests/test_new.py") == 0
    assert [f for part in after for f in part].count("tests/test_new.py") == 1, after
    assert sorted(f for part in after for f in part) == sorted(mod.test_files(tmp_path))
    assert mod.weight("tests/test_new.py", table, tmp_path) > 4500, "falls back to size plus a share per test"


def test_the_weight_table_names_no_file_that_is_gone_and_balances_within_a_quarter():
    mod = _chunk_tool()
    table = mod.load_weights()
    files = set(mod.test_files(REPO))
    assert set(table) <= files, sorted(set(table) - files)
    loads = [sum(mod.weight(f, table, REPO) for f in part) for part in mod.chunks(_of())]
    assert max(loads) <= 1.25 * min(loads), loads


def test_the_chunk_command_line_prints_one_line_with_no_newline_and_refuses_an_empty_chunk(capsys):
    """In process: a test that starts a process in the repo would have to be a gate reader."""
    mod = _chunk_tool()
    assert mod.main(["--chunk", "1", "--of", "3"]) == 0
    out = capsys.readouterr().out
    assert out == " ".join(mod.chunk(1, 3)), out  # one line, no newline: bash $(...) must not keep a carriage return
    for argv, msg in ((["--chunk", "9999", "--of", "9999"], "holds no test file"), (["--chunk", "5", "--of", "4"], "--chunk must be 1..4")):
        assert mod.main(argv) == 2, argv
        seen = capsys.readouterr()
        assert seen.out == "" and msg in seen.err, (argv, seen)



@pytest.mark.criterion("AC-180")
def test_the_workflow_checks_out_full_history_for_the_guards_that_read_it():
    """G-W9 checks each cited commit against git and G-W11 reads each session's commits for its last activity: in a
    shallow clone (actions/checkout's default depth is 1) G-W9 trusts a commit it lacks and G-W11
    skips, so CI would pass what a full clone fails. tools/linux_gate.py, CI's job here, clones
    the whole history too."""
    for job in ("lint", "tests"):
        checkouts = [s for s in _steps(job) if str(s.get("uses", "")).startswith("actions/checkout@")]
        assert len(checkouts) == 1, (job, checkouts)
        depth = (checkouts[0].get("with") or {}).get("fetch-depth")
        assert type(depth) is int and depth == 0, f"{job}: the checkout fetches depth {depth!r}, not full history (`fetch-depth: 0`)"
    script = _linux_gate().script("0" * 40, "3.12")
    assert "clone" in script and "--depth" not in script and "--shallow" not in script, script

@pytest.mark.criterion("AC-79")
def test_the_local_linux_gate_runs_the_workflow_s_steps_on_its_runner_s_shape():
    """tools/linux_gate.py (CE-67) is CI's job on this machine: the same two steps, the floor's
    Python, an Ubuntu image for `ubuntu-latest`, and the runner image's `safe.directory = *`."""
    spec = importlib.util.spec_from_file_location("linux_gate", REPO / "tools" / "linux_gate.py")
    lg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lg)
    runs = _runs()
    assert runs[0] == lg.INSTALL.replace(" -q", "") and runs[1].endswith(f"{lg.GATE} $files"), runs  # the gate on a chunk's files; linux_gate runs it whole
    job = _jobs()["tests"]
    assert "ubuntu-latest" in job["strategy"]["matrix"]["os"] and lg.RUNNER.startswith("ubuntu:"), (job["strategy"], lg.RUNNER)
    floor = re.fullmatch(r">=\s*(\d+\.\d+)", _pyproject()["project"]["requires-python"].strip()).group(1)
    assert lg.floor() == floor
    image, script = lg.dockerfile(floor), lg.script("0" * 40, floor)
    assert "ppa:git-core/ppa" in image and "directory = *" in image and "-u 1001" in image, image
    assert script.index("clone") < script.index("checkout -q " + "0" * 40) < script.index(lg.INSTALL) < script.index(lg.GATE), script


def _linux_gate():
    spec = importlib.util.spec_from_file_location("linux_gate", REPO / "tools" / "linux_gate.py")
    lg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lg)
    return lg


def _git(cwd, *args):
    p = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", *args],
                       cwd=cwd, capture_output=True, text=True)
    assert p.returncode == 0, (args, p.returncode, p.stderr)
    return p.stdout.strip()


def _repo_and_worktree(tmp_path):
    """A plain repository and a worktree of it, the worktree holding a commit on no branch (CE-86)."""
    host = tmp_path / "host"
    main, wt = host / "repo", host / "wt"
    main.mkdir(parents=True)
    _git(main, "init", "-q", "-b", "main")
    (main / "f.txt").write_text("main\n", encoding="utf-8")
    _git(main, "add", "f.txt")
    _git(main, "commit", "-q", "-m", "main")
    _git(main, "worktree", "add", "-q", "--detach", str(wt))
    (wt / "f.txt").write_text("worktree only\n", encoding="utf-8")
    _git(wt, "commit", "-q", "-am", "in the worktree, on no branch")
    return host, main, wt


def test_the_local_linux_gate_mounts_a_git_dir_a_worktree_s_commit_can_be_cloned_from(tmp_path):
    """CE-86: run from a git worktree, tools/linux_gate.py mounted the checkout, whose `.git` file
    names a host path the container does not have, so `git clone /src` exited 128. What it mounts
    must clone on its own: here the mount is a copy of `source()`, and the host repo is moved away
    before the clone, as it is absent in the container. The worktree's commit exists only there. A
    plain clone works as before, and its `source()` is absolute: a relative `.git` would be mounted
    from the caller's directory, not the repository's."""
    lg = _linux_gate()
    host, main, wt = _repo_and_worktree(tmp_path)
    plain = lg.source(main)
    assert plain.is_absolute() and plain.samefile(main / ".git"), plain
    cases = {"wt": (wt, "worktree only\n"), "main": (main, "main\n")}
    shas = {}
    for name, (root, _) in cases.items():
        shutil.copytree(lg.source(root), tmp_path / f"src-{name}")  # docker run -v <source>:/src:ro
        shas[name] = _git(root, "rev-parse", "HEAD")
    host.rename(tmp_path / "gone")  # the container has none of the host's paths
    for name, (_, text) in cases.items():
        w = tmp_path / f"w-{name}"
        _git(tmp_path, "clone", "-q", "--no-checkout", str(tmp_path / f"src-{name}"), w.name)  # the script's two git steps
        _git(w, "-c", "advice.detachedHead=false", "checkout", "-q", shas[name])
        assert (w / "f.txt").read_text(encoding="utf-8") == text, name


@pytest.mark.parametrize("platform", ["linux", "win32"])
def test_the_local_linux_gate_s_docker_run_mounts_what_source_returns(tmp_path, monkeypatch, platform):
    """CE-86: `main` must mount `source(ROOT)`, not ROOT, on both of its branches (through
    `wslpath` on Windows, the path itself elsewhere). Run here from a worktree, with every wsl and
    docker call recorded instead of run; git runs for real."""
    lg = _linux_gate()
    _, _, wt = _repo_and_worktree(tmp_path)
    monkeypatch.setattr(lg, "ROOT", wt)
    monkeypatch.setattr(lg, "floor", lambda: "3.12")
    calls = []

    def run(cmd, *args, **kwargs):
        if cmd[0] == "git":
            return subprocess.run(cmd, *args, **kwargs)
        calls.append(cmd)
        out = "/wsl/" + cmd[-1] if cmd[:4] == ["wsl", "-e", "wslpath", "-a"] else ""
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

    # the module's own names, not the standard library's (tests/test_portability.py, AC-80)
    monkeypatch.setattr(lg, "sys", SimpleNamespace(platform=platform))
    monkeypatch.setattr(lg, "subprocess", SimpleNamespace(run=run, DEVNULL=subprocess.DEVNULL, STDOUT=subprocess.STDOUT))
    assert lg.main([]) == 0
    gitdir = lg.source(wt)
    assert not gitdir.samefile(wt), gitdir
    (docker_run,) = [c for c in calls if "-v" in c]
    mount = docker_run[docker_run.index("-v") + 1]
    if platform == "win32":
        (wslpath,) = [c for c in calls if "wslpath" in c]
        assert wslpath[-1] == gitdir.as_posix(), wslpath
        assert mount == f"/wsl/{gitdir.as_posix()}:/src:ro", mount
    else:
        assert mount == f"{gitdir}:/src:ro", mount
    assert docker_run[-1] == lg.script(_git(wt, "rev-parse", "HEAD"), "3.12"), docker_run


def test_the_dev_extra_carries_the_build_system_requires():
    """test_kit builds the wheel with --no-build-isolation, so a clean `.[dev]` install must bring
    the build backend itself (Python 3.12 environments ship without setuptools)."""
    data = _pyproject()
    dev = {_name(r) for r in data["project"]["optional-dependencies"]["dev"]}
    build = {_name(r) for r in data["build-system"]["requires"]}
    assert build - dev == set(), f"missing from [dev]: {sorted(build - dev)}"


def test_nothing_in_the_workflow_can_skip_or_mask_the_gate():
    """`if:` can skip a job or a step and `continue-on-error:` turns a red step green: either
    leaves a CI run that can never go red. The two `if`s allowed are the aggregate job's
    `always()` (so it reports when a job failed) and the Windows-only autocrlf step."""
    allowed = {("gate", "if", "always()"), ("No autocrlf", "if", "runner.os == 'Windows'")}
    masks = {"if", "continue-on-error"}
    found = []
    for name, job in _jobs().items():
        found += [(name, k, job[k]) for k in masks & set(job)]
        found += [(s.get("name") or s.get("uses") or s.get("run"), k, s[k]) for s in job["steps"] for k in masks & set(s)]
    assert set(found) - allowed == set() and len(found) == len(set(found)), found
    for s in (s for job in _jobs().values() for s in job["steps"] if "run" in s):
        assert "|| true" not in s["run"] and "|| :" not in s["run"], s
    assert "|| true" not in WORKFLOW.read_text(encoding="utf-8")


def test_the_procedures_runbook_gives_ci_s_by_hand_fallback_and_the_contract_names_the_workflow():
    """Every programmatic process has its by-hand fallback in a runbook: CI's is the same install
    and gate in a fresh environment, in procedures.md § Push and CI."""
    procedures = (REPO / "docs" / "runbooks" / "procedures.md").read_text(encoding="utf-8")
    push = procedures.split("\n## Push and CI (§6.8)\n", 1)[1].split("\n## ", 1)[0]
    (install,) = [s["run"].strip().removeprefix("python -m ") for s in _steps() if "pip install" in s.get("run", "")]
    rows = [ln.split("|") for ln in push.splitlines() if ln.startswith("|") and install in ln]
    assert len(rows) == 1, "procedures.md § Push and CI needs one step giving CI's install by hand"
    by_hand = rows[0][4]  # `| § | Do | Engine | By hand | Why |`
    for part in (install, "fresh environment", "requires-python", "<gate>"):
        assert part in by_hand, f"the by-hand fallback lacks {part!r}: {by_hand}"
    gate_section = (REPO / "CLAUDE.md").read_text(encoding="utf-8").split("\n## Gate\n", 1)[1].split("\n## ", 1)[0]
    assert WORKFLOW.relative_to(REPO).as_posix() in gate_section, "CLAUDE.md § Gate does not name the CI workflow"


# -- the pages workflow (CE-185, US-19, DEC-159) ------------------------------------------------

PAGES = REPO / ".github" / "workflows" / "pages.yml"


def _pages() -> dict:
    return YAML(typ="safe").load(PAGES.read_text(encoding="utf-8"))


def _pages_steps(job: str) -> list[dict]:
    return _pages()["jobs"][job]["steps"]


def _uses(steps: list[dict], action: str) -> list[dict]:
    return [s for s in steps if str(s.get("uses", "")).split("@")[0] == action]


@pytest.mark.criterion("AC-182")
def test_the_pages_workflow_builds_the_site_with_the_engine_op_at_the_floor_and_deploys_it():
    """pages.yml publishes what `context-engine site build` makes, on every push to main: the
    floor's Python, the plain install (the site needs no extra), the op's own CLI spelling into
    the runner's temp directory (outside the checkout, so nothing is stored), that directory
    uploaded, then deployed. gate.yml stays the gate."""
    from context_engine.cli import CLI_OPS

    wf = _pages()
    assert wf["on"]["push"] == {"branches": ["main"]} and "workflow_dispatch" in wf["on"], wf["on"]
    floor = re.fullmatch(r">=\s*(\d+\.\d+)", _pyproject()["project"]["requires-python"].strip()).group(1)
    build = _pages_steps("build")
    assert [s["with"]["python-version"] for s in _uses(build, "actions/setup-python")] == [floor]
    runs = [s["run"].strip() for s in build if "run" in s]
    out = '"$RUNNER_TEMP/site"'
    assert runs == ["python -m pip install -e .", f"python -m context_engine site build {out}"], runs
    assert CLI_OPS[("site", "build")] == "site_build"
    order = [str(s.get("uses", s.get("run", ""))).split("@")[0] for s in build]
    assert order.index("python -m context_engine site build " + out) < order.index("actions/configure-pages") < order.index("actions/upload-pages-artifact"), order
    (upload,) = _uses(build, "actions/upload-pages-artifact")
    assert upload["with"]["path"] == "${{ runner.temp }}/site"
    deploy = wf["jobs"]["deploy"]
    assert deploy["needs"] == "build" and deploy["environment"]["name"] == "github-pages"
    assert len(_uses(deploy["steps"], "actions/deploy-pages")) == 1
    assert {"pages": "write", "id-token": "write"}.items() <= wf["permissions"].items(), wf["permissions"]
    assert wf["concurrency"]["group"] == "pages" and wf["concurrency"]["cancel-in-progress"] is False
    assert "site" not in WORKFLOW.read_text(encoding="utf-8"), "gate.yml runs the gate, not the site"


@pytest.mark.criterion("AC-275")
def test_this_repo_declares_its_ci_workflow_as_the_whole_gate_and_no_local_push_check():
    """CE-339 (DEC-458, DEC-464): `[gate.ci]` names gate.yml, so `gate status --require code+push` reads CI's run on the commit
    and asks no local whole run; no `[gate.push]` check is declared (tools/linux_gate.py is the by-hand fallback). The
    workflow keeps the one aggregate `gate` job whose conclusion is the run's."""
    gate = tomllib.loads((REPO / "context.toml").read_text(encoding="utf-8"))["gate"]
    assert gate["ci"] == {"workflow": WORKFLOW.relative_to(REPO).as_posix()}, gate
    assert "push" not in gate, gate
    assert "gate" in _jobs() and _jobs()["gate"]["needs"] == ["lint", "plugin", "tests"], _jobs()["gate"]


def test_the_push_runbook_and_claude_md_ask_no_local_whole_run_where_ci_is_the_gate():
    """CE-339: procedures.md § Push and CI has a `[gate.ci]` row (lint, `+push`, a fast-forward) and CLAUDE.md § Gate asks no
    whole run before a push and no `gate run --push`."""
    procedures = (REPO / "docs" / "runbooks" / "procedures.md").read_text(encoding="utf-8")
    push = procedures.split("\n## Push and CI (§6.8)\n", 1)[1].split("\n## ", 1)[0]
    (row,) = [ln for ln in push.splitlines() if ln.startswith("| — | Where `[gate.ci]`")]
    for part in ("`lint`", "+push", "fast-forward", "Never a local whole run"):
        assert part in row, f"the [gate.ci] row lacks {part!r}"
    gate_section = (REPO / "CLAUDE.md").read_text(encoding="utf-8").split("\n## Gate\n", 1)[1].split("\n## ", 1)[0]
    flat = " ".join(gate_section.split())
    assert "before a push" not in flat and "gate run --push" not in flat, flat
    assert "+push --rev" in flat and "fast-forward" in flat
