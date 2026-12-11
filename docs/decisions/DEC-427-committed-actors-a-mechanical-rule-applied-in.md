---
type: Decision
id: DEC-427
title: "committed actors: a mechanical rule applied in Op.call, explicit harness-form ruled_by/opinion_by/actor normalized too, the exact id kept uncommitted, history unrewritten; CE-216 closes before DEC-324's contract clause"
actor: claude-code/opus-5.5
tasks: [CE-216]
refs: [DEC-324, DEC-171]
decided: 2026-12-10
session: 2026-12-10b
decision_status: ACCEPTED
body_sha: sha256:4462651a9ea2737c22aaa4cab3abbd4489b1f1ff503c03d6984a4b939921f732
accepted_by: claude-code/opus-5.5
covered_by: DEC-434
---

How CE-216 carried out DEC-324, the build's own calls. Agent calls, PROVISIONAL until the owner reviews them; each is cheap to undo (local code and a record write).

1. **The rule is mechanical** (`actors.py::committed_model`): lowercase; drop a `[...]` or `@...` suffix and anything before `claude-`; split on `-`, `_` and `.`; drop a leading `claude` token, a date token, a `v<n>` token and `latest`; join runs of 1-2 digit tokens with `.` and the rest with `-`. `claude-code/claude-opus-5-5` commits as `claude-code/opus-5.5`. It is idempotent, so old and new spellings meet in one string, which is how a trial groups them. No table, so no model can be missing from it.
2. **One choke point: `ops.py::Op.call`** (fable ruling 3, option a). The CLI and the MCP server both pass through it, so a header and its op line come from one value. A direct `Engine` or `Store` call (tests, tools) keeps the actor it is given; `actors.py`'s docstring says so under "Not checked".
3. **Explicit agent values are normalized too, harness form only** (fable ruling 2, option a): `ruled_by`, `opinion_by` and `--set actor` when they have the `<harness>/<model>` shape. Free text, a bare model id, `human:`, `owner`-shaped and `agent (...)` values are kept byte for byte, because a wrong guess would land in a stamped, append-only body.
4. **The exact id stays uncommitted**, in `actors.jsonl` in the clone's private directory, one line per session and spelling (`actors.py::remember_exact`).
5. **History is not rewritten.** Lint and `store.py::ACTOR_RE` accept both forms; `session start`'s spelling warning skips a spelling whose committed form is the caller's (AC-89).
6. **CE-216 closes before the contract line** (fable ruling 1, option a): DEC-324's clause that a repo's CLAUDE.md may narrow the form further waits for the 0.7 contract bump (ASK-67). It is filed as its own task, so DEC-324 is not BUILT until that task lands.

Criteria: AC-246..249, AC-89 rewritten. Commit c58490a carries the code and its sabotage lines.
