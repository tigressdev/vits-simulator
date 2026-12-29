"""Íris: T01 to T17 of the author's update. One person, a reserved past, passing states, and everybody else's freedom."""
import json
from functools import lru_cache

import pytest

from vits import vocab as V
from vits.simulation import engine, snapshot
from vits.simulation.scenario import build
from vits.society import relations
from vits.story import bonds, clocks, hooks, moves, narrator, overlay, phases, secrets, state, trajectories as tr, terms as T

ME, RAUL, ADA, NIGHT = "vit.iris", "vit.raul", "vit.ada", "plantao.iris"
NIGHT_MEMORIES = {"iris.jantar", "iris.atendimento", "iris.depois"}


@pytest.fixture
def town():
    return build(0, "deep", "v03")


@lru_cache(maxsize=None)
def life(scenario="v03", seed=1, days=21, mode="deep"):
    w = build(seed, mode, scenario)
    engine.run_days(w, days)
    return w


def content(scenario="v03"):
    return overlay.compose(overlay.parse(scenario))


def be(w, phase, vid=ME):
    phases.of(w, vid).update(now=phase, since=w.time)


def test_t01_event_memory_belief_and_silence_are_separate_records():
    s = content().story
    t = next(x for x in s.testimonies if x["fact"] == NIGHT)
    fields = ("happened", "remembers", "believes", "corroborated", "withholds", "meaning")
    assert all(t[k] for k in fields) and len({t[k] for k in fields}) == len(fields) and t["gaps"]
    m = next(m for m in s.memories if m["id"] == "iris.jantar")
    assert m["fragment"] and m["confidence"] < 0.6 and s.facts[NIGHT]["canon_status"] == "approved"
    assert not {"amor", "convite", "beijo", "romance"} & set(m["tags"]) and not m.get("cat") and not m["about"]
    assert m["pos"] == 0


@pytest.mark.parametrize("scenario", ["v03", "v03:IR-H"])
def test_t02_nobody_else_ever_learns_it_on_their_own(scenario):
    w = life(scenario)
    assert [v for v, mind in w.story["know"].items() if NIGHT in mind] == [ME]
    assert not any(NIGHT in p for p in w.story["path"]) and not any(c["fid"] == NIGHT for c in w.story["clue"])
    assert not any(e.get("fid") == NIGHT for e in w.story["log"])
    v = w.vits[ME]
    assert not any(f == NIGHT for f, _ in clocks.burdens(w, v))
    for o in w.vits:
        if o != ME:
            assert secrets.tellable(w, v, w.vits[o]) != NIGHT and moves.own_secret(w, v, o) != NIGHT


def test_t02_the_memory_is_never_quoted_by_the_narrator_or_kept_by_others():
    w = snapshot.clone(life())
    text = next(m["text"] for m in w.content.story.memories if m["id"] == "iris.jantar")
    told = " ".join(narrator.line(w, e) for e in w.story["log"])
    assert text not in told and "Lembro do convite" not in told and not any(text in e["text"] for e in w.chronicle)
    assert not any(m["text"] == text for vid, v in w.vits.items() if vid != ME for m in v.memories)


def test_t02_the_interface_keeps_the_reserved_memory_reserved(town):
    from vits.api import views
    seen = json.dumps(views.memories_view(town, town.vits[ME]), ensure_ascii=False)
    assert "Lembro do convite" not in seen and views.KEPT in seen


def test_t03_blood_closes_the_door_with_or_without_knowledge(town):
    father = town.content.story.biology[ME][1]
    assert hooks.blood(town, ME, father) and hooks.blood(town, father, "vit.luca")
    family = [o for o in town.vits if o != ME and hooks.blood(town, ME, o)]
    assert {"vit.bia", "vit.luca", "vit.teo", "vit.gael", "vit.lua", "vit.sol"} <= set(family)
    for o in family:
        for p in town.content.story.phases:
            be(town, p)
            assert not clocks.may(town, town.vits[ME], town.vits[o]) and not relations.can_romance(town, town.vits[ME], town.vits[o])
            assert o not in clocks.prospects(town, town.vits[ME])
    assert father not in town.vits and not any(father in (a["who"], a["to"]) for a in town.content.story.awakenings.values())


def test_t04_orientation_is_not_moved_by_memory_or_state(town):
    want = town.content.story.drawn[ME]["to"]
    for s in ("v03:CT-IR1", "v03:CT-IR2", "v03:IR-H", "v03:CF-IR0"):
        assert content(s).story.drawn[ME]["to"] == want
    assert not any("orient" in k or "drawn" in k for p in town.content.story.phases.values() for k in p)
    a, b = town, build(0, "deep", "v03:CT-IR2")
    assert a.vits[ME].rel[ADA] == b.vits[ME].rel[ADA] and a.story["bond"][f"{ME}>{ADA}"] == b.story["bond"][f"{ME}>{ADA}"]


def test_t05_memories_alone_weigh_on_shelter_and_not_on_desire():
    a, b = build(0, "deep", "v03"), build(0, "deep", "v03:CT-IR2")
    for w in (a, b):
        be(w, "controle")
    A, B = a.vits[ME], b.vits[ME]
    assert A.traits == B.traits and A.drives == B.drives and not {m.get("ref") for m in B.memories} & NIGHT_MEMORIES
    seen = phases.cues(a, A)
    assert seen["shadow"] > 0.3 and phases.cues(b, B)["shadow"] == 0
    x, y = phases.rates(a, A, seen), phases.rates(a, A, {**seen, "shadow": 0.0})
    assert x["recolhimento"][0] > y["recolhimento"][0] and x["limite"][0] > y["limite"][0]
    assert x["busca"][0] == y["busca"][0] and x["vitrine"][0] == y["vitrine"][0]


def test_t05_the_other_reading_exists_only_as_a_declared_hypothesis():
    h, k = content("v03:IR-H").story.rhythms[ME], content().story.rhythms[ME]
    assert "shadow" not in k["to"]["busca"] and "shadow" not in k["to"]["vitrine"] and h["to"]["busca"]["shadow"] > 0
    assert overlay.catalogue()["IR-H"]["kind"] == "ramo"


def test_t06_drives_alone_change_desire_and_leave_memory_alone():
    lo, hi = (build(0, "deep", "v03", tweak=tr.tuned(ME, drives={"romance": x, "adventure": x})) for x in (0.1, 0.8))
    for w in (lo, hi):
        be(w, "controle")
    f = lambda w: sum(clocks.covariates(w, w.vits[ME])[T.COURT].values())  # noqa: E731
    assert f(hi) > f(lo) and [m["text"] for m in lo.vits[ME].memories] == [m["text"] for m in hi.vits[ME].memories]
    assert phases.cues(lo, lo.vits[ME])["shadow"] == phases.cues(hi, hi.vits[ME])["shadow"]


def test_t07_both_together_equal_both_apart_at_the_start():
    """No hidden interaction: drives and memories enter different terms."""
    def reading(scenario, drive):
        w = build(0, "deep", scenario, tweak=tr.tuned(ME, drives={"romance": drive}))
        be(w, "controle")
        v = w.vits[ME]
        out = clocks.covariates(w, v)[T.COURT]
        return out["vontade de ser admirado"], phases.cues(w, v)["shadow"]
    a, m, d, both = reading("v03", 0.48), reading("v03:CT-IR2", 0.48), reading("v03", 0.8), reading("v03:CT-IR2", 0.8)
    assert both[0] - a[0] == pytest.approx((m[0] - a[0]) + (d[0] - a[0])) and both[1] == m[1] == 0 and d[1] == a[1]


def test_t08_states_change_with_time_and_leave_the_person_as_she_is():
    w = life()
    path = [e for e in w.story["log"] if e["kind"] == "fase"]
    assert path and all(e["frm"] != e["to"] and e["cause"] and e["who"] == [ME] for e in path)
    assert abs(sum(phases.spent(w, ME).values()) - 21) < 0.1
    v, sheet = w.vits[ME], w.content.vits[ME]
    assert v.traits0 == [sheet["traits"][k] for k in V.TRAITS]
    assert all(abs(x - y) < 0.05 for x, y in zip(v.traits, v.traits0))


def test_t09_raul_may_be_drawn_and_she_owes_him_nothing(town):
    a, b = town.vits[RAUL].rel[ME][V.ATTRACTION], town.vits[ME].rel[RAUL][V.ATTRACTION]
    assert a > 0.8 and b < 0.25
    town.vits[RAUL].bond(ME)[V.ATTRACTION] = 1.0
    engine.run_days(town, 3)
    assert town.vits[ME].rel[RAUL][V.ATTRACTION] < 0.3


def test_t09_her_attraction_can_grow_with_what_happens_but_not_with_money(town):
    me, him = town.vits[ME], town.vits[RAUL]
    s, a = town.content.story.moves["elogiar"], town.content.actions["elogiar"]
    start = me.rel[RAUL][V.ATTRACTION]
    phases.awaken(town, him, me, town.content.actions["dar_dinheiro"], town.content.story.moves["dar_dinheiro"], {ME: 0.9, RAUL: 0.9}, 1.0)
    phases.awaken(town, him, me, a, s, {ME: -0.3, RAUL: 0.9}, 1.0)
    assert me.rel[RAUL][V.ATTRACTION] == start
    for _ in range(12):
        phases.awaken(town, him, me, a, s, {ME: 0.6, RAUL: 0.6}, 1.0)
    calm = me.rel[RAUL][V.ATTRACTION] - start
    me.bond(RAUL)[V.ATTRACTION] = start
    be(town, "vitrine")
    for _ in range(12):
        phases.awaken(town, him, me, a, s, {ME: 0.6, RAUL: 0.6}, 1.0)
    seen = me.rel[RAUL][V.ATTRACTION] - start
    assert 0.1 < calm < seen and me.rel[RAUL][V.ATTRACTION] <= 0.76


def test_t10_ada_starts_from_her_own_feelings_and_her_own_no(town):
    assert min(town.vits[ME].rel[ADA][V.ATTRACTION], town.vits[ADA].rel[ME][V.ATTRACTION]) > 0.35
    assert phases.of(town, ADA) is None and phases.mind(town, town.vits[ADA])[1] is town.vits[ADA].drives
    a, s = town.content.actions["beijar"], moves.spec(town, "beijar")
    answers = []
    for p in town.content.story.phases:  # what Íris is living these days changes nothing in what Ada decides
        be(town, p)
        answers.append(moves.answer(town, town.vits[ADA], town.vits[ME], a, s))
    assert all(x == answers[0] for x in answers)


def test_t11_a_limit_set_in_a_scene_binds_the_other_person(town):
    """Until 29/12/2026 it bound whoever said no, and left the other one free to insist."""
    from vits.narrative import rules
    limits = [(s["id"], e["boundary"]) for s in town.content.seeds.values() for g in s.get("stages", s.get("stage", ()))
              for c in g.get("choices", g.get("choice", ())) for e in c["effects"] if "boundary" in e]
    assert len(limits) >= 6  # the others live in branch scenes, through the same effect
    for _, b in limits:
        if b["who"] not in town.vits or b["toward"] not in town.vits:
            continue
        town.story["wait"].clear()
        rules.apply(town, {"id": "teste", "required": [], "guests": []}, [b["who"], b["toward"]], [{"boundary": b}])
        assert list(town.story["wait"]) == [f"{b['toward']}>{b['who']}"]
        assert town.story["log"][-1]["who"] == [b["who"], b["toward"]]


def test_t11_a_no_from_her_or_to_her_holds_in_every_state(town):
    for one, two in ((RAUL, ME), (ME, ADA)):
        moves.boundary(town, one, two, 20, "teste")
        for p in town.content.story.phases:
            be(town, p)
            assert not clocks.possible(town, town.vits[one], town.vits[two])


def test_t11_a_later_refusal_never_shortens_a_limit(town):
    him, me = town.vits[RAUL], town.vits[ME]
    moves.boundary(town, RAUL, ME, 40, "teste")
    until = town.story["wait"][f"{RAUL}>{ME}"]
    moves.declined(town, him, me, town.content.actions["beijar"], moves.spec(town, "beijar"), {"p": 0.4, "terms": [["teste", -1.0]]})
    assert town.story["wait"][f"{RAUL}>{ME}"] == until
    moves.leave_word(town, him, me, town.content.actions["conversar"])
    assert town.story["wait"][f"{RAUL}>{ME}"] == until
    before = len(town.story["log"])
    moves.word_read(town, {"v": RAUL, "x": ME, "a": "beijar", "until": town.time + 60})
    assert town.story["wait"][f"{RAUL}>{ME}"] == until and len(town.story["log"]) == before


def test_t11_a_limit_undoes_what_was_arranged_before(town):
    from vits.story import dates
    him, me = town.vits[RAUL], town.vits[ME]
    dates.book(town, him, me, "passeio", "lugar.orla", town.time + 600, town.time + 680)
    dates.book(town, town.vits[ADA], me, "passeio", "lugar.orla", town.time + 900, town.time + 980)
    moves.boundary(town, RAUL, ME, 20, "teste")
    assert [{d["v"], d["x"]} for d in town.story["date"].values()] == [{ADA, ME}]
    assert not any(a["kind"] == "encontro" for a in him.appointments)
    engine.run_days(town, 1)
    assert not engine.problems(town)


def test_t11_no_state_answers_yes_for_her(town):
    a, s = town.content.actions["beijar"], moves.spec(town, "beijar")
    man = town.vits[RAUL]
    town.vits[ME].bond(RAUL)[V.ATTRACTION] = 0.0
    be(town, "busca")
    assert phases.warmth(town, town.vits[ME], man, a) == 0
    be(town, "limite")
    assert phases.warmth(town, town.vits[ME], man, a) < -1


def test_t12_what_raul_feels_reaches_others_only_by_a_path():
    w = life("v03:IR-C", 2, 21)
    for vid, mind in w.story["know"].items():
        for fid, k in mind.items():
            assert k["how"] and (k["how"] not in secrets.HEARSAY or k["from"] in w.vits)
    assert not engine.problems(w)


def test_t13_the_old_character_is_still_there_to_the_last_bit():
    """Version 0.2 is checked by tests/golden.py. Here, the sheet and the opening of the previous Íris."""
    c = content("v03:CF-IR0")
    v = c.vits[ME]
    assert (v["traits"]["impulsivity"], v["drives"]["romance"], v["drives"]["security"]) == (0.10, 0.32, 0.92)
    w = life("v03:CF-IR0", 1, 5)
    assert "phase" not in w.story and not any(e["kind"] == "fase" for e in w.story["log"])


@pytest.mark.parametrize("mode", ["deep", "lite"])
def test_t14_saving_in_the_middle_of_a_state_changes_no_future(mode):
    a = snapshot.clone(life("v03", 3, 6, mode))
    b, _ = snapshot.load(json.loads(json.dumps(json.loads(snapshot.to_json(a)))))
    for w in (a, b):
        engine.run_days(w, 4)
    assert snapshot.digest(a) == snapshot.digest(b) and a.story["phase"] == b.story["phase"]


def test_t14_a_story_saved_before_states_existed_still_runs():
    w = snapshot.clone(life("v03", 1, 5))
    del w.story["phase"]
    engine.run_days(w, 2)
    assert not engine.problems(w) and phases.name(w, ME) == ""


def test_t15_there_is_no_written_cycle():
    w = build(0, "deep", "v03")
    r = w.content.story.rhythms[ME]
    for now in r["to"]:
        be(w, now)
        assert set(phases.rates(w, w.vits[ME])) == set(r["to"]) - {now}
    walks = []
    for s in range(6):
        w = life("v03", s, 12)
        walks.append(tuple(e["to"] for e in w.story["log"] if e["kind"] == "fase"))
    assert len(set(walks)) == 6
    after = {}
    for x in walks:
        for a, b in zip(x, x[1:]):
            after.setdefault(a, set()).add(b)
    assert max(len(z) for z in after.values()) >= 3


def test_t16_the_doctor_is_the_same_doctor_in_every_state(town):
    from vits.behavior.moment import Moment
    v = town.vits[ME]
    duty = set()
    for p in town.content.story.phases:
        be(town, p)
        duty.add((Moment(town, v).duty, tuple(v.traits), tuple(v.drives), v._cache.control))
        for aid in ("trabalhar", "cuidar_da_casa"):
            a = town.content.actions[aid]
            assert phases.warmth(town, v, town.vits[RAUL], a) == 0
    assert len(duty) == 1 and v.traits[V.TRAIT_IX["conscientiousness"]] == 0.90


def test_t17_high_desire_is_not_a_problem_by_itself(town):
    s = phases.of(town, ME)
    day = 1440
    s["acts"] = [[town.time + k * day, 0, RAUL] for k in range(12)]
    assert phases.pattern(town, ME)["unwanted"] is False
    s["acts"] = [[town.time + k * 3 * day, 1, RAUL] for k in range(5)]
    assert phases.pattern(town, ME)["again"] == 4 and phases.pattern(town, ME)["unwanted"] is False  # never tried to stop
    town.story["log"].append({"id": -1, "t": town.time + 4 * day, "kind": "fase", "who": [ME], "frm": "busca", "to": "limite", "cause": "teste"})
    assert phases.pattern(town, ME)["unwanted"] is True


def test_any_adult_may_receive_a_rhythm_and_no_child_can():
    c = content()
    c2 = overlay.copy.copy(c)
    c2.story = overlay.copy.copy(c.story)
    c2.story.rhythms = {"vit.yara": c.story.rhythms[ME]}
    assert not phases.inspect(c2)
    c2.story.rhythms = {"vit.lia": c.story.rhythms[ME]}
    assert phases.inspect(c2)


def test_whoever_has_no_rhythm_keeps_the_very_same_mind(town):
    for vid, v in town.vits.items():
        if vid != ME:
            assert phases.mind(town, v) == (v.traits, v.drives) and phases.closeness(town, vid) == 1.0
    assert state.feel(town, ME, ADA, T.ATTACHMENT) > 0 and bonds.love(town, ME, "vit.luca") > 0.4


def test_t03_the_content_check_refuses_an_authored_couple_of_relatives():
    c = content()
    c2 = overlay.copy.copy(c)
    c2.story = overlay.copy.copy(c.story)
    c2.story.ties = {**c.story.ties, "vit.iris|vit.gael": {"a": "vit.gael", "b": ME, "kind": "aproximacao", "years": 0}}
    assert not overlay.inspect(c) and any("parentes" in x for x in overlay.inspect(c2))


@pytest.mark.parametrize("scenario,seed", [("v03:YI-C", 1), ("v03", 8)])
def test_t11_nobody_crosses_a_standing_limit_in_a_whole_life(scenario, seed):
    """The person who set it may still change their mind and invite. The other one may not."""
    w, until = life(scenario, seed, 28), {}
    for e in w.story["log"]:
        if e["kind"] == "limite":
            setter, bound = e["who"]
            until[bound, setter] = max(until.get((bound, setter), 0), e["t"] + e["days"] * 1440)
        elif e["kind"] in ("contato", "recusa", "encontro") and (e["kind"] == "encontro" or w.content.actions[e["act"]].adult):
            assert until.get(tuple(e["who"][:2]), 0) <= e["t"]
