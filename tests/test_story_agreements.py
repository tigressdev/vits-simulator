"""Agreements between adults, and arithmetic that holds at the ends of every declared range."""
import math

import pytest

from vits.simulation import engine
from vits.simulation.scenario import build
from vits.society import relations
from vits.story import bonds, couples, measures, moves, overlay, secrets, state, terms as T

R, Y, I, A = "vit.raul", "vit.yara", "vit.iris", "vit.ada"


@pytest.fixture
def town():
    return build(0, "deep", "v03")


def test_every_marriage_starts_with_its_agreement(town):
    for t in town.story["tie"].values():
        if t["kind"] == T.MARRIAGE and t["a"] in town.vits and t["b"] in town.vits:
            assert relations.agreement(town, t["a"], t["b"])["kind"] == "exclusivo"


def test_an_agreement_makes_a_step_with_somebody_else_cost_something(town):
    v = town.vits[R]
    assert moves.fidelity(town, v, I, 1.0) < 0 and moves.fidelity(town, v, Y, 1.0) == 0
    town.agreements.remove(relations.agreement(town, R, Y))
    assert moves.fidelity(town, v, I, 1.0) == 0


def test_nobody_agrees_alone_or_over_an_existing_partner(town):
    before = [dict(g) for g in town.agreements]
    raul, iris, ada = (town.vits[x] for x in (R, I, A))
    moves._agree(town, iris, ada, "combinar_exclusividade", {}, False, [], {})    # only one of them said yes
    moves._agree(town, raul, iris, "combinar_exclusividade", {}, True, [], {})    # he is still married
    assert town.agreements == before


def test_two_free_people_who_both_say_yes_have_an_agreement(town):
    e = {}
    moves._agree(town, town.vits[I], town.vits[A], "combinar_exclusividade", {}, True, [], e)
    assert relations.agreement(town, I, A)["kind"] == e["agreement"]


def test_breaking_an_agreement_is_a_fact_that_the_other_person_does_not_know_by_magic(town):
    fid = secrets.record(town, R, I, [], 0.8, 0, "praca")
    assert secrets.is_true(secrets.fact(town, fid)) and Y in secrets.fact(town, fid)["hurts"]
    assert secrets.certainty(town, Y, fid) == 0.0 and secrets.certainty(town, R, fid) == 1.0


def test_a_couple_that_ends_is_free_and_a_preserved_one_does_not_end(town):
    t = state.tie(town, R, Y)
    kept = build(0, "deep", "v03", {"author_preserves": 1.0})
    assert couples.end(town, t, Y, "teste") and relations.agreement(town, R, Y) is None
    assert not couples.end(kept, state.tie(kept, R, Y), Y, "teste") and relations.agreement(kept, R, Y)


# -- numbers at the edge ---------------------------------------------------------------------------------------------------
META = {k: p for k, p in overlay.compose().param_meta.items() if p.get("layer") == "historia"}


def finite(w) -> None:
    for key, x in w.story["bond"].items():
        assert all(math.isfinite(z) and 0 <= z <= 1 for z in x[:8]), (key, x)
    for a, b in ((R, Y), (I, A), (R, I), ("vit.amalia", "vit.teo")):
        assert all(math.isfinite(z) for z in bonds.full(w, a, b).values())
        assert measures.couple(w, a, b)


@pytest.mark.parametrize("end", [0, 1], ids=["minimo", "maximo"])
def test_every_coefficient_at_the_end_of_its_range_keeps_the_numbers_sane(end):
    # an authored suspicion may start above the lowest ceiling for hearsay, and the check would call that a rumour
    w = build(1, "deep", "v03", {k: p["range"][end] for k, p in META.items() if k != "rumour_ceiling"})
    engine.run_days(w, 10)
    assert engine.problems(w) == []
    finite(w)


def test_extreme_people_do_not_break_a_formula(town):
    for n, vid in enumerate((R, Y, I, A)):
        v = town.vits[vid]
        for xs in (v.traits, v.drives, v.traits0, v.drives0, v.emotions):
            xs[:] = [float((i + n) % 2) for i in range(len(xs))]
        for o in (R, Y, I, A):
            if o != vid:
                town.vits[vid].bond(o)[:] = [1.0, -1.0, 1.0, 0.0, 0.0, 1.0, 1.0]
    engine.run_days(town, 5)
    finite(town)
    assert engine.problems(town) == []


def test_a_thousand_wounds_and_repairs_stay_inside_the_ruler(town):
    for i in range(1000):
        bonds.wound(town, Y, R, 0.9) if i % 3 else bonds.mend(town, Y, R, 1.0)
        bonds.surprise(town, Y, R, float(i % 2), 3.0)
    x = town.story["bond"][f"{Y}>{R}"]
    assert all(0 <= z <= 1 for z in x[:8]) and town.vits[Y].rel_to(R)[1] >= -1
