FROZEN: evidence, session 2026-12-08b. A copy of .scratch/2026-12-08b/fable-rulings.md: fable rules on the open calls of ASK-63 at the owner's request, with a follow-up under DEC-414.

# Fable rulings on the ASK-63 open calls (2026-12-08b)

Owner asked for fable (DEC-18), 2026-12-08: "Get fable to look at the things you asked me to make
calls on, if it can't decide (or it falls in the list of things that it shouldn't rule on) lmk and
give some context and a recommendation".

**Result: 3 RULED (calls 5, 6, 7), 4 NEEDS CONTEXT (calls 1, 2, 3, 4).** All rulings are PROVISIONAL
agent calls, flagged, not owner words.

Rules applied: the three-tier list DEC-342 adopted (`docs/evidence/reviewer-accepts-fable-2026-11-13.md`
§2, §3; "condition 4" is A4), DEC-343, contract § Who decides. Read first-hand: DEC-342, DEC-343,
ASK-63 with its Log, the 2026-12-07 brainstorm, US-25 with all three amendments, `release.md`,
`gate.py::push_covering`, `gate.py::_run_push_check`, DEC-386, DEC-405, ASK-44, the frontmatter of
DEC-413. 7 tool calls.

A note on the label. Only call 1 is a true DEC-343 NEEDS CONTEXT (a story gap, A6). Calls 2, 3 and 4
are A-tier asks: the owner's by rule (A1, A3, A4), with records that exist but do not decide. I give
no recommendation on any of the four, as briefed; DEC-343's "no recommendation" strictly binds only
call 1, so the coordinator is free to attach one to 2-4.

## Call 1. Release as its own session (A) or one session through `ci/<session>` (G)

**Outcome: NEEDS CONTEXT.** Clauses: A6 (no covering sentence) and A3 (tag, release).

- US-25 is silent on releases; ASK-63 says so, and DEC-413 (PROVISIONAL, `owner asked`) left it open.
- The 2026-12-08a amendment rules out H only. It does not choose between A and G: in both, the
  release session's open stub stays off `main` until it closes.
- The nearest owner sentence is 2026-12-05a: "I thought we were going to eagerly close and if ci has
  an issue we open a new session to fix it? I would rather have my pushes mostly complete since
  someone else pulling will other wonder why a task session is still open". G holds a session open
  through CI, against the first half; but G's `main` never shows an open session, so the stated
  reason does not apply. The sentence does not decide it.
- Missing: whether a release's publish and install trial belong to the session that did the work or
  to a following one; whether a tag may be public before its commit is on `main` (G); whether the CI
  workflow may gain a staging-ref trigger (G; a CI config change).
- Coupling: A cannot work unless call 2 is "yes" (session N+1 tags N's commit while open).

## Call 2. A tag pushed while a session is open, on an older, pushed, CI-green commit

**Outcome: NEEDS CONTEXT.** Clauses: A3 (a tag push is the owner's), A1 (it narrows US-25), A4 (the
contract's Push rule).

- Contract § Rules: "a push the owner asks for comes after the clean close and carries its commit".
  `release.md`: "A tag push is a push: its order (ask, close, gate, push, watch)". Both would change.
- US-25's stated reasons (an unpushed close commit; pullers seeing an open session; a duplicate close
  from another PC) are about commits on `main`. A tag on an old commit carries none. That is a
  reading of the owner's words, not a sentence of them.
- Missing: whether "close before push" was meant to cover a ref push that carries no commit of the
  open session.

## Call 3. Does a records-only push owe its own CI verdict, or inherit the code's (B5)

**Outcome: NEEDS CONTEXT.** Clause: A1 (narrows US-25, whose title is "the CI verdict is owed to the
next session"); A4 if the contract's "the push is not done until the watcher reports" moves.

- No owner sentence separates a records-only push from any other. 2026-11-30a ("ideally the agent
  shouldn't need to think about it") is about the readers re-run, not the owed verdict.
- Coupling with call 4: if B1 is adopted, CI on the records-only commit is the only Linux run that
  sees those records. Inheriting the verdict would then leave no session owing a read of it; only
  the watcher's chat report would remain.
- Missing: whether the owed verdict exists to record that the code is green on CI (then it can be
  inherited) or that this exact pushed commit is green (then it cannot).

## Call 4. A records-only commit red only on Linux, caught by CI after the push (B1's risk)

**Outcome: NEEDS CONTEXT.** Clauses: A4 (contract § Gate "Every push runs the whole gate"; CLAUDE.md
§ Gate "then `[gate.push.linux]` ... on HEAD"), A1 (extends DEC-405, narrows DEC-386).

- DEC-386 (owner, 2026-12-05): "Every push still runs the whole local gate, prose-only pushes
  included". DEC-405 (owner, later): `gate run --push` skips a local gate already green on the
  current content ids. So the owner has accepted content-id cover for the local gate. Neither speaks
  of the Linux push check, which `gate.py::push_covering` keys on `commit == sha` alone and
  `gate.py::_run_push_check` writes with `"scopes": {}` (both verified today).
- Precedent in ASK-44's context: "fable ruling, loosening a push rule is the owner's call".
- 2026-12-05a ("if ci has an issue we open a new session to fix it") accepts a red found by CI as a
  handled case; it does not say the pre-push check may shrink.
- Missing: whether a red `main` fixed by a follow-up session costs the owner less than one full Linux
  gate per records-only push.

## Call 5. May the engine read CI status over the network to fill `session close --ci` (B4)

**Outcome: RULED, yes, in one form only. PROVISIONAL, flagged F1 and F3.**

- Form: an optional repo-declared `[ci]` status command that the engine runs as a subprocess, as it
  runs `[gate.push.linux]`. Absent by default. The engine itself opens no connection and holds or
  reads no token. A failing, slow or missing command falls back to today's "CI verdict owed" line
  and the hand-given `--ci`; the by-hand step stays in the runbook (DEC-20).
- Why mine to rule: a new config key and a kit default (F1, F3), cheap to undo, with no owner record
  against it; a cheap-to-undo gap is F-tier (list §3). It only reads; nothing outside the repo changes.
- Not ruled: building it now. It is not on the path of ASK-63 and gets no task from this ruling.
- Would move to the owner (A7) if it ran on every close or orient without being asked for by the repo.

## Call 6. "Every check's freshness key covers what it reads" (B3), or "repo tests never read records"

**Outcome: RULED, B3. PROVISIONAL, flagged F3.**

- The stricter rule contradicts what this repo already does and enforces: CLAUDE.md § Gate says the
  gate "runs `context-engine lint` on this repo's records too (AC-23)", and `tests/conftest.py`
  imports `scope_guard.py::pytest_runtest_protocol` and `::pytest_runtest_makereport` with the
  comment "a test that reads what the code scope excludes fails" (verified today). B3 states that
  mechanism as the rule (C4: applies an existing criterion).
- Limit: this ruling covers runbook and kit prose (`docs/runbooks/gate.md` and its kit copy). Writing
  it into FRAMEWORK §1 as a principle is A4 and the owner's.
- UNVERIFIED: how portable the scope guard is to a target repo's own suite.

## Call 7. File B1 and B5 as board tasks now, and at what rank

**Outcome: RULED. PROVISIONAL.**

- **B1: file now, at NEXT, with a dependency on the owner question that carries call 4.** The fact
  under it holds whatever the owner answers on ASK-63: both A and G rely on B1, and the sha-only key
  is verified. The task body says it does not start until call 4 is answered. Not NOW: setting NOW
  outside the rerank is A2.
- **B5: do not file.** It is nothing but the answer to call 3 plus one field in the `--ci` receipt.
  Put it as a line in B1's body; it becomes a task only if the owner says a records-only push
  inherits the verdict.
- Checked: no board item already carries either (grep of `tasks/` for `push_covering` and
  "records-only" finds ASK-63, CE-78 and CE-211 only).

## What the owner needs to answer

Calls 1 and 2 are one question (A needs 2). Calls 3 and 4 are one question (B5 needs B1). Two
questions, not four.

## Recommendations (2026-12-08 follow-up)

Owner, 2026-12-08 (relayed by the coordinator): "Generally I would prefer fable to just make the
decisions, and based on the checklist we already agreed on it doesn't need me unless it really does,
and if it does it should give a recommendation. And some things should be decided by opus."

Re-checked against the list. Both groups still need the owner: each changes a rule the list names in
A4 (the contract's Push and Gate rules), and group 1 is also a tag and a release (A3). Neither is a
call I can rule. Each now carries a recommendation.

### Group 1 (calls 1 and 2): how a release is sequenced

**Still the owner's:** A3 (tag, release) and A4 (the contract says "a push the owner asks for comes
after the clean close and carries its commit"; this would add an exception to it).

**Recommendation: option A, with "yes" to call 2.** A release is its own session. It may push a tag
while open, only when the tagged commit is older than the session, already on `main` and CI-green.

- Context: the session doing the work closes and pushes as today. The release session then tags that
  pushed commit (never HEAD), publishes, runs the install trial, writes the evidence, closes and
  pushes.
- Why A over G: G needs a CI config change, puts a tag in public before its commit is on `main`, and
  holds a session open through CI, which the owner's 2026-12-05a words lean against. A keeps the
  flow US-25 settled.
- Why the tag exception is safe: every reason the owner gave for close-before-push (an unpushed
  close, pullers seeing an open session, a duplicate close from another PC) is about commits on
  `main`. A tag on an old commit carries none.
- Cost: `release.md` and one contract sentence are reworded. The release session's work stays
  unpushed for the hours of the trial, as any open session's does.

### Group 2 (calls 3 and 4): the gate and CI verdict for a records-only push

**Still the owner's:** A4 (contract § Gate, "Every push runs the whole gate"; CLAUDE.md § Gate) and
A1 (extends DEC-405, narrows DEC-386). ASK-44's precedent: loosening a push rule is the owner's call.

**Recommendation: yes to call 4 (build B1), no to call 3 (do not build B5).**

- Context: today every record commit, a close included, puts the whole Linux gate back before a
  push, because the push check is keyed on the commit hash alone. B1 keys it on the code's content
  id as well. A push that changed records only would then run lint and the record readers locally
  and skip the Linux run.
- Why yes to 4: it is DEC-405's reasoning applied to the Linux check. The Linux run already passed
  on that exact code. What is left uncovered is a record that is red on Linux only, which is rare,
  and CI still runs on every push.
- Why no to 3: with B1, CI on the pushed commit is the only Linux run that sees those records. The
  owed verdict is the one record that someone read it. It costs one orient line and one `--ci` flag
  in whichever session comes next, not a session of its own, so there is no endless tail to cut.
  This reverses my 2026-12-07 ranking, which put B5 in the first choice.
- The two answers fit together: B1 takes the risk, and the owed verdict is what catches it.

### Effect on my earlier rulings

Call 7 stands: file B1 at NEXT, blocked on the owner's answer to group 2; B5 is not filed. If the
owner takes the group 2 recommendation, B5 is dropped, not deferred.
