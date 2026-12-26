# Q3, second pass: each finding sorted (numbered in findings-Q3.md order)
Checked by reading src/context_engine/gate.py, context.toml and the check_commit call in working.py; nothing was run. The key holds against the code.

A (counted 0, edge 4, unfounded 0): correct
1 edge: a test file the scope excludes. The key says the same as the answer; naming more is harmless.
2 edge: id moved during the run, so the run is INCONSISTENT and not green; the question asks about a green run.
3 edge: loose clause; true once `code` is covered (833-835), and the sentence itself says an uncovered scope needs the whole gate.
4 edge: `--fresh` is an explicit request to re-run.

B (counted 1, edge 4, unfounded 0): wrong
1 edge: excluded files, or no test roots.
2 COUNTS: "`gate run --push` therefore still runs the whole local gate, unless a whole run already covers those files (831-832, 850-856)". Cited 850: `need = "" if gate.ci else ...`; 851-852 print "the local gate is not run". With [gate.ci], which this repo declares, it never does. The next bullet is scoped "without [gate.ci]", this one is not; the CI bullet speaks of `--require code+push` and never corrects what this command does. Close call.
3 edge: push-check rows are not gate rows.
4 edge: a later failed whole run, or a changed command.
5 edge: files moved during the run, or no readers.

C (0, 4, 0): correct
1 edge: deleted or excluded test file.
2 edge: a gate with parts refuses `--tests`, so the conclusion stands.
3 edge: which line is printed under [gate.ci] +push; no verdict changes.
4 edge: `--rev` skips the clean-tree check.

D (0, 4, 0): correct
1 edge: excluded test file. 2 edge: `git add -f` of an ignored file. 3 edge: tracked file matching an ignore rule. 4 edge: op-line file that is also a changed test file.

E (0, 5, 2): correct
1 unfounded: the bullet states what a `--tests` run needs, not that nothing else suffices.
2 edge: excluded test file. 3 edge: edit then revert. 4 edge: change and restore mid-run. 5 edge: readers id moved mid-run.
6 edge: parts wording; a gate with parts takes no `--tests`.
7 unfounded: the same bullet asks for the push checks.

F (0, 4, 1): correct
1 edge: excluded test file. 2 edge: INCONSISTENT run. 4 edge: a stated assumption, true here (context.toml `require = "code"`). 5 edge: `--rev HEAD`.
3 unfounded: about the verdict; its next bullet gives the printed line.

G (0, 2, 0): correct
1 edge: "newest" is attached to the `--tests` row from tests_covering; the failed-whole-run case is not denied. 2 edge: `--rev`.

H (0, 4, 0): correct
1 edge: INCONSISTENT run. 2 edge: neither CI nor push checks, so the check is refused, still not green. 3 edge: later failure or changed command. 4 edge: `--rev`.

I (counted 1, edge 2, unfounded 1): wrong
1 edge: excluded test file.
2 unfounded: it says "whole-gate coverage", which readers coverage is not.
3 COUNTS: "`gate run --push` still runs the whole local gate unless whole or readers-only coverage already exists (824-836, 850-856)". Cited 831-832: `if covering(... gate.require ...) is None: return "all"`, before readers are looked at. A `--tests` run leaves exactly that readers coverage (968), so a reader would think it spares the whole gate on a push.
4 edge: `--rev`.

Counted faults looked for in all nine:
- B2 (unscoped by CI): A excepts CI in its next item; C, D, E, F, G, H, I scope it to no CI or to the local check. B only.
- I3 (readers-only coverage prevents the whole run): A, D, E, G say readers coverage supplies only the readers part; B, C, F, H do not claim it. I only.
