"""The git recipe of procedures.md § Rollback and close (FRAMEWORK §6.13, US-13, CE-18).

The section is prose, but it makes claims about git that a rollback in a shared checkout leans
on: that the trailer query finds only the session's own commits, that a restore by path leaves
another writer's staged change in the index, that the same restore deletes a file the session
created, which then commits by path, and that a reversed hunk is checked before it is applied, a disjoint one
going through and an overlapping one refused with the file untouched, that another writer's untracked file
is seen before a restore writes over it, that a hunk is put back forward, and that what a crash left
half undone can be told (CE-393). Each claim is run here in
a temporary repo, by the very command text the runbook gives (the constants below, which
``test_the_runbook_gives_the_commands_these_tests_run`` finds in the section), with
`core.autocrlf` off and on (Git for Windows turns it on, and a patch is made against the
repo's LF form)."""

from __future__ import annotations

import re
import shlex
import subprocess
from pathlib import Path

import pytest

from test_runbook import PROCEDURES, h2_sections, table_rows

SECTION = "Rollback and close (§6.13)"
A, B = "2026-01-01a", "2026-01-01b"  # the session rolling back, and another writer

# The runbook's command forms, word for word (placeholders as the section writes them).
FIND = "git log -F --grep=\"Session: <key>\" --format='%h %(trailers:key=Session,valueonly,separator=%x2C)' HEAD"
TOUCHED = "git log --format='%h %(trailers:key=Session,valueonly)' <first>^..HEAD -- <path>"
RESTORE = "git restore --source=<first>^ --worktree -- <path>"
CREATED = "git cat-file -e <first>^:<path>"
PATCH = "git diff --binary <c>^ <c> -- <path> > <patch>"
CHECK = "git apply -R --check <patch>"
APPLY = "git apply -R <patch>"
BACK_TO_HEAD = "git restore --source=HEAD --worktree -- <path>"
RENAMES = "git diff -M --name-status <c>^ <c>"
PUSHED = "git branch -r --contains <c>"
TAGGED = "git tag --contains <c>"
CLEAN = "git diff --quiet HEAD -- <path>"
UNTRACKED = "git status --porcelain --ignored -- <path>"
CHECK_FORWARD = "git apply --check <patch>"
APPLY_FORWARD = "git apply <patch>"
WORKING = "git hash-object <path>"
AT_FIRST = "git rev-parse <first>^:<path>"
AT_HEAD = "git rev-parse HEAD:<path>"
IN_HEAD = "git cat-file -e HEAD:<path>"
RECIPE = (FIND, TOUCHED, RESTORE, CREATED, PATCH, CHECK, APPLY, BACK_TO_HEAD, RENAMES, PUSHED, TAGGED, CLEAN,
          UNTRACKED, CHECK_FORWARD, APPLY_FORWARD, WORKING, AT_FIRST, AT_HEAD, IN_HEAD)
# What no step's Engine or By hand cell may hold (the section's prose may forbid them by name).
FORBIDDEN = ("git stash", "git reset", "git clean", "git revert", "git checkout", "add -A", "--3way")


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    assert not check or p.returncode == 0, f"git {' '.join(args)}: {p.stderr}"
    return p


def run(repo: Path, form: str, **subs: str) -> subprocess.CompletedProcess:
    """Run one of the runbook's command forms, its `<name>`s filled in; `> <file>` redirects."""
    for name, value in subs.items():
        form = form.replace(f"<{name}>", value)
    assert "<" not in form.replace("> ", ""), f"a placeholder left in {form!r}"
    cmd, _, out = form.partition(" > ")
    argv = shlex.split(cmd)
    assert argv[0] == "git"
    p = subprocess.run(["git", "-C", str(repo), *argv[1:]], capture_output=True)
    if out:
        assert p.returncode == 0, p.stderr
        Path(out).write_bytes(p.stdout)
    return p


class Repo:
    def __init__(self, root: Path, crlf: bool):
        self.root, self.crlf = root, crlf
        self.eol = "\r\n" if crlf else "\n"

    def write(self, rel: str, lines: list[str]) -> None:
        """Write a file as an editor on this checkout would: CRLF where autocrlf is on."""
        (self.root / rel).write_bytes(self.eol.join(lines + [""]).encode())

    def lines(self, rel: str) -> list[str]:
        return (self.root / rel).read_bytes().decode().replace("\r\n", "\n").splitlines()

    def commit(self, message: str, *paths: str) -> str:
        git(self.root, "add", "--", *paths)
        git(self.root, "commit", "-q", "-m", message, "--", *paths)
        return git(self.root, "rev-parse", "--short", "HEAD").stdout.strip()

    def staged(self) -> list[str]:
        return git(self.root, "diff", "--cached", "--name-only").stdout.split()


BASE = [f"line {i}" for i in range(1, 31)]  # far enough apart that lines 2, 15 and 28 are three hunks


def shared(**changed: str) -> list[str]:
    out = list(BASE)
    for at, text in changed.items():
        out[int(at[1:]) - 1] = text
    return out


@pytest.fixture(params=[False, True], ids=["lf", "autocrlf"])
def repo(request, tmp_path) -> Repo:
    """Two writers in one checkout. Session A (the one rolling back) changes a.txt, creates
    new.txt and changes shared.txt at lines 2 and 15; session B then changes shared.txt at line
    28, makes a commit whose body (not its trailers) mentions A's key, and leaves keep.txt staged."""
    r = Repo(tmp_path / "repo", request.param)
    r.root.mkdir()
    git(r.root, "init", "-q", "-b", "main")
    git(r.root, "config", "user.email", "t@example.com")
    git(r.root, "config", "user.name", "t")
    git(r.root, "config", "core.autocrlf", "true" if r.crlf else "false")
    r.write("a.txt", ["1", "2", "3"])
    r.write("shared.txt", BASE)
    r.write("keep.txt", ["k"])
    r.write("other.txt", ["o"])
    r.c0 = r.commit("base", "a.txt", "shared.txt", "keep.txt", "other.txt")
    r.write("a.txt", ["1", "A", "3"])
    r.write("new.txt", ["new"])
    r.write("shared.txt", shared(L2="line 2 by A", L15="line 15 by A"))
    r.c1 = r.commit(f"work\n\nSession: {A}", "a.txt", "new.txt", "shared.txt")
    r.write("shared.txt", shared(L2="line 2 by A", L15="line 15 by A", L28="line 28 by B"))
    r.c2 = r.commit(f"theirs\n\nSession: {B}", "shared.txt")
    r.write("other.txt", ["o", "by B"])
    r.mention = r.commit(f"note\n\nSession: {A} was asked about this.\n\nSession: {B}", "other.txt")
    r.write("other.txt", ["o", "by B", "by A"])
    r.c3 = r.commit(f"more\n\nSession: {A}\nCo-Authored-By: t <t@example.com>", "other.txt")
    r.write("keep.txt", ["k", "staged by B"])
    git(r.root, "add", "keep.txt")
    return r


def session_commits(r: Repo, key: str) -> list[str]:
    """Step 1: the --grep hits, kept only where the trailer list holds the key."""
    rows = run(r.root, FIND, key=key).stdout.decode().splitlines()
    return [sha for sha, _, keys in (row.partition(" ") for row in rows) if key in keys.split(",")]


def test_the_trailer_finds_only_the_sessions_own_commits(repo):
    hits = run(repo.root, FIND, key=A).stdout.decode().split("\n")
    assert any(h.startswith(repo.mention) for h in hits), "the --grep alone hits the commit that only mentions the key"
    assert session_commits(repo, A) == [repo.c3, repo.c1]


def test_the_touched_query_tells_a_restore_from_a_revert_by_hunk(repo):
    def rows(path: str) -> list[tuple[str, str]]:
        out = run(repo.root, TOUCHED, first=repo.c1, path=path).stdout.decode().split("\n")
        return [tuple(ln.split(" ", 1)) for ln in out if ln]

    assert rows("a.txt") == [(repo.c1, A)]  # every row the key: restore it
    assert rows("shared.txt") == [(repo.c2, B), (repo.c1, A)]  # another writer's row: revert by hunk


def test_a_restore_by_path_leaves_the_index_as_other_writers_staged_it(repo):
    assert repo.staged() == ["keep.txt"]
    p = run(repo.root, RESTORE, first=repo.c1, path="a.txt")
    assert p.returncode == 0, p.stderr
    assert repo.lines("a.txt") == ["1", "2", "3"]
    assert repo.staged() == ["keep.txt"], "the restore wrote the index"
    assert repo.lines("keep.txt") == ["k", "staged by B"]


def test_a_file_the_session_created_is_deleted_and_committed_by_path(repo):
    assert run(repo.root, CREATED, first=repo.c1, path="new.txt").returncode != 0, "new.txt was in c1's parent"
    assert run(repo.root, CREATED, first=repo.c1, path="a.txt").returncode == 0
    p = run(repo.root, RESTORE, first=repo.c1, path="new.txt")
    assert p.returncode == 0, p.stderr
    assert not (repo.root / "new.txt").exists(), "the restore left a file its source does not have"
    assert repo.staged() == ["keep.txt"], "the restore staged the delete"
    git(repo.root, "commit", "-q", "-o", "-m", f"Roll back session {A}", "--", "new.txt")
    assert "new.txt" not in git(repo.root, "ls-tree", "--name-only", "HEAD").stdout.split()
    assert git(repo.root, "show", "--name-only", "--format=", "HEAD").stdout.split() == ["new.txt"]
    assert repo.staged() == ["keep.txt"], "the other writer's staged change was committed or dropped"


def test_a_disjoint_hunk_reverts_and_leaves_the_other_writers_line(repo, tmp_path):
    patch = (tmp_path / "c1.patch").as_posix()  # shlex reads a backslash as an escape
    run(repo.root, PATCH, c=repo.c1, path="shared.txt", patch=patch)
    p = run(repo.root, CHECK, patch=patch)
    assert p.returncode == 0, p.stderr
    assert run(repo.root, APPLY, patch=patch).returncode == 0
    assert repo.lines("shared.txt") == shared(L28="line 28 by B")
    assert repo.staged() == ["keep.txt"]


def test_an_overlapping_hunk_is_refused_and_the_file_is_left_untouched(repo, tmp_path):
    repo.write("shared.txt", shared(L2="line 2 by B", L15="line 15 by A", L28="line 28 by B"))
    repo.commit(f"B again\n\nSession: {B}", "shared.txt")
    before = (repo.root / "shared.txt").read_bytes()
    patch = (tmp_path / "c1.patch").as_posix()  # shlex reads a backslash as an escape
    run(repo.root, PATCH, c=repo.c1, path="shared.txt", patch=patch)
    p = run(repo.root, CHECK, patch=patch)
    assert p.returncode != 0, "a reversed hunk over another writer's line applied"
    assert (repo.root / "shared.txt").read_bytes() == before, "a refused check changed the file (line 15's hunk went through alone)"
    assert b"patch does not apply" in p.stderr, p.stderr  # refused for the overlap, not for a patch it could not read
    assert sorted(p.name for p in repo.root.iterdir()) == [".git", "a.txt", "keep.txt", "new.txt", "other.txt", "shared.txt"]
    assert run(repo.root, BACK_TO_HEAD, path="shared.txt").returncode == 0
    assert (repo.root / "shared.txt").read_bytes() == before


def _section() -> str:
    return h2_sections(PROCEDURES)[SECTION]


def test_the_runbook_gives_the_commands_these_tests_run():
    flat = " ".join(_section().split())
    missing = [form for form in RECIPE if form not in flat]
    assert missing == [], f"procedures.md § {SECTION} no longer gives {missing}: change the tests with it"


def test_no_step_of_the_rollback_runs_a_command_the_shared_tree_forbids():
    rows = table_rows(_section())
    assert [r[0] for r in rows] == ["0", "8", *"1234567"], [r[0] for r in rows]
    bad = [(r[0], f) for r in rows for cell in (r[2], r[3]) for f in FORBIDDEN if re.search(re.escape(f), cell)]
    assert bad == [], f"a step of § {SECTION} runs what FRAMEWORK §6.13 forbids: {bad}"


def _rename(repo: Repo) -> str:
    """A commit of the session's that renames a.txt to b.txt."""
    git(repo.root, "mv", "a.txt", "b.txt")
    git(repo.root, "commit", "-q", "-m", f"rename\n\nSession: {A}", "--", "a.txt", "b.txt")
    return git(repo.root, "rev-parse", "--short", "HEAD").stdout.strip()


@pytest.mark.criterion("AC-321")
def test_a_rename_reads_as_one_row_with_both_paths(repo):
    c = _rename(repo)
    rows = [ln.split("\t") for ln in run(repo.root, RENAMES, c=c).stdout.decode().splitlines()]
    assert [(r[0][0], r[1:]) for r in rows] == [("R", ["a.txt", "b.txt"])]


@pytest.mark.criterion("AC-321")
def test_restoring_both_paths_of_a_rename_brings_the_old_file_back(repo):
    c = _rename(repo)
    for path in ("a.txt", "b.txt"):
        p = run(repo.root, RESTORE, first=c, path=path)
        assert p.returncode == 0, p.stderr
    assert repo.lines("a.txt") == ["1", "A", "3"] and not (repo.root / "b.txt").exists()
    assert repo.staged() == ["keep.txt"]


@pytest.mark.criterion("AC-321")
def test_a_commit_is_marked_pushed_or_tagged_only_where_a_remote_or_tag_holds_it(repo, tmp_path):
    git(tmp_path, "init", "-q", "--bare", "remote.git")
    git(repo.root, "remote", "add", "origin", str(tmp_path / "remote.git"))
    git(repo.root, "push", "-q", "origin", f"{repo.c1}:refs/heads/main")
    git(repo.root, "tag", "v1", repo.c1)
    assert "origin/main" in run(repo.root, PUSHED, c=repo.c1).stdout.decode()
    assert run(repo.root, TAGGED, c=repo.c1).stdout.decode().split() == ["v1"]
    assert run(repo.root, PUSHED, c=repo.c3).stdout.decode() == ""
    assert run(repo.root, TAGGED, c=repo.c3).stdout.decode() == ""


@pytest.mark.criterion("AC-321")
def test_the_rollback_undoes_files_then_runs_the_gate_then_undoes_records():
    rows = {r[0]: " | ".join(r) for r in table_rows(_section())}
    for step, needle in (("2", "context-engine baton add"), ("3", RESTORE), ("4", "context-engine gate run"),
                         ("5", "context-engine task reopen"), ("7", "context-engine baton done")):
        assert needle in rows[step], (step, needle)


@pytest.mark.criterion("AC-321")
def test_framework_6_13_gives_the_same_order():
    spec = (PROCEDURES.parents[1] / "framework" / "FRAMEWORK.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    spec = spec[spec.index("### 6.13 Rollback and close") : spec.index("**Scope.** The session's own work")]
    heads = dict(re.findall(r"^(\d)\. \*\*(.+?)\*\*", spec, re.MULTILINE))
    assert "files" in heads["3"] and "gate" in heads["4"] and "records" in heads["5"], heads


@pytest.mark.criterion("AC-321")
def test_the_rollback_leaves_what_is_not_shown_to_be_the_sessions_and_checks_again():
    rows = {r[0]: " ".join(" | ".join(r).split()) for r in table_rows(_section())}
    assert "every other uncommitted or untracked change is left and listed" in rows["3"]
    assert CLEAN in rows["3"]


@pytest.mark.criterion("AC-321")
def test_the_rollback_plan_goes_by_whole_commits_and_is_filed_before_the_first_undo():
    """CE-384: the plan's row says what a session that dies half way, or one that retries it, leans on."""
    rows = [" ".join(" | ".join(r).split()) for r in table_rows(_section())]
    plan = next(i for i, r in enumerate(rows) if "Sort each path into one class" in r)
    first_undo = next(i for i, r in enumerate(rows) if RESTORE in r)
    assert plan < first_undo
    for said in ("The unit is the commit: where one of its files is left, leave the whole commit unless the owner chooses otherwise",
                 "a released one is not rolled back, its fix is the next version",
                 "before the first undo, file the baton",
                 "A retry reads the plan and never sorts again"):
        assert said in rows[plan], said


# -- the checks the drill added (CE-393) ---------------------------------------------------------


@pytest.mark.criterion("AC-321")
@pytest.mark.parametrize("ignored", [False, True], ids=["untracked", "ignored"])
def test_another_writers_file_at_a_renames_old_name_is_seen_before_the_restore(repo, ignored):
    c = _rename(repo)
    assert run(repo.root, UNTRACKED, path="a.txt").stdout == b"", "nothing is there yet"
    repo.write("a.txt", ["another writer's"])
    if ignored:
        (repo.root / ".git" / "info" / "exclude").write_text("a.txt\n", encoding="utf-8")
    assert run(repo.root, CLEAN, path="a.txt").returncode == 0, "the clean check alone sees it: the second one is not needed"
    rows = run(repo.root, UNTRACKED, path="a.txt").stdout.decode().split("\n")
    assert rows == ["!! a.txt" if ignored else "?? a.txt", ""]
    assert run(repo.root, RESTORE, first=c, path="a.txt").returncode == 0
    assert repo.lines("a.txt") == ["1", "A", "3"], "the restore spares it: the check is not needed"


@pytest.mark.criterion("AC-321")
def test_both_checks_run_while_planning_and_again_just_before_each_file():
    rows = {r[0]: " ".join(" | ".join(r).split()) for r in table_rows(_section())}
    for step in ("2", "3"):
        assert CLEAN in rows[step] and UNTRACKED in rows[step], step
    assert "a row that is not your own edit: leave it" in rows["2"]
    assert "Just before each file, run step 2's checks on it again" in rows["3"]
    assert rows["3"].index(UNTRACKED) < rows["3"].index(RESTORE)


def _patch(repo: Repo, tmp_path: Path, c: str) -> str:
    out = (tmp_path / f"{c}.patch").as_posix()
    run(repo.root, PATCH, c=c, path="shared.txt", patch=out)
    return out


def _apply(repo: Repo, check: str, apply: str, patch: str) -> bool:
    """One checked apply, as steps 3 and 4 write it: False, with nothing written, where the check fails."""
    if run(repo.root, check, patch=patch).returncode:
        return False
    assert run(repo.root, apply, patch=patch).returncode == 0
    return True


@pytest.mark.criterion("AC-321")
def test_a_hunk_is_put_back_by_its_own_patch_and_the_other_undone_commit_stays_undone(repo, tmp_path):
    repo.write("shared.txt", shared(L2="line 2 by A", L8="line 8 by A", L15="line 15 by A", L28="line 28 by B"))
    c4 = repo.commit(f"again\n\nSession: {A}", "shared.txt")
    first, second = _patch(repo, tmp_path, repo.c1), _patch(repo, tmp_path, c4)
    assert all(_apply(repo, CHECK, APPLY, p) for p in (second, first))
    assert repo.lines("shared.txt") == shared(L28="line 28 by B")
    assert _apply(repo, CHECK_FORWARD, APPLY_FORWARD, first)
    assert repo.lines("shared.txt") == shared(L2="line 2 by A", L15="line 15 by A", L28="line 28 by B")
    assert repo.staged() == ["keep.txt"]
    run(repo.root, BACK_TO_HEAD, path="shared.txt")
    assert "line 8 by A" in repo.lines("shared.txt"), "HEAD keeps the other commit undone: the patch is not needed"


@pytest.mark.criterion("AC-321")
def test_two_commits_on_one_line_are_put_back_oldest_first(repo, tmp_path):
    repo.write("shared.txt", shared(L2="line 2 by A, twice", L15="line 15 by A", L28="line 28 by B"))
    c4 = repo.commit(f"again\n\nSession: {A}", "shared.txt")
    first, second = _patch(repo, tmp_path, repo.c1), _patch(repo, tmp_path, c4)
    assert not _apply(repo, CHECK, APPLY, first), "the older hunk reverses under the newer one"
    assert _apply(repo, CHECK, APPLY, second) and _apply(repo, CHECK, APPLY, first)
    undone = (repo.root / "shared.txt").read_bytes()
    assert not _apply(repo, CHECK_FORWARD, APPLY_FORWARD, second), "the newer hunk goes back without the one it builds on"
    assert (repo.root / "shared.txt").read_bytes() == undone
    assert _apply(repo, CHECK_FORWARD, APPLY_FORWARD, first) and _apply(repo, CHECK_FORWARD, APPLY_FORWARD, second)
    assert run(repo.root, CLEAN, path="shared.txt").returncode == 0


@pytest.mark.criterion("AC-321")
def test_step_4_says_how_a_shared_file_goes_back_and_in_which_order():
    row = next(" ".join(" | ".join(r).split()) for r in table_rows(_section()) if r[0] == "4")
    for said in ("to HEAD, but a file it shares with a commit that stays undone only by that commit's own patch, forward",
                 "Where that patch's check fails, the commit builds on an earlier one you undid: put the earlier one back whole first, oldest first, and mark it left too",
                 "a path HEAD lacks, which your own restore brought back (a rename's old name, a file the session deleted), is deleted, while it is still the same as `<first>^`",
                 f"(where `{IN_HEAD}` fails, delete the file instead)",
                 f"`{CHECK_FORWARD}`, then `{APPLY_FORWARD}`"):
        assert said in row, said


def _pick_up(bullet: str) -> str:
    """One case of "Picked up after a crash", by its bold lead, on one line."""
    text = _section().split("**Picked up after a crash:**")[1].split("\n\n")[0]
    return next(b for b in (" ".join(b.split()) for b in text.split("\n- ")) if b.startswith(f"**{bullet}"))


def _verdict(repo: Repo, bullet: str, first: str, path: str) -> str:
    """What the runbook's bullet says of a file: its own "The same as X: verdict" pairs, tried in
    its order, over its own three commands; a missing file is None, a value like any other."""
    def value(form: str, **subs: str) -> str | None:
        p = run(repo.root, form, path=path, **subs)
        return p.stdout.decode().strip() if p.returncode == 0 else None

    at = {"<first>^": value(AT_FIRST, first=first), "HEAD": value(AT_HEAD)}
    said = re.findall(r"[Tt]he same as `?(<first>\^|HEAD)`?: (done|not begun)", _pick_up(bullet))
    assert sorted(side for side, _ in said) == ["<first>^", "HEAD"], said
    now = value(WORKING)
    return next((verdict for side, verdict in said if now == at[side]), "leave it")


@pytest.mark.criterion("AC-321")
def test_after_a_crash_a_hunk_is_told_reversed_or_not_by_which_way_it_applies(repo, tmp_path):
    patch = _patch(repo, tmp_path, repo.c1)
    applies = lambda: (run(repo.root, CHECK_FORWARD, patch=patch).returncode == 0, run(repo.root, CHECK, patch=patch).returncode == 0)
    assert applies() == (False, True)
    assert run(repo.root, APPLY, patch=patch).returncode == 0
    assert applies() == (True, False)
    repo.write("shared.txt", ["another writer's"])
    assert applies() == (False, False)
    said = _pick_up("a hunk**")
    assert f"already reversed where `{CHECK_FORWARD}` (forward) passes, and not begun where `{CHECK}` passes; neither or both: leave it" in said


@pytest.mark.criterion("AC-321")
def test_after_a_crash_a_restored_file_is_told_done_from_not_begun(repo):
    c = _rename(repo)
    (repo.root / "other.txt").unlink()
    git(repo.root, "commit", "-q", "-m", f"drop\n\nSession: {A}", "--", "other.txt")
    gone = git(repo.root, "rev-parse", "HEAD").stdout.strip()
    repo.write("d.txt", ["1"])
    repo.commit("theirs", "d.txt")
    repo.write("d.txt", ["2"])
    changed = repo.commit(f"mine\n\nSession: {A}", "d.txt")
    # changed, created, a rename's old and new name, deleted
    for path, first in (("d.txt", changed), ("new.txt", repo.c1), ("a.txt", c), ("b.txt", c), ("other.txt", gone)):
        assert _verdict(repo, "a restored file:**", first, path) == "not begun", path
        assert run(repo.root, RESTORE, first=first, path=path).returncode == 0
        assert _verdict(repo, "a restored file:**", first, path) == "done", path
        repo.write(path, ["another writer's"])
        assert _verdict(repo, "a restored file:**", first, path) == "leave it", path


@pytest.mark.criterion("AC-321")
def test_after_a_crash_a_file_being_put_back_is_judged_the_other_way_round(repo):
    """The rename's old name too: HEAD lacks it, so the restore refuses it and it is deleted instead."""
    c = _rename(repo)
    for path, in_head in (("a.txt", False), ("b.txt", True)):  # step 3 undid both names; step 4 puts them back
        assert run(repo.root, RESTORE, first=c, path=path).returncode == 0
        assert _verdict(repo, "a file step 4 was putting back:**", c, path) == "not begun", path
        assert (run(repo.root, IN_HEAD, path=path).returncode == 0) is in_head
        assert (run(repo.root, BACK_TO_HEAD, path=path).returncode == 0) is in_head
        if not in_head:
            (repo.root / path).unlink()
        assert _verdict(repo, "a file step 4 was putting back:**", c, path) == "done", path
    assert not git(repo.root, "status", "--porcelain", "--", "a.txt", "b.txt").stdout


@pytest.mark.criterion("AC-321")
def test_the_pick_up_says_what_a_missing_file_and_a_done_line_mean():
    flat = " ".join(_section().split("**Picked up after a crash:**")[1].split())
    for said in ("A `done` line is not redone",
                 "step 3's clean checks are for its first undo only",
                 "a file missing on either side counting as a value of its own",
                 f"a missing file is done only where `{CREATED}` fails (the session created it)",
                 "(a rename's old name, a file the session deleted), it is not begun",
                 "Neither: another writer's edit, so leave it",
                 "A hunk being put back: `git apply --check <patch>` passes where it is not begun, and `git apply -R --check <patch>` where it is done",
                 "is done where the op log has its line after the rollback baton's own"):
        assert said in flat, said


@pytest.mark.criterion("AC-321")
def test_the_record_list_takes_a_rejected_decisions_link_to_removed_code_out():
    said = "it is REJECTED: `decision unlink <id> <file::symbol>`. It refuses a link whose code still stands"
    assert said in " ".join(_section().split())
