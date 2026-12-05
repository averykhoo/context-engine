"""CE-28 sabotage table (sabotage rule, CLAUDE.md): break what each cross-repo question index test
guards; every run must go red for its row.

Run from the repo root: `<interpreter> tools/sabotage_ce28.py`. It restores every file it touches,
byte for byte. The patterns are exact source text from 2026-12-05; when the text moves, a pattern
stops matching and the script stops with an AssertionError naming it, rather than passing quietly.
Each run gets a fresh bytecode cache (PYTHONPYCACHEPREFIX), so a same-length sabotage never runs a
stale .pyc.
"""
import os, pathlib, subprocess, sys, tempfile

PY_EXE = sys.executable
XR = "src/context_engine/xrepo.py"
WK = "src/context_engine/working.py"
CF = "src/context_engine/config.py"
T = "tests/test_xrepo.py"
S = [
    ("start-publish", WK, "        self.publish_warning = xrepo.publish(self, key)", "        self.publish_warning = ''", T + " -k session_start_publishes"),
    ("default-on", CF, '    question_index: str = ""', '    question_index: str = "~/.claude/owner-questions.md"', T + " -k unset_nothing_is_written"),
    ("own-root", XR, '    return [s for s in shards if s["root"] != mine], bad', "    return list(shards), bad", T + " -k never_its_own"),
    ("days-rule", XR, "        return (e.today() - dt.date.fromisoformat(last[:10])).days >= days", "        return False", T + " -k days_rule_is_reapplied"),
    ("unconditional-part", WK, "        if line := xrepo.overdue_line(self):", "        if line := (xrepo.overdue_line(self) or 'also 0 overdue questions in other repos: none'):", T + " -k no_cross_repo_part"),
    ("root-exists", XR, '        if not Path(s["root"]).exists():  # a deleted or moved repo\n            continue\n', "", T + " -k vanished_repo"),
    ("parse-guard", XR, "        except (OSError, ValueError):\n            bad += 1\n            continue\n", "        except OSError:\n            bad += 1\n            continue\n", T + " -k vanished_repo"),
    ("oserror", XR, "    except OSError as err:\n        return f\"warning:", "    except ZeroDivisionError as err:\n        return f\"warning:", T + " -k unwritable_index"),
    ("close-publish", WK, "        if warn := xrepo.publish(self, key):  # CE-28, FRAMEWORK §5.6: a question raised", "        if False:  # CE-28, FRAMEWORK §5.6: a question raised", T + " -k republishes"),
    ("shard-name", XR, "    return f\"{resolved.name}-{hashlib.sha256(resolved.as_posix().encode('utf-8')).hexdigest()[:8]}.json\"", "    return f\"{resolved.name}.json\"", T + " -k two_clones"),
    ("relative-ok", CF, "    if qi and not (os.path.isabs(os.path.expanduser(qi)) and (os.path.isabs(qi) or qi.startswith(\"~\"))):", "    if False:", T + " -k relative_question_index"),
    ("cut-bound", XR, "MAX_IDS = 8 ", "MAX_IDS = 100 ", T + " -k cut_after_its_bound"),
]
ok = True
for name, f, old, new, sel in S:
    p = pathlib.Path(f)
    orig = p.read_bytes()
    text = orig.decode("utf-8")
    crlf = "\r\n" in text
    norm = text.replace("\r\n", "\n")
    assert norm.count(old) == 1, (name, f, old[:60])
    try:
        bad = norm.replace(old, new)
        p.write_bytes((bad.replace("\n", "\r\n") if crlf else bad).encode("utf-8"))
        path, *k = sel.split(" -k ")
        args = [PY_EXE, "-m", "pytest", "-q", "-p", "no:cacheprovider", path] + (["-k", k[0]] if k else [])
        with tempfile.TemporaryDirectory() as cache:
            r = subprocess.run(args, capture_output=True, text=True, timeout=300, env={**os.environ, "PYTHONPYCACHEPREFIX": cache})
        last = [l for l in r.stdout.splitlines() if "passed" in l or "failed" in l or "error" in l][-1:]
        red = r.returncode != 0
        ok &= red
        print(f"{name:18} {'RED ' if red else 'GREEN!'} {old.strip().splitlines()[0][:50]!r:55} -> {last}")
    finally:
        p.write_bytes(orig)
print("ALL RED" if ok else "SOME SABOTAGE STAYED GREEN")
sys.exit(0 if ok else 1)
