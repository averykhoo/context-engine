"""CE-279's sabotage run (historical evidence, tools/README.md): break each new guard in a COPY of the tree
(never the shared one), run its test with a fresh PYTHONPYCACHEPREFIX and the copy's `src` first on
PYTHONPATH, and require it red. Usage: python tools/sabotage_ce279.py <copy dir> [case name ...]; the copy is
`shutil.copytree` of the repo without .git's history needs: it is made here when absent."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
G = "src/context_engine/gate.py"
D = "src/context_engine/gate_detach.py"
T = "tests/test_gate.py"
SEL = lambda t, f=T: f"{f}::{t}"

CASES = [
    # (name, [(file, old, new)], test selector(s), what was broken)
    ("push-part-collision", [(G, " or name in {x.name for x in parts}", "")], [SEL("test_push_checks_parse_and_refuse_bad_tables")], "the push-name/part-name collision check dropped"),
    ("push-row-covers", [(G, 'if row.get("scopes", {}).get(key) == here and row.get("status") in (PASSED, FAILED):', 'if (row.get("scopes", {}).get(key) == here or row.get("kind") == "push") and row.get("status") in (PASSED, FAILED):')], [SEL("test_a_push_row_never_covers_a_scope")], "covering() counts a push row toward any scope"),
    ("push-sha-reread", [(G, '"kind": "push", "commit": sha,', '"kind": "push", "commit": _git(root, "rev-parse", "HEAD").decode().strip(),')], [SEL("test_run_push_runs_the_check_on_the_sha_it_resolved_once_and_records_that_commit")], "the push row's commit re-read from HEAD after the check ran"),
    ("push-always-local", [(G, '    if not gate.require:\n        return "all"\n    if gate.parts:', '    if True:\n        return "all"\n    if gate.parts:')], [SEL("test_run_push_skips_a_covered_local_gate_and_a_check_already_passed_on_head"), SEL("test_a_gate_of_parts_runs_only_its_stale_parts_before_the_push_checks")], "_local_covered always asks for the whole local gate"),
    ("push-never-skips-a-check", [(G, "        if not fresh and push_covering(read_rows(ledger), check, sha):", "        if False:")], [SEL("test_run_push_skips_a_covered_local_gate_and_a_check_already_passed_on_head")], "a check already passed on HEAD is re-run"),
    ("push-commit-match", [(G, 'r.get("part") == check.name and r.get("commit") == sha and r.get("status") in (PASSED, FAILED)]\n    if seen and seen[-1]["status"] == PASSED', 'r.get("part") == check.name and r.get("status") in (PASSED, FAILED)]\n    if seen and seen[-1]["status"] == PASSED')], [SEL("test_require_plus_push_is_green_only_for_a_passed_check_on_head_and_a_clean_scope")], "push_covering ignores which commit the row tested"),
    ("push-status-ignored", [(G, 'if seen and seen[-1]["status"] == PASSED and list(seen[-1].get("command", [])) == list(check.command):', 'if seen and list(seen[-1].get("command", [])) == list(check.command):')], [SEL("test_require_plus_push_is_green_only_for_a_passed_check_on_head_and_a_clean_scope")], "push_covering accepts a FAILED row"),
    ("push-dirty-ignored-in-status", [(G, "        dirty = _dirty_in(root, gate.scopes[name])", "        dirty = []")], [SEL("test_require_plus_push_is_green_only_for_a_passed_check_on_head_and_a_clean_scope")], "+push no longer looks for uncommitted changes in the scope"),
    ("push-dirty-not-refused", [(G, "    if dirty:\n        raise Refusal(f\"{gate.require!r} has uncommitted", "    if False:\n        raise Refusal(f\"{gate.require!r} has uncommitted")], [SEL("test_run_push_refuses_uncommitted_changes_in_the_require_scope_and_writes_nothing")], "gate run --push no longer refuses an uncommitted scope"),
    ("plain-run-runs-push", [(G, "    if push:\n        return _run_push(", "    if push or gate.push:\n        return _run_push(")], [SEL("test_plain_gate_run_never_runs_push_checks_and_push_flags_are_checked")], "a plain gate run also runs push checks"),
    ("push-flag-combos", [(G, '    if push and (readers or parts or stale):', '    if False:')], [SEL("test_plain_gate_run_never_runs_push_checks_and_push_flags_are_checked")], "--push with --stale no longer refused"),
    ("linux-check-rev", [("context.toml", '"tools/linux_gate.py", "{rev}"]', '"tools/linux_gate.py"]')], [SEL("test_this_repo_declares_the_linux_check_as_a_push_check_on_its_rev", "tests/test_ci.py")], "[gate.push.linux] without {rev}"),
    ("detached-holder-run-id", [(G, '+ (f", run {run_id}" if run_id else "")', '+ ""')], [SEL("test_a_detached_run_returns_at_once_holds_the_lock_until_it_ends_and_is_read_by_status_and_wait")], "the lock's holder line no longer names the detached run"),
    ("detached-not-listed-running", [(D, '        if kind == "running":\n            out.append(f"detached run {st[\'id\']}: RUNNING', '        if False:\n            out.append(f"detached run {st[\'id\']}: RUNNING')], [SEL("test_a_detached_run_returns_at_once_holds_the_lock_until_it_ends_and_is_read_by_status_and_wait")], "gate status does not list a live detached run"),
    ("dead-reads-running", [(D, '    if state == "running" and alive(int(st.get("pid", 0) or 0)) and f"run {st.get(\'id\')}" in holder_of(ledger_dir / "run.lock"):', '    if state == "running":')], [SEL("test_a_killed_detached_run_leaves_no_row_reads_abandoned_and_never_green")], "a running file with a dead process reads running, not abandoned"),
    ("killed-appends-passed-row", [(G, "            if run_id:\n                D.write_state(ledger.parent, run_id, started)", "            if run_id:\n                D.write_state(ledger.parent, run_id, started)\n                open(ledger, 'a', encoding='utf-8').write(json.dumps({'status': 'PASSED', 'scopes': scope_ids(root, gate), 'command': list(gate.command), 'part': 'all', 'started': 'x', 'seconds': 0}) + chr(10))")], [SEL("test_a_killed_detached_run_leaves_no_row_reads_abandoned_and_never_green")], "the child records a PASSED row when it starts"),
    ("spawn-ignores-refused", [(D, '        if st and st.get("state") == "refused":\n            raise Refusal(', '        if False:\n            raise Refusal(')], [SEL("test_a_detached_run_refused_by_a_held_lock_says_so_and_leaves_no_running_state")], "the parent ignores the child's refused state"),
    ("alive-terminates", [(D, "        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION", "        h = k32.OpenProcess(0x1001, False, pid); k32.TerminateProcess(h, 1)  # what os.kill does on Windows")], [SEL("test_alive_never_kills_the_process_it_probes")], "alive() probes with TerminateProcess (os.kill on Windows)"),
    ("wait-always-zero", [(D, '            return int(st.get("exit", 1)), str(st.get("reply", ""))', '            return 0, str(st.get("reply", ""))')], [SEL("test_gate_wait_returns_the_run_s_exit_and_reply_and_refuses_an_unknown_id")], "gate wait exits 0 whatever the run did"),
    ("tools-row-missing", [("tools/README.md", "| `linux_gate.py` | maintained |", "| `linux_gate_gone.py` | maintained |")], [SEL("test_every_tool_is_listed_once_as_maintained_or_historical", "tests/test_tools.py")], "a tool's row removed from tools/README.md"),
    ("tools-hardcoded-session", [("tools/count_context.py", '"""', '"""\nimport os\nos.environ["CE_SES' + 'SION"] = "2026-12-05c"\n"""'), ], [SEL("test_no_tool_hard_codes_a_session_key", "tests/test_tools.py")], 'tools/count_context.py assigns a literal session key to the CE_SESSION environment variable'),
    ("runbook-sentence", [("docs/runbooks/fan-out.md", "An agent never waits on a gate", "An agent may wait on a gate"), ("src/context_engine/kit/docs/runbooks/fan-out.md", "An agent never waits on a gate", "An agent may wait on a gate")], [SEL("test_gate_and_fan_out_runbooks_say_how_to_run_a_long_gate", "tests/test_method_runbooks.py")], "fan-out.md (both copies) says an agent may wait on a gate"),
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
                text = rd(p)
                saved.setdefault(f, text)
                if old not in saved[f]:
                    raise SystemExit(f"{name}: pattern not found in {f}: {old[:60]!r}")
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
