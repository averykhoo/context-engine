"""CE-269 sabotage table (DEC-11): break what each AC-225 test guards (the OKF v0.3 pin and G-D14); every run must go red.

Run from the repo root: `<interpreter> tools/sabotage_ce269.py`. It restores every file it touches.
The patterns are exact source lines from 2026-12-02a; when the code moves, a pattern stops matching and the
script stops with an AssertionError naming it, rather than passing quietly. Each run gets a fresh bytecode cache
(PYTHONPYCACHEPREFIX), as in sabotage_ce2.py. Shape of sabotage_ce5.py.
"""
import os, pathlib, subprocess, sys, tempfile

PY_EXE = sys.executable
O = "src/context_engine/okf.py"
G = "src/context_engine/guards.py"
W = "src/context_engine/working.py"
T = "tests/test_okf_pin.py"
S = [
    ("AC-225", G, "supersede_links(e) + okf_keys(e) + record_refs", "supersede_links(e) + record_refs", T + " -k 'cannot_hold or wrong_shape'"),
    ("AC-225", O, 'DEPRECATED_SHAPES = {"superseded_by": "list"}', "DEPRECATED_SHAPES = {}", T + " -k read_and_noticed"),
    ("AC-225", G, "    _, cfg, recs = _okf_scan(e)\n", "    return []\n", T + " -k read_and_noticed"),
    ("AC-225", W, "        out += G.okf_notices(self)", "        out += []", T + " -k read_and_noticed"),
    ("AC-225", T, 'reviewed = {"status", "superseded_by"}', 'reviewed = {"status"}', T + " -k engine_writes"),
    ("AC-225", O, 'SPEC_VERSION = "0.3"', 'SPEC_VERSION = "0.2"', T + " -k pin_names"),
    ("AC-225", O, 'if shape == "mapping":\n        return None if isinstance(value, dict)', 'if shape == "mapping":\n        return None if True or isinstance(value, dict)', T + " -k wrong_shape"),
    ("AC-225", G, "            if shape is None or typ in okf.CONFIG_FITS[shape]:", "            if True:", T + " -k cannot_hold"),
    ("AC-225", G, "                if isinstance(value, list) and value and okf.DEPRECATED_SHAPES.get(key) == \"list\":", "                if isinstance(value, list) and value:", T + " -k window_emptied"),
]
ok = True
for ac, f, old, new, sel in S:
    p = pathlib.Path(f)
    raw = p.read_bytes()  # restored byte for byte, whatever its line endings
    orig = raw.decode("utf-8").replace("\r\n", "\n")
    assert orig.count(old) == 1, (ac, old[:60])
    try:
        p.write_bytes(orig.replace(old, new).encode("utf-8"))
        path, *k = sel.split(" -k ")
        args = [PY_EXE, "-m", "pytest", "-q", "-p", "no:cacheprovider", path] + (["-k", k[0].strip("'")] if k else [])
        with tempfile.TemporaryDirectory() as cache:
            r = subprocess.run(args, capture_output=True, text=True, timeout=300, env={**os.environ, "PYTHONPYCACHEPREFIX": cache})
        last = [l for l in r.stdout.splitlines() if "passed" in l or "failed" in l or "error" in l][-1:]
        red = r.returncode != 0
        ok &= red
        print(f"{ac:5} {'RED ' if red else 'GREEN!'} {old.strip().splitlines()[0][:55]!r:60} -> {last}")
    finally:
        p.write_bytes(raw)
print("ALL RED" if ok else "SOME SABOTAGE STAYED GREEN")
