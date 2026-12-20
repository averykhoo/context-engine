"""A blocked task stays out of NEXT and NOW while an open blocker sits below NEXT (CE-275, DEC-374), the
epic excepted; the board prints only open deps."""

import pytest

from test_working import eng, kw, started, task  # noqa: F401  (eng is a fixture)

from context_engine.errors import Refusal


def _blocked(eng, key, dep_pri="LATER", **extra):
    dep = task(eng, key, "Blocker", pri=dep_pri)
    t = task(eng, key, "Blocked", deps=[dep.id], **extra)
    return dep, t


@pytest.mark.parametrize("target", ["NEXT", "NOW"])
def test_promote_refuses_a_task_whose_open_dep_sits_below_next(eng, target):
    key = started(eng)
    dep, t = _blocked(eng, key)
    with pytest.raises(Refusal) as exc:
        eng.promote(t.id, target, **kw(key))
    assert dep.id in exc.value.message and "DEC-374" in exc.value.message
    assert "promote the blocker first" in exc.value.remedy and "epic" in exc.value.remedy
    assert eng.store.get(t.id).doc.get("pri") == "LATER"


@pytest.mark.parametrize("dep_pri", ["NEXT", "NOW"])
def test_promote_allows_a_task_whose_open_dep_is_in_now_or_next(eng, dep_pri):
    key = started(eng)
    _dep, t = _blocked(eng, key, dep_pri=dep_pri)
    assert "-> NEXT" in eng.promote(t.id, "NEXT", **kw(key))


def test_promote_lets_the_dep_move_first_then_the_task(eng):
    key = started(eng)
    dep, t = _blocked(eng, key)
    eng.promote(dep.id, "NEXT", **kw(key))
    assert "-> NEXT" in eng.promote(t.id, "NEXT", **kw(key))


def test_a_closed_dep_never_blocks(eng):
    key = started(eng)
    dep, t = _blocked(eng, key)
    eng.close(dep.id, msg="done", **kw(key))
    assert "-> NEXT" in eng.promote(t.id, "NEXT", **kw(key))


def test_an_epic_is_exempt(eng):
    key = started(eng)
    _dep, t = _blocked(eng, key)
    eng.set(t.id, {"labels": "epic"}, **kw(key))
    assert "-> NEXT" in eng.promote(t.id, "NEXT", **kw(key))


def test_moving_down_is_never_refused(eng):
    key = started(eng)
    dep, t = _blocked(eng, key)
    eng.set(t.id, {"labels": "epic"}, **kw(key))
    eng.promote(t.id, "NEXT", **kw(key))
    eng.set(t.id, {"labels": "other"}, **kw(key))  # no longer an epic, still blocked
    for tier in ("LATER", "SOMEDAY"):
        assert f"-> {tier}" in eng.promote(t.id, tier, **kw(key))


def test_set_pri_goes_through_promote(eng):
    key = started(eng)
    _dep, t = _blocked(eng, key)
    with pytest.raises(Refusal) as exc:
        eng.set(t.id, {"pri": "NEXT"}, **kw(key))
    assert "promote" in exc.value.remedy


def test_list_and_show_print_only_open_deps(eng):
    key = started(eng)
    d1 = task(eng, key, "Open dep")
    d2 = task(eng, key, "Closed dep")
    t = task(eng, key, "Blocked", deps=[d1.id, d2.id])
    eng.close(d2.id, msg="done", **kw(key))
    row = next(r for r in eng.list() if r.split()[1] == t.id)
    assert f"[deps: {d1.id}]" in row and d2.id not in row
    shown = eng.show(t.id)
    assert f"\ndeps: {d1.id}\n" in shown and f"closed deps: {d2.id}\n" in shown
    eng.close(d1.id, msg="done", **kw(key))
    row = next(r for r in eng.list() if r.split()[1] == t.id)
    assert "deps" not in row
    assert "\ndeps:" not in eng.show(t.id)


# CE-336: the three ways round promote's check.


@pytest.mark.parametrize("lower", ["LATER", "SOMEDAY"])
def test_demoting_a_blocker_is_refused_while_a_dependent_waits_in_next(eng, lower):
    key = started(eng)
    dep, t = _blocked(eng, key, dep_pri="NEXT")
    eng.promote(t.id, "NEXT", **kw(key))
    with pytest.raises(Refusal) as exc:
        eng.promote(dep.id, lower, **kw(key))
    assert t.id in exc.value.message and "DEC-374" in exc.value.message
    assert f"task promote {t.id} LATER" in exc.value.remedy and "epic" in exc.value.remedy
    assert eng.store.get(dep.id).doc.get("pri") == "NEXT"


def test_demoting_a_blocker_passes_once_the_dependent_moves_or_is_an_epic_or_closed(eng):
    key = started(eng)
    dep, t = _blocked(eng, key, dep_pri="NEXT")
    eng.promote(t.id, "NEXT", **kw(key))
    eng.promote(t.id, "LATER", **kw(key))
    assert "-> LATER" in eng.promote(dep.id, "LATER", **kw(key))
    dep2, t2 = _blocked(eng, key, dep_pri="NEXT")
    eng.set(t2.id, {"labels": "epic"}, **kw(key))
    eng.promote(t2.id, "NEXT", **kw(key))
    assert "-> LATER" in eng.promote(dep2.id, "LATER", **kw(key))
    dep3, t3 = _blocked(eng, key, dep_pri="NEXT")
    eng.promote(t3.id, "NEXT", **kw(key))
    eng.close(t3.id, msg="done", **kw(key))
    assert "-> LATER" in eng.promote(dep3.id, "LATER", **kw(key))


@pytest.mark.parametrize("pri", ["NEXT", "NOW"])
def test_new_refuses_a_blocked_task_filed_into_next_or_now(eng, pri):
    key = started(eng)
    dep = task(eng, key, "Blocker")
    with pytest.raises(Refusal) as exc:
        eng.new("task", "Blocked", pri=pri, deps=[dep.id], **kw(key))
    assert dep.id in exc.value.message and "DEC-374" in exc.value.message
    assert "promote the blocker first" in exc.value.remedy


def test_new_allows_a_blocked_task_in_next_for_a_next_blocker_an_epic_or_a_later_pri(eng):
    key = started(eng)
    low = task(eng, key, "Low")
    up = task(eng, key, "Up", pri="NEXT")
    assert eng.new("task", "A", pri="NEXT", deps=[up.id], **kw(key))
    assert eng.new("task", "B", pri="NEXT", deps=[low.id], extra={"labels": ["epic"]}, **kw(key))
    assert eng.new("task", "C", pri="LATER", deps=[low.id], **kw(key))


def test_dep_add_refuses_a_low_dep_on_a_next_task_but_allows_it_on_a_later_one(eng):
    key = started(eng)
    low = task(eng, key, "Low")
    up = task(eng, key, "Up", pri="NEXT")
    t = task(eng, key, "Top", pri="NEXT")
    with pytest.raises(Refusal) as exc:
        eng.dep(t.id, add=[low.id], **kw(key))
    assert low.id in exc.value.message and "DEC-374" in exc.value.message
    assert not eng.store.get(t.id).doc.get("deps")
    assert "deps" in eng.dep(t.id, add=[up.id], **kw(key))
    other = task(eng, key, "Other")
    assert "deps" in eng.dep(other.id, add=[low.id], **kw(key))
