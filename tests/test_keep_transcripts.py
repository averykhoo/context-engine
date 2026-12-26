"""``init --keep-transcripts`` (CE-382): the one write outside the repo, ``cleanupPeriodDays`` in the
user's Claude Code settings. It happens only on the flag, never shortens, changes no other byte, and
a file it cannot edit safely is left as it is."""

import json
import os
import stat
from pathlib import Path
from types import SimpleNamespace

import pytest

from context_engine import bootstrap as B
from context_engine import ops
from context_engine.cli import main
from context_engine.errors import Refusal
from context_engine.mcp import server

from test_mcp import call, text

pytestmark = pytest.mark.criterion("AC-322")

REPO = Path(__file__).resolve().parents[1]
TASK = {"task": "TK"}
NOT_SET = "does not set cleanupPeriodDays"
ROOT_USER = getattr(os, "geteuid", lambda: 1)() == 0


@pytest.fixture
def home(tmp_path, monkeypatch) -> Path:
    """Claude Code's directory for one test, not yet made."""
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "home"))
    return tmp_path / "home"


@pytest.fixture
def repo_dir(tmp_path) -> Path:
    (tmp_path / "repo").mkdir()
    return tmp_path / "repo"


def settings(home: Path, data: bytes) -> Path:
    home.mkdir(exist_ok=True)
    (home / "settings.json").write_bytes(data)
    return home / "settings.json"


def run(root: Path, keep: str = "", **kw) -> str:
    return B.init(root, TASK, keep_transcripts=keep, **kw)


def names(d: Path) -> list[str]:
    return sorted(p.name for p in d.iterdir())


# -- without the flag -----------------------------------------------------------------------


def test_without_the_flag_nothing_outside_the_repo_is_written(home, repo_dir):
    out = run(repo_dir)
    assert not home.exists()
    assert out.count("transcripts: ") == 1 and NOT_SET in out and "\n" not in out, out
    assert "run init --skip-settings --keep-transcripts month, year or forever" in out
    p = settings(home, b'{"model": "x"}\n')
    before = p.stat().st_mtime_ns
    out = run(repo_dir)
    assert p.read_bytes() == b'{"model": "x"}\n' and p.stat().st_mtime_ns == before and names(home) == ["settings.json"]
    assert NOT_SET in out


def test_the_part_is_silent_when_set_and_in_a_cloud_session(home, repo_dir, monkeypatch):
    p = settings(home, b'{"cleanupPeriodDays": 7}')
    assert "transcripts:" not in run(repo_dir)
    p.write_bytes(b"{broken")
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    assert "transcripts:" not in run(repo_dir)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "false")
    out = run(repo_dir)
    assert "cannot tell how long Claude Code keeps them" in out and p.as_posix() in out, out


# -- the write ------------------------------------------------------------------------------


@pytest.mark.parametrize("keep, days", [("month", 30), ("year", 365), ("forever", 9999)])
def test_each_choice_writes_its_days(home, repo_dir, keep, days):
    out = run(repo_dir, keep)
    p = home / "settings.json"
    assert p.read_bytes() == f'{{\n  "cleanupPeriodDays": {days}\n}}\n'.encode()
    assert names(home) == ["settings.json"], "no temp file left"
    if os.name == "posix":
        assert stat.S_IMODE(p.stat().st_mode) == 0o600
    assert f"transcripts: set cleanupPeriodDays to {days} in {p.as_posix()} (it was not set), for every project on this machine" in out


@pytest.mark.skipif(os.name != "posix", reason="Windows keeps no such mode")
def test_a_new_home_is_the_users_alone(home, repo_dir):
    umask = os.umask(0o022)
    try:
        run(repo_dir, "year")
    finally:
        os.umask(umask)
    assert stat.S_IMODE(home.stat().st_mode) == 0o700


def test_the_home_is_dot_claude_without_the_variable(tmp_path, repo_dir, monkeypatch):
    monkeypatch.delenv("CLAUDE_CONFIG_DIR")
    monkeypatch.setenv("HOME", str(tmp_path / "me"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "me"))
    (tmp_path / "me").mkdir()
    run(repo_dir, "year")
    assert json.loads((tmp_path / "me" / ".claude" / "settings.json").read_bytes()) == {"cleanupPeriodDays": 365}


@pytest.mark.parametrize("old, new", [
    (b'{}\n', b'{\n  "cleanupPeriodDays": 365\n}\n'),
    (b'{ }', b'{\n  "cleanupPeriodDays": 365\n}'),
    (b'{\r\n}\r\n', b'{\r\n  "cleanupPeriodDays": 365\r\n}\r\n'),
    (b' \n', b'{\n  "cleanupPeriodDays": 365\n}\n'),
    (b'\xef\xbb\xbf{\r\n\t"a": {"cleanupPeriodDays": 3, "b":[1, 2]},\r\n\t"c": "\\u00e9 }{"\r\n}\r\n',
     b'\xef\xbb\xbf{\r\n\t"a": {"cleanupPeriodDays": 3, "b":[1, 2]},\r\n\t"c": "\\u00e9 }{",\r\n\t"cleanupPeriodDays": 365\r\n}\r\n'),
    (b'{"a":1}', b'{"a":1, "cleanupPeriodDays": 365}'),
    (b'{"cleanupPeriodDays" : 7 , "z": 1e3}', b'{"cleanupPeriodDays" : 365 , "z": 1e3}'),
    (b'{"a": "x",\n "clean\\u0075pPeriodDays": 7\n}', b'{"a": "x",\n "clean\\u0075pPeriodDays": 365\n}'),
    (b'\n {\n    "q": {}\n}', b'\n {\n    "q": {},\n    "cleanupPeriodDays": 365\n}'),
], ids=["empty", "spaced", "empty-crlf", "blank", "bom-crlf-nested", "one-line", "shorter", "escaped-name", "indented"])
def test_only_the_number_changes(home, repo_dir, old, new):
    p = settings(home, old)
    run(repo_dir, "year")
    assert p.read_bytes() == new
    was = old.decode("utf-8-sig").strip()
    assert json.loads(new.decode("utf-8-sig")) == {**(json.loads(was) if was else {}), "cleanupPeriodDays": 365}


@pytest.mark.parametrize("have, keep", [("9999", "year"), ("30", "month"), ("1e3", "year")])
def test_a_longer_or_equal_value_is_never_shortened(home, repo_dir, have, keep):
    p = settings(home, f'{{"cleanupPeriodDays": {have}}}'.encode())
    out = run(repo_dir, keep)
    assert p.read_bytes() == f'{{"cleanupPeriodDays": {have}}}'.encode()
    assert f"already keeps them {json.loads(have)} days, so --keep-transcripts {keep} ({B.KEEP_DAYS[keep]}) changed nothing" in out


@pytest.mark.skipif(os.name != "posix", reason="Windows keeps no such mode")
def test_the_mode_is_kept(home, repo_dir):
    p = settings(home, b'{"a": 1}')
    p.chmod(0o640)
    run(repo_dir, "year")
    assert stat.S_IMODE(p.stat().st_mode) == 0o640 and b"365" in p.read_bytes()


def test_a_link_is_followed_and_its_target_named(home, repo_dir, tmp_path):
    home.mkdir()
    real = tmp_path / "dotfiles.json"
    real.write_bytes(b'{"a": 1}')
    try:
        (home / "settings.json").symlink_to(real)
    except OSError:
        pytest.skip("cannot make a symlink here")
    out = run(repo_dir, "year")
    assert (home / "settings.json").is_symlink() and json.loads(real.read_bytes())["cleanupPeriodDays"] == 365
    assert f"(a link to {Path(os.path.realpath(real)).as_posix()})" in out, out


# -- a file it cannot use ---------------------------------------------------------------------

BAD = {
    "not-json": (b"{broken", "is not JSON init can edit"),
    "comment": (b'{\n  // mine\n  "a": 1\n}', "is not JSON init can edit"),
    "duplicate": (b'{"a": 1, "a": 2}', "the key 'a' appears twice"),
    "list": (b"[1]", "does not hold a JSON object"),
    "not-utf8": (b'{"a": "\xff"}', "is not UTF-8"),
    "string": (b'{"cleanupPeriodDays": "7"}', 'sets cleanupPeriodDays to "7", which is not'),
    "zero": (b'{"cleanupPeriodDays": 0}', "sets cleanupPeriodDays to 0, which is not"),
    "fraction": (b'{"cleanupPeriodDays": 400.5}', "sets cleanupPeriodDays to 400.5, which is not a whole number of days"),
    "deep": (b'{"a": ' + b"[" * 200_000 + b"]" * 200_000 + b"}", "is not JSON init can edit"),
    "bool": (b'{"cleanupPeriodDays": true}', "sets cleanupPeriodDays to true, which is not"),
    "null": (b'{"cleanupPeriodDays": null}', "sets cleanupPeriodDays to null, which is not"),
    "directory": (None, "is not a regular file"),
    "dangling": (None, "is a link to a file that does not exist"),
    "hard-linked": (b'{"a": 1}', "is hard-linked, and replacing it would split the link"),
}


@pytest.mark.parametrize("case", sorted(BAD))
def test_a_file_it_cannot_use_is_refused_before_any_write(home, repo_dir, tmp_path, case):
    data, phrase = BAD[case]
    home.mkdir()
    p = home / "settings.json"
    if case == "directory":
        p.mkdir()
    elif case == "dangling":
        try:
            p.symlink_to(tmp_path / "gone.json")
        except OSError:
            pytest.skip("cannot make a symlink here")
    else:
        p.write_bytes(data)
        if case == "hard-linked":
            os.link(p, tmp_path / "twin.json")

    out = run(repo_dir, "year", dry_run=True)
    assert phrase in out and "would refuse --keep-transcripts year" in out, out
    with pytest.raises(Refusal) as e:
        run(repo_dir, "year")
    assert phrase in str(e.value) and p.as_posix() in str(e.value) and "init wrote nothing" in str(e.value)
    assert names(repo_dir) == [], "refused before any write"
    assert data is None or p.read_bytes() == data

    out = run(repo_dir)  # without the flag: named where it cannot be read, never touched
    assert (phrase in out) is (case != "hard-linked"), out
    assert data is None or p.read_bytes() == data


def test_read_only_and_another_users_file_are_refused(home, repo_dir, monkeypatch):
    p = settings(home, b'{"a": 1}')
    os.chmod(p, stat.S_IREAD)
    try:
        if ROOT_USER:  # root may write any file: answer from the mode bits, as for a user
            stand_in = SimpleNamespace(**vars(os))
            stand_in.access = lambda f, m, **k: os.access(f, m, **k) and not (m & os.W_OK and not os.stat(f).st_mode & stat.S_IWUSR)
            monkeypatch.setattr(B, "os", stand_in)
        with pytest.raises(Refusal, match="is not writable"):
            run(repo_dir, "year")
    finally:
        os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
    assert p.read_bytes() == b'{"a": 1}' and names(repo_dir) == []
    if not hasattr(os, "geteuid"):
        return  # Windows has no owner id to compare
    stand_in = SimpleNamespace(**vars(os))
    stand_in.geteuid = lambda: p.stat().st_uid + 1
    monkeypatch.setattr(B, "os", stand_in)
    with pytest.raises(Refusal, match="belongs to another user"):
        run(repo_dir, "year")
    assert p.read_bytes() == b'{"a": 1}' and names(repo_dir) == []


def test_a_home_that_cannot_hold_the_file_is_refused(tmp_path, repo_dir, monkeypatch):
    (tmp_path / "flat").write_bytes(b"")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "flat" / "home"))
    with pytest.raises(Refusal, match="which is not a directory"):
        run(repo_dir, "year")
    assert names(repo_dir) == []
    stand_in = SimpleNamespace(**vars(os))
    stand_in.access = lambda f, m, **k: False
    monkeypatch.setattr(B, "os", stand_in)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "shut"))
    with pytest.raises(Refusal, match="is in a directory that is not writable"):
        run(repo_dir, "year")
    assert names(repo_dir) == [] and not (tmp_path / "shut").exists()


def test_a_file_or_home_it_cannot_reach_is_named(home, repo_dir, monkeypatch):
    p = settings(home, b'{"a": 1}')
    real = Path.read_bytes

    def read_bytes(self):
        if self == p:
            raise PermissionError(13, "denied")
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    with pytest.raises(Refusal, match=r"could not be read \(denied\), so it was left untouched"):
        run(repo_dir, "year")
    assert names(repo_dir) == []
    monkeypatch.setattr(Path, "read_bytes", real)

    def no_home():
        raise RuntimeError("no home")

    monkeypatch.setattr(B.C, "claude_home", no_home)
    with pytest.raises(Refusal, match="~/.claude/settings.json could not be found"):
        run(repo_dir, "year")
    assert names(repo_dir) == [] and p.read_bytes() == b'{"a": 1}'
    assert "could not be found (this machine names no home directory)" in run(repo_dir)


# -- the write fails ------------------------------------------------------------------------


def test_a_change_after_the_plan_is_kept(home, repo_dir, monkeypatch):
    p = settings(home, b'{"a": 1}')
    real = B._write

    def write(*a):
        p.write_bytes(b'{"a": 2}')
        real(*a)

    monkeypatch.setattr(B, "_write", write)
    with pytest.raises(Refusal) as e:
        run(repo_dir, "year")
    assert p.read_bytes() == b'{"a": 2}' and names(home) == ["settings.json"]
    assert "changed while init ran, so cleanupPeriodDays was not set" in str(e.value)
    assert "CLAUDE.md" in e.value.remedy and "init --skip-settings --keep-transcripts year" in e.value.remedy


def test_a_file_made_after_the_plan_is_kept(home, repo_dir, monkeypatch):
    real = B._write

    def write(*a):
        settings(home, b'{"model": "x"}')
        real(*a)

    monkeypatch.setattr(B, "_write", write)
    with pytest.raises(Refusal, match="changed while init ran, so cleanupPeriodDays was not set"):
        run(repo_dir, "year")
    assert (home / "settings.json").read_bytes() == b'{"model": "x"}' and names(home) == ["settings.json"]


def test_a_failed_replace_leaves_the_file(home, repo_dir, monkeypatch):
    p = settings(home, b'{"a": 1}')

    def replace(src, dst):
        if Path(dst).name == "settings.json":
            raise PermissionError(13, "held open")
        os.replace(src, dst)

    stand_in = SimpleNamespace(**vars(os))
    stand_in.replace = replace
    monkeypatch.setattr(B, "os", stand_in)
    with pytest.raises(Refusal, match=r"could not be replaced \(held open\), so cleanupPeriodDays was not set"):
        run(repo_dir, "year")
    assert p.read_bytes() == b'{"a": 1}' and names(home) == ["settings.json"]


def test_a_dry_run_writes_nothing(home, repo_dir):
    out = run(repo_dir, "year", dry_run=True)
    assert "would set cleanupPeriodDays to 365" in out and not home.exists() and names(repo_dir) == []
    assert "then pass init --keep-transcripts" in run(repo_dir, dry_run=True)


# -- the routes in ----------------------------------------------------------------------------


def test_a_repo_already_set_up_takes_the_flag(home, repo_dir):
    run(repo_dir)
    (repo_dir / B.SETTINGS).write_bytes(b'{"permissions": {}}')  # the owner's, without the hook
    out = run(repo_dir, "year", skip_settings=True)
    assert out.startswith("init: created 0"), out
    assert json.loads((home / "settings.json").read_bytes()) == {"cleanupPeriodDays": 365}
    assert (repo_dir / B.SETTINGS).read_bytes() == b'{"permissions": {}}'


def test_a_wrong_word_is_refused_by_cli_and_mcp(home, repo_dir, capsys):
    assert main(["--root", str(repo_dir), "init", "--prefix", "task=TK", "--keep-transcripts", "week"]) == 2
    said = "--keep-transcripts takes month, year or forever, not 'week'"
    assert said in "".join(capsys.readouterr())
    out = call(server(repo_dir), "init", {"prefix": TASK, "keep_transcripts": "week"})
    assert said in text(out), text(out)
    assert not home.exists() and not (repo_dir / "context.toml").exists()


def test_the_mcp_tool_writes_outside_only_with_the_argument(home, repo_dir):
    srv = server(repo_dir)
    call(srv, "init", {"prefix": TASK})
    assert (repo_dir / "context.toml").is_file() and not home.exists()
    call(srv, "init", {"skip_settings": True, "keep_transcripts": "year"})
    assert json.loads((home / "settings.json").read_bytes()) == {"cleanupPeriodDays": 365}
    assert "keep_transcripts" in ops.OPS["init"].fn.__doc__


def test_the_docs_name_the_question(home, repo_dir):
    """Wherever an agent is told to ask, the warnings are beside the question; the section init
    cites exists."""
    kit = (B.KIT / "README.md").read_text(encoding="utf-8")
    heading = "Keep transcripts longer"
    assert f"\n## {heading}\n" in kit and f"kit README § {heading}" in run(repo_dir)
    section = kit.split(f"\n## {heading}\n")[1].split("\n## ")[0]
    rows = (REPO / "docs" / "runbooks" / "procedures.md").read_text(encoding="utf-8")
    row = next(ln for ln in rows.splitlines() if "how long Claude Code keeps its transcripts" in ln)
    skills = [(REPO / "plugin" / "skills" / s / "SKILL.md").read_text(encoding="utf-8") for s in ("bootstrap", "adopt")]
    by_hand = (REPO / "docs" / "runbooks" / "manual-mode" / "init.md").read_text(encoding="utf-8")
    step = by_hand.split("\n7. How long Claude Code keeps transcripts")[1].split("\n\n")[0]
    for where in (section, row, step, *skills):
        flat = " ".join(where.split())
        for words in ("plain text", "secrets", "every project", "file history", "orphaned worktrees", "cloud session"):
            assert words in flat, (words, flat[:80])
