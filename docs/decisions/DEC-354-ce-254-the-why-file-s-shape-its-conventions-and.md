---
type: Decision
id: DEC-354
title: "CE-254: the why-file's shape, its conventions and its guard"
actor: agent (claude-opus-5-5)
decision_status: ACCEPTED
refs: [DEC-348, ASK-43]
tasks: [CE-254]
decided: 2026-11-26
session: 2026-11-25a
body_sha: sha256:90c224dab371c95915e9cc15d4b73fd69660e072bda93de0d03d0e7c667bfe7c
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-371
---

**Call (CE-254, PROVISIONAL).** The why-file's shape, conventions and guard:

- (a) Section headings are `## Pn. <short name>`, not the §1 headline, so the headline keeps one home (P1); the link anchor is the GitHub slug of that heading (`guards.py::slug`).
- (b) Link form `([why](principles-why.md#<anchor>))` at the end of a principle's first paragraph; P10, P13 and P20 link only, since their first paragraph already gives the because; P18's because follows the headline, because its paragraph ends in a colon; P4's headline colon becomes a full stop, followed by "Each such claim carries:".
- (c) Label line grammar `- **known:** <LABEL>[; <clause>: <LABEL>]...`, from READ, REASONED and IMPORTED (P4's vocabulary plus IMPORTED for prior art); owner recollections go on `- **record:**` lines as "owner recalls (DEC-348), UNVERIFIED".
- (d) Cites: this repo's ids bare, its paths backticked from the top directory; other repos' paths never backticked, and their ids never written with the DEC-, US-, CE- or AC- prefixes, since such a cite would resolve against this repo's records.
- (e) The guard is five tests in `tests/test_principles.py`, not a lint guard (FRAMEWORK is not in the kit); the cite check lists the record directories, so it is a `[gate.scopes.code] readers` entry; the why-file joins `[guards] links` and `numbers` and the "ritual" sweep, and gets its own route with G-D1 caps. It is not in `[guards] paths`, since it names other repos' paths.
- (f) P12's no-stash argument cites FRAMEWORK §6.13 (sessions share one checkout), not CE-135, which the task named: CE-135 is about locks per tree, not per-session worktrees.
- (g) A RELEASE-NOTES line under 0.6, with no upgrade step: adopting repos read FRAMEWORK at the pinned ref and have nothing to change.

**Why.** Each choice keeps a rule in one home (P1), lets the test find what it checks without a parser of its own, and keeps a cite from silently resolving to the wrong record (P3). FRAMEWORK may carry none of this repo's ids (`tests/test_kit.py::test_the_kit_and_framework_carry_none_of_this_repos_ids_or_paths`), so the ids live in the why-file, which is engine-repo provenance like the release notes.

Derived from: DEC-348

## Amendments

- **2026-11-25a (claude-code/claude-opus-5-5):** Verifier round 1 (CE-254) correction to (f), PROVISIONAL like the call: P12's no-stash argument says most sessions share one checkout, a worktree only when opted into, and cites FRAMEWORK §5.5 and §6.13, not "sessions share one checkout" (§6.13) alone. §5.5 says most sessions run in the shared checkout, with a worktree only when opted into, and recommends a worktree for building.

- **2026-11-25a (claude-code/claude-opus-5-5):** Verifier round 2 (CE-254) correction to (f) and its round-1 amendment, PROVISIONAL like the call: the argument no longer says a tree per session would remove the race. Git keeps one stash list per repository (`refs/stash`), shared by every worktree: tested 2026-11-26 with git 2.45.1, a `git stash` in the main checkout shows as `stash@{0}` in `git -C <linked worktree> stash list`. So a tree per session stops a stash from taking another session's changes, but a pop from one tree can still take another tree's entry. P12's preamble now says even a tree per session would not make a stash safe, and still cites FRAMEWORK §5.5 and §6.13 for most sessions sharing one checkout.
