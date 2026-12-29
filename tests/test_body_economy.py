"""Needs, sleep, inheritance, furniture and an economy whose books close."""
import math
import random
import statistics

import pytest
from conftest import DAY, START, cached, simulate
from hypothesis import given, settings, strategies as st

from vits import vocab as V
from vits.biology import body, genetics, sleep
from vits.content import load
from vits.economy import household, market
from vits.economy.ledger import InsufficientFunds, Ledger
from vits.simulation import engine
from vits.simulation.scenario import build


# -- body ------------------------------------------------------------------------------------
@settings(max_examples=60, deadline=None)
@given(st.integers(1, 2000), st.integers(1, 2000), st.booleans(), st.floats(0, 4))
def test_needs_do_not_depend_on_how_time_is_sliced(a, b, asleep, effort):
    w = cached(0, "deep", 1)
    from copy import copy
    v = copy(w.vits["vit.ines"])
    v.asleep, v.effort, v.gain, v.sleep_tau = asleep, effort, None if asleep else [0.01, 0, -0.02, 0, 0.03, 0], 240.0
    v.needs, v.needs_t = [60.0, 55.0, 70.0, 40.0, 50.0, 65.0], 0
    whole = body.read(v, a + b, w.p)
    v.needs, v.needs_t = body.read(v, a, w.p), a
    assert body.read(v, a + b, w.p) == pytest.approx(whole, abs=1e-6)
    assert all(0 <= x <= 100 for x in whole)


def test_exact_time_of_a_critical_need():
    w = cached(0, "deep", 1)
    from copy import copy
    v = copy(w.vits["vit.davi"])
    v.asleep, v.gain, v.effort, v.needs_t = False, None, 1.0, 0
    v.needs = [80.0] * 6
    for need in range(6):
        t = body.time_until(v, need, 20.0, w.p, None, 1.0, False)
        assert body.read(v, math.ceil(t), w.p)[need] == pytest.approx(20.0, abs=0.2)


def test_rest_depends_on_bed_noise_body_and_worry():
    p, b = cached(0, "deep", 1).p, [0.9, 0.5, 0.5, 0.5, 0.5, 0.5, 0.8]
    base = sleep.quality(p, b, 0.2, 1.0, 0.0, 0.3, True)["total"]
    assert sleep.quality(p, b, 0.2, 1.4, 0.0, 0.3, True)["total"] > base
    assert sleep.quality(p, b, 0.2, 1.0, 0.0, 0.9, True)["total"] < base
    assert sleep.quality(p, b, 0.9, 1.0, 0.0, 0.3, True)["total"] < base
    calm = [0.1] + b[1:]
    assert sleep.quality(p, calm, 0.2, 1.0, 0.0, 0.9, True)["total"] > sleep.quality(p, b, 0.2, 1.0, 0.0, 0.9, True)["total"]
    assert sleep.arousal_probability(p, b, 0.9, 0.0) > 2 * sleep.arousal_probability(p, calm, 0.9, 0.0)


def test_inheritance_keeps_population_variance():
    """Version 0.1: variance grew with one known parent and shrank with two (docs/00)."""
    rnd = random.Random(5)
    u = lambda: min(1 - 1e-12, max(1e-12, rnd.random()))  # noqa: E731
    people = [genetics.founder_latent(u()) for _ in range(6000)]
    start = statistics.pvariance(people)
    for _ in range(8):
        rnd.shuffle(people)
        people = [genetics.child_latent([people[i], people[(i + 1) % len(people)]] if rnd.random() < 0.7 else [people[i]], u(), u()) for i in range(len(people))]
    assert statistics.pvariance(people) == pytest.approx(start, rel=0.08)
    assert abs(statistics.fmean(people)) < 0.06


def test_children_resemble_parents_without_copying_them():
    rnd = random.Random(1)
    u = lambda: min(1 - 1e-12, max(1e-12, rnd.random()))  # noqa: E731
    pairs = []
    for _ in range(4000):
        a, b = genetics.founder_latent(u()), genetics.founder_latent(u())
        pairs.append(((a + b) / 2, genetics.child_latent([a, b], u(), u())))
    mx, my = statistics.fmean(x for x, _ in pairs), statistics.fmean(y for _, y in pairs)
    slope = sum((x - mx) * (y - my) for x, y in pairs) / sum((x - mx) ** 2 for x, _ in pairs)
    assert slope == pytest.approx(1.0, abs=0.08)
    assert statistics.pstdev(y - x for x, y in pairs) > 0.4


def test_allergies_and_diet_are_respected():
    w = cached(0, "deep", 9)
    c = w.content
    limited = [v for v in w.vits.values() if v.allergies or v.diet]
    assert limited
    for v in limited:
        for dish in c.dishes:
            if any(a in c.dishes[dish]["contains"] for a in v.allergies):
                assert not household.edible(c, v, dish)


# -- ledger ----------------------------------------------------------------------------------------
@settings(max_examples=60)
@given(st.lists(st.tuples(st.integers(0, 4), st.integers(0, 4), st.integers(1, 900)), max_size=60))
def test_money_is_never_created_or_lost(moves):
    led, names = Ledger(), ["a", "b", "c", "d", "ext.mundo"]
    led.post(0, "ext.mundo", "a", 1000, "inicio")
    for t, (i, j, x) in enumerate(moves):
        if i == j:
            continue
        before = dict(led.balances)
        try:
            led.post(t, names[i], names[j], x, "teste")
        except InsufficientFunds:
            assert led.balances == before
    assert led.problems() == [] and sum(led.balances.values()) == 0
    assert all(b >= 0 for a, b in led.balances.items() if not a.startswith("ext."))


@pytest.mark.parametrize("bad", [0, -5, 1.5, "10"])
def test_ledger_refuses_strange_amounts(bad):
    with pytest.raises(ValueError):
        Ledger().post(0, "ext.x", "a", bad, "teste")


def test_unpaid_bill_becomes_debt_instead_of_disappearing():
    """Version 0.1 clipped the balance at zero, so expenses vanished."""
    w = build(0, "deep")
    house = w.houses["casa.valenca"]
    have, owed = w.ledger.balance(house.id), household.owed(w, house.id)
    short = household.bill(w, house, "ext.servicos", have + 1234, "teste", "teto que caiu")
    assert short == 1234 and w.ledger.balance(house.id) == 0
    assert household.owed(w, house.id) == owed + 1234
    debt = next(d for d in w.debts if d["reason"] == "teto que caiu")
    w.ledger.post(w.time, "ext.teste", house.id, 1000, "teste")
    assert household.pay_debt(w, debt, house.id, 5000) == 1000 and debt["amount"] == 234


@pytest.mark.parametrize("mode", ["lite", "deep"])
def test_books_close_after_nine_days(mode):
    w = cached(0, mode, 9)
    assert w.ledger.problems() == []
    outside = -sum(w.ledger.external().values())
    inside = sum(b for a, b in w.ledger.balances.items() if not a.startswith("ext."))
    assert outside == inside > 0
    kinds = {c for t in w.ledger.totals.values() for c in t}
    assert {"salário", "mantimentos", "contas da casa", "taxa da estação", "receita externa"} <= kinds


def test_wage_owed_when_the_employer_is_broke():
    w = build(0, "deep")
    v = w.vits["vit.celia"]
    w.ledger.post(w.time, "inst.grafica", "ext.teste", w.ledger.balance("inst.grafica") - 100, "teste")
    assert household.earn(w, v, "inst.grafica", 900, "salário", "turno") == 100
    assert any(d["debtor"] == "inst.grafica" and d["creditor"] == v.id and d["amount"] == 800 for d in w.debts)


def test_buying_an_object_costs_money_and_changes_the_home():
    w = build(0, "deep")
    v = w.vits["vit.raul"]
    engine.advance(w, START + 60)
    w.ledger.post(w.time, "ext.teste", v.home, 200_000, "teste")
    house, before = w.houses[v.home], len(w.houses[v.home].things)
    cash = w.ledger.balance(house.id) + w.ledger.balance(v.id)
    plan = {"type": "televisao", "value": 1, "reason": "teste", "owner": "", "price": 5000}
    assert household.buy(w, v, plan) is not None
    assert len(house.things) == before + 1 and w.ledger.balance(house.id) + w.ledger.balance(v.id) == cash - 5000


def test_station_repair_needs_money_and_hands():
    """Price of the works is in crowns and comes out of real accounts."""
    from vits.society import politics
    w = build(0, "deep")
    st_, price = w.content.politics["station"], load().politics["station"]["repair_cost"] * 100
    w.city["hours"] = 0.0
    before = w.ledger.balance("inst.estacao")
    politics.works(w, st_, w.city, "atual")
    assert w.city["repair"] == 0 and w.ledger.balance("inst.estacao") == before  # no hands, no works
    w.city["hours"] = 8.0
    politics.works(w, st_, w.city, "atual")
    assert before - w.ledger.balance("inst.estacao") == pytest.approx(w.city["repair"] * price, abs=1) and w.city["repair"] > 0.01
    w.ledger.post(w.time, "inst.estacao", "ext.teste", w.ledger.balance("inst.estacao"), "teste")
    done, w.city["hours"] = w.city["repair"], 8.0
    politics.works(w, st_, w.city, "cooperativa")
    assert w.city["repair"] == done and w.city["hours"] == 8.0  # hands without material wait
    politics.works(w, st_, w.city, "concessao")
    assert w.city["repair"] > done


def test_joint_fund_is_spent():
    """Version 0.1 collected contributions that were never used."""
    w = simulate(0, "deep", 12, trace=0)
    flow = w.ledger.totals.get("inst.fundo", {})
    assert flow.get("doações", 0) > 0 and flow.get("obra da ala norte", 0) < 0


# -- market -----------------------------------------------------------------------------------------
def test_vitcoin_has_no_drift_to_exploit():
    w = build(0, "deep")
    prices = []
    for d in range(1500):
        w.rng.day = d + 2
        market.daily(w)
        prices.append(math.log(w.market["price"] / market.BASE))
    assert abs(statistics.fmean(prices)) < 0.12 and statistics.pstdev(prices) < 0.6


def test_market_never_pays_more_than_it_has():
    w = build(0, "deep")
    v = w.vits["vit.raul"]
    v.vitcoin = 10 ** 9
    w.market["x"] = 2.0
    assert market.plan(w, v) is None


def test_wealth_and_cash_are_separate_readings():
    w = cached(0, "deep", 9)
    for h in w.houses.values():
        n = market.net_worth(w, h)
        assert n["net"] == n["cash"] + n["purses"] + n["things"] + n["property"] - n["debt"]
    a, b = (market.net_worth(w, w.houses[h]) for h in ("casa.valenca", "casa.varela"))
    assert a["property"] > 2 * a["cash"] and b["cash"] > a["cash"]  # old name and old walls, little cash


# -- registry ------------------------------------------------------------------------------------------
def test_every_random_variable_is_documented():
    for name, e in load().registry.entries.items():
        for field in ("id", "family", "params", "units", "meaning", "bounds", "correlations", "update", "evidence", "effect"):
            assert e.get(field) not in (None, ""), (name, field)


def test_every_parameter_has_range_unit_and_meaning():
    for k, m in load().param_meta.items():
        assert m["range"][0] <= m["value"] <= m["range"][1], k
        assert m["meaning"] and m["unit"] and m["group"], k


def test_need_names_are_the_six_classics():
    assert V.NEEDS == ("hunger", "energy", "hygiene", "bladder", "social", "fun")
    assert set(load().objects) >= {"cama_basica", "cama_premium", "geladeira", "fogao", "vaso", "chuveiro", "sofa", "televisao", "estante", "mesa_jantar", "smartphone"}
