"""Eva's dossier and addendum (V0.4), experimental. Mechanisms and limits, numbered as in the dossier (EVA-01 to EVA-20).

EVA-02, 07, 08, 10, 12 and 14 already had tests in ``test_v04`` and ``test_v031``; EVA-15 is the laboratory.

No test here asks for a couple, a refusal or a success: only that each of them stays possible, that one
does not bring the other along, and that what is hypothetical stays inside named scenarios.
"""
import json
from pathlib import Path

import pytest

from vits import vocab as V
from vits.experiments import eva_v04 as lab
from vits.psychology.memory import remember
from vits.simulation import engine, snapshot
from vits.simulation.scenario import build
from vits.story import acts, carry, clocks, moves, overlay, plastic, pursuit, secrets, standing, terms as T
from vits.story.state import tie

R = "v03:V31-P+V4-R"
EVA, BEATRIZ, OTAVIO, CELIA, LUCA, NILO, SOL = (f"vit.{x}" for x in ("eva", "beatriz", "otavio", "celia", "luca", "nilo", "sol"))
LAB = f"v03:{lab.ARMS['DILEMA']}"


def fresh(scenario=R, seed=0, **over):
    return build(seed, "deep", scenario, overrides=over, trace=0)


def heard(w, a, b, n=6, val=0.7, act="conversar", regard=0.8):
    """b is somebody a looks up to, and they had ``n`` hours together today."""
    r = w.vits[a].bond(b)
    r[V.ADMIRATION] = r[V.RESPECT] = regard
    for _ in range(n):
        remember(w, w.vits[a], "Uma conversa em que me levaram a sério.", val, 0.5, [b], ["amizade"], act)


def test_off_by_default_and_silent():
    w = fresh("v03")
    engine.run_days(w, 2)
    assert w.p.carry_layer == 0 and "worth" not in w.story and carry.motive(w, w.vits[EVA]) == ()


# -- EVA-01, EVA-03: being heard and being admired are not attraction ----------------------------------------------------------------------------
@pytest.mark.parametrize("a, b", [(EVA, BEATRIZ), (LUCA, BEATRIZ), (NILO, OTAVIO)])
def test_being_heard_leaves_confidence_and_no_attraction(a, b):
    w = fresh()
    heard(w, a, b)
    pull = w.vits[a].rel_to(b)[V.ATTRACTION], w.vits[b].rel_to(a)[V.ATTRACTION]
    carry.daily(w)
    assert carry.of(w, a) > 0 and w.story["worth"][a]["from"][b] > 0
    assert (w.vits[a].rel_to(b)[V.ATTRACTION], w.vits[b].rel_to(a)[V.ATTRACTION]) == pull


def test_the_mechanism_names_nobody():
    text = Path(carry.__file__).read_text(encoding="utf8")
    assert "vit." not in text.replace("w.vits", "") and "ATTRACTION" not in text


def test_a_stranger_a_romantic_hour_and_a_minor_give_nothing():
    w = fresh()
    heard(w, EVA, BEATRIZ, regard=0.05)
    heard(w, LUCA, OTAVIO, act="flertar")
    heard(w, SOL, BEATRIZ)
    carry.daily(w)
    assert carry.of(w, EVA) == 0 and carry.of(w, LUCA) == 0 and SOL not in w.story["worth"]


def test_criticism_takes_confidence_away_and_time_fades_it():
    w = fresh()
    heard(w, EVA, BEATRIZ)
    carry.daily(w)
    top = carry.of(w, EVA)
    w.vits[EVA].memories = []
    carry.daily(w)
    calm = carry.of(w, EVA)
    heard(w, EVA, BEATRIZ, val=-0.7)
    carry.daily(w)
    assert 0 <= carry.of(w, EVA) < calm < top


# -- EVA-04, EVA-05, EVA-06: feelings, limits and more than one person -----------------------------------------------------------------------------------
@pytest.mark.parametrize("who", [BEATRIZ, OTAVIO])
def test_after_a_limit_there_is_no_reason_to_insist(who):
    w = fresh(LAB)
    r = w.vits[EVA].bond(who)
    r[V.ATTRACTION], r[V.FAMILIARITY] = 0.7, 0.6
    pursuit.limit(w, EVA, who)
    assert pursuit.resting(w, EVA, who) and who not in clocks.prospects(w, w.vits[EVA])
    assert not tie(w, EVA, who)


def test_a_step_back_after_closeness_is_no_punishment_and_no_promise():
    w = fresh(LAB)
    r = w.vits[EVA].bond(OTAVIO)
    r[V.ATTRACTION], r[V.TRUST], r[V.RESENTMENT] = 0.7, 0.4, 0.0
    moves.boundary(w, EVA, OTAVIO, 20, "Otávio recuou")
    assert (r[V.ATTRACTION], r[V.TRUST], r[V.RESENTMENT]) == (0.7, 0.4, 0.0)          # she still feels what she felt
    t = tie(w, EVA, OTAVIO)
    assert t is None or t["kind"] not in T.COUPLE


def test_two_interests_live_side_by_side():
    w = fresh(LAB)
    for o in (OTAVIO, NILO):
        r = w.vits[EVA].bond(o)
        r[V.ATTRACTION], r[V.FAMILIARITY] = 0.6, 0.6
    assert {OTAVIO, NILO} <= set(clocks.prospects(w, w.vits[EVA]))
    pursuit.limit(w, EVA, OTAVIO)
    assert w.vits[EVA].rel_to(NILO)[V.ATTRACTION] == 0.6 and NILO in clocks.prospects(w, w.vits[EVA])


def test_a_limit_is_credited_to_who_asked_for_it():
    w = fresh(LAB)
    moves.boundary(w, EVA, OTAVIO, 20, "Otávio recuou")
    e = [x for x in w.story["log"] if x["kind"] == "limite"][-1]
    assert acts.entry(e) == [("boundary", OTAVIO, EVA)]
    assert w.story["wait"][f"{EVA}>{OTAVIO}"] > w.time and f"{OTAVIO}>{EVA}" not in w.story["wait"]


# -- EVA-09, EVA-16, EVA-17: work, prestige and debt ----------------------------------------------------------------------------
def test_confidence_is_one_more_reason_for_ones_own_work():
    w = fresh()
    assert carry.motive(w, w.vits[EVA]) == ()
    for _ in range(6):
        heard(w, EVA, BEATRIZ)
        carry.daily(w)
    assert carry.of(w, EVA) <= carry.SHARE                                      # one person is never the whole mirror
    (part, label, value), = carry.motive(w, w.vits[EVA])
    assert part == "context" and value > 0 and "Beatriz" not in label


def test_no_door_opens_without_somebody_who_already_respects_the_work():
    w = fresh()
    for x in w.vits.values():
        if EVA in x.rel:
            x.rel[EVA][V.RESPECT] = x.rel[EVA][V.ADMIRATION] = 0.0
    before = w.ledger.balance(EVA)
    carry.progressed(w, w.vits[EVA], 0.4, 0.6)
    assert [e["kind"] for e in w.story["log"]][-1] == "sem_porta" and w.ledger.balance(EVA) == before


def test_a_door_can_be_accepted_or_refused_and_money_adds_up():
    seen = set()
    for seed in range(24):
        w = fresh(seed=seed)
        for o in (BEATRIZ, OTAVIO, CELIA):
            r = w.vits[o].bond(EVA)
            r[V.RESPECT] = r[V.ADMIRATION] = 0.9
        carry.progressed(w, w.vits[EVA], 0.4, 0.6)
        e = [x for x in w.story["log"] if x["kind"] in ("porta", "sem_porta")][-1]
        seen.add(e.get("accepted", "nenhuma"))
        assert e["cause"]
        assert w.vits[EVA].rel_to(e["who"][-1])[V.ATTRACTION] == fresh(seed=seed).vits[EVA].rel_to(e["who"][-1])[V.ATTRACTION]
        assert engine.problems(w) == []
    assert {True, False} <= seen


@pytest.mark.parametrize("seed", range(6))
def test_charm_opens_no_door(seed):
    """What the other feels for her as a woman changes nothing in who offers work, or in the terms."""
    out = []
    for pull in (0.0, 0.9):
        w = fresh(seed=seed)
        for o in (BEATRIZ, OTAVIO, CELIA):
            r = w.vits[o].bond(EVA)
            r[V.RESPECT] = r[V.ADMIRATION] = 0.6
            r[V.ATTRACTION] = pull
        carry.progressed(w, w.vits[EVA], 0.4, 0.6)
        e = w.story["log"][-1]
        out.append((e["kind"], e["who"], e.get("accepted"), e.get("strings"), e.get("amount")))
    assert out[0] == out[1]


def test_an_opportunity_is_never_a_reason_to_say_yes_to_love():
    w = fresh(LAB)
    standing.benefit(w, OTAVIO, EVA, 9000, "oportunidade", 0.8)
    assert standing.owes(w, EVA, OTAVIO) > 0
    for act in ("beijar", "flertar", "convidar_jantar", "noite_juntos"):
        a = w.content.actions[act]
        assert all(z <= 0 for _, z in standing.answer(w, w.vits[EVA], w.vits[OTAVIO], a)) or not a.adult


def test_prestige_makes_nobody_attractive():
    w = fresh(LAB)
    people = [v for v in w.vits.values() if v.adult and v.id != OTAVIO]
    before = {v.id: plastic.taste(w, v.id, OTAVIO) for v in people}
    low = standing.prestige(w, OTAVIO)
    for v in people:
        r = v.bond(OTAVIO)
        r[V.ADMIRATION] = r[V.RESPECT] = 1.0
        r[V.FAMILIARITY] = 0.5
    assert standing.prestige(w, OTAVIO) > low
    assert {v.id: plastic.taste(w, v.id, OTAVIO) for v in people} == before
    assert standing.glamour(w, w.vits[EVA]) == 0


# -- EVA-11: a conflict of values --------------------------------------------------------------------------------------
def test_learning_of_a_harm_wears_admiration_and_leaves_attraction_alone():
    w = fresh(LAB)
    r = w.vits[EVA].bond(BEATRIZ)
    r[V.ADMIRATION], r[V.RESPECT], r[V.TRUST], r[V.ATTRACTION] = 0.8, 0.7, 0.6, 0.5
    before = list(r)
    secrets.learn(w, EVA, "lote.beatriz", 0.95, "prova")
    assert r[V.ADMIRATION] < before[V.ADMIRATION] and r[V.TRUST] < before[V.TRUST] and r[V.RESPECT] < before[V.RESPECT]
    assert r[V.ADMIRATION] > 0.35                                                      # gradual, not a switch
    assert r[V.ATTRACTION] == before[V.ATTRACTION]
    e = [x for x in w.story["log"] if x["kind"] == "revisao"][-1]
    assert e["who"] == [EVA, BEATRIZ] and "Célia" in e["cause"]


def test_the_same_news_weighs_differently_on_different_people():
    w, fall = fresh(LAB), {}
    for vid in (EVA, OTAVIO, LUCA, CELIA):
        r = w.vits[vid].bond(BEATRIZ)
        r[V.ADMIRATION], r[V.RESPECT], r[V.AFFECTION] = 0.7, 0.7, 0.2
        fall[vid] = carry.revise(w, w.vits[vid], BEATRIZ, 0.6, "soube")
    assert fall[EVA] == max(fall.values()) and len({round(z, 4) for z in fall.values()}) == 4


# -- EVA-19: sixty days apart ------------------------------------------------------------------------------------------------
def test_confidence_does_not_freeze():
    w = fresh()
    heard(w, EVA, BEATRIZ)
    carry.daily(w)
    top = carry.of(w, EVA)
    w.vits[EVA].memories = []
    for _ in range(60):
        carry.daily(w)
    assert 0 < carry.of(w, EVA) < 0.5 * top


# -- what stays hypothetical ----------------------------------------------------------------------------------------------
def test_the_lab_writes_no_memory_no_scene_and_no_attraction():
    start = overlay.catalogue()["P4-ENCANTO"]                                   # the only written starting point, and it says so
    assert not any("attraction" in b for b in start["bond"]) and set(start) & {"memory", "tie", "person"} == set()
    for b in ("V4-R", "P4-MOSTRA", "P4-LOTE", "P4-MENTORIA"):
        x = overlay.catalogue()[b]
        assert not {"bond", "memory", "tie", "drop_tie", "person", "manner", "awakening", "orientation"} & set(x)
    plain = overlay.compose(("V4-E",))
    assert "lote.beatriz" not in plain.story.facts and not any(c["fact"] == "lote.beatriz" for c in plain.story.clues)
    assert not any(k.startswith("p4.") for k in plain.story.chances)


# -- EVA-13, EVA-18, EVA-20: the whole laboratory -------------------------------------------------------------------------
def test_a_whole_life_in_the_lab_repeats_and_survives_saving():
    a = build(5, "deep", LAB, trace=0)
    met = {v.id: sum(x[1] for x in v.met.values()) for v in a.vits.values()}
    two = (a.vits[BEATRIZ].met.get(OTAVIO) or (0, 0))[1]
    engine.run_days(a, 8)
    assert engine.problems(a) == []
    assert a.vits[BEATRIZ].met[OTAVIO][1] > two                                            # they have a life without her
    now = {v.id: sum(x[1] for x in v.met.values()) for v in a.vits.values()}
    told = sum(e["kind"] == "contato" for e in a.story["log"])
    assert sum(now.values()) - sum(met.values()) > told                                    # ordinary talk is counted too
    b = build(5, "deep", LAB, trace=0)
    engine.run_days(b, 4)
    b, notes = snapshot.load(json.loads(snapshot.to_json(b)))
    engine.run_days(b, 4)
    assert notes == [] and snapshot.digest(a) == snapshot.digest(b)


def test_watching_eva_does_not_change_her_life():
    a = build(5, "deep", LAB, trace=0)
    b = build(5, "deep", LAB, trace=1)
    b.focus = EVA
    engine.run_days(a, 3)
    engine.run_days(b, 3)
    assert {v: x.rel for v, x in a.vits.items()} == {v: x.rel for v, x in b.vits.items()}
