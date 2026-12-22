"""CE-339's sabotage run (historical evidence, tools/README.md): break each new guard in a COPY of the tree (never the
shared one), run its test with a fresh PYTHONPYCACHEPREFIX and the copy's `src` first on PYTHONPATH, and require it
red. Usage: python tools/sabotage_ce339.py <copy dir> [case name ...]; the copy is made here when absent."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CI = "src/context_engine/ci.py"
G = "src/context_engine/gate.py"
L = "src/context_engine/ledger.py"
W = "src/context_engine/working.py"
V = "tests/test_ci_verdict.py"
TG = "tests/test_gate.py"
TC = "tests/test_close_tier.py"
sel = lambda f, *names: [f"{f}::{n}" for n in names]  # noqa: E731

VERDICT = sel(V, "test_ci_verdict_is_green_only_for_the_newest_completed_success_of_the_workflow_on_the_exact_sha")
T = "tests/test_ci.py"
PUSH_DOC = "test_the_push_runbook_and_claude_md_ask_no_local_whole_run_where_ci_is_the_gate"
CLOSE_CI = "test_a_close_recording_a_green_ci_verdict_resets_the_whole_gate_owed_count"
GATE_CI = "test_require_plus_push_with_ci_is_green_on_a_green_run_with_no_local_gate_run"
DIRTY = "test_require_plus_push_with_ci_is_red_on_a_dirty_scope_and_after_head_moves_and_rev_checks_that_commit"

CASES = [
    # (name, [(file, old, new)], test selectors, what was broken)
    ("ci-sha-filter", [(CI, 'r.get("head_sha") == sha and ', "")], VERDICT, "the head_sha filter dropped from _pick"),
    ("ci-path-filter", [(CI, ' and str(r.get("path") or "").split("@")[0] == ci.workflow', "")], VERDICT, "the workflow path filter dropped from _pick"),
    ("ci-conclusion", [(CI, 'if r.get("conclusion") == "success":', 'if r.get("conclusion") != "failure":')], VERDICT, "success read as any conclusion but failure"),
    ("ci-oldest", [(CI, "    return max(runs, key=", "    return min(runs, key=")], VERDICT, "the oldest run decides, not the newest"),
    ("ci-status", [(CI, 'if r.get("status") != "completed":', "if False:")], VERDICT, "a running run is judged by its conclusion field"),
    ("ci-fork", [(CI, """ and ((r.get("head_repository") or {}).get("full_name") or "").lower() == repo.lower()""", "")], VERDICT, "the fork filter dropped from _pick"),
    ("ci-offline-absent", [(CI, 'return Verdict(UNKNOWN, detail=f"CI could not be reached ({type(exc).__name__})")', 'return Verdict(ABSENT, detail="x")')],
     sel(V, "test_ci_verdict_is_unknown_and_never_green_offline_rate_limited_or_on_bad_json"), "an unreachable CI reads absent, not unknown"),
    ("ci-http-error-green", [(CI, "    if status != 200:\n", "    if False:\n")],
     sel(V, "test_ci_verdict_is_unknown_and_never_green_offline_rate_limited_or_on_bad_json"), "an HTTP error status is parsed as an answer"),
    ("ci-token-always", [(CI, "        if status in AUTH_FAILED:", "        if True:")],
     sel(V, "test_a_clean_unauthenticated_answer_never_looks_for_a_token"), "the token is looked for on every call"),
    ("ci-token-in-detail", [(CI, 'detail=f"CI answered HTTP {status}{limited}")', 'detail=f"CI answered HTTP {status}{limited} {hdrs}")')],
     sel(V, "test_ci_token_is_used_only_after_an_auth_failure_and_never_appears_in_any_output"), "the answer's headers (with the token) are put in the detail"),
    ("ci-token-first", [(CI, "        status, hdrs, body = _get(url, dict(base))", '        status, hdrs, body = _get(url, {**base, "Authorization": f"Bearer {_token()}"})')],
     sel(V, "test_ci_token_is_used_only_after_an_auth_failure_and_never_appears_in_any_output"), "the token is sent on the first call"),
    ("ci-git-suffix", [(CI, r'github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$"),', r'github\.com/([^/]+)/([^/]+?)/?$"),')],
     sel(V, "test_the_ci_repo_is_read_from_the_remote_url_or_refused"), "the .git suffix kept in the https repo name"),
    ("ci-unknown-key", [(CI, "    if extra:\n        raise Refusal(f\"[gate.ci] has unknown key", "    if False:\n        raise Refusal(f\"[gate.ci] has unknown key")],
     sel(V, "test_gate_ci_tables_parse_and_refuse_bad_ones"), "[gate.ci]'s unknown-key refusal dropped"),
    ("conftest-network", [("tests/conftest.py", 'raise AssertionError("a test reached the network")', "return 200, {}, b'{\"workflow_runs\": []}'")],
     sel(V, "test_the_conftest_guard_stops_a_test_that_reaches_the_network"), "the conftest guard answers instead of raising"),
    ("status-local-gate", [(G, "    pl, pok = _push_lines(root, gate, rows, sha) if gate.push else ([], True)\n", "    pl, pok = ([], _status(root, gate, name)[0] == 0)\n")],
     sel(TG, GATE_CI), "the CI branch still asks the local gate to be green"),
    ("status-running-green", [(G, "if v.state == CI.GREEN and pok and not dirty:", "if v.state in (CI.GREEN, CI.RUNNING) and pok and not dirty:")],
     sel(TG, "test_require_plus_push_with_ci_is_red_for_every_verdict_but_green_and_names_the_step"), "a running CI reads green"),
    ("status-unknown-green", [(G, "if v.state == CI.GREEN and pok and not dirty:", "if v.state in (CI.GREEN, CI.UNKNOWN) and pok and not dirty:")],
     sel(TG, "test_require_plus_push_with_ci_is_red_when_ci_cannot_be_reached"), "an unreachable CI reads green"),
    ("status-dirty", [(G, "    dirty = [] if rev else _dirty_in(root, gate.scopes[name])\n", "    dirty = []\n")],
     sel(TG, DIRTY), "the CI branch no longer looks for uncommitted scope changes"),
    ("status-rev", [(G, """f"{rev or 'HEAD'}^{{commit}}\"""", """f"HEAD^{{commit}}\"""")], sel(TG, DIRTY), "--rev ignored: HEAD is always checked"),
    ("status-push-check", [(G, "    pl, pok = _push_lines(root, gate, rows, sha) if gate.push else ([], True)\n", "    pl, pok = [], True\n")],
     sel(TG, "test_require_plus_push_with_ci_still_needs_each_declared_push_check"), "declared push checks no longer asked beside CI"),
    ("plain-status-calls-ci", [(G, "    code, text = _status(root, gate, require)\n    body = text.splitlines()\n    last = ", '    if gate.ci:\n        CI.verdict(root, gate.ci, "0" * 40)\n    code, text = _status(root, gate, require)\n    body = text.splitlines()\n    last = ')],
     sel(TG, "test_plain_status_and_require_code_never_call_ci"), "a plain gate status asks CI"),
    ("run-push-local", [(G, 'need = "" if gate.ci else "all" if fresh', 'need = "all" if fresh'), (G, "    if gate.ci:\n        lines.append(", "    if False:\n        lines.append(")],
     sel(TG, "test_run_push_with_ci_never_runs_the_local_gate_and_alone_is_refused"), "gate run --push with [gate.ci] runs the local gate again"),
    ("run-push-alone", [(G, "    if push and not gate.push and gate.ci:", "    if False:")],
     sel(TG, "test_run_push_with_ci_never_runs_the_local_gate_and_alone_is_refused"), "gate run --push with CI and no push check is not refused"),
    ("http-query", [(CI, "?head_sha={sha}&per_page=100", "?head={sha}&per_page=100")],
     sel(TG, "test_ci_verdict_reaches_status_over_a_real_http_server"), "the query's head_sha parameter renamed"),
    ("code-closes-stop", [(L, "        if ci_stop and key_order(e.key) <= key_order(ci_stop):", "        if False:")],
     sel(TC, "test_code_closes_stops_at_the_ci_green_stop"), "code_closes ignores ci_stop"),
    ("stop-recording-close", [(W, "                stop = k if landed else next((c for c in reversed(closes) if key_order(c) < key_order(k)), None)", "                stop = closes[-1] if closes else None")],
     sel(TC, "test_the_ci_stop_is_the_pushing_close_not_the_recording_one_and_a_mid_session_push_stops_before_it"), "the stop is the newest close, not the one that pushed"),
    ("close-ignores-stop", [(W, 'ci_stop = (self._ci_green_stop(led, ci) or "") if gate.ci else ""', 'ci_stop = ""')],
     sel(TC, CLOSE_CI), "_close_gate ignores the CI stop"),
    ("orient-ignores-stop", [(W, "ci_stop = self._ci_green_stop(led) if self.store.config.gate.ci else None", "ci_stop = None")],
     sel(TC, "test_orient_counts_from_the_ci_green_stop"), "_gate_line ignores the CI stop"),
    ("close-skips-ci-check", [(W, 'ci_warn = self._ci_receipt_check(receipts["ci"])', 'ci_warn = ""')],
     sel(TC, "test_a_green_ci_receipt_ci_contradicts_is_refused_before_any_write_and_an_unreachable_ci_warns"), "session_close skips checking a green --ci against CI"),
    ("batons-all", [(W, ' and (whole or (str(r.doc.get("session") or "") and key_order(str(r.doc.get("session"))) <= key_order(gc.ci_stop)))]', "]")],
     sel(TC, "test_a_ci_green_close_marks_done_the_whole_gate_batons_it_covers_only"), "a CI-green close marks every whole gate baton done"),
    ("no-gate-ci-condition", [(W, 'ci_stop = (self._ci_green_stop(led, ci) or "") if gate.ci else ""', 'ci_stop = self._ci_green_stop(led, ci) or ""'),
                              (W, "ci_stop = self._ci_green_stop(led) if self.store.config.gate.ci else None", "ci_stop = self._ci_green_stop(led)")],
     sel(TC, "test_without_gate_ci_a_green_ci_receipt_resets_nothing_and_the_wording_is_unchanged"), "the [gate.ci] condition dropped from the count reset"),
    ("old-wording", [(W, '(CI is the whole gate here) and record the verdict with `--ci`" if gate.ci', '(CI is the whole gate here) and record the verdict with `--ci`" if False'),
                     (W, '(CI is the whole gate here) and record the verdict with `--ci`" if self.store.config.gate.ci', '(CI is the whole gate here) and record the verdict with `--ci`" if False')],
     sel(TC, "test_with_gate_ci_the_owed_line_and_orient_name_the_ci_push_not_a_local_run"), "the owed line and orient keep the local-run wording under [gate.ci]"),
    # fix 1 (owner scope, 2026-12-22): a workflow file alone never makes CI the whole gate
    ("workflow-file-is-gate-ci-status",
     [(G, "        if gate.ci:\n            return _ci_status(", "        if gate.ci or (root / WORKFLOW_FILE).is_file():\n            return _ci_status("),
      (G, "        if not gate.push and not gate.ci:\n", "        if False:\n"),
      (G, "    ci = gate.ci\n    if not (root / ci.workflow)", "    ci = gate.ci or CI.CI(WORKFLOW_FILE, 'o/r')\n    if not (root / ci.workflow)"),
      (G, "GATE_KEYS = (", 'WORKFLOW_FILE = ".github/workflows/gate.yml"\nGATE_KEYS = (')],
     sel(TG, "test_a_workflow_file_without_gate_ci_is_never_read_as_the_whole_gate"), "gate status reads a workflow file on disk as [gate.ci]"),
    ("workflow-file-is-gate-ci-close",
     [(W, 'ci_stop = (self._ci_green_stop(led, ci) or "") if gate.ci else ""', 'ci_stop = (self._ci_green_stop(led, ci) or "") if gate.ci or (self.root / ".github/workflows/gate.yml").is_file() else ""')],
     sel(TC, "test_a_workflow_file_and_a_green_ci_receipt_without_gate_ci_reset_nothing_in_close_or_orient"), "close resets the owed count because a workflow file exists"),
    ("workflow-file-is-gate-ci-orient",
     [(W, "ci_stop = self._ci_green_stop(led) if self.store.config.gate.ci else None", 'ci_stop = self._ci_green_stop(led) if self.store.config.gate.ci or (self.root / ".github/workflows/gate.yml").is_file() else None')],
     sel(TC, "test_a_workflow_file_and_a_green_ci_receipt_without_gate_ci_reset_nothing_in_close_or_orient"), "orient resets the owed count because a workflow file exists"),
    # step 4: this repo's declaration, the runbook row, CLAUDE.md § Gate, the kit template
    ("ci-workflow-pages", [("context.toml", 'workflow = ".github/workflows/gate.yml"', 'workflow = ".github/workflows/pages.yml"')],
     sel(T, "test_this_repo_declares_its_ci_workflow_as_the_whole_gate_and_no_local_push_check"), "[gate.ci] pointed at pages.yml"),
    ("push-table-back", [("context.toml", "[gate.ci]\n", '[gate.push.linux]\ncommand = ["x"]\n[gate.ci]\n')],
     sel(T, "test_this_repo_declares_its_ci_workflow_as_the_whole_gate_and_no_local_push_check"), "a [gate.push.linux] check declared again beside [gate.ci]"),
    ("claude-before-push", [("CLAUDE.md", "the whole gate runs at a batch's end and when", "the whole gate runs at a batch's end, before a push, and when")],
     sel(T, PUSH_DOC), "CLAUDE.md Gate asks a whole run before a push again"),
    ("claude-run-push", [("CLAUDE.md", "Without CI (DEC-20): a whole `gate run`", "Without CI (DEC-20): `gate run --push`")],
     sel(T, PUSH_DOC), "CLAUDE.md Gate names gate run --push again"),
    ("runbook-row-local-run", [("docs/runbooks/procedures.md", "Never a local whole run or a local copy of CI's job", "Then a local copy of CI's job")],
     sel(T, PUSH_DOC), "the [gate.ci] push row allows a local whole run"),
    ("runbook-row-ff", [("docs/runbooks/procedures.md", "(fast-forward only)", "(any push)")],
     sel(T, PUSH_DOC), "the [gate.ci] push row drops the fast-forward"),
    ("template-no-ci-example", [("src/context_engine/kit/context.toml.template", "# [gate.ci]\n# workflow =", "# [gate_ci]\n# workflow =")],
     sel("tests/test_kit.py", "test_the_config_template_names_every_key_the_engine_reads_and_parses"), "the kit template's commented [gate.ci] example removed"),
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
        shutil.copytree(REPO, copy, ignore=shutil.ignore_patterns(".scratch", "__pycache__", "build"))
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
            first = next((ln for ln in r.stdout.splitlines() if ln.startswith("FAILED")), "no FAILED line")
            print(f"{'Sabotage' if red else 'NOT RED'}: {what} -> {first.removeprefix('FAILED ').split(' - ')[0]} red", flush=True)
            bad += not red
        finally:
            for f, text in saved.items():
                wr(copy / f, text)
    return bad


if __name__ == "__main__":
    sys.exit(main())
