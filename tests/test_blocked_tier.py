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
