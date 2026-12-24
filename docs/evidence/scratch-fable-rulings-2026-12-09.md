FROZEN: copied from .scratch/ce-237-related/fable-rulings.md on 2026-12-24, cut for a public repo.

# Fable rulings on the planner's open calls (CE-237 related, 2026-12-09b)

escalated: planner->fable. Read: plan.md, DEC-342/377/383/416/419, ASK-47, task show CE-251/278/286/296,
docs/evidence/reviewer-accepts-fable-2026-11-13.md (A4, F5).

1. CE-286 lint over existing hand amendments: RULED (b). Lint fails only on an agent amendment dated on or
   after a cutoff constant (precedent `D.BUILT_REVIEW_FROM`); older ones stay visible through the existing
   `decision show` mark and the `--owners` hold-back (DEC-377). (a) would turn every adopter's lint red at
   upgrade for records nobody can rewrite (append-only), fixed only by waivers. Agent call, PROVISIONAL, flag.

2. CE-278 entry shape: OWNER. It is how owner words are recorded and what vouches for them, it writes a
   FRAMEWORK 6.2/6.5 line (DEC-342 list A4), and the shape stays in append-only records once used.
   Question: "An owner-spoken amendment: (1) header keeps the recording agent, entry opens with an
   engine-written `owner's words (by owner):` lead; (2) header actor reads `owner`, recorder only in the op
   line. Recommend 1: the header stays true, same pattern as `record confirm`; the close digest lists every
   entry recorded with `--speaker` so you can catch a false claim."
   CE-278 and CE-286 wait on the answer; CE-282, CE-284, CE-296 docs and CE-251 do not.

3. CE-286 pointer amendment: RULED, against the lean. Keep a pointer, engine-written and text-free:
   `record amend DEC-n --see DEC-m` writes a fixed op-owned lead, refused unless DEC-m exists and refs DEC-n.
   DEC-377 (ii), which the owner adopted (DEC-403), says "the amendment only points to it"; dropping the
   pointer would change adopted wording, which is not ours to do. No free text, so nothing to review.

4. CE-296 engine enforcement: RULED split. Docs now; enforcement to its own task. DEC-416 asks whether it
   is in the engine, it does not order a design, and what gates `ask new` is a who-decides rule, so that
   task's design goes to the owner. This defers part of a task (list F5): accept and flag in the digest
   (DEC-416: "lmk if any significant decisions were made").

5. CE-251 adhoc: RULED close + follow-up task for adhoc (dep on the owner's OK), once the audio-workspace
   question is filed. This repo's part is done and an open CE-251 only holds CE-278. The coordinator still
   asks the owner about adhoc in chat (DEC-383).

audio-workspace filing: AUTHORIZED by DEC-383 ("I'll take all other recommendations as is" covers ASK-47
option 1, "In each repo, raise one owner question ... leave decision_status as it is"; only adhoc is
ask-first). Limits: that repo's own session and contract, check its open sessions and git status first,
local commit only, no push without the owner.

Note: CE-278, CE-282, CE-286 and CE-296 all edit FRAMEWORK 6.5. Under A4 the PROVISIONAL decisions they
record are the owner's to accept, not the arbiter's.
