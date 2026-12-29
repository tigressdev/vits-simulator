"""Weibull clocks: exact inversion, time-varying covariates, tick invariance, competing risks."""
import math

import pytest
from hypothesis import given, settings, strategies as st

from vits.simulation.hazard import HazardClock, competing_risks, segment, solve_age
from vits.simulation.rng import RngHub
from vits.simulation.scheduler import Agenda

ss = pytest.importorskip("scipy.stats")


def exp1(u):
    return -math.log1p(-u)


def test_constant_context_is_a_weibull():
    hub, k, lam, beta = RngHub(1), 1.6, 20.0, .5
    ages = [solve_age(0, exp1(hub.uniform("h")), k, lam, beta) for _ in range(5000)]
    # exp(beta) * (t/lam)^k is a Weibull with scale lam * exp(-beta/k)
    assert ss.kstest(ages, ss.weibull_min(k, scale=lam * math.exp(-beta / k)).cdf).pvalue > 1e-3


@settings(max_examples=80)
@given(st.floats(.6, 3), st.floats(2, 200), st.floats(-1.5, 1.5), st.lists(st.integers(1, 600), min_size=1, max_size=12))
def test_accumulation_does_not_depend_on_how_often_we_look(k, lam, m, cuts):
    whole, sliced = HazardClock(k, lam, 0, 1e9, m), HazardClock(k, lam, 0, 1e9, m)
    t = 0
    for c in cuts:
        t += c
        sliced.accumulate(t)
    whole.accumulate(t)
    assert sliced.accumulated == pytest.approx(whole.accumulated, rel=1e-9)


def _simulate(hub, switch_h, m0, m1, k=1.6, lam=20.0):
    c = HazardClock(k, lam, 0, exp1(hub.uniform("thr")), m0)
    if c.fires_at() <= switch_h * 60:
        return c.fires_at() / 60
    c.set_context(int(switch_h * 60), m1)
    return c.fires_at() / 60


def test_time_varying_context_matches_theory_and_latest_value_shortcut_does_not():
    k, lam, s, m0, m1 = 1.6, 20.0, 12.0, -.7, 1.1
    hub = RngHub(77)
    xs = [_simulate(hub, s, m0, m1) for _ in range(6000)]

    def right(t):  # survival from the accumulated hazard with the real history
        h = segment(0, min(t, s), k, lam, m0) + (segment(s, t, k, lam, m1) if t > s else 0)
        return -math.expm1(-h)

    def wrong(t):  # pretends the latest multiplier had always applied
        return -math.expm1(-segment(0, t, k, lam, m1 if t > s else m0))

    grid = [i * .25 for i in range(1, 400)]
    ecdf = lambda t: sum(x <= t for x in xs) / len(xs)
    gap_right = max(abs(ecdf(t) - right(t)) for t in grid)
    gap_wrong = max(abs(ecdf(t) - wrong(t)) for t in grid)
    assert gap_right < 1.63 / math.sqrt(len(xs)) + .002  # KS 1% band
    assert gap_wrong > .1


def test_competing_risks_follow_cumulative_incidence():
    causes = [(1.5, 30.0, .2), (1.0, 60.0, 0.0), (2.5, 40.0, -.3)]
    hub, n = RngHub(12), 6000
    draws = [competing_risks(causes, (hub.uniform("t"), hub.uniform("c"))) for _ in range(n)]
    # numerical CIF: integral of S(u) h_j(u) du
    dt, surv_h = .02, 0.0
    cif, checks = [0.0] * 3, {10.0: None, 25.0: None, 60.0: None}
    t = 0.0
    while t < 60 - 1e-9:
        inc = [segment(t, t + dt, *c) for c in causes]
        mid = math.exp(-(surv_h + sum(inc) / 2))
        for j in range(3):
            cif[j] += mid * inc[j]
        surv_h += sum(inc)
        t += dt
        for c in checks:
            if checks[c] is None and t >= c - 1e-9:
                checks[c] = cif[:]
    for horizon, expected in checks.items():
        for j in range(3):
            got = sum(a <= horizon and c == j for a, c in draws) / n
            assert abs(got - expected[j]) < 4 * math.sqrt(max(expected[j], .001) / n) + .003


def test_report_separates_the_probability_concepts_and_does_not_mutate():
    c = HazardClock(1.6, 20, 0, 5.0, .3)
    before = c.to_list()
    r = c.report(600, horizon_h=6)
    assert c.to_list() == before
    assert 0 < r["p_next"] < 1 and 0 < r["p_cumulative"] < 1
    assert r["p_next"] == pytest.approx(1 - math.exp(-segment(10, 16, 1.6, 20, .3)))
    assert r["p_cumulative"] == pytest.approx(1 - math.exp(-segment(0, 10, 1.6, 20, .3)))


def test_pause_freezes_the_process():
    a, b = HazardClock(1.6, 20, 0, 1.0), HazardClock(1.6, 20, 0, 1.0)
    a.accumulate(300), b.accumulate(300)
    a.pause(300)
    a.accumulate(9000)
    a.resume(9000)
    assert a.fires_at() - 9000 == b.fires_at() - 300


def test_agenda_order_cancel_reschedule_and_roundtrip():
    ag = Agenda()
    ag.at(10, "b", priority=2)
    first = ag.at(10, "a", priority=1)
    late = ag.at(50, "late")
    ag.at(10, "c", priority=2, tiebreak=-1)
    assert ag.cancel(late) and not ag.cancel(late)
    ag.at(20, "late")
    copy = Agenda.from_dict(ag.to_dict())
    got = [ag.pop()[:2] for _ in range(4)]
    assert got == [(10, "a"), (10, "c"), (10, "b"), (20, "late")]
    assert got == [copy.pop()[:2] for _ in range(4)]
    assert ag.peek_time() is None and first
    with pytest.raises(TypeError):
        ag.at(1.5, "fraction")


@given(st.lists(st.tuples(st.integers(0, 500), st.integers(0, 4), st.integers(0, 9)), min_size=1, max_size=60))
def test_agenda_never_goes_back_in_time(items):
    ag = Agenda()
    for t, p, tie in items:
        ag.at(t, "x", priority=p, tiebreak=tie)
    times = [ag.pop()[0] for _ in items]
    assert times == sorted(times)
