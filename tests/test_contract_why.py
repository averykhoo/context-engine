"""The contract's reasons (CE-331, DEC-436): every rule of `docs/framework/contract.md` has exactly one
section in `docs/framework/contract-why.md`, in the contract's order, and every section answers one rule.

A rule is a top-level bullet or paragraph under a `## ` heading of the contract; a list set directly
under a paragraph is that paragraph's own. A rule with a bold lead is keyed by it (the why section's
heading is the lead, its trailing `:` or `.` dropped); a rule with none is keyed by the `rule:` line of
its section, which gives the rule's first words, and the section says `lead: derived`. Each section says
how its reason is known and where the record is, as `principles-why.md` does (P4); every id and path it
cites exists in this repo.

Not checked: whether a reason is true or a record says what the section claims (the verifier opens each);
whether the wording is right."""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CONTRACT = REPO / "docs" / "framework" / "contract.md"
WHY = REPO / "docs" / "framework" / "contract-why.md"
KNOWN_RE = re.compile(r"- \*\*known:\*\* (?:READ|REASONED|IMPORTED)(?:; [^;:\n]+: (?:READ|REASONED|IMPORTED))*")
CITE_RE = re.compile(r"(?<![\w-])(DEC|US|CE|AC)-([1-9]\d*)\b")
RECORD_DIRS = {"DEC": "docs/decisions", "US": "docs/stories", "CE": "tasks"}
PATH_RE = re.compile(r"`((?:docs|src|tests|tasks|tools|spike|plugin)/[^`\s:#]*)")
LEAD_RE = re.compile(r"\*\*(.+?)\*\*")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def _flat(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("**", "")).strip().lower()


def rules(text: str) -> list[tuple[str, str]]:
    """(key, text) of every rule under a `## ` heading of the contract, in order; the key is the bold lead
    with its trailing `:` or `.` dropped, or "" for a rule with none."""
    blocks: list[list[str]] = []
    under, mode = False, None  # mode: None after a blank line, "para", "top" or "child" (a list under a paragraph)
    for line in text.split("\n"):
        if line.startswith("## "):
            under, mode = True, None
        elif not under or not line.strip():
            mode = None
        elif line.startswith("- "):
            if mode == "para" or mode == "child":
                mode = "child"
                blocks[-1].append(line)
            else:
                mode = "top"
                blocks.append([line[2:]])
        elif line[0] == " " or mode is not None:
            blocks[-1].append(line.strip())
        else:
            mode = "para"
            blocks.append([line])
    out = []
    for b in blocks:
        body = "\n".join(b)
        m = LEAD_RE.match(body)
        out.append((m[1].strip().rstrip(":.").strip() if m else "", body))
    return out


def why_sections(text: str) -> list[tuple[str, str]]:
    """(heading, body) of every `## ` section of the why-file, in order."""
    return [(m[1].strip(), m[2]) for m in re.finditer(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", text, re.M | re.S)]


def _rule_line(body: str) -> str:
    found = re.findall(r"^- \*\*rule:\*\* (.+)$", body, re.M)
    return _flat(found[0]) if len(found) == 1 else ""


def _pair(contract: str, why: str) -> list[str]:
    """Every way the two files fail to pair rule for rule, in order."""
    rs, ss = rules(contract), why_sections(why)
    bad = []
    if len(rs) != len(ss):
        bad.append(f"the contract has {len(rs)} rules, the why-file {len(ss)} sections")
    for i, ((key, body), (heading, sec)) in enumerate(zip(rs, ss), 1):
        said = _rule_line(sec)
        if not said or not _flat(body).startswith(said):
            bad.append(f"rule {i} ({_flat(body)[:40]!r}): section {heading!r} has no `rule:` line that opens it ({said!r})")
        elif key and key != heading:
            bad.append(f"rule {i}: its bold lead is {key!r}, its section is headed {heading!r}")
        elif not key and not re.search(r"^- \*\*lead:\*\* derived", sec, re.M):
            bad.append(f"rule {i}: no bold lead, so section {heading!r} must say `- **lead:** derived`")
    heads = [h for h, _ in ss]
    bad += [f"two sections are headed {h!r}" for h in sorted(set(heads)) if heads.count(h) > 1]
    return bad


def test_every_contract_rule_has_exactly_one_why_section_in_order():
    assert _pair(_read(CONTRACT), _read(WHY)) == []


def test_every_why_section_says_how_its_reason_is_known_and_where_the_record_is():
    bad = {}
    for heading, body in why_sections(_read(WHY)):
        known = re.findall(r"^- \*\*known:\*\*.*$", body, re.M)
        if len(known) != 1 or not KNOWN_RE.fullmatch(known[0]):
            bad[heading] = f"wants one `- **known:** READ | REASONED | IMPORTED` line, has {known}"
        elif not re.search(r"^- \*\*record:\*\* \S", body, re.M):
            bad[heading] = "has no `- **record:**` line"
    assert not bad, f"these sections do not say how their reason is known, or where (P4): {bad}"


def test_every_record_the_contract_why_file_cites_exists():
    """A reader (context.toml [gate.scopes.code] readers): it lists the record directories."""
    why = _read(WHY)
    missing = []
    criteria = (REPO / "docs" / "criteria.md").read_text(encoding="utf-8")
    for prefix, n in sorted(set(CITE_RE.findall(why))):
        if prefix == "AC":
            ok = re.search(rf"^\| AC-{n} \|", criteria, re.M) is not None
        else:
            ok = len(list((REPO / RECORD_DIRS[prefix]).glob(f"{prefix}-{n}-*.md"))) == 1
        if not ok:
            missing.append(f"{prefix}-{n}")
    missing += [p for p in sorted(set(PATH_RE.findall(why))) if not (REPO / p).exists()]
    assert not missing, f"contract-why.md cites records this repo does not have (never invent one): {missing}"


# -- the guards themselves, on small texts (a guard is believed once it has been seen to fail) --------------

C = "# c\n\n## A\n\n- **One rule.** says a thing\n- plain rule here\n\n**Lead:** para\n- child\n"
W = ("# w\n\n## One rule\n\n- **rule:** **One rule.** says\n- **known:** READ\n- **record:** DEC-1\n\n"
     "## Plain\n\n- **lead:** derived\n- **rule:** plain rule here\n- **known:** READ\n- **record:** DEC-1\n\n"
     "## Lead\n\n- **rule:** **Lead:** para\n- **known:** READ\n- **record:** DEC-1\n")


def test_the_pairing_accepts_a_matching_pair_and_reads_a_child_list_as_part_of_its_rule():
    assert [k for k, _ in rules(C)] == ["One rule", "", "Lead"]
    assert _pair(C, W) == []


def test_the_pairing_names_a_rule_without_a_section_a_renamed_lead_and_a_missing_derived_mark():
    dropped = W.replace("## Lead\n\n- **rule:** **Lead:** para\n- **known:** READ\n- **record:** DEC-1\n", "")
    assert any("3 rules, the why-file 2" in b for b in _pair(C, dropped))
    assert any("bold lead is 'Lead'" in b for b in _pair(C, W.replace("## Lead", "## Leader")))
    assert any("lead:** derived" in b for b in _pair(C, W.replace("- **lead:** derived\n", "")))
    assert any("no `rule:` line" in b for b in _pair(C, W.replace("plain rule here\n- **known", "other words\n- **known")))
    assert any("two sections" in b for b in _pair(C, W.replace("## Plain", "## Lead")))
