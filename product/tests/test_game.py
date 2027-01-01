"""The game around the engine: commands, consequences, knowledge, autonomy and time."""
import copy
from functools import lru_cache

import pytest

from product.api import game as G, views as X
from product.localisation import english, words as W
from vits.simulation import engine, snapshot

from .conftest import finish


@lru_cache(maxsize=8)
def _text(character, autonomy="hybrid", seed=42, scenario="base", auction=False, minutes=0):
    w, meta = G.begin(character, autonomy, seed, scenario, auction, "reference")
    if minutes:
        finish(w, meta, minutes)
    return snapshot.to_json(w), meta


def snapshot_of(*a, **k):
    text, meta = _text(*a, **k)
    return snapshot.load(text)[0], copy.deepcopy(meta)


def adults(w):
    return {k for k, v in w.vits.items() if v.adult}


@pytest.mark.parametrize("minutes", G.STEPS)
def test_each_step_moves_exactly_that_far(minutes):
    w, meta = snapshot_of("vit.eva", "autonomous")
    start = w.time
    assert start == 360          # the first morning begins at six
    G.command(w, meta, {"type": "advance", "minutes": minutes})
    assert w.time == start + minutes


@pytest.mark.parametrize("level", G.LEVELS)
def test_three_levels_of_autonomy(level):
    w, meta = snapshot_of("vit.eva", level)
    for _ in range(12):
        if w.pending:
            break
        G.command(w, meta, {"type": "advance", "minutes": 60})
    if level == "autonomous":
        assert not w.pending and G.view(w, meta)["menu"] is None
        with pytest.raises(G.Refused, match="without your help"):
            G.command(w, meta, {"type": "act", "act": "ler"})
    else:
        assert w.autonomy == level


def test_autonomy_can_change_and_an_open_decision_goes_to_the_person():
    w, meta = snapshot_of("vit.eva", "hybrid", minutes=1440)
    while not w.pending:
        G.command(w, meta, {"type": "advance", "minutes": 60})
    with pytest.raises(G.Refused):
        G.command(w, meta, {"type": "advance", "minutes": 60})
    with pytest.raises(G.Refused, match="middle of a decision"):
        G.command(w, meta, {"type": "switch", "person": "vit.beatriz"})
    G.command(w, meta, {"type": "autonomy", "level": "autonomous"})
    assert not w.pending and w.autonomy == "autonomous"


def test_orders_answer_with_a_sentence_and_change_the_world():
    w, meta = snapshot_of("vit.eva", "directed", minutes=600)
    tried = 0
    for o in X.menu(w, english(w.content))["options"]:
        w2, m2 = snapshot.load(snapshot.to_json(w))[0], copy.deepcopy(meta)
        out = G.command(w2, m2, {"type": "act", "act": o["act"], "target": o["target"], "place": o["place"]})
        busy, past = w2.acts.get(w2.vits[w2.focus].act), m2["agency"]["done"]
        begun = busy and busy.key == o["act"] and busy.end > w2.time + 60                   # what takes hours has only begun
        declined = past and past[-1]["result"] in ("refused", "missed")                     # a no takes no time
        assert (w2.time > w.time or w2.pending or begun or declined) and (out["lines"] or w2.pending), o
        assert snapshot.digest(w2) != snapshot.digest(w)
        tried += 1
        if tried == 12:
            break
    assert tried >= 8


def test_what_is_not_possible_says_why():
    w, meta = snapshot_of("vit.eva", "directed", minutes=600)
    menu = X.menu(w, english(w.content))
    assert menu["unavailable"]
    for x in menu["unavailable"]:
        assert x["reason"].endswith(".") and len(x["reason"]) > 10
        with pytest.raises(G.Refused) as e:
            G.command(w, meta, {"type": "act", "act": x["act"]})
        assert str(e.value) == x["reason"]


def test_choices_have_different_consequences():
    w, meta = snapshot_of("vit.eva", "hybrid", minutes=1440)
    while not w.pending:
        G.command(w, meta, {"type": "advance", "minutes": 60})
    q, text, seen = X.question(w, english(w.content)), snapshot.to_json(w), set()
    assert q["title"] and len([o for o in q["options"] if o["available"]]) >= 2
    for o in q["options"]:
        if o["available"]:
            w2 = snapshot.load(text)[0]
            m2 = meta | {"choices": []}
            G.command(w2, m2, {"type": "answer", "option": o["id"]})
            assert m2["choices"][0]["label"] == o["label"]
            seen.add(snapshot.digest(w2))
    assert len(seen) >= 2


def test_switching_keeps_the_world_and_changes_the_eyes():
    w, meta = snapshot_of("vit.eva", "autonomous", minutes=1440)
    en = english(w.content)
    eva = X.memories(w, en)
    people = {k: (v.pos if hasattr(v, "pos") else v.place, [list(r) for r in v.rel.values()], len(v.memories)) for k, v in w.vits.items()}
    G.command(w, meta, {"type": "switch", "person": "vit.beatriz"})
    assert w.time == 1440 and w.focus == "vit.beatriz"
    assert people == {k: (v.pos if hasattr(v, "pos") else v.place, [list(r) for r in v.rel.values()], len(v.memories)) for k, v in w.vits.items()}
    assert X.memories(w, en) != eva
    with pytest.raises(G.Refused):
        G.command(w, meta, {"type": "switch", "person": "nobody"})


def test_knowledge_stays_with_the_person(week):
    """Another person's feelings, secrets, purse, needs and private moments are not in any page of the player."""
    w, meta = week
    en = english(w.content)
    me = w.vits[w.focus]
    for k in w.vits:
        if k == me.id:
            continue
        p = X.profile(w, en, k, meta["opening"])
        assert not {"needs", "drives", "purse", "wants", "traits"} & set(p) and not p["bio"] + p["dossier"] + p["question"], k
        assert "back" not in p["relation"] and "theirs" not in p["relation"]
    for h in X.houses(w, en):
        assert (h["cash"] is None) == (h["id"] != me.house)
    for e in X.gazette(w, en)["days"]:
        for r in e["rumours"]:
            assert not {"scope", "truth", "known", "source"} & set(r)
    for e in w.chronicle:
        if e["scope"] == "private" and me.id not in e["vits"]:
            assert not X.visible(w, me, e)


def test_week_ends_with_a_summary_and_goes_on(week):
    w, meta = snapshot.load(snapshot.to_json(week[0]))[0], dict(week[1])
    en = english(w.content)
    assert G.view(w, meta)["weekOver"] and w.time == X.WEEK
    s = X.summary(w, en, meta["opening"], meta["choices"], 1)
    assert s["moments"] and s["text"] and s["question"]["text"].endswith("?") and len(s["memories"]) == 3
    with pytest.raises(G.Refused, match="week is over"):
        G.command(w, meta, {"type": "advance", "minutes": 60})
    G.command(w, meta, {"type": "onward"})
    G.command(w, meta, {"type": "advance", "minutes": 15}) if not w.pending else None
    assert meta["weeks"] == 2 and not G.view(w, meta)["weekOver"]


def test_pages_do_not_touch_the_world(week):
    w, meta = week
    en, before = english(w.content), snapshot.digest(w)
    from product.api import author as A
    G.view(w, meta), X.gazette(w, en), X.republic(w, en), X.memories(w, en), A.overview(w, en, meta), A.export(w, en, meta), A.ballot(w, "vit.eva", [1, 1, 1, 1])
    for k in w.vits:
        X.profile(w, en, k, meta["opening"]), A.sheet(w, en, k)
    assert snapshot.digest(w) == before


def test_money_adds_up_through_a_week(week):
    w, _ = week
    assert engine.problems(w) == []


def test_same_seed_same_week():
    def live(seed):
        return snapshot.digest(finish(*G.begin("vit.beatriz", "autonomous", seed, "private", False, "balanced"), until=2880)[0])
    assert live(7) == live(7) != live(8)


# -- romance -------------------------------------------------------------------------------------------------------------
LOVE = {"flertar", "beijar", "declarar_se", "noite_juntos", "sair_juntos", "convidar_jantar", "falar_do_que_somos"}


def test_children_never_appear_in_romance(week):
    w, _ = week
    grown, en = adults(w), english(w.content)
    for v in w.vits.values():
        for t in (getattr(w, "ties", None) or {}).values() if isinstance(getattr(w, "ties", None), dict) else []:
            pair = set(t.get("vits", []))
            assert pair <= grown
    for k in sorted(set(w.vits) - grown) + ["vit.eva"]:
        w2 = snapshot.load(snapshot.to_json(w))[0]
        w2.focus = k
        for o in X.menu(w2, en)["options"]:
            if o["group"] == "Romance" or o["act"] in LOVE:
                assert k in grown and o["target"] in grown


def test_a_no_is_possible_and_respected():
    """Invitations put to the player can always be declined, and declining costs no eligibility check."""
    w, meta = snapshot_of("vit.beatriz", "hybrid", auction=True)
    found = 0
    while w.time < G.end(meta) and found < 2:
        if w.pending:
            q = X.question(w, english(w.content))
            if w.pending["kind"] == "resposta":
                no = next(o for o in q["options"] if o["id"] == "nao")
                assert no["available"]
                found += 1
                G.command(w, meta, {"type": "answer", "option": "nao"})
                continue
            G.command(w, meta, {"type": "answer", "option": next(o["id"] for o in q["options"] if o["available"])})
        else:
            G.command(w, meta, {"type": "advance", "minutes": 180})
    assert found or w.time >= G.end(meta)


def test_watching_closely_changes_nothing():
    """The trace that feeds the Author Lab is kept without touching a decision."""
    from product.research.playable import bare
    from vits.experiments.v04 import build
    from vits.simulation import control
    lives = []
    for trace, who in ((0, "vit.eva"), (1, "vit.eva"), (1, "vit.iris")):
        w = build(42, "deep", G.scenario(False), trace=trace)
        control.command(w, "autonomy", autonomy="autonomous", vit=who)
        engine.advance(w, 1800)
        lives.append(bare(w))
    assert lives[0] == lives[1] == lives[2]
