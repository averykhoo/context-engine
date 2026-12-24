"""Move the owner's words out of the stories (CE-349, DEC-462, DEC-463, DEC-466): for each story that still holds them
(an append-only story with `body_sha`), make a words record that carries the whole body under the SAME hash, and
rewrite the story as an agent's statement citing it. Migration-only, reusable by another repo that kept its stories as
the owner's words.

Usage: <interpreter> tools/migrate_story_words.py --root <repo> --statements <file.toml> [--apply]

The repo's `context.toml` must already be switched (`[guards] words` set, the stories kind `replaced`, `words = "list"`
in its types). Without --apply nothing is written, not even a lock file. Reads CE_SESSION and CE_ACTOR from the
environment (the actor is written into each statement as `agent (<actor>)`); refuses when either is missing.

The statements file has one table per story, `[US-9]`, with `statement = \"\"\"...\"\"\"` and optionally `title = "..."`;
a story with no entry keeps its title as its statement. Refuses, before any write and naming the record, when: the config
is not switched; a story with a hash was not spoken by `owner` or `human:<id>` (an agent's reconstruction waits for the
repo that has them); a body holds an amendment an operation wrote (`corrected:`, `waived:`, `owner's words (by`,
`see <id> (a call recorded`), whose op line is matched by record id; a body does not match its stored hash (words as
typed); the statements file names a record that is no story, or holds an empty statement; with --apply, the stories or
words directory has uncommitted changes. Everything is written as one: afterwards every hash is re-read from disk and G-I2
is run over the stories (exit 1 on any difference), and on any failure, a write's, the op log's or that check's, the
records and the op log are put back as they were. A run cut off before it could do that is found by the next one: a
migrated record with no op line is refused."""
import argparse
import contextlib
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from context_engine import guards as G  # noqa: E402
from context_engine import okf  # noqa: E402
from context_engine.actors import committed_actor  # noqa: E402
from context_engine.errors import Refusal  # noqa: E402
from context_engine.store import Record  # noqa: E402
from context_engine.working import Engine  # noqa: E402

OP_ENTRY_RE = re.compile(r"^- \*\*\S+ \([^\n]*?\):\*\* (?:corrected:|waived:|owner's words \(by|see \S+ \(a call recorded)", re.MULTILINE)
KEEP = ("actor", "date", "via")  # the story's own provenance, which the words record takes over


def number(rid: str) -> int:
    return int(rid.rsplit("-", 1)[1])


def stop(msg: str) -> "SystemExit":
    print(f"refused: {msg}", file=sys.stderr)
    return SystemExit(2)


def dirty(root: Path, dirs: list[str]) -> list[str]:
    """Uncommitted changes under ``dirs``; [] outside a git work tree."""
    r = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", *dirs], capture_output=True, text=True)
    return r.stdout.splitlines() if r.returncode == 0 else []


def unlogged(engine: Engine) -> list[str]:
    """The ids an earlier, cut-off run wrote without their op line: a words record with `migrated_from` needs its `new`
    line, and the story it came from its `migrate` line."""
    st = engine.store
    logged = set()
    log = st.root / st.config.oplog
    for line in log.read_bytes().decode("utf-8", errors="replace").splitlines() if log.is_file() else []:
        with contextlib.suppress(ValueError):
            op = json.loads(line)
            if isinstance(op, dict):
                logged.add((op.get("op"), op.get("id")))
    out = []
    wkind = st.config.kind(st.config.guards.words)
    for path in st._files(wkind):
        rid, story = st._id_of(wkind, path), st.read(path).get("migrated_from")
        if rid and story:
            out += [i for op, i in (("new", rid), ("migrate", str(story))) if (op, i) not in logged]
    return sorted(out, key=lambda i: (number(i), i))


@contextlib.contextmanager
def undone_on_failure(store, paths: list[Path]):
    """Put every path and the op log back as they were when the block raises. The caller holds the store's lock, so
    nobody else has appended to the log meanwhile."""
    log = store.root / store.config.oplog
    before = {p: (p.read_bytes() if p.exists() else None) for p in [*paths, log]}
    made = [d for d in dict.fromkeys(p.parent for p in paths) if not d.exists()]
    try:
        for d in made:
            d.mkdir(parents=True)
        yield
    except BaseException:
        stuck = []
        for p, data in before.items():
            try:
                if (p.read_bytes() if p.exists() else None) != data:
                    store._replace(p, data)
            except OSError:
                stuck.append(p)
        for d in made:
            with contextlib.suppress(OSError):
                d.rmdir()
        for p in stuck:
            print(f"NOT PUT BACK: {p}: restore it from git", file=sys.stderr)
        raise


def plan(engine: Engine, statements: dict) -> list[dict]:
    """Every story to migrate, as a dict, or a refusal naming the record. Writes nothing."""
    st = engine.store
    cfg = st.config
    if not G.statements(engine):
        raise stop("the config is not switched: set [guards] words, make the stories kind `replaced` and type `words = \"list\"` in it, then run again")
    skind, wkind = cfg.kind(cfg.guards.stories), cfg.kind(cfg.guards.words)
    if lost := unlogged(engine):
        raise stop(f"an earlier run was cut off: {', '.join(lost)} written with no op line. Restore {skind.dir} from git, delete the {wkind.prefix}-n files git does not track in {wkind.dir}, "
                   f"drop from {cfg.oplog} the uncommitted `new` and `migrate` lines of that run, then run again")
    stories, todo = {}, []
    for path in st._files(skind):
        rid = st._id_of(skind, path)
        if rid is None:
            continue
        doc = st.read(path)
        stories[rid] = (path, doc)
        if doc.get("body_sha"):
            todo.append(rid)
    todo.sort(key=number)
    unknown = [n for n in statements if n not in stories]
    if unknown:
        raise stop(f"the statements file names {unknown[0]}, which is no story")
    empty = [n for n, v in statements.items() if n in todo and not str(v.get("statement", "x")).strip()]
    if empty:
        raise stop(f"{empty[0]} has an empty statement in the statements file")
    for rid in todo:
        path, doc = stories[rid]
        actor = str(doc.get("actor") or "")
        if not G.CONFIRM_BY_RE.fullmatch(actor):
            raise stop(f"{rid} has actor `{actor}`: an agent's reconstruction is not migrated here (only `owner` or `human:<id>`)")
        body = doc.body
        if OP_ENTRY_RE.search(body):
            raise stop(f"{rid} holds an amendment an operation wrote (`corrected:`, `waived:`, `owner's words (by`, `see <id> (a call recorded`), whose op line is matched by record id: move it by hand")
        stored = str(doc.get("body_sha"))
        try:
            if okf.typed_sha(body) != stored:
                raise stop(f"{rid}'s body no longer matches its `body_sha`: restore it from git first")
        except ValueError as err:
            raise stop(f"{rid}: {err}") from None
    used = set(st.ids_in_use(wkind))
    created = st.created_ids()
    fresh = not used  # an empty words series: SAID-n equals US-n
    out = []
    for rid in todo:
        n = number(rid) if fresh else max(used, default=0) + 1
        while n in used or f"{wkind.prefix}-{n}" in created:
            n += 1
        used.add(n)
        entry = statements.get(rid, {})
        path, doc = stories[rid]
        out.append({"story": rid, "words": f"{wkind.prefix}-{n}", "path": path, "doc": doc, "title": str(entry.get("title") or doc.get("title") or ""), "statement": str(entry.get("statement") or "").strip(),
                    "sha": str(doc.get("body_sha"))})
    return out


def build(engine: Engine, items: list[dict], actor: str) -> list[Record]:
    """The records to write: each words record (the old body, hash unchanged) and each rewritten story."""
    st = engine.store
    cfg = st.config
    skind, wkind = cfg.kind(cfg.guards.stories), cfg.kind(cfg.guards.words)
    recs: list[Record] = []
    for it in items:
        old = it["doc"]
        old_body = old.body
        fields = {"title": str(old.get("title") or it["story"]), **{k: old.get(k) for k in KEEP if old.get(k) is not None}, "migrated_from": it["story"]}
        wdoc = okf.new_document({"type": wkind.type, "id": it["words"], **fields}, old_body, newline=old.newline)
        wdoc.set_body(old_body)
        wdoc.set("body_sha", okf.body_sha(wdoc.body))
        new_sha = wdoc.get("body_sha")
        old_sha = it["sha"]
        if new_sha != old_sha:
            raise stop(f"{it['story']}: the words record's hash {new_sha} is not the story's {old_sha}")
        if wdoc.body != old_body:
            raise stop(f"{it['story']}: the words record's body is not the story's")
        wpath = st.root / wkind.dir / st.file_name(it["words"], fields)
        st._validate(wkind, wdoc, wpath)
        recs.append(Record(it["words"], wkind, wpath, wdoc))
        sdoc = it["doc"]
        before = dict(sdoc.data)
        sdoc.delete("body_sha")
        sdoc.delete("via")
        if it["title"] != str(sdoc.get("title") or ""):
            sdoc.set("title", it["title"])
        sdoc.set("actor", f"agent ({actor})")
        sdoc.set("words", [it["words"]])
        text = it["statement"] or it["title"]
        sdoc.set_body("\n" + text.strip("\n") + "\n")
        st._validate(skind, sdoc, it["path"])
        it["fields"] = [k for k in dict.fromkeys([*before, *sdoc.data]) if before.get(k) != sdoc.data.get(k)] + ["body"]  # what its op line says was written
        recs.append(Record(it["story"], skind, it["path"], sdoc))
    return recs


class CheckFailed(Exception):
    """The re-read after the write found differences; ``args[0]`` lists them."""


def differences(root: Path, items: list[dict]) -> list[str]:
    """What is wrong on disk after the write: a words record whose hash is not its story's, or anything G-I2 says."""
    fresh = Engine(root)
    bad = []
    for it in items:
        wrec = fresh.store.get(it["words"])
        if wrec.doc.get("body_sha") != it["sha"] or okf.typed_sha(wrec.doc.body) != it["sha"]:
            bad.append(f"{it['words']}: the hash on disk is not {it['sha']}")
    return bad + [f"{f.path}: {f.message}" for f in G.story_fields(fresh)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--statements", type=Path, required=True)
    ap.add_argument("--apply", action="store_true", help="write the changes (one write); without it, say what would change")
    args = ap.parse_args(argv)
    session, who = os.environ.get("CE_SESSION", ""), os.environ.get("CE_ACTOR", "")
    if not session or not who:
        raise stop("CE_SESSION and CE_ACTOR must both be set in the environment")
    root = args.root.resolve()
    try:
        statements = tomllib.loads(args.statements.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as err:
        raise stop(f"the statements file cannot be read: {err}") from None
    try:
        engine = Engine(root)
        with engine.store._lock() if args.apply else contextlib.nullcontext():  # nobody writes between the read and the write
            return migrate(engine, root, statements, session, who, args.apply)
    except Refusal as r:
        raise stop(f"{r.message} ({r.remedy})") from None


def migrate(engine: Engine, root: Path, statements: dict, session: str, who: str, apply: bool) -> int:
    """Read the stories, choose the numbers and, with ``apply``, write; the caller then holds the store's lock."""
    items = plan(engine, statements)
    if not items:
        print("nothing to do: no story holds the owner's words with a hash")
        return 0
    for it in items:
        how = "written" if it["statement"] else "title"
        print(f"{it['story']} -> {it['words']}  {it['sha'][:19]} ok  statement: {how}")
    if not apply:
        print(f"{len(items)} stories would be migrated (dry run: nothing written)")
        return 0
    cfg = engine.store.config
    held = dirty(root, [cfg.kind(cfg.guards.stories).dir, cfg.kind(cfg.guards.words).dir])
    if held:
        raise stop(f"uncommitted changes under the stories or words directory ({held[0].strip()}): commit or discard them first")
    store = engine.store
    actor = committed_actor(who)
    recs = build(engine, items, actor)
    wrote = {it["story"]: it["fields"] for it in items}
    try:
        with undone_on_failure(store, [r.path for r in recs]):
            store._write_all(recs, lambda r: store._log("new" if r.kind.name == cfg.guards.words else "migrate", r.id, r.path, session, actor,
                                                        list(r.doc.data.keys()) if r.kind.name == cfg.guards.words else wrote[r.id], False))
            if bad := differences(root, items):
                raise CheckFailed(bad)
    except CheckFailed as err:
        for line in err.args[0]:
            print(f"FAILED: {line}", file=sys.stderr)
        print("nothing was migrated: the records and the op log are as they were", file=sys.stderr)
        return 1
    print(f"{len(items)} stories migrated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
