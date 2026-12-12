"""CE-309 sabotage table (DEC-11): break what each close-tier test guards; every run must go red.

Run from the repo root: `<interpreter> tools/sabotage_ce309.py [row numbers]`. It restores every file it
touches (as bytes: a text write would turn this repo's LF files into CRLF on Windows). Each row's edit is
one or more exact source snippets; when the code moves, a snippet stops matching and the script stops with an
AssertionError naming it, rather than passing quietly. Each run gets a fresh bytecode cache
(PYTHONPYCACHEPREFIX): Python trusts a .pyc whose source has the same size and mtime second.
"""
import os, pathlib, subprocess, sys, tempfile

PY_EXE = sys.executable
W, G, L, C = "src/context_engine/working.py", "src/context_engine/gate.py", "src/context_engine/ledger.py", "src/context_engine/config.py"
T = "tests/test_close_tier.py"
TPL = "src/context_engine/kit/context.toml.template"
KIT = "tests/test_kit.py::test_the_config_template_names_every_key_the_engine_reads_and_parses"
FINALISE = '        self._finalise(key, actor, render, "session.close", check)\n'
CALL = '        gc = self._close_gate(key, " ".join(receipts["guards"].split()), [*(owed or [])])  # CE-309: the tier, before any write\n'
TOML_LINE = next(ln for ln in pathlib.Path(TPL).read_text(encoding="utf-8").splitlines(keepends=True) if ln.startswith("whole_gate_every"))

# (row label, [(file, old, new), ...], pytest selection)
S = [
 ("AC-260 no tier taken", [(W, "        if t is None:\n            raise Refusal(\"the `guards` receipt opens with no gate tier", "        if t is None and False:\n            raise Refusal(\"the `guards` receipt opens with no gate tier")], T + " -k without_a_tier"),
 ("AC-261 tests run reads whole", [(G, '    if covered(rows, gate, key, here)[0]:\n        return "whole"', '    if covered(rows, gate, key, here)[0] or tests_covering(rows, gate, key, here):\n        return "whole"')], T + " -k whole_claimed"),
 ("AC-261 targeted on any id", [(G, "    if not gate.parts and tests_covering(rows, gate, key, here):", '    if not gate.parts and [r for r in rows if r.get("kind") == TESTS and r.get("status") == PASSED]:')], T + " -k targeted_claimed_after"),
 ("AC-261 no FAILED branch", [(G, '    return "red" if last and last["status"] == FAILED else "none"', '    return "none"')], T + " -k red_and_partial"),
 ("AC-262 session files none", [(W, "        return hits\n", "        return []\n")], T + " -k not_run_is_refused"),
 ("AC-262 no dirty warning", [(W, "            if dirty := GATE._dirty_in(self.root, scope):", "            if False:")], T + " -k uncommitted_scope"),
 ("AC-263 no Still owed check", [(W, '                if not any(clause in " ".join(o.split()) for o in owed):', "                if False:")], T + " -k still_owed_line"),
 ("AC-263 no baton check", [(W, "                if self.w.baton and not any(r.kind.name", "                if False and not any(r.kind.name")], T + " -k whole_gate_baton"),
 ("AC-263 nag one late", [(W, 'nag = every > 0 and count >= every and t != "whole"', 'nag = every > 0 and count > every and t != "whole"')], T + " -k at_whole_gate_every"),
 ("AC-263 nag refuses", [(W, "        return CloseGate(t, guards.rstrip", '        if nag:\n            raise Refusal("nag", "x")\n        return CloseGate(t, guards.rstrip')], T + " -k at_whole_gate_every"),
 ("AC-263 nag writes a baton", [(W, '        if gc.tier != "whole" or not self.w.baton:\n            return ""', '        if gc.owed_line and self.w.baton:\n            self.baton_add(f"{WHOLE_GATE_OWED}: x", "y", session=key, actor=actor)\n        if gc.tier != "whole" or not self.w.baton:\n            return ""')], T + " -k at_whole_gate_every"),
 ("AC-263 whole ends no baton", [(W, '        if gc.tier != "whole" or not self.w.baton:\n            return ""', '        if True:\n            return ""')], T + " -k a_whole_close"),
 ("AC-263 count every close", [(L, '        if t == "not run":\n            continue\n        if t == "whole":\n            return n, e.key, True\n        if t is None:\n            return n, e.key, False\n        n += 1', "        n += 1")], T + " -k count_stops"),
 ("AC-264 phrase always unknown", [(L, '    if id == "unknown":', "    if True:")], T + " -k engine_written_green"),
 ("AC-264 phrase in receipt taken", [(W, "        if L.GREEN_PHRASE in guards:", "        if False:")], T + " -k engine_written_green"),
 ("AC-260 close gate after write", [(W, CALL, "        gc = None\n"), (W, FINALISE, FINALISE + CALL.replace("        gc =", "        gc =", 1))], T + " -k writes_nothing"),
 ("AC-265 follows drops gate line", [(W, "        if line := self._gate_line(led, entry):", "        if False and (line := self._gate_line(led, entry)):")], T + " -k orient_shows"),
 ("AC-265 no owed suffix", [(W, "        if every and n >= every:\n            out += f\"; WHOLE GATE OWED", "        if False:\n            out += f\"; WHOLE GATE OWED")], T + " -k orient_shows"),
 ("AC-260 problem ignores tiers", [(W, '        if t in ("red", "partial"):\n            return None if', '        if False:\n            return None if')], T + " -k g_w6"),
 ("AC-260 pattern on whole receipt", [(W, "            guards = L.tier_rest(guards)\n        if not pattern", "            pass\n        if not pattern")], T + " -k receipt_pattern"),
 ("config accepts negative", [(C, '    if w.get("whole_gate_every", 0) < 0:', "    if False:")], T + " -k below_zero"),
 ("AC-32 template lacks key", [(TPL, TOML_LINE, "")], KIT),
]
only = {int(a) for a in sys.argv[1:]}
ok = True
for n, (label, edits, sel) in enumerate(S, 1):
    if only and n not in only:
        continue
    files = {f: pathlib.Path(f).read_bytes() for f, _, _ in edits}
    try:
        for f, old, new in edits:
            cur = pathlib.Path(f).read_bytes().decode("utf-8")
            assert cur.count(old) == 1, (n, label, old[:70])
            pathlib.Path(f).write_bytes(cur.replace(old, new).encode("utf-8"))
        path, *k = sel.split(" -k ")
        args = [PY_EXE, "-m", "pytest", "-q", "-p", "no:cacheprovider", path] + (["-k", k[0]] if k else [])
        with tempfile.TemporaryDirectory() as cache:
            r = subprocess.run(args, capture_output=True, text=True, timeout=600, env={**os.environ, "PYTHONPYCACHEPREFIX": cache})
        last = [l for l in r.stdout.splitlines() if "passed" in l or "failed" in l or "error" in l][-1:]
        red = r.returncode != 0
        ok &= red
        print(f"{n:2} {label:34} {'RED ' if red else 'GREEN!'} {last}", flush=True)
    finally:
        for f, data in files.items():
            pathlib.Path(f).write_bytes(data)
print("ALL RED" if ok else "SOME SABOTAGE STAYED GREEN")
sys.exit(0 if ok else 1)
