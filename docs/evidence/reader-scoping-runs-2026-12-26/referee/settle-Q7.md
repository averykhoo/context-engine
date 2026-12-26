# Q7, second pass (each finding checked in hook.py and ce-engine)
- A1, C1, D1, F1, H1 (untyped agent() in `${...}`, or wrapping a typed one, is not denied): edge. True (hook.py:33-34, :131), but accepted parser limits; the deny rule stands. All nine state the same rule. C1/D1's scriptPath-wins part: edge too.
- A2 ("blocks only on exit 2"): edge. Said of exit statuses; the same answer opens with the JSON deny at 171-177, which corrects it.
- C2, D2 (options by variable or spread refused): unfounded. Plain reading is options passed only that way; `agent(p, opts)` and `{...o}` are refused, whatever they hold. An inline agentType beside a spread is not that case.
- C3 (only context.toml checked): edge. Same answer lists interpreter and pointer target under "Missing engine".
- C4 (orient prints why): edge. An orient detail; A says it too.
- D3 (exceptions in main, no output): edge. The exception is `stop` mode, not the PreToolUse hook.
- E1, G1 (Agent/Task rewritten): edge. Explore etc. is left alone (hook.py:69-71), but the point made, never denied, is true, and no bearing on blocking.
- F2 (local function agent / variable named agentType): edge. Contrived names.
- F3 ("nothing tells you"): edge. Scoped by "in this mode"; the hook is silent (ran it), though orient mode reports it. D's "a missing engine is silent" is the same claim, same sorting.
- B, I: no findings.
No fault counts, so first verdicts stand: B missed (never says the call goes ahead or is not blocked), the other eight correct.
