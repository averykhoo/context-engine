"""Reconciling foreign commits (FRAMEWORK §6.10 item 2, CE-65): the baseline is the newest
``start head`` another session recorded, so another live session's milestone, which commits the
ledger, never moves it past a foreign commit no session has reconciled."""

from __future__ import annotations

import subprocess

import pytest

from context_engine import ledger as L
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import _pause_record, _toml, sign_commits
from test_working import ACTOR, CONFIG, LEDGER, NOTE, TODAY, receipts


def git(root, *args):
    p = subprocess.run(["git", "-c", "user.name=Agent", "-c", "user.email=agent@example.com", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


def commit(root, title, *, session=None, author=None, body="", paths=(".",)):
    msg = title + (f"\n\n{body}" if body else "") + (f"\n\nSession: {session}" if session else "")
    # always a name: git on Linux has no fallback when the account has none (CE-67 divergence)
    who = ["-c", f"user.name={author or 'x'}"]
    git(root, "add", "--", *paths)
    subprocess.run(["git", "-c", "user.email=x@example.com", *who, "commit", "-q", "--allow-empty", "-m", msg], cwd=root, check=True, capture_output=True)
    return git(root, "rev-parse", "HEAD")


def human(root, name, title):
    (root / name).write_text(title + "\n", encoding="utf-8")
    return commit(root, title, author="Human", paths=(name,))


@pytest.fixture
def eng(tmp_path):
    (tmp_path / "context.toml").write_text(_toml(CONFIG), encoding="utf-8")
    (tmp_path / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "core.autocrlf", "false")
    commit(tmp_path, "founding", session="2026-10-07b")
    return Engine(tmp_path, today=lambda: TODAY)


def found(eng, key):
    return [sha for sha, _, _ in L.foreign_commits(eng.root, eng.read_ledger(), key, "ledger.md")]


def test_start_records_head_and_close_and_pause_keep_it(eng):
    head = git(eng.root, "rev-parse", "HEAD")
    a, b = eng.session_start(actor=ACTOR), eng.session_start(actor=ACTOR)
    assert eng.read_ledger().get(a).field(L.START_HEAD) == head
    eng.session_close(a, actor=ACTOR, rows="none", summary=["did things"], receipts=receipts())
    _pause_record(eng, b)
    eng.session_pause(b, actor=ACTOR, rows="none", deferred="the gate")
    led = eng.read_ledger()
    assert (led.get(a).kind, led.get(a).field(L.START_HEAD)) == ("close", head)
    assert (led.get(b).kind, led.get(b).field(L.START_HEAD)) == ("pause", head)


def test_outside_git_the_stub_has_no_start_head(tmp_path):
    (tmp_path / "context.toml").write_text(_toml(CONFIG), encoding="utf-8")
    (tmp_path / "ledger.md").write_text(LEDGER, encoding="utf-8")
    e = Engine(tmp_path, today=lambda: TODAY)
    key = e.session_start(actor=ACTOR)
    assert e.read_ledger().get(key).field(L.START_HEAD) is None


def test_another_sessions_milestone_does_not_hide_an_earlier_foreign_commit(eng):
    """Session A opens; a human commits H; A's milestone commits the ledger (M); B opens. The old
    baseline (the newest ledger commit B did not make) is M, past H, so H was never reconciled."""
    a = eng.session_start(actor=ACTOR)
    assert found(eng, a) == []  # A reconciles at its start: nothing yet
    h = human(eng.root, "notes.txt", "a hand edit")
    commit(eng.root, "CE-1: a milestone", session=a)
    b = eng.session_start(actor=ACTOR)
    assert found(eng, b) == [h]


def foreign_entry(eng, key, sha, by):
    """A ``kind: foreign`` entry naming ``sha``, written by hand as the runbook says."""
    led = eng.read_ledger()
    led.entries.insert(0, L.Entry(key, "foreign", f"## {key} · kind: foreign\n\n- **commits:** {sha[:7]} Human: a hand edit\n- **reconciled by:** {by}\n"))
    (eng.root / "ledger.md").write_bytes(led.render().encode("utf-8"))  # write_text would add a CR on Windows


def test_sessions_opened_at_the_same_head_split_the_work_once(eng):
    """B and C open at the same HEAD after a human commit H: it is B's to reconcile (the earlier
    key), not C's, and not nobody's (each counting the other's start head as reconciled)."""
    eng.session_start(actor=ACTOR)
    h = human(eng.root, "notes.txt", "a hand edit")
    b = eng.session_start(actor=ACTOR)
    c = eng.session_start(actor=ACTOR)
    assert found(eng, b) == [h]
    assert found(eng, c) == []


def test_a_commit_belongs_to_the_first_session_whose_start_head_reaches_it(eng):
    """A opens; a human commits H; B opens. Both reconcile before either writes an entry: H is
    B's (the first start head at or after it), and A's range ends at A's own start head."""
    a = eng.session_start(actor=ACTOR)
    h = human(eng.root, "notes.txt", "a hand edit")
    b = eng.session_start(actor=ACTOR)
    assert found(eng, a) == []
    assert found(eng, b) == [h]


def test_a_commit_after_the_newest_start_head_is_the_next_sessions(eng):
    """A and B open; then a human commits H. Neither range reaches H; C, opened after it, has it.
    A `kind: foreign` entry already naming a commit leaves it out."""
    a = eng.session_start(actor=ACTOR)
    b = eng.session_start(actor=ACTOR)
    h = human(eng.root, "notes.txt", "a hand edit")
    assert found(eng, a) == found(eng, b) == []
    c = eng.session_start(actor=ACTOR)
    assert found(eng, c) == [h]
    foreign_entry(eng, "2026-10-08z", h, c)
    assert found(eng, c) == []  # named already
    commit(eng.root, "CE-2: B's milestone", session=b)
    h2 = human(eng.root, "more.txt", "another hand edit")
    commit(eng.root, "CE-3: A's milestone", session=a)
    d = eng.session_start(actor=ACTOR)
    assert found(eng, d) == [h2]  # several sessions open at once: H2 is found, H is not again


def test_a_session_line_outside_the_trailer_paragraph_is_an_agents(eng):
    eng.session_start(actor=ACTOR)
    commit(eng.root, "an older layout", body="Session: 2026-10-07b\n\nCo-Authored-By: X <x@example.com>")
    h = human(eng.root, "notes.txt", "a hand edit")
    b = eng.session_start(actor=ACTOR)
    assert found(eng, b) == [h]


def test_before_any_start_head_the_older_rule_is_the_fallback(eng):
    """A ledger written before CE-65 records no start head: the baseline is then the newest
    commit touching the ledger that this session did not make."""
    h = human(eng.root, "notes.txt", "a hand edit")
    assert found(eng, None) == [h]
    (eng.root / "ledger.md").write_text(LEDGER + "\n", encoding="utf-8")
    commit(eng.root, "CE-1: ledger", session="2026-10-07b", paths=("ledger.md",))
    assert found(eng, None) == []


def test_the_fallback_skips_this_sessions_own_ledger_commits(eng):
    """With no start head anywhere, this session's own ledger commit is not the baseline: a
    human commit before it is still found."""
    h = human(eng.root, "notes.txt", "a hand edit")
    (eng.root / "ledger.md").write_text(LEDGER + "\n", encoding="utf-8")
    commit(eng.root, "CE-1: my milestone", session="2026-10-08a", paths=("ledger.md",))
    assert found(eng, "2026-10-08a") == [h]


def test_a_start_head_no_longer_in_the_history_is_dropped(eng):
    """B's start head was rebased away: it is dropped, and the baseline is A's."""
    a = eng.session_start(actor=ACTOR)
    h = human(eng.root, "notes.txt", "a hand edit")
    b = eng.session_start(actor=ACTOR)
    git(eng.root, "commit", "--amend", "-q", "-m", "a hand edit, reworded")  # B's start head leaves the history
    h_new = git(eng.root, "rev-parse", "HEAD")
    c = eng.session_start(actor=ACTOR)
    assert L.foreign_baseline(eng.root, eng.read_ledger(), c, "ledger.md") == git(eng.root, "rev-parse", "HEAD~1")
    assert found(eng, c) == [h_new] and h_new != h
    git(eng.root, "commit", "--amend", "-q", "-m", "a hand edit, reworded again")  # now C's own start head goes
    assert found(eng, c) == [git(eng.root, "rev-parse", "HEAD")]  # its range runs to HEAD instead
    assert a and b


# -- hk reconcile writes the entry (CE-322) ---------------------------------------------


def reconcile(eng, key, *shas, **kw):
    return eng.hk_reconcile(list(shas), session=key, actor=ACTOR, **kw)


def short(eng, sha):
    return git(eng.root, "rev-parse", "--short", sha)


def two_human_commits(eng):
    eng.session_start(actor=ACTOR)
    h1 = human(eng.root, "notes.txt", "a hand edit")
    h2 = human(eng.root, "more.txt", "another hand edit")
    return h1, h2, eng.session_start(actor=ACTOR)


@pytest.mark.criterion("AC-305")
def test_reconcile_writes_one_entry_for_every_foreign_commit(eng):
    h1, h2, key = two_human_commits(eng)
    assert "## Foreign commits to reconcile" in eng.orient(key)
    newest = max(eng.read_ledger().keys(), key=lambda k: (k[:10], len(k), k))
    out = reconcile(eng, key)
    led = eng.read_ledger()
    entry = led.entries[0]
    assert entry.kind == "foreign" and out.startswith(f"{entry.key}: foreign entry for 2 commits")
    assert entry.text == (f"## {entry.key} · kind: foreign\n\n"
                          + L.bullet("commits", f"{short(eng, h1)} Human: `a hand edit`; {short(eng, h2)} Human: `another hand edit`")
                          + f"- **reconciled by:** {key}\n")
    assert (entry.key[:10], len(entry.key)) == (newest[:10], len(newest)) and entry.key > newest and entry.key != key
    assert found(eng, key) == []
    assert "## Foreign commits to reconcile" not in eng.orient(key)
    assert eng.session_start(actor=ACTOR) > entry.key
    line = [x for x in (eng.root / eng.store.config.oplog).read_text(encoding="utf-8").splitlines() if '"hk.reconcile"' in x]
    assert len(line) == 1 and '"mechanical": true' in line[0]
    assert not [f for f in eng.lint() if f.guard in ("G-W9", "G-D3", "G-D1", "G-D5", "G-D8")], eng.lint()
    before = (eng.root / "ledger.md").read_bytes()
    assert reconcile(eng, key) == "no foreign commits to reconcile"
    assert (eng.root / "ledger.md").read_bytes() == before


@pytest.mark.criterion("AC-305")
def test_reconcile_takes_the_named_commits_and_refuses_the_others(eng):
    h1, h2, key = two_human_commits(eng)
    agents = commit(eng.root, "CE-1: a milestone", session=key)
    before = (eng.root / "ledger.md").read_bytes()
    for bad in ("0123456789", agents, h1[:6], "not-a-hash"):
        with pytest.raises(Refusal, match="is no foreign commit this session owes"):
            reconcile(eng, key, h1, bad)
    with pytest.raises(Refusal, match="says what one commit changed"):
        reconcile(eng, key, text="both of them")
    assert (eng.root / "ledger.md").read_bytes() == before
    reconcile(eng, key, h2[:12])
    assert found(eng, key) == [h1]


@pytest.mark.criterion("AC-305")
def test_reconcile_takes_an_abandoned_sessions_commits(eng):
    eng.session_start(actor=ACTOR)
    h = human(eng.root, "notes.txt", "a hand edit")
    dead = eng.session_start(actor=ACTOR)
    eng.session_abandon(dead, session=eng.session_start(actor=ACTOR), actor=ACTOR, force=True)
    key = eng.session_start(actor=ACTOR)
    assert found(eng, key) == []
    reconcile(eng, key)
    assert short(eng, h) in eng.read_ledger().entries[0].field("commits")


@pytest.mark.criterion("AC-305")
def test_reconcile_quotes_a_subject_and_checks_the_ids_of_a_text(eng):
    eng.session_start(actor=ACTOR)
    h = human(eng.root, "notes.txt", "port the other repo's CE-9999 change, which needs a `flag` and a much longer line than one")
    key = eng.session_start(actor=ACTOR)
    with pytest.raises(Refusal, match="CE-9999"):
        reconcile(eng, key, text="ports CE-9999")
    assert found(eng, key) == [h]
    reconcile(eng, key)
    said = eng.read_ledger().entries[0].field("commits")
    assert "`port the other repo's CE-9999 change, which needs a 'flag' and a much longer line than one`" in said
    assert not [f for f in eng.lint() if f.guard == "G-D3"], eng.lint()


@pytest.mark.criterion("AC-305")
def test_reconcile_writes_a_hash_the_ledger_can_read_back_where_git_abbreviates_shorter(eng):
    h1, h2, key = two_human_commits(eng)
    git(eng.root, "config", "core.abbrev", "5")
    reconcile(eng, key)
    said = eng.read_ledger().entries[0].field("commits")
    assert L.SHA_RE.findall(said) == [h1[:7], h2[:7]], said
    assert found(eng, key) == [] and reconcile(eng, key) == "no foreign commits to reconcile"


def test_reconcile_writes_a_given_text_unquoted(eng):
    eng.session_start(actor=ACTOR)
    human(eng.root, "notes.txt", "wip")
    key = eng.session_start(actor=ACTOR)
    reconcile(eng, key, text="rewrote the notes\nby hand")
    assert eng.read_ledger().entries[0].field("commits").endswith(" Human: rewrote the notes by hand")


@pytest.mark.criterion("AC-305")
def test_reconcile_never_names_a_commit_another_session_just_named(eng, monkeypatch):
    """The find is a read; the ledger is read again under the lock before the entry is written."""
    h1, h2, key = two_human_commits(eng)
    stale = eng._foreign_found(key)
    reconcile(eng, key, h1)
    monkeypatch.setattr(eng, "_foreign_found", lambda session: stale)
    reconcile(eng, key)
    named = [e.field("commits") for e in eng.read_ledger().entries if e.kind == "foreign"]
    assert sum(short(eng, h1) in x for x in named) == 1 and sum(short(eng, h2) in x for x in named) == 1


@pytest.mark.criterion("AC-307")
def test_reconcile_refuses_a_text_citing_a_scratch_file(eng):
    eng.session_start(actor=ACTOR)
    h = human(eng.root, "notes.txt", "wip")
    key = eng.session_start(actor=ACTOR)
    with pytest.raises(Refusal, match="cites a scratch file"):
        reconcile(eng, key, text="see .scratch/a/notes.md")
    assert found(eng, key) == [h]


# -- a commit's text is read whatever it holds (CE-383) -------------------------------------------


def test_a_commit_may_hold_any_byte_and_is_still_read_whole(eng):
    """A separator byte in a name, a subject or a body neither hides a commit nor makes an agent's foreign."""
    root, key = eng.root, eng.session_start(actor=ACTOR)
    git(root, "add", ".")
    commit(root, "bookkeeping", session=key)
    one = commit(root, "odd\x1fsub\x1eject", author="Hu\x1fman", body="a\x1eb\x1fc")
    commit(root, "ours\x1f", session=key, body="cut\x1ehere\x1f")
    tree = git(root, "rev-parse", "HEAD^{tree}")
    raw = f"tree {tree}\nparent {git(root, 'rev-parse', 'HEAD')}\nauthor M <m@x> 1 +0000\ncommitter M <m@x> 1 +0000\n\n".encode() + b"caf\xe9\n"
    made = subprocess.run(["git", "hash-object", "-t", "commit", "-w", "--stdin"], cwd=root, input=raw, capture_output=True, check=True)
    two = made.stdout.decode().strip()
    git(root, "update-ref", "HEAD", two)
    nxt = eng.session_start(actor=ACTOR)
    assert L.foreign_commits(root, eng.read_ledger(), nxt, "ledger.md") == [(one, "Hu man", "odd sub ject"), (two, "M", "caf\ufffd")]


def test_a_signed_commit_is_read_without_its_check(eng, tmp_path_factory):
    root = eng.root
    eng.session_start(actor=ACTOR)
    sign_commits(root, tmp_path_factory.mktemp("gpg") / "gpg")
    sha = human(root, "a.txt", "by hand")
    nxt = eng.session_start(actor=ACTOR)
    assert L.foreign_commits(root, eng.read_ledger(), nxt, "ledger.md") == [(sha, "Human", "by hand")]
