"""tools/ is one maintained place for scripts (CE-279, US-29; DEC-192): every script is listed once
in tools/README.md as maintained or historical, and none hard-codes a session key (a stale wrapper
that did ran in 2026-12-06b)."""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
TOOLS = REPO / "tools"
ROW = re.compile(r"^\| `([^`]+\.py)` \| (maintained|historical) \|", re.M)
KEY = re.compile(r"""CE_SESSION["']?\]?\s*[:=]\s*f?["']\d{4}-\d{2}-\d{2}|CE_SESSION=\d{4}-""")


def _listed() -> list[tuple[str, str]]:
    return ROW.findall((TOOLS / "README.md").read_text(encoding="utf-8"))


@pytest.mark.criterion("AC-243")
def test_every_tool_is_listed_once_as_maintained_or_historical():
    names = [n for n, _ in _listed()]
    on_disk = sorted(p.name for p in TOOLS.glob("*.py"))
    assert sorted(names) == on_disk, (sorted(set(on_disk) ^ set(names)), "list each script once in tools/README.md")


@pytest.mark.criterion("AC-243")
def test_a_sabotage_script_is_historical_and_a_maintained_one_is_not_a_sabotage_script():
    for name, status in _listed():
        assert (status == "historical") == name.startswith("sabotage_ce"), name


@pytest.mark.criterion("AC-243")
def test_no_tool_hard_codes_a_session_key():
    hits = [p.name for p in TOOLS.glob("*.py") if KEY.search(p.read_text(encoding="utf-8"))]
    assert hits == [], f"{hits} write a session key into their source: read CE_SESSION from the environment"
