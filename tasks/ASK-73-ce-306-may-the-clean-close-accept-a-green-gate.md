---
type: Question
id: ASK-73
title: 'CE-306: may the clean close accept a green gate run --tests instead of the whole gate?'
brief: Loosens the close guard; default keeps whole gate (931-6620 s)
pri: NEXT
state: closed
deps: []
source: session 2026-12-10b
created: 2026-12-10
moved: 2026-12-10b
updated: 2026-12-11b
last_asked: 2026-12-11b
status: deprecated
closed: 2026-12-11b
answered: {on: 2026-12-11, session: 2026-12-11b, decision: DEC-435}
---

**Context:** Since CE-306 a session's commits cost minutes (a `gate run --tests` run), but the clean close (procedures § Clean close steps 2 and 7) still runs the whole gate: 931-6620 s measured 2026-12-10 (typically 1800-3900 s). DEC-428 says the full gate runs "only at the end, or if ... tests alone don't inspire confidence". "The end" may mean each session's close or only the push; the words do not say, and accepting a `--tests` run at the close loosens a guard, so the plan keeps the whole gate there and CE-306 lands unchanged. Plan and rulings: `.scratch/board-2026-12-10b/later-ce306/plan.md`, `.scratch/board-2026-12-10b/later-ce306/rulings.md`.

**Options:**
- **A. Keep the whole gate at the close.** Every close is a whole-gate-green resume point; costs one long run per session.
- **B. The close accepts a green `--tests` run**, and its `guards:` receipt says so; the whole gate runs only before a push or when the change outgrows its tests. Sessions are cheaper, but a red can sit unseen across sessions until the push. If chosen, it is a follow-up task to CE-306.

**Recommendation:** A until targeted runs have a track record; B only together with a rule that a session opening on a targeted-only close runs the whole gate detached first. A leaves the safety guard unchanged, and nothing in CE-306 depends on the answer.

## Owner words

- 2026-12-11a (2026-12-11), the owner's words, verbatim (recorded by claude-code/opus-5.5):

  > 73 hmm I feel like the full gate is for push, not commit or close, unless there's a faster gate for commit or close, because commits should be cheap and sessions should also be cheap. If a session cosrs a gate for a small change then the cost of iteration goes up way too much. I'm even okay with some sessions closing when the gate isn't green, since a session can record partial work, but let's get fables opinion

## Log

- 2026-12-11a (claude-code/opus-5.5): owner words recorded under ## Owner words (sha256 bf7f7eaabb1b); still open
- 2026-12-11b (claude-code/opus-5.5): answered by the owner: DEC-435
