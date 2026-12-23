"""CE-349's sabotage run (historical evidence, tools/README.md): break each new guard in a COPY of the tree (never the
shared one), run its test with a fresh PYTHONPYCACHEPREFIX and the copy's `src` first on PYTHONPATH, and require it
red. Usage: python tools/sabotage_ce349.py <copy dir> [case name ...]; the copy is made here when absent."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
C = "src/context_engine/config.py"
G = "src/context_engine/guards.py"
W = "src/context_engine/working.py"
O = "src/context_engine/ops.py"
S = "src/context_engine/site.py"
M = "tools/migrate_story_words.py"
T = "tests/test_words.py"
TM = "tests/test_migrate_story_words.py"
sel = lambda f, *names: [f"{f}::{n}" for n in names]  # noqa: E731

CONFIG = sel(T, "test_config_load_checks_the_words_kind")
ACTOR = sel(T, "test_a_words_record_takes_only_a_humans_actor_at_write_and_at_rest")
FROZEN = sel(T, "test_a_words_record_is_frozen")
NEWOK = sel(T, "test_a_new_story_is_an_unhashed_statement_citing_owner_words")
REFUSED = sel(T, "test_a_new_story_that_breaks_a_rule_is_refused_and_nothing_is_written")
REST = sel(T, "test_at_rest_the_same_rules_are_red")
INVENTED = sel(T, "test_an_invented_story_states_its_idea_and_needs_no_criterion")
DECIDE = sel(T, "test_ask_decide_takes_owner_words_and_a_cited_story_as_its_source_and_refuses_an_invented_one")
AUTH = sel(T, "test_a_story_proves_owner_intent_only_through_the_words_it_cites")
WHY = sel(T, "test_why_a_words_record_lists_the_stories_decisions_and_tasks_that_cite_it")
RETIRE = sel(T, "test_retire_in_the_new_form_names_owner_words_and_logs_under_log")
AGENT = sel(T, "test_an_agent_retires_a_story_only_for_a_successor_citing_the_same_words")
CONFIRM = sel(T, "test_confirm_is_refused_in_the_new_form")
SITE = sel(T, "test_the_site_pages_the_words_and_marks_invented_stories")
LOG = sel(T, "test_update_log_is_refused_on_an_append_only_record_and_nothing_is_written")
WITHDRAWN = sel(T, "test_words_stop_counting_once_every_story_citing_them_is_retired")
SHARED = sel(T, "test_words_a_standing_story_still_cites_count_though_another_was_retired", "test_a_message_that_withdraws_one_story_and_asks_for_another_counts_through_the_new_one")
STATE = sel(T, "test_a_words_record_not_in_its_live_state_does_not_count")
OWNKIND = sel(T, "test_only_a_story_counts_by_its_story_status")
HINT = sel(T, "test_the_refusal_speaks_of_cited_words_only_where_they_are_kept_apart")
OWNWORDS = sel(T, "test_a_storys_own_words_do_not_withdraw_it_and_one_message_may_withdraw_two")
LOGFAIL = sel(TM, "test_an_op_log_failure_puts_the_records_and_the_log_back")
CUTOFF = sel(TM, "test_a_run_cut_off_before_its_op_lines_is_found_by_the_next")
OLD = sel("tests/test_intent.py", "test_a_whole_chain_is_green")

CASES = [
    # (name, [(file, old, new)], test selectors, what was broken)
    ("cfg-undeclared", [(C, 'if g["words"] not in kinds:', "if False:")], CONFIG, "the undeclared words kind accepted at config load"),
    ("cfg-mode", [(C, 'if kinds[g["words"]].mode != "append-only":', "if False:")], CONFIG, "a replaced words kind accepted at config load"),
    ("cfg-list", [(C, 'and sk.types.get("words") != "list":', "and False:")], CONFIG, "a replaced stories kind without words = list accepted at config load"),
    ("words-actor-write", [(W, "and (bad := G.words_problems(fields)):", "and (bad := []):")], ACTOR, "record new words skips the actor rule"),
    ("words-actor-lint", [(G, "for p in words_problems(doc)]", "for p in []]")], ACTOR, "G-I2 skips the words actor rule"),
    ("words-amend", [(W, "if (wk := self.store.config.guards.words) and", "if False and")], FROZEN, "the amend refusal on a words record dropped"),
    ("old-form", [(G, "if not (g.words and g.stories and g.stories in cfg.kinds):", "if False:"), (G, 'return cfg.kinds[g.stories].mode == "replaced"', "return True")], OLD, "statements() true in every repo"),
    ("new-mode", [(W, 'if k.mode != "append-only" and not (G.statements(self) and kind == self.store.config.guards.stories):', 'if k.mode != "append-only":')], NEWOK, "record new refuses the replaced story kind"),
    ("created-stamped", [(O, "{' and stamped' if rec.doc.get('body_sha') else ''}", "{' and stamped'}")], NEWOK, "the reply says stamped for an unhashed story"),
    ("rule-a", [(G, "if not STATEMENT_ACTOR_RE.fullmatch(actor):", "if False:")], REFUSED, "rule a: the statement's actor not checked"),
    ("rule-d", [(G, "if rec.kind.name not in kinds:", "if False:")], REFUSED, "rule d: a cited id of another kind accepted"),
    ("rule-d-dead", [(G, 'out.append(f"`words` names {ref}, which is no words record or decision")\n            continue', "continue")], REFUSED + REST, "rule d: a cited id that names nothing accepted"),
    ("rule-e", [(G, "elif status in CONFIRMED and not owned:", "elif False:")], REFUSED, "rule e: a live story citing no owner words accepted"),
    ("rule-c", [(G, 'if doc.get("body_sha"):\n        out.append("carries', 'if False:\n        out.append("carries')], REST, "rule c: body_sha accepted on a statement"),
    ("rule-f", [(G, "if isinstance(invented, bool) or str(invented).strip().lower() in NOT_IDEAS:", "if False:")], REFUSED + INVENTED, "rule f: an empty or yes/no `invented` accepted"),
    ("g-t1-invented", [(G, 'if status == "live" and doc.get("invented") and statements(e):', "if False:")], INVENTED, "G-T1 asks a criterion of an invented story"),
    ("auth-live-alone", [(W, ' and any(self._owner_words(str(w)) for w in D.as_list(d.get("words")))', "")], AUTH, "a live story counts as owner's whatever it cites"),
    ("auth-invented", [(W, ' and not d.get("invented") and any(', " and any(")], AUTH, "an invented story counts as owner's"),
    ("auth-recursion", [(W, 'if srec.kind.name == self._role("decision"):\n            return self._owner_record(ref, None)[1]\n        return False', "return self._owner_record(ref, None)[1]")], AUTH, "_owner_words follows stories"),
    ("auth-words", [(W, "if srec.kind.name == self.store.config.guards.words:  # the owner's words, kept apart", "if False:  # the owner's words, kept apart")], AUTH, "a words record is no owner record"),
    ("decide-invented", [(W, ' and not d.get("invented") and any(', " and any("), (W, 'any(self._owner_words(str(w)) for w in D.as_list(d.get("words")))', "True")], DECIDE, "ask decide takes an invented story as the owner's"),
    ("decide-live-alone", [(W, 'and any(self._owner_words(str(w)) for w in D.as_list(d.get("words")))', "")], DECIDE, "ask decide takes a story resting on an agent's call as the owner's"),
    ("decide-deferred", [(W, 'not in ("SUPERSEDED", "REJECTED", "DEFERRED")\n\n    def _holds_stories', 'not in ("SUPERSEDED", "REJECTED")\n\n    def _holds_stories')], DECIDE, "a story citing only a DEFERRED owner decision counts as the owner's"),
    ("decide-words", [(W, "if srec.kind.name == self.store.config.guards.words:  # the owner's words, kept apart", "if False:  # the owner's words, kept apart")], DECIDE, "ask decide refuses a words record as its source"),
    ("why-stories", [(W, "if g.stories and G.statements(self):", "if False:")], WHY, "why skips the stories that cite the id"),
    ("why-source-substring", [(W, 'if src and word.search(" ".join(str(x) for x in D.as_list(src)) if isinstance(src, list) else str(src)):', "if src and target in str(src):")], WHY, "a task's source matched as a substring"),
    ("retire-owner-ref", [(W, "            if not cited:", "            if False:")], RETIRE, "an owner's retire needs no record of their words"),
    ("retire-subset", [(W, "                    if missing:", "                    if False:")], AGENT, "an agent's successor need not cite the old words"),
    ("retire-amend", [(W, '**({"log": {rid: head + why}} if apart else {"amend": {rid: head + why}})', "amend={rid: head + why}")], RETIRE, "the new form's retire writes an amendment, not a log line"),
    ("confirm", [(W, "        if G.statements(self):\n            raise Refusal(f\"`record confirm`", "        if False:\n            raise Refusal(f\"`record confirm`")], CONFIRM, "record confirm allowed in the new form"),
    ("site-words", [(S, "*self.board, self.words) if k))", "*self.board) if k))")], SITE, "the words kind left out of the site's kinds"),
    ("store-log", [("src/context_engine/store.py", 'if r.kind.mode == "append-only":\n                    raise Refusal(f"{i} is an append-only record"', 'if False:\n                    raise Refusal(f"{i} is an append-only record"')], LOG, "store.update takes a log line on an append-only record"),
]
CASES += [
    ("withdrawn-count", [(W, "return not retired or any(", "return True or any(")], WITHDRAWN, "words count though every story citing them is retired"),
    ("withdrawn-decide", [(W, "return not retired or any(", "return True or any(")], DECIDE, "ask decide takes withdrawn words as its source"),
    ("withdrawn-invented", [(W, ' and not s.get("invented") for s in citing)', " for s in citing)")], WITHDRAWN, "an invented story brings withdrawn words back"),
    ("withdrawn-shared", [(W, 'return not retired or any(s.get("story_status") != "retired" and not s.get("invented") for s in citing)', "return not retired")], SHARED[:1], "one retired story silences words another still cites"),
    ("withdrawn-mixed", [(W, 'return not retired or any(s.get("story_status") != "retired" and not s.get("invented") for s in citing)', "return not retired")], SHARED[1:], "a message named by a retire never counts, though a live story cites it"),
    ("words-state", [(W, ' or str(srec.doc.get("status") or "stable") != "stable"', "")], STATE, "a deprecated or draft words record counts"),
    ("new-cites-withdrawn", [(W, "for w in gone if not any(w in p for p in problems)]", "for w in []]")], WITHDRAWN, "record new takes a story citing withdrawn words"),
    ("new-cites-deprecated", [(W, "for w in gone if not any(w in p for p in problems)]", "for w in []]")], STATE, "record new takes a story citing deprecated words"),
    ("retire-own-words", [(W, 'if cited and set(cited) <= set(map(str, D.as_list(o.get("words")))):', "if False:")], OWNWORDS, "a story's own words withdraw it"),
    ("retire-two", [(W, "self._owner_words(ref, withdrawing=True)", "self._owner_words(ref)")], OWNWORDS, "one message cannot withdraw a second story"),
    ("kind-hole", [(W, 'if self._holds_stories(srec.kind) and str(d.get("story_status")) == "live":', 'if str(d.get("story_status")) == "live":')], OWNKIND, "an agent's decision with story_status: live is an owner record"),
    ("kind-unset-type", [(W, 'return kind.type == "Story" or "story_status" in', 'return "story_status" in')], OWNKIND, "with [guards] stories unset a Story kind declaring no story_status does not count"),
    ("kind-unset-key", [(W, 'return kind.type == "Story" or "story_status" in (*kind.enums, *kind.required)', 'return kind.type == "Story"')], OWNKIND, "with [guards] stories unset a kind declaring story_status does not count"),
    ("kind-unset-any", [(W, 'return kind.type == "Story" or "story_status" in', 'return True or "story_status" in')], OWNKIND, "with [guards] stories unset any record with story_status: live counts"),
    ("hint-off", [(W, "                if G.statements(self) else \"\")", "                if True else \"\")")], HINT, "the cited-words text shown where words are not kept apart"),
]
LEAD = sel(T, "test_only_the_ids_before_the_colon_withdraw_and_the_reply_names_them")
CARRY = sel(T, "test_an_agents_retire_never_stops_owner_words_from_counting")
MIXED = sel(T, "test_a_mixed_message_retired_first_counts_again_through_a_standing_story")
CASES += [
    ("lead-ids", [(W, "ID_RE.findall(lead[1]) if lead else ()", "ID_RE.findall(why)")], LEAD, "every id in --why is taken as withdrawing"),
    ("lead-reply", [(W, "; took {', '.join(cited)} as the withdrawing words", "")], LEAD, "the reply does not name what it took"),
    ("agent-invented", [(W, 'if n.get("invented"):  # an invented story carries', 'if False:  # an invented story carries')], CARRY, "an agent retires a story in favour of an invented one"),
    ("agent-missing", [(W, "                    if missing:", "                    if False:")], CARRY, "an agent's successor leaves out words the old story cites"),
    ("mixed-new-text", [(W, "; where {w} withdrew one thing and asks for another, add {w} by hand to `words` of a standing story that asks for it, and it counts again", "")], MIXED, "record new's refusal says only: a new owner message"),
    ("mixed-hint", [(W, " (where that message also asks for something else, add its id by hand to `words` of a standing story that asks for it)", "")], MIXED, "the covered-by refusal leaves the mixed message out"),
]
# the migration script's cases (tools/migrate_story_words.py) are appended by the same file below
CASES += [
    ("mig-dry-run", [(M, "    if not apply:\n", "    if False:\n")], sel(TM, "test_the_dry_run_writes_nothing"), "the dry run writes"),
    ("mig-drop-amendment", [(M, "doc.set_body(old_body)", "doc.set_body(old_body.split('## Amendments')[0])")], sel(TM, "test_apply_moves_every_body_under_an_unchanged_hash"), "the last amendment dropped while copying"),
    ("mig-hash-compare", [(M, "if new_sha != old_sha:", "if False:")], sel(TM, "test_a_copy_whose_hash_is_not_the_storys_is_refused_and_nothing_is_written"), "the hash comparison dropped"),
    ("mig-not-switched", [(M, "if not G.statements(engine):", "if False:")], sel(TM, "test_the_script_refuses_what_it_must_and_writes_nothing"), "the config-switched refusal dropped"),
    ("mig-agent-story", [(M, "if not G.CONFIRM_BY_RE.fullmatch(actor):", "if False:")], sel(TM, "test_the_script_refuses_what_it_must_and_writes_nothing"), "agent-reconstructed stories accepted"),
    ("mig-amend-entry", [(M, "if OP_ENTRY_RE.search(body):", "if False:")], sel(TM, "test_the_script_refuses_what_it_must_and_writes_nothing"), "op-owned amendment entries accepted"),
    ("mig-edited-body", [(M, "if okf.typed_sha(body) != stored:", "if False:")], sel(TM, "test_the_script_refuses_what_it_must_and_writes_nothing"), "an edited body accepted"),
    ("mig-unknown-id", [(M, "if unknown:", "if False:")], sel(TM, "test_the_script_refuses_what_it_must_and_writes_nothing"), "a statement for an unknown story accepted"),
    ("mig-empty-statement", [(M, "if empty:", "if False:")], sel(TM, "test_the_script_refuses_what_it_must_and_writes_nothing"), "an empty statement accepted"),
    ("mig-uncommitted", [(M, "    if held:", "    if False:")], sel(TM, "test_the_script_refuses_what_it_must_and_writes_nothing"), "uncommitted stories overwritten"),
    ("mig-no-session", [(M, "if not session or not who:", "if False:")], sel(TM, "test_the_script_refuses_without_a_session_and_an_actor"), "a run with no session accepted"),
    ("mig-after-check", [(M, "raise CheckFailed(bad)", "pass")], sel(TM, "test_a_red_check_after_the_write_exits_1_and_puts_everything_back"), "a red check after the write exits 0 and stays written"),
    ("mig-series", [(M, "number(rid) if fresh else max(used, default=0) + 1", "number(rid)")], sel(TM, "test_a_words_series_that_exists_is_continued"), "an existing words series not continued"),
    ("mig-op-fields", [(M, "if before.get(k) != sdoc.data.get(k)]", "]")], sel(TM, "test_apply_moves_every_body_under_an_unchanged_hash"), "an op line names fields its story did not change"),
    ("mig-two-writes", [(M, "store._write_all(recs, lambda r:", "(lambda *a: [store._write(r.path, r.doc) for r in recs])(recs, lambda r:"), (M, "store._replace(p, data)", "pass")], sel(TM, "test_a_write_failing_halfway_leaves_the_tree_unchanged"), "separate writes with nothing put back"),
    ("mig-undo", [(M, "store._replace(p, data)", "pass")], LOGFAIL, "an op log failure leaves the records written"),
    ("mig-undo-check", [(M, "store._replace(p, data)", "pass")], sel(TM, "test_a_red_check_after_the_write_exits_1_and_puts_everything_back"), "a red check leaves the records written"),
    ("mig-undo-log", [(M, "for p in [*paths, log]}", "for p in paths}")], LOGFAIL, "the op log keeps the lines of a run that was undone"),
    ("mig-undo-dir", [(M, "                d.rmdir()", "                pass")], LOGFAIL, "the words directory a failed run made stays"),
    ("mig-lock", [(M, "        with engine.store._lock() if args.apply else contextlib.nullcontext():  # nobody writes between the read and the write\n            return migrate(engine, root, statements, session, who, args.apply)",
                   "        early = plan(engine, statements)\n        globals()['plan'] = lambda *a: early\n        with engine.store._lock() if args.apply else contextlib.nullcontext():\n            return migrate(engine, root, statements, session, who, args.apply)")],
     sel(TM, "test_what_another_session_wrote_before_the_lock_was_ours_is_read"), "the stories are read before the lock"),
    ("mig-cut-off", [(M, "if lost := unlogged(engine):", "if lost := []:")], CUTOFF, "a re-run says nothing about missing op lines"),
    ("mig-cut-off-story", [(M, 'for op, i in (("new", rid), ("migrate", str(story)))', 'for op, i in (("new", rid),)')], CUTOFF, "a missing `migrate` line not found"),
    ("mig-statements-file", [("tools/story_statements_ce349.toml", "[US-36]", "[US-3600]")], sel(TM, "test_the_tracked_statements_file_has_the_sixteen_ids_of_the_plan"), "one statement's id changed"),
]


def rd(p: Path) -> str:
    with open(p, encoding="utf-8", newline="") as f:
        return f.read()


def wr(p: Path, text: str) -> None:
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def main() -> int:
    copy = Path(sys.argv[1])
    want = set(sys.argv[2:])
    if not copy.exists():
        shutil.copytree(REPO, copy, ignore=shutil.ignore_patterns(".scratch", "__pycache__", "build", ".git", ".claude"))
        subprocess.run(["git", "init", "-q"], cwd=copy, check=True)  # the scope guard lists files through git
    bad = 0
    for name, edits, tests, what in CASES:
        if want and name not in want:
            continue
        saved = {}
        try:
            for f, old, new in edits:
                p = copy / f
                saved.setdefault(f, rd(p))
                if old not in rd(p):
                    raise SystemExit(f"{name}: pattern not found in {f}: {old[:70]!r}")
                wr(p, rd(p).replace(old, new, 1))
            env = {**os.environ, "PYTHONPYCACHEPREFIX": tempfile.mkdtemp(prefix="pyc-"), "PYTHONPATH": str(copy / "src")}
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *tests], cwd=copy, env=env, capture_output=True, text=True)
            red = r.returncode != 0 and "failed" in r.stdout
            first = next((ln for ln in r.stdout.splitlines() if ln.startswith("FAILED tests/")), "no FAILED line")
            print(f"{'Sabotage' if red else 'NOT RED'}: {what} -> {first.removeprefix('FAILED ').split(' - ')[0]} red", flush=True)
            bad += not red
        finally:
            for f, text in saved.items():
                wr(copy / f, text)
    return bad


if __name__ == "__main__":
    sys.exit(main())
