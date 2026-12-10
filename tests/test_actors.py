"""CE-216 (DEC-324): a committed actor names the model by a normalized display name, derived from
the id in CE_ACTOR at write time; the exact id stays in the clone's uncommitted state; lint and the
guards accept both the old and the new form, so history is never rewritten."""

import json
import subprocess

import pytest

from context_engine import actors, ops
from context_engine.errors import Refusal
from context_engine.working import Engine

from test_commit import TODAY, git, mrepo, run  # noqa: F401 (mrepo is a fixture)

# the five spellings the op log signed with on 2026-12-10, as literals (not read from the repo's log)
CENSUS = [
    ("claude-code/claude-opus-5-5", "claude-code/opus-5.5"),
    ("claude-code/claude-sonnet-5-5", "claude-code/sonnet-5.5"),
    ("claude-code/sonnet", "claude-code/sonnet"),
    ("claude-code/claude-haiku-5-5", "claude-code/haiku-5.5"),
    ("claude-code/opus-subagent", "claude-code/opus-subagent"),
]
EXAMPLES = [
    ("claude-code/claude-sonnet-4-5-20250929", "claude-code/sonnet-4.5"),
    ("claude-code/claude-3-5-haiku-20241022", "claude-code/3.5-haiku"),
    ("x/us.anthropic.claude-opus-4-1-20250805-v1:0", "x/opus-4.1"),
    ("claude-code/Opus-5.5", "claude-code/opus-5.5"),
    ("claude-code/test", "claude-code/test"),
    ("claude-code/opus2", "claude-code/opus2"),
    ("codex/gpt-5.1-codex", "codex/gpt-5.1-codex"),
    ("codex/gpt-4-0613", "codex/gpt-4-0613"),  # 4 digits are not joined
    ("claude-code/claude", "claude-code/claude"),  # a bare `claude` stays
]


@pytest.mark.criterion("AC-246")
@pytest.mark.parametrize("given, committed", CENSUS + EXAMPLES)
def test_an_api_id_commits_as_its_normalized_name(given, committed):
    assert actors.committed_actor(given) == committed


@pytest.mark.criterion("AC-246")
def test_a_model_with_a_suffix_or_version_drops_it():
    assert actors.committed_model("claude-opus-5-5[1m]") == "opus-5.5"
    assert actors.committed_model("claude-opus-4-1@20250805") == "opus-4.1"


@pytest.mark.criterion("AC-246")
def test_the_committed_form_is_a_fixed_point_and_old_and_new_meet():
    for given, _ in CENSUS + EXAMPLES:
        once = actors.committed_actor(given)
        assert actors.committed_actor(once) == once, given
    assert (actors.committed_actor("claude-code/claude-opus-5-5") == actors.committed_actor("claude-code/opus-5.5")
            == actors.committed_actor("claude-code/Opus-5_5") == "claude-code/opus-5.5")


@pytest.mark.criterion("AC-246")
@pytest.mark.parametrize("actor", ["human:avery", "human:Claude-Opus-5-5", "process:housekeep", "owner", "owner asked", "agent (reconstructed from claude-opus-5-5/x)", "opus", ""])
def test_people_and_tools_keep_their_actor(actor):
    assert actors.committed_actor(actor) == actor


def _tree_text(root) -> dict[str, str]:
    out = {}
    for p in root.rglob("*"):
        if p.is_file() and ".git" not in p.relative_to(root).parts and not p.name.endswith(".lock"):
            out[p.relative_to(root).as_posix()] = p.read_text(encoding="utf-8", errors="replace")
    return out


@pytest.mark.criterion("AC-246")
def test_every_engine_write_commits_the_normalized_actor(mrepo):
    """Through `Op.call`, as the CLI and the MCP server run it: nothing committed or written to the
    repo's records carries the API id."""
    c = ops.Caller(actor="claude-code/claude-opus-5-5")
    run(mrepo, "session_start", c)
    run(mrepo, "task_new", c, title="Build the parser")
    run(mrepo, "task_comment", c, id="CE-1", text="half way")
    run(mrepo, "record_new", c, kind="decision", title="Kept", body="The call.", fields={"actor": "claude-code/claude-sonnet-5-5", "decision_status": "PROVISIONAL"})
    run(mrepo, "session_close", c, rows="CE-1", summary=["built"], guards="gate 3 passed", read="board")
    assert c.actor == "claude-code/opus-5.5"
    tree = _tree_text(mrepo)
    leaks = {name for name, text in tree.items() if "claude-opus-5-5" in text and not name.startswith(".context")}
    assert leaks == set(), leaks
    assert "claude-sonnet-5-5" not in "".join(t for n, t in tree.items() if not n.startswith(".context"))
    log = (mrepo / Engine(mrepo).store.config.oplog).read_text(encoding="utf-8").splitlines()
    assert log and {json.loads(ln)["actor"] for ln in log if ln.strip()} == {"claude-code/opus-5.5"}
    assert "claude-code/opus-5.5" in next(t for n, t in tree.items() if n.startswith("tasks/"))
    assert git(mrepo, "grep", "-n", "claude-opus-5-5", "HEAD", check=False) == ""


@pytest.mark.criterion("AC-247")
def test_the_exact_id_stays_in_uncommitted_state(mrepo):
    c = ops.Caller(actor="claude-code/claude-opus-5-5")
    run(mrepo, "session_start", c)
    run(mrepo, "task_new", c, title="Build the parser")
    for text in ("half way", "and on"):  # the CLI builds a fresh Caller for every command
        run(mrepo, "task_comment", ops.Caller(actor="claude-code/claude-opus-5-5", session=c.session), id="CE-1", text=text)
    e = Engine(mrepo)
    path = (mrepo / e.store.config.lockfile).parent / actors.EXACT_FILE
    rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 1, rows  # once, after several writes
    assert (rows[0]["session"], rows[0]["exact"], rows[0]["actor"]) == (c.session, "claude-code/claude-opus-5-5", "claude-code/opus-5.5")
    assert subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=mrepo).returncode == 0
    assert actors.exact_ids(mrepo, e.store.config) == rows
    d = ops.Caller(actor="claude-code/opus-5.5", session=c.session)
    run(mrepo, "task_comment", d, id="CE-1", text="already committed-shaped")
    assert len(actors.exact_ids(mrepo, e.store.config)) == 1  # nothing to remember for a committed-shaped actor


@pytest.mark.criterion("AC-246")
def test_explicit_agent_actors_are_normalized(mrepo):
    c = ops.Caller(actor="claude-code/claude-opus-5-5")
    run(mrepo, "session_start", c)
    _, out = run(mrepo, "record_new", c, kind="decision", title="Ruled", fields={"actor": "owner asked", "ruled_by": "claude-code/claude-fable-5-2", "decision_status": "PROVISIONAL"},
                 body='Owner, delegating: *"you decide"*\n\n## Ruling\n\nBlue.\n')
    text = "".join(p.read_text(encoding="utf-8") for p in (mrepo / "docs" / "decisions").glob("*.md")) if (mrepo / "docs" / "decisions").is_dir() else _tree_text_all(mrepo)
    assert "ruled_by: claude-code/fable-5.2" in text and "claude-fable-5-2" not in text, text
    with pytest.raises(Refusal):
        run(mrepo, "record_new", c, kind="decision", title="Bad", fields={"actor": "owner asked", "ruled_by": "owner", "decision_status": "PROVISIONAL"},
            body='Owner, delegating: *"you decide"*\n\n## Ruling\n\nBlue.\n')


def _tree_text_all(root) -> str:
    return "".join(_tree_text(root).values())


@pytest.mark.criterion("AC-249")
def test_lint_accepts_both_actor_forms(mrepo):
    """History keeps `claude-code/claude-opus-5-5`; new records carry `claude-code/opus-5.5`: both lint clean."""
    e = Engine(mrepo, today=lambda: TODAY)
    base = [str(f) for f in e.lint()]
    old = ops.Caller(actor="claude-code/claude-opus-5-5")
    run(mrepo, "session_start", old)
    new = ops.Caller(actor="claude-code/opus-5.5", session=old.session)
    for actor, who in (("claude-code/claude-opus-5-5", "old"), ("claude-code/opus-5.5", "new")):
        e.record_new("decision", f"Kept {who}", "The call.", {"actor": actor, "decision_status": "PROVISIONAL"}, session=old.session, actor=actor)
        e.record_new("decision", f"Ruled {who}", 'Owner, delegating: *"you decide"*\n\n## Ruling\n\nBlue.\n',
                     {"actor": "owner asked", "ruled_by": actor, "decision_status": "PROVISIONAL"}, session=old.session, actor=actor)
    run(mrepo, "task_new", old, title="Both forms")
    e.comment("CE-1", "old line", session=old.session, actor="claude-code/claude-opus-5-5")
    run(mrepo, "task_comment", new, id="CE-1", text="new line")
    assert [str(f) for f in Engine(mrepo, today=lambda: TODAY).lint() if "G-W5" not in str(f)] == [x for x in base if "G-W5" not in x]


@pytest.mark.criterion("AC-246")
def test_an_answered_ask_normalizes_its_ruler(mrepo):
    """`ask_answered` (and `ask_answer`) write `ruled_by` into a decision's front matter and body."""
    from conftest import ASK_BODY

    c = ops.Caller(actor="claude-code/claude-opus-5-5")
    run(mrepo, "session_start", c)
    run(mrepo, "ask_new", c, title="Pick a colour?", body=ASK_BODY, answered="you decide", decision_title="Blue", ruling="Blue.", ruled_by="claude-code/claude-fable-5-2")
    text = _tree_text_all(mrepo)
    assert "ruled_by: claude-code/fable-5.2" in text and "claude-fable-5-2" not in text
