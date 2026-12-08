---
type: Decision
id: DEC-413
title: 'CE-267 wording beyond US-25: fable review accepts 8 items and rewords 2'
actor: owner asked
ruled_by: claude-code/fable
decision_status: ACCEPTED
decided: 2026-12-07
session: 2026-12-07a
body_sha: sha256:343c7618f12672c871e5315bc3e847ca04f4a47b288b7b677ab40b8841e1c160
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-418
---

Owner, asked to review CE-267's wording beyond US-25 (INV-273), delegating the ruling to a fable reviewer: *"okay nvm then let fable review"*

## Ruling

Ruled by a fable reader (claude-code/fable) on the owner's delegation; only the quote above is the owner's words. Full report: CE-267's log, 2026-12-07a.

- Items 1-4 and 7-10 of the CE-267 wording list stand as written (ACCEPT): gate status naming `gate run --push`; every close-first sentence (FRAMEWORK §6.3, §6.8, the contract, CLAUDE.md, procedures, release.md); the digest line `push requested; CI verdict owed`; orient crediting a pushed close commit through its `Session:` trailer; a red receipt clearing the owed line; a verdict owed for every last push; a red run fixed by a session started `--follows`, without the word "only"; "a verdict told only in chat is recorded nowhere".
- Item 5 (REWORD): orient's placeholder `<the pushing session's key>` becomes `<the key of the session that pushed it, if one did>`, since a push of a non-close commit may have had no session.
- Item 6 (REWORD): `--ci` still opens with `green` or `red`; manual-mode § session close adds that the run may be `by hand` where the repo has no CI (procedures § Push and CI, Without CI).
- No item changes who decides (DEC-342 condition 4).
- Open calls: readers by hand when no push follows (close step 7) is a task; detached readers on record writes is a design option of it, not its own task; the release tag push and install trial relative to the close needs an owner question first; skill quote lines plus an order-pinning test is one task; after a recorded red receipt orient says nothing about a red upstream, a residual risk for INV-273.
