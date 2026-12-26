"""The guard catalogue as lint guards (CE-14, FRAMEWORK §8.2 to §8.4): each guard is red on
what it protects, green otherwise, and `[guards] off` is the only way to silence one."""

import datetime as dt
import json
import shutil
import tomllib
from pathlib import Path

import pytest

from context_engine import guards as G
from context_engine import bootstrap as B
from context_engine.config import COUNT_NOUNS, from_dict
from context_engine.errors import Refusal
from context_engine.ops import OPS
from context_engine.working import Engine

from conftest import _toml

S1, S2, S3 = "2026-10-08a", "2026-10-08b", "2026-10-09a"
ACTOR = "claude-code/test"
W = {"session": S1, "actor": ACTOR}
STATES = {"pri": ["NOW", "NEXT", "LATER", "SOMEDAY"], "state": ["open", "closed"]}
TYPES = {"created": "date", "moved": "key", "updated": "key", "closed": "key", "deps": "list"}


def config(**guards) -> dict:
    return {
        "routes": [
            {"component": "Note", "path": "HANDOFF.md", "mode": "replaced", "max_lines": 6, "max_bytes": 400, "max_width": 40},
            {"component": "Docs", "path": "docs", "mode": "replaced", "max_lines": 3},
        ],
        "engine": {"oplog": "ops.jsonl", "lockfile": ".context/engine.lock"},
        "kinds": {"task": {"type": "Task", "prefix": "CE", "dir": "tasks", "mode": "replaced", "required": ["title", "pri", "state", "created"], "enums": STATES, "types": TYPES}},
        "working": {"handoff": "HANDOFF.md", "board": ["task"], "task": "task"},
        "guards": guards,
    }


def make(tmp_path, **guards) -> Engine:
    (tmp_path / "context.toml").write_text(_toml(config(**guards)), encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text("# Note\n\n## Banner (2026-10-08a)\n\n- true now\n", encoding="utf-8")
    (tmp_path / "docs").mkdir(exist_ok=True)
    return Engine(tmp_path)


def reds(e: Engine, guard: str) -> list[str]:
    return [f"{f.path}: {f.message}" for f in e.lint() if f.guard == guard]


def write(tmp_path, rel: str, text: str) -> None:
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


# -- switches -----------------------------------------------------------------------------


@pytest.mark.criterion("AC-43")
def test_guards_off_silences_only_the_named_guard_and_an_unknown_id_is_refused(tmp_path):
    e = make(tmp_path)
    write(tmp_path, "docs/long.md", "1\n2\n3\n4\n")
    assert reds(e, "G-D1") == ["docs/long.md: 4 lines, over the Docs cap of 3"]
    quiet = make(tmp_path, off=["G-D1"])
    assert reds(quiet, "G-D1") == [] and [f for f in quiet.lint() if f.guard == "G-D1"] == []
    with pytest.raises(Refusal, match=r"`off` names 'G-Z9'.*Remedy: use guard ids lint reports: schema, G-D0"):
        from_dict(config(off=["G-Z9"]))
    with pytest.raises(Refusal, match=r"\[guards\] has unknown key 'link'"):
        from_dict(config(link=["docs"]))
    gone = make(tmp_path, links=["docs/nowhere.md"], existence=["nope"], signals=["gone"])
    assert reds(gone, "G-D3") == ["context.toml: [guards] links names docs/nowhere.md, which does not exist"]
    assert reds(gone, "G-T3") == ["context.toml: [guards] existence names nope, which does not exist"]
    assert reds(gone, "G-D7") == ["context.toml: [guards] signals names gone, which does not exist"]


# -- G-D1 ----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-44")
def test_g_d1_caps_lines_bytes_and_width_of_a_routed_file_and_each_md_under_a_routed_directory(tmp_path):
    e = make(tmp_path)
    assert reds(e, "G-D1") == []
    write(tmp_path, "HANDOFF.md", "# Note\n\n" + "| a table row is wider than forty characters, and exempt |\n" + "x" * 41 + "\n" + "y" * 300 + "\n1\n2\n3\n")
    assert reds(e, "G-D1") == [
        "HANDOFF.md: 8 lines, over the Note cap of 6",
        "HANDOFF.md: 416 bytes, over the Note cap of 400",
        "HANDOFF.md: 2 lines wider than 40 characters (the first: line 4, 41)",
    ]
    write(tmp_path, "docs/a.md", "1\n2\n3\n")
    write(tmp_path, "docs/sub/b.md", "1\r\n2\r\n3\r\n4\r\n")
    write(tmp_path, "docs/c.txt", "1\n2\n3\n4\n")  # not markdown
    assert [r for r in reds(e, "G-D1") if r.startswith("docs")] == ["docs/sub/b.md: 4 lines, over the Docs cap of 3"]


@pytest.mark.criterion("AC-105")
def test_g_d1_remedy_names_where_cut_text_goes_and_to_delete_it_only_once_it_landed(tmp_path):
    """CE-109: G-D1 caught a full contract at once, but its remedy said only to cut, and rules were
    lost in the trimming (adhoc AAR entry 10). A line or byte cap's remedy names each destination
    and the order: land it there, then delete it here."""
    e = make(tmp_path)
    write(tmp_path, "HANDOFF.md", "# Note\n\n" + "y" * 400 + "\n1\n2\n3\n4\n")
    got = [f for f in e.lint() if f.guard == "G-D1" and f.path == "HANDOFF.md" and "cap of" in f.message]
    assert len(got) == 2  # the line cap and the byte cap
    for f in got:
        for where in ("a rule to the contract or a runbook", "a ruling to a decision", "owed work to a task", "never just cut it"):
            assert where in f.remedy, (where, f.remedy)
        assert "delete it here only once it has landed there" in f.remedy, f.remedy


def _headroom_engine(tmp_path, max_lines: int, max_bytes: int, off=()) -> Engine:
    """An engine whose only capped route is HANDOFF.md, so 95% is exact: 19 of 20 lines warns,
    18 does not; 380 of 400 bytes warns, 379 does not (CE-231)."""
    cfg = config(off=list(off)) if off else config()
    cfg["routes"] = [{"component": "Note", "path": "HANDOFF.md", "mode": "replaced", "max_lines": max_lines, "max_bytes": max_bytes, "max_width": 40}]
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    return Engine(tmp_path)


@pytest.mark.criterion("AC-208")
def test_g_d1_headroom_warns_at_95_percent_of_lines_and_bytes_but_not_below(tmp_path):
    e = _headroom_engine(tmp_path, 20, 400)
    write(tmp_path, "HANDOFF.md", "\n".join(f"line {i}" for i in range(18)) + "\n")
    assert G.headroom(e) == []
    write(tmp_path, "HANDOFF.md", "\n".join(f"line {i}" for i in range(19)) + "\n")
    assert [w.split(". Remedy:")[0] for w in G.headroom(e)] == ["HANDOFF.md: 19 lines, 95% of the Note cap of 20"]
    write(tmp_path, "HANDOFF.md", "x" * 378 + "\n")  # 379 bytes, one line: under 95% on both
    assert G.headroom(e) == []
    write(tmp_path, "HANDOFF.md", "x" * 379 + "\n")  # 380 bytes: 95% of 400
    assert [w.split(". Remedy:")[0] for w in G.headroom(e)] == ["HANDOFF.md: 380 bytes, 95% of the Note cap of 400"]


@pytest.mark.criterion("AC-208")
def test_g_d1_headroom_warning_is_not_a_failure_and_lint_headroom_prints_it_separately(tmp_path):
    """CE-231: a file at its cap warns but does not fail lint, and `lint --headroom` prints the
    warning after the failure list, with the exit code unchanged. (This minimal fixture is red
    on unrelated guards, G-D0/G-D9, so the check is that `--headroom` changes neither the code
    nor the failure list, only adds the warning.)"""
    from context_engine.cli import run

    e = _headroom_engine(tmp_path, 20, 400)
    write(tmp_path, "HANDOFF.md", "\n".join(f"line {i}" for i in range(20)) + "\n")  # 20 of 20 lines, 100%
    assert [w.split(". Remedy:")[0] for w in G.headroom(e)] == ["HANDOFF.md: 20 lines, 100% of the Note cap of 20"]
    assert reds(e, "G-D1") == []
    code, out = run(["--root", str(tmp_path), "lint"])
    assert "G-D1" not in out and "20 lines, 100% of the Note cap of 20" not in out
    headroom_code, headroom_out = run(["--root", str(tmp_path), "lint", "--headroom"])
    assert headroom_code == code
    assert headroom_out == out + "\nHANDOFF.md: 20 lines, 100% of the Note cap of 20. Remedy: " + G.cap_remedy("Note")


@pytest.mark.criterion("AC-208")
def test_g_d1_headroom_warning_gives_the_g_d1_failure_remedy_from_one_definition(tmp_path):
    """CE-231 follow-up: the warning's remedy was a shortened copy of the failure's, dropping where
    cut text goes and to delete it only once it has landed (AC-105). Both now come from
    ``cap_remedy``, one text."""
    e = _headroom_engine(tmp_path, 20, 400)
    write(tmp_path, "HANDOFF.md", "\n".join(f"line {i}" for i in range(21)) + "\n")  # 21 of 20 lines, well under 400 bytes
    assert [w.split(". Remedy: ", 1) for w in G.headroom(e)] == [["HANDOFF.md: 21 lines, 105% of the Note cap of 20", G.cap_remedy("Note")]]
    failed = [f.remedy for f in e.lint() if f.guard == "G-D1" and f.path == "HANDOFF.md" and "cap of" in f.message]
    assert failed == [G.cap_remedy("Note")]
    for part in ("a rule to the contract or a runbook", "delete it here only once it has landed there", "[[routes]] 'Note'"):
        assert part in G.cap_remedy("Note"), part


@pytest.mark.criterion("AC-208")
def test_g_d1_headroom_is_silent_while_guards_off_names_g_d1(tmp_path):
    """CE-231 follow-up: `[guards] off` naming G-D1 drops its failures (AC-43), and its headroom
    warning with them: `lint --headroom` then prints what `lint` prints."""
    from context_engine.cli import run

    write(tmp_path, "HANDOFF.md", "\n".join(f"line {i}" for i in range(19)) + "\n")  # 19 of 20 lines, 95%
    on = _headroom_engine(tmp_path, 20, 400)
    assert len(G.headroom(on)) == 1  # not vacuous: with G-D1 on, it warns
    off = _headroom_engine(tmp_path, 20, 400, off=["G-D1"])
    assert G.headroom(off) == []
    code, out = run(["--root", str(tmp_path), "lint"])
    headroom_code, headroom_out = run(["--root", str(tmp_path), "lint", "--headroom"])
    assert (headroom_code, headroom_out) == (code, out)
    assert "of the Note cap of 20" not in headroom_out


@pytest.mark.criterion("AC-208")
@pytest.mark.parametrize("value,cap,pct", [
    (9996, 10000, "99.9"),
    (9999, 10000, "99.9"),
    (7990, 8000, "99.8"),
    (19, 20, "95"),
    (380, 400, "95"),
    (20, 20, "100"),
    (10000, 10000, "100"),
    (21, 20, "105"),
    (10050, 10000, "100.5"),
    (10001, 10000, "100"),  # over the cap, floored; the G-D1 failure on that file already says it is over
])
def test_g_d1_headroom_percent_rounds_down_so_a_doc_under_its_cap_never_reads_100(value, cap, pct):
    """CE-231 follow-up: 9996 of 10000 bytes read "100%", as if at the cap when it is under."""
    assert G._headroom_pct(value, cap) == pct


@pytest.mark.criterion("AC-208")
def test_g_d1_headroom_reads_9996_of_10000_bytes_as_99_9_percent(tmp_path):
    e = _headroom_engine(tmp_path, 20, 10000)
    write(tmp_path, "HANDOFF.md", "x" * 9995 + "\n")  # 9996 bytes, one line
    assert [w.split(". Remedy:")[0] for w in G.headroom(e)] == ["HANDOFF.md: 9996 bytes, 99.9% of the Note cap of 10000"]


# -- G-D2 ----------------------------------------------------------------------------------


@pytest.mark.parametrize("prefix,says", [
    ("RISK", "[kinds.task] prefix RISK is the standard prefix of risk ids, so task ids would read as risk ids (FRAMEWORK P3)"),
    ("DEC", "[kinds.task] prefix DEC is the standard prefix of decision ids, so task ids would read as decision ids (FRAMEWORK P3)"),
    ("HAZ", "[kinds.task] prefix HAZ is reserved for unverified hazards, a kind not built yet (FRAMEWORK P3)"),
    ("EXP", "[kinds.task] prefix EXP is reserved for experiments and measured runs, a kind not built yet (FRAMEWORK P3)"),
    ("CE", None),
    ("T", None),  # the old kit's one-letter prefix: its length is not lint's to check (DEC-230)
])
def test_g_d2_reds_a_task_prefix_that_is_a_standard_or_reserved_one(tmp_path, prefix, says):
    """CE-56 (DEC-231): a task prefix never reads as another kind's ids. Only the `[working] task`
    kind is checked: another kind with a standard prefix is not lint's to judge."""
    got = _task_prefix_reds(tmp_path, prefix)
    assert [f"{f.path}: {f.message}" for f in got] == ([f"context.toml: {says}"] if says else []), got
    if says:
        assert "keeping its number, with its old id in `aliases` (FRAMEWORK §11.4)" in got[0].remedy


def test_g_d2_passes_this_repos_own_task_prefix(tmp_path):
    root = Path(__file__).resolve().parents[1]
    cfg = from_dict(tomllib.loads((root / "context.toml").read_text(encoding="utf-8")))
    assert _task_prefix_reds(tmp_path, cfg.kinds[cfg.working.task].prefix) == []


def _task_prefix_reds(tmp_path, prefix):
    cfg = config()
    cfg["kinds"]["task"]["prefix"] = prefix
    cfg["kinds"]["note"] = {"type": "Note", "prefix": "ASK" if prefix != "ASK" else "NOTE", "dir": "notes", "mode": "replaced"}
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text("# Note\n\n## Banner (2026-10-08a)\n\n- true now\n", encoding="utf-8")
    (tmp_path / "docs").mkdir(exist_ok=True)
    return [f for f in Engine(tmp_path).lint() if f.guard == "G-D2"]


@pytest.mark.criterion("AC-45")
def test_g_d2_two_files_with_one_id_and_an_id_created_twice_are_red(tmp_path):
    e = make(tmp_path)
    rec = e.new("task", "first", **W)
    assert reds(e, "G-D2") == []
    shutil.copy(rec.path, tmp_path / "tasks" / "CE-1-copy.md")
    assert reds(e, "G-D2") == ["tasks/CE-1-copy.md: id CE-1 is carried by 2 files (tasks/CE-1-copy.md, tasks/CE-1-first.md)"]
    (tmp_path / "tasks" / "CE-1-copy.md").unlink()
    text = (tmp_path / "tasks" / "CE-1-first.md").read_text(encoding="utf-8")
    write(tmp_path, "tasks/CE-2-renamed.md", text)  # a second file whose `id:` still says CE-1
    assert "id CE-1 is carried by 2 files" in reds(e, "G-D2")[0]
    (tmp_path / "tasks" / "CE-2-renamed.md").unlink()
    log = tmp_path / "ops.jsonl"
    first = log.read_text(encoding="utf-8").splitlines()[0]
    log.write_text(log.read_text(encoding="utf-8") + json.dumps({**json.loads(first), "session": S2}) + "\n", encoding="utf-8")
    assert reds(e, "G-D2") == [f"ops.jsonl: CE-1 was created twice (sessions {S1} and {S2}, op log line 2): an id was reused"]


def test_g_d2_a_literal_id_placeholder_in_a_record_or_a_listed_doc_is_red(tmp_path):
    e = make(tmp_path, links=["CLAUDE.md"])
    write(tmp_path, "CLAUDE.md", "One voice per talker is opt-in (AD-7, `DEC-<NEW>` in code is a mention).\n")
    title = "Refuse literal DEC-<NEW> placeholders"
    write(tmp_path, "tasks/CE-1-a.md", f"---\nid: CE-1\ntitle: '{title}'\npri: LATER\nstate: open\ncreated: 2026-10-08\n---\n\n{title}\n\n```\nDEC-<NEW>\n```\n")
    write(tmp_path, "tasks/CE-2-b.md", "---\nid: CE-2\ntitle: b\npri: LATER\nstate: closed\nstatus: deprecated\ncreated: 2026-10-08\n---\n\nSee DEC-<NEW>.\n")  # history
    assert reds(e, "G-D2") == []
    write(tmp_path, "CLAUDE.md", "One voice per talker is opt-in (AD-7, DEC-<NEW>, 2026-10-19).\n")
    write(tmp_path, "tasks/CE-1-a.md", f"---\nid: CE-1\ntitle: '{title}'\npri: LATER\nstate: open\ncreated: 2026-10-08\n---\n\n{title}\n\nThe voice tier (CE-<new id>) waits.\n")
    (tmp_path / "HANDOFF.md").write_text("# Note\n\n## Banner (2026-10-08a)\n\n- per DEC-<NEW>\n", encoding="utf-8")
    assert reds(e, "G-D2") == [
        "tasks/CE-1-a.md: line 11: `CE-<new id>` is an id placeholder, not an id",
        "CLAUDE.md: line 1: `DEC-<NEW>` is an id placeholder, not an id",
        "HANDOFF.md: line 5: `DEC-<NEW>` is an id placeholder, not an id",
    ]
    [red, *_] = [f for f in e.lint() if f.guard == "G-D2"]
    assert red.remedy.startswith("write the record first and cite the id it was given")


# -- G-D3 ----------------------------------------------------------------------------------

DOC = """# Top heading

[ok](other.md) [up](../README.md) [anchor](other.md#real-heading) [self](#top-heading) [web](https://example.com/x)
![img](pic.png) `[not a link](nowhere.md)` and `src/mod.py::Thing.method`, `mod.py::Thing`, `file::symbol`
[case](Other.md)
[gone](missing.md)
[noanchor](other.md#nope)
`mod.py::Thing.gone` and `src/Mod.py::Thing`

```
[in a fence](nowhere.md) `fenced.py::X`
```

[ref]: missing-ref.md
"""


@pytest.mark.criterion("AC-46")
def test_g_d3_links_anchors_and_file_symbol_resolve_case_exact(tmp_path):
    e = make(tmp_path, links=["docs/guide.md"])
    write(tmp_path, "docs/README.md", "x\n")
    write(tmp_path, "docs/guide/other.md", "# Real heading\n")
    write(tmp_path, "docs/guide/pic.png", "")
    write(tmp_path, "src/mod.py", "class Thing:\n    def method(self): ...\n")
    write(tmp_path, "docs/guide.md", "")
    assert reds(e, "G-D3") == []
    write(tmp_path, "docs/guide/guide.md", DOC)  # links are relative to the doc's own directory
    (tmp_path / "tasks").mkdir()
    e = make(tmp_path, links=["docs/guide/guide.md"])
    assert reds(e, "G-D3") == [
        "docs/guide/guide.md: line 5: link `Other.md` points at nothing (case-exact)",
        "docs/guide/guide.md: line 6: link `missing.md` points at nothing (case-exact)",
        "docs/guide/guide.md: line 7: link `other.md#nope` names no heading of other.md",
        "docs/guide/guide.md: line 8: `mod.py` has no `gone` (from `mod.py::Thing.gone`)",
        "docs/guide/guide.md: line 8: `src/Mod.py` does not exist (case-exact)",
        "docs/guide/guide.md: line 14: link `missing-ref.md` points at nothing (case-exact)",
    ]
    rec = e.new("task", "cites code", body="See `src/gone.py::X`.\n", **W)  # filed before lint read the board
    e = make(tmp_path, links=["docs/guide/guide.md", "tasks"])
    assert reds(e, "G-D3")[-1] == f"{rec.path.relative_to(tmp_path).as_posix()}: line 14: `src/gone.py` does not exist (case-exact)"
    e.close(rec.id, "done", **W)  # a closed task is history: status deprecated, not checked
    assert len(reds(e, "G-D3")) == 6


@pytest.mark.criterion("AC-46")
def test_g_d3_reads_no_board_log_and_no_new_mark_there_and_both_in_another_doc(tmp_path):
    """CE-307: a Log is never edited, so a citation that rots there is not lint's to fail."""
    e = make(tmp_path, links=["docs/guide.md", "tasks"])
    text = "`src/mod.py::Later` (new)\n\n## Log\n\n- `src/gone.py::X` and [x](gone.md)\n"
    write(tmp_path, "docs/guide.md", text)
    rec = e.new("task", "clean", body="x\n\n## Log\n", **W)
    e.comment(rec.id, "moved `src/gone.py::X` [x](gone.md)", **W)
    assert [r for r in reds(e, "G-D3") if r.startswith("tasks/")] == []
    assert [r.split(": ", 1)[1] for r in reds(e, "G-D3")] == [
        "line 1: `src/mod.py` does not exist (case-exact)", "line 5: `src/gone.py` does not exist (case-exact)", "line 5: link `gone.md` points at nothing (case-exact)"]


@pytest.mark.criterion("AC-46")
def test_g_d3_a_bare_name_never_resolves_to_a_stale_copy_under_build(tmp_path):
    """CE-41: a gitignored `build/lib/` copy of a module is not the module. Whichever copy a walk
    meets first, `NEW_RE` (only in the real file) resolves and `OLD_RE` (only in the stale one) is red."""
    import subprocess

    for kind in ("git", "plain"):  # git ignores build/ by .gitignore; outside git, the walk skips it
        root = tmp_path / kind
        root.mkdir()
        if kind == "git":
            subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
            write(root, ".gitignore", "build/\n")
        e = make(root, links=["docs/guide.md"])
        write(root, "src/pkg/working.py", "NEW_RE = 1\n")
        write(root, "build/lib/pkg/working.py", "OLD_RE = 1\n")
        write(root, "docs/guide.md", "`working.py::NEW_RE` and `working.py::OLD_RE`\n")
        assert reds(e, "G-D3") == ["docs/guide.md: line 1: `working.py` has no `OLD_RE` (from `working.py::OLD_RE`)"], kind


POINTERS = """# Notes

The archive is `notes-v1.md`, beside this file; the code is `src/real.py`, also `real.py`.
The guide sits in `sub/guide.md` (from this doc) and `docs/sub/` (from the root).
Renamed away: `notes-v2.md`, `src/gone.py`, and a wrong case, `Src/real.py`.
Not pointers: `*.md`, `<path>.md`, `.github/ci.yml`, `/etc/hosts`, `src/real.py::Gone`, `a b.md`.
> a quoted note cites `old.md`
*HISTORY —* `src/moved.py` was here
```
`fenced.md`
```
"""


@pytest.mark.criterion("AC-107")
def test_g_d3_backticked_paths_in_the_docs_paths_lists_resolve_and_examples_elsewhere_pass(tmp_path):
    """CE-142: a prose pointer in backticks (CE-93 verify-2's S3 renamed `FRAMEWORK-v0.5-2026-10-23.md`
    in RELEASE-NOTES.md to a file that does not exist, and lint stayed clean). In a doc `[guards]
    paths` lists, a file name or repo path in backticks resolves case-exact, from the root or the
    doc's directory; globs, placeholders, spaces, a leading `.` or `/`, `file::symbol`, history notes
    and fenced code are not pointers. A doc not listed is not read: its paths may be examples."""
    write(tmp_path, "src/real.py", "X = 1\n")
    write(tmp_path, "docs/notes-v1.md", "old\n")
    write(tmp_path, "docs/sub/guide.md", "g\n")
    write(tmp_path, "docs/notes.md", POINTERS)
    write(tmp_path, "docs/spec.md", "An adopter's register is `docs/invariants.md`.\n")
    e = make(tmp_path, paths=["docs/notes.md"])
    assert reds(e, "G-D3") == [
        "docs/notes.md: line 5: `notes-v2.md` names no file or directory of this repo (case-exact)",
        "docs/notes.md: line 5: `src/gone.py` names no file or directory of this repo (case-exact)",
        "docs/notes.md: line 5: `Src/real.py` names no file or directory of this repo (case-exact)",
    ]
    got = [f for f in e.lint() if f.guard == "G-D3"]
    assert all("drop the doc from [guards] paths" in f.remedy for f in got)
    write(tmp_path, "docs/notes.md", POINTERS.replace("Renamed away: `notes-v2.md`, `src/gone.py`, and a wrong case, `Src/real.py`.", "Fixed."))
    assert reds(e, "G-D3") == []
    gone = make(tmp_path, paths=["docs/nowhere.md"])
    assert reds(gone, "G-D3") == ["context.toml: [guards] paths names docs/nowhere.md, which does not exist"]


@pytest.mark.criterion("AC-108")
def test_g_d3_fails_an_ambiguous_bare_name_only_when_the_files_it_matches_differ(tmp_path):
    """CE-144 (CE-89 item 3, CE-41's brief): a bare file name matching several files resolved to
    whichever came first. It is red now when their texts differ; byte-equal copies (the kit's
    runbooks and contract beside this repo's, AC-71), CRLF against LF included, are one text and
    pass, and so does a name at the repo root, which is the file meant."""
    write(tmp_path, "docs/a/guide.py", "class Thing: ...\n")
    write(tmp_path, "docs/b/guide.py", "class Thing: ...\nclass Other: ...\n")
    (tmp_path / "docs/runbooks").mkdir(parents=True)
    (tmp_path / "kit/docs/runbooks").mkdir(parents=True)
    (tmp_path / "docs/runbooks/gate.md").write_bytes(b"# Gate\n\nrun_gate\n")
    (tmp_path / "kit/docs/runbooks/gate.md").write_bytes(b"# Gate\r\n\r\nrun_gate\r\n")
    write(tmp_path, "README.md", "root\n")
    write(tmp_path, "kit/README.md", "the kit's\n")
    write(tmp_path, "docs/guide.md", "`guide.py::Thing`, `gate.md::run_gate` and `README.md::root`\n")
    write(tmp_path, "docs/notes.md", "Read `guide.py`, `gate.md` and `README.md`.\n")
    e = make(tmp_path, links=["docs/guide.md"], paths=["docs/notes.md"])
    got = [f for f in e.lint() if f.guard == "G-D3"]
    assert [f"{f.path}: {f.message}" for f in got] == [
        "docs/guide.md: line 1: `guide.py` names 2 files whose texts are not all one (docs/a/guide.py, docs/b/guide.py), so which one is meant is a guess",
        "docs/notes.md: line 1: `guide.py` names 2 files whose texts are not all one (docs/a/guide.py, docs/b/guide.py), so which one is meant is a guess",
    ]
    assert all("write the path from the repo root" in f.remedy for f in got)
    write(tmp_path, "docs/guide.py", "class Thing: ...\nclass Mine: ...\n")  # beside notes.md: the one it means
    assert reds(e, "G-D3") == [
        "docs/guide.md: line 1: `guide.py` names 3 files whose texts are not all one (docs/a/guide.py, docs/b/guide.py, docs/guide.py), so which one is meant is a guess",
    ]
    (tmp_path / "docs/guide.py").unlink()
    write(tmp_path, "docs/b/guide.py", "class Thing: ...\n")  # the copies agree again: one text
    assert reds(e, "G-D3") == []


@pytest.mark.criterion("AC-108")
def test_g_d3_ambiguity_skips_a_copy_deleted_but_not_staged(tmp_path):
    """CE-144 review: git still lists a file deleted from the work tree until the deletion is
    staged. Lint read every match to compare them, and raised FileNotFoundError instead of
    reporting. A copy that is gone is no match, as in CI's clean checkout once it is committed."""
    import subprocess

    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True, capture_output=True)
    write(tmp_path, "a/guide.py", "class Thing: ...\n")
    write(tmp_path, "b/guide.py", "class Thing: ...\nclass Other: ...\n")
    write(tmp_path, "docs/guide.md", "`guide.py::Thing`\n")
    write(tmp_path, "docs/notes.md", "Read `guide.py`.\n")
    e = make(tmp_path, links=["docs/guide.md"], paths=["docs/notes.md"])
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True, capture_output=True)
    assert len(reds(e, "G-D3")) == 2
    (tmp_path / "b/guide.py").unlink()  # deleted, not staged: `git ls-files --cached` still lists it
    e = Engine(tmp_path)
    assert reds(e, "G-D3") == []
    (tmp_path / "a/guide.py").unlink()  # both gone: the name points at nothing
    e = Engine(tmp_path)
    assert reds(e, "G-D3") == [
        "docs/guide.md: line 1: `guide.py` does not exist (case-exact)",
        "docs/notes.md: line 1: `guide.py` names no file or directory of this repo (case-exact)",
    ]


def linked(tmp_path) -> Engine:
    cfg = config()
    cfg["kinds"]["decision"] = {"type": "Decision", "prefix": "DEC", "dir": "decisions", "mode": "replaced", "required": ["title"]}
    cfg["kinds"]["story"] = {"type": "Story", "prefix": "US", "dir": "stories", "mode": "replaced", "required": ["title"]}
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text("# Note\n\n## Banner (2026-10-08a)\n\n- true now\n", encoding="utf-8")
    return Engine(tmp_path)


def rec(tmp_path, rid: str, **links) -> None:
    d = "decisions" if rid.startswith("DEC") else "stories"
    lines = [f"{k}: {v[0]}-x.md" if k == "superseded_by" else f"{k}: [{', '.join(v)}]" for k, v in links.items()]  # superseded_by is one file name, not a list (CE-271)
    write(tmp_path, f"{d}/{rid}-x.md", "\n".join(["---", f"id: {rid}", "title: x", *lines, "---", "", "body", ""]))


def test_g_d3_supersedes_links_are_mirrored_never_self_and_never_a_cycle_for_both_kinds(tmp_path):
    e = linked(tmp_path)
    rec(tmp_path, "DEC-1", superseded_by=["DEC-2"])
    rec(tmp_path, "DEC-2", supersedes=["DEC-1"])
    rec(tmp_path, "US-1", superseded_by=["US-2"])
    rec(tmp_path, "US-2", supersedes=["US-1"])
    assert reds(e, "G-D3") == []
    # one side dropped by hand, for each kind: the record that still has its side is named, with the missing side
    rec(tmp_path, "DEC-2")
    rec(tmp_path, "US-1")
    assert reds(e, "G-D3") == [
        "decisions/DEC-1-x.md: DEC-1 `superseded_by` names DEC-2, but DEC-2 does not name DEC-1 in `supersedes`: the missing side is DEC-2's `supersedes`",
        "stories/US-2-x.md: US-2 `supersedes` names US-1, but US-1 does not name US-2 in `superseded_by`: the missing side is US-1's `superseded_by`",
    ]
    [red, *_] = [f for f in e.lint() if f.guard == "G-D3"]
    assert "`decision supersede <old> <new>` writes both sides" in red.remedy
    # a self link, and a link naming no decision
    rec(tmp_path, "DEC-2", supersedes=["DEC-2", "DEC-9"])
    rec(tmp_path, "US-1", superseded_by=["US-2"])
    assert reds(e, "G-D3") == [
        "decisions/DEC-1-x.md: DEC-1 `superseded_by` names DEC-2, but DEC-2 does not name DEC-1 in `supersedes`: the missing side is DEC-2's `supersedes`",
        "decisions/DEC-2-x.md: DEC-2 `supersedes` names DEC-2, itself",
        "decisions/DEC-2-x.md: DEC-2 `supersedes` names DEC-9, which is no decision record",
    ]
    # a cycle, every side mirrored
    rec(tmp_path, "DEC-1", superseded_by=["DEC-2"], supersedes=["DEC-3"])
    rec(tmp_path, "DEC-2", supersedes=["DEC-1"], superseded_by=["DEC-3"])
    rec(tmp_path, "DEC-3", supersedes=["DEC-2"], superseded_by=["DEC-1"])
    assert reds(e, "G-D3") == ["decisions/DEC-1-x.md: supersedes links form a cycle: DEC-1 -> DEC-2 -> DEC-3 -> DEC-1 (each is superseded by the next)"]


def test_g_d3_a_record_cites_only_ids_that_exist_and_headings_its_target_has(tmp_path):
    e = linked(tmp_path)
    write(tmp_path, "decisions/DEC-1-x.md", "---\nid: DEC-1\ntitle: x\n---\n\n## Why the detectors miss them\n\n## 2. The method to try\n\n```\n## Not a heading\n```\n")
    aliased = "---\nid: DEC-2\ntitle: y\naliases: [D-7]\n---\n\nbody\n"
    write(tmp_path, "decisions/DEC-2-y.md", aliased)
    good = ["See DEC-1 § Why the detectors miss them, then the rest.", "And DEC-1 § \"2. The method to try\", and DEC-1 § 2.",
            "DEC-2 and US-1 stand.", "`DEC-99` in code is a command, not a citation.", "> DEC-98 (history)",
            "## Log", "", "- 2026-10-21c: adhoc's DEC-75 landed.", "## Next", "fine"]
    write(tmp_path, "stories/US-1-s.md", "---\nid: US-1\ntitle: s\n---\n\n" + "\n".join(good) + "\n")
    write(tmp_path, "stories/US-2-s.md", "---\nid: US-2\ntitle: s\nstatus: deprecated\n---\n\nUS-9 was never written.\n")  # history
    assert reds(e, "G-D3") == []
    write(tmp_path, "stories/US-1-s.md", "---\nid: US-1\ntitle: s\n---\n\n" + "\n".join([
        "Per DEC-1 § Where this leaves the signature.", "Per DEC-1 § \"Why the detectors\".", "The voice tier (DEC-3) and US-12.",
        "DEC-1 § Not a heading", "D-7 is DEC-2's old id.", "## Log", "- US-77 quoted from another repo."]) + "\n")
    assert reds(e, "G-D3") == [
        "stories/US-1-s.md: line 6: `DEC-1 § Where this leaves the signature.` names no heading of DEC-1",
        "stories/US-1-s.md: line 7: `DEC-1 § \"Why the detectors\".` names no heading of DEC-1",
        "stories/US-1-s.md: line 8: names DEC-3, which is no record (cited before it was allocated, or mistyped)",
        "stories/US-1-s.md: line 8: names US-12, which is no record (cited before it was allocated, or mistyped)",
        "stories/US-1-s.md: line 9: `DEC-1 § Not a heading` names no heading of DEC-1",
    ]
    [red, *_] = [f for f in e.lint() if f.guard == "G-D3"]
    assert red.remedy.startswith("cite the id and heading that exist")


def cite_lines(*cites: str) -> str:
    """A citer story whose body, from line 6, is ``cites`` one per line."""
    return "---\nid: US-1\ntitle: s\n---\n\n" + "\n".join(cites) + "\n"


NO_RECORD_MSG = "which is no record (cited before it was allocated, or mistyped)"


@pytest.mark.criterion("AC-211")
def test_g_d3_a_bold_paragraph_lead_opening_with_a_number_is_a_section(tmp_path):
    e = linked(tmp_path)
    write(tmp_path, "decisions/DEC-1-x.md", "---\nid: DEC-1\ntitle: x\n---\n**1. The ask.** Body.\n\n**5. TWO SILENT-WRONGNESS TRAPS A STREAMING\nDESIGN INTRODUCES.** Body.\n\n"
          "**7. A wholly bold line**\n\n**10.1 Dotted, no trailing dot.** Body.\n```\nx\n```\n**14. Right after a fence.** Body.\n")
    write(tmp_path, "stories/US-1-s.md", cite_lines("Per DEC-1 § 1.", "DEC-1 § 5's encoder delay and more.", "DEC-1 § 7", "DEC-1 § 10.1 ruled.", "DEC-1 § 14).",
                                                      'DEC-1 § "5. two silent-wrongness traps a streaming"'))
    assert reds(e, "G-D3") == []
    write(tmp_path, "stories/US-1-s.md", cite_lines("DEC-1 § 6", "DEC-1 § 10.2"))
    assert reds(e, "G-D3") == ["stories/US-1-s.md: line 6: `DEC-1 § 6` names no heading of DEC-1", "stories/US-1-s.md: line 7: `DEC-1 § 10.2` names no heading of DEC-1"]


@pytest.mark.criterion("AC-301")
def test_g_d3_checks_every_section_citation_on_a_line_of_an_editable_record(tmp_path):
    e = linked(tmp_path)
    write(tmp_path, "decisions/DEC-1-x.md", "---\nid: DEC-1\ntitle: x\n---\n## 1. Good\n\n## 2. Per `DEC-1 § 9`\n")
    bad = "stories/US-1-s.md: line 6: `DEC-1 § {}` names no heading of DEC-1"
    write(tmp_path, "stories/US-1-s.md", cite_lines("DEC-1 § 1 and DEC-1 § 7"))
    assert reds(e, "G-D3") == [bad.format("7")]
    write(tmp_path, "stories/US-1-s.md", cite_lines("DEC-1 § 8, DEC-1 § 7"))
    assert reds(e, "G-D3") == [bad.format("8, DEC-1 § 7"), bad.format("7")]
    write(tmp_path, "stories/US-1-s.md", cite_lines('DEC-1 § "2. Per DEC-1 § 9" holds'))
    assert reds(e, "G-D3") == []


@pytest.mark.criterion("AC-301")
def test_g_d3_reads_the_first_citation_only_in_an_append_only_record_at_rest_and_all_at_the_write(tmp_path):
    cfg = config()
    cfg["kinds"]["decision"] = {"type": "Decision", "prefix": "DEC", "dir": "decisions", "mode": "append-only", "required": ["title"]}
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    e = Engine(tmp_path)
    write(tmp_path, "decisions/DEC-1-x.md", "---\nid: DEC-1\ntitle: x\n---\n## 1. Good\n")
    write(tmp_path, "decisions/DEC-2-y.md", "---\nid: DEC-2\ntitle: y\n---\nDEC-1 § 1 and DEC-1 § 7\n")
    assert [r for r in reds(e, "G-D3") if "DEC-2" in r] == []
    write(tmp_path, "decisions/DEC-2-y.md", "---\nid: DEC-2\ntitle: y\n---\nDEC-1 § 7 and DEC-1 § 1\n")
    assert [r for r in reds(e, "G-D3") if "DEC-2" in r] == ["decisions/DEC-2-y.md: line 5: `DEC-1 § 7 and DEC-1 § 1` names no heading of DEC-1"]
    assert G.new_text_refs(e, "DEC-1 § 1 and DEC-1 § 7\n") == ["line 1: `DEC-1 § 7` names no heading of DEC-1"]


@pytest.mark.criterion("AC-211")
def test_g_d3_a_bold_lead_with_a_section_sign_is_that_section(tmp_path):
    """CE-250: `**§2 Title.** body` is section 2, as `**2. Title.** body` is; the `§` is not part of the head."""
    e = linked(tmp_path)
    write(tmp_path, "decisions/DEC-1-x.md", "---\nid: DEC-1\ntitle: x\n---\n**§2 What the bottom right covers instead.** body\n\n**§3 Agent follow-on.** body\n\n"
          "**§5**\n\nprose **§6 x** inline\n")
    write(tmp_path, "stories/US-1-s.md", cite_lines("DEC-1 § 2", "DEC-1 § 3", 'DEC-1 § "2 what the bottom right covers instead."'))
    assert reds(e, "G-D3") == []
    nums = [4, 5, 6]
    write(tmp_path, "stories/US-1-s.md", cite_lines(*[f"DEC-1 § {n}" for n in nums]))
    assert reds(e, "G-D3") == [f"stories/US-1-s.md: line {6 + i}: `DEC-1 § {n}` names no heading of DEC-1" for i, n in enumerate(nums)]


@pytest.mark.criterion("AC-211")
def test_g_d3_a_top_level_ordered_item_is_a_section(tmp_path):
    e = linked(tmp_path)
    write(tmp_path, "decisions/DEC-1-x.md", "---\nid: DEC-1\ntitle: x\n---\n\n## Rulings\n2. **Second ruling** text\n   continued\n3. Third ruling\n\nRulings, as asked:\n1. first, interrupting the paragraph\n2. second\n")
    write(tmp_path, "stories/US-1-s.md", cite_lines("DEC-1 § 2's", "DEC-1 § 3", "DEC-1 § 1:", 'DEC-1 § "2. second ruling text"'))
    assert reds(e, "G-D3") == []
    write(tmp_path, "stories/US-1-s.md", cite_lines("DEC-1 § 4"))
    assert reds(e, "G-D3") == ["stories/US-1-s.md: line 6: `DEC-1 § 4` names no heading of DEC-1"]


@pytest.mark.criterion("AC-211")
def test_g_d3_a_number_that_opens_no_block_is_no_section(tmp_path):
    e = linked(tmp_path)
    write(tmp_path, "decisions/DEC-2-y.md", "---\nid: DEC-2\ntitle: y\n---\n\nbody\n\n   3. a nested item\n\n  **4. Indented bold.** x\n\nSee point 6. Here.\n\n"
          "The **8. inline bold** lead.\n\nprose runs on\n**9. A bold lead continuing the paragraph.**\n\nprose runs on\n11. a number continuing the paragraph\n\n"
          "**5.** Title with only the number bold\n\n- a bullet\n  12. nested under a bullet\n\n```\n**13. Fenced.**\n```\n")
    nums = [3, 4, 6, 8, 9, 11, 5, 12, 13]
    write(tmp_path, "stories/US-1-s.md", cite_lines(*[f"DEC-2 § {n}" for n in nums], "DEC-9 § 1"))
    assert reds(e, "G-D3") == [
        *[f"stories/US-1-s.md: line {6 + i}: `DEC-2 § {n}` names no heading of DEC-2" for i, n in enumerate(nums)],
        f"stories/US-1-s.md: line {6 + len(nums)}: names DEC-9, {NO_RECORD_MSG}",  # existence is not widened: no heading check on an id that is no record
    ]


# -- G-T3 ----------------------------------------------------------------------------------

CRITERIA = """# Criteria

| AC-1 | `src/mod.py` and `src/mod.py::Thing` and `mod.py` exist; `docs/` is a directory | tested |
| AC-2 | `src/gone.py` and `src/mod.py::Gone` do not | tested |
> quoted history: `src/old.py`
- *HISTORY —* `src/old.py` was removed
`.md`, `/clear`, `<repo>/x.py`, `src/*.py`, `two words.py` are not names of files
"""


@pytest.mark.criterion("AC-47")
def test_g_t3_files_and_symbols_named_in_normative_text_exist_and_history_is_exempt(tmp_path):
    e = make(tmp_path, existence=["docs/criteria.md"])
    write(tmp_path, "src/mod.py", "class Thing: ...\n")
    write(tmp_path, "docs/criteria.md", CRITERIA)
    assert reds(e, "G-T3") == [
        "docs/criteria.md: line 4: `src/gone.py` does not exist (case-exact)",
        "docs/criteria.md: line 4: `src/mod.py` has no `Gone` (from `src/mod.py::Gone`)",
    ]
    write(tmp_path, "docs/criteria.md", CRITERIA.replace("| AC-2 |", "| AC-2 | *HISTORY —*"))
    assert reds(e, "G-T3") == []
    # frontmatter is data, not prose: a record's `code:` links are checked as links (decision_code)
    write(tmp_path, "docs/criteria.md", "---\ntitle: `src/gone.py`\n---\n" + CRITERIA.replace("| AC-2 |", "| AC-2 | *HISTORY —*"))
    assert reds(e, "G-T3") == []


# -- G-D7 ----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-48")
def test_g_d7_signal_budgets_and_retired_glyphs(tmp_path):
    e = make(tmp_path, signals=["docs"], warn_max=2, bold_caps_max=2, retired_glyphs=["\U0001f534"])
    write(tmp_path, "docs/a.md", "⚠ one ⚠ two\n**NEVER** and **ACTIVE-PLAN:** and **G-D10** and **Mostly**\n```\n⚠ \U0001f534 **FENCED**\n```\n")
    assert reds(e, "G-D7") == []
    write(tmp_path, "docs/a.md", "⚠ ⚠ ⚠\n**NEVER** **ALWAYS** **STOP**\nold \U0001f534\n")
    assert reds(e, "G-D7") == [
        "docs/a.md: 3 ⚠ signals (at most 2)",
        "docs/a.md: 3 bold all-caps spans (at most 2; the first: **NEVER**)",
        "docs/a.md: uses the retired glyph '\U0001f534'",
    ]


# -- G-D8 ----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-49")
def test_g_d8_one_banner_no_session_layers_and_dated_facts_are_fine(tmp_path):
    e = make(tmp_path)
    good = "# Note\n\n## Banner (2026-10-08a)\n\n- **State:** done since 2026-10-07b,\n  2026-10-07b wrapped here\n\n## Facts (dated)\n\n- **2026-10-07b, a fact:** kept\n"
    write(tmp_path, "HANDOFF.md", good)
    assert reds(e, "G-D8") == []
    write(tmp_path, "HANDOFF.md", good + "\n## Banner (2026-10-07b)\n\nold\n")
    assert reds(e, "G-D8") == ["HANDOFF.md: 2 banner headings (2026-10-08a, 2026-10-07b)"]
    write(tmp_path, "HANDOFF.md", good + "\n## 2026-10-07b · kind: close\n\n### Session 2026-10-07a\n")
    assert reds(e, "G-D8") == ["HANDOFF.md: 2 headings carry a session key (the first: '## 2026-10-07b · kind: close'): session history in the orientation note"]
    write(tmp_path, "HANDOFF.md", good.replace("- **State:**", "- **2026-10-07b:** did a thing\n- **State:**"))
    assert reds(e, "G-D8") == ["HANDOFF.md: 1 banner lines start with a session key (the first: '- **2026-10-07b:** did a thing'): a stacked banner"]


def test_g_d8_the_rest_of_the_note_naming_a_closed_task_as_next_or_an_answered_question_as_open_is_red(tmp_path):
    cfg = config()
    cfg["kinds"]["question"] = {"type": "Question", "prefix": "ASK", "dir": "tasks", "mode": "replaced", "required": ["title", "state"], "enums": {"state": ["open", "closed"]}}
    cfg["working"].update(board=["task", "question"], question="question")
    cfg["routes"][0].update(max_lines=60, max_bytes=4000, max_width=200)
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    write(tmp_path, "tasks/CE-1-a.md", "---\nid: CE-1\ntitle: a\npri: LATER\nstate: closed\ncreated: 2026-10-08\n---\n")
    write(tmp_path, "tasks/CE-2-b.md", "---\nid: CE-2\ntitle: b\npri: LATER\nstate: open\ncreated: 2026-10-08\n---\n")
    write(tmp_path, "tasks/ASK-1-q.md", "---\nid: ASK-1\ntitle: q\nstate: closed\n---\n")
    write(tmp_path, "tasks/ASK-2-q.md", "---\nid: ASK-2\ntitle: q\nstate: open\n---\n")
    banner = "# Note\n\n## Banner (2026-10-08a)\n\n- Next: CE-1; raise ASK-1\n\n## Now\n\n"
    fine = ["- Next: CE-2.", "- CE-1 closed; CE-2 next.", "- ASK-1 was answered (DEC-3); raise ASK-2.",
            "- CE-1 shipped the reader.", "> Next: CE-1 (history)", "- the NEXT tier (for CE-1)"]
    (tmp_path / "HANDOFF.md").write_text(banner + "\n".join(fine) + "\n", encoding="utf-8")
    e = Engine(tmp_path)
    assert reds(e, "G-D8") == []  # the banner is rewritten at every close: only the rest is read
    stale = ["- **Next session (owner): CE-2, then CE-1.**", "- CE-1 is next", "- Raise **ASK-1** at session start", "- CE-2 waits on ASK-1 and ASK-2"]
    (tmp_path / "HANDOFF.md").write_text(banner + "\n".join(fine + stale) + "\n", encoding="utf-8")
    assert reds(e, "G-D8") == [
        "HANDOFF.md: line 15: names CE-1 as next, but CE-1 is closed",
        "HANDOFF.md: line 16: names CE-1 as next, but CE-1 is closed",
        "HANDOFF.md: line 17: names ASK-1 as open, but ASK-1 was answered",
        "HANDOFF.md: line 18: names ASK-1 as open, but ASK-1 was answered",
    ]
    assert reds(Engine(tmp_path), "G-D8") and [f for f in Engine(tmp_path).lint() if f.guard == "G-D8"][0].remedy.startswith("rewrite the line as what is true now")


# -- G-D9 ----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-50")
def test_g_d9_every_number_in_the_config_carries_provenance_and_no_example(tmp_path):
    text = """[working]
orient_max_bytes = 4000
read_max_bytes = 4000   # provenance: JUDGEMENT, why
ask_overdue_days = 7    # provenance: MEASURED 2026-10-12, from the FRAMEWORK example; wrong if x
max_pauses = 2          # provenance: MEASURED 2026-10-12, 40 sessions; wrong if real work needs more
baton_max_age = 3       # provenance: JUDGEMENT, same; wrong as above
ledger = "2"            # a string, not a tuned number
[working.caps]
NEXT = 5                # no provenance here
"""
    got = [(t.line, t.key, t.problem.split(" ")[0]) for t in G.provenance_problems(text)]
    assert got == [(2, "orient_max_bytes", "has"), (3, "read_max_bytes", "says"), (4, "ask_overdue_days", "cites"), (5, "max_pauses", ""), (6, "baton_max_age", ""), (9, "NEXT", "has")]
    assert [t.key for t in G.provenance_problems('a = { s = "x # y = 2", NOW = 1 }  # provenance: JUDGEMENT, y; wrong if z\nb = [1, 2]\n')] == ["NOW"]
    e = make(tmp_path)  # the fixture writes its routes as one line of inline tables, with no notes
    assert reds(e, "G-D9") == [f"context.toml: `{k}` (line 1) has no `provenance: MEASURED` or `provenance: JUDGEMENT` note" for k in ("max_lines", "max_bytes", "max_width", "max_lines")]


# -- G-W7 ----------------------------------------------------------------------------------


@pytest.mark.criterion("AC-51")
def test_g_w7_session_keyed_owned_keys_match_the_op_log(tmp_path):
    e = make(tmp_path)
    rec = e.new("task", "a task", **W)
    e.touch(rec.id, session=S2, actor=ACTOR)
    assert reds(e, "G-W7") == []
    path = rec.path
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(f"moved: {S2}", f"moved: {S3}"), encoding="utf-8")  # a hand edit
    [red] = reds(e, "G-W7")
    assert red.startswith(f"{path.relative_to(tmp_path).as_posix()}: `moved: {S3}`, but the newest operation that wrote it (touch, ") and red.endswith(f") was in session {S2}")
    path.write_text(text.replace("state: open", f"state: open\nclosed: {S3}"), encoding="utf-8")  # no op wrote it
    assert reds(e, "G-W7") == [f"{path.relative_to(tmp_path).as_posix()}: `closed: {S3}`, but no logged operation wrote it"]
    path.write_text(text.replace("state: open", "state: open\nclosed: 2026-10-01a"), encoding="utf-8")  # before the log began
    assert reds(e, "G-W7") == []
    log = tmp_path / "ops.jsonl"
    log.write_text(log.read_text(encoding="utf-8") + "{not json\n", encoding="utf-8")
    assert reds(e, "G-W7") == ["ops.jsonl: 1 lines do not parse as JSON (the first: line 3)"]
    assert [f.guard for f in e.lint(working=True) if f.guard == "G-W7"] == ["G-W7"]  # `lint --working` runs it


def test_g_w7_an_op_line_whose_record_is_not_in_the_tree_is_red(tmp_path):
    e = make(tmp_path)
    rec = e.new("task", "a task", **W)
    e.touch(rec.id, session=S2, actor=ACTOR)
    other = e.new("task", "another task", **W)
    assert reds(e, "G-W7") == []
    rel = rec.path.relative_to(tmp_path).as_posix()
    rec.path.unlink()  # a by-hand commit carried the op log without the record
    assert reds(e, "G-W7") == [f"ops.jsonl: line 1 (new {rec.id}, session {S1}) and 1 more name {rel}, which is not in the tree: the op line was committed without the record it wrote"]
    orel = other.path.relative_to(tmp_path).as_posix()
    other.path.unlink()
    assert f"ops.jsonl: line 3 (new {other.id}, session {S1}) names {orel}, which is not in the tree: the op line was committed without the record it wrote" in reds(e, "G-W7")
    [red, *_] = [f for f in e.lint() if f.guard == "G-W7"]
    assert red.remedy.startswith(f"restore {rel} from the working copy or commit") and "never delete an op line" in red.remedy
    # what is not a record, and an archive's moved-away path, are not this check's
    log = tmp_path / "ops.jsonl"
    lines = [{"op": "banner.set", "id": "banner", "path": "gone.md", "session": S1},
             {"op": "doc.archive", "id": "docs/x.md", "path": "docs/x.md", "session": S1},
             {"op": "doc.archive", "id": "CE-9", "path": "tasks/CE-9-x.md", "session": S1}]
    log.write_text("".join(json.dumps(op) + "\n" for op in lines), encoding="utf-8")
    assert reds(e, "G-W7") == []


# -- G-D12 framework coverage ----------------------------------------------------------------

LETTERS = "ABCDEFGHIJKLMNOPQRSTU"  # 21 components, over the floor of 20
COV = {"coverage_spec": "spec/FRAMEWORK.md", "coverage_maps": "maps/coverage-*.md"}


def registered(n: int) -> list[str]:
    """The first `n` operations the engine registers, as §8.0.2 writes them (`ask.answer`)."""
    return [k.replace("_", ".", 1) for k in sorted(OPS) if "_" in k][:n]


def spec(components=LETTERS, procedures=11, gids=31, drop_section=False, procedure_head="### {n} Procedure {n}", gid="G-D{i}", ops=31, extra_ops=()) -> str:
    """A spec with every class over its floor; §8.0.2 names `ops` registered operations, then
    `extra_ops` (each written as `x.y()`); `stray.op()` (§7 prose) and `fenced.op()` (fenced, in
    §8.0.2) are no operations."""
    rows = "\n".join(f"| {i} | Layer | **Component {c}** | what? |" for i, c in enumerate(components, 1))
    heads = "\n\n".join(procedure_head.format(n=n) for n in ["5.6"] + [f"6.{i}" for i in range(1, procedures)])
    guards = "\n".join(f"- **{gid.format(i=i)}:** a guard" for i in range(1, gids + 1))
    tools = "\n".join(f"| {name.split('.')[0]} | `{name}()` |" for name in [*registered(ops), *extra_ops])
    return (
        f"# Spec\n\n## {'Two' if drop_section else '2.'} Components\n\n| # | Layer | Component | Question |\n|---|---|---|---|\n{rows}\n\n"
        f"## 5. Working\n\n{heads}\n\n## 7. Records\n\n| 1 | Layer | **Not a component** | a numbered bold row outside §2 |\n\n"
        f"`stray.op()` is prose outside §8.0.2, no operation.\n\n"
        f"## 8. Guards\n\n{guards}\n\nXG-D99 and G-D98x are near misses, not guard ids.\n\n"
        f"### 8.0.2 Entry points\n\n| Group | Tools |\n|---|---|\n{tools}\n\n```\n`fenced.op()`\n```\n\n### 8.1 Next\n\n"
        f"```\n- **G-Z9:** fenced, not a guard\n```\n"
    )


def cov_map(date="2026-10-12", drop=(), components=LETTERS, procedures=11, gids=31, edit=lambda row: row, column="Procedure") -> str:
    """A dated map; `column` heads the procedures' table (`Ritual` in a frozen map from before DEC-39)."""
    comps = [f"| {i} | Component {c} | §2 | EXISTING CE-1 |" for i, c in enumerate(components, 1)]
    comps[0] = comps[0].replace("Component A", "Component A (the first)")  # a component's cell may add a parenthesis
    procs = [f"| Procedure {n} | §{n} | PROSE-ONLY |" for n in ["5.6"] + [f"6.{i}" for i in range(1, procedures)]]
    gds = [f"| G-D{i} | §8 | EXISTING CE-14 |" for i in range(1, gids + 1)]

    def table(head: str, rows: list[str]) -> str:
        rows = [edit(r) for r in rows if not any(f"| {d} |" in r or f"| Component {d} |" in r for d in drop)]
        return f"| {head} |\n|{'---|' * (head.count('|') + 1)}\n" + "\n".join(rows) + "\n"

    return (
        f"# Coverage map, {date}\n\nFROZEN {date}.\n\n## Components\n\n{table('# | Component | § | Class', comps)}\n"
        f"## Procedures\n\n{table(f'{column} | § | Class', procs)}\n## Guards\n\n{table('Guard | § | Class', gds)}"
    )


def covered(tmp_path, **guards) -> Engine:
    e = make(tmp_path, **{**COV, **guards})
    write(tmp_path, "spec/FRAMEWORK.md", spec())
    write(tmp_path, "maps/coverage-2026-10-12.md", cov_map())
    return e


def unowned(label: str, map_rel: str = "maps/coverage-2026-10-12.md") -> str:
    return f"spec/FRAMEWORK.md: {label} is owned by no row of {map_rel} and named by no board item"


@pytest.mark.criterion("AC-56")
def test_g_d12_every_component_procedure_and_g_id_is_owned_by_the_map_or_a_board_item_closed_ones_included(tmp_path):
    e = covered(tmp_path)
    assert reds(e, "G-D12") == []
    write(tmp_path, "maps/coverage-2026-10-12.md", cov_map(drop=("G-D7", "§6.1", "B")))  # three map rows deleted
    assert reds(e, "G-D12") == [unowned("component 'Component B' (§2)"), unowned("procedure §6.1 'Procedure 6.1'"), unowned("guard G-D7")]
    # a near miss is not a mention: `§6.10` does not name §6.1, `G-D70` does not name G-D7
    t = e.new("task", "near misses", body="Covers §6.10 and G-D70 and Component BB.", **W)
    assert len(reds(e, "G-D12")) == 3
    # a board item naming them owns them, and still does once it is closed
    e.comment(t.id, "Builds G-D7 and §6.1 for Component B.", **W)
    e.close(t.id, "done in abc123", **W)
    assert e.store.read(t.path).get("state") == "closed"
    assert reds(e, "G-D12") == []
    # a G-id the spec gains that nothing owns
    write(tmp_path, "spec/FRAMEWORK.md", spec().replace("## 8. Guards\n", "## 8. Guards\n\n- **G-Q1:** new and unowned\n"))
    [red] = [f for f in e.lint() if f.guard == "G-D12"]
    assert f"{red.path}: {red.message}" == unowned("guard G-Q1")
    assert red.remedy.startswith("file a board item that names G-Q1 (`task new`), or write a new dated coverage map")
    assert reds(make(tmp_path, off=["G-D12"], **COV), "G-D12") == []


@pytest.mark.criterion("AC-56")
def test_g_d12_reads_the_newest_dated_map_and_refuses_an_undated_one(tmp_path):
    e = covered(tmp_path)
    write(tmp_path, "maps/coverage-2026-10-13.md", cov_map("2026-10-13", drop=("G-D7",)))  # newer, a row short
    assert reds(e, "G-D12") == [unowned("guard G-D7", "maps/coverage-2026-10-13.md")]
    write(tmp_path, "maps/coverage-2026-10-13b.md", cov_map("2026-10-13b"))  # a later session the same day
    assert reds(e, "G-D12") == []
    write(tmp_path, "maps/coverage-2026-10-13b.md", cov_map("2026-10-13b", drop=("G-D9",)))
    assert reds(e, "G-D12") == [unowned("guard G-D9", "maps/coverage-2026-10-13b.md")]
    write(tmp_path, "maps/coverage-2026-10-13z.md", cov_map("2026-10-13z"))
    assert reds(e, "G-D12") == []
    write(tmp_path, "maps/coverage-2026-10-13aa.md", cov_map("2026-10-13aa", drop=("G-D5",)))  # after z, as session keys order
    assert reds(e, "G-D12") == [unowned("guard G-D5", "maps/coverage-2026-10-13aa.md")]
    write(tmp_path, "maps/coverage-final.md", cov_map())
    assert reds(e, "G-D12") == ["maps/coverage-final.md: matches [guards] coverage_maps but has no date (YYYY-MM-DD) in its name, so the engine cannot tell which map is newest"]


@pytest.mark.criterion("AC-56")
def test_g_d12_is_red_when_a_class_extracts_under_its_floor_so_a_reworded_spec_cannot_pass_by_finding_nothing(tmp_path):
    e = covered(tmp_path)
    floor = "the spec's format no longer matches the pattern, so they would go unchecked"
    for text, red in [
        (spec(drop_section=True), f"0 components extracted, under the floor of 20: {floor}"),  # §2's heading reworded
        (spec(components=LETTERS[:19]), f"19 components extracted, under the floor of 20: {floor}"),
        (spec(procedure_head="### Procedure {n}"), f"0 procedures extracted, under the floor of 10: {floor}"),  # numbers dropped from headings
        (spec(gid="GD{i}"), f"0 G-ids extracted, under the floor of 30: {floor}"),  # the id format changed
        (spec(ops=29), f"29 operations extracted, under the floor of 30: {floor}"),  # §8.0.2 trimmed or reworded (AC-198)
    ]:
        write(tmp_path, "spec/FRAMEWORK.md", text)
        assert reds(e, "G-D12") == [f"spec/FRAMEWORK.md: {red}"]
    # the floors are the engine's: a repo whose spec they do not fit is told how to switch G-D12 off
    [red] = [f for f in e.lint() if f.guard == "G-D12"]
    assert 'a repo whose spec they do not fit switches G-D12 off (`[guards] off = ["G-D12"]`' in red.remedy


@pytest.mark.criterion("AC-198")
def test_g_d12_reads_8_0_2s_operations_registered_ones_owned_by_the_engine(tmp_path):
    e = covered(tmp_path)
    assert reds(e, "G-D12") == []  # 31 registered operations own themselves: no map row, no board item
    text = spec(extra_ops=("fake.op",))
    keys = [i.key for i in G.spec_items(text)["operation"]]
    assert keys == [*registered(31), "fake.op"]
    # prose outside §8.0.2, fenced code inside it, and a file name are no operations
    noted = text.replace("| Group | Tools |\n|---|---|\n", "| Group | Tools |\n|---|---|\n| docs | `notes.md` |\n")
    assert not {"stray.op", "fenced.op", "notes.md"} & {i.key for i in G.spec_items(noted)["operation"]}
    write(tmp_path, "spec/FRAMEWORK.md", noted)
    assert reds(e, "G-D12") == [unowned("operation fake.op")]  # unregistered: needs a map row or a board item
    # a map row in an `Operation` table owns it
    write(tmp_path, "maps/coverage-2026-10-12.md", cov_map() + "\n## Operations\n\n| Operation | Class |\n|---|---|\n| fake.op | DEFERRED |\n")
    assert reds(e, "G-D12") == []
    write(tmp_path, "maps/coverage-2026-10-12.md", cov_map())
    assert reds(e, "G-D12") == [unowned("operation fake.op")]
    # so does a board item naming it by its registered form (as its MCP tool is named)
    e.new("task", "builds it", body="Builds fake_op.", **W)
    assert reds(e, "G-D12") == []


@pytest.mark.criterion("AC-56")
def test_g_d12_is_off_while_both_paths_are_unset_and_red_on_one_unset_or_a_missing_path(tmp_path):
    e = make(tmp_path)  # neither set: off, though there is no spec and no map
    assert reds(e, "G-D12") == []
    assert reds(make(tmp_path, coverage_spec="spec/FRAMEWORK.md"), "G-D12") == ["context.toml: [guards] sets coverage_spec but not coverage_maps"]
    assert reds(make(tmp_path, coverage_maps="maps/*.md"), "G-D12") == ["context.toml: [guards] sets coverage_maps but not coverage_spec"]
    assert reds(make(tmp_path, **COV), "G-D12") == [
        "context.toml: [guards] coverage_spec names spec/FRAMEWORK.md, which does not exist",
        "context.toml: [guards] coverage_maps matches no file (maps/coverage-*.md)",
    ]
    # a glob that is not repo-relative is red, not a crash, and is not read outside the repo
    write(tmp_path, "spec/FRAMEWORK.md", spec())
    write(tmp_path, "maps/coverage-2026-10-12.md", cov_map())
    for glob in [(tmp_path / "maps" / "coverage-*.md").as_posix(), "/maps/coverage-*.md", "C:/maps/coverage-*.md", "../maps/coverage-*.md", "maps/../maps/coverage-*.md"]:
        [red] = [f for f in make(tmp_path, coverage_spec="spec/FRAMEWORK.md", coverage_maps=glob).lint() if f.guard == "G-D12"]
        assert f"{red.path}: {red.message}" == f"context.toml: [guards] coverage_maps ({glob}) is not a glob relative to the repo root"
        assert red.remedy.startswith("make it repo-relative with no `..`")


@pytest.mark.criterion("AC-56")
def test_g_d12_a_map_owns_a_class_only_in_its_own_key_column_and_a_near_miss_owns_nothing(tmp_path):
    e = covered(tmp_path)  # the spec's near misses `XG-D99` and `G-D98x` are not guard ids
    assert reds(e, "G-D12") == []
    three = [unowned("component 'Component B' (§2)"), unowned("procedure §6.1 'Procedure 6.1'"), unowned("guard G-D7")]
    # their own rows gone, each key sits in a cell that is not its class's key column
    elsewhere = {
        "| 1 | Component A (the first) | §2 |": "| 1 | Component A (the first) | §6.1 |",  # a component row's § cell
        "| G-D8 | §8 |": "| G-D8 | §6.1 |",  # a guard row's § cell
        "| G-D9 | §8 | EXISTING CE-14 |": "| G-D9 | §8 | G-D7 |",  # a cell past the key column
        "| Procedure 5.6 |": "| Component B |",  # a procedure row's first cell
    }
    edit = lambda row: next((row.replace(a, b) for a, b in elsewhere.items() if a in row), row)  # noqa: E731
    write(tmp_path, "maps/coverage-2026-10-12.md", cov_map(drop=("G-D7", "§6.1", "B"), edit=edit))
    assert reds(e, "G-D12") == three
    # only a component's key cell may add a parenthesis
    rows = cov_map(drop=("G-D7", "§6.1", "B")).replace("| Procedure 6.2 | §6.2 |", "| Procedure 6.2 | §6.2 |\n| Procedure 6.1 | §6.1 (start) |")
    write(tmp_path, "maps/coverage-2026-10-12.md", rows.replace("| G-D8 |", "| G-D7 (old) | §8 | x |\n| G-D8 |"))
    assert reds(e, "G-D12") == three
    # a board mention glued to a word on its left is not a mention
    e.new("task", "glued", body="Mentions XG-D7, x§6.1 and XComponent B.", **W)
    assert reds(e, "G-D12") == three


@pytest.mark.criterion("AC-56")
def test_g_d12_a_frozen_map_under_the_old_names_still_owns_what_dec_39_renamed(tmp_path):
    """DEC-39 renamed rituals to procedures and two §2 components; a frozen map is never edited, so
    its `Ritual` column and a row under a component's old name still own them."""
    e = covered(tmp_path)
    write(tmp_path, "maps/coverage-2026-10-12.md", cov_map(column="Ritual"))  # a map from before DEC-39
    assert reds(e, "G-D12") == []
    write(tmp_path, "maps/coverage-2026-10-12.md", cov_map(column="Rituals"))  # a header that is neither name
    assert unowned("procedure §6.1 'Procedure 6.1'") in reds(e, "G-D12")
    renamed = spec().replace("**Component B**", "**Residual-risk register**").replace("**Component C**", "**Non-functional requirements (NFRs)**")
    write(tmp_path, "spec/FRAMEWORK.md", renamed)
    old = cov_map().replace("| Component B |", "| Invariants (residual-risk register) |").replace("| Component C |", "| Law / NFRs |")
    write(tmp_path, "maps/coverage-2026-10-12.md", old)
    assert reds(e, "G-D12") == []
    write(tmp_path, "maps/coverage-2026-10-12.md", old.replace("| Law / NFRs |", "| Law |"))  # not an earlier name
    assert reds(e, "G-D12") == [unowned("component 'Non-functional requirements (NFRs)' (§2)")]


# -- G-D13 record ids in reader-facing docs (CE-233, DEC-338) --------------------------------


def _reader_engine(tmp_path, **guards) -> Engine:
    """A repo keeping CE (a kind), AC (the criteria rows), INV (the register) and, with a charter, G-n goals (CE-233)."""
    cfg = config(**guards)
    cfg["working"] = {**cfg["working"], "criteria": "criteria.md", "register": "REGISTER.md"}
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text("# Note\n\n## Banner (2026-10-08a)\n\n- true now\n", encoding="utf-8")
    write(tmp_path, "criteria.md", "# Criteria\n\n| id | criterion | from | status |\n|---|---|---|---|\n| AC-1 | x | US-1 | planned |\n")
    write(tmp_path, "REGISTER.md", "# Register\n\n## INV-3: a risk\n\n- **affects:** x\n")
    write(tmp_path, "charter.md", "# Charter\n\n| Goal | What |\n|---|---|\n| G-1 | x |\n")
    return Engine(tmp_path)


READER_FENCE = "```"
READER_README = "\n".join([
    "# Thing",
    "",
    "Built in CE-6 and CE-12; the rule is AC-1, its risk INV-3, its goal G-2.",
    "Inline code counts too: `context-engine task show CE-7`.",
    "Not ids: G-D1, §8.0, UTF-8, DEC-3, US-4, CE-6-slug, xCE-6, ce-6, 2026-11-12b, GOAL3.",  # DEC and US are no series here
    "See [the board](docs/CE-9.md), <https://example.org/CE-10> and https://example.org/AC-1.",
    "[site]: docs/records/CE-11.md",  # a path, not a URL: only the reference-definition skip hides it
    READER_FENCE,
    "context-engine task show CE-8",
    READER_FENCE,
    "Twice on a line: CE-6 and CE-6.",
]) + "\n"


@pytest.mark.criterion("AC-209")
def test_g_d13_fails_each_record_id_a_reader_sees_with_its_file_line_and_id(tmp_path):
    """CE-233 (DEC-338): the README is the page a stranger reads first; each id of a series the repo
    keeps that its reader sees is red, inline code included, once per line. Fenced code, link
    destinations, reference definitions, URLs, guard ids, sections, glued or lower-case forms and
    ids of series the repo does not keep are not."""
    e = _reader_engine(tmp_path, reader_docs=["README.md"], charter="charter.md")
    write(tmp_path, "README.md", READER_README)
    want = [(3, "CE-6"), (3, "CE-12"), (3, "AC-1"), (3, "INV-3"), (3, "G-2"), (4, "CE-7"), (11, "CE-6")]
    assert reds(e, "G-D13") == [f"README.md: line {n}: cites the record id {rid}" for n, rid in want]
    got = [f for f in e.lint() if f.guard == "G-D13"]
    assert got and all(f.remedy == G.READER_REMEDY for f in got)
    assert "the board" in G.READER_REMEDY and "records site" in G.READER_REMEDY


@pytest.mark.criterion("AC-209")
def test_g_d13_is_off_while_empty_or_switched_off_reads_a_listed_directory_and_fails_a_missing_path(tmp_path):
    write(tmp_path, "README.md", "See CE-6.\n")
    assert reds(make(tmp_path), "G-D13") == []  # an empty list is off
    assert reds(_reader_engine(tmp_path, reader_docs=["README.md"]), "G-D13") == ["README.md: line 1: cites the record id CE-6"]
    assert [f for f in _reader_engine(tmp_path, reader_docs=["README.md"], off=["G-D13"]).lint() if f.guard == "G-D13"] == []
    write(tmp_path, "docs/guide/a.md", "Read CE-7 first.\n")
    assert reds(_reader_engine(tmp_path, reader_docs=["docs/guide"]), "G-D13") == ["docs/guide/a.md: line 1: cites the record id CE-7"]
    assert reds(_reader_engine(tmp_path, reader_docs=["GONE.md"]), "G-D13") == ["context.toml: [guards] reader_docs names GONE.md, which does not exist"]
    write(tmp_path, "README.md", "Our goal G-2.\n")
    assert reds(_reader_engine(tmp_path, reader_docs=["README.md"]), "G-D13") == []  # no charter: G-n is no series here


# -- G-D4 liveness (CE-33) -----------------------------------------------------------------

LIVE = ["docs"]


def live(tmp_path, **guards) -> Engine:
    return make(tmp_path, **{"liveness": LIVE, **guards})


@pytest.mark.criterion("AC-74")
def test_g_d4_each_declaration_form_passes_and_a_doc_without_one_is_red(tmp_path):
    e = live(tmp_path)
    write(tmp_path, "docs/a.md", "# A\n\nLIVING. What the doc is.\n")
    write(tmp_path, "docs/b.md", "---\ntype: Runbook\nmode: replaced\nliveness: FROZEN\n---\n\n# B\n")
    write(tmp_path, "docs/c.md", "# C\n\n**FROZEN 2026-10-12d.** As measured.\n")
    write(tmp_path, "docs/d.md", "ARCHIVED 2026-10-01\n\n# Pruned\n")
    t = e.new("task", "the plan", **W)
    (tmp_path / "docs/e.md").write_bytes(f"\ufeff# E\r\n\r\n_ACTIVE-PLAN_ for {t.id}\r\n".encode("utf-8"))  # a BOM and CRLF
    (tmp_path / "docs/j.md").write_bytes("\ufeff---\r\ntype: Runbook\r\nliveness: LIVING\r\n---\r\n".encode("utf-8"))  # an editor's BOM before frontmatter
    write(tmp_path, "docs/k.md", "# K\n\n> **FROZEN 2026-08-01.** Provenance, not a living document.\n")  # a blockquote banner
    write(tmp_path, "docs/l.md", '---\nliveness: "FROZEN"  # YAML quotes and a comment\n---\n')
    assert reds(e, "G-D4") == []
    # the word in passing declares nothing, and a declaration below the window is not near the top
    write(tmp_path, "docs/f.md", "# F\n\nThis is not a LIVING doc, and FROZEN means nothing here.\n")
    write(tmp_path, "docs/g.md", "# G\n" + "\n" * 10 + "LIVING.\n")
    write(tmp_path, "docs/h.md", "---\nliveness: LIVNG\n---\n")
    write(tmp_path, "docs/i.md", "# I\n\n- LIVING: a list item about the word\n")
    write(tmp_path, "docs/m.md", "# M\n\nThis archive is not a\nLIVING document, and nothing here is\n> FROZEN in place.\n")  # wrapped lines
    write(tmp_path, "docs/n.md", "# N\n\n```\n\nLIVING\n```\n")  # fenced code
    write(tmp_path, "docs/o.md", "# O\n\nLIVINGROOM notes\n")  # not the whole word
    write(tmp_path, "docs/p.md", "ARCHIVED\n\n# no date\n")
    write(tmp_path, "docs/q.md", "---\ntitle: q\n\nLIVING: true\n---\n")  # a frontmatter line is no body line
    assert reds(e, "G-D4") == [f"docs/{x}.md: declares no liveness in its first 10 lines" for x in "fg"] + [
        "docs/h.md: line 2: `liveness: LIVNG` is none of LIVING, ACTIVE-PLAN, FROZEN",
    ] + [f"docs/{x}.md: declares no liveness in its first 10 lines" for x in "imnopq"]
    [red] = [f for f in e.lint() if f.guard == "G-D4" and f.path == "docs/f.md"]
    assert red.remedy.startswith("open it with a line led by LIVING, ACTIVE-PLAN, FROZEN, or a frontmatter `liveness:` key")
    assert "docs/g.md" not in " ".join(reds(live(tmp_path, liveness_lines=12), "G-D4"))  # the window is configured


@pytest.mark.criterion("AC-74")
def test_g_d4_liveness_given_declares_docs_whose_top_the_repo_does_not_own(tmp_path):
    write(tmp_path, "docs/FRAMEWORK-v0.1.md", "# Old spec\n\nDraft, untracked.\n")
    write(tmp_path, "docs/FRAMEWORK-v0.4.md", "# Older spec\n")
    assert reds(live(tmp_path), "G-D4") == ["docs/FRAMEWORK-v0.1.md: declares no liveness in its first 10 lines", "docs/FRAMEWORK-v0.4.md: declares no liveness in its first 10 lines"]
    e = live(tmp_path, liveness_given={"docs/FRAMEWORK-v0.*.md": "FROZEN"})
    assert reds(e, "G-D4") == []
    # a glob that matches nothing has gone stale; a doc that declares otherwise contradicts it
    stale = live(tmp_path, liveness_given={"docs/FRAMEWORK-v0.*.md": "FROZEN", "docs/gone-*.md": "LIVING"})
    assert reds(stale, "G-D4") == ["context.toml: [guards] liveness_given names docs/gone-*.md, which matches no file"]
    e = live(tmp_path, liveness_given={"docs/FRAMEWORK-v0.*.md": "FROZEN"})
    write(tmp_path, "docs/FRAMEWORK-v0.4.md", "# Older spec\n\nLIVING. Kept current.\n")
    assert reds(e, "G-D4") == ["docs/FRAMEWORK-v0.4.md: declares LIVING (line 3), but [guards] liveness_given (docs/FRAMEWORK-v0.*.md) gives it FROZEN"]
    [red] = [f for f in e.lint() if f.guard == "G-D4"]
    assert red.remedy.startswith("open it with `ARCHIVED <date>` or a FROZEN line if it is an archived copy")
    write(tmp_path, "docs/FRAMEWORK-v0.4.md", "ARCHIVED 2026-10-13\n\n# Older spec\n\nLIVING. Kept current.\n")  # an archived copy (§6.12)
    assert reds(e, "G-D4") == []
    for given_, says in (
        ({"a.md": "LIVELY"}, "gives 'a.md' the liveness 'LIVELY'"),
        ({"/abs/*.md": "FROZEN"}, r"names '/abs/\*.md', which is not a glob relative"),
        ({"../x.md": "FROZEN"}, r"names '\.\./x.md', which is not a glob relative"),
        ({"C:/x.md": "FROZEN"}, "names 'C:/x.md', which is not a glob relative"),
    ):
        with pytest.raises(Refusal, match=says):
            from_dict(config(liveness=LIVE, liveness_given=given_))
    with pytest.raises(Refusal, match="`liveness_lines` is 0"):
        from_dict(config(liveness=LIVE, liveness_lines=0))


@pytest.mark.criterion("AC-74")
def test_g_d4_a_history_doc_is_frozen_or_active_plan_while_the_item_it_names_is_open(tmp_path):
    e = make(tmp_path, history=["evidence"])
    t = e.new("task", "measure it", **W)
    write(tmp_path, "evidence/run-2026-10-12.md", "# Run\n\nFROZEN 2026-10-12a. As measured.\n")
    write(tmp_path, "evidence/plan-2026-10-13.md", f"# Plan\n\nACTIVE-PLAN for {t.id}.\n")
    assert reds(e, "G-D4") == []
    write(tmp_path, "evidence/live-2026-10-13.md", "# Kept current\n\nLIVING. Updated as we go.\n")
    write(tmp_path, "evidence/orphan-2026-10-13.md", "# Orphan\n\nACTIVE-PLAN, for nothing on the board (CE-99).\n")
    assert reds(e, "G-D4") == [
        "evidence/live-2026-10-13.md: is LIVING, but it sits in a history directory ([guards] history), which holds provenance",
        "evidence/orphan-2026-10-13.md: is ACTIVE-PLAN but names no board item in its first 10 lines, so nobody can tell when its item closes",
    ]
    (tmp_path / "evidence/live-2026-10-13.md").unlink()
    (tmp_path / "evidence/orphan-2026-10-13.md").unlink()
    # the item lands: its plan must freeze. `task close` refuses while the plan is ACTIVE-PLAN
    # (CE-27, tests/test_docs.py), so the plan comes back after the close, as a hand edit would
    plan = (tmp_path / "evidence/plan-2026-10-13.md").read_bytes()
    (tmp_path / "evidence/plan-2026-10-13.md").unlink()
    e.close(t.id, "landed", **W)
    (tmp_path / "evidence/plan-2026-10-13.md").write_bytes(plan)
    assert reds(e, "G-D4") == [f"evidence/plan-2026-10-13.md: is ACTIVE-PLAN, but every item it names ({t.id}) is closed"]
    write(tmp_path, "evidence/plan-2026-10-13.md", f"# Plan\n\nFROZEN 2026-10-13a: landed.\n\nACTIVE-PLAN for {t.id}.\n")  # the topmost wins
    assert reds(e, "G-D4") == []
    # only the window names the item: an open item named further down does not keep a plan open
    u = e.new("task", "a follow-up", **W)
    write(tmp_path, "evidence/plan-2026-10-13.md", f"# Plan\n\nACTIVE-PLAN for {t.id}.\n" + "\n" * 10 + f"Follow-up: {u.id}.\n")
    assert reds(e, "G-D4") == [f"evidence/plan-2026-10-13.md: is ACTIVE-PLAN, but every item it names ({t.id}) is closed"]


@pytest.mark.criterion("AC-74")
def test_g_d4_a_history_directory_inside_a_liveness_one_and_its_path_forms(tmp_path):
    living = "# Kept current\n\nLIVING. Updated as we go.\n"
    write(tmp_path, "docs/evidence/live.md", living)
    write(tmp_path, "docs/evidence-old/live.md", living)  # a sibling with the same prefix is not inside
    write(tmp_path, "docs/a.md", "# A\n\nLIVING.\n")
    hist = "docs/evidence/live.md: is LIVING, but it sits in a history directory ([guards] history), which holds provenance"
    for h in ("docs/evidence", "./docs/evidence", "docs/evidence/", "docs/evidence/live.md"):
        assert reds(make(tmp_path, liveness=["docs"], history=[h]), "G-D4") == [hist], h
    assert G._under("docs/evidence/live.md", ("docs\\evidence",))  # a `\` path, as Windows writes one
    # history docs do not make a `liveness` list that holds no doc pass
    (tmp_path / "empty").mkdir()
    write(tmp_path, "docs/evidence/live.md", "# Run\n\nFROZEN 2026-10-12a.\n")
    assert reds(make(tmp_path, liveness=["empty"], history=["docs/evidence"]), "G-D4") == ["context.toml: [guards] liveness (empty) holds no doc, so G-D4 checks nothing there"]


@pytest.mark.criterion("AC-74")
def test_g_d4_is_off_while_both_lists_are_empty_and_red_on_a_missing_path_or_a_list_holding_no_doc(tmp_path):
    write(tmp_path, "docs/x.md", "# no declaration\n")
    assert reds(make(tmp_path), "G-D4") == []
    assert reds(live(tmp_path, off=["G-D4"]), "G-D4") == []
    assert reds(live(tmp_path), "G-D4") == ["docs/x.md: declares no liveness in its first 10 lines"]
    (tmp_path / "docs/x.md").unlink()
    (tmp_path / "empty").mkdir()
    assert reds(make(tmp_path, liveness=["empty", "nowhere.md"], history=["gone"]), "G-D4") == [
        "context.toml: [guards] liveness names nowhere.md, which does not exist",
        "context.toml: [guards] history names gone, which does not exist",
        "context.toml: [guards] liveness (empty, nowhere.md) holds no doc, so G-D4 checks nothing there",
    ]
    assert reds(make(tmp_path, history=["empty"]), "G-D4") == []  # an empty history directory is a fresh repo's


# -- G-D4 freshness: `stale_after` (CE-136, FRAMEWORK §9.3) ---------------------------------

NOW = dt.datetime(2026, 11, 1, 12, 0, tzinfo=dt.timezone.utc)
PAST, FUTURE = "2026-11-01T11:59:00Z", "2026-11-01T20:00:00+08:00"  # a minute before NOW; NOW is 20:00 at +08:00 exactly, so it is not yet past


def fresh(tmp_path, **guards) -> Engine:
    cfg = config(**guards)
    cfg["working"].update(criteria="docs/criteria.md", register="docs/register.md")
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    return Engine(tmp_path, now=lambda: NOW)


def task_file(tmp_path, tid: str, extra: str, state: str = "open") -> None:
    status = "status: deprecated\n" if state == "closed" else ""
    write(tmp_path, f"tasks/{tid}-x.md", f"---\ntype: Task\nid: {tid}\ntitle: t\npri: LATER\nstate: {state}\n{status}created: 2026-10-08\n{extra}---\n\nbody\n")


@pytest.mark.criterion("AC-150")
def test_g_d4_an_expired_stale_after_on_a_live_record_criterion_or_register_entry_is_red(tmp_path):
    task_file(tmp_path, "CE-1", f"stale_after: {PAST}\n")
    task_file(tmp_path, "CE-2", f"stale_after: {FUTURE}\n")
    task_file(tmp_path, "CE-3", f"stale_after: {PAST}\n", state="closed")  # history: not live
    task_file(tmp_path, "CE-4", "stale_after: 2026-10-01\n")  # a date is not an instant
    task_file(tmp_path, "CE-5", 'stale_after: "2026-10-01T00:00:00"\n')  # no offset: not an instant
    task_file(tmp_path, "CE-6", f'stale_after: "{PAST}"\n')  # quoted, still an instant
    task_file(tmp_path, "CE-7", "")
    head = "---\ntype: Task\nid: {}\ntitle: t\npri: LATER\nstate: {}\n{}created: 2026-10-08\nstale_after: " + PAST + "\n---\n\nbody\n"
    write(tmp_path, "tasks/CE-8-x.md", head.format("CE-8", "open", "status: deprecated\n"))  # deprecated alone: history
    write(tmp_path, "tasks/CE-9-x.md", head.format("CE-9", "closed", ""))  # closed alone: not live
    write(tmp_path, "docs/criteria.md", (
        "# Criteria\n\n| id | criterion | from | status | `stale_after` |\n|---|---|---|---|---|\n"
        f"| AC-1 | a | US-1 | manual | {PAST} |\n| AC-2 | b | US-1 | retired | {PAST} |\n"
        f"| AC-3 | c | US-1 | manual | `{FUTURE}` |\n| AC-4 | d | US-1 | tested | |\n\n"
        "| id | criterion | from | status |\n|---|---|---|---|\n| AC-5 | e | US-1 | manual |\n"
    ))
    entry = "## {}: r\n\n- **affects:** a\n- **why not eliminated:** w\n- **control:** c\n- **from:** CE-1, session 2026-10-08a\n{}\n"
    write(tmp_path, "docs/register.md", "# Register\n\n" + entry.format("INV-1", f"- **stale_after:** {PAST}") + entry.format("INV-2", f"- **stale_after:** {FUTURE}") + entry.format("INV-3", ""))
    went = "is live and went stale at 2026-11-01T11:59:00+00:00 (`stale_after`)"
    assert reds(fresh(tmp_path), "G-D4") == [  # G-D4's liveness lists are empty: freshness runs anyway
        f"tasks/CE-1-x.md: CE-1 {went}",
        "tasks/CE-4-x.md: CE-4: `stale_after: 2026-10-01` is not an absolute instant",
        "tasks/CE-5-x.md: CE-5: `stale_after: 2026-10-01T00:00:00` is not an absolute instant",
        f"tasks/CE-6-x.md: CE-6 {went}",
        f"docs/criteria.md: line 5: AC-1 {went}",
        f"docs/register.md: INV-1 {went}",
    ]
    [red] = [f for f in fresh(tmp_path).lint() if f.guard == "G-D4" and f.path == "docs/register.md"]
    assert red.remedy.startswith("re-check what it rests on")
    assert reds(fresh(tmp_path, off=["G-D4"]), "G-D4") == []  # off only with G-D4
    later = fresh(tmp_path)
    later.now = lambda: NOW - dt.timedelta(minutes=2)
    assert [f.path for f in later.lint() if f.guard == "G-D4"] == ["tasks/CE-4-x.md", "tasks/CE-5-x.md"]  # before the instant, nothing is stale


# -- G-D5 typed numbers (CE-33) ------------------------------------------------------------

COUNTED = """# Doc

LIVING. Kept current.

The 23 components by layer, and the seven steps of the round.
There are 12 open tasks, 1,157 tests and 40 new rows.
A quoted figure: `23 components`, "5 tests", \u201c9 checks\u201d.
Measured 2026-10-13c: 1157 tests pass.
A bound: at most 7 lines, at most 2 entries, more than 3 tasks, up to 4 files.
Narrative: two checks, one test; ids and sections are no counts: R6 tests, §6 rituals, G-D5 checks, 1.5 files, #3 rows.
Near misses: at most 2 rules, and the 23 checks here; 1234 tests on port 8080; nine checks, 23 Tests, 3 closed items.
Serial 123456-78-901 has 9 tasks.
> A quote holds 31 rows.
See ce33-false-reds-2026-10-13.md: 23 components.

```
40 tests in a transcript
```
"""


@pytest.mark.criterion("AC-75")
def test_g_d5_a_count_of_the_tree_typed_in_prose_is_red_and_p5_forms_pass(tmp_path):
    e = make(tmp_path, numbers=["docs"])
    write(tmp_path, "docs/a.md", COUNTED)
    assert reds(e, "G-D5") == [
        "docs/a.md: line 5: `23 components` is a hand-typed count of things in the tree",
        "docs/a.md: line 5: `seven steps` is a hand-typed count of things in the tree",
        "docs/a.md: line 6: `12 open tasks` is a hand-typed count of things in the tree",
        "docs/a.md: line 6: `1,157 tests` is a hand-typed count of things in the tree",
        "docs/a.md: line 6: `40 new rows` is a hand-typed count of things in the tree",
    ] + [f"docs/a.md: line 11: `{c}` is a hand-typed count of things in the tree" for c in ("23 checks", "1234 tests", "nine checks", "23 Tests", "3 closed items")] + [
        "docs/a.md: line 12: `9 tasks` is a hand-typed count of things in the tree",
        "docs/a.md: line 13: `31 rows` is a hand-typed count of things in the tree",
    ]
    [red, *_] = [f for f in e.lint() if f.guard == "G-D5"]
    assert red.remedy.startswith("delete the number and point at its home")
    # the nouns are configured: a research repo counts its runs
    assert reds(make(tmp_path, numbers=["docs"], count_nouns=["runs"]), "G-D5") == []
    write(tmp_path, "docs/a.md", "LIVING.\n\nWe did 14 runs.\n")
    assert reds(make(tmp_path, numbers=["docs"], count_nouns=["runs"]), "G-D5") == ["docs/a.md: line 3: `14 runs` is a hand-typed count of things in the tree"]
    for nouns, says in (([], "`count_nouns` is empty"), (["tests", "a b"], "holds 'a b', which is not a word")):
        with pytest.raises(Refusal, match=says):
            from_dict(config(numbers=["docs"], count_nouns=nouns))
    # an editor's BOM does not turn the frontmatter into prose
    (tmp_path / "docs/a.md").write_bytes("\ufeff---\nsource: the 3 tests run here\n---\nLIVING.\n".encode("utf-8"))
    assert reds(make(tmp_path, numbers=["docs"]), "G-D5") == []
    # the kit ships the engine's default nouns
    kit = tomllib.loads((B.KIT / B.TEMPLATE).read_text(encoding="utf-8"))
    assert tuple(kit["guards"]["count_nouns"]) == COUNT_NOUNS


@pytest.mark.criterion("AC-75")
def test_g_d5_a_frozen_or_active_plan_doc_is_provenance_and_a_list_of_only_those_checks_nothing(tmp_path):
    body = "\n\nThe 23 components.\n"
    write(tmp_path, "docs/frozen.md", "# F\n\nFROZEN 2026-10-12a." + body)
    write(tmp_path, "docs/plan.md", "# P\n\nACTIVE-PLAN for CE-1." + body)
    write(tmp_path, "docs/v0.1.md", "# Old" + body)
    e = make(tmp_path, numbers=["docs"], liveness_given={"docs/v0.*.md": "FROZEN"})
    assert reds(e, "G-D5") == ["context.toml: [guards] numbers (docs) holds no doc that is not FROZEN or ACTIVE-PLAN, so G-D5 checks nothing"]
    write(tmp_path, "docs/live.md", "# L\n\nLIVING." + body)
    assert reds(e, "G-D5") == ["docs/live.md: line 5: `23 components` is a hand-typed count of things in the tree"]
    assert "context.toml: [guards] numbers names gone.md, which does not exist" in reds(make(tmp_path, numbers=["docs", "gone.md"], liveness_given={"docs/v0.*.md": "FROZEN"}), "G-D5")
    assert reds(make(tmp_path), "G-D5") == [] and reds(make(tmp_path, numbers=["docs"], off=["G-D5"]), "G-D5") == []


# -- write-time prose checks (CE-63, INV-60) ---------------------------------------------------


def _set(e, text):
    return e.banner_set(text, e.banner().sha, session=S2, actor=ACTOR)


@pytest.mark.parametrize("text, guard", [
    ("- 2026-10-07b: what I did", "G-D8"),                    # a stacked banner line
    ("- the board holds 12 open tasks", "G-D5"),              # a hand-typed count
    ("- " + "a very long line " * 4, "G-D1"),                 # over the route's 40-character width
])
def test_banner_set_refuses_text_lint_would_fail_and_writes_nothing(tmp_path, text, guard):
    """Adhoc AAR entry 18: `banner set` stored a banner lint then rejected, and it took three
    more rounds to fix. The write now runs lint's own G-D1, G-D5 and G-D8 checks on the note it
    would store, and refuses, naming the guard and its remedy."""
    e = make(tmp_path, numbers=["HANDOFF.md"])
    before = (tmp_path / "HANDOFF.md").read_bytes()
    with pytest.raises(Refusal, match=rf"would make HANDOFF.md fail {guard}: .*nothing was written"):
        _set(e, text)
    assert (tmp_path / "HANDOFF.md").read_bytes() == before
    assert reds(e, guard) == []  # and lint agrees the stored note is clean


def test_banner_set_passes_a_clean_banner_and_ignores_failures_it_did_not_add(tmp_path):
    e = make(tmp_path, numbers=["HANDOFF.md"])
    out = _set(e, "- true now, again")
    assert out.startswith("banner replaced"), out
    note = tmp_path / "HANDOFF.md"
    note.write_text(note.read_text(encoding="utf-8") + "\n## 2026-10-07b old notes\n", encoding="utf-8")  # a hand edit lint reds
    assert reds(e, "G-D8")
    assert _set(e, "- still true").startswith("banner replaced")  # not this write's failure: lint reports it


def test_the_write_check_calls_lints_own_functions(tmp_path, monkeypatch):
    """One check, two callers: a change to the guard changes the refusal with it."""
    e = make(tmp_path)
    monkeypatch.setattr(G, "layer_failures", lambda rel, text: [G.Failure("G-D8", rel, "planted", "remedy")] if "planted" in text else [])
    assert reds(e, "G-D8") == []
    with pytest.raises(Refusal, match="fail G-D8: planted"):
        _set(e, "- planted")
    (tmp_path / "HANDOFF.md").write_text("# Note\n\n## Banner (2026-10-08a)\n\n- planted\n", encoding="utf-8")
    assert reds(e, "G-D8") == ["HANDOFF.md: planted"]  # lint reads the same function


def test_guards_off_switches_the_write_check_off_too(tmp_path):
    e = make(tmp_path, off=["G-D8"])
    assert _set(e, "- 2026-10-07b: what I did").startswith("banner replaced")


def test_session_close_refuses_a_digest_line_lint_would_fail(tmp_path):
    e = make(tmp_path)
    cfg = config()
    cfg["routes"].append({"component": "Ledger", "path": "ledger.md", "mode": "append-only", "max_width": 70})
    cfg["working"]["ledger"] = "ledger.md"
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    e = Engine(tmp_path)
    key = e.session_start(actor=ACTOR)
    e.banner_set("- true now", e.banner().sha, session=key, actor=ACTOR)  # a banner written under CE-195, so the close may keep it
    before = (tmp_path / "ledger.md").read_bytes()
    with pytest.raises(Refusal, match="would make ledger.md fail G-D1"):
        e.session_close(key, actor=ACTOR, rows="none", summary=["x" * 80], receipts={"guards": "gate 3 passed", "read": "board"})
    assert (tmp_path / "ledger.md").read_bytes() == before


def test_the_write_check_matches_failures_with_their_numbers_blanked_as_a_multiset(tmp_path):
    """A failure already there passes though its line number moves; one more of the same kind
    is refused; a FROZEN note is not counted, as lint does not count it."""
    e = make(tmp_path, numbers=["HANDOFF.md"])
    note = tmp_path / "HANDOFF.md"
    note.write_text("# Note\n\n## Banner (2026-10-08a)\n\n- true now\n\n## Board\n\n12 tasks\n", encoding="utf-8")  # G-D5 already red
    assert reds(e, "G-D5")
    assert _set(e, "- true now\n- and this").startswith("banner replaced")  # the old count's line moved: not new
    with pytest.raises(Refusal, match=r"fail G-D5: line \d+: `\d+ tasks`"):
        _set(e, "- 3 tasks are left")  # a second count of the same noun: one more than there was
    note.write_text("# Note\n\nFROZEN 2026-10-01: kept as it was.\n\n## Banner (2026-10-08a)\n\n- true now\n", encoding="utf-8")
    assert _set(e, "- 3 tasks are left").startswith("banner replaced") and not [r for r in reds(e, "G-D5") if r.startswith("HANDOFF.md")]


def test_a_note_still_over_its_cap_may_shrink(tmp_path):
    """The stored note is over its line cap already; a banner that shortens it is no new failure."""
    e = make(tmp_path)
    (tmp_path / "HANDOFF.md").write_text("# Note\n\n## Banner (2026-10-08a)\n\n" + "".join(f"- fact {i}\n" for i in range(6)), encoding="utf-8")
    assert reds(e, "G-D1")
    assert _set(e, "- fact 1\n- fact 2\n- fact 3\n- fact 4").startswith("banner replaced") and reds(e, "G-D1")


# -- the shared prose reader (CE-61, INV-61) ---------------------------------------------------


def _lines(text: str) -> list[str]:
    return [line for _, line in G.prose(text)]


def test_prose_reads_frontmatter_only_when_it_is_yaml_key_lines_that_close():
    assert _lines("---\ntitle: x\ndeps: []\n  - wrapped\n# a comment\n\n---\nbody\n") == ["body", ""]
    # a thematic break, then prose, then another break: all of it is prose
    assert _lines("---\nThe 23 components are listed here.\n---\nbody\n") == ["---", "The 23 components are listed here.", "---", "body", ""]
    # a key line followed by prose is not frontmatter either, nor a block with no key line, nor one never closed
    assert "a sentence" in _lines("---\nnote: x\na sentence\n---\n")
    assert _lines("---\n\n---\nbody") == ["---", "", "---", "body"]
    assert _lines("---\ntitle: x\nbody") == ["---", "title: x", "body"]


def test_prose_a_fence_closes_only_on_its_own_marker_at_least_as_long():
    assert _lines("```\n~~~\nhidden\n```\nshown") == ["shown"]
    assert _lines("~~~\n```\nhidden\n~~~\nshown") == ["shown"]
    assert _lines("````\n```\nhidden\n````\nshown") == ["shown"]
    # a fence line with an info string does not close; an inline ``` run with a backtick after it opens nothing
    assert _lines("```py\n```py\nhidden\n```\nshown") == ["shown"]
    assert _lines("``` a `b` c\nshown") == ["``` a `b` c", "shown"]


def test_a_doc_opening_with_a_thematic_break_is_still_read_by_its_guards(tmp_path):
    e = make(tmp_path, numbers=["docs"])
    write(tmp_path, "docs/a.md", "---\nThe 23 components.\n---\nLIVING.\n")
    assert reds(e, "G-D5") == ["docs/a.md: line 2: `23 components` is a hand-typed count of things in the tree"]
    write(tmp_path, "docs/a.md", "LIVING.\n\n```\n~~~\n```\nThe 23 components.\n")
    assert reds(e, "G-D5") == ["docs/a.md: line 6: `23 components` is a hand-typed count of things in the tree"]


# -- G-D15 control bytes (CE-247, DEC-429) --------------------------------------------------


def _g_d15_engine(tmp_path, **guards) -> Engine:
    """The test config plus an append-only decision kind (its bodies are hash-pinned) under ``decisions``."""
    cfg = config(**guards)
    cfg["kinds"]["decision"] = {"type": "Decision", "prefix": "DEC", "dir": "decisions", "mode": "append-only", "required": ["title"]}
    (tmp_path / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text("# Note\n\n## Banner (2026-10-08a)\n\n- true now\n", encoding="utf-8")
    (tmp_path / "docs").mkdir(exist_ok=True)
    return Engine(tmp_path)


def _stamped(tmp_path, rid: str, body: str, stamp_of: str | None = None) -> str:
    """A stamped append-only decision file holding ``body`` as written, byte for byte, with the hash of ``stamp_of``
    (default: the body) so the hash matches or, given other text, does not. Returns its repo-relative path."""
    from context_engine import okf

    doc = okf.new_document({"type": "Decision", "id": rid, "title": "x"}, body)
    doc.set("body_sha", okf.body_sha(okf.new_document({}, stamp_of).body if stamp_of is not None else doc.body))
    rel = f"decisions/{rid}-x.md"
    (tmp_path / "decisions").mkdir(exist_ok=True)
    (tmp_path / rel).write_bytes(doc.render().encode("utf-8"))
    return rel


TASK_C0 = "---\nid: CE-1\ntype: Task\ntitle: t\npri: LATER\nstate: open\ncreated: 2026-10-08\n---\n\nbody\x1b here\n"


@pytest.mark.criterion("AC-251")
def test_g_d15_a_c0_byte_in_a_routed_doc_or_record_is_red_naming_line_and_byte(tmp_path):
    e = _g_d15_engine(tmp_path)
    assert reds(e, "G-D15") == []
    (tmp_path / "docs" / "a.md").write_bytes(b"one\ntwo\nth\x01ree and \x02 and \x7f\n")
    (tmp_path / "tasks").mkdir()
    (tmp_path / "tasks" / "CE-1-t.md").write_bytes(TASK_C0.encode("utf-8"))
    assert reds(e, "G-D15") == [
        "tasks/CE-1-t.md: line 10, byte 5: control byte 0x1b",
        "docs/a.md: line 3, byte 3: control byte 0x01 (and 2 more)",
    ]
    remedy = [f for f in e.lint() if f.guard == "G-D15"][0].remedy
    assert "delete it or replace it with a space" in remedy


@pytest.mark.criterion("AC-251")
def test_g_d15_tab_lf_cr_and_non_ascii_text_are_not_control_bytes(tmp_path):
    e = _g_d15_engine(tmp_path)
    (tmp_path / "docs" / "a.md").write_bytes("a\tb\r\nc — d 世界 \u0085 \u009f\r\n".encode("utf-8"))
    assert reds(e, "G-D15") == []  # CRLF, TAB, an em dash, CJK and C1 controls (two UTF-8 bytes of 0x80 and up) all pass


@pytest.mark.criterion("AC-251")
def test_g_d15_a_stamped_append_only_body_with_a_matching_hash_is_a_notice_not_a_red(tmp_path):
    from context_engine import ops

    e = _g_d15_engine(tmp_path)
    rel = _stamped(tmp_path, "DEC-1", "first line\nsecond \x01 line\n")
    assert reds(e, "G-D15") == []
    [note] = G.control_notices(e)
    assert note == (f"- G-D15 notice: {rel}: line 9, byte 8: control byte 0x01 in a stamped body, which no edit changes "
                    f"(lint does not fail it; every record write refuses a new one, CE-247)")
    code, out = ops.lint(e, ops.Caller(session=S1, actor=ACTOR))
    assert out.splitlines()[-1] == note and not any(ln.startswith("G-D15 ") for ln in out.splitlines())  # every plain lint prints it, as no failure
    assert e.deprecated_config() == [note]  # and orient does
    # [guards] off silences the notice too
    quiet = _g_d15_engine(tmp_path, off=["G-D15"])
    assert G.control_notices(quiet) == []


@pytest.mark.criterion("AC-251")
def test_g_d15_a_stamped_body_whose_hash_does_not_match_or_a_frontmatter_byte_stays_red(tmp_path):
    e = _g_d15_engine(tmp_path)
    rel = _stamped(tmp_path, "DEC-1", "first line\nsecond \x01 line\n", stamp_of="first line\nsecond line\n")
    assert reds(e, "G-D15") == [f"{rel}: line 9, byte 8: control byte 0x01"]
    assert G.control_notices(e) == []
    ok = _stamped(tmp_path, "DEC-2", "fine body\n")
    p = tmp_path / ok
    p.write_bytes(p.read_bytes().replace(b"title: x", b"title: x\x7fy"))  # a frontmatter byte: an operation can fix it
    assert [r for r in reds(e, "G-D15") if r.startswith(ok)] == [f"{ok}: line 4, byte 9: control byte 0x7f"]
    # a record of a mode with no pinned body stays red whatever its frontmatter says
    (tmp_path / "tasks").mkdir()
    (tmp_path / "tasks" / "CE-1-t.md").write_bytes(TASK_C0.replace("state: open", "state: open\nbody_sha: abc").encode("utf-8"))
    assert reds(e, "G-D15")[0] == "tasks/CE-1-t.md: line 11, byte 5: control byte 0x1b"


@pytest.mark.criterion("AC-251")
def test_g_d15_a_doc_write_and_every_record_write_refuse_a_new_control_byte(tmp_path):
    e = _g_d15_engine(tmp_path)
    before = (tmp_path / "HANDOFF.md").read_bytes()
    with pytest.raises(Refusal, match=r"would make HANDOFF.md fail G-D15: line \d+, byte \d+: control byte 0x01.*nothing was written"):
        _set(e, "- a \x01 byte")
    assert (tmp_path / "HANDOFF.md").read_bytes() == before
    fields = {"title": "t", "pri": "LATER", "state": "open", "created": dt.date(2026, 10, 8)}
    with pytest.raises(Refusal, match=r"would carry a control byte \(0x1b, line 10, byte 5\)"):
        e.store.new("task", fields, "body\x1b here", **W)
    assert not list(tmp_path.glob("tasks/*.md"))
    rel = _stamped(tmp_path, "DEC-1", "clean body\n")
    n = (tmp_path / rel).read_bytes()
    with pytest.raises(Refusal, match="would carry a control byte"):
        e.store.amend("DEC-1", "an amendment with a \x07 bell", **W)
    with pytest.raises(Refusal, match="would carry a control byte"):
        e.store.correct("DEC-1", "clean", "ins\x02ert", **W)
    assert (tmp_path / rel).read_bytes() == n
    # a record that already holds one is not stuck: a clean amendment is taken
    _stamped(tmp_path, "DEC-2", "old \x01 byte\n")
    e.store.amend("DEC-2", "a clean amendment", **W)
    assert reds(e, "G-D15") == []


@pytest.mark.criterion("AC-251")
def test_g_d15_off_silences_it(tmp_path):
    e = _g_d15_engine(tmp_path, off=["G-D15"])
    (tmp_path / "docs" / "a.md").write_bytes(b"x\x01\n")
    assert [f for f in e.lint() if f.guard == "G-D15"] == []


@pytest.mark.criterion("AC-251")
def test_g_d15_flags_exactly_the_c0_bytes_and_del_less_tab_lf_cr():
    from context_engine import okf

    flagged = {b for b in range(256) if okf.control_hits(bytes([b]))}
    assert flagged == {*range(0x00, 0x09), 0x0B, 0x0C, *range(0x0E, 0x20), 0x7F}
    assert okf.control_hits(b"ab\ncd\x01e\n\x1f") == [(2, 3, 0x01), (3, 1, 0x1F)]  # line and byte in the line, from 1


# -- a citation of a scratch file (CE-370) ----------------------------------------------


@pytest.mark.criterion("AC-307")
@pytest.mark.parametrize(
    "text, expect",
    [
        ("see `.scratch/a/notes.md`", [".scratch/a/notes.md"]),
        ("see .scratch/notes.md.", [".scratch/notes.md"]),
        (r"see C:\repo\.scratch\a\log.txt: twice", [r".scratch\a\log.txt"]),
        ("in /tmp/x/scratchpad/lanes/a.md and .scratch/b.json", ["/tmp/x/scratchpad/lanes/a.md", ".scratch/b.json"]),
        ("see .scratch/a.md:12, `.scratch/b.tar.gz#part`, .scratch/c.py::f and .scratch/d.md:3-9.", [".scratch/a.md", ".scratch/b.tar.gz", ".scratch/c.py", ".scratch/d.md"]),
        ("[x](https://example.com/o/scratchpad/a.md) and https://example.com/.scratch/a.md, but file:///tmp/scratchpad/a.md", ["file:///tmp/scratchpad/a.md"]),
        ("delete `.scratch/`, .scratch/x/ and .scratch/<sha>/a.md, or `.scratch/*.md`", []),
        ("docs/scratch/a.md and my.scratch/a.md and the word scratchpad", []),
        ("```\ncat .scratch/a.md\n```\n\n> said of .scratch/a.md\n", []),
        ("see .scratch/a.md- now", [".scratch/a.md"]),  # CE-376: what trails a path does not hide it
        ("see .scratch/a.md\u2014see below", [".scratch/a.md"]),
        ("see _.scratch/a.md_ now", [".scratch/a.md"]),
        ("in .scratch/v0.6 and .scratch/v0.6-notes, and my.scratch/a.md", []),  # CE-376: a dotted directory is no file
        ("read .scratch/v1-final.md", [".scratch/v1-final.md"]),
        ("in .scratch/run.7z, .scratch/a.3GP and .scratch/v0.7z1", [".scratch/run.7z", ".scratch/a.3GP"]),  # CE-385
    ],
)
def test_scratch_cites_finds_files_not_directories(text, expect):
    assert G.scratch_cites(text) == expect
