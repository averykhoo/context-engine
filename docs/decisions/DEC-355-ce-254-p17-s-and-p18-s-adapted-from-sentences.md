---
type: Decision
id: DEC-355
title: "CE-254: P17's and P18's 'Adapted from' sentences move to the why-file with P17's bullets"
actor: agent (claude-opus-5-5)
decision_status: ACCEPTED
refs: [DEC-348, DEC-350, ASK-43]
tasks: [CE-254]
decided: 2026-11-26
session: 2026-11-25a
body_sha: sha256:9d419eb40d40f911a5d1e0bb8deebeb153557e7d06462684052a907cb8cf439e
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-371
---

**Call (CE-254, PROVISIONAL).** P17's "Adapted from Singapore's Workplace Safety and Health (Design for Safety) Regulations 2015. What it takes from them, so the intent can be re-derived if a process here breaks:" sentence, with its five regulation bullets, and P18's "Adapted from the Singapore Building and Construction Authority's Design for Maintainability, which builds maintenance experience into design so that maintenance is easy, safe and economical over the whole life of the work." sentence move from FRAMEWORK §1 to their sections of `docs/framework/principles-why.md`, word for word. P18's Use line now says to re-derive the intent "from P17 and P18, and from what each was adapted from", linking both sections. "Here maintenance includes day-2 operations" stays in §1, since it defines the term and `tests/test_principles.py::test_p18_spells_out_its_letters_and_names_the_review_lines` pins it.

**Why.** DEC-350 named only P17's bullets; the two "Adapted from" sentences are the same kind of text, prior art, which FRAMEWORK §6.12 sends out of the spec, and leaving them would split one source across two files. The Use line keeps the path to the source one link away, so the intent can still be re-derived when a process breaks. `tests/test_principles.py::test_p17_and_p18_prior_art_lives_in_the_why_file_and_not_in_section_1` keeps the source names out of §1 and the regulation's points in the why-file.

Derived from: DEC-348
