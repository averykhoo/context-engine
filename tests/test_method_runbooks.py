"""The method runbooks (CE-26, FRAMEWORK §7.5): gate, sabotage, fan-out and release ship in the
kit beside the two by-hand runbooks; FRAMEWORK §7.5 and the kit name the same set; each declares
its liveness (P2), is routed on its own with caps, here and in the kit's config template; and
the fan-out runbook's build rounds are FRAMEWORK §6.6's steps.

Byte equality with the kit copies and the leak check are tests/test_kit.py's (AC-37, AC-33), which
read every kit file. Not checked here: whether a runbook's method is right (the review does that),
and procedures.md and manual-mode.md's liveness lines (they have none yet; G-D4 is CE-33)."""

import re
import tomllib
from pathlib import Path

import pytest

from context_engine import bootstrap as B
from context_engine.working import Engine

REPO = Path(__file__).resolve().parents[1]
FRAMEWORK = REPO / "docs" / "framework" / "FRAMEWORK.md"
METHOD = ("gate.md", "sabotage.md", "fan-out.md", "release.md")
CHANGE_MODES = {"replaced", "append-only", "generated", "stamped"}  # P2
LIVENESS = {"LIVING", "ACTIVE-PLAN", "FROZEN"}  # P2


def _section(text: str, start: str, end: str) -> str:
    text = text.replace("\r\n", "\n")
    i = text.index(start)
    return text[i : text.index(end, i + len(start))]


def _frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.DOTALL)
    assert m, "no frontmatter"
    pairs = [ln.split(": ", 1) for ln in m.group(1).splitlines() if ": " in ln]
    keys = [k for k, _ in pairs]
    assert len(keys) == len(set(keys)), f"a frontmatter key repeats: {keys}"
    return dict(pairs)


def _routes(toml_text: str) -> dict[str, dict]:
    return {r["path"]: r for r in tomllib.loads(toml_text).get("routes", [])}


@pytest.mark.criterion("AC-71")
def test_framework_7_5_and_the_kit_name_the_same_runbooks():
    named = set(re.findall(r"`docs/runbooks/([\w.-]+\.md)`", _section(FRAMEWORK.read_text(encoding="utf-8"), "### 7.5 ", "\n## 8.")))
    shipped = {p.name for p in (B.KIT / "docs" / "runbooks").iterdir() if p.is_file()}
    copied = {dst.rsplit("/", 1)[1] for dst in B.FILES.values() if dst.startswith("docs/runbooks/") and dst.count("/") == 2}  # CE-325: manual-mode/'s files are one directory, not a runbook each
    assert named == shipped == copied, f"FRAMEWORK §7.5 names {sorted(named)}; the kit ships {sorted(shipped)}; init copies {sorted(copied)}"
    assert set(METHOD) <= shipped


@pytest.mark.criterion("AC-71")
@pytest.mark.parametrize("name", METHOD)
def test_each_method_runbook_declares_how_it_changes_and_how_alive_it_is(name):
    fm = _frontmatter((REPO / "docs" / "runbooks" / name).read_text(encoding="utf-8"))
    assert fm.get("type") == "Runbook", fm
    assert fm.get("mode") in CHANGE_MODES, f"{name}: `mode:` must be one of {sorted(CHANGE_MODES)} (P2), not {fm.get('mode')!r}"
    assert fm.get("liveness") in LIVENESS, f"{name}: `liveness:` must be one of {sorted(LIVENESS)} (P2), not {fm.get('liveness')!r}"


@pytest.mark.criterion("AC-71")
@pytest.mark.parametrize("config", ["context.toml", "src/context_engine/kit/context.toml.template"])
@pytest.mark.parametrize("name", METHOD)
def test_each_method_runbook_has_its_own_route_with_caps(config, name):
    routes = _routes((REPO / config).read_text(encoding="utf-8"))
    route = routes.get(f"docs/runbooks/{name}")
    assert route, f"{config} has no [[routes]] entry for docs/runbooks/{name}, so G-R1 cannot see it go"
    for cap in ("max_lines", "max_bytes", "max_width"):
        assert route.get(cap, 0) > 0, f"{config}: the route for {name} has no G-D1 {cap}, so nothing keeps it short"


@pytest.mark.criterion("AC-71")
@pytest.mark.parametrize("name", METHOD)
def test_an_adopted_repo_that_loses_a_method_runbook_or_outgrows_it_is_red(tmp_path, name):
    B.init(tmp_path, {"task": "TK"})
    rel = f"docs/runbooks/{name}"
    assert [f for f in Engine(tmp_path).lint() if f.guard in ("G-R1", "G-D1")] == []
    path = tmp_path / rel
    text = path.read_text(encoding="utf-8")
    path.unlink()
    assert any(f.guard == "G-R1" and rel in f.message for f in Engine(tmp_path).lint()), "a lost method runbook must fail G-R1"
    route = _routes((tmp_path / "context.toml").read_text(encoding="utf-8"))[rel]
    cap, width = route.get("max_lines", 0), route.get("max_width", 0)
    assert cap and width and route.get("max_bytes", 0), f"the kit template's route for {name} lacks a G-D1 cap, so an overgrown copy passes"
    grown = {  # each breaks one cap and stays inside the other two
        "lines": "x\n" * (cap + 1),
        "bytes": ("y" * (width - 1) + "\n") * (cap - 1),
        # the runbook's opening lines, not all of it: a runbook near its byte cap would break that cap too
        "wider": "".join(text.splitlines(keepends=True)[:10]) + "z" * (width + 1) + "\n",
    }
    assert len(grown["bytes"].encode()) > route["max_bytes"], "the byte case must outgrow the byte cap within the line cap"
    for says, body in grown.items():
        path.write_text(body, encoding="utf-8")
        d1 = [f.message for f in Engine(tmp_path).lint() if f.guard == "G-D1" and f.path == rel]
        assert len(d1) == 1 and says in d1[0], f"an overgrown method runbook ({says}) must fail G-D1 on that cap alone: {d1}"


def _steps(rows: list[str]) -> list[tuple[str, str]]:
    def norm(s: str) -> str:
        return re.sub(r"\s+", " ", s.replace("**", "")).strip().rstrip(";.").lower()

    return [(n, norm(step)) for n, step in rows]


@pytest.mark.criterion("AC-71")
def test_the_fan_out_build_rounds_are_framework_6_6s_steps():
    six = _section(_section(FRAMEWORK.read_text(encoding="utf-8"), "### 6.6 ", "\n### "), "**Build rounds:**", "\n\n")
    six = re.sub(r"\n[ \t]+", " ", six)  # a step wrapped onto an indented line is still that step
    spec = re.findall(r"^(\d+)\. (.+)$", six, re.MULTILINE)
    runbook = _section((REPO / "docs" / "runbooks" / "fan-out.md").read_text(encoding="utf-8"), "## Build rounds", "\n## ")
    rows = [tuple(c.strip() for c in ln.strip("|").split("|")[:2]) for ln in runbook.splitlines() if re.match(r"\|\s*\d+\s*\|", ln)]
    assert len(spec) == 7, spec
    assert _steps(rows) == _steps(spec), "fan-out.md § Build rounds must be FRAMEWORK §6.6's steps, in its order and with its numbers"


@pytest.mark.criterion("AC-242")
@pytest.mark.parametrize("where", [REPO / "docs" / "runbooks", Path(B.__file__).parent / "kit" / "docs" / "runbooks"])
def test_gate_and_fan_out_runbooks_say_how_to_run_a_long_gate(where):
    """CE-279, US-29: an agent that waits on a long gate is made to return and the run is abandoned, so the runbooks say
    who starts it, who waits, and what a killed run reads as; in the kit copy as in this repo's."""
    gate = (where / "gate.md").read_text(encoding="utf-8")
    fan = " ".join((where / "fan-out.md").read_text(encoding="utf-8").split())  # the runbook wraps its lines
    for needle in ("gate run --detach", "gate wait", "+push", "[gate.push."):
        assert needle in gate, needle
    assert "An agent never waits on a gate" in fan and "## Long gates" in fan
    assert "never hard-coded" in fan and "never reads green" in fan


@pytest.mark.criterion("AC-279")
@pytest.mark.parametrize("where", [REPO / "docs" / "runbooks", Path(B.__file__).parent / "kit" / "docs" / "runbooks"])
def test_the_ci_watcher_starts_as_its_own_type_and_is_finished_at_its_report(where):
    """CE-359, DEC-474: the push runbook and fan-out's Watchers name `context-engine:watcher` (`watcher` without the
    plugin) and never a general type; the watcher's own text says finishing is handing back the report."""
    flat = lambda s: " ".join(s.split())
    push = flat(_section((where / "procedures.md").read_text(encoding="utf-8"), "## Push and CI (§6.8)", "\n## "))
    fan = flat((where / "fan-out.md").read_text(encoding="utf-8"))
    watchers = fan[fan.index("## Watchers"):]
    assert "as the type `context-engine:watcher` (without the plugin `watcher`" in push and "never as a general type" in push
    assert "It is finished when it has handed back its report, and does nothing after" in push
    assert "Start it as `context-engine:watcher` (without the plugin, `watcher`), never as a general type" in watchers
    own = flat((REPO / "plugin" / "agents" / "watcher.md").read_text(encoding="utf-8"))
    assert "Finishing is handing back that report and nothing else: archive, close, stop or message no session" in own


@pytest.mark.criterion("AC-252")
@pytest.mark.parametrize("where", [REPO / "docs" / "runbooks", Path(B.__file__).parent / "kit" / "docs" / "runbooks"])
def test_fan_out_says_any_agents_write_can_be_refused_and_every_return_is_checked(where):
    """CE-210: a write-capable agent has been refused its Write mid-run, so persisting is not guaranteed by the agent's
    type, and the check of the persist file on return binds every delegation, not only an agent that had trouble."""
    delegating = _section(" ".join((where / "fan-out.md").read_text(encoding="utf-8").split()), "## Delegating reading and auditing", "## Watchers")
    assert "(not `Explore`), and the harness can refuse even its Write mid-run" in delegating
    assert "**On return from every delegation,** check the file exists and is not short" in delegating


@pytest.mark.criterion("AC-253")
@pytest.mark.parametrize("where", [REPO / "docs" / "runbooks", Path(B.__file__).parent / "kit" / "docs" / "runbooks"])
def test_fan_out_says_never_message_a_running_workflow_agent(where):
    """CE-221: a message to a running workflow agent started duplicate work, so its input goes by file; the rule sits in
    the Workflows section, the last of the file."""
    flat = " ".join((where / "fan-out.md").read_text(encoding="utf-8").split())
    workflows = flat[flat.index("## Workflows"):]
    assert "**Never message a running workflow agent:** a message to one has started duplicate work" in workflows
    assert "Hand it input by file: write it where its prompt told it to read, or pass it to the next run" in workflows


@pytest.mark.criterion("AC-245")
@pytest.mark.parametrize("where", [REPO / "docs" / "runbooks", Path(B.__file__).parent / "kit" / "docs" / "runbooks"])
def test_a_release_is_its_own_session_that_tags_an_older_pushed_green_commit(where):
    """CE-301: a release session pushes its tag while open, only on an older commit on main and green on CI,
    never HEAD; the runbooks (both copies) and FRAMEWORK §6.8 say so, and release.md drops the old order."""
    flat = lambda s: " ".join(s.split())  # the runbooks wrap their lines
    rel = flat((where / "release.md").read_text(encoding="utf-8"))
    push = flat(_section((where / "procedures.md").read_text(encoding="utf-8"), "## Push and CI (§6.8)", "\n## "))
    six8 = flat(_section(FRAMEWORK.read_text(encoding="utf-8"), "### 6.8 ", "\n### "))
    assert "ask, close, gate, push, watch" not in rel, "release.md still orders a tag push close-first"
    for name, text in (("release.md", rel), ("procedures.md § Push and CI", push), ("FRAMEWORK §6.8", six8)):
        for needle in ("its own session", "older than the session", "green on CI", "never `HEAD`"):
            assert needle in text, f"{name} lacks {needle!r}"
    order = [rel.index(s) for s in ("## The release session, in order", "## Tag, publish, confirm", "## The fresh-user install trial")]
    assert order == sorted(order), "release.md gives the release session's order before its steps"


@pytest.mark.parametrize("where", [REPO / "docs" / "runbooks", Path(B.__file__).parent / "kit" / "docs" / "runbooks"])
def test_fan_out_build_rounds_keep_the_coordinators_bookkeeping_out_of_a_run(where):
    """CE-257 (DEC-356, DEC-357): no record commits mid-run, the commit step writes the message from the final diff
    after PASS, and a round 2 verifier re-checks only the fix; the rules sit in Build rounds, in both copies."""
    flat = " ".join((where / "fan-out.md").read_text(encoding="utf-8").split())
    rounds = _section(flat, "## Build rounds", "## Worktrees")
    assert "While a workflow runs, the coordinator commits no records" in rounds
    assert "`context-engine commit <paths>` takes only the op lines naming a path it carries" in rounds
    assert "so a record written during the run stays out of the task's commit unless the step names it" in rounds
    assert "The commit step writes the message and the path list from the final diff, after the verifier's PASS" in rounds
    assert "Never pass gitignored `.scratch` paths to it" in rounds
    assert "From round 2 a verifier re-checks only the fix" in rounds
    assert "The whole gate runs once, on the final tree" in rounds


@pytest.mark.criterion("AC-257")
@pytest.mark.parametrize("where", [REPO / "docs" / "runbooks", Path(B.__file__).parent / "kit" / "docs" / "runbooks"], ids=["repo", "kit"])
def test_fan_out_says_how_to_run_a_long_job(where):
    fan = " ".join((where / "fan-out.md").read_text(encoding="utf-8").split())
    jobs = _section(fan, "### Long jobs", "## Long gates")
    for phrase in ("Launch it detached, as one script", "2 hours at most", "Cap its workers at launch",
                   "Stop it by process group", "Pin each tool whose output is committed"):
        assert phrase in jobs, phrase
    assert "wait again" in _section(fan, "## Long gates", "## Escalating a doubt")
    assert fan.index("## Watchers") < fan.index("### Long jobs")


@pytest.mark.criterion("AC-257")
def test_framework_6_6_holds_the_long_jobs_rule():
    spec = " ".join(_section((REPO / "docs" / "framework" / "FRAMEWORK.md").read_text(encoding="utf-8"), "### 6.6", "\n### ").split())
    assert "**Long jobs.**" in spec and "2 hours at most" in spec

