# Near-duplicate board items: what the scoring catches (CE-326, 2026-12-23)

FROZEN 2026-12-23. The measurement behind `[working] dup_threshold`, copied from
`docs/evidence/next-batch-dupes-plan-2026-12-23.md` § 1 and its appendix. Its "§ 3's code" is that plan's, built as
`src/context_engine/dupes.py`. Agent findings, not owner words.

## 1. What the measurement says

Corpus: the 428 board items of this repo (352 CE, 76 ASK), each as first committed, replayed in filing order: every
item is scored against the items of its own kind filed before it (426 filings had one). Formula: § 3's code, run
from this file by the script in the appendix.

**Known duplicates.** This repo records no task filed as an unwitting duplicate. What it has:

| pair | what the record says | score |
|---|---|---|
| CE-153 -> CE-154 | closed "merged into" (DEC-162): same file, different refusal | 0.23 |
| CE-159 -> CE-156 | closed "merged into" (DEC-162): one doc sentence covers both | 0.11 |
| CE-205 -> CE-279 | "folded into" by the owner (DEC-393) | 0.18 |
| ASK-23 / CE-145 | the question is about the task | 0.26 |
| CE-319 / CE-341, CE-249 / CE-330, CE-93 / CE-94 | called overlaps | 0.29, 0.01, 0.20 |
| INV-97 / INV-95 (register, not the board) | "a reworded duplicate" (DEC-162): the one true duplicate found | **0.82**; the next entry 0.28 |

The merges are neighbouring tasks folded together, not one task filed twice. A threshold low enough to catch them
(0.11 to 0.23) would refuse more than 4 filings in 10.

**So 14 paraphrases were written** (appendix, `SYN`): each files an existing task again in other words, from its
symptom. They are the planner's, written after seeing the titles, so they are a proxy and probably a kind one.

| threshold | real filings refused, of 426 | of the last 100 filed | paraphrases whose original is refused, of 14 |
|---|---|---|---|
| 0.25 | 169 (39.7%) | 47 | 11 |
| 0.30 | 93 (21.8%) | 27 | 9 |
| 0.35 | 43 (10.1%) | 13 | 7 |
| **0.40** | **29 (6.8%)** | **6** | **5** |
| 0.45 | 18 (4.2%) | 3 | 3 |
| 0.50 | 9 (2.1%) | 2 | 1 |

- **Every refusal of a real filing is counted as a false alarm:** no record calls any of the 29 a duplicate (judged on
  titles and closes, not by reading every pair in full). They are close relatives, e.g. CE-277 / CE-135 (0.54),
  CE-197 / CE-64 (0.52), CE-207 / CE-132 (0.51), CE-191 / CE-36 (0.47), CE-31 / CE-20 (0.46).
- **No threshold separates the two groups.** The paraphrases score 0.09 to 0.54; related but different tasks score up
  to 0.54, and two ASKs 0.61.
- **Ranking works far better than any threshold:** the original is the top match for 11 of 14 and in the top 3 for 13.
  The miss is CE-326 itself (rank 26, 0.09): the paraphrase shares none of its rare words ("near-duplicate", "TF-IDF").
- Variants tried at 0.40, none better: title only, or title and brief (the known pairs get no closer); no suffix
  stripping (a quarter fewer false alarms, but lower paraphrase scores); title three times; only open items (23
  refusals); closed within 30 days (28, against 30 for all closed); requiring a lead over the second match (at equal
  false alarms it catches no more). Comparing across kinds nearly doubles the refusals (51 against 28), since a
  question is about its task.

**Conclusion.** Refusal catches copies and close rewordings only: about a third of the paraphrases. `task find`, and
the near matches named in `task new`'s reply, carry the rest. Say so in the docs; never call a filing "checked for
duplicates".

**Not measured:** the pairs the owner saw in another repo, which CE-326's body asks for. DEC-468 keeps this session out
of the other repos. When one is free, score its pairs and move the config value if they say so.

## Appendix: the measurement script

Run from the repo root: `<interpreter> <this script> <this plan>`. It reads § 3's code out of the plan, then git history
and `tasks/`; it writes nothing.

```python
import glob, re, subprocess, sys, types
F = "`" * 3
src = open(sys.argv[1], encoding="utf-8").read().split(F + "python\n")[1].split(F)[0]
S = types.ModuleType("S"); sys.modules["S"] = S; exec(src, S.__dict__)
def fm(s):
    f={}
    for l in s.splitlines():
        m=re.match(r"([a-z_]+): (.*)",l)
        if m: f[m[1]]=m[2].strip("'").strip('"')
    return f
def split(t):
    m=re.match(r"---\n(.*?)\n---\n?(.*)",t,re.S)
    if not m: print("UNPARSED",repr(t[:80])); return {},t
    f=fm(m[1])
    b=re.split(r"^## (?:Log|Resolution)\b",m[2],maxsplit=1,flags=re.M)[0]
    return f,b
out=subprocess.run(["git","log","--diff-filter=A","--no-renames","--format=@%H","--name-only","--","tasks"],capture_output=True,text=True).stdout
first={};c=None
for l in out.splitlines():
    if l.startswith("@"): c=l[1:]
    elif l.endswith(".md"): first[l]=c
names=[p.replace("\\","/") for p in glob.glob("tasks/*.md")]
names=[n for n in names if re.search(r"/(CE|ASK)-\d+",n) and n in first]
r=subprocess.run(["git","cat-file","--batch"],input="".join(f"{first[n]}:{n}\n" for n in names).encode(),capture_output=True).stdout
D={};i=0
for n in names:
    e=r.index(b"\n",i);sz=int(r[i:e].split()[-1]);t=r[e+1:e+1+sz].decode().replace(chr(13),"");i=e+2+sz
    rid=re.search(r"(CE|ASK)-\d+",n)[0]
    f,b=split(t); cur,_=split(open(n,encoding="utf-8").read())
    D[rid]=dict(title=str(f.get("title","")),brief=str(f.get("brief") or ""),body=b,created=str(f.get("moved") or f.get("created")),closed=str(cur.get("closed") or ""),state=cur.get("state"))
KNOWN=[("CE-154","CE-153"),("CE-159","CE-156"),("CE-279","CE-205"),("ASK-23","CE-145"),("CE-330","CE-249"),("CE-341","CE-319"),("CE-94","CE-93")]
SYN = [
 ("CE-326", "Warn when filing a board item that already exists", "Agents keep adding tasks that repeat one already on the board, and someone has to merge them later. Before writing a new item, compare its text with the existing ones and show the closest."),
 ("CE-242", "An upgrade --dry-run", "There is no way to see what moving a repo to a newer engine version would change without doing it. Add a mode that lists the files and config keys it would touch and writes nothing."),
 ("CE-340", "Readers gate: run just the tests whose files changed", "After a hand edit outside the code scope, gate run --readers runs every reader test although most read other files. Pick the ones that read the edited file."),
 ("CE-344", "A deferred decision closes its question", "Answering with a DEFERRED decision marks the owner question as settled, so it drops off orient although nothing was decided. Keep it open."),
 ("CE-128", "A corrupt line in ops.jsonl from another session blocks commit", "context-engine commit fails when the op log holds one line that is not JSON, even if the line belongs to someone else. Skip it with a warning."),
 ("CE-153", "doc archive can move HANDOFF.md, context.toml and the ledger", "doc archive accepts the engine's own files. Moving the ledger breaks every command. It should refuse them."),
 ("CE-191", "Session close should complain when nothing is at NOW", "After closing the last NOW item the next session has no top task and lint is red. Print a clear warning at close with what to do."),
 ("CE-31", "An answered question can be reopened", "task reopen on a closed ASK puts it back on the board although its decision stands. Refuse it and point to superseding the decision."),
 ("CE-64", "Session trailer is not recognised by git", "A blank line between Session: and Co-Authored-By: means git reads only the last paragraph as trailers, so our own commits show up as foreign."),
 ("CE-246", "Agent worktrees show as untracked files", "git status lists .claude/worktrees after a subagent makes one. init should add it to the ignore file."),
 ("CE-146", "Plugin orient hook does not run beside an old settings hook", "If settings.local.json has any hook naming orient, the plugin skips its own, even when that hook points at a python that is gone. Nothing prints at session start."),
 ("CE-85", "MCP server times out on startup on a loaded laptop", "The server needs over 30 seconds to start when the machine is busy and Claude Code gives up. Document how to raise the timeout."),
 ("CE-28", "One list of open owner questions across all repos", "The owner has to open each repo to see what is waiting on them. Generate a single index at session start."),
 ("CE-154", "Archiving by line range breaks pointers", "doc archive --lines leaves references to the removed lines dangling. Check them before the write."),
]
num = lambda k: int(k.split("-")[1])
order = sorted(D, key=lambda k: (D[k]["created"], num(k)))
T = {k: S.terms(d["title"], d["brief"], d["body"]) for k, d in D.items()}
rows = []
for i, a in enumerate(order):
    r = S.rank(T[a], {b: T[b] for b in order[:i] if b[0] == a[0]})
    if i and r: rows.append((i, a, r))
CE = {k: v for k, v in T.items() if k[0] == "C"}
syn = [(rid, S.rank(S.terms(t, "", b), CE)) for rid, t, b in SYN]
print("filings", len(rows), "with CE", sum(r[1][0] == "C" for r in rows))
for th in (.25, .3, .35, .4, .45, .5):
    h = [r for r in rows if any(S.is_dup(x, th) for x in r[2])]
    print(th, "refused", len(h), f"{100*len(h)/len(rows):.1f}%", "CE", sum(r[1][0] == "C" for r in h), "first 50:", sum(r[0] < 50 for r in h), "last 100:", sum(r[0] >= len(order) - 100 for r in h), "avg listed %.1f" % (sum(sum(S.is_dup(x, th) for x in r[2]) for r in h) / max(1, len(h))), "| paraphrase original refused", sum(any(x.id == rid and S.is_dup(x, th) for x in r) for rid, r in syn), "of", len(syn))
print("reply line (top3 >= .25, not refused at .4):", sum(not S.is_dup(r[2][0], .4) and r[2][0].score >= .25 for r in rows))
print("original in top3 at >= .25:", sum(any(x.id == rid and x.score >= .25 for x in r[:3]) for rid, r in syn), "; in top3 any score:", sum(any(x.id == rid for x in r[:3]) for rid, r in syn), "; top1:", sum(r[0].id == rid for rid, r in syn))
print([(rid, [i + 1 for i, x in enumerate(r) if x.id == rid], [round(x.score, 2) for x in r if x.id == rid], r[0].id, round(r[0].score, 2)) for rid, r in syn])
print("min shared among >= .4:", sorted(x.shared for r in rows for x in r[2] if x.score >= .4)[:8])
print(">= .4:", [(a, r[0].id, round(r[0].score, 2)) for i, a, r in sorted(rows, key=lambda z: -z[2][0].score) if r[0].score >= .4])
print("known:", [(a, b, round(next((x.score for x in S.rank(T[a], {k: v for k, v in T.items() if k != a}) if x.id == b), 0), 2)) for a, b in KNOWN])
def mini(*ts): 
    d = {f"CE-{i}": S.terms(*t) for i, t in enumerate(ts[1:], 1)}
    return [(x.id, round(x.score, 2), x.shared, S.is_dup(x, .4)) for x in S.rank(S.terms(*ts[0]), d)]
print("small boards:", mini(("Fix the signup page",), ("Fix the login page",)), mini(("Fix the login page",), ("Fix the login page",)), mini(("Fix login page",), ("Fix the login page",), ("Write docs",)), mini(("One",), ("One",)), mini(("Two",), ("One",)), mini(("---",), ("One",)), mini(("CE-1",), ("One",)))
A = ("Export fails on large boards", "", "The CSV export stops at one thousand rows and the file is cut without an error. Read the board in pages and write each page.")
B = ("CSV export is cut on a large board", "", "Exporting a board with more than one thousand rows writes a cut file and reports no error. Page through the rows.")
Cc = ("Import refuses duplicate rows", "", "The CSV import writes the same row twice when a file is loaded again. Refuse a row whose key is on the board.")
F = ("Colour the login button", "", "The button is grey on the dark theme, so nobody finds it.")
print("fixture:", mini(B, A, F), mini(Cc, A, F), mini(B, A), mini(Cc, A))
r = open("src/context_engine/REGISTER.md", encoding="utf-8").read(); ent = {x.split(":")[0]: S.terms("", "", re.sub(r"\(retired[^)]*\)", "", x.split("\n- **retired")[0])) for x in re.split(r"^## ", r, flags=re.M)[1:]}
print("register INV-97:", S.rank(ent.pop("INV-97"), ent)[:2])
```
