# The contract's Gate wording proposed for the 0.7 bump (CE-305, from CE-306 / DEC-428, 2026-12-10)

FROZEN 2026-12-10 (session 2026-12-10b). Agent-drafted wording, not owner words: change `kit/contract.md` and `docs/framework/contract.md` together, only with the 0.7 bump (lint G-D0 keeps them byte-equal; ASK-67). Transcribed from the planner's draft.

## One-line form, for `context-engine task comment CE-305 "<text>"`

CE-306 (DEC-428): at 0.7 the contract's § Gate says a task's commit of code needs a green targeted run (`context-engine gate run --tests <its tests>`: those tests and the readers, recorded) or a whole run on the scope's id, and the whole gate runs at a batch's end, before every push, and when change outgrows the tests; full wording below.

## The sentences that change

Now (framework 0.6):

> Run it before every commit that touches code or tests, and before every push.

> Before a commit, `context-engine gate status --require <scope>` says whether anything but
> `context-engine lint` is left to run; [...] `context-engine commit` refuses a code path until the
> scope is green. Every push runs the whole gate.

Proposed (0.7):

> Before every commit that touches code or tests, run that change's own tests: as
> `context-engine gate run --tests <its tests>` where `[gate]` names a code scope (those tests and
> the scope's readers, recorded against the scope's content id). The whole gate runs at the end of a
> batch of work (the clean close), before every push, and whenever the change has outgrown its tests
> (FRAMEWORK §8.5 G-V1).

> Before a commit, `context-engine gate status --require <scope>` says whether the whole gate is
> left to run; [...] `context-engine commit` refuses a code path until a whole run, or a `--tests`
> run that names each changed test file, is green on the scope's current id. A `--tests` run never
> makes the push green: every push runs the whole gate.
