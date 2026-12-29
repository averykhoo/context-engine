"""The owner's messages, listed from the transcript, screened and taken by id (CE-397, FRAMEWORK §6.2, §6.3):
only what a person sent, nothing private or unscreened into a record, no text kept, and none missed at a close.
Every transcript and every message here is invented."""

import asyncio
import datetime as dt
import json
import time

import pytest
from mcp import Client

from context_engine import cli, msg as M, ops
from context_engine.errors import Refusal
from context_engine.mcp import server
from context_engine.working import Engine

import test_usage as T
from conftest import ASK_BODY, _toml
from test_working import CONFIG, LEDGER, NOTE

ACTOR = "claude-code/test"
SID = "11111111-aaaa"
WORDS_KIND = {"type": "Words", "prefix": "SAID", "dir": "words", "mode": "append-only", "required": ["title", "actor", "date"], "types": {"date": "date"}}
CLOSE = ("--guards", "gate 3 passed", "--no-housekeeping")


def line(uid: str, text, at: float, **extra) -> dict:
    """A user line a person sent; ``extra`` overrides its keys."""
    content = [{"type": "text", "text": text}] if isinstance(text, str) else text
    return {"type": "user", "uuid": f"{uid}-0000-4000", "timestamp": dt.datetime.fromtimestamp(at, dt.timezone.utc).isoformat().replace("+00:00", "Z"),
            "origin": {"kind": "human"}, "message": {"role": "user", "content": content}, **extra}


class World:
    """A repo with an open session, whose Claude session has one transcript."""

    def __init__(self, root, home):
        self.root, self.path = root, home / "proj" / f"{SID}.jsonl"
        self.now = time.time()
        self.lines: list = []
        self.key = ""

    def says(self, uid, text, after: float = 0, **extra) -> str:
        self.now += 0.01
        self.lines.append(line(uid, text, self.now + after, **extra))
        T.write(self.path, *self.lines)
        return uid

    def run(self, *argv) -> str:
        code, out = cli.run(["--root", str(self.root), "--actor", ACTOR, "--session", self.key, *argv])
        assert code == 0, out
        return out

    def start(self, *argv) -> str:
        self.key = cli.run(["--root", str(self.root), "--actor", ACTOR, "session", "start", *argv])[1].split()[1]
        return self.key

    def refused(self, *argv) -> str:
        with pytest.raises(Refusal) as r:
            self.run(*argv)
        return str(r.value)

    def body(self, rid: str) -> str:
        return Engine(self.root).store.get(rid).doc.body.removeprefix("\n")  # the blank line under the frontmatter

    def state(self) -> str:
        p = self.root / ".context" / M.STATE
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def record(self, ref: str, title="T") -> str:
        return self.run("record", "new", "decision", title, "--set", "actor=owner", "--msg", ref)

    def files(self) -> str:
        return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in self.root.rglob("*") if p.is_file())


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    (root / "context.toml").write_text(_toml(CONFIG), encoding="utf-8")
    (root / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (root / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    return root


@pytest.fixture
def w(repo, tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SID)
    world = World(repo, tmp_path / "claude" / "projects")
    world.start()
    return world


def tool(root, name, **args):
    async def go():
        async with Client(server(root)) as c:
            r = await c.call_tool(name, args)
            return r.is_error, r.content[0].text

    return asyncio.run(go())


# -- what is a message ---------------------------------------------------------------------


@pytest.mark.criterion("AC-335")
@pytest.mark.criterion("AC-337")
def test_only_what_a_person_sent_is_listed(w):
    w.says("aaaaaaaa", "Make the export faster.")
    w.lines.append({"type": "attachment", "uuid": "ffffffff-1", "timestamp": T.at(0), "attachment": {
        "type": "queued_command", "source_uuid": "bbbbbbbb-1", "origin": {"kind": "human"}, "prompt": [{"type": "text", "text": "And the import."}]}})
    w.lines[-1]["timestamp"] = w.lines[0]["timestamp"]
    for uid, origin in (("c0000001", "peer"), ("c0000002", "task-notification"), ("c0000003", "auto-continuation")):
        w.says(uid, "not theirs", origin={"kind": origin})
    w.says("c0000004", "<command-name>/clear</command-name>", origin=None)
    w.says("c0000005", "This session is being continued", isCompactSummary=True, origin=None)
    w.says("c0000006", "a subagent's prompt", isSidechain=True)
    w.lines.append({"type": "attachment", "uuid": "c0000007-1", "timestamp": T.at(0), "attachment": {"type": "queued_command", "origin": {"kind": "peer"}, "prompt": "not theirs"}})
    T.write(w.path, *w.lines)
    T.agent(w.path, "x1", line("c0000008", "a human line in an agent's file", w.now))
    out = w.run("msg", "list")
    assert [ln.split()[0] for ln in out.splitlines()] == ["aaaaaaaa", "bbbbbbbb"], out
    assert '23 characters  "Make the export faster."  [not screened]' in out
    assert dt.datetime.fromtimestamp(w.now, dt.timezone.utc).strftime("%Y-%m-%dT%H:") in out
    assert w.state() == "", "listing keeps nothing"


@pytest.mark.criterion("AC-337")
@pytest.mark.parametrize("tag", ['<pasted_content id="1">', "<ide_opened_file>", "<ide_selection>", "<terminal>", "<browser>", "<browser_instruction>"])
def test_a_message_with_pasted_or_editor_text_is_listed_and_refused(w, tag):
    w.says("aaaaaaaa", f"Look at this. {tag}someone else's text")
    assert "[has pasted or editor text]" in w.run("msg", "list")
    assert w.run("msg", "list", "--unscreened") == "nothing to screen"
    assert "has pasted or editor text" in w.refused("msg", "screen", "aaaaaaaa")
    M.write(w.root / ".context", [{"id": "aaaaaaaa", "omit": [], "quotes": []}])
    said = w.refused("record", "new", "decision", "T", "--set", "actor=owner", "--msg", "aaaaaaaa")
    assert "has pasted or editor text" in said and "--file" in said


@pytest.mark.criterion("AC-335")
def test_flags_images_and_several_text_blocks(w):
    w.says("aaaaaaaa", "Dictated.", textNotTyped=True)
    w.says("bbbbbbbb", [{"type": "text", "text": "One."}, {"type": "image", "source": {}}, {"type": "text", "text": "Two."}])
    w.says("cccccccc", [{"type": "image", "source": {}}])
    out = w.run("msg", "list").splitlines()
    assert "[not screened; not typed]" in out[0] and '"One. Two."' in out[1] and out[2].endswith("(no text)")
    assert "--- message bbbbbbbb ---\nOne.\nTwo.\n--- end of bbbbbbbb ---" in w.run("msg", "list", "bbbbbbbb")
    assert "has no text" in w.refused("msg", "screen", "cccccccc")


# -- taking one ----------------------------------------------------------------------------

ODD = 'Keep "both" \\n of these: $HOME `x` {y} \U0001f642\n\n  - indented,  two  spaces\n\nand a last\u2028line.'


@pytest.mark.criterion("AC-338")
def test_a_whole_message_is_recorded_as_sent(w):
    w.says("aaaaaaaa", ODD)
    w.run("msg", "screen", "aaaaaaaa")
    assert "; from message aaaaaaaa" in w.record("aaaaaaaa")
    assert w.body("DEC-1") == ODD + "\n"
    assert w.run("msg", "list") == "no open messages"
    w.run("task", "new", "Keep both", "--body", "Mine.\n\n## Log\n", "--msg", "aaaaaaaa")
    assert w.body("CE-1") == "Mine.\n\n## Owner words\n\n" + "".join(f"> {x}\n" if x else ">\n" for x in ODD.split("\n")) + "\n## Log\n"


@pytest.mark.criterion("AC-338")
def test_an_answer_that_is_only_an_emoji_is_recorded(w):
    w.says("aaaaaaaa", "\U0001f44d")
    w.says("bbbbbbbb", "Quilla: \U0001f44d")
    w.run("msg", "screen", "aaaaaaaa")
    w.run("msg", "screen", "bbbbbbbb", "--omit", "name: Quilla")
    w.record("aaaaaaaa")
    w.record("bbbbbbbb", "Another")
    assert (w.body("DEC-1"), w.body("DEC-2")) == ("\U0001f44d\n", "[left out: name]: \U0001f44d\n")


@pytest.mark.criterion("AC-338")
def test_a_new_task_keeps_the_owner_words_its_body_already_has(w):
    w.says("aaaaaaaa", "Ship it.")
    w.run("msg", "screen", "aaaaaaaa")
    w.run("task", "new", "Ship", "--body", "Mine.\n\n## Owner words\n\n> Earlier.\n\n## Log\n", "--msg", "aaaaaaaa")
    assert w.body("CE-1") == "Mine.\n\n## Owner words\n\n> Earlier.\n\n> Ship it.\n\n## Log\n"


@pytest.mark.criterion("AC-338")
def test_a_quote_not_in_the_message_byte_for_byte_is_refused(w):
    w.says("aaaaaaaa", "Make it Fast. Then ship it.")
    for bad in ("make it Fast.", "Make it  Fast.", "Make it Fast. Then ship it!", " "):
        assert "is not in message aaaaaaaa exactly as given" in w.refused("msg", "screen", "aaaaaaaa", "--quote", bad)
        assert "is not in message aaaaaaaa exactly as given" in w.refused("msg", "screen", "aaaaaaaa", "--omit", f"name: {bad}")
    assert "no known label" in w.refused("msg", "screen", "aaaaaaaa", "--omit", "health: Fast")
    assert w.state() == ""


@pytest.mark.criterion("AC-336")
def test_an_unscreened_message_is_refused(w):
    w.says("aaaaaaaa", "Yes.")
    said = w.refused("record", "new", "decision", "T", "--set", "actor=owner", "--msg", "aaaaaaaa")
    assert "was not screened" in said and "`msg screen aaaaaaaa`" in said
    assert not (w.root / "decisions").exists() and w.state() == ""


PRIVATE = "Tell Quilla Zembrowski (she is ill) to ship it.\nQuilla Zembrowski knows why:  the export."


@pytest.mark.criterion("AC-336")
@pytest.mark.criterion("AC-338")
def test_a_detail_left_out_shows_as_its_label_and_is_in_no_file(w):
    w.says("aaaaaaaa", PRIVATE)
    said = w.run("msg", "screen", "aaaaaaaa", "--omit", "name: Quilla Zembrowski", "--omit", "other: (she is ill)", "--quote", "Tell Quilla Zembrowski (she is ill) to ship it.")
    assert said == "aaaaaaaa: screened, 3 left out (name, other), 1 quote"
    w.record("aaaaaaaa")
    assert w.body("DEC-1") == "Tell [left out: name] [left out: other] to ship it.\n[left out: name] knows why:  the export.\n"
    w.record("aaaaaaaa#1", "One quote")
    assert w.body("DEC-2") == "Tell [left out: name] [left out: other] to ship it.\n"
    assert "Zembrowski" not in w.files() and "ill)" not in w.files() and "ship it" not in w.state()
    assert "Zembrowski" not in w.run("msg", "list", "aaaaaaaa")
    assert {k for r in map(json.loads, w.state().splitlines()) for k in r} == {"id", "omit", "quotes", "as", "quote"}


# joined here, since GitHub refuses a push that holds what looks like a real key
MADE_UP = "hf_" + "abcdefghijKLMNOPqrstuvWXyzabcdefgh"
KEYS = ["API_TOKEN=abcd1234efgh", "DB_PASSWORD=hunter2222", "AWS_SECRET_ACCESS_KEY=ab/cd3+ef/gh1jk/lmnop4qr/stuv", "password hunter22x",
        "the password is hunter22x", '"apiKey": "zz9zz"', "Bearer q1w2e3", "my api key: 77abc",
        "sk-made-up-0123456789", "ghp_madeup0123456789", "github_pat_madeup0123", "glpat-madeup0123", "xoxb-12-madeup", "AKIAMADEUP0123456789",
        "AIzaMadeup0123", "npm_madeup0123", "pypi-madeup0123", "hf_madeup0123",
        MADE_UP, "ghp_" + "abcdefghijKLMNOPqrstuvWXyzabcdefghij", "AKIA" + "MADEUPMADEUPMADE", "AIzaMade-upMade_upMade", "eyJmYWtlMA.ZmFrZTA.c2ln",
        "-----BEGIN OPENSSH PRIVATE KEY-----\nbWFkZSB1cA\n-----END OPENSSH PRIVATE KEY-----"]
MAILS = ["quilla@corp.test", "q.z+x@mail.corp.test", "me@example.com.corp.test", "me@notexample.com", "me@example.com-corp.test"]


@pytest.mark.criterion("AC-336")
@pytest.mark.parametrize("secret", KEYS + MAILS)
def test_what_looks_like_a_key_or_an_address_is_refused_whole_and_quoted_and_its_remedy_works(w, secret):
    kind, label = ("email", "contact") if secret in MAILS else ("key", "key")
    text = f"Use this one: {secret} for the export."
    w.says("aaaaaaaa", text)
    w.run("msg", "screen", "aaaaaaaa", "--quote", text)
    where = [text[s:e] for k, s, e in M.hits(text) if k == kind]
    assert where, "nothing found"
    for ref in ("aaaaaaaa", "aaaaaaaa#1"):
        said = w.refused("record", "new", "decision", "T", "--set", "actor=owner", "--msg", ref)
        assert f"{kind} at line" in said and f'--omit "{label}: <that text>"' in said, said
        assert not any(x in said for x in [secret, *where]), "the refusal repeats the text"
    w.run("msg", "screen", "aaaaaaaa", *(a for x in where for a in ("--omit", f"{label}: {x}")))
    w.record("aaaaaaaa")  # the remedy, done once, is enough
    assert not any(x in w.body("DEC-1") for x in where)


@pytest.mark.criterion("AC-336")
def test_leaving_out_a_part_of_a_key_is_not_enough(w):
    w.says("aaaaaaaa", "DB_PASSWORD=hunter22x/more9 now")
    w.run("msg", "screen", "aaaaaaaa", "--omit", "key: hunter2")
    assert "key at line 1" in w.refused("record", "new", "decision", "T", "--set", "actor=owner", "--msg", "aaaaaaaa")


@pytest.mark.criterion("AC-336")
def test_a_key_inside_a_quote_that_is_a_part_of_the_message_is_refused(w):
    w.says("aaaaaaaa", f"First, thanks. Use {MADE_UP} for it. Then stop.")
    w.run("msg", "screen", "aaaaaaaa", "--quote", f"Use {MADE_UP} for it.", "--quote", "Then stop.")
    assert "key at line 1, characters 20 to 56" in w.refused("record", "new", "decision", "T", "--set", "actor=owner", "--msg", "aaaaaaaa#1")
    w.record("aaaaaaaa#2")
    assert w.body("DEC-1") == "Then stop.\n"


@pytest.mark.criterion("AC-336")
@pytest.mark.parametrize("unit", ["a", "eyJ", "sk-", "a."])
def test_the_check_is_quick_on_long_unbroken_text(unit):
    start = time.process_time()
    M.hits(unit * (60_000 // len(unit)))
    assert time.process_time() - start < 2


@pytest.mark.criterion("AC-336")
@pytest.mark.parametrize("plain", ["Keep the token count low and the password field hidden.", "Write to someone@example.com or a@docs.example.org.", "Pin pkg@1.2.3 for risk-2026-12-28a.", "It is no secret.",
                                   "Set npm_config_cache and use sk-learn-contrib with hf_transfer_enabled."])
def test_plain_words_are_not_refused(plain):
    assert M.hits(plain) == []


@pytest.mark.criterion("AC-338")
def test_screening_again_only_adds(w):
    w.says("aaaaaaaa", "Ask Quilla. Then ask Brandt. Then stop.")
    w.run("msg", "screen", "aaaaaaaa", "--omit", "name: Quilla", "--quote", "Then stop.")
    w.run("msg", "screen", "aaaaaaaa", "--omit", "name: Brandt", "--quote", "Ask Quilla.", "--quote", "Then stop.")
    w.run("msg", "screen", "aaaaaaaa")
    out = w.run("msg", "list").splitlines()
    assert out[1:] == ['  #1 "Then stop."', '  #2 "Ask [left out: name]."'], out
    w.record("aaaaaaaa")
    assert w.body("DEC-1") == "Ask [left out: name]. Then ask [left out: name]. Then stop.\n"


@pytest.mark.criterion("AC-336")
@pytest.mark.parametrize("calls", [
    [("name: Quilla Zembrowski Junior", "name: Zembrowski")],
    [("name: Quilla Zembrowski Junior",), ("name: Zembrowski",)],
    [("name: Zembrowski",), ("name: Quilla Zembrowski Junior",)],
], ids=["one screening", "the long one first", "the short one first"])
def test_omissions_that_overlap_leave_nothing_of_either(w, calls):
    w.says("aaaaaaaa", "Ask Quilla Zembrowski Junior, then ship. Zembrowski knows.")
    for omits in calls:
        w.run("msg", "screen", "aaaaaaaa", *(a for o in omits for a in ("--omit", o)))
    w.record("aaaaaaaa")
    assert w.body("DEC-1") == "Ask [left out: name], then ship. [left out: name] knows.\n"


@pytest.mark.criterion("AC-338")
def test_an_omission_over_a_quotes_edge_is_refused_and_its_remedy_works(w):
    w.says("aaaaaaaa", "Tell Quilla Zembrowski now.")
    w.run("msg", "screen", "aaaaaaaa", "--quote", "Tell Quilla")
    before = w.state()
    assert "over the edge of quote #1" in w.refused("msg", "screen", "aaaaaaaa", "--omit", "name: Quilla Zembrowski")
    assert w.state() == before
    w.run("msg", "screen", "aaaaaaaa", "--omit", "name: Quilla", "--omit", "name:  Zembrowski")
    w.record("aaaaaaaa#1")
    assert w.body("DEC-1") == "Tell [left out: name]\n"
    assert "inside an omission" in w.refused("msg", "screen", "aaaaaaaa", "--quote", "browski now.")


@pytest.mark.criterion("AC-338")
def test_other_refusals_of_a_take(w):
    w.says("aaaaaaaa", "Quilla!")
    w.run("msg", "screen", "aaaaaaaa", "--omit", "name: Quilla")
    new = ("record", "new", "decision", "T", "--set", "actor=owner", "--msg")
    assert "nothing of aaaaaaaa would be left" in w.refused(*new, "aaaaaaaa")
    assert "has no quote #1" in w.refused(*new, "aaaaaaaa#1")
    assert "is none of the owner's messages" in w.refused(*new, "99999999")
    assert "under another actor" in w.refused("record", "new", "decision", "T", "--set", "actor=agent (x)", "--msg", "aaaaaaaa")
    assert "one id" in w.refused("msg", "screen", "aaaaaaaa,bbbbbbbb", "--omit", "name: Quilla")


@pytest.mark.criterion("AC-338")
@pytest.mark.parametrize("by", ["cli", "mcp"])
def test_a_words_record_refuses_a_quote_and_takes_the_whole_message(w, by):
    cfg = {**CONFIG, "kinds": {**CONFIG["kinds"], "words": WORDS_KIND}, "guards": {**CONFIG.get("guards", {}), "words": "words"}}
    (w.root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    w.says("aaaaaaaa", "Ship it. Then stop.")
    w.run("msg", "screen", "aaaaaaaa", "--quote", "Then stop.")
    before = w.state()
    if by == "cli":
        said = w.refused("record", "new", "words", "Stop", "--set", "actor=owner", "--msg", "aaaaaaaa#1")
    else:
        bad, said = tool(w.root, "record_new", session=w.key, actor=ACTOR, kind="words", title="Stop", fields={"actor": "owner"}, msg="aaaaaaaa#1")
        assert bad, said
    assert "one whole message" in said and "`msg aaaaaaaa`" in said, said
    no_id = w.refused("record", "new", "words", "Stop", "--set", "actor=owner", "--msg", "#1")
    assert "`msg <id>`" in no_id, no_id
    assert w.state() == before and not (w.root / "words").exists()
    w.record("aaaaaaaa#1", "A decision takes the quote")
    w.run("record", "new", "words", "Ship", "--set", "actor=owner", "--msg", "aaaaaaaa")
    assert w.body("SAID-1") == "Ship it. Then stop.\n"


@pytest.mark.criterion("AC-338")
def test_an_id_two_messages_share_names_neither(w):
    w.says("aaaaaaaa", "Ship it.", uuid="aaaaaaaa-1")
    w.says("aaaaaaaa", "Do not ship it.", uuid="aaaaaaaa-2")
    assert "more than one of the owner's messages" in w.refused("msg", "screen", "aaaaaaaa")
    M.write(w.root / ".context", [{"id": "aaaaaaaa", "omit": [], "quotes": []}])
    said = w.refused("record", "new", "decision", "T", "--set", "actor=owner", "--msg", "aaaaaaaa")
    assert "more than one of the owner's messages" in said and "--file" in said


@pytest.mark.criterion("AC-335")
def test_a_session_key_that_is_no_key_is_never_used_as_a_path(w):
    w.says("aaaaaaaa", "Ship it.")
    w.key = "../messages.jsonl"
    assert "is not like 2026-10-08a" in w.refused("msg", "list")
    failed, said = tool(w.root, "msg_list", session=w.key)
    assert failed and "is not like 2026-10-08a" in said


def four(w, ref):
    """``(operation, arguments, where the words land)`` for each operation that takes a message."""
    w.run("record", "new", "decision", "Kept", "--body", "Words.", "--set", "actor=owner")
    w.run("ask", "new", "Which way?", "--body", ASK_BODY)
    return [("record_new", {"kind": "decision", "title": "N", "fields": {"actor": "owner"}}, "DEC-2", "{}\n"),
            ("record_amend", {"id": "DEC-1", "speaker": "owner"}, "DEC-1", "owner's words (by owner): {}\n"),
            ("ask_answer", {"id": "ASK-1", "title": "This way"}, "DEC-3", '"{}"'),
            ("task_new", {"title": "Do it"}, "CE-1", "## Owner words\n\n> {}\n\n## Log")]


ARGV = {"record_new": ["record", "new", "decision", "N", "--set", "actor=owner"], "record_amend": ["record", "amend", "DEC-1", "--speaker", "owner"],
        "ask_answer": ["ask", "answer", "ASK-1", "--title", "This way"], "task_new": ["task", "new", "Do it"]}


@pytest.mark.criterion("AC-338")
@pytest.mark.parametrize("by", ["cli", "mcp"])
def test_the_four_operations_take_a_message(w, by):
    w.says("aaaaaaaa", "Ship the export first.")
    w.run("msg", "screen", "aaaaaaaa")
    for name, args, rid, want in four(w, "aaaaaaaa"):
        if by == "cli":
            out = w.run(*ARGV[name], "--msg", "aaaaaaaa")
        else:
            bad, out = tool(w.root, name, session=w.key, actor=ACTOR, msg="aaaaaaaa", **args)
            assert not bad, out
        assert "\n" not in out and "; from message aaaaaaaa" in out, out
        assert want.format("Ship the export first.") in w.body(rid), (name, w.body(rid))
    assert [json.loads(x)["as"] for x in w.state().splitlines()[1:]] == ["DEC-2", "DEC-1", "ASK-1", "CE-1"]


@pytest.mark.criterion("AC-338")
def test_words_come_one_way(w):
    w.says("aaaaaaaa", "Ship it.")
    w.run("msg", "screen", "aaaaaaaa")
    text = {"record_new": "body", "record_amend": "text", "ask_answer": "words"}
    for name, args, *_ in four(w, "aaaaaaaa")[:3]:
        bad, said = tool(w.root, name, session=w.key, actor=ACTOR, msg="aaaaaaaa", **{text[name]: "mine"}, **args)
        assert bad and "twice" in said, said
        bad, said = tool(w.root, name, session=w.key, actor=ACTOR, **args)
        assert bad and "Remedy: " in said, said
        if name != "record_amend":
            assert f"got no {text[name]}" in said, said
    assert "and with --msg" in w.refused(*ARGV["ask_answer"], "mine", "--msg", "aaaaaaaa")
    assert "with no `speaker`" in w.refused("record", "amend", "DEC-1", "--msg", "aaaaaaaa")
    w.run("record", "amend", "DEC-1", "typed", "--speaker", "owner")
    assert len(w.state().splitlines()) == 1


@pytest.mark.criterion("AC-339")
def test_a_refused_operation_leaves_the_message_open(w):
    w.says("aaaaaaaa", "See CE-999 for it.")  # an id no record has: the record is refused after the words were read
    w.run("msg", "screen", "aaaaaaaa")
    before = w.state()
    assert "CE-999" in w.refused("record", "new", "decision", "T", "--set", "actor=owner", "--msg", "aaaaaaaa")
    assert w.state() == before and "aaaaaaaa" in w.run("msg", "list")


# -- the listing for the quoter ------------------------------------------------------------


@pytest.mark.criterion("AC-340")
def test_the_unscreened_listing_shows_whole_messages_only(w):
    limit = CONFIG["working"].get("read_max_bytes", 6000)
    texts = {"aaaaaaaa": "\n".join(["short \u00e9"] * 300), "bbbbbbbb": "x" * limit, "cccccccc": "z\n" * 1590, "dddddddd": "last"}
    for uid, text in texts.items():
        w.says(uid, text)
    shown = []
    for _ in range(5):
        bad, out = tool(w.root, "msg_list", session=w.key, unscreened=True)
        assert not bad and len(out.encode()) <= limit and "[cut at" not in out, out[-200:]
        assert "the session screens it: bbbbbbbb" in out and "xxx" not in out
        now = [u for u, t in texts.items() if f"--- message {u} ---\n{t}\n--- end of {u} ---" in out]
        assert now == [u for u in texts if f"message {u}" in out], "a message is shown in part"
        if not now:
            break
        assert ("call again" in out) == (len(shown) + len(now) < 3), out[-200:]
        shown += now
        w.run("msg", "screen", *now)
    assert shown == ["aaaaaaaa", "cccccccc", "dddddddd"]


@pytest.mark.criterion("AC-340")
def test_one_long_message_over_mcp_says_it_is_cut(w):
    w.says("aaaaaaaa", "word\n" * 3000)
    bad, out = tool(w.root, "msg_list", session=w.key, id="aaaaaaaa")
    assert not bad and "[cut at" in out and "--- end of" not in out and "`context-engine msg list" in out
    assert w.run("msg", "list", "aaaaaaaa").endswith("--- end of aaaaaaaa ---")


# -- the close -----------------------------------------------------------------------------


@pytest.mark.criterion("AC-339")
def test_a_close_names_every_message_not_recorded_or_settled(w):
    for uid, text in (("aaaaaaaa", "Ship it. Then rest."), ("bbbbbbbb", "Thanks."), ("cccccccc", "Do both.")):
        w.says(uid, text)
    w.run("msg", "screen", "aaaaaaaa", "--quote", "Ship it.")
    w.run("msg", "screen", "cccccccc")
    assert "(still listed until settled)" in w.record("aaaaaaaa#1")
    w.record("cccccccc", "Both")
    said = w.refused("session", "close", "--summary", "s", *CLOSE)
    assert "2 messages of the owner's not recorded or settled" in said and "cccccccc" not in said
    assert 'aaaaaaaa' in said and "[1 quote taken]" in said and '"Thanks."' in said and "--settled" in said
    before = w.state()
    said = w.refused("session", "close", "--summary", "s", *CLOSE, "--settled", "aaaaaaaa,bbbbbbbb,99999999")
    assert "--settled names `99999999`" in said and w.state() == before
    said = w.refused("session", "close", "--summary", "s", *CLOSE, "--settled", "aaaaaaaa")
    assert "1 message of the owner's" in said and w.state() == before, "a refused close marks nothing"
    out = w.run("session", "close", "--summary", "s", *CLOSE, "--settled", "aaaaaaaa,bbbbbbbb,cccccccc")
    assert "; owner messages: 3: 1 taken, 2 settled" in out, out


@pytest.mark.criterion("AC-339")
def test_a_message_after_the_close_is_the_next_sessions(w):
    w.says("aaaaaaaa", "First.")
    first = w.key
    w.run("session", "close", "--summary", "s", *CLOSE, "--settled", "aaaaaaaa")
    w.says("bbbbbbbb", "Second, sent before the next session opened.")
    w.start("--continues", first)
    w.says("cccccccc", "Third.")
    assert [x.split()[0] for x in w.run("msg", "list").splitlines()] == ["bbbbbbbb", "cccccccc"]
    assert "2 messages of the owner's" in w.refused("session", "close", "--summary", "s", *CLOSE)
    assert "2: 0 taken, 2 settled" in w.run("session", "close", "--summary", "s", *CLOSE, "--settled", "bbbbbbbb,cccccccc")
    w.start()
    assert w.run("msg", "list") == "no open messages"
    assert "owner messages: none since the last close" in w.run("session", "close", "--summary", "s", *CLOSE)


@pytest.mark.criterion("AC-339")
def test_with_no_mark_the_window_starts_at_this_conversations_last_close(w, monkeypatch):
    """The first close since an engine that wrote no mark; and a close of another conversation hides nothing."""
    w.says("aaaaaaaa", "Old.", after=-5)
    w.run("session", "close", "--summary", "s", *CLOSE, "--settled", "aaaaaaaa")
    (w.root / ".context" / M.STATE).unlink()
    time.sleep(1.1)  # the op log counts whole seconds
    w.now = time.time()
    w.says("bbbbbbbb", "New.")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "22222222-bbbb")
    T.write(w.path.parent / "22222222-bbbb.jsonl", line("eeeeeeee", "Elsewhere.", w.now))
    time.sleep(1.1)
    w.start()
    w.run("session", "close", "--summary", "s", *CLOSE, "--settled", "eeeeeeee")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SID)
    w.start()
    assert [x.split()[0] for x in w.run("msg", "list").splitlines()] == ["bbbbbbbb"]


@pytest.mark.criterion("AC-339")
def test_a_close_elsewhere_while_this_session_is_open_hides_nothing(w):
    """No mark yet, and the other session's transcript is not known here: another clone's op line, merged in."""
    w.says("aaaaaaaa", "Ship it.")
    other = {"at": dt.datetime.fromtimestamp(w.now + 60, dt.timezone.utc).isoformat(), "op": "session.close", "session": "2026-10-07z", "actor": ACTOR}
    with open(w.root / "ops.jsonl", "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(other) + "\n")
    assert "aaaaaaaa" in w.run("msg", "list")


@pytest.mark.criterion("AC-339")
def test_a_damaged_transcript_is_said(w):
    w.says("aaaaaaaa", "Ship it.")
    with open(w.path, "a", encoding="utf-8", newline="\n") as f:
        f.write('{"type":"user","uu\n' + json.dumps(line("bbbbbbbb", "And rest.", w.now + 1), separators=(",", ":")) + "\n")
    out = w.run("msg", "list")
    assert "aaaaaaaa" in out and "bbbbbbbb" in out and out.endswith("not all read: unreadable")


@pytest.mark.criterion("AC-339")
def test_a_refused_close_lists_a_capped_number_and_counts_the_rest(w):
    ids = [f"{n:08x}" for n in range(1, M.LISTED + 4)]
    for uid in ids:
        w.says(uid, "Go on.")
    said = w.refused("session", "close", "--summary", "s", *CLOSE)
    assert f"{len(ids)} messages of the owner's" in said and "; and 3 more" in said
    assert ids[M.LISTED - 1] in said and ids[M.LISTED] not in said


@pytest.mark.criterion("AC-339")
@pytest.mark.parametrize("why", ["no-session-id", "no-transcript", "two-transcripts", "unreadable", "off", "no private directory", "state"])
def test_a_close_that_cannot_read_the_messages_works_and_says_so(w, monkeypatch, why):
    w.says("aaaaaaaa", "Ship it.")
    if why == "no-session-id":
        monkeypatch.delenv("CLAUDE_CODE_SESSION_ID")
        (w.root / ".context" / "sessions" / w.key).unlink()
    elif why == "no-transcript":
        w.path.unlink()
    elif why == "two-transcripts":
        T.write(w.path.parent.parent / "other" / w.path.name, *w.lines)
    elif why == "unreadable":
        T.write(w.path, {"type": "user", "timestamp": "yesterday"})
    elif why == "state":
        (w.root / ".context" / M.STATE).write_text("{broken\n", encoding="utf-8")
        why = "unreadable"
    else:
        edit = {"working": {**CONFIG["working"], "session_stats": False}} if why == "off" else {"engine": {**CONFIG["engine"], "lockfile": "engine.lock"}}
        (w.root / "context.toml").write_text(_toml({**CONFIG, **edit}), encoding="utf-8")
    assert why in w.run("msg", "list")
    take = w.refused("record", "new", "decision", "T", "--set", "actor=owner", "--msg", "aaaaaaaa")
    assert "--file" in take, take
    assert "owner messages not checked: " + why in w.run("session", "close", "--summary", "s", *CLOSE)
    w.start()
    assert "DEC-1: created" in w.run("record", "new", "decision", "T", "--set", "actor=owner", "--body", "Typed.")


@pytest.mark.criterion("AC-339")
def test_a_transcript_with_no_persons_line_is_said_not_passed_over(w):
    w.says("aaaaaaaa", "sender not named", origin=None)
    assert w.run("msg", "list") == "no owner messages found in the transcript"
    assert "owner messages: none found in the transcript" in w.run("session", "close", "--summary", "s", *CLOSE)


@pytest.mark.criterion("AC-339")
def test_a_transcript_of_the_session_that_is_gone_is_said(w, monkeypatch):
    w.says("aaaaaaaa", "Ship it.")
    (w.root / ".context" / "sessions" / w.key).write_text(f"{SID}\n33333333-cccc\n", encoding="utf-8")
    assert w.run("msg", "list").endswith("not all read: no-transcript")
    assert "1: 0 taken, 1 settled (not all read: no-transcript)" in w.run("session", "close", "--summary", "s", *CLOSE, "--settled", "aaaaaaaa")


@pytest.mark.criterion("AC-339")
def test_a_close_over_mcp_reads_the_transcript_its_own_call_is_in(w, monkeypatch):
    """After a `/clear` the server's own session id is stale: the close finds the new transcript, and `msg list` reads it from then on."""
    monkeypatch.setattr(M.U, "find", lambda root, tool_use=None: (w.path.parent / "44444444-dddd.jsonl", "") if tool_use == "toolu_1" else (None, "no-session-id"))
    T.write(w.path.parent / "44444444-dddd.jsonl", line("dddddddd", "After the clear.", time.time()))
    w.says("aaaaaaaa", "Before it.")
    e = Engine(w.root)
    with pytest.raises(Refusal) as r:
        ops.OPS["session_close"].call(e, ops.Caller(w.key, ACTOR, tool_use="toolu_1"), summary=["s"], guards="gate 3 passed", housekeeping=False)
    assert "aaaaaaaa" in str(r.value) and "dddddddd" in str(r.value)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID")
    assert "dddddddd" in w.run("msg", "list")


@pytest.mark.criterion("AC-339")
def test_a_close_that_cannot_find_its_own_transcript_says_not_all_was_read(w, monkeypatch):
    """The session's remembered transcript reads well, but the call is in none: what was said there is unread."""
    monkeypatch.setattr(M.U, "find", lambda root, tool_use=None: (None, "no-session-id"))
    w.says("aaaaaaaa", "Ship it.")
    _, out = ops.OPS["session_close"].call(Engine(w.root), ops.Caller(w.key, ACTOR, tool_use="toolu_1"), summary=["s"], guards="gate 3 passed", housekeeping=False, settled=["aaaaaaaa"])
    assert "; owner messages: 1: 0 taken, 1 settled (not all read: no-session-id)" in out, out


@pytest.mark.criterion("AC-336")
def test_screening_writes_no_op_line(w):
    w.says("aaaaaaaa", "Ship it.")
    before = (w.root / "ops.jsonl").read_bytes()
    bad, out = tool(w.root, "msg_screen", session=w.key, actor=ACTOR, ids=["aaaaaaaa"], omit=["name: it"])
    assert not bad and out == "aaaaaaaa: screened, 1 left out (name), 0 quotes"
    assert (w.root / "ops.jsonl").read_bytes() == before
    assert (w.root / ".context" / ".gitignore").read_text(encoding="utf-8").strip() == "*"
