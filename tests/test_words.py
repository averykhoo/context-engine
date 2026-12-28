"""The owner's words as their own record kind, and stories that cite them (CE-349, DEC-462, DEC-463,
DEC-465, DEC-466, DEC-468; FRAMEWORK §3.2). The new story form needs `[guards] words` and a `replaced`
stories kind; a repo with neither behaves as before (the existing tests, unedited, pin that)."""

import json

import pytest

from context_engine import guards, ops
from context_engine.config import from_dict
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import ASK_BODY, _toml
from test_intent import CHARTER, W, config, edit, reds, write
from test_retire import snapshot
from test_working import NOTE

AGENT = "agent (claude-code/test)"
WORDS_KIND = {"type": "Words", "prefix": "SAID", "dir": "docs/words", "mode": "append-only", "required": ["title", "actor", "date"], "types": {"date": "date"}}
STORY_KIND = {"type": "Story", "prefix": "US", "dir": "docs/stories", "mode": "replaced", "required": ["title"], "types": {"goals": "list", "words": "list"}}
NEW = {"actor": AGENT, "date": "2026-12-22", "story_status": "live", "goals": "[G-1]"}
CRITERIA = "# Criteria\n\n| id | criterion | from | status |\n|---|---|---|---|\n| AC-1 | a | US-1 | tested |\n"


def wcfg(**guards) -> dict:
    c = config(**{"words": "words", **guards})
    c["kinds"]["words"] = dict(WORDS_KIND)
    c["kinds"]["story"] = {**STORY_KIND, "types": dict(STORY_KIND["types"])}
    return c


def build(root, c=None) -> Engine:
    (root / "context.toml").write_text(_toml(c or wcfg()), encoding="utf-8")
    return Engine(root)


def hand_story(root, sid: str, words: str = "[SAID-1]", status: str = "live", actor: str = AGENT, extra: str = "", goals: str = "[G-1]") -> None:
    write(root, f"docs/stories/{sid}-s.md", f"---\ntype: Story\nid: {sid}\ntitle: t\nactor: {actor}\ndate: 2026-12-22\nstory_status: {status}\ngoals: {goals}\nwords: {words}\n{extra}---\n\nThe statement.\n")


def decision(root, did: str, actor: str = "owner", status: str = "ACCEPTED") -> None:
    write(root, f"docs/decisions/{did}-x.md", f"---\ntype: Decision\nid: {did}\ntitle: t\nactor: {actor}\ndecision_status: {status}\n---\n\nwhy\n")


@pytest.fixture
def repo(tmp_path):
    """Two goals; SAID-1 the owner's words; DEC-1 an owner's decision, DEC-2 an agent's; US-1 live on SAID-1 with
    its criterion; US-2 an invented story serving the second goal."""
    write(tmp_path, "docs/charter.md", CHARTER)
    write(tmp_path, "docs/criteria.md", CRITERIA)
    write(tmp_path, "tests/test_a.py", '@pytest.mark.criterion("AC-1")\ndef test_a():\n    pass\n')
    decision(tmp_path, "DEC-1")
    decision(tmp_path, "DEC-2", actor="claude-code/test", status="PROVISIONAL")
    e = build(tmp_path)
    e.record_new("words", "first message", "the owner said this\nAGENT: answering a question", {"actor": "owner", "date": "2026-12-22"}, **W)
    hand_story(tmp_path, "US-1")
    hand_story(tmp_path, "US-2", words="[]", goals="[G-2]", extra="invented: a close must never lose work\n")
    return tmp_path


def lint(e: Engine, guard: str) -> list[str]:
    return reds(e, guard)


# -- config load ---------------------------------------------------------------------------


@pytest.mark.criterion("AC-285")
def test_config_load_checks_the_words_kind(tmp_path):
    from_dict(wcfg())  # whole: loads
    bad = wcfg(words="nope")
    with pytest.raises(Refusal, match="`words` names kind 'nope', which is not declared"):
        from_dict(bad)
    c = wcfg()
    c["kinds"]["words"]["mode"] = "replaced"
    with pytest.raises(Refusal, match="whose mode is 'replaced'"):
        from_dict(c)
    c = wcfg()
    del c["kinds"]["story"]["types"]["words"]
    with pytest.raises(Refusal, match='add `words = "list"`'):
        from_dict(c)
    for mode in ("replaced", "append-only"):  # `words` unset: nothing changes, whatever the stories' mode
        c = config()
        c["kinds"]["story"]["mode"] = mode
        from_dict(c)


# -- the words record ----------------------------------------------------------------------


@pytest.mark.criterion("AC-285")
def test_a_words_record_takes_only_a_humans_actor_at_write_and_at_rest(repo):
    e = build(repo)
    assert e.record_new("words", "second", "more words", {"actor": "human:morgan"}, **W).id == "SAID-2"
    for actor in (AGENT, "claude-code/x"):
        with pytest.raises(Refusal, match="neither `owner` nor `human:<id>`"):
            e.record_new("words", "bad", "w", {"actor": actor}, **W)
    with pytest.raises(Refusal, match="neither `owner` nor `human:<id>`"):
        e.record_new("words", "bad", "w", {}, **W)
    assert len(list((repo / "docs/words").glob("SAID-*.md"))) == 2
    write(repo, "docs/words/SAID-9-h.md", "---\ntype: Words\nid: SAID-9\ntitle: h\nactor: claude-code/x\ndate: 2026-12-22\n---\n\nhand written\n")
    assert any("SAID-9" in r and "neither `owner` nor `human:<id>`" in r for r in lint(build(repo), "G-I2"))


@pytest.mark.criterion("AC-285")
def test_a_words_record_is_frozen(repo):
    e = build(repo)
    before = snapshot(repo)
    with pytest.raises(Refusal, match="a later message is its own record"):
        e.amend("SAID-1", "more", **W)
    assert snapshot(repo) == before
    e.correct("SAID-1", "owner said", "[that]", **W)
    assert [r for r in lint(e, "G-D10") if "SAID" in r] == []
    p = next((repo / "docs/words").glob("SAID-1-*.md"))
    p.write_text(p.read_text(encoding="utf-8").replace("the owner said", "the owner sad"), encoding="utf-8")
    assert any("SAID-1" in r for r in lint(e, "G-D10"))


# -- a story in the new form ---------------------------------------------------------------


@pytest.mark.criterion("AC-286")
def test_a_new_story_is_an_unhashed_statement_citing_owner_words(repo):
    e = build(repo)
    rec = e.record_new("story", "Three words", "A statement an agent wrote.", {**NEW, "words": "[SAID-1, DEC-1]"}, **W)
    assert rec.id == "US-3" and "body_sha" not in rec.path.read_text(encoding="utf-8")
    assert ops.record_new(e, type("C", (), {"kw": W})(), "story", "Four", "s", {**NEW, "words": "[SAID-1]"})[1].split(": ", 1)[1].startswith("created (")
    p = rec.path
    p.write_text(p.read_text(encoding="utf-8").replace("A statement an agent wrote.", "A better statement."), encoding="utf-8")
    assert lint(e, "G-I2") == [] and [r for r in lint(e, "G-D10") if "US-" in r] == []


@pytest.mark.criterion("AC-286")
@pytest.mark.parametrize("fields, why", [
    ({"words": "[SAID-99]"}, "which is no words record or decision"),
    ({"words": "[CE-1]"}, "which is no words record or decision"),
    ({"words": "[US-1]"}, "which is no words record or decision"),
    ({"words": "[]"}, "cites no owner words"),
    ({"words": "[DEC-2]"}, "cites no owner words"),
    ({"words": "[SAID-1]", "actor": "owner"}, "is not `agent (<who wrote it>)`"),
    ({"words": "[SAID-1]", "actor": "claude-code/x"}, "is not `agent (<who wrote it>)`"),
    ({"words": "[SAID-1]", "story_status": "retired"}, "which only `record retire` sets"),
    ({"words": "[SAID-1]", "story_status": "unspecified", "invented": "yes"}, "`invented` must state the idea"),
    ({"words": "[SAID-1]", "invented": "true"}, "`invented` must state the idea"),
    ({"words": "[]", "invented": "Yes"}, "`invented` must state the idea"),
    ({"words": "[SAID-99]", "invented": "an idea"}, "which is no words record or decision"),
])
def test_a_new_story_that_breaks_a_rule_is_refused_and_nothing_is_written(repo, fields, why):
    e = build(repo)
    before = snapshot(repo)
    with pytest.raises(Refusal, match=why.replace("(", r"\(").replace(")", r"\)")):
        e.record_new("story", "Bad", "s", {**NEW, **fields}, **W)
    assert snapshot(repo) == before


@pytest.mark.criterion("AC-286")
def test_at_rest_the_same_rules_are_red(repo):
    e = build(repo)
    assert lint(e, "G-I2") == []
    edit(repo, "docs/stories/US-1-s.md", "words: [SAID-1]", "words: [SAID-99]")
    assert any("US-1" in r and "`words` names SAID-99" in r for r in lint(e, "G-I2"))
    edit(repo, "docs/stories/US-1-s.md", "words: [SAID-99]", "words: [SAID-1]")
    edit(repo, "docs/stories/US-1-s.md", "words: [SAID-1]\n", "words: [SAID-1]\nbody_sha: sha256:00\n")
    assert any("still in the old form" in r for r in lint(e, "G-I2"))
    edit(repo, "docs/stories/US-1-s.md", "body_sha: sha256:00\n", "")
    edit(repo, "docs/stories/US-1-s.md", "story_status: live", "story_status: unconfirmed")
    edit(repo, "docs/stories/US-1-s.md", "words: [SAID-1]", "words: []")
    assert lint(e, "G-I2") == []  # unconfirmed needs no words
    edit(repo, "docs/stories/US-1-s.md", "story_status: unconfirmed", "story_status: live")
    assert any("cites no owner words" in r for r in lint(e, "G-I2"))


@pytest.mark.criterion("AC-287")
def test_an_invented_story_states_its_idea_and_needs_no_criterion(repo):
    e = build(repo)
    assert lint(e, "G-T1") == [] and lint(e, "G-I2") == []
    assert len(e.record_new("story", "Invented", "s", {**NEW, "words": "[]", "invented": "a close must never lose work"}, **W).id) > 0
    edit(repo, "docs/stories/US-2-s.md", "invented: a close must never lose work\n", "")
    assert any("US-2" in r and "no criterion comes from it" in r for r in lint(e, "G-T1"))
    assert any("US-2" in r and "cites no owner words" in r for r in lint(e, "G-I2"))
    edit(repo, "docs/stories/US-2-s.md", "words: []\n", "words: []\ninvented: ''\n")
    assert any("`invented` must state the idea" in r for r in lint(e, "G-I2"))


# -- owner authority -----------------------------------------------------------------------


@pytest.mark.criterion("AC-287")
def test_a_story_proves_owner_intent_only_through_the_words_it_cites(repo):
    e = build(repo)
    own = lambda ref: e._owner_record(ref, None)[1]  # noqa: E731
    assert own("SAID-1") and own("US-1") and own("DEC-1")
    assert not own("US-2")  # invented
    assert not own("DEC-2")
    hand_story(repo, "US-3", words="[DEC-2]")
    hand_story(repo, "US-4", words="[US-4]")  # cites itself: no recursion, no authority
    hand_story(repo, "US-5", words="[SAID-1]", status="unspecified")
    hand_story(repo, "US-6", words="[SAID-1]", status="retired")
    hand_story(repo, "US-7", words="[DEC-3]")
    decision(repo, "DEC-3")
    hand_story(repo, "US-8", words="[US-1]")  # a statement citing a statement: never followed, so no authority
    hand_story(repo, "US-9", words="[SAID-1]", extra="invented: an idea that cites words\n")  # invented: no authority even with words
    assert not (own("US-3") or own("US-4") or own("US-5") or own("US-6") or own("US-8") or own("US-9"))
    assert own("US-7")
    decision(repo, "DEC-3", status="SUPERSEDED")
    assert not own("US-7")
    write(repo, "docs/words/SAID-5-agent.md", "---\ntype: Words\nid: SAID-5\ntitle: a\nactor: claude-code/x\ndate: 2026-12-22\n---\n\nw\n")
    assert not own("SAID-5")


@pytest.mark.criterion("AC-287")
def test_decision_accept_covered_by_takes_a_cited_story_and_refuses_an_invented_one(repo):
    e = build(repo)
    write(repo, "docs/decisions/DEC-5-y.md", "---\ntype: Decision\nid: DEC-5\ntitle: a call\nactor: claude-code/test\ndecision_status: PROVISIONAL\n---\n\ncall\n")
    assert "DEC-5" in e.decision_accept(["DEC-5"], covered_by="US-1", **W)
    write(repo, "docs/decisions/DEC-6-y.md", "---\ntype: Decision\nid: DEC-6\ntitle: a call\nactor: claude-code/test\ndecision_status: PROVISIONAL\n---\n\ncall\n")
    with pytest.raises(Refusal, match="an invented one never does"):
        e.decision_accept(["DEC-6"], covered_by="US-2", **W)
    assert "DEC-6" in e.decision_accept(["DEC-6"], covered_by="SAID-1", **W)


@pytest.mark.criterion("AC-287")
def test_ask_decide_takes_owner_words_and_a_cited_story_as_its_source_and_refuses_an_invented_one(repo):
    c = wcfg()
    board = {"mode": "replaced", "dir": "tasks", "required": ["title", "pri", "state"], "enums": c["kinds"]["task"]["enums"]}
    c["kinds"]["question"] = {**board, "type": "Question", "prefix": "ASK"}
    c["working"] |= {"board": ["task", "question"], "question": "question", "ledger": "docs/ledger/ledger.md", "handoff": "HANDOFF.md"}
    write(repo, "HANDOFF.md", NOTE.format(key="2026-12-21a"))
    write(repo, "docs/ledger/ledger.md", "# Session ledger\n\nNewest first.\n")
    e = build(repo, c)
    w = {"session": e.session_start(actor=W["actor"]), "actor": W["actor"]}

    def decide(qid: str, src: str) -> str:
        return e.ask_decide(qid, "It follows.", title="This way", sources=[src], opinion="Agreed.", opinion_by="claude-code/other", **w)

    hand_story(repo, "US-3", words="[DEC-2]")  # rests on an agent's call alone
    decision(repo, "DEC-4", status="DEFERRED")
    hand_story(repo, "US-4", words="[DEC-4]")  # rests on an owner's decision that settles nothing yet
    q = e.ask_new("Which way?", body=ASK_BODY, **w).id
    before = snapshot(repo)
    for src in ("US-2", "US-3", "US-4"):  # US-2 is invented
        with pytest.raises(Refusal, match="an invented one never does"):
            decide(q, src)
    assert snapshot(repo) == before
    assert decide(q, "US-1").startswith(f"{q}: decided by the agent as ")
    q2 = e.ask_new("Which one?", body=ASK_BODY, **w).id
    assert decide(q2, "SAID-1").startswith(f"{q2}: decided by the agent as ")
    said(e, "never mind that one")
    e.retire("US-1", "SAID-2: never mind that one", by="owner", **w)
    q3 = e.ask_new("Which now?", body=ASK_BODY, **w).id
    for src in ("US-1", "SAID-1", "SAID-2"):
        with pytest.raises(Refusal, match="every story citing it is retired"):
            decide(q3, src)


def said(e: Engine, body: str, **extra) -> str:
    return e.record_new("words", body, body, {"actor": "owner", "date": "2026-12-22", **extra}, **W).id


def with_status(root, ref: str, status: str) -> None:
    """A hand edit: `status` on a words record, which no operation writes."""
    p = next((root / "docs/words").glob(f"{ref}-*.md"))
    edit(root, p.relative_to(root).as_posix(), f"id: {ref}\n", f"id: {ref}\nstatus: {status}\n")


def agent_call(root, n: int) -> str:
    decision(root, f"DEC-{n}", actor="claude-code/test", status="PROVISIONAL")
    return f"DEC-{n}"


def counts_everywhere(e: Engine, repo, ref: str, want: bool) -> None:
    """The three places that ask whether ``ref`` is the owner's agree: the shared test `ask decide` and `decision
    accept --covered-by` read, the accept itself, and (for a words record) a new live story citing it."""
    assert e._owner_record(ref, None)[1] is want, ref
    did = agent_call(repo, 50 + len(list((repo / "docs/decisions").glob("*.md"))))
    before = snapshot(repo)
    if want:
        assert did in e.decision_accept([did], covered_by=ref, **W)
    else:
        with pytest.raises(Refusal, match="is not an owner record"):
            e.decision_accept([did], covered_by=ref, **W)
        assert snapshot(repo) == before
        if ref.startswith("SAID"):
            for more in ("", ", DEC-1"):  # beside an owner's decision too: the new story would make the words count again
                with pytest.raises(Refusal, match=f"cites {ref}, which no longer counts as the owner's words"):
                    e.record_new("story", "Again", "s", {**NEW, "words": f"[{ref}{more}]"}, **W)
            assert snapshot(repo) == before


@pytest.mark.criterion("AC-287")
def test_words_stop_counting_once_every_story_citing_them_is_retired(repo):
    e = build(repo)
    assert said(e, "never mind that one") == "SAID-2" and said(e, "another message") == "SAID-3"
    counts_everywhere(e, repo, "SAID-1", True)
    e.retire("US-1", "SAID-2: never mind that one", by="owner", **W)
    counts_everywhere(e, repo, "SAID-1", False)  # the withdrawn words
    counts_everywhere(e, repo, "SAID-2", False)  # the withdrawal is cited by the story it retired, and by no other
    counts_everywhere(e, repo, "US-1", False)
    counts_everywhere(e, repo, "SAID-3", True)  # no story cites it
    hand_story(repo, "US-3", words="[SAID-1]", extra="invented: an idea on withdrawn words\n")
    counts_everywhere(e, repo, "SAID-1", False)  # an invented story does not bring words back


@pytest.mark.criterion("AC-287")
@pytest.mark.parametrize("status", ["live", "unspecified", "unconfirmed"])
def test_words_a_standing_story_still_cites_count_though_another_was_retired(repo, status):
    e = build(repo)
    hand_story(repo, "US-3", words="[SAID-1]", status=status)
    said(e, "drop the first one, keep the other")
    e.retire("US-1", "SAID-2: drop the first one", by="owner", **W)
    counts_everywhere(e, repo, "SAID-1", True)
    assert e._owner_record("US-3", None)[1] is (status == "live")


@pytest.mark.criterion("AC-287")
def test_a_message_that_withdraws_one_story_and_asks_for_another_counts_through_the_new_one(repo):
    e = build(repo)
    said(e, "not that; do this instead")
    new = e.record_new("story", "Do this", "s", {**NEW, "words": "[SAID-2]"}, **W).id
    e.retire("US-1", "SAID-2: not that", by="owner", superseded_by=new, **W)
    counts_everywhere(e, repo, "SAID-2", True)
    counts_everywhere(e, repo, new, True)


@pytest.mark.criterion("AC-287")
@pytest.mark.parametrize("status", ["deprecated", "draft"])
def test_a_words_record_not_in_its_live_state_does_not_count(repo, status):
    e = build(repo)
    ref = said(e, "old words")
    with_status(repo, ref, status)
    counts_everywhere(e, repo, ref, False)
    hand_story(repo, "US-3", words=f"[{ref}]")
    assert not e._owner_record("US-3", None)[1]
    counts_everywhere(e, repo, said(e, "good words", status="stable"), True)


@pytest.mark.criterion("AC-287")
@pytest.mark.parametrize("form", ["apart", "old", "unset-by-type", "unset-by-key"])
def test_only_a_story_counts_by_its_story_status(repo, form):
    """An agent's decision or task carrying `story_status: live` is no owner record, in either form of repo."""
    if form == "apart":
        e = build(repo)
    else:
        c = config(**({} if form == "old" else {"stories": "", "charter": ""}))
        kind = "Story"
        if form == "unset-by-key":  # a repo's own type for its stories: the declared key tells them
            kind = c["kinds"]["story"]["type"] = "Wish"
            c["kinds"]["story"]["enums"] = {"story_status": ["live", "retired"]}
        e = build(repo, c)
        write(repo, "docs/stories/US-4-o.md", f"---\ntype: {kind}\nid: US-4\ntitle: t\nactor: owner\ndate: 2026-12-22\nstory_status: live\ngoals: [G-1]\n---\n\nw\n")
        assert e._owner_record("US-4", None) == ("US-4", True)
    for rel, rid, head in (("docs/decisions/DEC-8-s.md", "DEC-8", "type: Decision\nactor: claude-code/test\ndecision_status: PROVISIONAL"),
                           ("tasks/CE-8-s.md", "CE-8", "type: Task\nactor: owner\npri: LATER\nstate: open\nstatus: draft")):
        write(repo, rel, f"---\n{head}\nid: {rid}\ntitle: t\nstory_status: live\n---\n\nb\n")
        assert e._owner_record(rid, None) == (rid, False)


@pytest.mark.criterion("AC-287")
def test_the_refusal_speaks_of_cited_words_only_where_they_are_kept_apart(repo):
    for c, apart in ((wcfg(), True), (config(), False)):
        e = build(repo, c)
        with pytest.raises(Refusal, match="is not an owner record") as err:
            e.decision_accept(["DEC-2"], covered_by="DEC-2", **W)
        assert ("counts only through owner words" in err.value.remedy) is apart


# -- why -----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-288")
def test_why_a_words_record_lists_the_stories_decisions_and_tasks_that_cite_it(repo):
    write(repo, "docs/decisions/DEC-7-z.md", "---\ntype: Decision\nid: DEC-7\ntitle: z\nactor: owner\ndecision_status: ACCEPTED\nrefs: [SAID-1]\n---\n\nw\n")
    write(repo, "tasks/CE-1-x.md", "---\ntype: Task\nid: CE-1\ntitle: tt\npri: LATER\nstate: open\nstatus: draft\nsource: SAID-1, US-9\n---\n\nb\n")
    write(repo, "tasks/CE-2-x.md", "---\ntype: Task\nid: CE-2\ntitle: other\npri: LATER\nstate: open\nstatus: draft\nsource: SAID-10\n---\n\nb\n")
    hand_story(repo, "US-3", words="[SAID-1, DEC-1]")
    e = build(repo)
    rows = e.why("SAID-1")
    assert [r.split()[0] for r in rows] == ["DEC-7", "US-1", "US-3", "CE-1"], rows
    assert "via words" in rows[1] and "via source" in rows[3]
    assert [r.split()[0] for r in e.why("DEC-1")] == ["US-3"]
    assert ops.why(e, type("C", (), {"kw": W})(), "SAID-2")[1] == "no record links SAID-2"
    e2 = Engine(repo)
    assert e2.why("SAID-10")[0].startswith("CE-2")


# -- retire and confirm --------------------------------------------------------------------


@pytest.mark.criterion("AC-286")
def test_retire_in_the_new_form_names_owner_words_and_logs_under_log(repo):
    e = build(repo)
    e.record_new("words", "withdrawal", "never mind that one", {"actor": "owner"}, **W)  # SAID-2
    for why, match in (("no id here", "names no record holding their words"), ("SAID-99: gone", "names no record holding their words"), ("DEC-2: an agent's call", "names no record holding their words")):
        before = snapshot(repo)
        with pytest.raises(Refusal, match=match):
            e.retire("US-1", why, by="owner", **W)
        assert snapshot(repo) == before
    e.retire("US-1", "SAID-2: never mind that one", by="owner", **W)
    text = (repo / "docs/stories/US-1-s.md").read_text(encoding="utf-8")
    assert "words: [SAID-1, SAID-2]" in text and "## Log" in text and "## Amendments" not in text
    assert "retired (by owner): SAID-2: never mind that one" in text
    assert lint(e, "G-I2") == []
    assert "US-1" in " ".join(e.why("SAID-2"))
    with pytest.raises(Refusal, match="already retired"):
        e.retire("US-1", "SAID-2: again", by="owner", **W)


@pytest.mark.criterion("AC-286")
def test_a_storys_own_words_do_not_withdraw_it_and_one_message_may_withdraw_two(repo):
    e = build(repo)
    hand_story(repo, "US-3", words="[SAID-1, DEC-1]")
    before = snapshot(repo)
    for sid, why in (("US-1", "SAID-1: not wanted any more"), ("US-3", "SAID-1, DEC-1: not wanted")):
        with pytest.raises(Refusal, match="already rests on, so it does not withdraw it"):
            e.retire(sid, why, by="owner", **W)
    assert snapshot(repo) == before
    said(e, "never mind both")
    e.retire("US-1", "SAID-2: never mind both", by="owner", **W)
    e.retire("US-3", "SAID-2: never mind both", by="owner", **W)  # though SAID-2 is no source for a call by now
    assert not e._owner_record("SAID-1", None)[1] and lint(e, "G-I2") == []
    dead = said(e, "x")
    with_status(repo, dead, "deprecated")
    hand_story(repo, "US-4", words="[DEC-1]")
    with pytest.raises(Refusal, match="names no record holding their words"):
        e.retire("US-4", f"{dead}: x", by="owner", **W)


@pytest.mark.criterion("AC-286")
@pytest.mark.parametrize("why, took", [
    ("SAID-2: drop it; SAID-3 still holds", ["SAID-2"]),
    ("SAID-2, SAID-3 and SAID-4: drop it, though SAID-5: stays", ["SAID-2", "SAID-3", "SAID-4"]),
    ("SAID-2", ["SAID-2"]),
    ("SAID-3 still holds, SAID-2: drop it", None),
    ("drop it, as SAID-2 says", None),
])
def test_only_the_ids_before_the_colon_withdraw_and_the_reply_names_them(repo, why, took):
    e = build(repo)
    for n in (2, 3, 4, 5):
        assert said(e, f"message {n}") == f"SAID-{n}"
    before = snapshot(repo)
    if took is None:
        with pytest.raises(Refusal, match="names no record holding their words") as err:
            e.retire("US-1", why, by="owner", **W)
        assert "an id after the colon is not taken" in err.value.remedy and snapshot(repo) == before
        return
    assert f"took {', '.join(took)} as the withdrawing words;" in e.retire("US-1", why, by="owner", **W)
    assert e.store.get("US-1").doc.get("words") == ["SAID-1", *took]
    assert [n for n in (2, 3, 4, 5) if e._owner_words(f"SAID-{n}")] == [n for n in (2, 3, 4, 5) if f"SAID-{n}" not in took]


@pytest.mark.criterion("AC-286")
@pytest.mark.parametrize("old", ["live", "unspecified", "unconfirmed"])
@pytest.mark.parametrize("status, words, extra, says", [
    ("live", "[SAID-1, SAID-2]", "", None),
    ("unspecified", "[SAID-2, SAID-1, DEC-1]", "", None),
    ("unconfirmed", "[SAID-1, SAID-2]", "", None),
    ("live", "[SAID-1]", "", "does not cite SAID-2"),
    ("live", "[]", "invented: an idea\n", "is an invented story, .*: SAID-1, SAID-2 would stop counting"),
    ("live", "[SAID-1, SAID-2]", "invented: an idea\n", "is an invented story, .*: SAID-1, SAID-2 would stop counting"),
    ("retired", "[SAID-1, SAID-2]", "", "is retired, so it cannot replace"),
])
def test_an_agents_retire_never_stops_owner_words_from_counting(repo, old, status, words, extra, says):
    e = build(repo)
    said(e, "a second message")
    hand_story(repo, "US-1", words="[SAID-1, SAID-2]", status=old)
    hand_story(repo, "US-3", words=words, status=status, extra=extra)
    before = snapshot(repo)
    if says:
        with pytest.raises(Refusal, match=says):
            e.retire("US-1", "restated", by="agent", superseded_by="US-3", **W)
        assert snapshot(repo) == before
    else:
        assert "withdrawing words" not in e.retire("US-1", "restated", by="agent", superseded_by="US-3", **W)
        assert e._owner_words("SAID-1") and e._owner_words("SAID-2")


@pytest.mark.criterion("AC-286")
@pytest.mark.parametrize("why, took, ignored", [
    ("DEC-2, SAID-2: drop it", "SAID-2", "DEC-2"),
    ("SAID-2, SAID-3 and DEC-2: drop it", "SAID-2", "SAID-3, DEC-2"),
    ("SAID-2: drop it, not DEC-2", "SAID-2", None),
])
def test_the_retire_reply_names_each_leading_id_it_ignored(repo, why, took, ignored):
    e = build(repo)
    said(e, "drop it")
    said(e, "a dead one")
    with_status(repo, "SAID-3", "deprecated")
    reply = e.retire("US-1", why, by="owner", **W)
    assert f"; took {took} as the withdrawing words" in reply
    assert (f"; ignored {ignored}: no record of the owner's words that stands" in reply) if ignored else "ignored" not in reply
    assert e.store.get("US-1").doc.get("words") == ["SAID-1", took]


# -- owner words a hand edit stops counting (CE-391) ---------------------------------------


@pytest.mark.criterion("AC-287")
@pytest.mark.parametrize("status", ["deprecated", "draft"])
def test_a_status_that_stops_owner_words_counting_is_red_and_refused_at_write(repo, status):
    e = build(repo)
    before = snapshot(repo)
    with pytest.raises(Refusal, match=f"`status: {status}` stops the owner's words counting") as err:
        said(e, "w", status=status)
    assert err.value.remedy == "leave `status` out" and snapshot(repo) == before
    said(e, "w", status="stable")
    assert lint(e, "G-I2") == []
    with_status(repo, "SAID-1", status)
    assert [r for r in lint(e, "G-I2") if "SAID-1" in r and "stops the owner's words counting" in r]


@pytest.mark.criterion("AC-287")
def test_a_ruled_by_on_a_words_record_is_red_and_refused_at_write(repo):
    e = build(repo)
    before = snapshot(repo)
    with pytest.raises(Refusal, match="`ruled_by: x` stops the owner's words counting") as err:
        said(e, "w", ruled_by="x")
    assert err.value.remedy.startswith("leave `ruled_by` out") and snapshot(repo) == before
    edit(repo, next((repo / "docs/words").glob("SAID-1-*.md")).relative_to(repo).as_posix(), "id: SAID-1\n", "id: SAID-1\nruled_by: x\n")
    assert not e._owner_words("SAID-1")
    red = lint(e, "G-I2")
    assert len(red) == 1 and "SAID-1" in red[0] and "`ruled_by: x` stops" in red[0], red


@pytest.mark.criterion("AC-287")
@pytest.mark.parametrize("old, new, says", [
    ("words: [SAID-1, SAID-2]", "words: [SAID-2]", "kept SAID-1 counting as the owner's words when US-1 was retired, but no longer cites it"),
    ("words: [SAID-1, SAID-2]", "words: [DEC-1]", "kept SAID-1, SAID-2 counting as the owner's words when US-1 was retired, but no longer cites them"),
    ("words: [SAID-1, SAID-2]", "words: [SAID-1, SAID-2]\ninvented: an idea", "but is now `invented`"),
])
@pytest.mark.parametrize("then", ["", "agent", "owner"])
def test_a_hand_edit_of_an_agents_successor_that_stops_owner_words_is_red(repo, old, new, says, then):
    """Also once the successor was itself replaced, or the owner withdrew another story citing the same words."""
    e = build(repo)
    said(e, "a second message")
    hand_story(repo, "US-1", words="[SAID-1, SAID-2]")
    for sid in ("US-3", "US-4") if then else ("US-3",):
        hand_story(repo, sid, words="[SAID-1, SAID-2]")
    e.retire("US-1", "restated", by="agent", superseded_by="US-3", **W)
    last, was = "US-3", "US-1"
    if then == "agent":
        e.retire("US-3", "restated again", by="agent", superseded_by="US-4", **W)
        last, was = "US-4", "US-3"
    elif then == "owner":
        e.retire("US-4", f"{said(e, 'not that one')}: not that one", by="owner", **W)
        was = "US-4"
    assert lint(e, "G-I2") == []
    edit(repo, f"docs/stories/{last}-s.md", old, new)
    assert not e._owner_words("SAID-1")
    red = lint(e, "G-I2")
    assert len(red) == 1 and f"{last} kept" in red[0] and says.replace("US-1 was", f"{was} was") in red[0], red
    hand_story(repo, "US-5", words="[SAID-1, SAID-2]")  # a standing story cites them: they count, so nothing is red
    assert lint(e, "G-I2") == []


@pytest.mark.criterion("AC-287")
def test_deleting_the_last_story_that_kept_owner_words_is_red(repo):
    """An unreadable story is the schema check's to report; a story the owner withdrew before its file went is no loss."""
    e = build(repo)
    said(e, "never mind that one")
    hand_story(repo, "US-3")
    e.retire("US-1", "SAID-2: never mind", by="owner", **W)
    assert e._owner_words("SAID-1") and lint(e, "G-I2") == []
    story = repo / "docs/stories/US-3-s.md"
    text = story.read_bytes()
    story.write_text("---\n: [\n---\n", encoding="utf-8")
    assert not [r for r in lint(e, "G-I2") if "its file is gone" in r]
    story.unlink()
    assert not e._owner_words("SAID-1")
    red = lint(e, "G-I2")
    assert len(red) == 1 and "US-3 kept SAID-1 counting as the owner's words when US-1 was retired, but its file is gone" in red[0], red
    story.write_bytes(text)
    e.retire("US-3", "SAID-2: never mind", by="owner", **W)
    story.unlink()
    assert not e._owner_words("SAID-1") and lint(e, "G-I2") == []


@pytest.mark.criterion("AC-287")
def test_a_changed_story_retired_since_is_not_told_to_undo_the_edit(repo):
    """Undoing it would add an id to a retired story's `words`, which is red too: only a standing story clears it."""
    e = build(repo)
    said(e, "never mind that one")
    hand_story(repo, "US-3", words="[SAID-1, DEC-1]")
    e.retire("US-1", "restated", by="agent", superseded_by="US-3", **W)

    def remedy() -> str:
        [f] = [f for f in guards.story_fields(e) if "kept SAID-1" in f.message]
        return f.remedy
    edit(repo, "docs/stories/US-3-s.md", "words: [SAID-1, DEC-1]", "words: [DEC-1]")
    assert remedy().startswith("undo the edit")
    e.retire("US-3", "SAID-2: never mind", by="owner", **W)
    assert remedy().startswith("add SAID-1 to `words` of a standing story") and "undo the edit" not in remedy()
    (repo / "docs/stories/US-3-s.md").unlink()  # its `retire` line does not list SAID-1, so deleting it clears nothing
    assert remedy().startswith("restore the file from git")
    hand_story(repo, "US-4")
    assert not [f for f in guards.story_fields(e) if "SAID-1" in f.message]


@pytest.mark.criterion("AC-287")
def test_an_id_added_by_hand_to_a_retired_storys_words_is_red(repo):
    e = build(repo)
    said(e, "never mind that one")
    said(e, "words that hold")
    e.retire("US-1", "SAID-2: never mind", by="owner", **W)
    assert lint(e, "G-I2") == []
    edit(repo, "docs/stories/US-1-s.md", "words: [SAID-1, SAID-2]", "words: [SAID-1, SAID-2, SAID-3, DEC-1]")
    assert not e._owner_words("SAID-3")
    red = lint(e, "G-I2")
    assert len(red) == 1 and "added SAID-3 to its `words`" in red[0], red


@pytest.mark.criterion("AC-287")
def test_no_retirement_turns_a_story_red_and_an_older_retire_line_is_not_read(repo):
    """The owner withdraws an agent's successor; one message withdraws three stories; an op line with no `words` or
    `kept`, which an older engine wrote, blames no edit."""
    e = build(repo)
    for n in (2, 3):
        said(e, f"message {n}")
    for sid, words in (("US-3", "[SAID-1]"), ("US-4", "[SAID-1, SAID-3]"), ("US-5", "[SAID-3]")):
        hand_story(repo, sid, words=words)
    e.retire("US-1", "restated", by="agent", superseded_by="US-3", **W)
    for sid in ("US-3", "US-4", "US-5"):
        e.retire(sid, "SAID-2: never mind", by="owner", **W)
        assert lint(e, "G-I2") == [], sid
    assert not e._owner_words("SAID-1") and not e._owner_words("SAID-3")
    log = repo / e.store.config.oplog
    ops_ = [json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()]
    lines = {o["id"]: (o["words"], o["kept"]) for o in ops_ if "kept" in o}
    assert lines == {"US-1": (["SAID-1"], {"SAID-1": ["US-3", "US-4"]}), "US-3": (["SAID-1", "SAID-2"], {"SAID-1": ["US-4"]}),
                     "US-4": (["SAID-1", "SAID-3", "SAID-2"], {"SAID-3": ["US-5"]}), "US-5": (["SAID-3", "SAID-2"], {})}
    log.write_text("".join(json.dumps({k: v for k, v in o.items() if k not in ("words", "kept")}) + "\n" for o in ops_), encoding="utf-8")
    edit(repo, "docs/stories/US-1-s.md", "words: [SAID-1]", "words: [SAID-1, SAID-3]")
    assert lint(build(repo), "G-I2") == []


@pytest.mark.criterion("AC-287")
def test_an_edit_that_stopped_nothing_is_not_blamed_for_a_later_retirement(repo):
    """The successor drops a word another standing story cites: nothing stops. The owner then withdraws that story,
    and it is their retirement, not the edit, that stops the word."""
    e = build(repo)
    said(e, "never mind that one")
    for sid in ("US-3", "US-4"):
        hand_story(repo, sid, words="[SAID-1, DEC-1]")
    e.retire("US-1", "restated", by="agent", superseded_by="US-3", **W)
    edit(repo, "docs/stories/US-3-s.md", "words: [SAID-1, DEC-1]", "words: [DEC-1]")
    assert e._owner_words("SAID-1") and lint(e, "G-I2") == []
    e.retire("US-4", "SAID-2: never mind", by="owner", **W)
    assert not e._owner_words("SAID-1") and lint(e, "G-I2") == []


@pytest.mark.criterion("AC-287")
def test_a_mixed_message_retired_first_counts_again_through_a_standing_story(repo):
    e = build(repo)
    said(e, "not that; do this instead")
    hand_story(repo, "US-3", words="[DEC-1]")
    e.retire("US-1", "SAID-2: not that", by="owner", **W)
    with pytest.raises(Refusal, match="add SAID-2 by hand to `words` of a standing story"):
        e.record_new("story", "Do this", "s", {**NEW, "words": "[SAID-2]"}, **W)
    with pytest.raises(Refusal) as err:
        e.decision_accept(["DEC-2"], covered_by="SAID-2", **W)
    assert "add its id by hand to `words` of a standing story" in err.value.remedy
    edit(repo, "docs/stories/US-3-s.md", "words: [DEC-1]", "words: [DEC-1, SAID-2]")
    counts_everywhere(e, repo, "SAID-2", True)
    assert e.record_new("story", "Do this", "s", {**NEW, "words": "[SAID-2]"}, **W).id == "US-4"


@pytest.mark.criterion("AC-286")
def test_an_agent_retires_a_story_only_for_a_successor_citing_the_same_words(repo):
    e = build(repo)
    hand_story(repo, "US-3", words="[DEC-1]")
    with pytest.raises(Refusal, match="does not cite SAID-1"):
        e.retire("US-1", "restated", by="agent", superseded_by="US-3", **W)
    edit(repo, "docs/stories/US-3-s.md", "words: [DEC-1]", "words: [DEC-1, SAID-1]")
    e.retire("US-1", "restated", by="agent", superseded_by="US-3", **W)
    assert "supersedes: [US-1]" in (repo / "docs/stories/US-3-s.md").read_text(encoding="utf-8")
    assert [r for r in lint(e, "G-I2") if "US-1" in r or "US-3" in r] == []


@pytest.mark.criterion("AC-286")
def test_confirm_is_refused_in_the_new_form(repo):
    e = build(repo)
    hand_story(repo, "US-3", status="unconfirmed", words="[]")
    before = snapshot(repo)
    with pytest.raises(Refusal, match="not used where the owner's words are kept apart"):
        e.confirm("US-3", "yes", by="owner", **W)
    assert snapshot(repo) == before


# -- the site ------------------------------------------------------------------------------


@pytest.mark.criterion("AC-286")
def test_the_site_pages_the_words_and_marks_invented_stories(repo):
    from context_engine.site import Site
    s = Site(build(repo))
    pages = s.pages()
    assert any(k.startswith("words/SAID-1") for k in pages)
    page = pages["stories.html"]
    assert "an agent wrote each statement" in page and "<strong>invented</strong>" in page and "words/SAID-1.html" in page
    assert 'href="../words/SAID-1.html"' in pages[s.links["US-1"]]


@pytest.mark.criterion("AC-286")
def test_update_log_is_refused_on_an_append_only_record_and_nothing_is_written(repo):
    e = build(repo)
    before = snapshot(repo)
    with pytest.raises(Refusal, match="an append-only record takes amendments, not a log"):
        e.store.update(["SAID-1"], lambda recs: {}, session=W["session"], actor=W["actor"], op="retire", log={"SAID-1": "x"})
    assert snapshot(repo) == before
