"""Near-duplicate board items (US-37, CE-326): the scoring in `dupes.py`, the refusal in
`task new` and the ranking of `task find`."""

import pytest

from context_engine import dupes, ops
from context_engine.config import from_dict
from context_engine.errors import Refusal
from context_engine.working import Engine

from conftest import ASK_BODY, _toml
from test_working import ACTOR, CONFIG, LEDGER, NOTE, TODAY

A = ("Export fails on large boards", "The CSV export stops at one thousand rows and the file is cut without an error. Read the board in pages and write each page.")
B = ("CSV export is cut on a large board", "Exporting a board with more than one thousand rows writes a cut file and reports no error. Page through the rows.")
C = ("Import refuses duplicate rows", "The CSV import writes the same row twice when a file is loaded again. Refuse a row whose key is on the board.")
F = ("Colour the login button", "The button is grey on the dark theme, so nobody finds it.")


def make(tmp_path, **working):
    config = {**CONFIG, "working": {**CONFIG["working"], **working}}
    (tmp_path / "context.toml").write_text(_toml(config), encoding="utf-8")
    (tmp_path / "ledger.md").write_text(LEDGER, encoding="utf-8")
    (tmp_path / "HANDOFF.md").write_text(NOTE.format(key="2026-10-07b"), encoding="utf-8")
    eng = Engine(tmp_path, today=lambda: TODAY)
    return eng, eng.session_start(actor=ACTOR)


def run(eng, key, op, **kw):
    code, line = ops.OPS[op].call(eng, ops.Caller(key, ACTOR), **kw)
    assert code == 0, line
    return line


def new(eng, key, item, **kw):
    return run(eng, key, "task_new", title=item[0], body=item[1], **kw).split(":")[0]


def written(eng):
    return (eng.root / "ops.jsonl").read_bytes(), sorted(str(p) for p in eng.root.rglob("*.md"))


def refused(eng, key, item, **kw):
    before = written(eng)
    with pytest.raises(Refusal) as r:
        new(eng, key, item, **kw)
    assert written(eng) == before
    return f"{r.value.message} | {r.value.remedy}"


def log_of(eng, rid):
    return eng.store.get(rid).doc.body.split("## Log", 1)[1]


@pytest.mark.criterion("AC-295")
def test_a_near_duplicate_is_refused_and_nothing_is_written(tmp_path):
    eng, key = make(tmp_path)
    a = new(eng, key, A)
    new(eng, key, F)
    said = refused(eng, key, B)
    assert f"{a} (0.66, open: {A[0]})" in said and f"--not-dup {a}" in said


@pytest.mark.criterion("AC-295")
def test_a_related_task_is_filed(tmp_path):
    eng, key = make(tmp_path)
    new(eng, key, A)
    new(eng, key, F)
    assert new(eng, key, C)


@pytest.mark.criterion("AC-295")
def test_the_flag_must_name_every_match_and_is_logged(tmp_path):
    eng, key = make(tmp_path)
    first = new(eng, key, A)
    second = new(eng, key, A, not_dup=[first])
    said = refused(eng, key, B, not_dup=[first])
    assert second in said and f"--not-dup {first},{second}" in said
    third = new(eng, key, B, not_dup=[first, second])
    assert f"compared with {first}, {second} (--not-dup): not a duplicate" in log_of(eng, third)
    bare = run(eng, key, "task_new", title=A[0], not_dup=[first, second, third]).split(":")[0]
    assert "compared with" in log_of(eng, bare)


@pytest.mark.criterion("AC-295")
def test_an_unknown_id_in_the_flag_is_refused(tmp_path):
    eng, key = make(tmp_path)
    assert "CE-99" in refused(eng, key, A, not_dup=["CE-99"])


@pytest.mark.criterion("AC-295")
def test_the_other_checks_of_task_new_still_refuse_first(tmp_path):
    eng, key = make(tmp_path)
    new(eng, key, A)
    assert "CE-98" in refused(eng, key, (B[0], B[1] + " See CE-98."))


@pytest.mark.criterion("AC-295")
def test_a_bad_or_used_kept_id_is_reported_before_the_duplicate(tmp_path):
    eng, key = make(tmp_path)
    a = new(eng, key, A)
    [theirs] = eng.store.reserve("task", 1, session=eng.session_start(actor=ACTOR), actor=ACTOR)
    for bad, said in (("ASK-9", "is not an id of the task series"), ("CE-09", "no leading zeros"), (a, "already in use"), (theirs, "is reserved by session")):
        got = refused(eng, key, B, id=bad)
        assert said in got and "reads like" not in got, got
    assert "reads like" in refused(eng, key, B, id="CE-40")


@pytest.mark.criterion("AC-295")
def test_a_closed_item_counts(tmp_path):
    eng, key = make(tmp_path)
    a = new(eng, key, A)
    run(eng, key, "task_close", id=a, msg="done")
    assert f"{a} (0.65, closed:" in refused(eng, key, B)


@pytest.mark.criterion("AC-295")
def test_the_other_kind_does_not_count(tmp_path):
    eng, key = make(tmp_path)
    eng.new("question", B[0], body=f"{B[1]}\n\n{ASK_BODY}", session=key, actor=ACTOR)
    assert new(eng, key, B)


@pytest.mark.criterion("AC-295")
def test_short_titles_alike_are_filed_and_one_title_twice_is_refused(tmp_path):
    eng, key = make(tmp_path)
    run(eng, key, "task_new", title="Fix the login page")
    assert run(eng, key, "task_new", title="Fix the signup page")
    with pytest.raises(Refusal, match=r"\(1\.00, open"):
        run(eng, key, "task_new", title="Fix the login page")


@pytest.mark.criterion("AC-295")
def test_a_title_with_nothing_to_score_is_filed(tmp_path):
    eng, key = make(tmp_path)
    for title in ("---", "CE-1", "---"):
        assert run(eng, key, "task_new", title=title)


@pytest.mark.criterion("AC-295")
@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_the_log_is_not_read(tmp_path, newline):
    eng, key = make(tmp_path)
    body = f"{F[1]}\n\n## Log\n\n- {B[0]}. {B[1]}\n".replace("\n", newline)
    new(eng, key, (F[0], body))
    assert new(eng, key, B)


@pytest.mark.criterion("AC-295")
def test_an_empty_template_section_is_not_read_with_either_newline():
    for newline in ("\n", "\r\n"):
        assert not dupes.terms("", body="## Traps\n\n- none yet\n".replace("\n", newline))


@pytest.mark.criterion("AC-295")
def test_the_reply_names_near_matches(tmp_path):
    eng, key = make(tmp_path, dup_threshold=0.9)
    a = new(eng, key, A)
    line = run(eng, key, "task_new", title=B[0], body=B[1])
    assert f"; reads like {a} 0." in line and "close this" in line


@pytest.mark.criterion("AC-296")
def test_task_find_reads_every_board_kind(tmp_path):
    eng, key = make(tmp_path)
    a = new(eng, key, A)
    q = eng.new("question", B[0], body=f"{B[1]}\n\n{ASK_BODY}", session=key, actor=ACTOR).id
    rows = run(eng, key, "task_find", text=B[0]).splitlines()
    assert sorted(r.split()[1] for r in rows) == sorted([a, q])


@pytest.mark.criterion("AC-295")
def test_zero_turns_the_check_off(tmp_path):
    eng, key = make(tmp_path, dup_threshold=0)
    first = new(eng, key, A)
    assert "reads like" not in run(eng, key, "task_new", title=A[0], body=A[1])
    third = new(eng, key, A, not_dup=[first])
    assert f"compared with {first}" in log_of(eng, third)


@pytest.mark.criterion("AC-296")
def test_task_find_ranks_the_board(tmp_path):
    eng, key = make(tmp_path)
    a = new(eng, key, A)
    f = new(eng, key, F)
    run(eng, key, "task_close", id=f, msg="done")
    rows = run(eng, key, "task_find", text="export cut at a thousand rows on the login").splitlines()
    assert [r.split()[1] for r in rows] == [a, f]
    assert "(closed " in rows[1] and "(closed " not in rows[0]
    assert len(run(eng, key, "task_find", text="board button", head=1).splitlines()) == 1
    assert len(run(eng, key, "task_find", text="board button", head=0).splitlines()) == 2
    assert run(eng, key, "task_find", text="zzz") == "no matching items"
    with pytest.raises(Refusal, match="no text"):
        run(eng, key, "task_find", text="  ")


BROKEN = {
    "bad YAML": lambda b: b.replace(b"---\n", b'---\nfoo: [a, "b\n', 1),
    "conflict marker": lambda b: b.replace(b"---\n", b"---\n<<<<<<< HEAD\n", 1),
    "a byte that is not UTF-8 in a closed item's body": lambda b: b.replace(b"CSV", b"\xff", 1),
}


@pytest.mark.criterion("AC-296")
@pytest.mark.criterion("AC-295")
@pytest.mark.parametrize("how", BROKEN)
def test_an_item_that_does_not_parse_is_passed_over_and_named(tmp_path, how):
    eng, key = make(tmp_path)
    a = new(eng, key, A)
    f = new(eng, key, F)
    run(eng, key, "task_close", id=a, msg="done")
    path = eng.store.find(a)
    path.write_bytes(BROKEN[how](path.read_bytes()))
    named = f"not compared (does not parse): {path.relative_to(eng.root).as_posix()}"
    assert named in run(eng, key, "task_new", title=C[0], body=C[1])
    assert f"{f} (" in refused(eng, key, F)  # the readable items are still compared
    found = run(eng, key, "task_find", text="login button").splitlines()
    assert found[0].split()[1] == f and named in found[-1]
    assert run(eng, key, "task_find", text="zzz").splitlines()[0] == "no matching items"


@pytest.mark.criterion("AC-295")
def test_an_unreadable_item_is_named_beside_a_near_match(tmp_path):
    eng, key = make(tmp_path, dup_threshold=0.9)
    a, f = new(eng, key, A), new(eng, key, F)
    path = eng.store.find(f)
    path.write_bytes(BROKEN["bad YAML"](path.read_bytes()))
    line = run(eng, key, "task_new", title=B[0], body=B[1])
    assert f"; reads like {a} 0." in line and f"; not compared (does not parse): {path.relative_to(eng.root).as_posix()}" in line


@pytest.mark.criterion("AC-295")
def test_the_threshold_is_a_number_from_0_to_1():
    for ok in (0, 0.4, 1):
        assert from_dict({**CONFIG, "working": {**CONFIG["working"], "dup_threshold": ok}}).working.dup_threshold == ok
    for bad in (-0.1, 1.5, True, "x"):
        with pytest.raises(Refusal, match="dup_threshold"):
            from_dict({**CONFIG, "working": {**CONFIG["working"], "dup_threshold": bad}})


@pytest.mark.criterion("AC-296")
def test_task_find_scores_the_brief(tmp_path):
    eng, key = make(tmp_path)
    new(eng, key, A)
    f = new(eng, key, F, brief="Quarterly invoice totals")
    rows = run(eng, key, "task_find", text="invoice").splitlines()
    assert len(rows) == 1 and rows[0].split()[1] == f


@pytest.mark.criterion("AC-296")
def test_task_find_leaves_record_ids_out_of_the_score(tmp_path):
    eng, key = make(tmp_path)
    a = new(eng, key, A)
    new(eng, key, (C[0], f"{C[1]} After {a}."))
    assert run(eng, key, "task_find", text=a) == "no matching items"
