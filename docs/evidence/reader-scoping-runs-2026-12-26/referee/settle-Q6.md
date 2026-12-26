# Q6, second pass
The second reader made no finding against any answer ("none" for all nine); nothing to sort: counts 0, edge 0, unfounded 0.
The reader could not see store.py, working.py or the template, so claims citing them (B, G, H) were checked here:
- `off` commits only a pause: store.py 860 (`always or every-write or milestone and milestones`), working.py 3580. Holds (also A, C, D, E, I).
- explicit `context-engine commit` works under any policy: store.py 888-898. Holds (B, G, H).
- overdue owner words flushed later, milestones only: store.py 805, 861, 878-879. Holds (G).
- decisions wait like owner words; the session commits the rest under `off`: kit/context.toml.template 24-25. Holds (H, B).
- no environment variable or flag overrides the value: search of the source. Holds (B, H).
- mapping, default and refusals (0, 1, list, "Off", "true"): config.py 219-221, 230-231, 362-365, and by running from_dict. Holds (all).
H's type-check citation (206-217) stops before the raise at 221: the statement is true, no fault.
The key agrees with the code. Verdicts: A to I all correct, unchanged.
My own note, not a reader's finding, so not in the counts: the milestone list copied from config.py 227-228 (B, C, D, E, G, H) leaves out session abandon and abandoning another session's stub (working.py 1361). Remote, no bearing on what the values are or what true/false mean; it would be edge.
