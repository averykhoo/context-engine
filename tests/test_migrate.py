"""CE-269 step 2 (DEC-372): OKF v0.3's `superseded_by` is one path, the replacement's file name.
The config type `path`, the write, the dual read, G-D3 on the path, the two new refusals and
`record migrate superseded_by` (AC-227, AC-228)."""

import json

import pytest

from context_engine import cli
from context_engine import decisions as D
from context_engine import guards as G
from context_engine import ops as engine_ops
from context_engine.errors import Refusal
from context_engine.store import coerce

from test_decisions import W, dec, eng, ops  # noqa: F401 (eng is a fixture)

LOG = "### D-1 -- first *(owner, 2026-10-01)*\n\nOne.\n\n### D-2 -- second *(owner, 2026-10-02)* -- **supersedes D-1**\n\nTwo.\n\n### D-3 -- third *(owner, 2026-10-03)* -- **supersedes D-1**\n\nThree.\n"


def g_d3(e):
    return [f"{f.path}: {f.message}" for f in G.supersede_links(e)]


def set_line(e, rid, old, new):
    p = e.store.get(rid).path
    text = p.read_bytes().decode()
    assert old in text, (old, text)
    p.write_bytes(text.replace(old, new, 1).encode())


def pair(e):
    a, b = dec(e, "Old way"), dec(e, "New way")
    e.supersede(a, b, **W)
    return a, b


def tree(e):
    return {p.relative_to(e.root).as_posix(): p.read_bytes() for p in e.root.rglob("*") if p.is_file() and ".context" not in p.parts}


def listify(e, rid, ref):
    """Rewrite `rid`'s `superseded_by` into the old list shape, by hand."""
    name = e.store.get(ref).path.name
    set_line(e, rid, f"superseded_by: {name}", f"superseded_by: [{ref}]")


@pytest.mark.criterion("AC-227")
def test_supersede_writes_the_replacements_file_name_and_stays_clean(eng):
    a, b = pair(eng)
    assert eng.store.get(a).doc.get("superseded_by") == eng.store.get(b).path.name == "D-2-new-way.md"
    assert eng.store.get(b).doc.get("supersedes") == [a]
    assert g_d3(eng) == [] and [f for f in G.okf_keys(eng)] == [] and G.okf_notices(eng) == []
    assert eng.store.lint() == []
    assert any(a in line for line in eng.find(links_to=b)) and f"superseded_by: {b}" in eng.decision_show(a)  # a link reads as the id it names, not the file name


@pytest.mark.criterion("AC-227")
def test_the_path_type_is_a_string_with_no_space(eng):
    kind = eng.store.config.kind("decision")
    assert coerce(kind, "superseded_by", " D-2-x.md ") == "D-2-x.md"
    a, b = pair(eng)
    set_line(eng, a, "superseded_by: D-2-new-way.md", "superseded_by: 'D-2 new way.md'")
    assert any("superseded_by" in f.message and "not a path" in f.message for f in eng.store.lint())


@pytest.mark.criterion("AC-227")
def test_one_helper_reads_both_shapes():
    assert D.superseded_ids("D-2-new-way.md") == ["D-2"]
    assert D.superseded_ids(["D-2", "D-3"]) == ["D-2", "D-3"]
    assert D.superseded_ids("D-2") == ["D-2"]
    assert D.superseded_ids(None) == [] and D.superseded_ids("") == []
    assert D.superseded_ids("nonsense") == ["nonsense"]  # comes back as given: G-D3 says it names no record


@pytest.mark.criterion("AC-227")
def test_the_old_list_shape_is_still_read_everywhere_and_orient_notices_it(eng):
    a, b = pair(eng)
    listify(eng, a, b)
    assert eng.store.get(a).doc.get("superseded_by") == [b]
    assert g_d3(eng) == [] and eng.store.lint() == []  # G-D3's mirror, the schema (type `path`) and G-D14 all take it
    assert f"{a}" in "\n".join(G.okf_notices(eng)) and "record migrate superseded_by" in "\n".join(G.okf_notices(eng))
    assert any(b in line for line in D.index_lines(eng.store.heads("decision"))) if hasattr(D, "index_lines") else True
    with pytest.raises(Refusal, match="already superseded by D-2"):
        eng.supersede(a, b, **W)


@pytest.mark.criterion("AC-227")
@pytest.mark.parametrize("value,why", [
    ("../x/D-2-new-way.md", "not a bare file name"),
    ("/D-2-new-way.md", "not a bare file name"),
    ("https://x.test/D-2-new-way.md", "not a bare file name"),
    ("D-9-gone.md", "names no file beside"),
    ("D-3-other.md", "whose own id is D-4"),
], ids=["dotdot", "leading-slash", "scheme", "missing-file", "id-disagrees"])
def test_g_d3_refuses_a_superseded_by_path_that_is_not_the_replacements_file(eng, value, why):
    a, b = pair(eng)
    other = dec(eng, "Other")  # D-3
    eng.store.get(other).path.rename(eng.root / "decisions" / "D-3-other.md")
    liar = dec(eng, "Liar")  # D-4: a file named D-3-... but whose own id is D-4 is made below
    (eng.root / "decisions" / "D-3-other.md").write_bytes(eng.store.get(liar).path.read_bytes())  # id: D-4 under a D-3 name
    set_line(eng, a, "superseded_by: D-2-new-way.md", f"superseded_by: {value}")
    got = [m for m in g_d3(eng) if a in m or "D-1" in m]
    assert any(why in m for m in got), got


@pytest.mark.criterion("AC-39")
def test_supersede_refuses_a_decision_already_superseded_by_another(eng):
    a, b = pair(eng)
    c = dec(eng, "Third")
    before = tree(eng)
    with pytest.raises(Refusal, match=r"already superseded by D-2.*names one replacement") as r:
        eng.supersede(a, c, **W)
    assert "decision supersede D-2 D-3" in r.value.remedy
    assert tree(eng) == before


@pytest.mark.criterion("AC-39")
def test_import_refuses_two_replacements_for_one_entry(eng, tmp_path):
    (eng.root / "log.md").write_text(LOG, encoding="utf-8")
    with pytest.raises(Refusal, match=r"D-1 is superseded by D-2 and D-3.*names one replacement") as r:
        eng.import_log("log.md", **W)
    assert "narrowed by" in r.value.remedy
    assert not list((eng.root / "decisions").glob("*.md"))


@pytest.mark.criterion("AC-39")
def test_import_writes_the_replacements_file_name(eng):
    (eng.root / "log.md").write_text(LOG.replace("D-3 -- third *(owner, 2026-10-03)* -- **supersedes D-1**", "D-3 -- third *(owner, 2026-10-03)*"), encoding="utf-8")
    eng.import_log("log.md", **W)
    assert eng.store.get("D-1").doc.get("superseded_by") == "D-2-second.md" == eng.store.get("D-2").path.name
    assert g_d3(eng) == []


def old_shape_repo(eng):
    """Two superseded decisions in the old list shape, as DEC-88 and DEC-91 are, and the types still `list`."""
    a, b = pair(eng)
    c, d = dec(eng, "Third"), dec(eng, "Fourth")
    eng.supersede(c, d, **W)
    listify(eng, a, b)
    listify(eng, c, d)
    return a, b, c, d


@pytest.mark.criterion("AC-228")
def test_migrate_dry_run_changes_no_byte_and_apply_rewrites_only_that_key(eng):
    a, b, c, d = old_shape_repo(eng)
    before = tree(eng)
    out = eng.migrate("superseded_by", session=W["session"], actor=W["actor"])
    assert out.startswith("dry run, nothing written:") and f"{a}: superseded_by [{b}] -> D-2-new-way.md" in out and f"{c}: superseded_by [{d}] -> D-4-fourth.md" in out
    assert tree(eng) == before
    lock = eng.root / ".context" / "engine.lock"
    lock.unlink(missing_ok=True)
    out2 = engine_ops.OPS["record_migrate"].call(eng, engine_ops.Caller(W["session"], W["actor"]), key="superseded_by", apply=False)[1]
    assert out2 == out and tree(eng) == before and not lock.exists()  # the op's own default is a dry run, and takes no lock file
    n = len(ops(eng))
    bodies = {i: eng.store.get(i).doc.body for i in (a, c)}
    shas = {i: eng.store.get(i).doc.get("body_sha") for i in (a, c)}
    out = engine_ops.OPS["record_migrate"].call(eng, engine_ops.Caller(W["session"], W["actor"]), key="superseded_by", apply=True)[1]
    assert out.startswith("migrated 2 record(s)")
    after = tree(eng)
    changed = sorted(k for k in after if before.get(k) != after[k] and k != "ops.jsonl")
    assert changed == sorted(f"decisions/{eng.store.get(i).path.name}" for i in (a, c))
    for i, ref in ((a, b), (c, d)):
        assert before[f"decisions/{eng.store.get(i).path.name}"].decode().replace(f"superseded_by: [{ref}]", f"superseded_by: {eng.store.get(ref).path.name}") == after[f"decisions/{eng.store.get(i).path.name}"].decode()
        assert eng.store.get(i).doc.body == bodies[i] and eng.store.get(i).doc.get("body_sha") == shas[i]
    new = ops(eng)[n:]
    assert [(x["op"], x["id"], x["fields"]) for x in new] == [("migrate", a, ["superseded_by"]), ("migrate", c, ["superseded_by"])]
    assert eng.store.lint() == [] and G.okf_notices(eng) == []
    assert eng.migrate("superseded_by", apply=True, session=W["session"], actor=W["actor"]).startswith("nothing to migrate")  # a second run


@pytest.mark.criterion("AC-228")
def test_migrate_refuses_whole_before_any_byte(eng):
    a, b, c, d = old_shape_repo(eng)
    kw = {"session": W["session"], "actor": W["actor"]}
    before = tree(eng)
    with pytest.raises(Refusal, match="only `superseded_by` has a migration"):
        eng.migrate("relaxes", apply=True, **kw)
    set_line(eng, c, f"superseded_by: [{d}]", f"superseded_by: [{d}, {b}]")
    with pytest.raises(Refusal, match="names 2 records"):
        eng.migrate("superseded_by", apply=True, **kw)  # a two-id list: a path names one
    set_line(eng, c, f"superseded_by: [{d}, {b}]", "superseded_by: [D-99]")
    with pytest.raises(Refusal, match="D-99, which is no decision record"):
        eng.migrate("superseded_by", apply=True, **kw)
    after = tree(eng)
    assert {k: v for k, v in after.items() if k != f"decisions/{eng.store.get(c).path.name}"} == {k: v for k, v in before.items() if k != f"decisions/{eng.store.get(c).path.name}"}


@pytest.mark.criterion("AC-228")
def test_migrate_apply_refuses_while_the_config_still_types_the_key_list(eng):
    from test_decisions import CONFIG
    from conftest import _toml
    a, b, c, d = old_shape_repo(eng)
    cfg = json.loads(json.dumps(CONFIG))
    cfg["kinds"]["decision"]["types"]["superseded_by"] = "list"
    (eng.root / "context.toml").write_text(_toml(cfg), encoding="utf-8")
    from context_engine.working import Engine
    e2 = Engine(eng.root)
    dry = e2.migrate("superseded_by", session=W["session"], actor=W["actor"])
    assert "set `superseded_by = \"path\"` in [kinds.decision] types" in dry
    before = tree(e2)
    with pytest.raises(Refusal, match="still types `superseded_by` as `list`"):
        e2.migrate("superseded_by", apply=True, session=W["session"], actor=W["actor"])
    assert tree(e2) == before


@pytest.mark.criterion("AC-228")
def test_the_cli_and_the_mcp_know_record_migrate():
    assert cli.CLI_OPS[("record", "migrate")] == "record_migrate" and "record_migrate" in engine_ops.OPS and engine_ops.OPS["record_migrate"].mcp
    args = cli.build().parse_args(["record", "migrate", "superseded_by", "--apply"])
    assert args.key == "superseded_by" and args.apply is True
