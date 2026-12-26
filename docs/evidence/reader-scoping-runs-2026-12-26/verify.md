**FAIL**: every table number and both rule outcomes recompute. The sentences below need fixing. Method, Rules and briefs match 2bb8ae8c.

1. **"final referees again let the four known faults stand as beside the question"**: true for three. Q1 run 1 (Q1H, hard-linked file) was sorted *unfounded* (`settle-Q1.md`). Fix: "three as beside the question, one as unfounded".
2. **"found the known fault in all four"**: for Q1 run 1 it found only the hard-linked half. CE-361's other half (broken JSON "is refused", though `--skip-settings` avoids it) was not raised. Fix: say so.
3. **"the answer names no refusal" (Q1 scoped)**: it says "With neither flag, init refuses before writing anything". Fix: "names no refusal under `--merge-settings`".
4. **"says `gate run --push` always runs the local gate" (Q3 direct)**: it says it runs "unless a whole run already covers those files". Fix: quote that; the fault is the missing `[gate.ci]` exception.
5. **"its `.gitattributes` sentence breaks off" (Q1 top 3)**: the model finished it ("not union-merged, respectively", `raw`); the tool's 300-character display limit cut it. It cut a sentence in 5 of 20 runs. Fix: blame the tool, and add this beside "dropped no quote".
6. **"about 18k of it is its start"**: input is summed over turns and the start is resent each turn. Start x turns is about 64% of bare input and 54% of scoped. Fix: "about 18k a turn, over half the total".
7. **"moves by about as much as the gap the rule looks for"**: the net move is 1 and the gap is 3, but 7 of 20 verdicts changed (4 old faults cleared, 3 new). Fix: give those figures.

**Left out**
- Scoped fails only because of the added step: under the planned grading (19/0/0/1) it passes, as every 20-answer arm does. The scoping conclusion holds either way.
- The final referees saw the first verdicts and were told that pass "passed answers with known faults" (`RULES.md`), so "blind" means blind to arm only.
- `reader-scoping-runs-2026-12-26/` is not on `origin/lane/w4-ask` yet.

**Not checked:** the referees' model, and graders running commands in the live repo.
