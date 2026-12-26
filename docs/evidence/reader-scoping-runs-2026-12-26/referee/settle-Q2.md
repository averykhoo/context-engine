# Q2 second pass
Checked by reading bootstrap.py and running `init` (Python 3.13, the snapshot's source, temp repos) on 7 broken
files x 4 modes (skip, dry run, none, merge). `--skip-settings` never gave a Refusal; 200000 `[` gave RecursionError.

## B (5 findings: 0 count, 5 edge)
1. "Wrong shapes fall through to the same by-hand label": edge. Holds for wrong containers and `[5]`; fails only when a good or stale orient hook sits before a malformed entry. Still no refusal.
2. "Without the flag ... wrong-shape files refuse": edge. A plain run on `"SessionStart": [5]` does refuse (439-442, for consent); only --merge-settings lets it through, which is not what was asked.
3. "`--dry-run` alone also refuses on them": edge. Run: true for bad JSON, non-UTF-8, `{"hooks": []}`; false only for a bad entry inside a valid list. A side remark about a run without the flag.
4. "No hook gets written, so they need the plugin's hook or must add one": edge. Fails only for the hook-before-malformed-entry file.
5. "With a broken file, init also skips its git-ignore check": edge. Same rare file (run: the warning does appear there); true for unparseable, unreadable and ordinary wrong shapes.
## E (3 findings: 0 count, 1 edge, 2 unfounded)
1. "if the file holds this repo's hook, calls `_ensure_ignore`": edge. False only with disableAllHooks (716); valid file, no bearing on refusal. F, H and I say the same.
2. "The strict read and merge sit in the `else` branch": unfounded. It describes 431-432, and E's own 711-714 entry says skip mode reads and parses the file.
3. "A stale orient hook yields a label ...": unfounded. E's preceding entry (715-716) gives the disableAllHooks label; 718-723 is as described.
## A, C, D, F, G, H, I: no findings
Nothing counted, so nothing to carry to the other answers. F shares B's edge 2 ("refuses on bad JSON or shape"); G shares B's edges 4 and 5. Edge counts in the rows are the listed findings only.

## Verdicts: first pass kept
correct: A B C D F G. missed: E, H (that merged_settings refuses without the flag), I (the add-by-hand label).
