"""Decisions: eligibility, scores that explain themselves, strategies, control by the player."""
import math

import pytest
from conftest import DAY, START, cached, simulate
from hypothesis import given, settings, strategies as st

from vits import vocab as V
from vits.behavior import activities, choice, deciding, utility
from vits.behavior.moment import Moment, appetite
from vits.behavior.options import available
from vits.simulation import control, engine
from vits.simulation.clock import at
from vits.simulation.scenario import build


def deciders(w, limit=12):
    return [v for v in w.vits.values() if not v.asleep and (v.act is None or w.acts[v.act].phase == "act")][:limit]


def ready(w, vid):
    """Take a person out of what they are doing, so options can be examined."""
    v = w.vits[vid]
    activities.interrupt(w, v, "teste")
    return v


# -- explanations ----------------------------------------------------------------------------
def test_reasons_add_up_to_the_score():
    """The number used and the number explained are the same number."""
    for seed, mode in ((0, "deep"), (1, "deep"), (0, "lite")):
        w = build(seed, mode)
        for k in (4, 9, 14, 21, 33):
            engine.advance(w, START + k * 60)
            for v in deciders(w):
                m, options, scored, _ = deciding.survey(w, v)
                for o, (total, parts) in zip(options, scored):
                    raw = sum(parts)
                    assert total == pytest.approx(max(-w.p.score_limit, min(w.p.score_limit, raw)))
                    lines = utility.explain(w, v, m, o, parts)
                    assert sum(d["v"] for d in lines) == pytest.approx(raw, abs=0.02)
                    small = [d for d in lines if d["label"] == "Detalhes pequenos somados"]
                    assert all(abs(d["v"]) < 0.06 for d in small), (o.key, small)


def test_every_recorded_decision_is_explained(deep):
    seen = 0
    for v in deep.vits.values():
        for e in v.log:
            if e["kind"] == "decisao":
                seen += 1
                assert e["why"] and e["n"] >= 1 and 0 <= e["p"] <= 1 and e["label"]
                assert all(set(d) == {"k", "label", "v"} for d in e["why"])
    assert seen > 150


def test_scores_are_bounded(deep, lite):
    for w in (deep, lite):
        for v in deciders(w, 30):
            for o in deciding.menu(w, v)["options"]:
                assert abs(o["score"]) <= w.p.score_limit


# -- eligibility -------------------------------------------------------------------------------
def test_impossible_actions_are_not_options(world):
    w = world
    engine.advance(w, at(1, 23))
    v = ready(w, "vit.ines")
    blocked = []
    keys = {o.a.id for o in available(w, v, Moment(w, v), blocked)}
    assert not keys & {"trabalhar", "fazer_compras", "votar", "assembleia", "refeicao_em_familia", "mutirao"}
    house = w.houses[v.home]
    for t in house.things:
        if "toilet" in w.content.objects[t.type]["services"]:
            t.broken = True
    v.needs[V.BLADDER] = 20.0
    blocked = []
    assert not any(o.a.id == "usar_banheiro" and o.place == v.home for o in available(w, v, Moment(w, v), blocked))
    assert ("usar_banheiro", "quebrado") in {(a.id, why) for a, why in blocked}


def test_nobody_buys_what_they_cannot_pay(world):
    w = world
    engine.advance(w, at(1, 12.5))
    v = ready(w, "vit.tomas")
    w.ledger.post(w.time, v.id, "ext.teste", w.ledger.balance(v.id), "teste")
    v.needs[V.HUNGER] = 30.0
    blocked = []
    assert all(o.cost == 0 for o in available(w, v, Moment(w, v), blocked))
    assert ("comer_fora", "sem dinheiro") in {(a.id, why) for a, why in blocked}


def test_ages_limit_actions(world):
    w = world
    engine.advance(w, at(2, 15))
    for v in w.vits.values():
        if v.age >= 18 or v.act is not None and w.acts[v.act].phase != "act":
            continue
        ready(w, v.id)
        for o in available(w, v, Moment(w, v), []):
            assert not o.a.adult and o.a.min_age <= v.age, (v.id, o.key)
            assert o.a.id not in ("trabalhar", "vitcoin", "votar", "campanha", "flertar", "sair_juntos", "propor_acordo")


def test_critical_need_leaves_only_relief(world):
    w = world
    engine.advance(w, at(1, 16))
    v = ready(w, "vit.bia")
    v.needs[V.BLADDER] = 6.0
    _, options, _, _ = deciding.survey(w, v)
    assert {o.a.id for o in options} <= deciding.RELIEF[V.BLADDER]


def test_cooldown_and_threshold_prevent_loops(deep):
    """No action monopolises the day and full needs do not invite more of the same."""
    for v in deep.vits.values():
        days = v.stats["clock"] / DAY
        for key, n in v.stats["n"].items():
            assert n / days < 9, (v.id, key, n / days)
    w = simulate(0, "deep", 0.4)
    v = ready(w, "vit.ines")
    v.needs[V.HUNGER] = 97.0
    assert not {o.a.id for o in available(w, v, Moment(w, v), [])} & {"comer_em_casa", "lanchar", "comer_fora"}


def test_repetition_costs_more_than_novelty(world):
    w = world
    engine.advance(w, at(1, 15))
    v = ready(w, "vit.bia")
    m = Moment(w, v)
    o = next(o for o in available(w, v, m, []) if o.a.id == "ler")
    v.last.pop("ler", None)
    fresh = utility.score(w, v, m, o)[0]
    v.last["ler"] = w.time - 5
    stale = utility.score(w, v, m, o)[0]
    v.last["ler"] = w.time - 40 * DAY
    assert stale < fresh and utility.score(w, v, m, o)[0] == pytest.approx(fresh, abs=1e-6)


# -- strategies ----------------------------------------------------------------------------------
@given(st.lists(st.floats(-30, 30), min_size=1, max_size=40), st.floats(0.05, 3), st.floats(0, 0.3), st.floats(0.1, 4))
def test_probabilities_are_a_distribution(scores, temp, eps, band):
    for strategy in choice.STRATEGIES:
        p = choice.probabilities(scores, strategy, temp, eps, band)
        assert math.isclose(sum(p), 1.0, abs_tol=1e-9) and all(0 <= x <= 1 for x in p)
        for s, q in zip(scores, p):  # exploration never reaches far-away options
            if strategy == "mista" and s < max(scores) - band:
                assert q <= math.exp((s - max(scores)) / temp) + 1e-12
    assert choice.probabilities(scores, "max", temp, eps, band)[scores.index(max(scores))] == 1.0


@given(st.lists(st.floats(0, 1), min_size=1, max_size=20).filter(lambda x: sum(x) > 0), st.floats(0, 0.999999))
def test_pick_only_returns_possible_options(weights, u):
    total = sum(weights)
    p = [x / total for x in weights]
    assert p[choice.pick(p, u)] > 0


def test_better_options_win_more_often():
    p = choice.probabilities([1.0, 2.0, 3.0], "softmax", 0.7, 0, 1)
    assert p[0] < p[1] < p[2]
    cold = choice.probabilities([1.0, 2.0, 3.0], "softmax", 0.2, 0, 1)
    assert cold[2] > p[2]


def test_deterministic_strategy_always_takes_the_best():
    w = build(2, "deep")
    control.command(w, "strategy", strategy="max")
    engine.advance(w, START + DAY)
    assert all(v.stats["best"] == v.stats["decisions"] > 0 for v in w.vits.values())


def test_appetite_for_company_is_bounded_and_falling():
    xs = [appetite(s) for s in range(0, 101, 5)]
    assert xs == sorted(xs, reverse=True) and 0 < min(xs) and max(xs) < 1.2


# -- personality and money change choices ----------------------------------------------------------
def score_of(w, v, act, **changes):
    m = Moment(w, v)
    return next(utility.score(w, v, m, o)[0] for o in available(w, v, m, []) if o.a.id == act)


def test_personality_moves_the_score_in_the_expected_direction(world):
    w = world
    engine.advance(w, at(1, 15))
    v = ready(w, "vit.ines")
    before = score_of(w, v, "ler")
    control.set_traits(w, "vit.ines", {"openness": 1.0, "extraversion": 0.0})
    after = score_of(w, v, "ler")
    control.set_traits(w, "vit.ines", {"openness": 0.0, "extraversion": 1.0})
    assert score_of(w, v, "ler") < before < after


def test_money_changes_choices(world):
    """The same meal out weighs more for whoever is short of money."""
    w = world
    engine.advance(w, at(1, 12.5))
    v = ready(w, "vit.raul")
    v.needs[V.HUNGER] = 40.0
    rich = score_of(w, v, "comer_fora")
    for account in (v.id, v.home):
        spare = w.ledger.balance(account) - (400 if account == v.id else 0)
        if spare > 0:
            w.ledger.post(w.time, account, "ext.teste", spare, "teste")
    assert score_of(w, v, "comer_fora") < rich - 0.3


def test_objects_change_daily_life():
    """Same people, same seed: better beds give more energy per hour slept."""
    def upgrade(w):
        for t in w.houses["casa.prado"].things:
            if t.type == "cama_basica":
                t.type = "cama_premium"
    def recovery(w):
        nights = [n for vid in w.houses["casa.prado"].members for n in w.vits[vid].stats["nights"]]
        return sum(n[3] for n in nights) / len(nights)
    assert recovery(simulate(0, "deep", 5, tweak=upgrade)) > recovery(simulate(0, "deep", 5)) + 0.05


# -- the player ---------------------------------------------------------------------------------------
def test_directed_person_only_follows_orders():
    w = build(0, "deep")
    control.command(w, "autonomy", autonomy="directed", vit="vit.ines")
    v = w.vits["vit.ines"]
    engine.advance(w, at(1, 9))
    assert w.acts[v.act].key in ("a_toa", "usar_banheiro", "esperar") or w.acts[v.act].info.get("ordem")
    control.command(w, "order", vit="vit.ines", act="ler")
    engine.advance(w, w.time + 6)
    assert w.acts[v.act].key == "ler"
    assert [e["by"] for e in v.log if e["kind"] == "decisao" and e["act"] == "ler"] == ["jogador"]


def test_body_overrides_directed_control_in_an_emergency():
    w = build(0, "deep")
    control.command(w, "autonomy", autonomy="directed", vit="vit.ines")
    engine.advance(w, START + 2 * DAY)
    v = w.vits["vit.ines"]
    assert v.stats["n"].get("dormir", 0) >= 1 and v.stats["n"].get("usar_banheiro", 0) >= 2
    assert engine.problems(w) == []


def test_impossible_order_is_reported_not_simulated():
    w = build(0, "deep")
    control.command(w, "autonomy", autonomy="directed", vit="vit.ines")
    engine.advance(w, at(1, 9))
    control.command(w, "order", vit="vit.ines", act="votar")
    engine.advance(w, w.time + 20)
    assert w.alerts and w.alerts[-1]["kind"] == "recusa" and w.alerts[-1]["vit"] == "vit.ines"
    assert not w.vits["vit.ines"].queue


def test_hybrid_asks_only_about_big_decisions():
    w = build(1, "deep")
    control.command(w, "autonomy", autonomy="hybrid", vit="vit.ines")
    asked = []
    while w.time < START + 7 * DAY:
        if engine.advance(w, START + 7 * DAY):
            break
        p = w.pending
        asked.append(p)
        assert p["vit"] == "vit.ines" and len(p["options"]) >= 2 and not p["options"][0]["blocked"] or p["kind"] == "cena"
        control.command(w, "answer")
    assert asked and w.vits["vit.ines"].stats["decisions"] + len(asked) > 60
    assert {p["kind"] for p in asked} <= {"cena", "maior", "voto"}


def test_the_player_choice_is_what_happens():
    w = build(1, "deep")
    control.command(w, "autonomy", autonomy="hybrid", vit="vit.ines")
    while not (w.pending and w.pending["kind"] == "voto"):
        if engine.advance(w, START + 8 * DAY):
            pytest.skip("Inês não foi votar nesta semente")
        if w.pending["kind"] != "voto":
            control.command(w, "answer")
    control.command(w, "answer", option="adiamento")
    assert w.vits["vit.ines"].voted == "adiamento" and w.politics["votes"]["adiamento"] >= 1


@settings(max_examples=8, deadline=None)
@given(st.integers(0, 10_000))
def test_first_morning_is_never_stuck(seed):
    w = build(seed, "deep", trace=0)
    engine.advance(w, at(1, 13))
    assert engine.problems(w) == []
    assert sum(v.stats["decisions"] for v in w.vits.values()) > 100


def test_cached_world_is_reused():
    assert cached(0, "deep", 9) is cached(0, "deep", 9)
