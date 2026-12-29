"""Replay, independence from the clock on the wall, and invariants of long runs."""
import pytest
from conftest import DAY, START, behaviour, simulate
from hypothesis import given, settings, strategies as st

from vits.behavior import deciding
from vits.biology.body import read
from vits.narrative import director
from vits.simulation import engine, snapshot
from vits.simulation.scenario import build
from vits.simulation.scheduler import Agenda
from vits.society import politics


@pytest.mark.parametrize("mode", ["lite", "deep"])
def test_same_seed_same_world(mode):
    a, b, c = simulate(3, mode, 3), simulate(3, mode, 3), simulate(4, mode, 3)
    assert snapshot.digest(a) == snapshot.digest(b)
    assert snapshot.digest(a) != snapshot.digest(c)


@settings(max_examples=6, deadline=None)
@given(st.lists(st.integers(1, 700), min_size=3, max_size=60))
def test_playback_speed_does_not_change_the_world(steps):
    """1x, 4x, 'advance one day' and irregular frames are the same simulation."""
    until = START + 2 * DAY
    whole = build(5, "deep")
    engine.advance(whole, until)
    sliced, t, i = build(5, "deep"), START, 0
    while t < until:
        t = min(until, t + steps[i % len(steps)])
        i += 1
        engine.advance(sliced, t)
    assert snapshot.digest(sliced) == snapshot.digest(whole)


def test_minute_by_minute_equals_one_jump():
    a, b = build(8, "deep"), build(8, "deep")
    for t in range(START, START + DAY + 1):
        engine.advance(a, t)
    engine.advance(b, START + DAY)
    assert snapshot.digest(a) == snapshot.digest(b)


def test_looking_never_changes_anything():
    """Every reading the interface makes is pure, even in the middle of an activity."""
    a, b = build(2, "deep"), build(2, "deep")
    for k in range(1, 25):
        engine.advance(a, START + k * 137)
        engine.advance(b, START + k * 137)
        for v in a.vits.values():
            read(v, a.time, a.p)
            if v.act is None or a.acts[v.act].phase == "act":
                deciding.menu(a, v)
            if v.politics:
                politics.preference(a, v), politics.turnout_terms(a, v), politics.assembly_terms(a, v)
        politics.poll(a), engine.problems(a)
        for s in a.content.seeds.values():
            for stage in s.get("stage", ()):
                director.weigh(a, a.vits[stage["actor"]], stage)
    assert snapshot.digest(a) == snapshot.digest(b)


def test_trace_level_does_not_change_behaviour():
    a, b = simulate(6, "deep", 4, trace=0), simulate(6, "deep", 4, trace=2)
    b.trace = 0
    assert behaviour(a) == behaviour(b)


@pytest.mark.parametrize("mode", ["lite", "deep"])
def test_invariants_hold_every_few_hours(mode):
    w = build(1, mode)
    for k in range(1, 60):
        engine.advance(w, START + k * 199)
        assert engine.problems(w) == []


@pytest.mark.slow
@pytest.mark.parametrize("seed, mode", [(11, "deep"), (12, "lite")])
def test_two_months_without_drifting_apart(seed, mode):
    w = simulate(seed, mode, 60, trace=0)
    assert engine.problems(w) == []
    assert all(v.stats["clock"] >= 59 * DAY for v in w.vits.values())
    assert len(snapshot.to_json(w)) < 6_000_000


def test_synthetic_city_runs_with_the_same_rules():
    w = simulate(1, "deep", 1.5, scenario="sintetica:45", trace=0)
    assert len(w.vits) == 45 and engine.problems(w) == []


def test_agenda_orders_by_time_priority_and_tiebreak():
    a = Agenda()
    a.at(10, "b", {}, 5, 2)
    a.at(10, "a", {}, 5, 1)
    a.at(9, "c", {}, 9, 9)
    a.at(10, "first", {}, 0, 99)
    gone = a.at(8, "gone", {})
    a.cancel(gone)
    assert [a.pop()[1] for _ in range(4)] == ["c", "first", "a", "b"]


def test_nobody_is_privileged_by_the_alphabet():
    """Simultaneous decisions are ordered by a seeded draw that changes every minute."""
    w = build(0)
    order = [tuple(sorted(w.vits, key=lambda v: w.rng.tiebreak(t, v))) for t in range(400)]
    first = [o[0] for o in order]
    assert len(set(first)) >= 25
    assert max(first.count(v) for v in set(first)) < 40
