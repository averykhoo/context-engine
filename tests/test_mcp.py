"""The MCP server (CE-3): one implementation per operation (AC-18), one-line writes and capped
reads (AC-19), the remembered caller, refusals with their remedy, and the stdio entry point."""

import asyncio
import functools
import json
import sys
import time

import pytest
from mcp import Client, StdioServerParameters

from context_engine import cli, ops
from context_engine.cli import main
from context_engine.mcp import cap, server
from context_engine.working import Engine

import test_usage as T
from conftest import ASK_BODY, _toml
from test_working import CONFIG, LEDGER, NOTE

ACTOR = "claude-code/test"

# One call per operation: (the CLI's argv after the global flags, the MCP tool's arguments).
# Both must reach the operation's function with the same parameters.
CALLS = {
    "init": (["--prefix", "task=PRJ", "--prefix", "decision=DEC", "--dry-run", "--merge-settings", "--keep-transcripts", "year"], {"prefix": {"task": "PRJ", "decision": "DEC"}, "dry_run": True, "merge_settings": True, "keep_transcripts": "year"}),
    "session_start": (["--follows", "2026-10-07b"], {"follows": "2026-10-07b"}),
    "session_close": (["--rows", "r", "--summary", "s1", "--summary", "s2", "--guards", "g", "--read", "x", "--asked", "ASK-1", "--pushed", "abc1234: p", "--ci", "abc1234: green, r", "--owed", "o", "--banner", "b", "--seen", "h", "--no-housekeeping", "--settled", "1a2b3c4d,5e6f7a8b"], {"settled": ["1a2b3c4d", "5e6f7a8b"], "rows": "r", "summary": ["s1", "s2"], "guards": "g", "read": "x", "asked": "ASK-1", "pushed": "abc1234: p", "ci": "abc1234: green, r", "owed": ["o"], "banner": "b", "seen": "h", "housekeeping": False}),
    "session_pause": (["--rows", "r", "--deferred", "d"], {"rows": "r", "deferred": "d"}),
    "session_abandon": (["2026-10-01a", "--force"], {"key": "2026-10-01a", "force": True}),
    "session_tasks": (["CE-1", "CE-2,CE-3"], {"ids": ["CE-1", "CE-2", "CE-3"]}),
    "session_touch": ([], {}),
    "orient": ([], {}),
    "routes": ([], {}),
    "coverage": ([], {}),
    "lint": (["--working"], {"working": True}),
    "plan_check": (["plans/plan.md"], {"path": "plans/plan.md"}),
    "msg_list": (["1a2b3c4d", "--unscreened"], {"id": "1a2b3c4d", "unscreened": True}),
    "msg_screen": (["1a2b3c4d,5e6f7a8b", "--omit", "name: A B", "--omit", "key: k,1", "--quote", "x"], {"ids": ["1a2b3c4d", "5e6f7a8b"], "omit": ["name: A B", "key: k,1"], "quote": ["x"]}),
    "task_new": (["T", "--kind", "question", "--pri", "NEXT", "--brief", "b", "--deps", "CE-1, CE-2", "--body", "x", "--id", "ASK-9", "--not-dup", "CE-3", "--label", "bug", "--label", "epic"], {"title": "T", "kind": "question", "pri": "NEXT", "brief": "b", "deps": ["CE-1", "CE-2"], "body": "x", "id": "ASK-9", "not_dup": ["CE-3"], "label": ["bug", "epic"]}),
    "task_set": (["CE-1", "--set", "brief=b", "--set", "labels=[x]", "--unset", "y", "--mechanical"], {"id": "CE-1", "fields": {"brief": "b", "labels": "[x]"}, "unset": ["y"], "mechanical": True}),
    "task_promote": (["CE-1", "NOW"], {"id": "CE-1", "pri": "NOW"}),
    "task_dep": (["CE-1", "--add", "CE-2 CE-3", "--remove", "CE-4"], {"id": "CE-1", "add": ["CE-2", "CE-3"], "remove": ["CE-4"]}),
    "task_comment": (["CE-1", "words", "--mechanical"], {"id": "CE-1", "text": "words", "mechanical": True}),
    "task_touch": (["CE-1"], {"id": "CE-1"}),
    "task_close": (["CE-1", "-m", "done", "--body", "Sabotage: x -> y red"], {"id": "CE-1", "msg": "done", "body": "Sabotage: x -> y red"}),
    "task_reopen": (["CE-1", "-m", "again"], {"id": "CE-1", "msg": "again"}),
    "task_section": (["CE-1", "Traps", "t"], {"id": "CE-1", "name": "Traps", "text": "t"}),
    "task_import": (["board.jsonl", "--kind", "question"], {"path": "board.jsonl", "kind": "question"}),
    "task_find": (["words", "--head", "3"], {"text": "words", "head": 3}),
    "task_list": (["--state", "all", "--pri", "NOW", "--label", "l"], {"state": "all", "pri": "NOW", "label": "l"}),
    "task_show": (["CE-1", "--section", "Log", "--head", "0"], {"id": "CE-1", "section": "Log", "head": 0}),
    "ask_new": (["Q", "--pri", "LATER", "--brief", "b", "--blocks", "CE-1", "--body", "x", "--id", "ASK-8", "--answered", "w", "--decision-title", "D", "--ruling", "r", "--ruled-by", "claude-code/fable"], {"title": "Q", "pri": "LATER", "brief": "b", "blocks": ["CE-1"], "body": "x", "id": "ASK-8", "answered": "w", "decision_title": "D", "ruling": "r", "ruled_by": "claude-code/fable"}),
    "ask_raised": (["ASK-1", "ASK-2,ASK-3"], {"ids": ["ASK-1", "ASK-2", "ASK-3"]}),
    "ask_later": (["ASK-1"], {"id": "ASK-1"}),
    "ask_comment": (["ASK-1", "w"], {"id": "ASK-1", "words": "w"}),
    "ask_answer": (["ASK-1", "the words", "--title", "T", "--ruling", "r", "--ruled-by", "claude-code/fable"], {"id": "ASK-1", "words": "the words", "title": "T", "ruling": "r", "ruled_by": "claude-code/fable"}),
    "ask_decide": (["ASK-1", "the why", "--title", "T", "--from", "US-1, DEC-2", "--opinion", "o", "--opinion-by", "claude-code/fable"], {"id": "ASK-1", "why": "the why", "title": "T", "sources": ["US-1", "DEC-2"], "opinion": "o", "opinion_by": "claude-code/fable"}),
    "baton_list": ([], {}),
    "baton_add": (["step", "--why", "w"], {"step": "step", "why": "w"}),
    "baton_done": (["BTN-1", "e"], {"id": "BTN-1", "evidence": "e"}),
    "hk_expire_batons": ([], {}),
    "hk_close": (["CE-1", "--commit", "abc1234", "--ledger", "2026-10-07b", "--scan"], {"id": "CE-1", "commit": "abc1234", "ledger": "2026-10-07b", "scan": True}),
    "hk_stamp_asked": ([], {}),
    "hk_reconcile": (["abc1234", "def5678", "--text", "t"], {"commits": ["abc1234", "def5678"], "text": "t"}),
    "pause_open": (["--in-flight", "i", "--resume", "r", "--evidence", "e", "--deferred", "d"], {"in_flight": "i", "resume": "r", "evidence": "e", "deferred": ["d"]}),
    "pause_resume": (["PAU-1"], {"id": "PAU-1"}),
    "record_new": (["decision", "T", "--body", "words", "--set", "actor=owner", "--id", "DEC-7"], {"kind": "decision", "title": "T", "body": "words", "fields": {"actor": "owner"}, "id": "DEC-7"}),
    "id_reserve": (["decision", "--count", "3"], {"kind": "decision", "count": 3}),
    "record_stamp": (["DEC-1", "DEC-2"], {"ids": ["DEC-1", "DEC-2"]}),
    "record_amend": (["DEC-1", "more"], {"id": "DEC-1", "text": "more"}),
    "record_correct": (["DEC-1", "--after", "a", "--text", "b"], {"id": "DEC-1", "after": "a", "text": "b"}),
    "record_waive": (["D-1", "G-D3", "(S-3)", "--reason", "a formula"], {"id": "D-1", "guard": "G-D3", "text": "(S-3)", "reason": "a formula"}),
    "record_retire": (["US-1", "--by", "agent", "--superseded-by", "US-2", "--why", "w"], {"id": "US-1", "by": "agent", "superseded_by": "US-2", "why": "w"}),
    "record_confirm": (["US-1", "--by", "human:avery", "--status", "unspecified", "the words"], {"id": "US-1", "by": "human:avery", "status": "unspecified", "words": "the words"}),
    "record_migrate": (["superseded_by", "--apply"], {"key": "superseded_by", "apply": True}),
    "decision_supersede": (["DEC-1", "DEC-2"], {"old": "DEC-1", "new": "DEC-2"}),
    "decision_set": (["DEC-1", "--set", "tags=a", "--unset", "reopen_if"], {"id": "DEC-1", "fields": {"tags": "a"}, "unset": ["reopen_if"]}),
    "decision_accept": (["DEC-1..3,", "DEC-5", "--owners", "--covered-by", "DEC-9"], {"ids": ["DEC-1..3", "DEC-5"], "owners": True, "covered_by": "DEC-9"}),
    "decision_unaccept": (["DEC-1..3,", "DEC-5"], {"ids": ["DEC-1..3", "DEC-5"]}),
    "decision_link": (["DEC-1", "CE-1", "--rel", "tasks"], {"id": "DEC-1", "target": "CE-1", "rel": "tasks"}),
    "decision_unlink": (["DEC-1", "CE-1"], {"id": "DEC-1", "target": "CE-1"}),
    "decision_relink": (["DEC-1", "a.py::f", "b.py::f"], {"id": "DEC-1", "old": "a.py::f", "new": "b.py::f"}),
    "decision_find": (["--text", "t", "--tag", "g", "--status", "BUILT", "--links-to", "CE-1"], {"text": "t", "tag": "g", "status": "BUILT", "links_to": "CE-1"}),
    "decision_show": (["DEC-1", "--section", "Amendments"], {"id": "DEC-1", "section": "Amendments"}),
    "commit": (["a.py", "src/b.py", "-m", "CE-1: title", "-m", "the body", "--co-author", "A B <a@b.c>"],
               {"paths": ["a.py", "src/b.py"], "message": "CE-1: title\n\nthe body", "co_author": "A B <a@b.c>"}),
    "why": (["CE-1"], {"target": "CE-1"}),
    "decision_index": ([], {}),
    "site_build": (["out"], {"outdir": "out"}),
    "hk_run": (["close", "--check", "--anyway"], {"phase": "close", "check": True, "anyway": True}),
    "hk_comment": (["CE-1", "--commit", "abc1234", "--text", "t", "--since", "HEAD~1"], {"id": "CE-1", "commit": "abc1234", "text": "t", "since": "HEAD~1"}),
    "decision_import": (["log.md", "--dry-run"], {"path": "log.md", "dry_run": True}),
    "doc_freeze": (["docs/plan.md", "--note", "CE-1 closed"], {"path": "docs/plan.md", "note": "CE-1 closed"}),
    "doc_archive": (["docs/old.md", "--to", "docs/archive", "--why", "over its cap", "--lines", "5-9"], {"path": "docs/old.md", "to": "docs/archive", "why": "over its cap", "lines": "5-9"}),
    "criterion_new": (["the words", "--from", "US-1, DEC-2", "--status", "planned", "--under", "Core", "--id", "AC-9"], {"text": "the words", "source": "US-1, DEC-2", "status": "planned", "under": "Core", "id": "AC-9"}),
    "criterion_set": (["AC-9", "--status", "retired", "--text", "w", "--from", "DEC-2", "--claimed-by", "tests/test_a.py"], {"id": "AC-9", "status": "retired", "text": "w", "source": "DEC-2", "claimed_by": "tests/test_a.py"}),
    "register_show": (["--engine"], {"engine": True}),
    "register_retire": (["RISK-9", "--why", "w", "--into", "RISK-8"], {"id": "RISK-9", "why": "w", "into": "RISK-8"}),
    "banner_show": ([], {}),
    "banner_set": (["--seen", "abc", "--text", "new"], {"seen": "abc", "text": "new"}),
    "gate_run": (["--readers"], {"readers": True}),
    "gate_status": (["--require", "code", "--rev", "abc"], {"require": "code", "rev": "abc"}),
    "gate_wait": (["20260101T000000-ab12", "--timeout", "5"], {"id": "20260101T000000-ab12", "timeout": 5.0}),
    "upgrade": (["--dry-run", "--from", "abc"], {"dry_run": True, "pin": "abc"}),
}
TOOLS = {n for n, o in ops.OPS.items() if o.mcp}  # every operation but the CLI-only ones (gate runs, FRAMEWORK §8.0.2)
CLI_VERB = {name: verb for verb, name in cli.CLI_OPS.items()}


def _cli_subcommands() -> set[tuple[str, str | None]]:
    """Every (group, verb) the CLI's parser accepts, read from the parser itself."""
    out = set()
    groups = next(a for a in cli.build()._actions if a.dest == "group")
    for g, p in groups.choices.items():
        verbs = [a for a in p._actions if a.dest == "op"]
        out |= {(g, v) for v in verbs[0].choices} if verbs else {(g, None)}
    return out


def call(srv, name, args=None):
    async def go():
        async with Client(srv) as c:
            return await c.call_tool(name, args or {})

    return asyncio.run(go())


def text(result) -> str:
    return result.content[0].text


@pytest.fixture
def root(tmp_path):
    (tmp_path / "context.toml").write_text(_toml(CONFIG), encoding="utf-8")
    (tmp_path / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    return tmp_path


# -- one implementation per operation (AC-18) ----------------------------------------------


@pytest.mark.criterion("AC-18")
def test_every_cli_subcommand_is_one_operation_and_every_operation_one_tool(root):
    assert _cli_subcommands() == set(cli.CLI_OPS)
    assert sorted(cli.CLI_OPS.values()) == sorted(ops.OPS) == sorted(CALLS)

    async def names():
        async with Client(server(root)) as c:
            return {t.name for t in (await c.list_tools()).tools}

    assert asyncio.run(names()) == TOOLS
    assert set(ops.OPS) - TOOLS == {"gate_run", "gate_wait", "upgrade"}, "only a gate run, its wait and an upgrade's dry run are kept out of the MCP (FRAMEWORK §8.0.2)"


def _same(params: dict) -> dict:
    """An absent optional and an empty one mean the same: drop None, '', [] and {}."""
    return {k: v for k, v in params.items() if v not in (None, "", [], {}, False)}


# A second call for an operation whose options exclude each other, which one call cannot carry both of
MORE_CALLS = [("session_start", ["--continues", "2026-10-07b"], {"continues": "2026-10-07b"}),
              ("commit", ["-m", "CE-1: t", "--model", "claude-opus-5-5"], {"message": "CE-1: t", "model": "claude-opus-5-5"}),
              ("gate_run", ["--part", "a", "--part", "b"], {"parts": ["a", "b"]}),
              ("gate_run", ["--stale"], {"stale": True}),
              ("gate_run", ["--tests", "a", "b"], {"tests": ["a", "b"]}),
              ("gate_run", ["--push", "--fresh", "--detach"], {"push": True, "fresh": True, "detach": True}),
              ("record_new", ["decision", "T", "--msg", "1a2b3c4d#2", "--set", "actor=owner"], {"kind": "decision", "title": "T", "msg": "1a2b3c4d#2", "fields": {"actor": "owner"}}),
              ("record_amend", ["DEC-1", "--msg", "1a2b3c4d", "--speaker", "owner"], {"id": "DEC-1", "msg": "1a2b3c4d", "speaker": "owner"}),
              ("ask_answer", ["ASK-1", "--msg", "1a2b3c4d", "--title", "A"], {"id": "ASK-1", "msg": "1a2b3c4d", "title": "A"}),
              ("task_new", ["T", "--msg", "1a2b3c4d"], {"title": "T", "pri": "LATER", "kind": "task", "msg": "1a2b3c4d"}),
              ("decision_accept", ["DEC-1", "--gap"], {"ids": ["DEC-1"], "gap": True}),
              ("ask_answer", ["ASK-1,ASK-2", "yes", "--title", "A", "--title", "B", "--accepts-recommendation"], {"id": "ASK-1,ASK-2", "words": "yes", "title": ["A", "B"], "accepts_recommendation": True})]


@pytest.mark.criterion("AC-18")
@pytest.mark.parametrize("name, argv, args", [(n, *CALLS[n]) for n in sorted(CALLS)] + MORE_CALLS, ids=[*sorted(CALLS), *(f"{n}-{a[0]}" for n, a, _ in MORE_CALLS)])
def test_the_cli_and_the_tool_call_the_same_function_with_the_same_parameters(name, argv, args, root, monkeypatch):
    seen = []
    o = ops.OPS[name]

    @functools.wraps(o.fn)
    def spy(e, c, **kw):
        seen.append(_same(kw))
        return 0, "ok"

    monkeypatch.setitem(ops.OPS, name, ops.Op(name, spy, o.write, o.rest, o.engine, o.mcp))
    g, verb = CLI_VERB[name]
    assert main(["--root", str(root), "--actor", ACTOR, "--session", "2026-10-08a", g, *([verb] if verb else []), *argv]) == 0
    if not o.mcp:  # CLI only: the server has no tool to call
        assert seen == [_same(args)], seen
        return
    result = call(server(root), name, args)
    assert not result.is_error, text(result)
    assert len(seen) == 2 and seen[0] == seen[1], seen
    assert seen[0] == _same(args)  # nothing dropped or invented on the way


# -- one-line writes, capped reads (AC-19) -------------------------------------------------


@pytest.mark.criterion("AC-19")
def test_every_write_in_a_session_returns_one_line(root):
    srv = server(root)
    writes = []

    def w(tool, **args):
        r = call(srv, tool, args)
        assert not r.is_error, text(r)
        writes.append(tool)
        assert "\n" not in text(r), (tool, text(r))
        return text(r)

    key = w("session_start", actor="claude-code/claude-opus-5-5").split()[1]
    w("task_new", title="First", pri="NOW", brief="b")
    w("task_new", title="Second", body="Summary.\n\n## Traps\n\n- none yet\n\n## Log\n")
    w("session_tasks", ids=["CE-1", "CE-2"])
    w("session_touch")
    w("task_set", id="CE-2", fields={"brief": "c"})
    w("task_dep", id="CE-2", add=["CE-1"])
    w("task_comment", id="CE-2", text="a note")
    w("task_touch", id="CE-2")
    w("task_section", id="CE-2", name="Traps", text="- one")
    w("task_close", id="CE-2", msg="done")
    w("task_reopen", id="CE-2", msg="not yet")
    w("task_promote", id="CE-2", pri="NEXT")
    row = {"id": "CE-50", "fields": {"title": "Legacy", "pri": "LATER", "state": "open", "created": "2026-08-05", "moved": "2026-08-05a"}}
    (root / "board.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    w("task_import", path="board.jsonl")  # CE-178
    w("ask_new", title="Which way?", body=ASK_BODY)
    w("id_reserve", kind="task", count=2)
    w("ask_raised", ids=["ASK-1"])
    w("hk_stamp_asked")
    w("ask_later", id="ASK-1")
    w("ask_comment", id="ASK-1", words="not yet: A, maybe")
    w("ask_answer", id="ASK-1", words="this way", title="This way")
    w("record_new", kind="decision", title="Kept", body="Owner words.", fields={"actor": "owner", "decision_status": "BUILT"})
    w("record_amend", id="DEC-2", text="widened", speaker="owner")  # DEC-2 is the owner's own: an agent amends it only with the owner's words (CE-286), which the close digest quotes
    w("record_correct", id="DEC-2", after="Owner", text="sic")
    w("decision_link", id="DEC-2", target="CE-1")
    w("decision_unlink", id="DEC-2", target="CE-1")
    w("decision_link", id="DEC-2", target="CE-1")
    for f in ("a.py", "b.py"):
        (root / f).write_text("def f():\n    pass\n", encoding="utf-8")
    w("decision_link", id="DEC-2", target="a.py::f")
    w("decision_relink", id="DEC-2", old="a.py::f", new="b.py::f")
    w("decision_set", id="DEC-2", fields={"tags": "a, b"}, unset=["reopen_if"])
    w("ask_new", title="Which colour?", body=ASK_BODY)
    w("ask_decide", id="ASK-2", why="It follows from DEC-2.", title="Follow it", sources=["DEC-2"], opinion="Agreed.", opinion_by="claude-code/fable")  # CE-218
    w("baton_add", step="a step", why="no time")
    w("baton_done", id="BTN-1", evidence="did it")
    w("hk_expire_batons")
    sha = text(call(srv, "banner_show")).split()[3]
    w("banner_set", text="- Where things stand.", seen=sha)
    w("session_close", rows="CE-1, CE-2", summary=["built it", "ASK-2 decided by the agent as DEC-3 (overturn: ask answer ASK-2)", 'DEC-2 owner words: "widened"'], guards="gate 3 passed", read="board")
    assert key in (root / "ledger.md").read_text(encoding="utf-8")
    untested = {o.name for o in ops.OPS.values() if o.write} - set(writes)
    # one-line by the same code paths; covered in test_working (session_abandon, which needs a stale stub; hk_close, hk_comment and hk_run, which need git: test_housekeeping; hk_reconcile, which needs a foreign commit: test_foreign; init: test_kit; the decision ops: test_decisions; record_retire: test_retire; record_migrate: test_migrate; record_waive, which needs a red G-D3 text: test_waive; record_confirm: test_confirm; commit, which needs git: test_commit; the doc ops: test_docs; the criterion ops, which need a criteria file: test_criteria_write; msg_screen, which needs a transcript: test_msg; register_retire, which needs a register: test_review)
    assert untested == {"session_pause", "session_abandon", "pause_open", "pause_resume", "record_stamp", "init", "decision_supersede", "decision_accept", "decision_unaccept", "hk_close", "hk_comment", "hk_run", "hk_reconcile", "decision_import", "record_retire", "record_migrate", "record_waive", "record_confirm", "commit", "doc_freeze", "doc_archive", "criterion_new", "criterion_set", "register_retire", "msg_screen"}


@pytest.mark.criterion("AC-186")
def test_session_close_with_an_empty_now_and_an_open_item_warns_on_its_one_line(root):
    """CE-191: the warning is the end of the one line a write returns (AC-19), not an error."""
    srv = server(root)
    call(srv, "session_start", {"actor": ACTOR})
    call(srv, "task_new", {"title": "Later", "brief": "b"})
    r = call(srv, "session_close", {"rows": "CE-1", "summary": ["built it"], "guards": "gate 3 passed", "read": "board"})
    assert not r.is_error, text(r)
    assert "\n" not in text(r) and "; WARNING: G-W5 is red until NOW is refilled: " in text(r), text(r)


@pytest.mark.criterion("AC-192")
def test_session_close_passes_its_pushed_receipt_to_the_engine(root):
    """CE-176: the tool carries `pushed` through to the engine's check; with no git here, its hash is no commit."""
    srv = server(root)
    call(srv, "session_start", {"actor": ACTOR})
    r = call(srv, "session_close", {"rows": "none", "summary": ["x"], "guards": "gate 3 passed", "read": "board", "pushed": "abcdef1: p"})
    assert r.is_error and "names `abcdef1`, which is no commit here" in text(r), text(r)


@pytest.mark.criterion("AC-222")
def test_session_close_passes_its_ci_receipt_to_the_engine(root):
    """CE-267: the tool carries `ci` through to the engine's check; with no git here, its hash is no commit."""
    srv = server(root)
    call(srv, "session_start", {"actor": ACTOR})
    r = call(srv, "session_close", {"rows": "none", "summary": ["x"], "guards": "gate 3 passed", "read": "board", "ci": "abcdef1: green, r"})
    assert r.is_error and "the `ci` receipt names `abcdef1`, which is no commit here" in text(r), text(r)


@pytest.mark.criterion("AC-19")
def test_a_read_over_the_cap_is_cut_at_a_line_and_says_where_the_rest_is(root):
    cfg = {**CONFIG, "working": {**CONFIG["working"], "read_max_bytes": 400, "dup_threshold": 0}}  # the titles below differ only by a number (CE-326)
    (root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    srv = server(root)
    call(srv, "session_start", {"actor": ACTOR})
    for i in range(30):
        call(srv, "task_new", {"title": f"Item number {i} with a reasonably long title"})
    full = "\n".join(Engine(root).list())
    out = text(call(srv, "task_list"))
    assert len(full.encode()) > 400 >= len(out.encode())
    assert out.endswith("the rest: narrow it with `pri`, `state` or `label`]")
    shown = out.rsplit("\n", 1)[0]
    assert full.startswith(shown + "\n")  # whole lines, in order
    assert f"of {len(full.splitlines())} lines" in out
    assert text(call(srv, "task_list", {"pri": "NOW"})) == "no matching items"  # a narrow read is not cut


@pytest.mark.parametrize("limit", [60, 100, 333, 1000])
def test_cap_never_exceeds_its_limit(limit):
    body = "\n".join(f"line {i} " + "Ã©" * (i % 7) for i in range(200))
    out = cap(body, limit, "elsewhere")
    assert len(out.encode()) <= limit
    assert cap("short", limit, "x") == "short"


# -- the caller ------------------------------------------------------------------------------


def test_session_start_is_remembered_and_a_subagent_can_name_its_own_actor(root, monkeypatch):
    monkeypatch.delenv("CE_SESSION", raising=False)
    monkeypatch.delenv("CE_ACTOR", raising=False)
    srv = server(root)
    r = call(srv, "task_new", {"title": "Too early"})
    assert r.is_error and "Remedy:" in text(r)  # no session yet: refused, with its remedy
    key = text(call(srv, "session_start", {"actor": ACTOR})).split()[1]
    assert not call(srv, "task_new", {"title": "Parent's"}).is_error
    assert not call(srv, "task_new", {"title": "Subagent's", "actor": "claude-code/sub"}).is_error
    assert not call(srv, "task_new", {"title": "Parent's again"}).is_error
    log = [json.loads(line) for line in (root / "ops.jsonl").read_text(encoding="utf-8").splitlines()]
    news = [(x["id"], x["session"], x["actor"]) for x in log if x["op"] == "new"]
    assert news == [("CE-1", key, ACTOR), ("CE-2", key, "claude-code/sub"), ("CE-3", key, ACTOR)]


# -- the entry point ---------------------------------------------------------------------------


def _stdio(root) -> StdioServerParameters:
    """The server over stdio, running the code under test: without PYTHONPATH the child would
    import whatever install the interpreter finds (in a worktree, the main checkout's)."""
    import os

    import context_engine
    from mcp.client.stdio import get_default_environment

    env = {**get_default_environment(), "PYTHONPATH": os.path.dirname(os.path.dirname(context_engine.__file__))}
    return StdioServerParameters(command=sys.executable, args=["-m", "context_engine.mcp", "--root", str(root)], env=env)


def test_python_dash_m_context_engine_mcp_serves_over_stdio(root):
    params = _stdio(root)

    async def go():
        async with Client(params) as c:
            tools = {t.name for t in (await c.list_tools()).tools}
            return tools, text(await c.call_tool("orient", {}))

    tools, out = asyncio.run(go())
    assert tools == TOOLS
    assert out.startswith("# orient") and "## Banner (2026-10-07b)" in out  # the --root repo, not the cwd


def test_the_server_instructions_reach_the_client_and_ask_for_ultracode_without_granting_it(root):
    """DEC-30: the instructions tell an agent to ask the owner for ultracode; they never grant it."""
    params = _stdio(root)

    async def go():
        async with Client(params) as c:
            return c.instructions

    said = asyncio.run(go())
    assert said.startswith("Records and working state for this repo. Start every session with session_start")
    assert 'ask the owner to opt in by typing "ultracode"' in said
    assert "do not already approve one" in said
    assert not any(w in said.lower() for w in ("standing approval", "is approved", "you may use"))


# -- the MCP mark (CE-177, DEC-155) ----------------------------------------------------------


@pytest.mark.criterion("AC-195")
def test_a_tool_call_marks_the_clone_before_the_op_runs(root, tmp_path_factory):
    """E7, E8: the first tool call to reach an Engine writes the mark before its op runs, so orient
    over MCP never names the registration and a refused call marks the clone too; init, which
    targets a bare path, writes none."""
    from mcp.server.mcpserver.exceptions import ToolError

    from context_engine.mcp import make_tool

    mark = root / ".context" / "mcp-seen"
    assert not mark.exists()
    out = make_tool(ops.OPS["orient"], root, ops.Caller(None, ACTOR))()
    assert "MCP server not seen" not in out, out
    assert mark.is_file()

    fresh = tmp_path_factory.mktemp("fresh")
    for name in ("context.toml", "ledger.md", "HANDOFF.md"):
        (fresh / name).write_bytes((root / name).read_bytes())
    with pytest.raises(ToolError):
        make_tool(ops.OPS["task_show"], fresh, ops.Caller(None, ACTOR))(id="CE-999")
    assert (fresh / ".context" / "mcp-seen").is_file(), "a refused call still reached the engine"

    bare = tmp_path_factory.mktemp("bare")
    make_tool(ops.OPS["init"], bare, ops.Caller(None, ACTOR))(prefix={"task": "PRJ"}, dry_run=True)
    assert not (bare / ".context" / "mcp-seen").exists() and not (bare / "mcp-seen").exists()


@pytest.mark.criterion("AC-330")
def test_over_mcp_the_close_is_counted_from_the_calls_own_transcript(root, tmp_path, monkeypatch):
    """CE-392: the server's session id is stale after `/clear`, so the call's tool-use id finds the file."""
    folder = tmp_path / "claude" / "projects" / "p"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "stale")
    now = lambda offset=0: time.time() - T.START + offset  # noqa: E731
    T.write(folder / "stale.jsonl", T.say(now(-600)), T.reply(now(-600), "s1"))
    srv = server(root)

    def meta_call(name, args, use):
        T.write(folder / "fresh.jsonl", T.say(now(-600)), T.reply(now(), "f1", content=[T.tool(use)]))

        async def go():
            async with Client(srv) as c:
                return await c.call_tool(name, args, meta={"claudecode/toolUseId": use})

        return asyncio.run(go())

    started = meta_call("session_start", {"actor": ACTOR}, "toolu_start")
    assert not started.is_error, text(started)
    key = text(started).split()[1]
    closed = meta_call("session_close", {"rows": "r", "summary": ["did it"], "guards": "gate 3 passed", "read": "x"}, "toolu_close")
    assert not closed.is_error, text(closed)
    data = json.loads((root / "ops.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert data["close"]["stats"]["main"][T.OPUS]["calls"] == 1 and data["close"]["stats"]["transcripts"] == 1, data
    assert (root / ".context" / "sessions" / key).read_text(encoding="utf-8").split() == ["fresh"]
    closed = call(srv, "session_start", {"actor": ACTOR})
    assert not closed.is_error, "a client that sends no `_meta` still works"


def test_the_context_parameter_stays_out_of_the_tools_schema(root):
    async def schemas():
        async with Client(server(root)) as c:
            return {t.name: t.input_schema["properties"] for t in (await c.list_tools()).tools}

    got = asyncio.run(schemas())
    assert not [n for n in ("session_start", "session_close", "session_pause") if "ctx" in got[n] or "tool_use" in got[n]]
