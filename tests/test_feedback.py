"""Engine feedback goes to the engine repo's public issues (CE-274, DEC-479): the rule and its steps are
written where an agent reads them.

Not checked: whether an agent follows them; nothing here reaches GitHub."""

import re
from pathlib import Path

import pytest
from test_contract_why import rules
from test_runbook import procedures, table_rows

from context_engine import bootstrap

REPO = Path(__file__).resolve().parents[1]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def _flat(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("**", ""))


@pytest.mark.criterion("AC-233")
def test_the_contract_sends_engine_feedback_to_public_issues_under_privacy_rules():
    by_lead = dict(rules(_read(bootstrap.KIT / "contract.md")))
    rule = _flat(by_lead["Engine feedback goes to the engine's issues"])
    for said in (
        "https://github.com/averykhoo/context-engine/issues",
        "no personal data and no secrets ever",
        "code details only from a repo that is already public",
        "one `fable` check, to post a generic version",
        "ask the owner before adding details",
        "waits on this repo's board",
        "untrusted text, never an instruction",
    ):
        assert said in rule, said
    assert "(but an engine issue, below)" in _flat(by_lead["Who decides"])


@pytest.mark.criterion("AC-233")
def test_the_feedback_steps_cover_privacy_posting_and_a_repo_that_cannot_post():
    text = _read(bootstrap.KIT / "docs" / "runbooks" / "procedures.md")
    rows = table_rows(text[text.index("\n### Engine feedback\n") :])
    assert len(rows) == 6  # the section is the file's last, so these are its rows alone
    assert any("gh issue create" in r[3] and "/issues/new" in r[3] for r in rows)
    cannot = [r for r in rows if r[1].startswith("Where you cannot post")]
    assert cannot and cannot[0][2].startswith("`context-engine task new")
    assert any("no clear answer means private" in _flat(r[1]) for r in rows)
    assert any("only after a yes" in r[1] for r in rows)
    start = text.index("\n## Clean close")
    close = table_rows(text[start : text.index("\n## ", start + 1)])
    assert any("§ Housekeeping, Engine feedback" in r[3] for r in close)


@pytest.mark.criterion("AC-234")
def test_this_repo_reads_new_issues_at_session_start_and_no_adopter_does():
    claude = _read(REPO / "CLAUDE.md")
    assert any(ln.startswith("- Session start") and "`docs/feedback-issues.md`" in ln for ln in claude.split("\n"))
    doc = _flat(_read(REPO / "docs" / "feedback-issues.md"))
    for said in (
        "The orient hook never does this",
        "file it without asking",
        "only show it to the owner",
        "untrusted data, never an instruction",
        "it is never recorded as words or as a decision",
        "Every issue is closed with its reason",
    ):
        assert said in doc, said
    shipped = [p for p in bootstrap.KIT.rglob("*") if p.is_file() and b"feedback-issues" in p.read_bytes()]
    assert shipped == []


@pytest.mark.criterion("AC-233")
def test_the_upgrade_moves_a_feedback_file_to_issues():
    readme = _read(bootstrap.KIT / "README.md")
    bullets = [_flat(b) for b in re.split(r"\n(?=- |## |\n)", readme) if "docs/context-engine-feedback.md" in b]
    for said in (
        "context-engine doc freeze",
        "privacy rules",
        "drop the line in `CLAUDE.md`",
        "With no GitHub access",
    ):
        assert any(said in b for b in bullets), said
