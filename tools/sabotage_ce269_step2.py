"""CE-269 step 2 sabotage table (DEC-11): break what each AC-39, AC-72, AC-227 and AC-228 test guards (`superseded_by` as
one path, G-D3 on it, the two refusals, `record migrate`); every run must go red.

Run from the repo root: `<interpreter> tools/sabotage_ce269_step2.py`. It restores every file it touches.
The patterns are exact source lines from 2026-12-02a; when the code moves, a pattern stops matching and the
script stops with an AssertionError naming it, rather than passing quietly. Each run gets a fresh bytecode cache
(PYTHONPYCACHEPREFIX), as in sabotage_ce2.py. Shape of sabotage_ce5.py.
"""
import os, pathlib, subprocess, sys, tempfile

PY_EXE = sys.executable
G = "src/context_engine/guards.py"
W = "src/context_engine/working.py"
D = "src/context_engine/decisions.py"
ST = "src/context_engine/store.py"
OP = "src/context_engine/ops.py"
CLI = "src/context_engine/cli.py"
T = "tests/test_migrate.py"
R = "tests/test_retire.py"
S = [
    ("AC-39", W, '            if have:\n                raise Refusal(f"{old} is already superseded by {have[0]}', '            if False:\n                raise Refusal(f"{old} is already superseded by {have[0]}', T + " -k already_superseded_by_another"),
    ("AC-227", D, "    text = str(value)\n    if _BARE_ID.match(text):", "    return as_list(value)\n    text = str(value)\n    if _BARE_ID.match(text):", T + " -k 'one_helper or file_name or old_list'"),
    ("AC-227", W, 'o.set("superseded_by", D.superseded_path(recs[new].path, recs[old].path))', 'o.set("superseded_by", [new])', T + " -k file_name_and_stays_clean"),
    ("AC-72", W, 'o.set("superseded_by", D.superseded_path(recs[new].path, recs[rid].path))', 'o.set("superseded_by", [new])', R + " -k writes_the_status"),
    ("AC-227", G, '    if "/" in value or', '    if False and "/" in value or', T + " -k 'g_d3_refuses and (dotdot or slash or scheme)'"),
    ("AC-227", G, "    if not target.is_file():", "    if False:", T + " -k 'g_d3_refuses and missing'"),
    ("AC-227", G, "    if own != named:", "    if False:", T + " -k 'g_d3_refuses and disagrees'"),
    ("AC-227", G, '(D.superseded_ids if back == "superseded_by" else D.as_list)(heads[target]', "(D.as_list)(heads[target]", T + " -k file_name_and_stays_clean"),
    ("AC-227", ST, '            if okf.DEPRECATED_SHAPES.get(key) == "list" and want == "path" and isinstance(doc.get(key), list):', "            if False:", T + " -k old_list_shape"),
    ("AC-227", ST, "        return not isinstance(value, str) or not value or any(c.isspace() for c in value)", "        return False", T + " -k path_type"),
    ("AC-227", D, '    return superseded_ids(doc.get(name)) if name == "superseded_by" else as_list(doc.get(name))', "    return as_list(doc.get(name))", T + " -k file_name_and_stays_clean"),
    ("AC-39", D, '        if len(e.links.get("superseded_by", [])) > 1:', "        if False:", T + " -k two_replacements"),
    ("AC-39", W, '            if e.links.get("superseded_by"):  # OKF v0.3', "            if False:  # OKF v0.3", T + " -k import_writes"),
    ("AC-228", W, "        if key not in self.MIGRATIONS:", "        if False:", T + " -k migrate_refuses_whole"),
    ("AC-228", W, "                if len(ids) != 1:", "                if False:", T + " -k migrate_refuses_whole"),
    ("AC-228", W, "                if len(hits) != 1:", "                if False:", T + " -k migrate_refuses_whole"),
    ("AC-228", W, '        if listed:\n            raise Refusal(f"[kinds.', '        if False:\n            raise Refusal(f"[kinds.', T + " -k still_types"),
    ("AC-228", W, "        if not apply:\n            tail", "        if False:\n            tail", T + " -k dry_run"),
    ("AC-228", W, "                recs[rid].doc.set(key, new)", '                recs[rid].doc.set(key, new); recs[rid].doc.set("title", "x")', T + " -k dry_run"),
    ("AC-228", W, '        if not plan:\n            return f"nothing to migrate', '        if False:\n            return f"nothing to migrate', T + " -k dry_run"),
    ("AC-228", CLI, '    ("record", "migrate"): "record_migrate",', '    ("record", "migrate"): "record_confirm",', T + " -k cli_and_the_mcp"),
    ("AC-228", OP, 'or kw.get("apply") is False:', "or False:", T + " -k dry_run"),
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
        print(f"{ac:6} {'RED ' if red else 'GREEN!'} {old.strip().splitlines()[0][:55]!r:60} -> {last}")
    finally:
        p.write_bytes(raw)
print("ALL RED" if ok else "SOME SABOTAGE STAYED GREEN")
