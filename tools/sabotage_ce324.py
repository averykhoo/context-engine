"""CE-324 sabotage table (DEC-11): break what each G-W14 test guards; every run must go red.

Run from the repo root: `<interpreter> tools/sabotage_ce324.py [row numbers]`. It restores every file it
touches (as bytes: a text write would turn this repo's LF files into CRLF on Windows). Each row's edit is
one or more exact source snippets; when the code moves, a snippet stops matching and the script stops with an
AssertionError naming it, rather than passing quietly. Each run gets a fresh bytecode cache
(PYTHONPYCACHEPREFIX): Python trusts a .pyc whose source has the same size and mtime second.
Rows 1-9 break guards.py, config.py and the kit README; rows 10-15 break the working.py hooks and the kit runbooks.
"""
import os, pathlib, subprocess, sys, tempfile

PY_EXE = sys.executable
G, C, R = "src/context_engine/guards.py", "src/context_engine/config.py", "src/context_engine/kit/README.md"
T = "tests/test_banner_cites.py"
W = "src/context_engine/working.py"
KP = "src/context_engine/kit/docs/runbooks/procedures.md"

# (row label, [(file, old, new), ...], pytest selection)
S = [
 ("banner_closed_cites returns []", [(G, '    kinds = {k for k in (*e.w.board, e.w.baton, e.w.pause) if k}\n', '    return []\n')], T),
 ("closed narrowed to == closed", [(G, '            if state != "open":\n', '            if state != "open" and state == "closed":\n')], T + " -k one_failure_per_line"),
 ("kind filter dropped", [(G, "                if cfg.kind_for_id(rid).name not in kinds:\n                    continue\n", "                cfg.kind_for_id(rid)\n")], T + " -k open_items_decisions"),
 ("missing record read as closed", [(G, "            except Refusal:\n                continue\n            if state", "            except Refusal:\n                state = 'missing'\n            if state")], T + " -k open_items_decisions"),
 ("condition inverted to == open", [(G, '            if state != "open":\n', '            if state == "open":\n')], T),
 ("G-W14 off not honoured", [(G, '    if "G-W14" in cfg.guards.off:\n        return []\n', "")], T + " -k guards_off"),
 ("banner_cites ignores the file line", [(G, "Failure(\"G-W14\", e.w.handoff, f\"line {first + k - 1}:", "Failure(\"G-W14\", e.w.handoff, f\"line {k}:")], T + " -k one_failure_per_line"),
 ("kit README sentence removed", [(R, "(lint fails a line naming a closed one, G-W14)", "(lint fails some lines)")], T + " -k kit_says"),
 ("G-W14 left out of LINT_IDS", [(C, '"G-W13", "G-W14",', '"G-W13",')], T + " -k kit_says"),
 ("_banner_note hook removed", [(W, '        self._refuse_banner_cites(text, "this banner", ', '        (lambda *a: None)(text, "this banner", ')], T + " -k banner_set_refuses_a_banner or session_close_refuses_a_given"),
 ("kept-banner hook removed", [(W, '            self._refuse_banner_cites(b.text, "the banner kept by this close", ', '            (lambda *a: None)(b.text, "the banner kept by this close", ')], T + " -k keep_a_banner"),
 ("lint_working line removed", [(W, "        out += G.banner_cites(self)  # G-W14", "        out += []  # G-W14")], T + " -k lint_working_reports"),
 ("kit procedures sentence removed", [(KP, "closed fails lint (G-W14)", "closed fails lint")], T + " -k kit_runbooks"),
 ("close banner write re-checks cites", [(W, "actor=actor, cites=False)", "actor=actor)")], T + " -k housekeeping_expires_a_cited_baton"),
 ("lint registered twice", [(W, "        out += G.banner_cites(self)  # G-W14", "        out += G.banner_cites(self) + G.banner_cites(self)  # G-W14")], T + " -k lint_working_reports"),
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
        print(f"{n:2} {label:36} {'RED ' if red else 'GREEN!'} {last}", flush=True)
    finally:
        for f, data in files.items():
            pathlib.Path(f).write_bytes(data)
print("ALL RED" if ok else "SOME SABOTAGE STAYED GREEN")
sys.exit(0 if ok else 1)
