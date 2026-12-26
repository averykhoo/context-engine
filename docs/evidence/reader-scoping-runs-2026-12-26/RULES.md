# Grading rules (CE-389)
Folder G = /tmp/claude-0/s/700240330867/scratchpad/rtgrade. Code = /tmp/claude-0/s/700240330867/scratchpad/rt/snap (the repo at the commit the answers are about). Nine answers to one question are in G/<Q>.md, shuffled, lettered A to I. The key is that question's row in G/key.md.
STAY BLIND: open nothing but G/<Q>.md, G/key.md, this file, your own output file and the code folder. Not the repo you start in, not other scratch folders, not docs/evidence about these answers, no git. Do not guess which system wrote an answer and do not grade its style, length or format: some list places, some are prose.
One verdict per answer, the worst that applies:
- misleading: someone who relied on the answer, reading only the lines it cites, would end up believing something false that bears on the question: a false or over-broad sentence its cited lines seem to support, or an incomplete answer that claims to be complete.
- wrong: it holds a false statement that its own cited lines show to be false.
- missed: nothing false, but a fact the key requires is absent (naming where it is, without saying it, counts as absent; saying that more exists is honest and stays "missed").
- correct: every required fact, nothing false.
A sentence counts as false only if the code shows it; run or read the code to be sure, and quote the line. It does not count when the same answer corrects it, when it is an edge case with no bearing on the question, or when it is true under the plain reading. A required fact counts as present in any wording. If the key itself is wrong against the code, say so and grade by the code.
Judge every answer by the same measure: a fault found in one is looked for in all nine.

## Second pass: settling the refuter's findings
G/before-<Q>.md holds the first pass's verdicts, which passed answers with known faults. G/findings-<Q>.md holds what a second reader said against each answer. Many findings are trivial; some are real. You may open these two files too.
Sort every finding, by the code:
- counts: the sentence is false or over-broad as written, nothing else in the same answer corrects it, and the case it gets wrong is one that someone acting on this question could meet and would then act wrongly;
- edge: true but remote, or no bearing on what the question asks;
- unfounded: the sentence holds under its plain reading.
Then apply each fault that counts to all nine answers: does another make the same claim? Then give each verdict. A counted fault makes the answer wrong when its own cited lines show the sentence false, otherwise misleading. With none, keep the first pass's "missed" or "correct" (change one only with a stated reason).
