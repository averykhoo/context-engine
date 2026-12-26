# Q8 second pass (each finding checked against ci.py)
- A1 only 100 runs read (ci.py:175): edge. True, but needs >100 runs on one commit. Same silence in B, E, G, H.
- B1 "an earlier success does not override a later run": unfounded. The sentence is about the newest counted run, and B gives the ranking (created_at, run_attempt, id) in the item before it; a later-ranked run is never overridden.
- B2 "including a failure after an earlier success, is RED": unfounded. Its subject is "a completed newest run"; ci.py:163-169 does exactly that.
- B3 100 runs: edge, as A1.
- C1 IncompleteRead escapes ci.py:183: edge. True (HTTPException, not OSError/ValueError), but no bearing on PR runs or re-runs. Same for D, F, I.
- D1 "later failed attempt with the same created_at outranks an earlier success and makes the verdict red": unfounded. It compares two attempts with equal created_at; D also says the newest counted run decides.
- F1 `provider` cannot change which runs are read (ci.py:85): edge. True, but no bearing on the question; the point (events and ranking not configurable) holds.
- F gate.py:1078-1083, unchecked by the reader: checked, holds.
- H1 "while the re-run is still going, running": edge. Not so for a re-run of an older run, but H's caveat says the newer run B still sorts as newest. Same sentence in A and G, with the same caveat.
- H2 100 runs: edge, as A1.
- I1 "one request": edge. A retry with a token is possible (ci.py:179-182); the point, no further pages, holds.
- I2 IncompleteRead: edge, as C1.
E, G: no findings. No fault counts, so nothing carries across. All nine stay correct.
