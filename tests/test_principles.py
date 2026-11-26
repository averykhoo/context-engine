"""The framework's principles (FRAMEWORK §1, P3): numbered from P1 with no gap or repeat, the
ones code, the contract and the runbooks cite keep their numbers, the section table names the
range, and P19 makes a green gate the whole release decision (US-20, AC-184), with P7, §3.3 and
§7.4 pointing at it. DEC-348: P17 keeps the ladder the review code is keyed on; P18 spells out
F.A.M.E. and names the design review's lines; P20 makes sabotage a principle, with P7 and the
sabotage runbook pointing at it; P21 says how the framework is extended and where it yields to
P18.

Not checked: whether the wording is right (the review does that), or that any repo follows P19
or P20: no lint enforces either (CE-206), and whether a check was in fact sabotaged is the
commit's `Sabotage:` line, read by people."""

import re
from pathlib import Path

import pytest

from context_engine import review as R

REPO = Path(__file__).resolve().parents[1]
FRAMEWORK = REPO / "docs" / "framework" / "FRAMEWORK.md"
# principles cited by number elsewhere (review.py: P17, P18; the contract: P7, P8; the sabotage
# runbook: P7, P20; the release notes: P20, P21): renumbering breaks them
PINNED = {
    1: "One home per statement",
    3: "Stable ids",
    7: "Every tracked text component has a schema and a cap",
    8: "Owner attention is the scarcest resource",
    17: "Design for safety",
    18: "Design for maintainability",
    19: "A green gate is the whole release decision",
    20: "No check is believed until it has caught a regression, real or injected",
    21: "Design for extension: add without editing the core",
}
# AC-184's words, as P19 must carry them (bold dropped, whitespace collapsed, lower case)
P19_SAYS = (
    "a green gate is the whole release decision",
    "a check only a human runs",
    "board item to automate",
    "never accepted as a residual",
)
SABOTAGE_RUNBOOKS = (
    REPO / "docs" / "runbooks" / "sabotage.md",
    REPO / "src" / "context_engine" / "kit" / "docs" / "runbooks" / "sabotage.md",
)
# DEC-348's settled meanings, as P18, P20 and P21 must carry them (flattened as _flat does)
P18_SAYS = (
    "forecast the upkeep",
    "day-2 operations",
    "as simple as possible",
    "minimise interventions",
    "enable through standard components",
)
P20_SAYS = (
    "a check that has never gone red is not a check; it is a comment that costs ci time",
    "a test, a guard, a refusal, a hook, a ci watcher, and a verifier's claim",
    "inject exactly the regression it protects against",
    "read the failure, not only the exit code",
    "sabotage: <what was broken> -> <check> red",
    "a check that cannot be made to go red is a finding",
    "docs/runbooks/sabotage.md",
    "g-t5",
    "(p16)",
)
P21_SAYS = (
    "through config",
    "§11.4",
    "the kit is replaced whole at a pinned version",
    "it pulls against p18",
    "less context per procedure wins over more features",
)


def _text() -> str:
    return FRAMEWORK.read_text(encoding="utf-8").replace("\r\n", "\n")


def _section(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return text[i : text.index(end, i + len(start))]


def _flat(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("**", "")).strip().lower()


def principles(text: str) -> list[tuple[int, str]]:
    """(number, body) for every `**Pn. ` paragraph head in §1, in document order."""
    one = _section(text, "\n## 1. Principles\n", "\n## 2. ")
    heads = list(re.finditer(r"^\*\*P(\d+)\. ", one, re.M))
    ends = [m.start() for m in heads[1:]] + [len(one)]
    return [(int(m.group(1)), one[m.start() : end]) for m, end in zip(heads, ends)]


def test_the_principles_run_from_p1_with_no_gap_or_repeat_and_keep_their_numbers():
    ps = principles(_text())
    numbers = [n for n, _ in ps]
    assert numbers == list(range(1, len(numbers) + 1)), (
        f"FRAMEWORK §1's principles must run P1, P2, ... in order, never renumbered (P3): {numbers}"
    )
    bodies = dict(ps)
    moved = {
        n: title
        for n, title in PINNED.items()
        if not _flat(bodies.get(n, "")).startswith(_flat(f"P{n}. {title}"))
    }
    assert not moved, f"a cited principle lost its number or title (P3): {moved}"


def test_the_section_table_names_every_principle():
    text = _text()
    last = principles(text)[-1][0]
    [row] = [ln for ln in text.splitlines() if ln.startswith("| 1 | Principles | ")]
    assert f"P1 to P{last}:" in row, f"the 'What each section covers' row for §1 must say P1 to P{last}: {row}"


@pytest.mark.criterion("AC-184")
def test_p19_makes_a_green_gate_the_whole_release_decision():
    body = _flat(dict(principles(_text())).get(19, ""))
    missing = [p for p in P19_SAYS if p not in body]
    assert not missing, f"P19 must say each of {P19_SAYS}; it lacks {missing}"
    assert "(p8)" in body and "§6.8" in body, (
        "P19 must leave the owner's permission to push with the owner (P8, §6.8)"
    )


@pytest.mark.criterion("AC-184")
def test_p7_section_3_3_and_section_7_4_point_at_p19():
    text = _text()
    bodies = dict(principles(text))
    where = {
        "P7": bodies.get(7, ""),
        "§3.3": _section(text, "\n### 3.3 ", "\n#### 3.3.1 "),
        "§7.4": _section(text, "\n### 7.4 ", "\n### 7.5 "),
    }
    silent = [k for k, s in where.items() if "(P19)" not in s]
    assert not silent, f"these do not point at P19: {silent}"


def test_p17_keeps_the_ladder_the_review_code_is_keyed_on():
    body = dict(principles(_text())).get(17, "")
    at = [m.start() if (m := re.search(rf"^\s+\d\. \*\*{rung}\b", body, re.M)) else -1 for rung in R.RUNGS]
    assert -1 not in at and at == sorted(at), (
        f"P17's hierarchy of controls must list review.py::RUNGS {R.RUNGS} in order, as numbered bold items: {at}"
    )


def test_p18_spells_out_its_letters_and_names_the_review_lines():
    text = _text()
    raw = dict(principles(text)).get(18, "")
    body = _flat(raw)
    missing = [p for p in P18_SAYS if p not in body]
    assert not missing, f"P18 must spell out F.A.M.E. as DEC-348 settled it; it lacks {missing}"
    unspelled = [k for k in R.FAME if not re.search(rf"^- \*\*{k}, \w", raw, re.M)]
    assert not unspelled, f"each review key needs its own spelled-out P18 line `- **<key>, ...`: {unspelled}"
    unnamed = [k for k in R.FAME if f"`{k}:`" not in raw]
    assert not unnamed and "§5.2" in raw, (
        f"P18 must say a design review (§5.2) answers it as review.py::FAME's lines; it does not name {unnamed}"
    )
    one = _section(text, "\n## 1. Principles\n", "\n## 2. ")
    assert "F.A.M.E" not in one.replace(raw, ""), (
        "F.A.M.E. is used in §1 outside P18, where it is not spelled out (DEC-348: no acronym that needs looking up)"
    )
    use = [p for p in raw.split("\n\n") if p.lstrip().startswith("**Use:**")]
    assert len(use) == 1 and "F.A.M.E" not in use[0] and "F, A, M and E" in use[0], (
        "P18's Use line names the letters as `P18's F, A, M and E`, not as the bare acronym F.A.M.E. (DEC-348)"
    )


def test_p20_says_what_dec_348_settled():
    body = _flat(dict(principles(_text())).get(20, ""))
    missing = [p for p in P20_SAYS if p not in body]
    assert not missing, f"P20 must say each of {P20_SAYS}; it lacks {missing}"


def test_p7_keeps_its_sabotage_line_and_points_at_p20():
    raw = dict(principles(_text())).get(7, "")
    body = _flat(raw)
    assert "every guard has caught a regression" in body and "shown to fail" not in body, (
        "P7's headline says a guard has caught a regression, not that it was 'shown to fail' (DEC-348: 'fail' is ambiguous)"
    )
    head = _flat(raw.split("\n- ", 1)[0])
    assert "(p20" in head, "P7's headline points at P20, which widens it to every check (DEC-349)"
    bullet = [b for b in raw.split("\n") if b.lstrip().startswith("- Sabotage what a guard protects")]
    assert len(bullet) == 1 and "(P20)" in bullet[0], (
        "P7 keeps its sabotage bullet, which the kit contract cites as FRAMEWORK P7, and the bullet itself points at P20"
    )


def test_p21_says_how_to_extend_and_where_it_yields_to_p18():
    body = _flat(dict(principles(_text())).get(21, ""))
    missing = [p for p in P21_SAYS if p not in body]
    assert not missing, f"P21 must say each of {P21_SAYS}; it lacks {missing}"


@pytest.mark.parametrize("path", SABOTAGE_RUNBOOKS, ids=["repo", "kit"])
def test_the_sabotage_runbook_cites_p20_in_both_copies(path):
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert re.search(r"^source: .*\bP20\b", text, re.M), f"{path.name}'s `source:` must name P20"
    assert "(FRAMEWORK P20" in text, f"{path.name} must open by citing FRAMEWORK P20"
