"""The config's guard ids (config.py::LINT_IDS): every id a lint failure can carry is one
`[guards] off` may name and `coverage` reads as built (CE-6, AC-168)."""

import datetime as dt
import re
from pathlib import Path

import pytest

import context_engine
from context_engine.config import LINT_IDS, from_dict
from context_engine.decisions import AGENT_AMEND_REFUSED_FROM
from context_engine.errors import Refusal

from test_working import CONFIG

FAILURE_ID_RE = re.compile(r"""\bFailure\(\s*["']([A-Za-z][\w-]*)["']""")


def _emitted() -> dict[str, str]:
    """Each guard id a `Failure("<id>", ...)` in the engine's source names, with the first file naming it."""
    found: dict[str, str] = {}
    for p in sorted(Path(context_engine.__file__).parent.glob("*.py")):
        for m in FAILURE_ID_RE.finditer(p.read_text(encoding="utf-8")):
            found.setdefault(m[1], p.name)
    return found


@pytest.mark.criterion("AC-168")
def test_every_guard_id_a_lint_failure_carries_is_in_lint_ids():
    found = _emitted()
    assert {"G-D0", "G-W7", "G-W9"} <= set(found), sorted(found)  # the scan finds what it must, so an empty one cannot pass
    missing = {i: f for i, f in found.items() if i not in LINT_IDS}
    assert not missing, f"lint can report {missing}, which config.LINT_IDS lacks: `[guards] off` cannot name them and coverage misreads them"
    for gid in found:
        assert from_dict({**CONFIG, "guards": {"off": [gid]}}).guards.off == (gid,)  # `[guards] off` takes each one


@pytest.mark.criterion("AC-334")
def test_session_stats_is_a_switch_that_is_on_by_default():
    """CE-392: `[working] session_stats` takes true or false and nothing else."""
    assert from_dict(CONFIG).working.session_stats is True
    assert from_dict({**CONFIG, "working": {**CONFIG["working"], "session_stats": False}}).working.session_stats is False
    with pytest.raises(Refusal, match="session_stats"):
        from_dict({**CONFIG, "working": {**CONFIG["working"], "session_stats": "no"}})


def test_agent_amend_from_takes_a_real_date_no_earlier_than_the_engines_cutoff():
    """CE-405: `[guards] agent_amend_from` cannot be a typo or a day that widens what is excused backwards."""
    load = lambda v: from_dict({**CONFIG, "guards": {"agent_amend_from": v}}).guards.agent_amend_from
    assert from_dict(CONFIG).guards.agent_amend_from == ""
    for good in ("", AGENT_AMEND_REFUSED_FROM, "2027-01-31"):
        assert load(good) == good
    for bad in ("2027-02-30", "20270101", "2027-1-5", "2027-01-05T00:00:00", "soon", "2027-01-05 ", "2026-12-08", "2000-01-01"):
        with pytest.raises(Refusal, match="agent_amend_from") as r:
            load(bad)
        assert AGENT_AMEND_REFUSED_FROM in r.value.remedy, bad
    with pytest.raises(Refusal, match="`agent_amend_from` is date .*, not str"):  # an unquoted TOML date
        load(dt.date(2027, 1, 5))
