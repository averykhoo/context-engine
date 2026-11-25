# Principles rework: fable advice, 2026-11-25a

FROZEN 2026-11-25a. On the owner's "yes let's get fables opinion on what to do and how" (after DEC-348), one fable agent (126k tokens, 2026-11-25a) advised on the P17/P18 rewording, sabotage as P20, and a why-file for the principles. This is advice, not owner words: nothing in it is decided until the owner answers.


Advice only (fable, 2026-11-25). Nothing tracked edited. Read: FRAMEWORK Summary, §0.2, §1, §5.2 design-review format, §6.5 A4, §6.12, §7.4; charter; tests/test_principles.py; DEC-11, DEC-348; kit contract line 46; review.py; sabotage.md; RELEASE-NOTES head; ledger 2026-10-08d.

## 1. Verdicts on the six points

1. **P17: agree, one change.** Retitle and keep the "Here:" mapping and the ladder in §1 (`review.py::RUNGS` is keyed on the ladder). But the five bullets of Singapore regulation text do not belong in §1 at all: §6.12 already says "origin stories, prior art ... go to decisions, stories, evidence docs or an archived copy". They are exactly the why-file's P17 section, so move them whole, not just the citation. Note P18's "Use:" line says "re-derive the intent from P17 and P18 when a process breaks": after the move, that re-derivation reads the why-file, so link it there.
2. **P18: agree on the prose; the session missed a coupling.** `F:`, `A:`, `M:`, `E:` are *record format*: §5.2's design-review line format, `review.py::FAME`, `working.py` at close, the promote template in the runbook, and every adopting repo's task bodies. Renaming them is an F2 user-visible name change plus a migration. Recommend: §1 loses the acronym; the four review keys stay as letters, and P18 ends with one line "a design review answers them as its `F:`, `A:`, `M:`, `E:` lines, in this order (§5.2)". Whether to rename the keys later goes to the owner (§4).
3. **P20: agree,** with wording in §3. Constraints the session got right: P20 at the end; P7 keeps its sabotage bullet (the kit contract's "FRAMEWORK P7" stays *true*, not just unbroken) with "(P20 widens this to every check)". Add: `tests/test_principles.py::PINNED` gains 20 and the §1 table row must read "P1 to P20" (the test checks it); `sabotage.md`'s `source:` line gains P20 in both copies (the gate keeps kit and repo copies byte-equal); one RELEASE-NOTES 0.6 line, "no upgrade step". No contract bump.
4. **Stories: agree, and sharpen the Plato part.** In *Laws* IV (719e-723d) the preamble is persuasion placed *before* the command, part of the law's own text, addressed to a free citizen rather than a slave who is only ordered; and nearly all of Plato's preambles are arguments, not case histories. Two consequences: the inline "because" clause is the Platonic form, not a bonus; and "argument" is the normal label, so the §0.2 claim "every component exists because its absence caused a recorded failure" will fail honestly for P2, P3, P5, P6 and the imported pair. That failure is a finding to record, not to paper over. Label with P4's own vocabulary rather than inventing one: READ (incident, with the record), REASONED (argument), plus "imported" for P17/P18 (prior art), which is the dogfooding the owner asked for.
5. **Separate file: agree, three changes.** (a) P1: the file holds the preamble and *pointers*; the incident narrative stays in its decision, evidence doc or ledger entry (the .pyc false green is ledger 2026-10-08d, "Sabotage caught its own harness"; Windows/Linux is `docs/evidence/ci-divergence-2026-10-13.md`; several P9/P10/P12 claims have no record and will be REASONED). (b) **Not a lint guard.** FRAMEWORK.md is not in the kit; adopting repos read it "in the engine repo at the pinned ref". An engine lint over a file adopting repos lack reds every one of them or needs an exclusion, and a new G-id is an F1 flag. The guard is a test in `tests/test_principles.py`, which already pins §1: every Pn has a `## Pn` section; every section has a label; every `DEC-n`/`US-n`/`CE-n`/`docs/...` cite resolves to a file; every §1 link resolves. Sabotage each clause. (c) Yes to the route (component "Principles' reasons", beside Spec, mode replaced, LIVING). Inline clause: one sentence per principle, and check the doc-size guards before adding twenty sentences to the spec.
6. **P1-P20 only: agree.** The charter's five ranks already cite their reasons (P9/P10, G-5, §0.2, G-1, DEC-1) and editing the charter is A2.
7. **Execution: two tasks, not three.** P17, P18 and P20 all edit §1 and the same test file; splitting them means three verifier rounds on one file. Task A: §1 wording (P17, P18, P20, P7 pointer, table row, test PINNED, runbook `source:` in both copies, release-notes line). Task B, after A: why-file, route, inline clauses, test clauses. Each planner -> builder -> independent verifier; the verifier of B opens every cited record. A4 makes §1 changes an owner matter: DEC-348 is the owner record for the *what*; the headlines are the agent's wording, so a PROVISIONAL decision carries the drafts and the digest shows them.

## 2. How I would do it

- **Shape:** one file, `docs/framework/principles-why.md`, LIVING, replaced, hand-written. One `## Pn. <headline>` per principle, three parts: a label line (`- **known:** READ | REASONED | imported`), a preamble of 3-6 lines in the lawgiver's voice (what goes wrong without it, for whom), and `- **record:**` lines naming the records (id, or path for evidence; the archived FRAMEWORK-v0.1 counts). Not a record kind: twenty entries that change only with the spec do not need an engine op, and P18's "reachable by hand" argues against it.
- **Where:** beside FRAMEWORK.md, so a pinned ref reaches both; relative links `principles-why.md#p7` from each principle, none from the kit contract.
- **Inline form:** each principle's first paragraph ends "Because: <one sentence> (why, Pn)." Where the headline already says the because (P15, P19), the link alone.
- **Guard:** the test above, in Task B, with the sabotages: delete a section, mis-label one, cite `DEC-9999`, break a link.
- **Order:** A then B; commit per task on green; the digest carries the drafts and the honest REASONED count.
- **Traps:** `PINNED` matches the first words of P7, P17, P18, so keep "Design for safety" / "Design for maintainability" as the headline opening or change the pin in the same commit; §1 is cited by number in `review.py` docstrings (fine, numbers stand); a same-length sabotage needs the fresh `PYTHONPYCACHEPREFIX`; no archive copy (§6.12: not a shape change); a writer who cannot find a record must write REASONED, never a plausible incident.

## 3. Draft wording

**P17.** "**P17. Design for safety: foresee whom a change can hurt, and remove the harm by design rather than by asking anyone to remember a rule.**" Then the "Here:" mapping and the ladder as they stand; the regulation bullets go to the why-file.

**P18.** "**P18. Design for maintainability: build the upkeep in.** Four questions for every new component:
- **Forecast the upkeep:** what will need doing to it later, who does it (a session, housekeeping, the owner), how often, and what makes it stale; make the provision now (a housekeeping operation, a guard, a `stale_after`).
- **Keep it reachable by hand:** every record readable and fixable without the engine (§6.10), every process with a by-hand fallback (P16); nothing reachable only through a server, a cache or a model.
- **Choose forms that do not drift:** one home per statement (P1), derived numbers generated (P5), schemas and write-time refusals (P7), owner words append-only with a hash (§3).
- **Use standard parts:** one engine and one record format across every repo (§0.2), one name per operation across library, CLI and MCP, one runbook section per process.
A design review answers them as its `F:`, `A:`, `M:`, `E:` lines, in this order (§5.2)."
Use line: "go through P17 and P18's four questions as a checklist ..."

**P20.** "**P20. No check is believed until it has been seen to fail, for the right reason.** A test, a guard, a refusal, a hook, a CI watcher or a verifier's claim that has never gone red is not evidence. Before believing one: break exactly what it protects, run it, read the failure (not only the exit code), restore it and see it green again; record the break beside the work (`Sabotage: <what was broken> -> <check> red`). A check that cannot be made to fail is a finding: fix it or remove it. The procedure and its traps (a stale bytecode cache, a shared tree, a guard that passes by finding nothing) are `docs/runbooks/sabotage.md`; G-T5 (mutation per criterion) mechanises it and the runbook stays its fallback (P16)."

## 4. Not do; questions for the owner

Not do: bump the contract version for a citation; renumber; add a G-id lint; archive FRAMEWORK; make the stories a record kind; rewrite P1-P16 bodies beyond the because-clause; touch the charter.

Questions (with recommendation):
1. **Design-review keys `F:`/`A:`/`M:`/`E:`:** keep the letters (recommended now; P18 names them, no migration) or rename to `forecast:`/`access:`/`drift:`/`parts:` with both accepted for one version (a later task).
2. **Honest gaps:** where no record exists, label REASONED and move on (recommended), or hunt the ledger for incidents first (costly, and invites fabrication).
3. **Headlines:** the P17/P18/P20 wording above is agent wording under an owner decision; accept via the PROVISIONAL decision, or hand back edits.
4. Confirm P1-P20 only (recommended yes).
