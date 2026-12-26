# Q5 second pass (all line refs: src/context_engine/gate.py)
Key holds against 955-959. All nine state its three facts. No finding counts.

A1 edge: "counts PASSED or FAILED rows" is loose (467 needs the newest to be PASSED), but it is offered to explain why INCONSISTENT is ignored; nobody takes a failed run as green. Same looseness in H1, C4 (and A2).
A2 edge: same, 537.
A3 edge: row is also matched on `content` (805, 892); no bearing on edits during a check (no after-comparison, 876-897). Same in H2, E ("keyed on its sha").
B1 unfounded: "every recorded id moved" plainly means every id taken; the cited 957 says so.
B2 edge: needs a return to content an earlier run of the part passed on. Same in E3.
C1 unfounded: sentence is about whole/part runs and --tests; both hold (957, 959).
C2 edge: cited lines are _run_one; push checks (860) are another path. Same in I1.
C3 edge: --detach reply (700) is another call shape.
C4 edge: as A1 (467).
D1 edge: tracked-but-ignored files do count (378 --cached); remote.
E1 unfounded: true of each run row (956); E itself says each part takes its own ids.
E2 edge: a persisting Refusal at 935 ends the loop; remote.
E3 edge: as B2.
F1 edge: parts exclude readers (287-288); the example is true for the whole run.
F2 edge: a FAILED run covers nothing (467); obvious, not about files moving.
F3 edge: other parts must pass too (547); parts have no code+readers anyway.
F4 unfounded: the engine's own remedy at the cited 1127 is `gate run --readers`.
G1 edge: submodule contents (389).
G2 edge: --tests rows also allow a commit (1252-1256); G's point, that readers are not needed, holds.
G3 edge: with [gate.ci] no local run is made (850), but G says "local push", and CI then runs everything, so no harm.
G4 unfounded: general advice; it promises no per-scope re-run command.
H1 edge: as A1.
H2 edge: as A3; "rather than on working-tree scope ids" is loose (892 stores the content id) but edits during the check still do not void it.
I1 edge: as C2.
I2 edge: needs a scope with readers (436); I names `+readers` ids as its premise; gitignored files are outside every id.

Verdicts: A-I all correct, unchanged from the first pass.
