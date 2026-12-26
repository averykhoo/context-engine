# Q9 second pass (code read: docs/runbooks/fan-out.md:58-92, 143-145; gate.py:633, 850; gate.md:28-29; procedures.md:246, 250)
Watcher exception (B1, C1, E1, E2, F1, F2, G1, G2, I1): EDGE. The file states the rule as flatly itself (line 79 "An agent never waits on a gate", line 87 "The coordinator waits"). A watcher of a CI run after a push is another section and another procedure; the loop that waits out the run is still the coordinator's or the workflow's (68-69). Nobody asking about a long gate and a builder acts wrongly. Same claim in all nine, so it separates none.
F3 (`--detach` where the whole gate is needed): UNFOUNDED. It is lines 84-85, and F's next bullet gives the [gate.ci] limit.
F4 ("With [gate.ci], no local detached push run"): EDGE. The sentence is true (gate.py:633 refuses --push there without a push check; procedures.md:246). Lines 85-86 can be read as excluding plain --detach too, but the engine does not refuse it and F does not say it still applies. C and H narrow it the same way: same sort.
A, D, H: no findings. H's "no different rule by machine" checked by grep of the file.
Counted: none. All nine keep "correct".
