"""tools/migrate_story_words.py (CE-349, DEC-463, DEC-466): every old story body moves into a words record under an
unchanged hash, the story becomes an agent's statement, all or nothing, and the dry run writes nothing. Tmp repos only."""
import importlib.util
import json
import subprocess
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from context_engine import okf
from context_engine.store import Failure, Store
from context_engine.working import Engine

from test_intent import CHARTER, write
from test_words import W, build, wcfg

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "migrate_story_words.py"
STATEMENTS = SCRIPT.with_name("story_statements_ce349.toml")
spec = importlib.util.spec_from_file_location("migrate_story_words", SCRIPT)
mig = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mig)

BODY = "The owner said this.\nAnd this too.\n"
CRITERIA = "# Criteria\n\n| id | criterion | from | status |\n|---|---|---|---|\n| AC-1 | a | US-1, US-2, US-3, US-4, US-5 | planned |\n"
TOML = '[US-1]\nstatement = """\nA statement of the first story.\n"""\n\n[US-3]\ntitle = "Third, renamed"\nstatement = "Third."\n'


def old_story(root, sid: str, body: str = BODY, actor: str = "owner", extra: str = "", status: str = "live", crlf: bool = False, amend: str = "") -> str:
    """A story as the old form wrote it: hashed body, the owner's actor; returns its hash."""
    sha = okf.body_sha(body)
    text = f"---\ntype: Story\nid: {sid}\ntitle: t {sid}\nactor: {actor}\ndate: 2026-10-13\n{extra}story_status: {status}\ngoals: [G-1]\nbody_sha: {sha}\n---\n\n{body}{amend}"
    if crlf:
        text = text.replace("\n", "\r\n")
    p = root / f"docs/stories/{sid}-s.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))
    return sha


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("CE_SESSION", "2026-12-22d")
    monkeypatch.setenv("CE_ACTOR", "claude-code/test")
    write(tmp_path, "docs/charter.md", CHARTER)
    write(tmp_path, "docs/criteria.md", CRITERIA)
    build(tmp_path)
    old_story(tmp_path, "US-1", amend="\n## Amendments\n\n- **2026-10-14a (claude-code/test):** a clarification\n")
    old_story(tmp_path, "US-2", crlf=True)
    old_story(tmp_path, "US-3", extra="via: remote-control session x\n")
    old_story(tmp_path, "US-4", status="retired", extra="status: deprecated\n")
    old_story(tmp_path, "US-5", actor="human:morgan")
    write(tmp_path, "ops.jsonl", json.dumps({"at": "2026-12-01T00:00:00Z", "session": "2026-12-01a", "actor": "claude-code/test", "op": "retire", "id": "US-4", "path": "docs/stories/US-4-s.md", "fields": ["story_status", "status", "body"], "mechanical": False}) + "\n")
    (tmp_path / "statements.toml").write_text(TOML, encoding="utf-8")
    return tmp_path


def tree(root, lock: bool = False) -> dict[str, bytes]:
    """Every file; the lock file an apply leaves behind is left out unless ``lock``."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts and (lock or ".context" not in p.parts)}


def run(root, *flags, statements: str = "statements.toml") -> int:
    return mig.main(["--root", str(root), "--statements", str(root / statements), *flags])


@pytest.mark.criterion("AC-289")
def test_the_dry_run_writes_nothing(repo, capsys):
    before = tree(repo, lock=True)
    assert run(repo) == 0
    assert tree(repo, lock=True) == before  # not even a lock file
    out = capsys.readouterr().out
    assert "US-1 -> SAID-1" in out and "statement: written" in out and "US-2 -> SAID-2" in out and "statement: title" in out and "dry run" in out


@pytest.mark.criterion("AC-289")
def test_apply_moves_every_body_under_an_unchanged_hash(repo, capsys):
    hashes = {sid: okf.parse((repo / f"docs/stories/{sid}-s.md").read_text(encoding="utf-8")).get("body_sha") for sid in ("US-1", "US-2", "US-3", "US-4", "US-5")}
    bodies = {sid: okf.parse((repo / f"docs/stories/{sid}-s.md").read_bytes().decode("utf-8")).body for sid in hashes}
    assert run(repo, "--apply") == 0
    capsys.readouterr()
    st = Store(repo)
    for n, sid in enumerate(hashes, 1):
        rec = st.get(f"SAID-{n}")
        assert rec.doc.get("body_sha") == hashes[sid] and rec.doc.body == bodies[sid] and rec.doc.get("migrated_from") == sid
        assert okf.typed_sha(rec.doc.body) == hashes[sid]
        story = st.get(sid).doc
        assert story.get("body_sha") is None and story.get("via") is None and story.get("words") == [f"SAID-{n}"]
        assert str(story.get("actor")) == "agent (claude-code/test)"
    assert b"\r\n" in (next((repo / "docs/words").glob("SAID-2-*.md"))).read_bytes()  # a CRLF record stays CRLF
    assert "remote-control" in next((repo / "docs/words").glob("SAID-3-*.md")).read_text(encoding="utf-8")  # `via` went with the words
    assert "A statement of the first story." in st.get("US-1").doc.body and st.get("US-2").doc.body.strip() == "t US-2"
    assert st.get("US-3").doc.get("title") == "Third, renamed"
    assert st.get("US-4").doc.get("story_status") == "retired" and st.get("US-4").doc.get("status") == "deprecated"
    ops = {op["id"]: op for op in map(json.loads, (repo / "ops.jsonl").read_text(encoding="utf-8").splitlines()) if op["op"] in ("new", "migrate")}
    assert sorted(ops) == [f"SAID-{n}" for n in range(1, 6)] + [f"US-{n}" for n in range(1, 6)]
    assert sorted(ops["US-1"]["fields"]) == ["actor", "body", "body_sha", "words"]  # only what changed
    assert sorted(ops["US-3"]["fields"]) == ["actor", "body", "body_sha", "title", "via", "words"]
    e = Engine(repo)
    assert [f.message for f in e.lint() if "US-" in f.path or "SAID-" in f.path] == []
    assert run(repo, "--apply") == 0 and "nothing to do" in capsys.readouterr().out


@pytest.mark.criterion("AC-289")
def test_a_words_series_that_exists_is_continued(repo):
    body = "an earlier message\n"
    write(repo, "docs/words/SAID-5-m.md", f"---\ntype: Words\nid: SAID-5\ntitle: m\nactor: owner\ndate: 2026-12-01\nbody_sha: {okf.body_sha(body)}\n---\n\n{body}")
    assert run(repo, "--apply") == 0
    assert len(list((repo / "docs/words").glob("SAID-*.md"))) == 6
    assert Store(repo).get("US-1").doc.get("words") == ["SAID-6"]


def hand(root, rel: str, old: str, new: str) -> None:
    p = root / rel
    t = p.read_text(encoding="utf-8")
    assert old in t
    p.write_text(t.replace(old, new, 1), encoding="utf-8")


@pytest.mark.criterion("AC-289")
@pytest.mark.parametrize("what, why", [
    ("unswitched", "the config is not switched"),
    ("agent-story", "an agent's reconstruction is not migrated here"),
    ("corrected", "holds an amendment an operation wrote"),
    ("edited-body", "no longer matches its `body_sha`"),
    ("unknown-id", "names US-99, which is no story"),
    ("empty-statement", "US-5 has an empty statement"),
    ("uncommitted", "uncommitted changes under the stories or words directory"),
])
def test_the_script_refuses_what_it_must_and_writes_nothing(repo, capsys, what, why):
    if what == "unswitched":
        c = wcfg(words="")
        c["guards"].pop("words")
        c["kinds"]["story"]["mode"] = "append-only"
        build(repo, c)
    elif what == "agent-story":
        hand(repo, "docs/stories/US-2-s.md", "actor: owner", "actor: agent (reconstructed from x)")
    elif what == "corrected":
        hand(repo, "docs/stories/US-1-s.md", "a clarification", "corrected: at 3 (+5) inserted \"[abc]\" after \"The\"")
    elif what == "edited-body":
        hand(repo, "docs/stories/US-3-s.md", "And this too.", "And that too.")
    elif what == "unknown-id":
        (repo / "statements.toml").write_text(TOML + '\n[US-99]\nstatement = "x"\n', encoding="utf-8")
    elif what == "empty-statement":
        (repo / "statements.toml").write_text(TOML + '\n[US-5]\nstatement = "  "\n', encoding="utf-8")
    elif what == "uncommitted":
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    before = tree(repo)
    with pytest.raises(SystemExit) as err:
        run(repo, "--apply")
    assert err.value.code == 2 and tree(repo) == before
    assert why in capsys.readouterr().err  # its own refusal, not a later check's


@pytest.mark.criterion("AC-289")
def test_a_copy_whose_hash_is_not_the_storys_is_refused_and_nothing_is_written(repo, monkeypatch, capsys):
    fake = SimpleNamespace(**{k: getattr(okf, k) for k in ("new_document", "typed_sha")}, body_sha=lambda body: "sha256:" + "0" * 64)
    monkeypatch.setattr(mig, "okf", fake)
    before = tree(repo)
    with pytest.raises(SystemExit) as err:
        run(repo, "--apply")
    assert err.value.code == 2 and tree(repo) == before
    assert "is not the story's" in capsys.readouterr().err


@pytest.mark.criterion("AC-289")
def test_a_red_check_after_the_write_exits_1_and_puts_everything_back(repo, monkeypatch, capsys):
    before = tree(repo)
    monkeypatch.setattr(mig.G, "story_fields", lambda e: [Failure("G-I2", "docs/stories/US-1-s.md", "US-1: broken", "fix it")])
    assert run(repo, "--apply") == 1
    out = capsys.readouterr()
    assert "FAILED: docs/stories/US-1-s.md: US-1: broken" in out.err and "stories migrated" not in out.out
    assert tree(repo) == before


@pytest.mark.criterion("AC-289")
def test_the_script_refuses_without_a_session_and_an_actor(repo, monkeypatch):
    monkeypatch.delenv("CE_SESSION")
    with pytest.raises(SystemExit):
        run(repo)


@pytest.mark.criterion("AC-289")
def test_a_write_failing_halfway_leaves_the_tree_unchanged(repo, monkeypatch):
    before = tree(repo)
    real, calls = Store._write, []

    def flaky(self, path, doc):
        calls.append(path)
        if len(calls) == 3:
            raise OSError("disk full")
        return real(self, path, doc)

    monkeypatch.setattr(Store, "_write", flaky)
    with pytest.raises(OSError):
        run(repo, "--apply")
    assert len(calls) == 3
    monkeypatch.setattr(Store, "_write", real)
    assert tree(repo) == before


@pytest.mark.criterion("AC-289")
@pytest.mark.parametrize("nth", [1, 6, 10])
@pytest.mark.parametrize("had_log", [True, False])
def test_an_op_log_failure_puts_the_records_and_the_log_back(repo, monkeypatch, nth, had_log):
    """The ``nth`` op line fails half written; ten are due (five words records, five stories)."""
    if not had_log:
        (repo / "ops.jsonl").unlink()
    before = tree(repo)
    real, calls = Store._log, []

    def flaky(self, *a, **k):
        calls.append(a)
        if len(calls) == nth:
            with open(self.root / self.config.oplog, "a", encoding="utf-8") as f:
                f.write('{"at": "2026-')
            raise OSError("disk full")
        return real(self, *a, **k)

    monkeypatch.setattr(Store, "_log", flaky)
    with pytest.raises(OSError):
        run(repo, "--apply")
    monkeypatch.setattr(Store, "_log", real)
    assert len(calls) == nth and tree(repo) == before and not (repo / "docs/words").exists()
    if had_log:  # without US-4's `retire` line G-I2 is rightly red
        assert run(repo, "--apply") == 0


@pytest.mark.criterion("AC-289")
@pytest.mark.parametrize("op, rid", [("new", "SAID-3"), ("migrate", "US-3")])
def test_a_run_cut_off_before_its_op_lines_is_found_by_the_next(repo, capsys, op, rid):
    assert run(repo, "--apply") == 0
    log = repo / "ops.jsonl"
    keep = [ln for ln in log.read_text(encoding="utf-8").splitlines() if (json.loads(ln)["op"], json.loads(ln)["id"]) != (op, rid)]
    log.write_text("\n".join(keep) + "\n", encoding="utf-8")
    before = tree(repo)
    for flags in ((), ("--apply",)):
        with pytest.raises(SystemExit) as err:
            run(repo, *flags)
        assert err.value.code == 2 and f"an earlier run was cut off: {rid} written with no op line" in capsys.readouterr().err
    assert tree(repo) == before


@pytest.mark.criterion("AC-289")
def test_what_another_session_wrote_before_the_lock_was_ours_is_read(repo, monkeypatch):
    """The other session holds the lock first: it takes SAID-5 and rewrites US-3, and the migration must see both."""
    real, entered = Store._lock, []
    body = "a message\n"

    def waited(self):
        if not entered:
            entered.append(1)
            write(repo, "docs/words/SAID-5-m.md", f"---\ntype: Words\nid: SAID-5\ntitle: m\nactor: owner\ndate: 2026-12-01\nbody_sha: {okf.body_sha(body)}\n---\n\n{body}")
            old_story(repo, "US-3", body="Other words.\n")
        return real(self)

    monkeypatch.setattr(Store, "_lock", waited)
    assert run(repo, "--apply") == 0 and entered
    st = Store(repo)
    assert [st.get(f"US-{n}").doc.get("words") for n in range(1, 6)] == [[f"SAID-{n}"] for n in range(6, 11)]
    assert "Other words." in st.get("SAID-8").doc.body and st.get("SAID-5").doc.body.strip() == body.strip()


@pytest.mark.criterion("AC-289")
def test_the_tracked_statements_file_has_the_sixteen_ids_of_the_plan():
    data = tomllib.loads(STATEMENTS.read_text(encoding="utf-8"))
    assert sorted(data, key=lambda k: int(k.split("-")[1])) == [f"US-{n}" for n in (9, 12, 14, 17, 20, 21, 23, 24, 25, 26, 29, 30, 31, 32, 33, 36)]
    assert all(str(v.get("statement", "")).strip() for v in data.values())
