"""Story layer: chronology, kinship, consent, what each person may know, and nothing without a cause."""
import copy
from functools import lru_cache

import pytest

from vits import vocab as V
from vits.simulation import control, engine, snapshot
from vits.simulation.scenario import build
from vits.society import encounters, relations
from vits.story import bonds, clocks, couples, hooks, moves, narrator, secrets, state, terms as T

DAY = 1440


@lru_cache(maxsize=2)
def season(seed=4, days=28):
    """A month of the neutral scenario, shared by the tests that only read it."""
    w = build(seed, "deep", "v03")
    engine.run_days(w, days)
    return w


@pytest.fixture
def town():
    return build(0, "deep", "v03")


# -- chronology and kinship ---------------------------------------------------------------------------------------------
def test_the_marriages_have_the_years_the_author_gave_them(town):
    assert round(state.years(town, state.tie(town, "vit.raul", "vit.yara"))) == 34
    assert round(state.years(town, state.tie(town, "vit.ivo", "vit.marta"))) == 23


def test_nobody_loved_anybody_before_coming_of_age(town):
    for key, t in town.story["tie"].items():
        years = state.years(town, t)
        for x in (t["a"], t["b"]):
            assert town.vits[x].age - years >= 17.95, (key, x, years)


def test_nobody_remembers_a_time_before_their_birth(town):
    for m in town.content.story.memories:
        v = town.vits.get(m["who"])
        if v:
            assert v.age - m.get("years", 0) >= 2, m["id"]


def test_biological_parents_were_adults_and_alive_in_the_calendar(town):
    for child, parents in town.content.story.biology.items():
        for p in parents:
            if child in town.vits and p in town.vits:
                assert town.vits[p].age - town.vits[child].age >= 18, (child, p)


def test_sol_and_lua_share_one_parent_and_the_city_does_not_know(town):
    bio = town.content.story.biology
    assert set(bio["vit.sol"]) & set(bio["vit.lua"]) == {"vit.gael"}
    assert "vit.gael" not in town.vits["vit.sol"].parents          # the legal family is another thing
    assert not secrets.is_public(town, "pai.sol") and secrets.certainty(town, "vit.sol", "pai.sol") == 0


def test_hidden_blood_closes_the_door_even_between_adults(town):
    a, b = town.vits["vit.sol"], town.vits["vit.lua"]
    a.age, b.age = 30, 31
    town.kin.clear()
    assert hooks.blood(town, a.id, b.id) and not relations.can_romance(town, a, b)


def test_minors_are_outside_every_romantic_door(town):
    young = [v for v in town.vits.values() if v.age < 18]
    assert young
    for v in young:
        assert clocks.prospects(town, v) == [] and state.ties_of(town, v.id) == []
        assert not any(clocks.may(town, x, v) or clocks.may(town, v, x) for x in town.vits.values())


# -- direction ------------------------------------------------------------------------------------------------------------
def test_a_bond_is_two_different_feelings(town):
    ty = [bonds.full(town, *p) for p in (("vit.noa", "vit.tomas"), ("vit.tomas", "vit.noa"))]
    assert ty[0]["trust"] != ty[1]["trust"]
    before = list(state.row(town, "vit.yara", "vit.raul"))
    bonds.wound(town, "vit.raul", "vit.yara", 0.3)
    assert state.row(town, "vit.yara", "vit.raul") == before


def test_love_and_resentment_live_in_the_same_person(town):
    r = town.vits["vit.raul"].rel_to("vit.yara")
    assert r[V.AFFECTION] > 0.5 and r[V.RESENTMENT] > 0.3 and state.feel(town, "vit.raul", "vit.yara", T.ATTACHMENT) > 0.85


def test_the_same_affair_is_remembered_differently(town):
    texts = {m["who"]: m["text"] for m in town.content.story.memories if {m["who"], *m.get("about", ())} >= {"vit.ivo", "vit.yara"}}
    assert set(texts) >= {"vit.ivo", "vit.yara"} and texts["vit.ivo"] != texts["vit.yara"]


# -- consent ---------------------------------------------------------------------------------------------------------------
def test_who_is_not_attracted_never_says_yes_to_a_kiss(town):
    """Wanting it does not change the answer of somebody who cannot want it back."""
    v, x, a = town.vits["vit.raul"], town.vits["vit.marta"], town.content.actions["beijar"]
    town.content = copy.copy(town.content)
    town.content.story = copy.copy(town.content.story)
    town.content.story.drawn = {**town.content.story.drawn, x.id: {"to": ()}}
    v.rel_to(x.id)[V.ATTRACTION] = 1.0
    x.rel_to(v.id)[V.AFFECTION] = 1.0
    assert encounters.respond(town, x, v, a)["p"] < 1e-9


def test_a_refusal_closes_the_door_and_each_one_for_longer(town):
    v, x, a = town.vits["vit.raul"], town.vits["vit.iris"], town.content.actions["convidar_cafe"]
    waits = []
    for _ in range(3):
        moves.declined(town, v, x, a, town.content.story.moves[a.id], {"yes": False, "p": 0.05, "terms": [("não quero", -3.0)]})
        waits.append(town.story["wait"]["vit.raul>vit.iris"] - town.time)
    assert waits == sorted(waits) and waits[0] > DAY and waits[2] > waits[0]
    assert x.id not in clocks.prospects(town, v)


def test_insisting_on_a_big_question_makes_the_answer_firmer(town):
    """Asking again is not another draw of the same lot: with every no, the next yes is less likely."""
    v, x, a = town.vits["vit.luca"], town.vits["vit.nina"], town.content.actions["tentar_reconciliacao"]
    chance = []
    for _ in range(4):
        r = encounters.respond(town, x, v, a)
        chance.append(sum(z for _, z in r["terms"]))
        moves.declined(town, v, x, a, town.content.story.moves[a.id], {"yes": False, "p": 0.1, "terms": [("o motivo do fim", -3.0)]})
    assert all(p > q + 1 for p, q in zip(chance, chance[1:3])) and chance[3] < chance[2]


def test_one_accepted_dinner_does_not_restore_a_couple(town):
    t = state.tie(town, "vit.luca", "vit.nina")
    moves.reach(town, town.vits["vit.luca"], town.vits["vit.nina"], T.DATE, "um jantar", 1.0)
    assert t["kind"] == T.PAST and 0 < t["thaw"] < 0.5


def test_money_does_not_buy_an_answer(town):
    """The gift changes the wallet and maybe the opinion, but no term of the answer reads the amount."""
    v, x, a = town.vits["vit.gael"], town.vits["vit.nina"], town.content.actions["convidar_jantar"]
    poor = encounters.respond(town, x, v, a)
    town.ledger.post(town.time, "ext.fornecedores", x.id, 500000, "presentes", "teste")
    town.ledger.post(town.time, "ext.fornecedores", v.id, 900000, "presentes", "teste")
    assert encounters.respond(town, x, v, a)["terms"] == poor["terms"]


def test_every_new_step_had_two_people_in_it():
    w = season()
    asked = {(e["act"], *e["who"]) for e in w.story["log"] if e["kind"] == "contato"}
    kisses = [e for e in w.story["log"] if e["kind"] == "passo" and e["rung"] == T.KISS]
    for e in kisses:
        assert any(k[0] in ("beijar", "tentar_reconciliacao", "noite_juntos") and set(k[1:]) == set(e["who"]) for k in asked) or "cena" in e, e


def test_a_message_waits_to_be_read_and_may_still_be_refused(town):
    w = town
    v, x = w.vits["vit.ada"], w.vits["vit.iris"]
    assert x.asleep
    moves.leave_word(w, v, x, w.content.actions["mensagem"])
    asked = x.stats["asked"]
    assert w.story["wait"]["vit.ada>vit.iris"] > w.time          # nobody writes twice before an answer
    until = w.story["wait"]["vit.ada>vit.iris"]
    engine.advance(w, until + 60)
    assert w.story["wait"].get("vit.ada>vit.iris", 0) != until
    said = [e for e in w.story["log"] if e["who"][:2] == ["vit.ada", "vit.iris"] and e.get("act") == "mensagem"]
    assert said and (x.stats["asked"] > asked or said[0].get("unanswered"))


# -- knowledge ---------------------------------------------------------------------------------------------------------------
def test_the_affair_starts_known_only_by_the_two(town):
    assert {v for v in town.vits if secrets.certainty(town, v, "caso.ivo.yara") > 0.5} == {"vit.ivo", "vit.yara"}
    for hurt in ("vit.raul", "vit.marta"):
        assert secrets.level(town.story["know"][hurt].get("caso.ivo.yara")) in (T.UNAWARE, T.SUSPECTS)


def test_hearsay_never_becomes_knowledge(town):
    for _ in range(40):
        secrets.learn(town, "vit.rosa", "caso.ivo.yara", 0.9, "contaram", "vit.celia")
    k = town.story["know"]["vit.rosa"]["caso.ivo.yara"]
    assert k["p"] <= town.p.rumour_ceiling + 1e-9 and secrets.level(k) == T.BELIEVES
    secrets.learn(town, "vit.rosa", "caso.ivo.yara", 1.0, "prova")
    assert secrets.level(k) == T.KNOWS


def test_children_do_not_hear_about_affairs(town):
    for child in (v.id for v in town.vits.values() if v.age < secrets.INNOCENT):
        assert not secrets.learn(town, child, "caso.ivo.yara", 1.0, "prova")
        assert secrets.certainty(town, child, "caso.ivo.yara") == 0


def test_whoever_knows_something_new_has_a_source():
    """No omniscience: every certainty that appeared during the run has a way in, and a way in needs somebody who had it."""
    w, first = season(), build(4, "deep", "v03")
    learned = {(e["who"][0], e["fid"]) for e in w.story["log"] if e["kind"] == "soube"}
    told = {(p[3], p[1]) for p in w.story["path"]}
    for vid, mind in w.story["know"].items():
        for fid, k in mind.items():
            old = first.story["know"][vid].get(fid)
            if old is not None and k["p"] <= old["p"] + 1e-9 or k["p"] < 0.12:
                continue
            assert k["how"], (vid, fid)
            assert (vid, fid) in learned or (vid, fid) in told or old is not None or secrets.fact(w, fid).get("born") is not None or vid in secrets.fact(w, fid).get("pair", ()), (vid, fid, k)
    for t, fid, teller, ear, p, *_ in w.story["path"]:
        assert p > 0 and teller != ear


def test_a_false_story_stays_false(town):
    fid = secrets.rumour(town, "vit.davi", "vit.eva", "vit.celia")
    secrets.learn(town, "vit.ines", fid, 0.9, "boato", "vit.celia")
    assert not secrets.is_true(secrets.fact(town, fid)) and state.tie(town, "vit.davi", "vit.eva") is None


# -- memory, layers and hysteresis ----------------------------------------------------------------------------------------------
def test_authored_memories_survive_a_month():
    w = season()
    kept = {m.get("ref") for v in w.vits.values() for m in v.memories}
    strong = [m for m in w.content.story.memories if m["importance"] >= 0.8 and m["who"] in w.vits]
    assert strong and all(m["id"] in kept for m in strong)


def test_the_way_out_of_a_crisis_is_not_the_way_in():
    """The same tension reads differently for a couple that was fine and for one that was already worn."""
    def climate_at(start, tension):
        w = build(0, "deep", "v03")
        t = state.tie(w, "vit.ivo", "vit.marta")
        t["climate"], t["entered"] = start, w.time - 40 * DAY
        real, couples.measure = couples.measure, lambda w, t: (0.6, tension)
        try:
            couples.read(w, t)
        finally:
            couples.measure = real
        return t["climate"]
    middle = couples.WORN_AT
    assert climate_at(T.STABLE, middle) == T.STABLE and climate_at(T.WORN, middle) == T.WORN
    assert climate_at(T.STABLE, middle + 0.1) == T.WORN and climate_at(T.WORN, middle - 0.1) != T.WORN


def test_attachment_outlives_a_quarrel(town):
    a = state.feel(town, "vit.yara", "vit.raul", T.ATTACHMENT)
    for _ in range(5):
        bonds.meet(town, "vit.yara", "vit.raul", -0.8, 1.0, 0.0)
    assert state.feel(town, "vit.yara", "vit.raul", T.ATTACHMENT) > 0.9 * a


def test_no_climate_changes_without_a_cause(town):
    t = state.tie(town, "vit.raul", "vit.yara")
    with pytest.raises(ValueError):
        state.climate(town, t, T.CONFLICT if t["climate"] != T.CONFLICT else T.WORN, "")
    for x in season().story["tie"].values():
        assert all(h[4] for h in x["history"])


def test_a_month_leaves_no_broken_rule():
    assert engine.problems(season()) == []


# -- identity is not character -----------------------------------------------------------------------------------------------------
def mirrored(w):
    """The same city with every gender and every orientation exchanged: who may love whom stays as it was."""
    swap = {"f": "m", "m": "f"}
    w.content = copy.copy(w.content)
    w.content.story = copy.copy(w.content.story)
    w.content.story.drawn = {k: {**v, "to": tuple(swap[g] for g in v["to"])} for k, v in w.content.story.drawn.items()}
    for v in w.vits.values():
        v.card = {**v.card, "gender": swap[v.card["gender"]]}
    return w


def test_gender_and_orientation_are_only_about_attraction():
    """In the mirrored city everybody lives exactly the same ten days. Any difference would be a prejudice of the engine."""
    a, b = (build(3, "deep", "v03:IR-D", trace=0) for _ in range(2))
    mirrored(b)
    for w in (a, b):
        engine.run_days(w, 10)
    log = [[(e["t"], e["kind"], e["who"], e.get("act"), e.get("q")) for e in w.story["log"]] for w in (a, b)]
    assert len(log[0]) > 100 and log[0] == log[1] and a.story["bond"] == b.story["bond"]


# -- replay, saving, modes ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("mode", ["lite", "deep"])
def test_a_saved_story_has_the_same_future(mode):
    w = build(6, mode, "v03:IR-D+T-A")
    engine.run_days(w, 5.4)
    other, warnings = snapshot.load(snapshot.to_json(w))
    assert warnings == []
    for x in (w, other):
        engine.advance(x, x.time + 3 * DAY)
    assert snapshot.digest(w) == snapshot.digest(other)


def test_saving_keeps_messages_and_dates_still_open():
    w = build(6, "deep", "v03:IR-D")
    v, x = w.vits["vit.ada"], w.vits["vit.iris"]
    moves.leave_word(w, v, x, w.content.actions["convidar_cafe"])
    from vits.story import dates
    assert dates.plan(w, w.vits["vit.davi"], w.vits["vit.ines"], "cafe")
    other, _ = snapshot.load(snapshot.to_json(w))
    assert other.story["date"] == w.story["date"] and other.story["date"]
    for y in (w, other):
        engine.advance(y, y.time + 4 * DAY)
    assert snapshot.digest(w) == snapshot.digest(other)


def test_the_answer_of_the_player_survives_a_save():
    w = build(2, "deep", "v03")
    w.focus, w.autonomy = "vit.iris", "guided"
    v, x = w.vits["vit.raul"], w.vits["vit.iris"]
    for p in (v, x):
        if p.act is not None:
            from vits.behavior.activities import interrupt
            interrupt(w, p, "teste")
    w.move(v, "lugar.feira"), w.move(x, "lugar.feira")
    from vits.behavior.options import Option
    a = w.content.actions["puxar_assunto"]
    assert encounters._hold(w, v, x, Option(a, "lugar.feira", target=x.id, story=w.content.story.moves[a.id]))
    other, _ = snapshot.load(snapshot.to_json(w))
    assert other.pending == w.pending and other.pending["kind"] == "resposta" and other.pending["from"] == v.id


def test_changing_modes_back_and_forth_changes_no_feeling():
    a, b = (build(7, "deep", "v03") for _ in range(2))
    for w in (a, b):
        engine.run_days(w, 3)
    for m in ("lite", "deep", "lite", "deep"):
        control.set_mode(b, m)
    for w in (a, b):
        engine.advance(w, w.time + DAY)
    assert a.story["bond"] == b.story["bond"] and a.story["log"] == b.story["log"]


def test_the_order_people_were_written_in_does_not_matter():
    def go(turned):
        w = build(5, "deep", "v03")
        if turned:
            w.vits = {k: w.vits[k] for k in reversed(list(w.vits))}
            w.story["know"] = {k: w.story["know"][k] for k in reversed(list(w.story["know"]))}
            w.story["tie"] = {k: w.story["tie"][k] for k in reversed(list(w.story["tie"]))}
        engine.run_days(w, 6)
        return [(e["t"], e["kind"], e["who"], e.get("act")) for e in w.story["log"]]
    assert go(False) == go(True)


def test_layers_of_canon_are_marked(town):
    f = town.content.story.facts
    assert {x["canon_status"] for x in f.values()} <= {"original", "approved", "provisional", "rejected", "unresolved"}
    assert f["noite.amalia_teo"]["canon_status"] == f["chave.amalia"]["canon_status"] == "unresolved"
    assert not any("ramo" in str(x.get("_file", "")) for x in f.values())


# -- the narrator --------------------------------------------------------------------------------------------------------------------------
def test_the_narrator_only_uses_words_and_names_it_was_given(town):
    assert narrator.inspect(town.content) == []


def test_every_entry_can_be_told_without_holes():
    w = snapshot.clone(season())
    told = 0
    for e in w.story["log"]:
        text = narrator.line(w, e)
        if text:
            told += 1
            assert not any(z in text for z in "{}") and "None" not in text and "vit." not in text and "lugar." not in text, text
            assert text.rstrip()[-1] in ".!?…”\"", text
    assert told > 100


def test_the_narrator_changes_nothing_that_happened():
    a, b = snapshot.clone(season()), season()
    for e in a.story["log"]:
        narrator.line(a, e)
    for part in ("bond", "tie", "know", "path"):
        assert a.story[part] == b.story[part]
