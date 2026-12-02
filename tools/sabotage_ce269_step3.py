"""CE-269 step 3 sabotage table (DEC-11): break what each AC-229 test guards (the bundle-root index.md: G-D11's bundle keys,
G-D14's version pin, the repo test); every run must go red.

Run from the repo root: `<interpreter> tools/sabotage_ce269_step3.py`. It restores every file it touches (a file to delete is
moved aside and put back). The patterns are exact source lines from 2026-12-02a; when the code moves, a pattern stops
matching and the script stops with an AssertionError naming it, rather than passing quietly. Each run gets a fresh bytecode
cache (PYTHONPYCACHEPREFIX), as in sabotage_ce2.py. Shape of sabotage_ce5.py.
"""
import os, pathlib, subprocess, sys, tempfile

PY_EXE = sys.executable
ST = "src/context_engine/store.py"
G = "src/context_engine/guards.py"
T = "tests/test_okf_pin.py"
R = "tests/test_repo_records.py"
TS = "tests/test_store.py"
IDX = "tasks/index.md"
# (what, file, old, new, test selection); new=None deletes the file
S = [
    ("version 0.2 in a bundle index", IDX, 'okf_version: "0.3"', 'okf_version: "0.2"', R + "::test_every_bundle_directory_declares_the_pinned_okf_version"),
    ("G-D14 drops the version check", G, 'doc.data["okf_version"] != okf.SPEC_VERSION', "False", T + " -k bundle_index_declaring"),
    ("unquoted okf_version in tasks/index.md", IDX, 'okf_version: "0.3"', "okf_version: 0.3", R + "::test_every_bundle_directory_declares_the_pinned_okf_version"),
    ("tasks/index.md deleted", IDX, None, None, R + "::test_every_bundle_directory_declares_the_pinned_okf_version"),
    ("G-D11 drops the INDEX_KEYS allowance", ST, "k not in okf.INDEX_KEYS and not k.startswith(\"x-\")", "True", TS + " -k bundle_root_index"),
    ("G-D11 drops the subdirectory rule", ST, "if path.parent != base:", "if False:", TS + " -k bundle_root_index"),
    ("orient says git rm for a bundle root index", "src/context_engine/working.py", 'meta = idx.name == "index.md" and', 'meta = False and', T + " -k replaced_not_removed"),
    ("G-D14 rejects a missing index.md", G, "            continue  # OKF §11.2: a reader never rejects a bundle for lacking one", "            out.append(Failure('G-D14', d, 'no index', 'x'))", T + " -k pinned_version_or_no_index"),
]
ok = True
for what, f, old, new, sel in S:
    p = pathlib.Path(f)
    raw = p.read_bytes()
    try:
        if old is None:
            p.unlink()
        else:
            orig = raw.decode("utf-8").replace("\r\n", "\n")
            assert orig.count(old) == 1, (what, old[:60])
            p.write_bytes(orig.replace(old, new).encode("utf-8"))
        path, *k = sel.split(" -k ")
        args = [PY_EXE, "-m", "pytest", "-q", "-p", "no:cacheprovider", path] + (["-k", k[0].strip("'")] if k else [])
        with tempfile.TemporaryDirectory() as cache:
            r = subprocess.run(args, capture_output=True, text=True, timeout=600, env={**os.environ, "PYTHONPYCACHEPREFIX": cache})
        last = [l for l in r.stdout.splitlines() if "passed" in l or "failed" in l or "error" in l][-1:]
        red = r.returncode != 0
        ok &= red
        print(f"AC-229 {'RED ' if red else 'GREEN!'} {what!r:50} -> {last}")
    finally:
        p.write_bytes(raw)
print("ALL RED" if ok else "SOME SABOTAGE STAYED GREEN")
