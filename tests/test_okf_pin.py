"""The OKF v0.3 pin and G-D14 (CE-269, DEC-372, AC-225): a key OKF defines keeps its shape, a
list-valued `superseded_by` is read and only noticed for one release, and the engine states the
spec version it follows."""

import datetime as dt
import re
from pathlib import Path

import pytest

from context_engine import okf
from context_engine.working import Engine

from conftest import _toml

S = "2026-12-02a"
ROOT = Path(__file__).resolve().parent.parent
BOARD = {"enums": {"state": ["open", "closed"], "pri": ["NOW", "NEXT", "LATER", "SOMEDAY"]}, "types": {"created": "date", "moved": "key", "updated": "key", "closed": "key", "deps": "list"}}


def _config(decision_types: dict | None = None) -> dict:
    return {
        "engine": {"oplog": "ops.jsonl", "lockfile": ".context/engine.lock", "bundles": ["decisions", "tasks"], "commit": "off"},
        "kinds": {
            "task": {"type": "Task", "prefix": "CE", "dir": "tasks", "mode": "replaced", "required": ["title", "pri", "state", "created"], **BOARD},
            "decision": {"type": "Decision", "prefix": "DEC", "dir": "decisions", "mode": "append-only", "required": ["title", "actor", "decided", "session", "decision_status"],
                         "enums": {"decision_status": ["BUILT", "PROVISIONAL", "SUPERSEDED", "REJECTED"]},
                         "types": decision_types or {"decided": "date", "session": "key", "tags": "list", "supersedes": "list", "superseded_by": "list"}},
        },
        "working": {"ledger": "ledger.md", "handoff": "HANDOFF.md", "board": ["task"], "task": "task", "decision": "decision"},
    }


def _decision(n: int, extra: str = "") -> str:
    return (f"---\ntype: Decision\nid: DEC-{n}\ntitle: \"d{n}\"\nactor: owner\ndecision_status: PROVISIONAL\ndecided: 2026-12-02\nsession: {S}\n{extra}---\n\nbody\n")


def _repo(root: Path, records: dict[int, str], config: dict | None = None) -> Engine:
    root.mkdir(parents=True, exist_ok=True)
    (root / "context.toml").write_text(_toml(config or _config()), encoding="utf-8")
    (root / "decisions").mkdir(exist_ok=True)
    for n, extra in records.items():
        (root / "decisions" / f"DEC-{n}-d.md").write_text(_decision(n, extra), encoding="utf-8")
    return Engine(root, today=lambda: dt.date(2026, 12, 2))


def _reds(e: Engine) -> list[str]:
    return [f"{f.path}: {f.message}" for f in e.lint() if f.guard == "G-D14"]


OLD = {1: "status: deprecated\nsuperseded_by: [DEC-2]\n", 2: "supersedes: [DEC-1]\n"}


@pytest.mark.criterion("AC-225")
def test_a_list_valued_superseded_by_is_read_and_noticed_not_red(tmp_path):
    e = _repo(tmp_path, OLD)
    assert _reds(e) == []
    notices = "\n".join(e.deprecated_config())
    assert "decision.superseded_by" in notices and 'superseded_by = "path"' in notices, notices
    assert "1 record(s) hold `superseded_by` as a list (DEC-1)" in notices and "record migrate superseded_by" in notices, notices
    text = e.orient(S)
    assert "## Deprecated config: tell the owner" in text and "record migrate superseded_by" in text, text


@pytest.mark.criterion("AC-225")
def test_with_the_window_emptied_the_old_shape_is_red_where_the_notice_was(tmp_path, monkeypatch):
    e = _repo(tmp_path, OLD)
    monkeypatch.setattr(okf, "DEPRECATED_SHAPES", {})
    reds = _reds(e)
    assert any(r.startswith("context.toml: [kinds.decision] types `superseded_by` as `list`") for r in reds), reds
    assert any(r.startswith("decisions/DEC-1-d.md: DEC-1: `superseded_by` is a list") for r in reds), reds
    assert e.deprecated_config() == []


@pytest.mark.criterion("AC-225")
def test_a_config_type_that_cannot_hold_the_shape_is_red(tmp_path):
    types = {"decided": "date", "session": "key", "tags": "str", "superseded_by": "list"}
    reds = _reds(_repo(tmp_path, {}, _config(types)))
    assert reds == ["context.toml: [kinds.decision] types `tags` as `str`, but OKF v0.3 defines `tags` as a list"], reds


@pytest.mark.criterion("AC-225")
def test_a_record_value_of_the_wrong_shape_is_red(tmp_path):
    reds = _reds(_repo(tmp_path, {1: "generated: claude\n"}))
    assert len(reds) == 1 and reds[0].startswith("decisions/DEC-1-d.md: DEC-1: `generated` is a str, but OKF v0.3 defines it as a mapping"), reds
    reds = _reds(_repo(tmp_path / "b", {1: "title2: x\nstatus: [a]\n"}))
    assert len(reds) == 1 and "`status`" in reds[0], reds


@pytest.mark.criterion("AC-225")
def test_a_scalar_list_key_a_bare_mapping_and_empty_values_are_taken(tmp_path):
    extra = "tags: one\nverified: {by: \"human:a\", at: 2026-12-02T10:00:00+08:00}\nsources: []\nresource:\ngenerated: {by: x}\n"
    assert _reds(_repo(tmp_path, {1: extra})) == []


@pytest.mark.criterion("AC-225")
def test_every_okf_key_the_engine_writes_is_reviewed():
    """A key the engine writes that OKF v0.3 defines was checked against its shape: a new `.set("<key>"`
    of a defined key must be added here by a reader of DEFINED_KEYS (an engine-written key, no runtime hook)."""
    reviewed = {"status", "superseded_by"}
    found = set()
    for src in (ROOT / "src" / "context_engine").glob("*.py"):
        found |= set(re.findall(r"\.set\(\"([a-z_]+)\"", src.read_text(encoding="utf-8")))
    written = found & set(okf.DEFINED_KEYS)
    assert written == reviewed, f"the engine writes OKF-defined keys {sorted(written - reviewed)} that no one reviewed; and {sorted(reviewed - written)} no longer"


@pytest.mark.criterion("AC-225")
def test_the_pin_names_v0_3_and_superseded_by_is_a_path():
    assert okf.SPEC_VERSION == "0.3"
    assert okf.DEFINED_KEYS["superseded_by"] == "path"
    assert "G-D14" in __import__("context_engine.config", fromlist=["LINT_IDS"]).LINT_IDS


@pytest.mark.criterion("AC-229")
@pytest.mark.parametrize("line", ['okf_version: "0.2"', "okf_version: 0.3"])
def test_a_bundle_index_declaring_another_version_or_an_unquoted_one_is_red(tmp_path, line):
    e = _repo(tmp_path, {})
    (tmp_path / "decisions" / "index.md").write_text(f"---\n{line}\n---\n\n# Records\n", encoding="utf-8")
    reds = _reds(e)
    assert len(reds) == 1 and reds[0].startswith("decisions/index.md: `okf_version` is"), reds


@pytest.mark.criterion("AC-229")
def test_a_bundle_index_with_the_pinned_version_or_no_index_is_green(tmp_path):
    e = _repo(tmp_path, {})
    assert _reds(e) == []
    (tmp_path / "decisions" / "index.md").write_text('---\nokf_version: "0.3"\ntitle: t\n---\n\n# Records\n', encoding="utf-8")
    assert _reds(e) == []


@pytest.mark.criterion("AC-229")
def test_a_stored_decision_index_that_is_a_bundle_root_index_is_replaced_not_removed(tmp_path):
    cfg = _config()
    cfg["working"]["decision_index"] = "decisions/index.md"
    e = _repo(tmp_path, {}, cfg)
    (tmp_path / "decisions" / "index.md").write_text('---\nokf_version: "0.3"\n---\n\n# Records\n', encoding="utf-8")
    notice = "\n".join(e.deprecated_config())
    assert "replace the listing in decisions/index.md with the bundle metadata" in notice and "git rm" not in notice, notice
