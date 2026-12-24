---
type: Decision
id: DEC-463
title: Migrate every story here in one mechanical commit; a story proves owner intent only through the words it cites; an invented story may cite none (DEC-462)
actor: agent (claude-opus-5-6)
decision_status: ACCEPTED
refs: [DEC-462, ASK-76]
tasks: [CE-348, CE-349]
decided: 2026-12-22
session: 2026-12-22b
body_sha: sha256:5cd33dcdaa85f182170045c940cbf32919bc37828ffe09d552388a1c92eef391
accepted_by: claude-code/opus-5.6
covered_by: DEC-478
---

The agent's calls on the migration plan for DEC-462, cheap to undo until the cutover is built (P8). The full list, with the plan it amends, is `docs/evidence/words-stories-split-plan-2026-12-22.md` § Rulings on this plan.

- Every existing story in this repo changes form in one mechanical commit; none is retired or merged in it. The owner asked for a migration plan, which goes past ASK-75's "new intake only".
- New statements go live, and the owner gets a one-page list of them.
- A story proves owner intent only through the words it cites. An invented story never proves it. Today any live story counts, so an agent that writes stories could authorise itself.
- An invented story may cite no words, but must state its idea.
- This ships as framework 0.8, after this repo has used it.
- Names: kind `words`, prefix `SAID`, one record per message.

How much of a message is recorded is the owner's call (ASK-76).

Derived from: DEC-462, US-9

## Second opinion

claude-code/fable-5.2, 2026-12-22, verbatim:

> # CE-348 plan: second opinion (claude-code/fable-5.2, 2026-12-22, session 2026-12-22b)
> 
> Verdict: the plan is sound; four of the six calls are the agent's. Calls 2 and 4 are the owner's. Trim the migration.
> 
> ## Calls
> 
> 1. **(a), this repo only.** The agent's: DEC-462 says "can you figure out a migration plan", which overrides ASK-75's "new intake only", and a local records commit is cheap to undo. Slice 7 (other repos) is outside this repo, so it stays the owner's (P8).
> 2. **Whole message by default; cut only secrets, personal details and other people's names, each cut marked.** The owner's: published owner words are not cheap to undo. The plan's (a) contradicts its own §1 ("cutting a message into remarks is interpretation").
> 3. **(a).** The agent's: statements are editable and the words win.
> 4. **(b) for the cutover.** The owner's (FRAMEWORK §3.2: "An agent never withdraws owner intent on its own"). Ask it separately afterwards; it drags AC-226 and AC-257 into a commit that should be purely mechanical.
> 5. **(a).** The agent's, PROVISIONAL: it follows from DEC-462 (stories "may be entirely made up") and from §6.5 on rulings quoted as owner words; it is the stricter direction and cheap to undo. `working.py::Engine._owner_record` does accept any `story_status: live` story today (read).
> 6. **(a).** The agent's until a release is cut.
> 
> ## Wrong, missing, or too large
> 
> - **Migrating all 37 is worth it, but the plan overstates the gain.** 21 "T" stories end with the title as statement, so the gain is one code path, not readability. Hash premise holds: `okf.py::typed_sha` and `::body_sha` hash the body only, not `type`.
> - **Too large:** the id mapping in `guards.py::spoken_ops`, `::waiver_ops`, `::see_ops`. My grep of `docs/stories` finds no `corrected`/`waived`/`owner's words (by` line. Defer it to slice 7.
> - **Invented stories, partly wrong:** G-I5 requires every non-`unconfirmed` story to cite words, and an illustration to cite "where the owner expressed that idea". The owner said "entirely made up ... with a sort of idea behind it": the idea may have no quotable source. That invites loose citations. Let an illustration cite nothing; §2.6 already denies it authority.
> - **Missing:** a fable the owner writes. It is owner words, yet `story_form: illustration` assumes an agent author.
> - **Aggregated, weaker than described:** 16 stories hold 2 to 5 remarks; each moves into one SAID record with one `date`, so "what I said at different points in time" is not visible for migrated stories. Acceptable for the hash proof; the plan should say so.
