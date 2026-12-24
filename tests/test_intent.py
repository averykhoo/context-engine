"""The intent chain as lint guards (CE-25, FRAMEWORK §3.1 to §3.4, §8.1, §8.2): G-I1 goals and
stories, G-I2 story provenance, G-T1 stories specified, G-T2 criteria claimed, G-T6 criteria
sourced. Each is red on what it protects, off while a source it needs is unset, and red when a
set source yields nothing, so a reworded table cannot pass by finding nothing (DEC-33)."""

import re

import pytest

from context_engine.config import from_dict
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import _toml

ACTOR = "claude-code/test"
W = {"session": "2026-10-13a", "actor": ACTOR}
# The claim marker is assembled, so this file's fixtures are not claims G-T2 reads in this repo's tests/.
CRIT = "criterion"
CHARTER = "# Charter\n\n## Goals\n\n| # | Goal |\n|---|---|\n| G-1 | one |\n| G-2 | two |\n"
CRITERIA = (
    "# Criteria\n\n| id | criterion | from | status |\n|---|---|---|---|\n"
    "| AC-1 | a | US-1 | tested |\n| AC-2 | b | US-2, DEC-1 | planned |\n| AC-3 | c | DEC-1 | manual |\n"
)
TEST = f'@pytest.mark.{CRIT}("AC-1")\ndef test_a():\n    pass\n\n\n# {CRIT}: AC-3\ndef drive():\n    pass\n'
STATES = {"pri": ["NOW", "NEXT", "LATER", "SOMEDAY"], "state": ["open", "closed"]}
SOURCES = {"charter": "docs/charter.md", "stories": "story", "tests": ["tests"]}


def config(working=None, **guards) -> dict:
    return {
        "engine": {"oplog": "ops.jsonl", "lockfile": ".context/engine.lock"},
        "kinds": {
            "story": {"type": "Story", "prefix": "US", "dir": "docs/stories", "mode": "append-only", "required": ["title"], "types": {"goals": "list"}},
            "decision": {"type": "Decision", "prefix": "DEC", "dir": "docs/decisions", "mode": "append-only", "required": ["title"]},
            "task": {"type": "Task", "prefix": "CE", "dir": "tasks", "mode": "replaced", "required": ["title", "pri", "state"], "enums": STATES},
        },
        "working": {"board": ["task"], "task": "task", "decision": "decision", "criteria": "docs/criteria.md", **(working or {})},
        "guards": {**SOURCES, **guards},
    }


def write(root, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def story(root, sid: str, goals: str = "[G-1]", status: str = "live", actor: str = "owner", date: str = "2026-10-13") -> None:
    write(root, f"docs/stories/{sid}-words.md", f"---\ntype: Story\nid: {sid}\ntitle: t\nactor: {actor}\ndate: {date}\nstory_status: {status}\ngoals: {goals}\n---\n\nwords\n")


def task(root, tid: str, body: str, state: str = "open") -> None:
    status = "deprecated" if state == "closed" else "draft"
    write(root, f"tasks/{tid}-x.md", f"---\ntype: Task\nid: {tid}\ntitle: t\npri: LATER\nstate: {state}\nstatus: {status}\n---\n\n{body}\n")


def make(tmp_path, working=None, **guards) -> Engine:
    (tmp_path / "context.toml").write_text(_toml(config(working, **guards)), encoding="utf-8")
    return Engine(tmp_path)


@pytest.fixture
def chain(tmp_path):
    """A repo whose intent chain is whole: two goals, two live stories (US-2 names its goal in
    the legacy form), a decision, three criteria and the claims of the two that need one."""
    write(tmp_path, "docs/charter.md", CHARTER)
    write(tmp_path, "docs/criteria.md", CRITERIA)
    write(tmp_path, "tests/test_a.py", TEST)
    write(tmp_path, "docs/decisions/DEC-1-x.md", "---\ntype: Decision\nid: DEC-1\ntitle: t\n---\n\nwhy\n")
    story(tmp_path, "US-1")
    story(tmp_path, "US-2", goals="[G2]")
    return tmp_path


def reds(e: Engine, guard: str) -> list[str]:
    return [f"{f.path}: {f.message}" for f in e.lint() if f.guard == guard]


INTENT = ("G-I1", "G-I2", "G-T1", "G-T2", "G-T6")


def all_reds(e: Engine) -> dict[str, list[str]]:
    return {g: r for g in INTENT if (r := reds(e, g))}


def edit(root, rel: str, old: str, new: str) -> None:
    p = root / rel
    text = p.read_text(encoding="utf-8")
    assert text.count(old) == 1, old
    p.write_text(text.replace(old, new), encoding="utf-8")


def test_a_whole_chain_is_green(chain):
    assert all_reds(make(chain)) == {}


# -- G-I1 ----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-65")
def test_g_i1_every_goal_has_a_story_and_every_story_names_goals_of_the_charter(chain):
    story(chain, "US-3", goals="[G-9, X1]")
    story(chain, "US-4", goals="[]")
    story(chain, "US-5", goals="[G-7]", status="retired")  # history: not checked
    assert reds(make(chain), "G-I1") == [
        "docs/stories/US-3-words.md: US-3 `goals` names G-9, which is not a goal of the charter",
        "docs/stories/US-3-words.md: US-3 `X1` in `goals` is not a goal id (GOAL-n, or G-n)",
        "docs/stories/US-4-words.md: US-4 names no goal (`goals` is empty)",
    ]
    for sid in ("US-3", "US-4"):
        (chain / f"docs/stories/{sid}-words.md").unlink()
    story(chain, "US-2", goals="[G-1]", status="retired")  # a retired story serves no goal
    assert reds(make(chain), "G-I1") == ["docs/charter.md: goal G-2 is served by no story"]


@pytest.mark.criterion("AC-65")
def test_g_i1_reds_a_charter_goal_id_not_in_the_one_form_twice_or_missing_and_a_charter_with_no_goals(chain):
    edit(chain, "docs/charter.md", "| G-2 | two |", "| G2 | two |\n| G-1 | again |")
    assert reds(make(chain), "G-I1") == [
        "docs/charter.md: line 8: goal id G2 is not in the standard id form",
        "docs/charter.md: line 9: goal 1 leads two rows (G-1, G-1)",
    ]
    write(chain, "docs/charter.md", "# Charter\n\n| # | Goal |\n|---|---|\n| Goal 1 | reworded |\n")
    assert reds(make(chain), "G-I1") == ["docs/charter.md: no goal rows: no table row starts with a goal id (`| GOAL-1 | ... |`), so no story's goals can be checked"]
    assert reds(make(chain, charter="docs/gone.md"), "G-I1") == ["context.toml: [guards] charter names docs/gone.md, which does not exist"]
    assert reds(make(chain, charter=""), "G-I1") == []  # off while unset
    write(chain, "docs/charter.md", CHARTER)
    half = "context.toml: [guards] charter is set but `stories` is not, so no story is checked against the charter"
    assert all_reds(make(chain, stories="")) == {"G-I1": [half]}  # half set: red, not a silent off; G-I2, G-T1 and G-T6 are off
    assert all_reds(make(chain, stories="", charter="docs/NOPE.md")) == {"G-I1": [half, "context.toml: [guards] charter names docs/NOPE.md, which does not exist"]}
    assert all_reds(make(chain, stories="", charter="", tests=[])) == {}  # all unset: off


def charter_with(head: str) -> str:
    return f"---\ntype: Charter\ntitle: c\n{head}---\n\n{CHARTER}"


@pytest.mark.criterion("AC-151")
def test_g_i1_reads_the_charters_lifecycle_keys_and_orient_asks_for_an_unconfirmed_one(chain):
    """CE-136 (FRAMEWORK §9.3.1): the charter's own state is `charter_status`, from its
    vocabulary, never OKF `status`; orient asks the owner to review an `unconfirmed` one (§11.4)."""
    heading = "## Charter unconfirmed: ask the owner\n"
    working = {"ledger": "ledger.md", "handoff": "HANDOFF.md"}
    assert all_reds(make(chain)) == {}  # no frontmatter (the kit's charter): nothing to read
    assert heading not in make(chain, working).orient("2026-10-13a")
    for head in ("charter_status: confirmed\n", "charter_status: unconfirmed\nstatus: draft\n", ""):
        write(chain, "docs/charter.md", charter_with(head))
        assert all_reds(make(chain)) == {}, head
    write(chain, "docs/charter.md", charter_with("charter_status: signed\nstatus: confirmed\n"))
    assert reds(make(chain), "G-I1") == [
        "docs/charter.md: `charter_status: signed` is none of confirmed, unconfirmed",
        "docs/charter.md: has OKF status 'confirmed'",
    ]
    write(chain, "docs/charter.md", charter_with("charter_status: unconfirmed\n"))
    section = make(chain, working).orient("2026-10-13a").split(heading, 1)[1].split("\n## ", 1)[0]
    assert section.splitlines()[0].startswith("- docs/charter.md is `charter_status: unconfirmed`, an agent's reconstruction: bring it to the owner for review"), section
    assert heading not in make(chain, working, off=["G-I1"]).orient("2026-10-13a")  # off with G-I1
    write(chain, "docs/charter.md", charter_with("charter_status: confirmed\n"))
    assert heading not in make(chain, working).orient("2026-10-13a")


# -- G-I2 and the write-time twins ---------------------------------------------------------


@pytest.mark.criterion("AC-66")
def test_g_i2_a_story_has_an_actor_a_date_and_a_status_from_the_vocabulary(chain):
    story(chain, "US-3", actor="claude-code/x", date="soon")
    story(chain, "US-4", status="done")
    story(chain, "US-5", status="unconfirmed")
    story(chain, "US-6", status="unconfirmed", actor="agent (claude-x, reconstructed from US-1 notes)")
    story(chain, "US-7", actor="human:avery")
    assert reds(make(chain), "G-I2") == [
        "docs/stories/US-3-words.md: US-3: `actor: claude-code/x` is none of `owner`, `human:<id>` or `agent (reconstructed from ...)`",
        "docs/stories/US-3-words.md: US-3: `date: soon` is not a date (YYYY-MM-DD)",
        "docs/stories/US-4-words.md: US-4: `story_status: done` is none of live, unspecified, unconfirmed, retired",
        "docs/stories/US-5-words.md: US-5: `unconfirmed` is for a story an agent reconstructed, but its actor is `owner`",
    ]


@pytest.mark.criterion("AC-66")
def test_record_new_story_refuses_bad_provenance_and_goals_before_writing(chain):
    e = make(chain)
    ok = {"actor": "owner", "date": "2026-10-13", "story_status": "live", "goals": "[G-1, G-2]"}
    for bad, match in [
        ({"goals": "[G-3]"}, r"names G-3, which is not a goal of the charter"),
        ({"goals": "[G1]"}, r"`G1` in `goals` is not in the charter's form; write G-1"),
        ({"goals": "[]"}, r"names no goal"),
        ({"actor": "claude-code/x"}, r"`actor: claude-code/x` is none of"),
        ({"story_status": "unconfirmed"}, r"`unconfirmed` is for a story an agent reconstructed"),
    ]:
        with pytest.raises(Refusal, match=match):
            e.record_new("story", "New", "words", {**ok, **bad}, **W)
        assert sorted(p.name for p in (chain / "docs/stories").iterdir()) == ["US-1-words.md", "US-2-words.md"]
    rec = e.record_new("story", "New", "words", ok, **W)
    assert rec.id == "US-3" and rec.doc.get("goals") == ["G-1", "G-2"]
    off = make(chain, off=["G-I1", "G-I2"])
    assert off.record_new("story", "Off", "words", {**ok, "goals": "[G-3]", "actor": "claude-code/x"}, **W).id == "US-4"


@pytest.mark.criterion("AC-66")
def test_record_new_story_leaves_the_charters_own_reds_to_lint_unless_no_goal_can_be_read(chain):
    """A legacy or doubled charter goal id is lint's red against the charter, not a refusal of a
    sound story; a charter that yields no goal refuses, naming the charter and its remedy."""
    ok = {"actor": "owner", "date": "2026-10-13", "story_status": "live", "goals": "[G-1]"}
    edit(chain, "docs/charter.md", "| G-2 | two |", "| G2 | two |\n| G-1 | again |")
    assert make(chain).record_new("story", "Sound", "words", ok, **W).id == "US-3"
    write(chain, "docs/charter.md", "# Charter\n\n| # | Goal |\n|---|---|\n| Goal 1 | reworded |\n")
    with pytest.raises(Refusal, match=r"no story can be checked against the charter: docs/charter\.md: no goal rows.*Remedy: give each goal a row led by its id"):
        make(chain).record_new("story", "Blocked", "words", ok, **W)
    with pytest.raises(Refusal, match=r"context\.toml: \[guards\] charter names docs/gone\.md, which does not exist\. Remedy: fix the path"):
        make(chain, charter="docs/gone.md").record_new("story", "Blocked", "words", ok, **W)
    assert sorted(p.name for p in (chain / "docs/stories").iterdir()) == ["US-1-words.md", "US-2-words.md", "US-3-sound.md"]


@pytest.mark.criterion("AC-66")
def test_record_new_story_without_a_date_is_dated_today_before_the_checks_run(chain):
    """The intake command passes no date (CLAUDE.md § Procedures): a required date-typed key is
    filled with today (AC-25) before G-I2's write-time twin reads it, so it is not refused."""
    cfg = config()
    cfg["kinds"]["story"].update(required=["title", "date"], types={"goals": "list", "date": "date"})
    (chain / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    e = Engine(chain)
    rec = e.record_new("story", "Undated", "words", {"actor": "owner", "story_status": "live", "goals": "[G-1]"}, **W)
    assert rec.id == "US-3" and str(rec.doc.get("date")) == str(e.today())
    assert reds(e, "G-I2") == []


# -- G-I1 on the board: open tasks name the goals they serve (CE-99, DEC-64) ---------------


def goal_tasks(root, **guards) -> Engine:
    """The chain with `[guards] task_goals` naming the task kind, whose `goals` is a list."""
    cfg = config(**{"task_goals": "task", **guards})
    cfg["kinds"]["task"]["types"] = {"goals": "list", "deps": "list"}
    (root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    return Engine(root)


def goal_task(root, tid: str, goals: str | None, state: str = "open") -> None:
    status = "deprecated" if state == "closed" else "draft"
    line = "" if goals is None else f"goals: {goals}\n"
    write(root, f"tasks/{tid}-x.md", f"---\ntype: Task\nid: {tid}\ntitle: t\npri: LATER\nstate: {state}\nstatus: {status}\n{line}---\n\nbody\n")


@pytest.mark.criterion("AC-86")
def test_g_i1_every_open_task_names_goals_of_the_charter_in_the_standard_form(chain):
    goal_task(chain, "CE-1", "[G-1, G-2]")
    goal_task(chain, "CE-2", None)
    goal_task(chain, "CE-3", "[G-9]")
    goal_task(chain, "CE-4", "[G2]")  # a task's goals are written by `task set`: no legacy form
    goal_task(chain, "CE-5", None, state="closed")  # history: filed before tasks carried goals
    assert reds(goal_tasks(chain), "G-I1") == [
        "tasks/CE-2-x.md: CE-2 names no goal (`goals` is empty)",
        "tasks/CE-3-x.md: CE-3 `goals` names G-9, which is not a goal of the charter",
        "tasks/CE-4-x.md: CE-4 `G2` in `goals` is not in the charter's form; write G-2",
    ]
    assert reds(make(chain), "G-I1") == []  # off while `task_goals` is unset
    assert reds(goal_tasks(chain, off=["G-I1"]), "G-I1") == []


@pytest.mark.criterion("AC-86")
def test_g_i1_task_goals_without_a_charter_is_red_half_set(chain):
    assert reds(goal_tasks(chain, charter=""), "G-I1") == [
        "context.toml: [guards] task_goals is set but `charter` is not, so no task's goals are checked"]


@pytest.mark.criterion("AC-86")
def test_task_new_and_task_set_refuse_goals_the_charter_lacks_before_writing(chain):
    e = goal_tasks(chain)
    for goals, match in [([], r"names no goal"), (["G-3"], r"names G-3, which is not a goal of the charter"), (["G1"], r"not in the charter's form; write G-1")]:
        with pytest.raises(Refusal, match=match):
            e.new("task", "New", goals=goals, **W)
        assert not (chain / "tasks").exists() or list((chain / "tasks").iterdir()) == []
    rec = e.new("task", "New", goals=["G-2"], **W)
    assert rec.doc.get("goals") == ["G-2"]
    with pytest.raises(Refusal, match=r"names G-8, which is not a goal of the charter"):
        e.set(rec.id, {"goals": "[G-8]"}, **W)
    with pytest.raises(Refusal, match=r"names no goal"):
        e.set(rec.id, {}, unset=("goals",), **W)
    assert e.store.get(rec.id).doc.get("goals") == ["G-2"]
    assert e.set(rec.id, {"goals": "[G-1, G-2]"}, **W) == f"{rec.id}: set goals"
    assert e.new("task", "Housekeeping", **W).doc.get("goals") is None  # goals=None: no judgement asked of a tool
    assert make(chain).new("task", "Unchecked", goals=[], **W).id  # off while `task_goals` is unset


@pytest.mark.criterion("AC-86")
def test_task_reopen_refuses_a_task_that_would_reopen_with_no_goals(chain):
    """CE-103: G-I1 reads only open tasks, so a task closed before tasks carried goals reopens
    into a red lint unless the reopen checks what `task new` and `task set` check."""
    e = goal_tasks(chain)
    goal_task(chain, "CE-1", None, state="closed")
    goal_task(chain, "CE-2", "[G-9]", state="closed")
    goal_task(chain, "CE-3", "[G-2]", state="closed")
    for tid, match in [("CE-1", r"reopening CE-1 would leave an open task G-I1 fails: the task names no goal"), ("CE-2", r"names G-9, which is not a goal of the charter")]:
        with pytest.raises(Refusal, match=match) as r:
            e.reopen(tid, "more to do", **W)
        assert f"`task set {tid} --set goals=[GOAL-n,...]`" in r.value.remedy
        assert e.store.get(tid).doc.get("state") == "closed"
    e.set("CE-1", {"goals": "[G-1]"}, **W)  # the remedy: a closed task takes its goals
    assert e.reopen("CE-1", "more to do", **W) == "CE-1: reopened"
    assert e.reopen("CE-3", "more to do", **W) == "CE-3: reopened"
    assert make(chain).reopen("CE-2", "unchecked", **W) == "CE-2: reopened"  # off while `task_goals` is unset


@pytest.mark.criterion("AC-86")
def test_task_new_through_the_cli_takes_goals_and_refuses_none(chain):
    from context_engine.cli import run

    goal_tasks(chain)
    argv = ["--root", str(chain), "--session", W["session"], "--actor", ACTOR, "task", "new", "Via CLI"]
    with pytest.raises(Refusal, match=r"names no goal"):
        run(argv)
    code, out = run([*argv, "--goals", "G-1, G-2"])
    assert code == 0 and Engine(chain).store.get(out.split(":")[0]).doc.get("goals") == ["G-1", "G-2"]
    from context_engine import ops

    o = ops.OPS["task_new"]  # the MCP tool's path: `goals` left out is None, not a pass
    with pytest.raises(Refusal, match=r"names no goal"):
        o.call(o.target(str(chain)), ops.Caller(W["session"], ACTOR), title="Via MCP")


# -- G-T1 ----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-92")
def test_orient_names_the_items_g_t1_counts_for_each_unspecified_story(chain):
    """CE-48 (CE-25's review): lint prints only failures, so a passing mention that keeps G-T1
    green shows only in orient, where the session reads it at intake."""
    heading = "## Unspecified stories and the items G-T1 counts\n"
    story(chain, "US-3", status="unspecified")
    story(chain, "US-4", status="unspecified")
    task(chain, "CE-1", "Mentions US-3 in passing.")
    task(chain, "CE-2", "Specify US-3 with the owner.")
    task(chain, "CE-3", "Specify US-4.", state="closed")  # closed: not counted
    task(chain, "CE-4", "Mentions US-40 and XUS-4 only.")
    e = make(chain, {"ledger": "ledger.md", "handoff": "HANDOFF.md"})
    section = e.orient("2026-10-13a").split(heading, 1)[1].split("\n## ", 1)[0]
    assert section.splitlines() == [
        "- US-3: named by CE-1, CE-2; G-T1 counts them: check one is the task to specify US-3",
        "- US-4: no open board item names it (G-T1 is red): `task new` the work to specify it",
    ], section
    assert heading not in make(chain, {"ledger": "ledger.md", "handoff": "HANDOFF.md"}, stories="").orient("2026-10-13a")  # off while `stories` is unset


@pytest.mark.criterion("AC-67")
def test_g_t1_a_live_story_has_a_criterion_and_an_unspecified_one_a_board_item(chain):
    story(chain, "US-3")
    story(chain, "US-4", status="unspecified")
    story(chain, "US-5", status="unconfirmed", actor="agent (reconstructed from notes)")  # waits on the owner
    edit(chain, "docs/criteria.md", "| AC-3 | c | DEC-1 | manual |", "| AC-3 | c | DEC-1 | manual |\n| AC-4 | d | US-3 | retired |")
    assert reds(make(chain), "G-T1") == [
        "docs/stories/US-3-words.md: US-3 is live but no criterion comes from it",
        "docs/stories/US-4-words.md: US-4 is unspecified and no open board item names it",
    ]
    task(chain, "CE-1", "Specify US-4 with the owner.", state="closed")
    task(chain, "CE-2", "Mentions US-40 and XUS-4 only.")
    assert len(reds(make(chain), "G-T1")) == 2
    task(chain, "CE-3", "Specify US-4.")
    edit(chain, "docs/criteria.md", "| AC-4 | d | US-3 | retired |", "| AC-4 | d | US-3 | planned |")
    assert reds(make(chain), "G-T1") == []


# -- G-T2 ----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-68")
def test_g_t2_tested_and_manual_criteria_are_claimed_and_every_claim_resolves(chain):
    assert reds(make(chain), "G-T2") == []  # AC-1 by a marker, AC-3 by a comment: both claim
    edit(chain, "tests/test_a.py", f"# {CRIT}: AC-3", "# no claim")
    edit(chain, "docs/criteria.md", "| AC-2 | b | US-2, DEC-1 | planned |", "| AC-2 | b | US-2, DEC-1 | done |")
    write(chain, "tests/sub/test_b.py", f'@pytest.mark.{CRIT}("AC-9")\ndef test_b():\n    pass\n')
    assert reds(make(chain), "G-T2") == [
        "docs/criteria.md: line 6: AC-2 has status `done`, none of planned, tested, manual, deviates, retired",
        "docs/criteria.md: line 7: AC-3 is `manual` but no test or driver claims it",
        "tests/sub/test_b.py: line 1: claims AC-9, which is not a row of docs/criteria.md",
    ]
    edit(chain, "tests/test_a.py", f'{CRIT}("AC-1")', 'skip("AC-1")')
    assert "docs/criteria.md: line 5: AC-1 is `tested` but no test or driver claims it" in reds(make(chain), "G-T2")


@pytest.mark.criterion("AC-68")
def test_g_t2_claim_pattern_is_configurable_and_needs_exactly_one_group(chain):
    write(chain, "tests/test_a.py", "// covers AC-1\n// covers AC-3\n")
    assert len(reds(make(chain), "G-T2")) == 1  # the default pattern finds nothing: red, not green
    assert reds(make(chain, claim="covers (AC-[0-9]+)"), "G-T2") == []
    for bad, match in [("covers AC-[0-9]+", "has 0 groups"), ("(covers) (AC-[0-9]+)", "has 2 groups"), ("covers (AC-[0-9]+", "not a regular expression")]:
        with pytest.raises(Refusal, match=match):
            from_dict(config(claim=bad))
    with pytest.raises(Refusal, match=r"`stories` names kind 'tale', which is not declared"):
        from_dict(config(stories="tale"))


# -- G-T6 ----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-69")
def test_g_t6_every_criterion_comes_from_a_story_or_decision_that_exists(chain):
    task(chain, "CE-1", "a task")
    edit(chain, "docs/criteria.md", "| AC-3 | c | DEC-1 | manual |", "| AC-3 | c | the owner | manual |\n| AC-4 | d | CE-1, US-9 | planned |\n| AC-5 | e | DEC-1 | retired |")
    assert reds(make(chain), "G-T6") == [
        "docs/criteria.md: line 7: AC-3 names no source (`the owner`)",
        "docs/criteria.md: line 8: AC-4 comes from CE-1, which is neither a story nor a decision",
        "docs/criteria.md: line 8: AC-4 comes from US-9, which is neither a story nor a decision",
    ]


# -- empty and missing sources -------------------------------------------------------------


@pytest.mark.criterion("AC-70")
def test_a_criteria_file_that_is_missing_unreadable_or_empty_is_red_for_each_guard_reading_it(chain):
    (chain / "docs/criteria.md").unlink()
    missing = "context.toml: [working] criteria names docs/criteria.md, which does not exist"
    assert all_reds(make(chain)) == {"G-T1": [missing], "G-T2": [missing], "G-T6": [missing]}
    write(chain, "docs/criteria.md", CRITERIA.replace("| status |", "| state |"))
    nostatus = "docs/criteria.md: line 5: a table of criteria has no `status` column, so its 3 rows cannot be read"
    assert {g: r[:1] for g, r in all_reds(make(chain)).items() if g != "G-T1"} == {"G-T2": [nostatus], "G-T6": [nostatus]}
    write(chain, "docs/criteria.md", CRITERIA.replace("| from |", "| origin |"))
    assert reds(make(chain), "G-T6")[0].endswith("has no source column (`from`, `story` or `source`), so its 3 rows cannot be read")
    write(chain, "docs/criteria.md", CRITERIA.replace("| AC-", "| AC "))  # the id format changed under the pattern
    empty = "docs/criteria.md: no criterion rows: no table row starts with an id (`| AC-1 | ... |`), so nothing is traced"
    reds_ = all_reds(make(chain))
    assert empty in reds_["G-T1"] and empty in reds_["G-T6"] and empty in reds_["G-T2"]


@pytest.mark.criterion("AC-70")
def test_a_row_of_a_criteria_table_not_led_by_a_plain_id_is_red_and_a_legacy_id_is_read_verbatim(chain):
    """Partial extraction: a row the id pattern drops must not pass every guard unread, while the
    other rows parse. An id stamped before the standard form (`AC-05`, `DEC-0007`) is read as written (P3)."""
    write(chain, "docs/decisions/DEC-0007-x.md", "---\ntype: Decision\nid: DEC-0007\ntitle: t\n---\n\nwhy\n")
    edit(chain, "docs/criteria.md", "| AC-3 | c | DEC-1 | manual |", "| AC-3 | c | DEC-1 | manual |\n| **AC-4** | d | US-1 | tested |\n| AC-05 | e | US-99 | planned |\n| AC 6 | f | nobody | tested |\n| AC-7 | g | DEC-0007 | planned |")
    stray = [
        "docs/criteria.md: line 8: a row of a table of criteria is led by `**AC-4**`, which is not an id, so the row is not read",
        "docs/criteria.md: line 10: a row of a table of criteria is led by `AC 6`, which is not an id, so the row is not read",
    ]
    assert all_reds(make(chain)) == {"G-T1": stray, "G-T2": stray, "G-T6": [*stray, "docs/criteria.md: line 9: AC-05 comes from US-99, which is neither a story nor a decision"]}
    from context_engine import guards as G
    text = (chain / "docs/criteria.md").read_text(encoding="utf-8")
    assert make(chain)._criteria() == {r.id for r in G.criteria_rows(text)[0]} == {"AC-1", "AC-2", "AC-3", "AC-05", "AC-7"}


@pytest.mark.criterion("AC-65")
def test_a_row_of_the_goal_table_not_led_by_a_goal_id_is_red(chain):
    edit(chain, "docs/charter.md", "| G-2 | two |", "| G-2 | two |\n| G 3 | three |\n| G-04 | four |\n| Goal-5 | five |")
    assert reds(make(chain), "G-I1") == [
        "docs/charter.md: line 9: a row of the goal table is led by `G 3`, which is not a goal id, so the row is not read as a goal",
        "docs/charter.md: line 10: a row of the goal table is led by `G-04`, which is not a goal id, so the row is not read as a goal",
        "docs/charter.md: line 11: a row of the goal table is led by `Goal-5`, which is not a goal id, so the row is not read as a goal",
    ]


def test_bootstrap_sets_the_intent_sources_only_after_the_first_stories_and_criteria():
    """Set before stories and criteria exist, the guards are red on an empty source, so the
    bootstrap row that sets them must come after the rows that record them, not before the
    lint-green row that opens the first session."""
    from pathlib import Path

    import context_engine

    text = (Path(context_engine.__file__).parent / "kit/docs/runbooks/procedures.md").read_text(encoding="utf-8")
    rows = [ln for ln in text.split("## Bootstrap", 1)[1].split("\n## ", 1)[0].splitlines() if ln.startswith("| ")]

    def at(needle: str) -> int:
        hits = [i for i, row in enumerate(rows) if needle in row]
        assert len(hits) == 1, (needle, hits)
        return hits[0]

    sets = at("`[guards]` `charter`, `stories` and `tests`")
    assert sets > at("Lint is green, then open the first session")
    assert sets > at("Record the owner's charter words and first stories")
    assert sets > at("Draft the criteria")


@pytest.mark.criterion("AC-70")
def test_an_escaped_pipe_stays_inside_its_cell(chain):
    edit(chain, "docs/criteria.md", "| AC-2 | b | US-2, DEC-1 | planned |", "| AC-2 | `a \\| b` pipes are escaped | US-2, DEC-1 | planned |")
    assert all_reds(make(chain)) == {}


@pytest.mark.criterion("AC-70")
def test_g_t2_is_red_on_a_missing_tests_path_or_no_claim_and_off_while_tests_is_unset(chain):
    assert reds(make(chain, tests=["tests", "drivers"]), "G-T2") == ["context.toml: [guards] tests names drivers, which does not exist"]
    write(chain, "tests/test_a.py", "def test_a():\n    pass\n")
    assert reds(make(chain), "G-T2") == ["context.toml: [guards] claim matched nothing under tests, so no test is traced"]
    assert reds(make(chain, tests=[]), "G-T2") == []
    half = "context.toml: [guards] tests is set but [working] criteria is not, so no claim is traced"
    assert all_reds(make(chain, working={"criteria": ""})) == {"G-T2": [half]}  # half set: red; G-T1 and G-T6 are off
    assert all_reds(make(chain, working={"criteria": ""}, tests=["nope"])) == {"G-T2": [half, "context.toml: [guards] tests names nope, which does not exist"]}
    assert all_reds(make(chain, working={"criteria": ""}, tests=[])) == {}  # no criteria file, no tests: the trace guards are off


# -- goal ids: GOAL-n, G-n and the legacy Gn are one goal, by number (CE-56, DEC-232) --------


MIXED = "# Charter\n\n## Goals\n\n| # | Goal |\n|---|---|\n| G-1 | one |\n| GOAL-2 | two |\n| GOAL-10 | ten |\n"


def test_goal_ids_read_goal_n_g_n_and_the_legacy_gn_as_one_goal_by_number():
    from context_engine import guards as G

    assert [G.goal_id(x) for x in ("GOAL-1", "G-3", "G3", "**GOAL-4**", "GOAL3", "G-03", "Goal-5")] == ["GOAL-1", "G-3", "G-3", "GOAL-4", None, None, None]
    assert [G.goal_number(x) for x in ("GOAL-12", "G-12", "G12", "GOAL12")] == [12, 12, 12, None]


def test_g_i1_reads_a_charter_mixing_goal_n_and_g_n_and_a_new_write_takes_the_charters_spelling(tmp_path):
    write(tmp_path, "docs/charter.md", MIXED)
    write(tmp_path, "docs/criteria.md", CRITERIA)
    write(tmp_path, "tests/test_a.py", TEST)
    write(tmp_path, "docs/decisions/DEC-1-x.md", "---\ntype: Decision\nid: DEC-1\ntitle: t\n---\n\nwhy\n")
    story(tmp_path, "US-1", goals="[G1]")  # stored, legacy: reads as goal 1
    story(tmp_path, "US-2", goals="[GOAL-1]")  # stored, in the other form: still goal 1
    assert reds(make(tmp_path), "G-I1") == [
        "docs/charter.md: goal GOAL-2 is served by no story",
        "docs/charter.md: goal GOAL-10 is served by no story",
    ], "unserved goals come out by number: 2 before 10"
    story(tmp_path, "US-3", goals="[GOAL-2, G-10]")
    story(tmp_path, "US-4", goals="[GOAL-9]")
    assert reds(make(tmp_path), "G-I1") == ["docs/stories/US-4-words.md: US-4 `goals` names GOAL-9, which is not a goal of the charter"]
    e = make(tmp_path)
    ok = {"actor": "owner", "date": "2026-10-13", "story_status": "live"}
    for goals, match in [("[GOAL-1]", "`GOAL-1` in `goals` is not in the charter's form; write G-1"), ("[G-2]", "`G-2` in `goals` is not in the charter's form; write GOAL-2"),
                         ("[GOAL-9]", "names GOAL-9, which is not a goal of the charter")]:
        with pytest.raises(Refusal, match=re.escape(match)):
            e.record_new("story", "New", "words", {**ok, "goals": goals}, **W)
    assert e.record_new("story", "New", "words", {**ok, "goals": "[G-1, GOAL-2]"}, **W).doc.get("goals") == ["G-1", "GOAL-2"]


def test_g_i1_reds_two_rows_of_one_goal_number_a_legacy_row_and_a_goal3_row(chain):
    edit(chain, "docs/charter.md", "| G-2 | two |", "| G-2 | two |\n| G-3 | three |\n| GOAL-3 | again |\n| G4 | four |\n| GOAL5 | five |")
    story(chain, "US-3", goals="[G-3, G-4]")
    assert reds(make(chain), "G-I1") == [
        "docs/charter.md: line 12: a row of the goal table is led by `GOAL5`, which is not a goal id, so the row is not read as a goal",
        "docs/charter.md: line 10: goal 3 leads two rows (G-3, GOAL-3)",
        "docs/charter.md: line 11: goal id G4 is not in the standard id form",
    ]


# -- G-T8: a `manual` criterion is named by an open board item (CE-206) -----------------------


@pytest.mark.criterion("AC-299")
def test_g_t8_a_manual_criterion_no_open_board_item_names_is_red(chain):
    e = make(chain)
    red = ["docs/criteria.md: line 7: AC-3 is manual and no open board item names it"]
    assert reds(e, "G-T8") == red
    task(chain, "CE-1", "AC-30 is another row")
    assert reds(make(chain), "G-T8") == red
    task(chain, "CE-2", "automate the driver of AC-3.")
    assert reds(make(chain), "G-T8") == []
    task(chain, "CE-2", "automate the driver of AC-3.", state="closed")
    assert reds(make(chain), "G-T8") == red


@pytest.mark.criterion("AC-299")
def test_g_t8_is_off_when_named_off_and_quiet_on_a_missing_or_empty_criteria_file(chain):
    assert reds(make(chain, off=["G-T8"]), "G-T8") == []
    e = make(chain)
    write(chain, "docs/criteria.md", "# Criteria\n")
    assert reds(e, "G-T8") == []
    (chain / "docs/criteria.md").unlink()
    assert reds(e, "G-T8") == []
