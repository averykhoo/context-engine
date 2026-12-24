"""CE-325 (DEC-446): the by-hand runbook is one file per operation. `manual-mode.md` is their stitch
(`context_engine.manual`, written by `tools/stitch_manual_mode.py`); every file is an operation, a
shared part or the skeleton; each opens with its preamble; the lint rules sit in their family's file.
These read the kit's copies only (the repo's are tied to them by test_kit.py)."""

import re
import shutil
from pathlib import Path

import pytest

from context_engine import commit, criteria, guards, manual, store, working
from context_engine.bootstrap import KIT
from context_engine.config import LINT_IDS
from test_runbook import cli_operations

RUNBOOKS = KIT / "docs" / "runbooks"
DIR = RUNBOOKS / "manual-mode"


def _files() -> set[str]:
    return {p.name for p in DIR.glob("*.md")}


@pytest.mark.criterion("AC-266")
def test_the_stitched_runbook_is_its_files_stitched():
    assert manual.stitch(DIR).encode("utf-8") == (RUNBOOKS / "manual-mode.md").read_bytes(), "run tools/stitch_manual_mode.py"


def test_every_file_is_an_operation_or_shared_and_is_stitched_once():
    want = {manual.op_file(op) for op in cli_operations()} | set(manual.SHARED) | {manual.SKELETON}
    assert _files() == want, (sorted(_files() - want), sorted(want - _files()))
    links = [m.group(1) for line in (DIR / manual.SKELETON).read_text(encoding="utf-8").split("\n") if (m := manual.LINK_LINE.match(line))]
    assert sorted(links) == sorted(want - {manual.SKELETON}), "each file is linked exactly once from the skeleton"
    stray = [m for m in re.findall(r"\]\(([^)#]*\.md)", (DIR / manual.SKELETON).read_text(encoding="utf-8")) if m not in want | {"../procedures.md"}]
    assert stray == [], f"the skeleton links a file that is not one of the directory's: {stray}"


def test_every_file_opens_with_its_preamble():
    bad = []
    for name in sorted(_files() - {manual.SKELETON}):
        lines = (DIR / name).read_text(encoding="utf-8").split("\n")
        if lines[0] != manual.preamble(name) or lines[1] != "":
            bad.append(name)
    assert bad == [], f"line 1 is manual.preamble(name) and line 2 is empty: {bad}"


def test_each_lint_family_file_leads_only_its_own_guards():
    for fam in manual.LINT_FAMILIES:
        text = (DIR / f"lint-g-{fam}.md").read_text(encoding="utf-8")
        led = re.findall(r"^- \*\*(G-[A-Z])\d*", text, re.M)
        assert led, f"lint-g-{fam}.md leads no guard"
        assert {g[2].lower() for g in led} == {fam}, (fam, sorted(set(led)))
    every = "\n".join((DIR / f"lint-g-{f}.md").read_text(encoding="utf-8") for f in manual.LINT_FAMILIES) + (DIR / "lint.md").read_text(encoding="utf-8")
    assert [i for i in LINT_IDS if f"**{i}**" not in every] == [], "every guard id lint reports is named in bold"


def test_every_by_hand_path_the_engine_cites_exists():
    """A remedy that sends an agent to `docs/runbooks/manual-mode/<file>.md` must send it to a file
    the kit ships, and the engine must cite some (so the scan is not vacuous)."""
    cited = set()
    for mod in (commit, criteria, guards, store, working):  # the modules that word remedies; each read alone, not the directory
        cited |= set(re.findall(r"docs/runbooks/manual-mode/([A-Za-z0-9_<>-]+\.md)", Path(mod.__file__).read_text(encoding="utf-8")))
    assert len(cited) >= 8, cited
    assert sorted(c for c in cited if c not in _files()) == [], "an engine remedy cites a by-hand file the kit does not ship"


def test_the_import_page_cites_the_steps_of_task_new_it_means():
    """`task import` sends its reader to steps of `task new` by number (CE-326): the kept id's step,
    then the path's and the frontmatter's, so a step added there must move the numbers here."""
    steps = {int(n): lead for n, lead in re.findall(r"^(\d+)\. (\w+)", (DIR / "task-new.md").read_text(encoding="utf-8"), re.M)}
    text = (DIR / "task-import.md").read_text(encoding="utf-8")
    cited = [[steps.get(int(n)) for n in re.findall(r"\d+", c)] for c in re.findall(r"§ context-engine task new steps? (\d+(?: and \d+)?)", text)]
    assert cited == [["Id"], ["File", "Frontmatter"]]


def _adopter(tmp_path, monkeypatch) -> Path:
    """A repo holding the kit's per-operation files, as the current directory."""
    shutil.copytree(DIR, tmp_path / manual.DIR)
    monkeypatch.chdir(tmp_path)
    return tmp_path / manual.DIR


@pytest.mark.criterion("AC-266")
def test_an_adopters_edit_reaches_the_stitched_runbook(tmp_path, monkeypatch, capsys):
    src = _adopter(tmp_path, monkeypatch)
    with open(src / "task-close.md", "ab") as f:
        f.write(b"\nOurs: tell the lead.\n")
    assert manual.main([]) == 0
    out = (tmp_path / manual.STITCHED).read_bytes()
    assert b"Ours: tell the lead." in out and out == manual.stitch(src).encode("utf-8")
    capsys.readouterr()
    assert manual.main([]) == 0 and "already" in capsys.readouterr().out


@pytest.mark.criterion("AC-266")
@pytest.mark.parametrize("case", ["unlinked", "crlf", "deleted", "empty", "argument"])
def test_the_stitch_command_refuses_and_leaves_the_file(tmp_path, monkeypatch, case):
    src = _adopter(tmp_path, monkeypatch)
    (tmp_path / manual.STITCHED).write_bytes(b"mine")
    argv = []
    if case == "unlinked":
        (src / "my-op.md").write_bytes(b"LIVING.\n\ntext\n")
    elif case == "crlf":
        (src / "task-close.md").write_bytes(b"LIVING.\r\n\r\ntext\r\n")
    elif case == "deleted":
        (src / "task-close.md").unlink()
    elif case == "empty":
        shutil.rmtree(src)
        src.mkdir()
    else:
        argv = ["--help"]
    assert manual.main(argv) == 2
    assert (tmp_path / manual.STITCHED).read_bytes() == b"mine"
