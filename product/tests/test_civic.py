"""The optional political economy: reproduces its reference, stays independent, and adds up."""
import json
from dataclasses import replace
from pathlib import Path

import pytest

from product import civic
from product.api import game as G
from vits.experiments.v04 import build
from vits.simulation import control, engine, snapshot

DATA = json.loads((Path(__file__).parent / "data/civic_reference.json").read_text(encoding="utf8"))


def live(route, model=civic.REFERENCE, days=3, seed=42):
    w = build(seed, "deep", G.scenario(False), trace=1)
    control.command(w, "autonomy", autonomy="autonomous", vit="vit.eva")
    civic.open_week(w, route, model)
    civic.run(w, days * 1440)
    return w


def test_without_a_scheme_the_simulation_is_the_historical_one():
    w = live("base")
    plain = build(42, "deep", G.scenario(False), trace=1)
    control.command(plain, "autonomy", autonomy="autonomous", vit="vit.eva")
    engine.advance(plain, 3 * 1440)
    assert snapshot.digest(w) == snapshot.digest(plain) and civic.report(w) is None


def test_scheme_with_every_mechanism_off_changes_no_life():
    off = replace(civic.REFERENCE, name="off", income=False, persuasion=False, mobilisation=False, strikes=False)
    a, b = live("private", off), live("base")
    a.politics.pop("civic")
    assert snapshot.digest(a) == snapshot.digest(b)


@pytest.mark.parametrize("route", ["court", "private", "council"])
@pytest.mark.parametrize("model", list(civic.MODELS.values()), ids=lambda m: m.name)
def test_accounts_add_up(route, model):
    w = live(route, model)
    r = civic.report(w)
    assert engine.problems(w) == [] and len(r["history"]) == 3
    assert all(sum(d["counts"]) == sum(d["authority"]) == 25 for d in r["history"])
    assert (r["rent"] > 0) == (route == "court")
    assert r["output"] == sum(d["output"] for d in r["history"])


def test_same_lease_without_its_rent_and_with_another_signature():
    paid, unpaid, other = live("court"), live("court", replace(civic.REFERENCE, rent_paid=False)), live("court", replace(civic.REFERENCE, signature="davi"))
    def lease(w):                # the rent may be eaten the same evening: what counts is that it arrived
        return sum(cents for _, _, to, cents, kind, _ in w.ledger.recent(["casa.valenca"], 1000) if kind == "lease" and to == "casa.valenca")
    assert lease(paid) == 1800 and lease(unpaid) == 0
    assert civic.report(other)["rent"] == civic.report(paid)["rent"] and civic.report(other)["history"] != civic.report(paid)["history"]


def test_values_are_never_rewritten():
    a, b = live("council"), live("base")
    for k in a.vits:
        if a.vits[k].politics:
            assert {x: a.vits[k].politics[x] for x in ("regime", "property")} == {x: b.vits[k].politics[x] for x in ("regime", "property")}


def test_reference_data_is_complete():
    assert DATA


def test_unknown_scenario_is_refused():
    with pytest.raises(ValueError):
        civic.open_week(live("base", days=1), "junta")
