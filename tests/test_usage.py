"""The counter behind a close's `close.stats` (CE-392): each reply once, inside the window only, agents
included, nothing private, and what cannot be read is null or `unmeasured`, never 0. Transcripts here are
invented; the engine's op line is tested in test_working.py."""

import datetime as dt
import json
import os

import pytest

from context_engine import usage as U

BASE = dt.datetime(2026, 1, 1, 10, 0, tzinfo=dt.timezone.utc)
START, END = BASE.timestamp(), BASE.timestamp() + 3600
OPUS, SONNET = "claude-opus-5-6", "claude-sonnet-5-6"


def at(seconds: float) -> str:
    return dt.datetime.fromtimestamp(START + seconds, dt.timezone.utc).isoformat().replace("+00:00", "Z")


def used(input=1, five=2, hour=3, read=4, output=5) -> dict:
    return {"input_tokens": input, "cache_creation_input_tokens": five + hour, "cache_read_input_tokens": read, "output_tokens": output,
            "cache_creation": {"ephemeral_5m_input_tokens": five, "ephemeral_1h_input_tokens": hour}}


def reply(seconds, mid, model=OPUS, usage=None, content=(), stop="tool_use", **extra) -> dict:
    return {"type": "assistant", "timestamp": at(seconds), "version": "2.1.358",
            "message": {"id": mid, "model": model, "usage": usage or used(), "content": list(content), "stop_reason": stop}, **extra}


def say(seconds, content="words", **extra) -> dict:
    return {"type": "user", "timestamp": at(seconds), "message": {"role": "user", "content": content}, **extra}


def result(seconds, rid, content="ok", error=False) -> dict:
    return say(seconds, [{"type": "tool_result", "tool_use_id": rid, "content": content, **({"is_error": True} if error else {})}])


def tool(rid, name="Bash") -> dict:
    return {"type": "tool_use", "id": rid, "name": name, "input": {}}


def write(path, *lines) -> "os.PathLike":
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(x + "\n" if isinstance(x, str) else json.dumps(x, separators=(",", ":")) + "\n" for x in lines), encoding="utf-8")
    return path


def agent(main, name, *lines, meta=None, under=""):
    path = main.with_suffix("") / "subagents" / under / f"agent-{name}.jsonl"
    write(path, *lines)
    if meta is not None:
        path.with_suffix(".meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return path


def journal(main, run, started, answered=()):
    lines = [{"type": "launched"}, *({"type": "started", "agentId": a} for a in started), *({"type": "result", "agentId": a, "result": {}} for a in answered)]
    return write(main.with_suffix("") / "subagents" / "workflows" / run / "journal.jsonl", *lines)


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    return tmp_path / "claude" / "projects"


@pytest.fixture
def root(tmp_path):
    return tmp_path / "repo"


def stats(root, *mains, start=START, end=END) -> dict:
    return U.measure(root, list(mains), start, end)[0]


def main(home, sid="aaaa", *lines, folder="proj"):
    return write(home / folder / f"{sid}.jsonl", say(-60), *lines)


@pytest.mark.criterion("AC-330")
def test_each_reply_counts_once_with_the_two_cache_write_prices_apart(home, root):
    lines = [reply(10, "m1", usage=used(1, 20, 300, 4000, 5))] * 3 + [reply(20, "m2", usage=used(1, 1, 1, 1, 1)), reply(30, "m3", SONNET)]
    path = main(home, "aaaa", *lines)
    agent(path, "a1", reply(40, "m4", usage=used(9, 9, 9, 9, 9)), reply(40, "m4", usage=used(9, 9, 9, 9, 9)), reply(41, "m1"))  # m1 copied into the agent
    got = stats(root, path)
    assert got["main"] == {OPUS: {"calls": 2, "input": 2, "cache_write_5m": 21, "cache_write_1h": 301, "cache_read": 4001, "output": 6},
                           SONNET: {"calls": 1, "input": 1, "cache_write_5m": 2, "cache_write_1h": 3, "cache_read": 4, "output": 5}}
    assert got["agents"] == {OPUS: {"calls": 1, "input": 9, "cache_write_5m": 9, "cache_write_1h": 9, "cache_read": 9, "output": 9}}
    assert U.measure(root, [path], START, END)[1] == "2.1.358"


@pytest.mark.criterion("AC-330")
def test_only_replies_inside_the_window_count_and_a_straddling_one_counts_once(home, root):
    path = main(home, "aaaa", reply(-30, "before"), reply(-5, "straddles"), reply(5, "straddles"), reply(10, "inside"), reply(3700, "after"))
    got = stats(root, path)
    assert got["main"][OPUS]["calls"] == 1, "the call before the start and the one after the close are outside"
    assert stats(root, path, start=START - 40, end=START - 1)["main"][OPUS]["calls"] == 2, "the straddling reply belongs to the window it began in"
    assert got["partial"] is False and got["transcripts"] == 1


@pytest.mark.criterion("AC-330")
def test_a_workflow_agent_is_found_and_its_model_is_its_lines_not_its_meta(home, root):
    path = main(home, "aaaa", reply(10, "m1"))
    agent(path, "w1", reply(20, "w1", SONNET), meta={"agentType": "context-engine:builder", "model": "opus", "spawnDepth": 1, "finished": True}, under="workflows/run1")
    journal(path, "run1", ["w1"], ["w1"])
    got = stats(root, path)
    assert got["partial"] is False
    assert got["fan_out"]["n"] == 1 and list(got["agents"]) == [SONNET]
    assert got["fan_out"]["by"] == [{"type": "context-engine:builder", "model": SONNET, "depth": 1, "n": 1}]
    assert got["fan_out"]["top"] == {"type": "context-engine:builder", "model": SONNET, "calls": 1, "input": 1, "cache_write_5m": 2, "cache_write_1h": 3, "cache_read": 4, "output": 5}


@pytest.mark.criterion("AC-331")
def test_a_count_the_line_does_not_carry_is_null_never_zero(home, root):
    short = {k: v for k, v in used().items() if k not in ("output_tokens", "cache_creation")}
    path = main(home, "aaaa", reply(10, "m1"), reply(20, "m2", usage=short))
    got = stats(root, path)["main"][OPUS]
    assert got["output"] is None and got["cache_write_5m"] is None and got["cache_write_1h"] is None, got
    assert got["input"] == 2 and got["calls"] == 2


@pytest.mark.criterion("AC-331")
def test_a_line_still_being_written_is_skipped_and_a_reshaped_one_is_unreadable_never_a_crash(home, root):
    path = main(home, "aaaa", reply(10, "m1"), '{"type":"assistant","timestamp":"2026-01-01T10:0')
    got = stats(root, path)
    assert got["main"][OPUS]["calls"] == 1 and got["partial"] is False
    torn = main(home, "bbbb", '{"type":"assistant","ti', reply(10, "m1"))
    assert stats(root, torn)["partial"] is True, "a broken line with more after it is not one being written"
    for sid, line in (("cccc", {"type": "assistant", "timestamp": at(10), "message": ["reshaped"]}),
                      ("dddd", {"type": "assistant", "timestamp": 12, "message": {}}),
                      ("eeee", {"type": "assistant", "timestamp": at(10), "message": {"id": "m", "model": OPUS}}),
                      ("ffff", {"kind": "assistant", "note": '"type":"user"'})):
        assert stats(root, main(home, sid, line)) == {"unmeasured": "unreadable"}, sid


@pytest.mark.criterion("AC-332")
def test_no_private_name_reaches_the_counts_and_a_synthetic_reply_is_no_call(home, root):
    path = main(home, "aaaa", reply(10, "m1"), reply(11, "m2", "claude-acme-payroll-opus"), reply(12, "m3", "<synthetic>"), reply(13, "m4", "opus"),
                reply(14, "m5", "claude-opus-123456789012"), reply(15, "m6", "claude-haiku-5-5-20251001"), say(16, "the secret project"))
    agent(path, "a1", reply(20, "a1"), meta={"agentType": "acme-payroll-auditor", "isBuiltIn": False, "description": "secret", "finished": True})
    agent(path, "a2", reply(21, "a2"), meta={"agentType": "Explore", "isBuiltIn": True, "finished": True})
    got = stats(root, path)
    assert set(got["main"]) == {OPUS, "claude-haiku-5-5-20251001", "other"} and got["main"]["other"]["calls"] == 3, got["main"]
    assert sorted(row["type"] for row in got["fan_out"]["by"]) == ["Explore", "other"]
    flat = json.dumps(got)
    for private in ("acme", "payroll", "secret", "synthetic", "aaaa", str(home)):
        assert private not in flat, private


@pytest.mark.criterion("AC-330")
def test_a_refusal_is_counted_apart_from_a_tool_error(home, root):
    refused = [{"type": "text", "text": "refused: the board is full. Remedy: demote one"}]
    path = main(home, "aaaa", reply(10, "m1", content=[tool("t1"), tool("t2"), tool("t3")]), result(11, "t1", "boom", True), result(12, "t2", refused, True),
                result(13, "t3", "refused: nothing. Remedy: none"))
    agent(path, "a1", reply(20, "a1", content=[tool("t4")]), result(21, "t4", "exit 1", True))
    assert stats(root, path)["errors"] == {"tool": 2, "refused": 1}


@pytest.mark.criterion("AC-330")
def test_context_fan_out_time_and_owner_messages(home, root):
    human = {"kind": "human"}
    path = write(home / "proj" / "aaaa.jsonl", say(-90), reply(-60, "old", usage=used(1, 0, 0, 1000, 1)),
                 say(0, "do it", origin=human), reply(60, "m1", usage=used(10, 20, 30, 100, 1)),
                 {"type": "attachment", "timestamp": at(70), "attachment": {"type": "queued_command", "origin": human}},
                 {"type": "attachment", "timestamp": at(71), "attachment": {"type": "queued_command", "origin": {"kind": "task-notification"}}},
                 {"type": "system", "subtype": "compact_boundary", "timestamp": at(80), "compactMetadata": {"preTokens": 9000}},
                 say(90, "a summary", origin={"kind": "coordinator"}), reply(1260, "m2"))
    agent(path, "a1", say(100), reply(300, "a1", stop="end_turn"))
    agent(path, "a2", say(200), reply(400, "a2", content=[tool("s", "StructuredOutput")]), result(401, "s"))
    agent(path, "a3", say(250), reply(260, "a3", content=[tool("b")]), result(261, "b"))
    agent(path, "a4", say(500), reply(600, "a4"), meta={"finished": True})
    got = stats(root, path)
    assert got["context"] == {"start": 160, "fresh": False, "peak": 9000, "compactions": 1}
    assert got["fan_out"]["n"] == 4 and got["fan_out"]["peak"] == 3 and got["fan_out"]["unfinished"] == 1
    assert got["owner_messages"] == 2
    assert got["minutes"] == {"open": 60, "active": 15}, "the long waits count as five minutes each"
    fresh = main(home, "bbbb", reply(10, "n1"))
    assert stats(root, fresh)["context"] == {"start": 10, "fresh": True, "peak": 10, "compactions": 0}


@pytest.mark.criterion("AC-330")
def test_a_window_only_agents_worked_in_still_counts_its_claude_session(home, root):
    path = write(home / "proj" / "aaaa.jsonl", say(-60), reply(-50, "before"))
    agent(path, "a1", reply(10, "a1"))
    got, version = U.measure(root, [path], START, END)
    assert got["transcripts"] == 1 and version == "2.1.358" and got["context"]["start"] is None
    assert got["main"] == {} and got["partial"] is False and U.used(got) == "main 0 tokens in 0 calls; 1 agent 15 in 1", "its replies are readable: none here is a true 0"


def launched(seconds, rid, error=False, **said) -> dict:
    return {**result(seconds, rid, error=error), "toolUseResult": said or "text"}


@pytest.mark.criterion("AC-331")
@pytest.mark.parametrize("name,said", [("Agent", {"agentId": "x1"}), ("Workflow", {"runId": "wf_1"}), ("Task", {}), ("Renamed", {"agentId": "x1"})])
def test_agents_that_were_started_but_not_found_are_not_measured_never_none(home, root, name, said):
    path = main(home, "aaaa", reply(10, "m1", content=[tool("t1", name)]), launched(11, "t1", **said), reply(20, "m2"))
    got = stats(root, path)
    assert got["agents"] is None and got["fan_out"] is None and got["partial"] is True, got
    assert got["main"][OPUS]["calls"] == 2
    assert got["errors"] is None and got["minutes"] == {"open": 60, "active": None}, "both cover the agents too"
    assert U.used(got) == "main 30 tokens in 2 calls; agents not measured; context 10 to 10; partial: not all of the session was found or read"
    agent(path, "x1", reply(12, "a1"), under="workflows/wf_1" if name == "Workflow" else "")
    if name == "Workflow":
        journal(path, "wf_1", ["x1"], ["x1"])
    got = stats(root, path)
    assert got["agents"][OPUS]["calls"] == 1 and got["fan_out"]["n"] == 1 and got["partial"] is False
    assert got["errors"] == {"tool": 0, "refused": 0} and got["minutes"]["active"] == 0


@pytest.mark.criterion("AC-331")
def test_an_agent_of_a_run_that_answered_but_has_no_transcript_makes_the_count_partial(home, root):
    path = main(home, "aaaa", reply(10, "m1", content=[tool("t1", "Workflow")]), launched(11, "t1", runId="wf_1"))
    agent(path, "x1", reply(12, "a1"), under="workflows/wf_1")
    kept = journal(path, "wf_1", ["x1", "x2", "x3"], ["x1", "x2"])
    got = stats(root, path)
    assert got["partial"] is True and got["fan_out"]["n"] == 1 and got["agents"][OPUS]["calls"] == 1, "x2 answered and is not found"
    agent(path, "x2", reply(13, "a2"), under="workflows/wf_1")
    assert stats(root, path)["partial"] is False, "x3 was only started: it may never have run"
    kept.write_text(kept.read_text(encoding="utf-8") + '{"type":"resu', encoding="utf-8")
    assert stats(root, path)["partial"] is False, "a journal line still being written"
    write(kept, {"kind": "reshaped"})
    assert stats(root, path)["partial"] is True, "a journal that names no agent cannot say none is lost"
    kept.unlink()
    assert stats(root, path)["partial"] is True, "nor can one that is not there"


@pytest.mark.criterion("AC-331")
def test_a_run_from_before_the_window_is_not_looked_for(home, root):
    path = main(home, "aaaa", reply(10, "m1"))
    old = journal(path, "wf_0", ["x1"], ["x1"])
    os.utime(old, (START - 50, START - 50))
    assert stats(root, path)["partial"] is False
    os.utime(old, (START + 50, START + 50))
    assert stats(root, path)["partial"] is True, "a result written inside the window, and no transcript"


@pytest.mark.criterion("AC-331")
def test_an_agent_file_with_no_reply_that_can_be_read_makes_the_count_partial(home, root):
    path = main(home, "aaaa", reply(10, "m1"))
    agent(path, "x1", reply(12, "a1"))
    odd = agent(path, "x2", {**reply(13, "a2"), "type": "reply"})
    got = stats(root, path)
    assert got["partial"] is True and got["fan_out"]["n"] == 1, "nothing names x2, and not one line of it is recognized"
    write(odd, say(12), {**reply(13, "a2"), "type": "reply"}, result(14, "t1"))
    assert stats(root, path)["partial"] is True, "a tool answered a reply that is not recognized"
    write(odd, {"type": "system", "subtype": "compact_boundary", "timestamp": at(12)}, {**reply(13, "a2"), "type": "reply"})
    assert stats(root, path)["partial"] is True, "a line that is not its task is recognized: it was at work"
    write(odd, say(12))
    assert stats(root, path)["partial"] is False, "one just started has no reply yet"
    write(odd, {"kind": "reshaped"})
    os.utime(odd, (START - 50, START - 50))
    assert stats(root, path)["partial"] is False, "one unchanged since before the start has nothing in the window"


@pytest.mark.criterion("AC-331")
def test_an_agent_that_finished_before_the_start_and_reported_after_it_is_found(home, root):
    path = main(home, "aaaa", launched(5, "t0", agentId="x1"), reply(10, "m1"))
    early = agent(path, "x1", reply(-20, "a1", stop="end_turn"))
    os.utime(early, (START - 20, START - 20))
    got = stats(root, path)
    assert got["partial"] is False and got["agents"] == {} and got["fan_out"]["n"] == 0


@pytest.mark.criterion("AC-331")
def test_one_lost_agent_among_those_found_makes_the_count_partial(home, root):
    path = main(home, "aaaa", reply(10, "m1", content=[tool("t1", "Agent"), tool("t2", "Agent")]), launched(11, "t1", agentId="x1"), launched(12, "t2", agentId="x2"))
    agent(path, "x1", reply(13, "a1"))
    got = stats(root, path)
    assert got["fan_out"]["n"] == 1 and got["agents"][OPUS]["calls"] == 1 and got["partial"] is True
    lost = agent(path, "x2", '{"kind":"reshaped"}')
    assert stats(root, path)["partial"] is True, "a transcript in which nothing can be read is not a found one"
    lost.unlink()
    agent(path, "x2", reply(14, "a2", content=[tool("t3", "Agent")]), launched(15, "t3", agentId="x3"))
    assert stats(root, path)["partial"] is True, "one started by an agent"
    agent(path, "x3", reply(16, "a3"))
    assert stats(root, path)["partial"] is False
    run = main(home, "bbbb", reply(10, "n1", content=[tool("t1", "Workflow")]), launched(11, "t1", runId="wf_1"))
    agent(run, "y1", reply(12, "b1"))
    assert stats(root, run)["partial"] is True, "an agent of no run is not the lost run's"


@pytest.mark.criterion("AC-331")
def test_a_launch_that_names_no_agent_needs_an_agent_left_to_be_it_and_a_failed_one_needs_none(home, root):
    lines = [reply(10, "m1", content=[tool("t1", "Agent"), tool("t2", "Agent")]), launched(11, "t1", agentId="x1")]
    path = main(home, "aaaa", *lines)
    agent(path, "x1", reply(12, "a1"))
    assert stats(root, path)["partial"] is True, "t2 has no answer yet, and x1 is t1's"
    agent(path, "x2", reply(13, "a2"))
    assert stats(root, path)["partial"] is False
    failed = main(home, "bbbb", reply(10, "n1", content=[tool("t1", "Agent")]), launched(11, "t1", error=True))
    got = stats(root, failed)
    assert got["agents"] == {} and got["fan_out"]["n"] == 0 and got["partial"] is False and "no agents" in U.used(got)


@pytest.mark.criterion("AC-331")
def test_replies_that_are_no_longer_recognized_are_not_measured_never_zero(home, root):
    renamed = {**reply(10, "m1"), "type": "model"}
    path = main(home, "aaaa", renamed, result(11, "t1"))
    found = agent(path, "a1", reply(20, "a1"))
    got = stats(root, path)
    assert got["main"] is None and got["context"] == {"start": None, "fresh": None, "peak": None, "compactions": None} and got["partial"] is True
    assert got["errors"] is None and got["minutes"]["active"] is None
    assert U.used(got) == "main not measured; 1 agent 15 in 1; partial: not all of the session was found or read"
    assert stats(root, write(path, reply(-50, "m0"), renamed, result(11, "t1")))["main"] is None, "changed since an earlier reply"
    assert stats(root, write(path, {"kind": "all of it reshaped"}))["main"] is None
    write(path, say(-60), reply(10, "m1"))
    write(found, say(19), {**reply(20, "a1"), "type": "model"})
    got = stats(root, path)
    assert got["agents"] is None and got["fan_out"]["n"] == 1 and got["partial"] is True
    assert U.used(got) == "main 15 tokens in 1 call; 1 agent not measured; context 10 to 10; partial: not all of the session was found or read"
    write(found, reply(-5, "a1"), result(5, "t9"))
    got = stats(root, path)
    assert got["agents"] == {} and got["partial"] is False, "its one reply belongs to the window before"


@pytest.mark.criterion("AC-331")
def test_owner_messages_are_null_when_no_line_says_who_sent_it(home, root):
    assert stats(root, main(home, "aaaa", say(5), reply(10, "m1")))["owner_messages"] is None
    assert stats(root, main(home, "bbbb", say(5, origin={"kind": "task-notification"}), reply(10, "m1")))["owner_messages"] == 0
    assert stats(root, main(home, "cccc", {"type": "attachment", "timestamp": at(5), "attachment": {"type": "queued_command", "origin": {"kind": "peer"}}}, reply(10, "m1")))["owner_messages"] == 0


@pytest.mark.criterion("AC-331")
def test_a_window_with_no_reply_in_a_readable_transcript_says_so(home, root):
    path = main(home, "aaaa", reply(-30, "before"), say(5), reply(3700, "after"))
    assert stats(root, path) == {"unmeasured": "no-calls"}


@pytest.mark.criterion("AC-331")
def test_the_peak_is_null_when_one_calls_context_is_unknown(home, root):
    short = {k: v for k, v in used().items() if k != "cache_read_input_tokens"}
    got = stats(root, main(home, "aaaa", reply(10, "m1"), reply(20, "m2", usage=short)))
    assert got["context"]["start"] == 10 and got["context"]["peak"] is None


@pytest.mark.criterion("AC-332")
def test_a_claude_version_of_another_shape_is_not_written(home, root):
    for sid, said, want in (("aaaa", "2.1.358", "2.1.358"), ("bbbb", "2.1.358 acme-build", None), ("cccc", "/home/me/claude", None), ("dddd", 2, None)):
        assert U.measure(root, [main(home, sid, reply(10, "m1", version=said))], START, END)[1] == want, said


@pytest.mark.criterion("AC-331")
def test_a_window_that_began_before_the_transcript_is_partial(home, root):
    path = write(home / "proj" / "aaaa.jsonl", reply(100, "m1"))
    assert stats(root, path)["partial"] is True


def cleared(sid, before, seconds, *lines):
    link = {"type": "derived-from", "v": 1, "sessionId": sid, "sessions": [{"type": "claude_code_session", "id": before, "via": "clear"}]}
    return [link, say(seconds, "<command-name>/clear</command-name>\n<command-args></command-args>"), *lines]


@pytest.mark.criterion("AC-330")
def test_the_transcripts_before_a_clear_are_followed_and_a_lost_one_makes_the_count_partial(home, root):
    one = main(home, "one", reply(10, "m1"))
    write(home / "proj" / "two.jsonl", *cleared("two", "one", 100, reply(110, "m2")))
    three = write(home / "proj" / "three.jsonl", *cleared("three", "two", 200, reply(210, "m3")))
    got = stats(root, three)
    assert got["main"][OPUS]["calls"] == 3 and got["transcripts"] == 3 and got["partial"] is False
    (home / "proj" / "two.jsonl").unlink()
    got = stats(root, one, three)  # `one` was remembered and covers the start: only the lost link says so
    assert got["main"][OPUS]["calls"] == 2 and got["partial"] is True


@pytest.mark.criterion("AC-331")
def test_a_clear_that_cannot_be_followed_makes_the_count_partial(home, root):
    one = main(home, "one", reply(10, "m1"))
    bare = write(home / "proj" / "two.jsonl", say(100, "<command-name>/clear</command-name>"), reply(110, "m2"))
    assert stats(root, one, bare)["partial"] is True, "a /clear that names no predecessor"
    bare.unlink()
    assert stats(root, one)["partial"] is False
    write(home / "proj" / "later.jsonl", *cleared("later", "one", 100, reply(110, "m2")))
    assert stats(root, one)["partial"] is True, "a transcript cleared from this one, inside the window, that was not read"
    assert stats(root, one, end=START + 50)["partial"] is False, "one cleared after the window is the next session's"


@pytest.mark.criterion("AC-331")
def test_one_id_in_two_folders_is_the_repos_own_or_neither(home, root, monkeypatch):
    mine = U.re.sub(r"[^A-Za-z0-9]", "-", str(root))
    main(home, "aaaa", folder="other-one")
    main(home, "aaaa", folder="other-two")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "aaaa")
    assert U.find(root) == (None, "two-transcripts")
    assert U.session(root, None, "k", START, END, None) == ({"unmeasured": "two-transcripts"}, None)
    main(home, "aaaa", folder=mine)
    assert U.find(root)[0] == home / mine / "aaaa.jsonl"


@pytest.mark.criterion("AC-331")
def test_each_reason_there_is_nothing_to_count_is_said(home, root, monkeypatch):
    assert U.session(root, None, "k", START, END, None) == ({"unmeasured": "no-session-id"}, None)
    for sid, why in (("aaaa", "no-transcript"), ("*", "no-session-id"), ("../x", "no-session-id")):
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", sid)
        assert U.session(root, None, "k", START, END, None) == ({"unmeasured": why}, None), sid


@pytest.mark.criterion("AC-330")
def test_over_mcp_only_the_transcript_holding_the_call_counts_never_the_servers_stale_id(home, root, monkeypatch):
    main(home, "stale", reply(10, "s1", content=[tool("toolu_other")]))
    real = main(home, "fresh", reply(10, "f1", content=[tool("toolu_this")]), say(11, "quoting toolu_absent"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "stale")
    assert U.find(root, "toolu_this") == (real, "")
    assert U.find(root, "toolu_absent") == (None, "no-session-id"), "a line that only mentions the id is not the call"
    assert U.find(root, "") == (None, "no-session-id")
    os.utime(real, (0, 0))
    assert U.find(root, "toolu_this") == (None, "no-session-id"), "a transcript long unchanged cannot hold this call"


@pytest.mark.criterion("AC-331")
def test_the_remembered_sessions_are_counted_and_a_missing_one_is_partial(home, root, tmp_path, monkeypatch):
    main(home, "one", reply(10, "m1"))
    main(home, "two", reply(20, "m2"))
    private = tmp_path / "private"
    for sid in ("one", "one", "../../etc"):
        U.remember(private, "2026-01-01a", sid)
    assert U.remembered(private, "2026-01-01a") == ["one"]
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "two")
    got = U.session(root, private, "2026-01-01a", START, END, None)[0]
    assert got["main"][OPUS]["calls"] == 2 and got["partial"] is False
    U.remember(private, "2026-01-01a", "gone")
    assert U.session(root, private, "2026-01-01a", START, END, None)[0]["partial"] is True


@pytest.mark.criterion("AC-332")
def test_the_engine_commit_is_the_installed_commit_id_and_never_the_url(monkeypatch):
    here = U.Path(U.__file__).resolve().parent
    said = {"url": "https://user:token@example.invalid/private.git", "vcs_info": {"commit_id": "a" * 40}}

    class Dist:
        locate_file = staticmethod(lambda _name: here)
        read_text = staticmethod(lambda _name: json.dumps(said))

    monkeypatch.setattr(U.metadata, "distribution", lambda _name: Dist)
    assert U.engine_commit() == "a" * 40
    said["vcs_info"] = {"commit_id": "not a hash"}
    assert U.engine_commit() is None
    said.pop("vcs_info")
    assert U.engine_commit() is None


@pytest.mark.criterion("AC-331")
def test_the_entrys_line_adds_every_count_and_shows_an_unknown_one_as_unknown(home, root):
    path = main(home, "aaaa", reply(10, "m1", usage=used(1000, 0, 0, 6_299_000, 0)), reply(20, "m2", SONNET, usage=used(0, 0, 0, 0, 500)))
    agent(path, "a1", reply(30, "m3", usage=used(1, 1, 1, 1, 1)))
    got = stats(root, path)
    assert U.used(got) == "main 6.3M tokens in 2 calls; 1 agent 5 in 1; context 6.3M to 6.3M"
    got["main"][OPUS]["output"] = None
    got["partial"] = True
    assert U.used(got) == "main ? tokens in 2 calls; 1 agent 5 in 1; context 6.3M to 6.3M; partial: not all of the session was found or read"
    assert U.used({"unmeasured": "no-transcript"}) == "not measured (no-transcript)"
    assert [U._k(n) for n in (0, 999, 144_400, 999_499, 999_500, None)] == ["0", "999", "144k", "999k", "1.0M", "?"]
