"""CE-253 sabotage table (DEC-11, P20): break what each new or changed clause of
tests/test_principles.py guards (P7, P17, P18, P20 and P21 in FRAMEWORK §1, the §1 table row,
both sabotage runbook copies, review.py::FAME); every run must go red, and the line it prints
says why.

Run from the repo root: `<interpreter> tools/sabotage_ce253.py`. Each selector is first run on
the untouched tree and must pass with at least one test selected, so a red run below is the
sabotage's doing. It restores every file it touches, and at the end checks each touched file's
bytes equal what it read. The patterns are exact source text from 2026-11-26 (session
2026-11-25a); when the text moves, a pattern stops matching and the script stops with an
AssertionError naming it, rather than passing quietly. Each run gets a fresh bytecode cache
(PYTHONPYCACHEPREFIX), as in sabotage_ce2.py.
"""
import os, pathlib, subprocess, sys, tempfile

PY_EXE = sys.executable
FW = "docs/framework/FRAMEWORK.md"
TP = "tests/test_principles.py"
RB_REPO = "docs/runbooks/sabotage.md"
RB_KIT = "src/context_engine/kit/docs/runbooks/sabotage.md"
S = [
    ("P20 headline", FW, "**P20. No check is believed until it has caught a regression, real or injected.**", "**P20. No check is believed until it has been seen to fail.**", "keep_their_numbers"),
    ("P21 unnumbered", FW, "**P21. Design for extension: add without editing the core.**", "**Design for extension: add without editing the core.**", "keep_their_numbers"),
    ("table row range", FW, "| 1 | Principles | P1 to P21:", "| 1 | Principles | P1 to P20:", "section_table"),
    ("P20 because-clause", FW, "it is a comment that costs CI time.", "it is a note.", "what_dec_348_settled"),
    ("P20 scope", FW, "a CI watcher, and a verifier's", "a CI watcher, and an owner's", "what_dec_348_settled"),
    ("P20 fallback", FW, "the runbook stays its fallback (P16).", "the runbook stays its fallback (P15).", "what_dec_348_settled"),
    ("P20 finding", FW, "A check that cannot be made to go red is a finding", "A check that never goes red is a smell", "what_dec_348_settled"),
    ("P7 headline", FW, "every guard has caught a regression, real or injected (P20 widens this to every check).**", "every guard has been shown to fail.**", "keeps_its_sabotage_line"),
    ("P7 sabotage line", FW, "- Sabotage what a guard protects and watch it go red before believing it (P20).\n", "", "keeps_its_sabotage_line"),
    # round 2 (verify-r1): each P7 pointer alone, so the headline's "(P20" cannot stand in for the bullet's
    ("P7 bullet's pointer", FW, "watch it go red before believing it (P20).\n", "watch it go red before believing it.\n", "keeps_its_sabotage_line"),
    ("P7 headline's pointer", FW, "real or injected (P20 widens this to every check).**", "real or injected.**", "keeps_its_sabotage_line"),
    ("P17 rung 3", FW, "  3. **collective:**", "  3. **shared:**", "keeps_the_ladder"),
    ("P17 rung 1", FW, "**eliminate:** the design cannot produce the harm", "**removal:** the design cannot produce the harm", "keeps_the_ladder"),
    ("P18 A meaning", FW, "- **A, As simple as possible:**", "- **A, Access for maintenance:**", "spells_out_its_letters"),
    ("P18 M unspelled", FW, "- **M, Minimise interventions:**", "- **Minimise interventions:**", "spells_out_its_letters"),
    ("FAME grows", "src/context_engine/review.py", 'FAME = ("F", "A", "M", "E")', 'FAME = ("F", "A", "M", "E", "X")', "spells_out_its_letters"),
    ("P18 review lines", FW, "answers them as its `F:`, `A:`, `M:` and `E:` lines", "answers them in its lines", "spells_out_its_letters"),
    ("acronym outside P18", FW, "- **Hierarchy of controls**, strongest first:", "- **Hierarchy of controls** (see F.A.M.E.), strongest first:", "spells_out_its_letters"),
    ("P21 tension", FW, "less context per procedure wins over more features", "the simpler design wins", "how_to_extend"),
    ("runbook source, repo", RB_REPO, "source: FRAMEWORK §7.5, P7, P17, P20", "source: FRAMEWORK §7.5, P7, P17", "cites_p20_in_both_copies and repo"),
    ("runbook source, kit", RB_KIT, "source: FRAMEWORK §7.5, P7, P17, P20", "source: FRAMEWORK §7.5, P7, P17", "cites_p20_in_both_copies and kit"),
    ("runbook opening, repo", RB_REPO, "(FRAMEWORK P20, which", "(FRAMEWORK P7, which", "cites_p20_in_both_copies and repo"),
    # input side (runbook: a guard must not pass by finding nothing): the section is missing
    ("§1 heading renamed", FW, "\n## 1. Principles\n", "\n## 1. Principle\n", "what_dec_348_settled"),
]


def run(sel):
    args = [PY_EXE, "-m", "pytest", "-q", "-p", "no:cacheprovider", TP, "-k", sel]
    with tempfile.TemporaryDirectory() as cache:
        r = subprocess.run(args, capture_output=True, text=True, timeout=600, env={**os.environ, "PYTHONPYCACHEPREFIX": cache})
    last = [l for l in r.stdout.splitlines() if "passed" in l or "failed" in l or "error" in l][-1:]
    why = [l for l in r.stdout.splitlines() if l.startswith("E ")][:1]
    return r.returncode, last, why


saved = {f: pathlib.Path(f).read_bytes() for _, f, *_ in S}
for sel in dict.fromkeys(s[4] for s in S):
    code, last, _ = run(sel)
    assert code == 0 and last and "passed" in last[0], ("baseline not green", sel, last)
ok = True
for label, f, old, new, sel in S:
    p = pathlib.Path(f)
    orig = p.read_bytes()
    text = orig.decode("utf-8")
    assert text.count(old) == 1, (label, old[:60])
    try:
        p.write_bytes(text.replace(old, new).encode("utf-8"))
        code, last, why = run(sel)
        red = code == 1 and bool(last) and "failed" in last[0]  # a test failed: not a collection error, nor none selected
        ok &= red
        print(f"{label:22} {'RED ' if red else 'GREEN!'} -k {sel:36} -> {last} {why}")
    finally:
        p.write_bytes(orig)
changed = [f for f, b in saved.items() if pathlib.Path(f).read_bytes() != b]
assert not changed, ("not restored", changed)
print("ALL RED, all files restored" if ok else "SOME SABOTAGE STAYED GREEN")
sys.exit(0 if ok else 1)
