---
type: Decision
id: DEC-515
title: A rejected decision's link to removed code is unlinked, not exempted
actor: claude-code/opus-5.6
decision_status: PROVISIONAL
tasks: [CE-393]
decided: 2026-12-28
session: 2026-12-28a
body_sha: sha256:d02e474adc8fa1867ddcd46378f3bd185731cacaec260fa42d860f96a167cce1
---

**Call.** `decision unlink` takes a dead `code:` link out of a REJECTED decision, and G-T3 keeps checking REJECTED
decisions (CE-393).

**Why.** SUPERSEDED is exempt because a successor carries the code. A REJECTED decision has none, so exempting it would
hide every dead link on it for good, code that only moved included. An unlink is one logged act per link, and it is
refused while the code still stands or the decision is not REJECTED.

**Rejected.** Exempting REJECTED in G-T3.
