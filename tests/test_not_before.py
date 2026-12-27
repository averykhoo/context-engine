"""A held task's `not_before` (US-22, DEC-513): set and removed with `task set`, no move out of HOLD
and no close before it, orient lists it once it has come, `list` and `show` print it, and G-W5 reads
the stored field. Every test injects the clock."""

import copy
import contextlib
import datetime as dt

import pytest

from test_working import CONFIG, _engine, _git, _repo, guards, kw, started, task
from test_hold import held

from context_engine import working as W
from context_engine.errors import Refusal

from conftest import ASK_BODY

NOW = dt.datetime(2027, 1, 5, 1, 0, tzinfo=dt.timezone.utc)
AT = "2027-01-05T10:00:00+08:00"  # 02:00 UTC: an hour after NOW
DUE = dt.datetime(2027, 1, 5, 2, 0, tzinfo=dt.timezone.utc)
PAST = "2027-01-04T09:00:00Z"
SECOND = dt.timedelta(seconds=1)


def clocked(e, at=NOW):
    clock = [at]
    e.now = lambda: clock[0]
    return clock


def board(tmp_path):
    """A board with the HOLD tier, its clock, a session, and one task at HOLD."""
    e = held(tmp_path)
    clock = clocked(e)
    key = started(e)
    return e, clock, key, task(e, key, "Scheduled", pri="HOLD").id


def switched_off(tmp_path):
    """The same board on a config whose `[guards] off` names G-W5."""
    cfg = copy.deepcopy(CONFIG)
    cfg["kinds"]["task"]["enums"] = {"state": ["open", "closed"], "pri": ["NOW", "NEXT", "LATER", "SOMEDAY", "HOLD"]}
    cfg["guards"] = {"off": ["G-D9", "G-W5"]}
    e = _engine(tmp_path, cfg)
    clock = clocked(e)
    key = started(e)
    return e, clock, key, task(e, key, "Scheduled", pri="HOLD").id


def path(e, rid):
    return e.store.get(rid).path


def hand_edit(e, rid, value):
    """Write `not_before: <value>` into the file as a person would, quoted or not as given."""
    p = path(e, rid)
    lines = [ln for ln in p.read_text(encoding="utf-8").split("\n") if not ln.startswith("not_before:")]
    lines.insert(1, f"not_before: {value}")
    p.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def snapshot(e, rid):
    return path(e, rid).read_bytes(), (e.root / "ops.jsonl").read_bytes()


def pri(e, rid):
    return e.store.get(rid).doc.get("pri")


# -- AC-324: set and removed with `task set` ---------------------------------------------


@pytest.mark.criterion("AC-324")
def test_a_held_task_takes_a_time_and_loses_it_again(tmp_path):
    e, _, key, rid = board(tmp_path)
    assert e.set(rid, {"not_before": AT}, **kw(key)) == f"{rid}: set not_before"
    assert str(e.store.get(rid).doc.get("not_before")) == AT
    e.set(rid, {}, unset=("not_before",), **kw(key))
    assert e.store.get(rid).doc.get("not_before") is None
    assert e.set(rid, {"not_before": PAST}, **kw(key)) == f"{rid}: set not_before; that time has come: it is due now"


@pytest.mark.criterion("AC-324")
@pytest.mark.parametrize("value", ["2027-02-01", "2027-02-01T09:00:00", "tomorrow", "", "null"])
def test_a_value_without_an_offset_is_refused_before_the_write(tmp_path, value):
    e, _, key, rid = board(tmp_path)
    before = snapshot(e, rid)
    with pytest.raises(Refusal) as exc:
        e.set(rid, {"not_before": value}, **kw(key))
    assert "not a timestamp with its offset" in exc.value.message and "--unset not_before" in exc.value.remedy
    assert snapshot(e, rid) == before


@pytest.mark.criterion("AC-324")
def test_a_time_still_to_come_is_only_for_an_open_task_at_hold(tmp_path):
    e, _, key, _ = board(tmp_path)
    later = task(e, key, "Later").id
    closed = task(e, key, "Done", pri="HOLD").id
    e.close(closed, "done", **kw(key))
    ask = e.ask_new("A question", body=ASK_BODY, pri="LATER", **kw(key)).id
    for rid, remedy in ((later, f"`task promote {later} HOLD`"), (closed, f"`task reopen {closed}`"), (ask, f"`ask later {ask}`")):
        before = snapshot(e, rid)
        with pytest.raises(Refusal) as exc:
            e.set(rid, {"not_before": AT}, **kw(key))
        assert "still to come is refused" in exc.value.message and remedy in exc.value.remedy, (rid, exc.value.remedy)
        assert snapshot(e, rid) == before
    for rid in (later, closed, ask):  # a time already past is taken, and nothing is said to be due
        assert e.set(rid, {"not_before": PAST}, **kw(key)) == f"{rid}: set not_before"


@pytest.mark.criterion("AC-324")
def test_without_a_hold_tier_the_refusal_says_how_to_add_it(tmp_path):
    e = _engine(tmp_path, CONFIG)
    clocked(e)
    key = started(e)
    rid = task(e, key, "Later").id
    with pytest.raises(Refusal) as exc:
        e.set(rid, {"not_before": AT}, **kw(key))
    assert exc.value.remedy.startswith('to hold items, add "HOLD"') and "[kinds.task]" in exc.value.remedy


@pytest.mark.criterion("AC-324")
def test_the_tier_is_read_inside_the_stores_lock(tmp_path):
    """Another writer moves the task off HOLD just as `set` takes the lock."""
    e, _, key, rid = board(tmp_path)
    real = e.store._lock

    @contextlib.contextmanager
    def late():
        with real() as got:
            p = path(e, rid)
            p.write_text(p.read_text(encoding="utf-8").replace("pri: HOLD", "pri: LATER"), encoding="utf-8", newline="\n")
            yield got

    e.store._lock = late
    with pytest.raises(Refusal, match="still to come is refused"):
        e.set(rid, {"not_before": AT}, **kw(key))


@pytest.mark.criterion("AC-324")
def test_with_g_w5_off_set_takes_anything(tmp_path):
    e, _, key, _ = switched_off(tmp_path)
    later = task(e, key, "Later").id
    for value in (AT, "2027-02-01", "tomorrow"):
        e.set(later, {"not_before": value}, **kw(key))
    assert guards(e, "G-W5") == []


# -- AC-325: no move out of HOLD and no close before the time ----------------------------


@pytest.mark.criterion("AC-325")
@pytest.mark.parametrize("stored", [AT, f"'{AT}'"], ids=["unquoted", "quoted"])
def test_before_its_time_a_task_neither_leaves_hold_nor_closes(tmp_path, stored):
    e, clock, key, rid = board(tmp_path)
    hand_edit(e, rid, stored)
    clock[0] = DUE - SECOND
    before = snapshot(e, rid)
    moves = [lambda t=t: e.promote(rid, t, **kw(key)) for t in ("NOW", "NEXT", "LATER", "SOMEDAY")]
    for act in (*moves, lambda: e.close(rid, "early", **kw(key))):
        with pytest.raises(Refusal) as exc:
            act()
        assert exc.value.message == f"{rid} is held until {AT} (`not_before`)"
        assert f"`task set {rid} --unset not_before`" in exc.value.remedy
    assert snapshot(e, rid) == before
    assert e.promote(rid, "HOLD", **kw(key)).startswith(f"{rid}: HOLD -> HOLD")  # not a move out


@pytest.mark.criterion("AC-325")
@pytest.mark.parametrize("stored", [AT, f"'{AT}'"], ids=["unquoted", "quoted"])
def test_from_that_instant_it_starts_and_closes_as_any_held_task(tmp_path, stored):
    e, clock, key, rid = board(tmp_path)
    other = task(e, key, "Also scheduled", pri="HOLD").id
    for r in (rid, other):
        hand_edit(e, r, stored)
    clock[0] = DUE  # equal counts as due
    e.promote(rid, "NEXT", **kw(key))
    e.close(other, "done", **kw(key))
    assert pri(e, rid) == "NEXT" and e.store.get(other).doc.get("state") == "closed"


@pytest.mark.criterion("AC-325")
def test_unsetting_the_time_is_the_way_to_do_it_early(tmp_path):
    e, _, key, rid = board(tmp_path)
    e.set(rid, {"not_before": AT}, **kw(key))
    e.set(rid, {}, unset=("not_before",), **kw(key))
    e.close(rid, "dropped", **kw(key))


@pytest.mark.criterion("AC-325")
def test_with_g_w5_off_the_time_refuses_nothing(tmp_path):
    e, _, key, rid = switched_off(tmp_path)
    other = task(e, key, "Also scheduled", pri="HOLD").id
    for r in (rid, other):
        e.set(r, {"not_before": AT}, **kw(key))
    e.promote(rid, "LATER", **kw(key))
    e.close(other, "done", **kw(key))


def named_in_a_trailer(tmp_path, make):
    """A held task with a time still to come, named in the `Closes:` trailer of a by-hand commit."""
    e, clock, key, rid = make(tmp_path)
    _repo(e.root)
    e.set(rid, {"not_before": AT}, **kw(key))
    e.commit([], "file it", **kw(key))
    (e.root / "work.txt").write_text("x\n", encoding="utf-8")
    _git(e.root, "add", "--", "work.txt")
    _git(e.root, "commit", "-q", "-m", f"by hand\n\nCloses: {rid}", "--", "work.txt")
    return e, clock, key, rid, _git(e.root, "rev-parse", "HEAD").strip()


@pytest.mark.criterion("AC-325")
def test_housekeeping_passes_over_it_in_its_plan_as_in_its_run(tmp_path):
    e, clock, key, rid, sha = named_in_a_trailer(tmp_path, board)
    said = f"{rid}: not closed (held until {AT})"
    plan = e.hk_run("close", check=True, **kw(key))
    assert said in plan and "would close" not in plan, plan
    out = e.hk_run("close", **kw(key))
    assert said in out and e.store.get(rid).doc.get("state") == "open", out
    assert e.hk_close(scan=True, **kw(key)) == said
    with pytest.raises(Refusal, match="is held until"):
        e.hk_close(rid, sha, **kw(key))
    clock[0] = DUE
    assert e.hk_close(scan=True, **kw(key)).startswith(f"{rid}: closed (done in")


@pytest.mark.criterion("AC-325")
def test_with_g_w5_off_housekeeping_closes_it(tmp_path):
    e, _, key, rid, _ = named_in_a_trailer(tmp_path, switched_off)
    assert f"{rid}: would close" in e.hk_run("close", check=True, **kw(key))
    e.hk_run("close", **kw(key))
    assert e.store.get(rid).doc.get("state") == "closed"


# -- AC-326: orient lists what is due ----------------------------------------------------

HEAD = "## Held tasks now due\n"


def part(e, key):
    out = e.orient(key)
    return out.split(HEAD, 1)[1].split("\n## ", 1)[0].splitlines() if HEAD in out else []


@pytest.mark.criterion("AC-326")
def test_orient_lists_due_held_tasks_oldest_first_until_they_move(tmp_path):
    e, clock, key, first = board(tmp_path)
    older = task(e, key, "Older", pri="HOLD").id
    plain = task(e, key, "No time", pri="HOLD").id
    e.set(first, {"not_before": AT}, **kw(key))
    hand_edit(e, older, "'2027-01-05T09:30:00+08:00'")  # 01:30 UTC
    clock[0] = DUE - dt.timedelta(hours=1)
    assert part(e, key) == []
    clock[0] = DUE
    assert part(e, key) == [
        f"- {older} (due since 2027-01-05T09:30:00+08:00) Older: `task promote {older} <tier>`",
        f"- {first} (due since {AT}) Scheduled: `task promote {first} <tier>`",
    ]
    assert plain not in e.orient(key).split(HEAD, 1)[1].split("\n## ", 1)[0]
    e.set(older, {"not_before": "2027-03-01T00:00:00Z"}, **kw(key))  # a later time
    assert [ln.split()[1] for ln in part(e, key)] == [first]
    e.promote(first, "LATER", **kw(key))
    assert part(e, key) == []
    e.promote(first, "HOLD", **kw(key))
    assert [ln.split()[1] for ln in part(e, key)] == [first]
    e.close(first, "done", **kw(key))
    assert part(e, key) == []


@pytest.mark.criterion("AC-326")
def test_nothing_changes_its_tier_by_itself_and_a_due_task_still_held_counts_nowhere(tmp_path):
    e, clock, key, rid = board(tmp_path)
    _repo(e.root)
    e.set(rid, {"not_before": AT}, **kw(key))
    clock[0] = DUE + dt.timedelta(days=30)
    before = path(e, rid).read_bytes()
    e.orient(key)
    for phase in ("start", "close"):
        e.hk_run(phase, **kw(key))
    assert path(e, rid).read_bytes() == before
    assert e.rerank_due() == [] and guards(e, "G-W5") == []


@pytest.mark.criterion("AC-326")
def test_the_due_list_never_outranks_what_a_session_must_act_on(tmp_path, monkeypatch):
    e, _, key, rid = board(tmp_path)
    e.set(rid, {"not_before": PAST}, **kw(key))
    seen = []
    real = W.fit
    monkeypatch.setattr(W, "fit", lambda head, sections, cap: seen.extend(sections) or real(head, sections, cap))
    e.orient(key)
    [ranked] = [p.rank for p in seen if p.title == "Held tasks now due"]
    assert ranked == 1


# -- AC-327: list and show print it ------------------------------------------------------


@pytest.mark.criterion("AC-327")
@pytest.mark.parametrize("stored", [AT, f"'{AT}'"], ids=["unquoted", "quoted"])
def test_list_and_show_print_an_open_tasks_time(tmp_path, stored):
    e, clock, key, rid = board(tmp_path)
    hand_edit(e, rid, stored)
    [row] = e.list(pri="HOLD")
    assert row.endswith(f"  [not before {AT}]"), row
    assert f"\nnot_before: {AT}\n" in e.show(rid)
    clock[0] = DUE
    e.close(rid, "done", **kw(key))
    [row] = e.list(state="closed")
    assert "not before" not in row and "\nnot_before:" not in e.show(rid)


# -- AC-328: G-W5 reads the stored field -------------------------------------------------


@pytest.mark.criterion("AC-328")
@pytest.mark.parametrize("stored", ["2027-02-01", "'2027-02-01'", "2027-02-01T09:00:00", "tomorrow", ""])
def test_lint_is_red_on_a_stored_value_that_is_no_instant(tmp_path, stored):
    e, _, _, rid = board(tmp_path)
    hand_edit(e, rid, stored)
    [f] = guards(e, "G-W5")
    assert f.message.startswith(f"{rid}'s `not_before` is not a timestamp with its offset")
    assert f"`task set {rid} --set not_before=" in f.remedy and f"`task set {rid} --unset not_before`" in f.remedy


@pytest.mark.criterion("AC-328")
@pytest.mark.parametrize("stored", [AT, f"'{AT}'"], ids=["unquoted", "quoted"])
def test_lint_is_red_on_a_time_still_to_come_only_off_hold(tmp_path, stored):
    e, clock, key, rid = board(tmp_path)
    hand_edit(e, rid, stored)
    assert guards(e, "G-W5") == []  # a correct hand edit
    later = task(e, key, "Later").id
    task(e, key, "Now", pri="NOW")
    ask = e.ask_new("A question", body=ASK_BODY, pri="LATER", **kw(key)).id
    for r in (later, ask):
        hand_edit(e, r, stored)
    assert sorted(f.message for f in guards(e, "G-W5")) == sorted(
        f"{r} is not a task at HOLD, but its `not_before` ({AT}) is still to come" for r in (later, ask))
    clock[0] = DUE  # time passing turns it green
    assert guards(e, "G-W5") == []


@pytest.mark.criterion("AC-328")
def test_lint_does_not_read_a_closed_item(tmp_path):
    e, _, key, rid = board(tmp_path)
    e.close(rid, "done", **kw(key))
    hand_edit(e, rid, "tomorrow")
    assert guards(e, "G-W5") == []


@pytest.mark.criterion("AC-328")
def test_with_g_w5_off_an_unreadable_value_is_passed_over_everywhere(tmp_path):
    e, _, key, rid = switched_off(tmp_path)
    hand_edit(e, rid, "tomorrow")
    assert guards(e, "G-W5") == [] and part(e, key) == []
    assert e.list(pri="HOLD")[0].endswith("[not before tomorrow]")
    e.promote(rid, "LATER", **kw(key))
    e.close(rid, "done", **kw(key))
