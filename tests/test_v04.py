"""V0.4, experimental: chemistry, occasions, initiative, private memories, adult ages, discovery, long agreements.

Everything is off by default. These tests cover mechanisms and limits, never which couple should happen.
"""
import json
import statistics
from pathlib import Path

import pytest

from vits import vocab as V
from vits.experiments import plasticity_lab as lab
from vits.simulation import engine, snapshot
from vits.simulation.scenario import build
from vits.society import relations
from vits.story import chances, chemistry, clocks, moves, openness, overlay, plastic, pursuit, secrets, standing, tacit, terms as T, views
from vits.story.state import ensure, tie

V31 = "V31-P+V31-N+V31-M+V31-S"
ALL = f"v03:{V31}+V4-L+V4-C+V4-Q+V4-E+V4-I+V4-M+V4-A+V4-O+V4-S+V4-T+V4-F"
FLAGS = ("chemistry_layer", "chance_layer", "pursuit_layer", "private_memory", "adult_ages", "openness_layer", "tacit_layer", "status_calibration", "cause_ledger", "pull_consolidation", "echo_exact")
EVA, IRIS, RAUL, YARA, OTAVIO, NILO, TOMAS, NOA, NINA, BEATRIZ, ADA, LUCA, CAUE, SOL = (f"vit.{x}" for x in ("eva", "iris", "raul", "yara", "otavio", "nilo", "tomas", "noa", "nina", "beatriz", "ada", "luca", "caue", "sol"))


@pytest.fixture(scope="module")
def lived():
    w = build(3, "deep", ALL, trace=0)
    engine.run_days(w, 10)
    return w


def fresh(scenario=ALL, seed=0, **over):
    return build(seed, "deep", scenario, overrides=over, trace=0)


# -- off means off ------------------------------------------------------------------------------------------
def test_every_switch_is_off_by_default_and_leaves_no_trace():
    w = fresh("v03")
    assert all(getattr(w.p, k) == 0 for k in FLAGS)
    engine.run_days(w, 2)
    assert not {"chem", "chase", "deed", "self", "tacit", "chance"} & set(w.story)


@pytest.mark.parametrize("i", range(4))
def test_v03_and_v031_give_the_same_lives_as_before(i):
    """Signatures recorded from main before any line of V0.4 was written."""
    from golden import where
    data = json.loads((Path(__file__).parent / "data" / "story_digests.json").read_text(encoding="utf8"))
    if data["platform"] != where():
        pytest.skip("assinaturas gravadas em outra plataforma")
    r = data["runs"][i]
    w = build(r["seed"], r["mode"], r["scenario"], trace=0)
    engine.run_days(w, r["days"])
    assert snapshot.digest(w) == r["digest"]


# -- the whole model ---------------------------------------------------------------------------------------------
def test_the_whole_model_keeps_the_world_consistent(lived):
    assert engine.problems(lived) == []
    assert lived.story["chem"] and lived.story["deed"]


def test_it_repeats_by_seed_and_survives_saving_in_the_middle(lived):
    w = build(3, "deep", ALL, trace=0)
    engine.run_days(w, 5)
    w, notes = snapshot.load(json.loads(snapshot.to_json(w)))
    assert notes == []
    engine.run_days(w, 5)
    assert snapshot.digest(w) == snapshot.digest(lived)


# -- who can never ------------------------------------------------------------------------------------------------
def test_minors_and_relatives_stay_out_whatever_is_switched_on(lived):
    w = fresh()
    people = list(w.vits.values())
    for a in people:
        for b in people:
            if a is b:
                continue
            if not (a.adult and b.adult) or relations.kinship(w, a.id, b.id) not in ("", "spouse"):
                assert not relations.can_romance(w, a, b) and not clocks.may(w, a, b)
    for book in ("chem", "chase", "pull"):
        for k in lived.story.get(book, {}):
            a, b = (lived.vits[x] for x in k.split(">"))
            assert a.adult and b.adult and relations.kinship(lived, a.id, b.id) in ("", "spouse")


def test_a_child_is_never_noticed_and_never_invited():
    w = fresh()
    chemistry.meet(w, w.vits[SOL], w.vits[NILO], "encontro", 0.9)
    chemistry.meet(w, w.vits[NILO], w.vits[SOL], "encontro", 0.9)
    openness.explore(w, w.vits[EVA], w.vits[SOL], 0.9, 1.0, 1.0)
    assert not w.story.get("chem") and not w.story.get("self")
    engine.run_days(w, 8)
    out = [e for e in w.story["log"] if e["kind"] in ("ocasiao", "convivio")]
    assert out and all(w.vits[v].adult for e in out for v in e["who"])


def test_age_between_adults_opens_the_door_and_still_weighs():
    old, new = fresh("v03"), fresh("v03:V4-A")
    assert not relations.can_romance(old, old.vits[EVA], old.vits[OTAVIO])
    assert relations.can_romance(new, new.vits[EVA], new.vits[OTAVIO])
    why, z = openness.asymmetry(new, new.vits[EVA], new.vits[OTAVIO])
    assert why and z < 0                                                        # it never adds
    pairs = [(a, b) for a in new.vits.values() for b in new.vits.values() if a is not b and a.adult and b.adult]
    assert all(openness.asymmetry(new, a, b)[1] <= 0 for a, b in pairs)


# -- chemistry ---------------------------------------------------------------------------------------------------
def test_chemistry_is_individual_uneven_and_rare():
    """Asked of many seeds: nobody pleases everybody, and a>b says little about b>a."""
    both, high, best = [], [], {}
    for seed in range(12):
        w = fresh("v03:V31-P+V4-Q+V4-F", seed)
        A = [v.id for v in w.vits.values() if v.adult]
        for a in A:
            for b in A:
                if a < b:
                    x, y = chemistry.click(w, a, b), chemistry.click(w, b, a)
                    both.append((x, y))
                    high += [x > 0.5, y > 0.5]
        for b in A:
            best.setdefault(b, []).append(statistics.fmean(chemistry.click(w, a, b) > 0.5 for a in A if a != b))
    assert abs(statistics.correlation(*zip(*both))) < 0.15
    assert 0.03 < statistics.fmean(high) < 0.25
    assert max(statistics.fmean(z) for z in best.values()) < 0.5                # no universal beauty, not even an authored one


def test_chemistry_changes_who_and_not_how_much():
    """The first draft cooled everybody down, because strong chemistry is rare. The middle of all tastes has to stay."""
    old, new = [], []
    for seed in range(4):
        a, b = fresh("v03:V31-P", seed), fresh("v03:V31-P+V4-Q", seed)
        A = [v.id for v in a.vits.values() if v.adult]
        old += [plastic.taste(a, x, y) for x in A for y in A if x != y]
        new += [plastic.taste(b, x, y) for x in A for y in A if x != y]
    assert abs(statistics.fmean(old) - statistics.fmean(new)) < 0.03 and abs(statistics.pstdev(old) - statistics.pstdev(new)) < 0.04
    assert statistics.correlation(old, new) < 0.85


def test_an_authored_presence_moves_the_odds_and_decides_nothing():
    plain, card = [], []
    for seed in range(30):
        a, b = fresh("v03:V31-P+V4-Q", seed), fresh("v03:V31-P+V4-Q+V4-F", seed)
        plain.append(chemistry.click(a, IRIS, RAUL))
        card.append(chemistry.click(b, IRIS, RAUL))
    assert statistics.fmean(card) > statistics.fmean(plain)
    assert min(card) < 0.25 and max(card) > 0.5


def test_nothing_is_felt_at_a_distance_and_a_look_is_not_love():
    w = fresh("v03:V31-P+V4-Q")
    engine.run_days(w, 1)
    a, b = w.vits[EVA], w.vits[NILO]
    w.story["chem"].pop(f"{EVA}>{NILO}", None)
    assert chemistry.level(w, EVA, NILO) == 0 and chemistry.part(w, a, b) is None
    before, other = a.bond(NILO)[V.ATTRACTION], b.rel_to(EVA)[V.ATTRACTION]
    chemistry.meet(w, a, b, "passagem")
    assert a.bond(NILO)[V.ATTRACTION] - before < 0.05
    assert b.rel_to(EVA)[V.ATTRACTION] == other                                   # what one feels says nothing about the other


# -- occasions ---------------------------------------------------------------------------------------------------
def test_an_occasion_pairs_nobody_and_can_be_declined():
    invited = came = 0
    for seed in range(4):
        w = fresh("v03:V4-E", seed)
        engine.run_days(w, 12)
        assert engine.problems(w) == []
        asked = {(e["what"], e["t"] // 1440): set(e["who"]) for e in w.story["log"] if e["kind"] == "ocasiao"}
        for e in w.story["log"]:
            if e["kind"] == "convivio":
                invited += len(asked[(e["what"], e["t"] // 1440)])
                came += len(e["who"])
        assert not [e for e in w.story["log"] if e["kind"] == "convivio" and any(k in e for k in ("rung", "step"))]
    assert 0 < came < invited


def test_a_good_evening_may_leave_a_wish_and_never_a_step():
    w = fresh("v03:V31-P+V4-E+V4-I")
    a, b = w.vits[EVA], w.vits[NILO]
    a.bond(NILO)[V.ATTRACTION] = 0.7
    before = tie(w, EVA, NILO)["rung"] if tie(w, EVA, NILO) else 0
    left = [chances.stirred(w, a, b, 0.6) for _ in range(40)]
    assert any(left) and sum(left) == 1                                        # one wish at a time
    assert (tie(w, EVA, NILO)["rung"] if tie(w, EVA, NILO) else 0) == before
    pursuit.limit(w, EVA, NILO)
    w.story["urge"].clear()
    assert not any(chances.stirred(w, a, b, 0.6) for _ in range(40))            # nobody goes back over a limit


def test_written_guests_live_only_in_named_scenarios():
    assert not any(x.get("guests") for x in fresh("v03:V4-E").content.story.chances.values())
    c = fresh("v03:V4-E+P4-JANTAR").content.story.chances
    assert c["p4.jantar"]["guests"] and overlay.compose(("V4-E",)) is not None


# -- initiative ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("scenario, up", [("v03", True), ("v03:V4-I", False)])
def test_a_no_never_makes_anybody_want_more(scenario, up):
    """In V0.3 a refusal could raise desire, admiration and novelty in proud people. With the layer on it cannot."""
    w = fresh(scenario)
    grew = []
    for a in (v for v in w.vits.values() if v.adult):
        for b in (v for v in w.vits.values() if v.adult and clocks.may(w, a, v)):
            bond = ensure(w, a.id, b.id)
            bond[T.DESIRE], bond[T.NOVELTY] = 0.4, 0.3
            admired = a.bond(b.id)[V.ADMIRATION]
            pull = a.bond(b.id)[V.ATTRACTION]
            moves.declined(w, a, b, w.content.actions["flertar"], {}, {"accept": False, "p": 0.2, "terms": [("não quis", -1.0)]})
            grew.append(bond[T.DESIRE] > 0.4 or bond[T.NOVELTY] > 0.3 or a.rel_to(b.id)[V.ADMIRATION] > admired or a.rel_to(b.id)[V.ATTRACTION] > pull)
    assert any(grew) is up


def test_somebody_who_keeps_trying_alone_gives_up_and_a_limit_ends_it_at_once():
    w = fresh("v03:V4-I")
    n = 0
    while not pursuit.resting(w, NILO, EVA):
        pursuit.refused(w, NILO, EVA, 0.8)
        n += 1
        assert n < 12
    assert n >= 2
    assert EVA not in clocks.prospects(w, w.vits[NILO])
    pursuit.limit(w, TOMAS, NINA)
    assert pursuit.resting(w, TOMAS, NINA)


def test_stopping_does_not_create_attraction_in_who_was_sought():
    """The other may miss the person, miss the attention, feel relief or nothing. None of it is attraction."""
    w = fresh("v03:V31-P+V4-I")
    for who, other in ((NILO, EVA), (TOMAS, NINA), (OTAVIO, BEATRIZ), (LUCA, NINA)):
        pull = w.vits[other].bond(who)[V.ATTRACTION]
        c = pursuit._row(w, who, other)
        c.update(go=8, yes=2, no=5)
        pursuit.notice(w, who, other, c)
        assert w.vits[other].rel_to(who)[V.ATTRACTION] == pull
    log = [e for e in w.story["log"] if e["kind"] == "ausencia"]
    assert len(log) == 4 and all(set(e["feels"]) == {"saudade", "atencao", "alivio", "interesse"} for e in log)


def test_attention_and_affection_are_not_the_same_absence():
    w = fresh("v03:V31-P+V4-I")
    c = pursuit._row(w, NILO, EVA)
    c.update(go=9, yes=6, no=0)
    r = w.vits[EVA].bond(NILO)
    r[V.AFFECTION], r[V.FAMILIARITY] = 0.0, 0.3
    far = pursuit.absence(w, EVA, NILO)
    r[V.AFFECTION], r[V.FAMILIARITY] = 0.8, 0.9
    near = pursuit.absence(w, EVA, NILO)
    assert near["saudade"] > far["saudade"] and near["atencao"] < far["atencao"]


# -- one fact, many memories --------------------------------------------------------------------------------------
def test_a_deed_is_written_once_and_each_side_has_a_role(lived):
    for d in lived.story["deed"].values():
        assert d["sum"] == views._sum(d)
    roles = {}
    for v in lived.vits.values():
        for m in v.memories:
            if "deed" in m:
                roles.setdefault(m["deed"], {})[v.id] = m
    assert any(len(x) >= 2 for x in roles.values())
    assert any(len({m["read"] for m in x.values()}) > 1 for x in roles.values())          # honest and different
    for did, x in roles.items():
        d = lived.story["deed"][str(did)]
        for vid, m in x.items():
            if m["role"] == "agiu":
                assert vid == d["who"][0]
            if m["role"] == "viu":
                assert m["of"][d["who"][1]]["role"] == "mentioned"                          # named, not judged


def test_what_was_tampered_with_is_found():
    w = fresh()
    did = views.deed(w, "ajudar", "lugar.cafe", EVA, NOA, [], True, False)
    w.story["deed"][str(did)]["who"] = [NOA, EVA]
    assert any("alterado" in p for p in views.problems(w))


def test_a_private_deed_and_a_reserved_story_never_travel():
    w = fresh()
    did = views.deed(w, "beijar", "lugar.orla", EVA, NILO, [], True, True)
    from vits.story import echo
    m = echo.keep(w, w.vits[EVA], "Uma noite na orla.", 0.8, 0.0, 0.8, (NILO,), (), "", "", "beijar", ())
    views.attach(w, w.vits[EVA], m, did, "agiu", "simples", {NILO: {"role": "recipient"}})
    assert views.tell(w, w.vits[EVA], w.vits[NOA]) is None
    before = {v.id: len(v.memories) for v in w.vits.values()}
    for x in (EVA, NOA, ADA, RAUL):
        assert views.tell(w, w.vits[IRIS], w.vits[x]) is None                             # authored memories have no deed
    assert before == {v.id: len(v.memories) for v in w.vits.values()}


def test_nobody_learns_what_iris_kept(lived):
    knows = [v for v, k in lived.story["know"].items() if "plantao.iris" in k]
    assert knows == [IRIS]


# -- finding out ---------------------------------------------------------------------------------------------------
def test_discovery_exists_only_where_the_author_opened_it():
    w = fresh("v03:V31-P+V4-Q+V4-O")
    assert set(w.content.story.horizons) == {EVA, BEATRIZ}
    for v in [x for x in w.vits.values() if x.adult]:
        for o in [x for x in w.vits.values() if x.adult and x is not v]:
            v.bond(o.id)[V.TRUST] = 0.9
            for _ in range(30):
                openness.explore(w, v, o, 0.9, 1.0, 1.0)
    assert set(w.story.get("self", {})) <= {EVA, BEATRIZ}
    w = fresh("v03:V31-P+V4-Q")
    openness.explore(w, w.vits[EVA], w.vits[ADA], 0.9, 1.0, 1.0)
    assert "self" not in w.story


def test_discovery_needs_a_person_and_does_not_choose_for_them():
    found = 0
    for seed in range(20):
        w = fresh("v03:V31-P+V4-Q+V4-O+V4-A", seed)
        a, b = w.vits[BEATRIZ], w.vits["vit.vera"]
        for _ in range(40):
            openness.explore(w, a, b, 0.6, 1.0, 0.4)
        assert b.rel_to(BEATRIZ)[V.ATTRACTION] == fresh("v03", seed).vits["vit.vera"].rel_to(BEATRIZ)[V.ATTRACTION]
        got = openness.includes(w, BEATRIZ, "f")
        assert got <= (chemistry.click(w, BEATRIZ, b.id) >= 0.35)
        found += got
    assert 0 < found < 20


# -- attraction that stays, or not ------------------------------------------------------------------------------------
def test_a_good_month_leaves_something_and_does_not_freeze():
    """Thirty good days, sixty apart, from 0.20. V0.3.1 kept about +0.02."""
    on = {"plastic_attraction": 1.0}
    old = [lab.one("trinta_e_ausencia", s, on)[-1] for s in range(8)]
    new = [lab.one("trinta_e_ausencia", s, on | {"pull_consolidation": 0.03})[-1] for s in range(8)]
    a, b = statistics.fmean(old), statistics.fmean(new)
    assert b > a + 0.01
    assert b < 0.45


def test_what_stays_never_creates_what_was_not_felt():
    on = {"plastic_attraction": 1.0}
    for case in ("sem_valor", "so_dinheiro"):
        for s in range(4):
            assert lab.one(case, s, on | {"pull_consolidation": 0.03})[-1] <= lab.one(case, s, on)[-1] + 0.02


# -- money and prestige ---------------------------------------------------------------------------------------------
def test_presents_and_loans_teach_no_attraction_with_the_ledger_on():
    for act in ("presentear", "oferecer_presente", "dar_dinheiro", "pedir_emprestimo"):
        w = fresh("v03:V31-P+V31-S+V4-L+V4-Q+V4-A")
        a, b = w.vits[EVA], w.vits[OTAVIO]
        x = a.bond(OTAVIO)
        x[V.ATTRACTION] = 0.10
        plastic.ensure(w, a, b)
        h = w.story["pull"][f"{EVA}>{OTAVIO}"]["h"]
        for _ in range(15):
            plastic.lived(w, a, b, 0.6, 1.0, 0.0, 0.0, act)
        assert w.story["pull"][f"{EVA}>{OTAVIO}"]["h"] <= h + 1e-9, act


def test_a_small_favour_is_not_a_debt_when_calibrated():
    loose, calm = fresh(f"v03:{V31}"), fresh(f"v03:{V31}+V4-S")
    for w in (loose, calm):
        standing.benefit(w, NILO, CAUE, 0, "ajuda")
    assert not calm.story["stand"]["owes"].get(f"{NILO}>{CAUE}")


def test_causes_name_what_happened(lived):
    moved = [e for e in lived.story["log"] if e["kind"] == "atracao"]
    assert moved and all("convivência" not in e["cause"] for e in moved)


# -- a long marriage ------------------------------------------------------------------------------------------------
def test_an_understanding_is_never_there_at_the_start_and_needs_both():
    w = fresh("v03:V4-T")
    assert not tacit.believes(w, RAUL, YARA)
    for _ in range(60):
        tacit.daily(w)
    x = tacit.of(w, RAUL, YARA)
    assert not x["on"]                                                             # nothing suspected, nothing agreed
    x[RAUL] = 0.9
    tacit.daily(w)
    assert not x["on"]                                                             # one side alone is not an agreement
    x[YARA] = 0.9
    tacit.daily(w)
    assert x["on"]


def test_an_understanding_is_not_permission():
    w = fresh("v03:V4-T")
    tacit.daily(w)
    tacit.of(w, RAUL, YARA).update({RAUL: 1.0, YARA: 1.0})
    w.vits[YARA].bond(IRIS)[V.AFFECTION] = 0.1
    assert 0.6 <= tacit.ease(w, RAUL, YARA, IRIS) <= 1.0
    w.vits[YARA].bond(IRIS)[V.AFFECTION] = 0.7
    assert tacit.ease(w, RAUL, YARA, IRIS) == 1.0                                   # somebody dear to her: the limit holds
    assert tie(w, RAUL, YARA)["kind"] == T.MARRIAGE and secrets is not None


def test_the_dinner_scene_forces_nothing():
    """The scene exists in one named scenario; across lives it does not end one way."""
    kinds = set()
    for seed in range(4):
        w = build(seed, "deep", ALL + "+P4-JANTAR", trace=0)
        engine.run_days(w, 14)
        assert engine.problems(w) == []
        t = tie(w, IRIS, RAUL)
        kinds.add(t["rung"] if t else 0)
    assert min(kinds) < T.KISS
    assert chances.catalogue(w)


# -- a saved life goes on being the same one ----------------------------------------------------------------------
def test_an_old_and_well_used_memory_is_counted_again_when_it_is_used():
    """Uses stop being counted at 12. Before, a running life kept yesterday's weight and a loaded one did not."""
    from vits.psychology.memory import reinforce, remember
    from vits.story import echo
    for scenario, right in ((ALL, True), (f"v03:{V31}", False)):
        w = build(3, "deep", scenario, trace=0)
        v = w.vits[EVA]
        m = remember(w, v, "uma tarde", 0.8, 0.3, [NILO], ["afeto"])
        m["n"] = 12
        w.time += 30 * 1440
        echo.recall(w, v, NILO)
        reinforce(w, v, m)
        kept = echo.recall(w, v, NILO).pos
        w.echoes.clear()
        assert (kept == echo.recall(w, v, NILO).pos) is right


def test_joining_a_community_changes_the_fit_between_two_people_at_once():
    from vits.society import relations
    for scenario, right in ((ALL, True), (f"v03:{V31}", False)):
        w = build(3, "deep", scenario, trace=0)
        a, b = "vit.celia", NILO
        relations.compatibility(w, a, b)
        w.vits[a].faith["community"] = "inst.farol" if w.vits[a].faith["community"] != "inst.farol" else ""
        kept = relations.compatibility(w, a, b)
        w.compat.clear()
        assert (kept == relations.compatibility(w, a, b)) is right


def test_a_life_saved_after_a_month_has_the_same_future():
    w = build(143, "deep", ALL, trace=0)
    engine.run_days(w, 40)                       # by then somebody joined a community and some memories were used twelve times
    z, _ = snapshot.load(snapshot.to_json(w))
    engine.run_days(w, 1)
    engine.run_days(z, 1)
    assert snapshot.digest(w) == snapshot.digest(z)
