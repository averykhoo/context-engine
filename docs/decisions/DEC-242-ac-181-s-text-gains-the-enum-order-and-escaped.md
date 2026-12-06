---
type: Decision
id: DEC-242
title: AC-181's text gains the enum-order and escaped-record-text clauses
actor: claude-code/claude-sonnet-5-5
decision_status: BUILT
decided: 2026-11-08
session: 2026-11-07e
body_sha: sha256:9c8d7da3cff23897da9da91609d4a675845b2d5756c0c4c6cc32f2241c32a922
tasks: [CE-186]
accepted_by: claude-code/claude-opus-5-5
covered_by: gap
---

AC-181 gains the clauses "the decisions grouped in the kind enum order, and record text shown escaped, never as markup (DEC-159)", so its words match the tests that claim it (test_the_site_holds_every_record_and_every_link_resolves and test_record_text_on_the_site_is_escaped_not_markup).
