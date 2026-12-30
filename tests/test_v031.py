"""V0.3.1, experimental: learned attraction, ambition without suppression, roles in memories, money and prestige.

Everything is off by default. These tests cover the mechanisms, never which couple should happen.
"""
import json

import pytest

from vits import vocab as V
from vits.experiments import plasticity_lab as lab
from vits.psychology import drives, memory
from vits.simulation import engine, snapshot
from vits.simulation.scenario import build
from vits.story import acts, bonds, echo, moves, overlay, plastic, standing
from vits.story.state import ensure

ALL = "v03:V31-P+V31-N+V31-M+V31-S"
EVA, IRIS, RAUL, OTAVIO, NILO, TOMAS, CAUE, ROSA, BEATRIZ = (f"vit.{x}" for x in ("eva", "iris", "raul", "otavio", "nilo", "tomas", "caue", "rosa", "beatriz"))
FLAGS = ("plastic_attraction", "drive_independence", "memory_roles", "status_layer")


@pytest.fixture(scope="module")
def lived():
    w = build(3, "deep", ALL)
    engine.run_days(w, 8)
    return w


# -- off means off ------------------------------------------------------------------------------------------
def test_every_switch_is_off_by_default():
    w = build(0, "deep", "v03")
    assert all(getattr(w.p, k) == 0 for k in FLAGS)
    engine.run_days(w, 2)
    assert "pull" not in w.story and "stand" not in w.story


def test_the_whole_model_keeps_the_world_consistent_and_repeats_by_seed(lived):
    again = build(3, "deep", ALL)
    engine.run_days(again, 8)
    assert engine.problems(lived) == [] and snapshot.digest(again) == snapshot.digest(lived)
    assert lived.story["pull"]


def test_saving_in_the_middle_changes_nothing(lived):
    w = build(3, "deep", ALL)
    engine.run_days(w, 4)
    w, notes = snapshot.load(json.loads(snapshot.to_json(w)))
    assert notes == []
    engine.run_days(w, 4)
    assert snapshot.digest(w) == snapshot.digest(lived)


def test_the_order_of_people_after_loading_does_not_reach_the_numbers(lived):
    w, _ = snapshot.load(json.loads(snapshot.to_json(lived)))
    assert list(w.vits) != list(lived.vits)
    assert all(standing.prestige(w, k) == standing.prestige(lived, k) for k in w.vits)


# -- attraction ------------------------------------------------------------------------------------------------
ON = {"plastic_attraction": 1.0}


def end(case, day=90, seeds=range(6)):
    return sorted(lab.one(case, s, ON)[day] for s in seeds)


def test_a_weak_attraction_can_become_interest_and_does_not_have_to():
    good, talk = end("fraca_boas"), end("fraca_amizade")
    assert good[-1] >= 0.40 and good[-1] - good[0] > 0.05       # it depends on the pair
    assert talk[len(talk) // 2] < 0.30                          # friendship usually stays friendship


def test_a_strong_attraction_can_end_and_one_bad_evening_does_not_end_it():
    assert max(end("forte_ruins")) < 0.30
    assert min(end("forte_uma_ruim")) > 0.70


def test_wanting_without_trusting_and_admiring_without_wanting_are_possible():
    assert min(end("sem_confianca")) > 0.50
    assert end("admira_sem_atracao")[0] < 0.30


def test_two_evenings_pass_and_a_month_leaves_something():
    brief = lab.one("duas_noites", 1, ON)
    assert brief[7] > 0.22 and brief[37] - 0.20 < 0.4 * (brief[7] - 0.20)
    a, b = end("duas_noites"), end("trinta_e_ausencia")
    assert b[len(b) // 2] > a[len(a) // 2] + 0.03 and b[-1] > 0.27      # how much stays depends on the pair


def test_it_does_not_swing_from_day_to_day():
    for case in lab.CASES:
        x = lab.one(case, 2, ON)
        assert max(abs(b - a) for a, b in zip(x, x[1:])) < 0.16


@pytest.mark.parametrize("a,b", [(EVA, OTAVIO), (OTAVIO, EVA), (EVA, RAUL), (RAUL, "vit.noa"), (IRIS, "vit.luca"), ("vit.malu", NILO)])
def test_age_kinship_and_blood_never_get_a_record(a, b):
    w = build(0, "deep", ALL)
    before = w.vits[a].rel_to(b)[V.ATTRACTION]
    for _ in range(40):
        plastic.lived(w, w.vits[a], w.vits[b], 1.0, 1.0, 1.0, 1.0)
        plastic.daily(w)
    assert plastic.of(w, a, b) is None and w.vits[a].rel_to(b)[V.ATTRACTION] == before


def test_orientation_is_respected():
    w = build(0, "deep", ALL)
    out = [(a.id, b.id) for a in w.vits.values() for b in w.vits.values() if a is not b and a.adult and b.adult and b.card["gender"] not in w.content.story.drawn.get(a.id, {}).get("to", ())]
    assert out and all(plastic.ensure(w, w.vits[a], w.vits[b]) is None for a, b in out)


def test_the_logged_cause_is_what_the_code_added_up():
    w = build(0, "deep", ALL)
    v, x = w.vits[NILO], w.vits["vit.ines"]
    v.bond(x.id)[V.ADMIRATION] = 0.9
    for _ in range(60):
        plastic.lived(w, v, x, 0.7, 1.0, 0.8, 0.5)
        plastic.daily(w)
    told = [e for e in w.story["log"] if e["kind"] == "atracao" and e["who"] == [NILO, "vit.ines"]]
    assert told
    for e in told:
        assert e["causes"] and all((z > 0) == (e["to"] > e["frm"]) for _, z in e["causes"])


# -- ambition ---------------------------------------------------------------------------------------------------
def pushes(scenario, wealth):
    w = build(1, "deep", scenario)
    v = w.vits[EVA]
    v.satiation, v.drives[V.DRIVE_IX["wealth"]] = [0.0] * 17, wealth
    return drives.push(v, w.time, w.p, True)


def test_a_new_ambition_no_longer_erases_justice_and_autonomy():
    ix = V.DRIVE_IX
    old, new = pushes("v03", 0.12), pushes("v03", 0.80)
    assert new[ix["justice"]] < 0.86 * old[ix["justice"]]                              # the effect Helen reported
    a, b = pushes("v03:V31-N", 0.12), pushes("v03:V31-N", 0.80)
    assert a == old                                                                     # nobody changes without a new ambition
    assert b[ix["justice"]] == pytest.approx(a[ix["justice"]]) and b[ix["wealth"]] > a[ix["wealth"]]


# -- memories ---------------------------------------------------------------------------------------------------
def test_naming_somebody_is_not_an_opinion_about_them():
    a, b = build(0, "deep", "v03"), build(0, "deep", "v03:V31-M")
    soup = "Rosa levou sopa"
    for w in (a, b):
        w.vits[CAUE].memories = [m for m in w.vits[CAUE].memories if m["text"].startswith(soup)]
        w.vits[CAUE]._cache.recall = None
    assert memory.recall(a, a.vits[CAUE])[0][RAUL] > 0 > memory.recall(b, b.vits[CAUE])[0][RAUL]
    assert memory.recall(b, b.vits[CAUE])[0][ROSA] > 0


def test_advice_from_iris_does_not_improve_eva_s_view_of_her_father():
    plain, roled = build(0, "deep", "v03:EVA-I"), build(0, "deep", "v03:EVA-I+V31-M")
    base = build(0, "deep", "v03"), build(0, "deep", "v03:V31-M")
    at = lambda w: echo.recall(w, w.vits[EVA], RAUL).pos  # noqa: E731
    assert at(plain) > at(base[0]) + 0.05
    assert at(roled) == pytest.approx(at(base[1]), abs=1e-6)
    assert echo.recall(roled, roled.vits[EVA], IRIS).pos > 0.2


def test_every_role_points_to_a_memory_that_exists():
    c = overlay.compose()
    raw = overlay.sources()[0]
    text = json.dumps({k: v for k, v in raw.items() if "v031_papeis" not in k}, ensure_ascii=False) + json.dumps(c.vits, ensure_ascii=False) + json.dumps(c.seeds, ensure_ascii=False)
    assert [k for k in c.story.roles if k[1] not in text] == []


# -- money, prestige, obligation ---------------------------------------------------------------------------------
def test_money_never_moves_attraction_and_debt_never_helps_a_romantic_request():
    w = build(0, "deep", ALL)
    v, x = w.vits[TOMAS], w.vits[EVA]
    before = x.rel_to(TOMAS)[V.ATTRACTION]
    for _ in range(10):
        standing.benefit(w, TOMAS, EVA, 50000, "dinheiro", 0.8)
    plastic.daily(w)
    assert standing.owes(w, EVA, TOMAS) > 0.5 and x.rel_to(TOMAS)[V.ATTRACTION] == pytest.approx(before, abs=1e-6)
    for a in w.content.action_list:
        if a.adult:
            assert all(z < 0 for _, z in standing.answer(w, x, v, a))


def test_accepted_money_and_presents_teach_no_attraction_and_can_put_somebody_off():
    """Found by review: the first version let an accepted gift count as a good hour, and 0.10 became 0.23."""
    for seed in range(6):
        paid, plain = lab.one("so_dinheiro", seed, ON), lab.one("sem_valor", seed, ON)
        assert max(x - y for x, y in zip(paid, plain)) < 0.003      # what is left is the old drift of chemistry, equal in both
    w = build(0, "deep", ALL)
    x, v = w.vits[EVA], w.vits[TOMAS]
    for act in sorted(plastic.MATERIAL):
        plastic.lived(w, x, v, 0.6, 1.0, 0.8, 0.8, act)
        assert plastic.of(w, EVA, TOMAS)["e"] == 0.0
    x.bond(TOMAS)[V.RESENTMENT] = 0.8
    plastic.lived(w, x, v, -0.8, 1.0, 0.8, 0.0, "dar_dinheiro")
    assert plastic.of(w, EVA, TOMAS)["e"] < 0


def test_wealth_prestige_and_security_are_different_numbers():
    w = build(0, "deep", ALL)
    house = {h: standing.prestige(w, h) for h in (BEATRIZ, RAUL)}
    assert house[BEATRIZ] > 0.4 and bonds.power_gap(w, BEATRIZ, RAUL) > 0      # a known name, and less money than he has
    assert standing.glamour(w, w.vits[EVA]) < standing.glamour(w, w.vits[OTAVIO])


def test_being_drawn_to_a_house_is_not_being_drawn_to_its_people():
    w = build(0, "deep", "v03:V31-S+EVA-S")
    v = w.vits[EVA]
    assert standing.approach(w, v, BEATRIZ, "conversar")[2] > 0.5
    assert standing.approach(w, v, TOMAS, "flertar") is None
    assert v.rel_to(TOMAS)[V.ATTRACTION] == build(0, "deep", "v03").vits[EVA].rel_to(TOMAS)[V.ATTRACTION]


def test_funding_is_never_romance_and_can_always_be_refused():
    c = {b: overlay.compose(overlay.parse(f"v03:{b}")).story.scenes for b in ("EVA-A1", "EVA-A2", "EVA-A3", "EVA-A4", "EVA-A5")}
    plain = set(overlay.compose().story.scenes)
    for b, scenes in c.items():
        new = [scenes[k] for k in scenes if k not in plain]
        assert len(new) == 1
        options = [o for st in new[0]["stage"] for o in st["choice"]]
        assert "recusar" in [o["id"] for o in options] and any(k == "support" for o in options for e in o["effects"] for k in e)
        text = json.dumps([o["effects"] for o in options])
        assert not any(f'"{k}"' in text for k in ("attraction", "desire", "hope", "commitment", "date", "tie", "feels"))


def test_somebody_used_grows_wary_of_that_person_only():
    w = build(0, "deep", ALL)
    x = w.vits[BEATRIZ]
    a = {o: echo.recall(w, x, o, "dinheiro").neg for o in (RAUL, "vit.vera")}
    echo.keep(w, x, "Ele só vinha quando faltava dinheiro.", 0.0, 0.9, 0.9, [RAUL], ["dinheiro"])
    b = {o: echo.recall(w, x, o, "dinheiro").neg for o in a}
    assert b[RAUL] - a[RAUL] > 2 * (b["vit.vera"] - a["vit.vera"])


# -- counting ------------------------------------------------------------------------------------------------------
def test_a_message_and_a_request_for_space_are_not_romantic_initiatives():
    assert acts.classify("mensagem") == "friendly_contact" and acts.classify("pedir_espaco") == "boundary" and acts.classify("terminar") == "ending"
    assert set(acts.OF.values()) <= set(acts.CLASSES)
    c = overlay.compose()
    assert set(moves.ENDING) and all(k in c.actions for k in acts.OF if k not in ("propor_acordo",))
    assert ("romantic_rejection", IRIS, RAUL) in acts.entry({"kind": "recusa", "act": "convidar_jantar", "who": [RAUL, IRIS]})


def test_a_record_starts_from_what_the_author_wrote():
    w = build(0, "deep", ALL)
    ensure(w, IRIS, RAUL)
    plastic.daily(w)
    assert plastic.of(w, IRIS, RAUL)["h0"] == pytest.approx(0.20, abs=0.02)
