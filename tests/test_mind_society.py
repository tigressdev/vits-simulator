"""Memory, knowledge, directed bonds, consent, communities, politics and the roof game."""
import copy
import itertools
import math
from concurrent.futures import ProcessPoolExecutor

import pytest
from conftest import DAY, START, behaviour, cached, content_copy, simulate
from hypothesis import given, settings, strategies as st

from vits import vocab as V
from vits.behavior import activities
from vits.psychology import development, drives, emotions, memory, selfimage, traits
from vits.simulation import control, engine
from vits.simulation.clock import at
from vits.simulation.linalg import check_correlation
from vits.simulation.rng import RngHub
from vits.simulation.scenario import build
from vits.society import cooperation as coop, encounters, institutions, politics, relations


# -- memory and knowledge ----------------------------------------------------------------------
def test_nobody_knows_without_a_source():
    """Each piece of knowledge came from living it, seeing it, hearing it or the news."""
    w = simulate(3, "deep", 14, trace=0)
    learned = 0
    for v in w.vits.values():
        for fid, k in v.knows.items():
            f = w.fact(fid)
            assert k["how"] in ("origem", "testemunha", "contaram", "público", "descoberta própria"), k
            if k["how"] == "origem" and "breach" not in f:
                assert v.id in f["known_by"]
            if k["how"] == "contaram":
                learned += 1
                assert k["from"] in w.vits and fid in w.vits[k["from"]].knows and k["conf"] < 1
            if k["how"] == "público":
                assert fid in w.public and k["t"] >= w.public[fid]
    assert learned > 0


def test_secrets_stay_out_of_sight_until_told():
    w = build(0, "deep")
    fid = max(w.content.facts, key=lambda f: (w.content.facts[f]["secrecy"], f))
    insiders = sorted(w.content.facts[fid]["known_by"])
    assert memory.known_by(w, fid) == insiders and len(insiders) <= 3
    other = next(v for v in w.vits.values() if v.id not in insiders and v.age > 20)
    before = {v.id: dict(v.knows) for v in w.vits.values()}
    encounters.tell(w, w.vits[insiders[0]], other, fid)
    assert memory.known_by(w, fid) == sorted([*insiders, other.id])
    for v in w.vits.values():
        if v.id not in (insiders[0], other.id):
            assert v.knows == before[v.id]


def test_two_people_may_remember_the_same_meeting_differently():
    w = simulate(0, "deep", 9, trace=0)
    split = 0
    for e in w.chronicle:
        q = list(e.get("detail", {}).get("q", {}).values())
        split += len(q) == 2 and q[0] * q[1] < 0
    assert split > 10


def test_forgetting_is_slow_for_what_matters():
    p = cached(0, "deep", 9).p
    small = {"imp": 0.2, "last": 0, "n": 0}
    big = {"imp": 0.9, "last": 0, "n": 0}
    for m in (small, big):
        xs = [memory.salience(m, d, p) for d in range(1, 400, 7)]
        assert xs == sorted(xs, reverse=True) and 0 < min(xs) and max(xs) <= 1
    assert memory.salience(big, 200, p) > 2 * memory.salience(small, 200, p)
    assert memory.salience(dict(small, n=6), 60, p) > memory.salience(small, 60, p)


def test_memories_change_later_scores():
    """A bad afternoon with someone makes the next invitation less likely, and a good one more."""
    from vits.behavior import deciding
    w = build(0, "deep")
    engine.advance(w, at(1, 18.5))
    v = w.vits["vit.ines"]
    activities.interrupt(w, v, "teste")
    def score():
        got = [o["score"] for o in deciding.menu(w, v)["options"] if o["target"] == "vit.davi" and o["act"] in ("conversar", "telefonar")]
        return max(got)
    base = score()
    memory.remember(w, v, "Davi riu do meu violino.", -0.9, 0.9, ["vit.davi"])
    bad = score()
    v.memories.pop()
    v._cache.recall = None
    memory.remember(w, v, "Davi levou o violino pela escada.", 0.9, 0.9, ["vit.davi"])
    assert bad < base < score()


def test_lite_keeps_only_landmarks(lite, deep):
    def lived(w):
        return [m for v in w.vits.values() for m in v.memories if m["src"] != "autoral"]
    assert all(m["imp"] >= 0.55 for m in lived(lite))
    assert len(lived(deep)) > 3 * len(lived(lite))


def test_memory_capacity_keeps_the_important_ones():
    w = build(0, "deep")
    v = w.vits["vit.ines"]
    vital = memory.remember(w, v, "O dia do incêndio.", -0.9, 1.0)
    for i in range(120):
        memory.remember(w, v, f"Bobagem {i}", 0.1, 0.1)
    assert len(v.memories) <= memory.LIMIT and vital in v.memories


# -- personality, drives, states --------------------------------------------------------------------
def test_trait_correlations_form_a_valid_matrix():
    c = traits.make_copula(cached(0, "deep", 9).content)
    assert check_correlation(c.matrix) == [] and not c.repaired


def test_facets_stay_in_range():
    for bits in itertools.product((0.0, 1.0), repeat=9):
        assert all(-1e-9 <= x <= 1 + 1e-9 for x in traits.facets(bits).values())


def test_drives_compete_and_get_tired():
    w = build(0, "deep")
    v = w.vits["vit.ines"]
    v.satiation = [0.0] * 17
    a = drives.push(v, w.time, w.p, True)
    assert sum(a) == pytest.approx(w.p.drive_weight)
    i = max(range(17), key=a.__getitem__)
    drives.satisfy(v, w.time, w.p, ((i, 1.0),), 1.0)
    b = drives.push(v, w.time, w.p, True)
    assert b[i] < a[i] and all(b[k] >= a[k] for k in range(17) if k != i)
    later = drives.push(v, w.time + 30 * DAY, w.p, True)
    assert later[i] == pytest.approx(a[i], rel=1e-3)


@settings(max_examples=40, deadline=None)
@given(st.lists(st.tuples(st.sampled_from(V.EMOTIONS), st.floats(-3, 3)), max_size=25))
def test_states_are_bounded_and_return_to_rest(events):
    w = cached(0, "deep", 1)
    v = copy.copy(w.vits["vit.bia"])
    v.emotions, v.emo_t = list(v.emotions), w.time
    for k, x in events:
        emotions.feel(w, v, {k: x})
    assert all(0 <= x <= 1 for x in v.emotions)
    assert emotions.at(v, w.time + 200 * DAY) == pytest.approx(v._cache.baseline, abs=1e-3)


def test_change_is_gradual_and_capped():
    w = build(0, "deep")
    v = w.vits["vit.ines"]
    development.shift_traits(w, v, {"openness": 1.0}, 0.9)
    assert 0 < v.traits[0] - v.traits0[0] < 0.05
    for _ in range(400):
        development.shift_traits(w, v, {"openness": 1.0}, 1.0)
    assert v.traits[0] - v.traits0[0] <= w.p.trait_drift_cap + 1e-9


def test_same_crisis_teaches_different_lessons():
    lessons = {}
    for seed in range(12):
        w = build(seed, "deep", trace=0)
        for v in w.vits.values():
            if v.age < 18:
                lessons.setdefault(v.id, []).append(development.interpret_crisis(w, v, "Faltou dinheiro."))
    flat = [x for xs in lessons.values() for x in xs]
    assert set(flat) == set(development.LESSONS)
    top = {vid: max(set(xs), key=xs.count) for vid, xs in lessons.items()}
    assert len(set(top.values())) >= 2  # temperament and example matter, not only chance


def test_belief_conduct_and_reputation_can_disagree(deep):
    gaps = [abs(a - b) for v in deep.vits.values() for a, b in zip(v.self_image, v.behaviour)]
    assert max(gaps) > 0.2
    seen, n = selfimage.public(deep, "vit.raul")
    assert n > 0 and max(abs(a - b) for a, b in zip(seen, deep.vits["vit.raul"].self_image)) > 0.05


# -- bonds ----------------------------------------------------------------------------------------------
def test_bonds_are_directed():
    w = build(0, "deep")
    a, b = w.vits["vit.ines"], w.vits["vit.davi"]
    before = list(b.rel_to(a.id))
    relations.change(w, a, b.id, ((V.TRUST, 0.5), (V.RESENTMENT, 0.4)), 0.3)
    assert list(b.rel_to(a.id)) == before and a.rel_to(b.id)[V.RESENTMENT] > 0
    differ = sum(v.rel[o] != w.vits[o].rel.get(v.id) for v in w.vits.values() for o in v.rel)
    assert differ > 100


def test_reading_a_stranger_creates_no_bond():
    w = build(0, "deep")
    v = w.vits["vit.ines"]
    stranger = next(x for x in w.vits if x not in v.rel and x != v.id)
    v.rel_to(stranger)
    assert stranger not in v.rel


@pytest.mark.parametrize("seed", [0, 5])
def test_romance_only_between_unrelated_adults(seed):
    w = simulate(seed, "deep", 14, trace=0)
    romantic = [e for e in w.chronicle if e.get("detail", {}).get("act") in ("flertar", "sair_juntos", "propor_acordo")]
    for e in romantic:
        a, b = (w.vits[x] for x in e["vits"])
        assert a.adult and b.adult and relations.can_romance(w, a, b)
    for v in w.vits.values():
        for o, r in v.rel.items():
            if r[V.ATTRACTION] > 0:
                assert v.adult and w.vits[o].adult
    for g in w.agreements:
        assert w.vits[g["a"]].adult and w.vits[g["b"]].adult


def test_attraction_does_not_imply_consent():
    w = build(0, "deep")
    engine.advance(w, at(1, 19))
    a, b = w.vits["vit.ines"], w.vits["vit.davi"]
    act = w.content.actions["flertar"]
    a.bond(b.id)[V.ATTRACTION] = 1.0
    b.bond(a.id)[:] = [-0.8, -0.8, 0.0, 0.0, 0.0, 0.9, 0.6]
    assert encounters.respond(w, b, a, act)["p"] < 0.05
    child = w.vits["vit.lua"]
    assert encounters.respond(w, child, a, act)["p"] == 0.0


def test_broken_agreement_is_known_only_by_who_was_there():
    w = build(0, "deep")
    raul, vera = w.vits["vit.raul"], w.vits["vit.vera"]
    spouse = relations.partner(w, raul.id)
    assert spouse == "vit.yara"
    relations.record_breach(w, raul, vera.id, [w.vits["vit.celia"]])
    fid = next(iter(w.facts))
    assert memory.known_by(w, fid) == sorted(["vit.raul", "vit.vera", "vit.celia"])
    trust = w.vits[spouse].rel_to(raul.id)[V.TRUST]
    encounters.tell(w, w.vits["vit.celia"], w.vits[spouse], fid)
    assert w.vits[spouse].rel_to(raul.id)[V.TRUST] < trust - 0.1


# -- labels and communities -------------------------------------------------------------------------------
def test_religion_labels_do_not_change_behaviour():
    """Swap the names, creeds and rites of two communities: nobody acts differently."""
    c = content_copy()
    a, b = c.institutions["inst.sino"], c.institutions["inst.mare"]
    a["name"], b["name"] = b["name"], a["name"]
    a["creed"], b["creed"] = b["creed"], a["creed"]
    a["rite"]["label"], b["rite"]["label"] = b["rite"]["label"], a["rite"]["label"]
    assert behaviour(simulate(3, "deep", 7.5, content=c, trace=0)) == behaviour(simulate(3, "deep", 7.5, trace=0))


def test_names_do_not_change_behaviour():
    """In version 0.1 the random stream used the name: renaming someone changed their life."""
    c = content_copy()
    c.vits["vit.ines"]["name"], c.vits["vit.davi"]["name"] = "Zulmira", "Aarão"
    c.houses["casa.prado"]["name"] = "Outros"
    assert behaviour(simulate(1, "deep", 4, content=c, trace=0)) == behaviour(simulate(1, "deep", 4, trace=0))


def test_equal_communities_are_treated_equally():
    """Counterfactual: same features and calendar under another identity gives the same invitations."""
    c = content_copy()
    twin = dict(c.institutions["inst.sino"], id="inst.mare", name="Outra")
    c.institutions["inst.mare"] = twin
    w = build(0, "deep", content=c)
    pulls = {}
    for v in w.vits.values():
        for a in v.appointments:
            if a["kind"] == "ritual" and a["label"] == twin["rite"]["label"]:
                pulls[v.id] = a["pull"]
    f = {v.id: v.faith for v in w.vits.values()}
    for vid, pull in pulls.items():
        want = -0.9 + 3.4 * f[vid]["practice"] + 0.7 * f[vid]["conviction"]
        assert pull == pytest.approx(want, abs=1e-3)
    assert {f[v]["community"] for v in pulls} == {"inst.sino", "inst.mare"}


def test_faith_dimensions_are_independent():
    people = cached(0, "deep", 9).vits.values()
    members = [v.faith for v in people if v.faith["community"] and v.age >= 14]
    assert any(f["conviction"] > 0.6 and f["practice"] < 0.5 for f in members) or any(f["practice"] > 0.6 and f["conviction"] < 0.5 for f in members)
    assert any(not v.faith["community"] for v in people)
    assert {"community", "conviction", "practice", "authority", "tolerance"} <= set(members[0])


def test_mutual_aid_reaches_a_household_in_trouble():
    w = build(0, "deep")
    house = w.houses["casa.valenca"]
    member = next(v for v in w.vits.values() if v.home == house.id and v.faith["community"])
    cid, house.crisis_days = member.faith["community"], 5
    w.ledger.post(w.time, "ext.teste", cid, 5000, "teste")
    before = w.ledger.balance(house.id)
    institutions.aid(w, cid, w.content.institutions[cid], [member])
    assert w.ledger.balance(house.id) > before and w.ledger.problems() == []


# -- politics -------------------------------------------------------------------------------------------------
def voters(w):
    return [v for v in w.vits.values() if v.politics]


def test_preference_is_the_sum_of_named_parts(deep):
    for v in voters(deep):
        pref = politics.preference(deep, v)
        assert set(pref) == set(politics.OPTIONS)
        for x in pref.values():
            assert x["u"] == pytest.approx(sum(x["parts"].values())) and set(x["parts"]) == {"material", "values", "information", "social"}


def test_proposals_are_mirrored_in_values():
    """No side starts with a built-in advantage: weights of the two proposals are symmetric."""
    o = cached(0, "deep", 9).content.options
    a, b = o["cooperativa"], o["concessao"]
    assert {k: -v for k, v in a["values"].items()} == b["values"]
    assert sum(abs(x) for x in a["drives"].values()) == pytest.approx(sum(abs(x) for x in b["drives"].values()))


def test_mirrored_citizens_vote_mirrored():
    """Flip everybody's attitudes: values, the only ideological term, flip exactly."""
    w = build(0, "deep")
    v = w.vits["vit.ines"]
    for d in V.DRIVE_IX.values():
        v.drives[d] = 0.35
    x = politics.preference(w, v)
    for k in ("property", "distribution"):
        v.politics[k] *= -1
    y = politics.preference(w, v)
    assert x["cooperativa"]["parts"]["values"] == pytest.approx(y["concessao"]["parts"]["values"])


def _vote(seed):
    p = simulate(seed, "deep", 7.6, trace=0).politics
    return p["result"], sum(p["votes"].values()), p["eligible"], p["turnout"]


def test_more_than_one_proposal_can_win():
    with ProcessPoolExecutor(6) as pool:
        runs = list(pool.map(_vote, range(10)))
    for _, votes, eligible, turnout in runs:
        assert votes <= eligible == 25 and 0.4 < turnout <= 1
    assert {"cooperativa", "concessao"} <= {r[0] for r in runs}


def test_tie_postpones_and_calls_a_second_vote():
    w = simulate(0, "deep", 6.1)
    politics.open_vote(w)
    w.politics.update(votes={"cooperativa": 7, "concessao": 7, "adiamento": 1}, eligible=25)
    politics.close_vote(w)
    assert w.politics["result"] == "adiamento" and w.politics["round"] == 2 and w.politics["state"] == "campanha"
    assert w.politics["vote_day"] == 7 + w.content.politics["calendar"]["retry_days"]


def test_consequences_of_each_result_are_different_and_last():
    fees = {}
    for option in politics.OPTIONS[:2]:
        w = build(0, "deep")
        politics.enact(w, option)
        engine.run_days(w, 6)
        fees[option] = (w.politics["fee"], w.politics["stall_rent"], w.politics["regime"])
    assert fees["cooperativa"][0] < fees["concessao"][0] and fees["concessao"][1] > 0 == fees["cooperativa"][1]


def test_influence_is_bounded_and_follows_trust():
    w = build(0, "deep")
    s, x = w.vits["vit.davi"], w.vits["vit.eva"]
    for trust, name in ((0.95, "alta"), (-0.9, "baixa")):
        x.stance = [0.0, 0.0, 0.0]
        x.bond(s.id)[V.TRUST] = trust
        politics.persuade(w, s, x, 0.5, 1.0)
        if name == "alta":
            strong = list(x.stance)
    assert sum(map(abs, strong)) > sum(map(abs, x.stance))
    for _ in range(500):
        politics.persuade(w, s, x, 1.0, 1.0)
    assert all(abs(z) <= 1.2 for z in x.stance)


def test_only_adults_vote():
    w = simulate(2, "deep", 7.6, trace=0)
    assert all(not v.voted for v in w.vits.values() if v.age < 18)


# -- the roof game --------------------------------------------------------------------------------------------------
def test_roof_game_is_a_dilemma_with_known_equilibrium():
    g = coop.RoofGame()
    assert g.dilemma
    assert coop.nash_pure(g, 0.5) == [(0,) * g.n]           # nobody works...
    assert coop.optimum_workers(g, 0.5) == g.n               # ...although everybody working is best
    pairs = set(map(sum, coop.nash_pure(g, 0.5, threshold=3)))
    assert 0 in pairs                                        # the step version keeps the trap of inaction


def test_cheap_work_removes_the_dilemma():
    g = coop.RoofGame(cost=0.1)
    assert not g.dilemma and coop.nash_pure(g, 0.2) == [(1,) * g.n]


def test_policies_behave_as_named():
    g = coop.RoofGame()
    def rate(policy, seed=1):
        return coop.play(g, [coop.Neighbour(policy) for _ in range(g.n)], 40, RngHub(seed))["cooperation"]
    assert rate("sempre") == 1.0 and rate("nunca") == 0.0
    assert 0 < rate("personalidade") < 1
    mixed = [coop.Neighbour("condicional")] * 2 + [coop.Neighbour("nunca")] * 4
    assert coop.play(g, mixed, 40, RngHub(1))["cooperation"] < 0.1  # conditional cooperators are not exploited for long


def test_roof_game_is_reproducible():
    g = coop.RoofGame()
    a, b = (coop.play(g, [coop.Neighbour("personalidade") for _ in range(6)], 30, RngHub(4)) for _ in range(2))
    assert a == b


# -- the player cannot cross the same lines ------------------------------------------------------------------------------
def test_laboratory_respects_age_rules():
    w = build(0, "deep")
    with pytest.raises(control.CommandError, match="Menores"):
        control.command(w, "drives", vit="vit.nina" if w.vits["vit.nina"].age < 18 else "vit.lua", drives={"romance": 0.3})
    assert START == w.time and math.isfinite(w.p.drive_weight)
