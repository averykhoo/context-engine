---
type: Question
id: ASK-73
title: 'CE-306: may the clean close accept a green gate run --tests instead of the whole gate?'
brief: Loosens the close guard; default keeps whole gate (931-6620 s)
pri: NEXT
state: open
deps: []
source: session 2026-12-10b
created: 2026-12-10
moved: 2026-12-10b
updated: 2026-12-10b
last_asked: 2026-12-10b
---

**Context:** Since CE-306 a session's commits cost minutes (a `gate run --tests` run), but the clean close (procedures § Clean close steps 2 and 7) still runs the whole gate: 931-6620 s measured 2026-12-10 (typically 1800-3900 s). DEC-428 says the full gate runs "only at the end, or if ... tests alone don't inspire confidence". "The end" may mean each session's close or only the push; the words do not say, and accepting a `--tests` run at the close loosens a guard, so the plan keeps the whole gate there and CE-306 lands unchanged. Plan and rulings: `.scratch/board-2026-12-10b/later-ce306/plan.md`, `.scratch/board-2026-12-10b/later-ce306/rulings.md`.

**Options:**
- **A. Keep the whole gate at the close.** Every close is a whole-gate-green resume point; costs one long run per session.
- **B. The close accepts a green `--tests` run**, and its `guards:` receipt says so; the whole gate runs only before a push or when the change outgrows its tests. Sessions are cheaper, but a red can sit unseen across sessions until the push. If chosen, it is a follow-up task to CE-306.

**Recommendation:** A until targeted runs have a track record; B only together with a rule that a session opening on a targeted-only close runs the whole gate detached first. A leaves the safety guard unchanged, and nothing in CE-306 depends on the answer.
