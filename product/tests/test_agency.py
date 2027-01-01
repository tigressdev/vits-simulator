"""What the player may ask for, what the others answer, and the queue between the two."""
import copy
import random
from functools import lru_cache

import pytest

from product import agency as A, civic
from product.agency import catalogue as C, follow as F, reach as R
from product.api import game as G, views as X
from product.localisation import english, words as W
from vits import vocab as V
from vits.simulation import engine, snapshot
from vits.society import relations

from .conftest import INTERNAL, PORTUGUESE, texts
from .test_game import snapshot_of

B, E, TOM = "vit.beatriz", "vit.eva", "vit.tomas"
PAIRS = [(B, E), ("vit.nina", "vit.tomas"), ("vit.noa", "vit.teo")]


def do(w, meta, kind, **args):
    return G.command(w, meta, {"type": kind, **args})


def live(w, meta, minutes):
    """Time passes; decisions of the story are left to the person."""
    until = w.time + minutes
    while w.time < until:
        if w.pending:
            do(w, meta, "answer", option="")
        else:
            do(w, meta, "advance", minutes=max(s for s in G.STEPS if s <= max(15, until - w.time)))
    while w.pending:
        do(w, meta, "answer", option="")


def through(w, meta, item=0, days=6):
    """Follow a request to its end, whatever gets in between."""
    until = w.time + days * 1440
    item = item or meta["agency"]["queue"][0]["id"]
    while any(i["id"] == item for i in meta["agency"]["queue"]) and w.time < until:
        if w.pending:
            do(w, meta, "answer", option="")
        elif w.time >= G.end(meta):
            do(w, meta, "next") if "next" in G.COMMANDS else meta.__setitem__("weeks", meta["weeks"] + 1)
        else:
            before = w.time
            do(w, meta, "carry", item=item)
            if w.time == before and not w.pending:
                live(w, meta, 15)
    return next((d for d in meta["agency"]["done"] if d["id"] == item), None)


def moves(w, meta, x):
    return {m["id"]: m for g in C.page(w, meta, w.vits[w.focus], w.vits[x])["groups"] for m in g["moves"]}


@lru_cache(maxsize=4)
def _met(a, b, seed):
    """Two strangers after a successful introduction through somebody that both know."""
    w, meta = snapshot_of(a, "hybrid", seed=seed, minutes=600)
    yes, F.willing = F.willing, lambda *x, **k: (True, "")
    try:
        for _ in range(4):
            if R.acquainted(w, w.vits[a], w.vits[b]):
                break
            if not meta["agency"]["queue"] and not meta["agency"]["errands"]:
                via = R.mutual(w, w.vits[a], w.vits[b])[0]
                do(w, meta, "intend", what="ask_introduction", target=b, via=via)
            for _ in range(20):
                if R.acquainted(w, w.vits[a], w.vits[b]) or not meta["agency"]["queue"] and not meta["agency"]["errands"]:
                    break
                live(w, meta, 30)
    finally:
        F.willing = yes
    assert R.acquainted(w, w.vits[a], w.vits[b])
    return snapshot.to_json(w), meta


def met(a=B, b=E, seed=42):
    text, meta = _met(a, b, seed)
    return snapshot.load(text)[0], copy.deepcopy(meta)


def together(w, meta, x):
    """Bring the accompanied person to the other one, on foot, in the day time."""
    for _ in range(40):
        me, o = w.vits[w.focus], w.vits[x]
        if me.place and me.place == o.place and not o.asleep and not me.asleep:
            return True
        try:
            item = A.intend(w, meta, "find", x, "", "", True)
            through(w, meta, item["id"], days=3)
        except A.No:
            live(w, meta, 60)
    return False


# -- first contact ----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("who", [B, "vit.nina", "vit.noa", "vit.caue", "vit.sol"])
def test_nobody_is_out_of_reach_and_every_menu_reads_well(who):
    w, meta = snapshot_of(who, "hybrid", minutes=840)
    for x in W.PEOPLE:
        if x == who:
            continue
        p = C.page(w, meta, w.vits[who], w.vits[x])
        assert p["met"] or p["paths"], (who, x)
        for m in (m for g in p["groups"] for m in g["moves"]):
            assert m["state"] in C.STATES and (m["can"] or m["reason"]), m
        for t in texts(p):
            assert not PORTUGUESE.search(t) and not INTERNAL.search(t), t
    for t in texts(A.city(w, meta)):
        assert not PORTUGUESE.search(t) and not INTERNAL.search(t), t


def test_strangers_need_an_introduction_and_the_game_says_which_ways_there_are():
    w, meta = snapshot_of(B, "hybrid", minutes=600)
    assert not w.vits[B].rel.get(E)
    menu = moves(w, meta, E)
    assert menu["mentor"]["state"] == "introduction" and "Introduce yourself to Eva" in menu["mentor"]["instead"]
    with pytest.raises(G.Refused, match="never met"):
        do(w, meta, "intend", what="mentor", target=E)
    assert {p["what"] for p in C.page(w, meta, w.vits[B], w.vits[E])["paths"]} >= {"introduce", "ask_introduction", "attend"}


def test_a_friend_can_introduce_two_people_and_a_relationship_begins():
    w, meta = met()
    me, x = w.vits[B], w.vits[E]
    assert R.has_number(w, meta, me, x) and me.rel_to(E)[V.FAMILIARITY] > R.SIGHT and x.rel_to(B)[V.FAMILIARITY] > R.SIGHT
    assert not engine.problems(w)


def test_a_friend_or_the_other_person_can_say_no(monkeypatch):
    w, meta = snapshot_of(B, "hybrid", minutes=600)
    monkeypatch.setattr(F, "willing", lambda *a, **k: (False, ""))
    item = A.intend(w, meta, "ask_introduction", E, TOM)
    d = through(w, meta, item["id"])
    assert d["result"] in ("refused", "missed") and not meta["agency"]["errands"] and not R.acquainted(w, w.vits[B], w.vits[E])


def test_introducing_oneself_takes_the_way_to_a_known_workplace():
    w, meta = snapshot_of(B, "hybrid", minutes=600)
    out = do(w, meta, "intend", what="introduce", target=E)
    item = meta["agency"]["queue"][0]
    assert w.time == 960 or "In the queue" in out["lines"][0]["text"]
    d = through(w, meta, item["id"])
    assert w.time >= 1440 + 600                                    # the kitchen opens to her on Tuesday at ten
    assert d["result"] in ("done", "refused", "missed") and d["text"]
    if d["result"] == "done":
        assert R.acquainted(w, w.vits[B], w.vits[E]) and w.vits[B].place == w.vits[E].place


def test_private_information_stays_private():
    w, meta = snapshot_of(B, "hybrid", minutes=840)
    me = w.vits[B]
    for k, x in w.vits.items():
        if k == B or R.related(w, me, x) or R.acquainted(w, me, x):
            continue
        page = C.page(w, meta, me, x)
        assert page["contact"] == ""
        said = " ".join(t for g in page["groups"] for m in g["moves"] for t in (m["reason"], m["where"], m["warning"]))
        home = W.PLACES.get(x.home, ("-",))[0]
        assert home not in said and "asleep" not in said
        if x.place and x.place != me.place and R.workplace(w, me, x) != x.place:
            assert W.PLACES[x.place][0] not in said


# -- asking is not deciding -------------------------------------------------------------------------------------------------------
def test_the_player_can_ask_for_what_never_crossed_their_mind():
    w, meta = met()
    assert together(w, meta, E)
    own = {(o["act"], o["target"]) for o in X.menu(w, english(w.content))["options"]}
    can = {C.MOVES[k].act for k, m in moves(w, meta, E).items() if m["can"]}
    assert len([a for a in can if a and (a, E) not in own]) >= 2


def test_the_answer_belongs_to_the_other_person():
    """The same request over different days: accepted and declined, with real changes either way."""
    seen = set()
    for seed in range(1, 9):
        w, meta = met(seed=42)
        live(w, meta, 30 * seed)
        for what in ("coffee", "advice"):
            try:
                item = A.intend(w, meta, what, E)
            except A.No:
                continue
            d = through(w, meta, item["id"])
            seen.add(d["result"]) if d else None
        assert not engine.problems(w)
        if {"done", "refused"} <= seen:
            return
    pytest.fail(f"only {seen}")


def test_a_yes_is_an_appointment_for_both(monkeypatch):
    w, meta = met()
    monkeypatch.setattr(F, "willing", lambda *a, **k: (True, ""))
    for _ in range(6):
        item = A.intend(w, meta, "meet", E)
        through(w, meta, item["id"])
        plan = next((i for i in meta["agency"]["queue"] if i["what"] == "meeting"), None)
        if plan:
            break
        live(w, meta, 120)
    gid = plan["gid"]
    assert all(any(p["ref"] == gid for p in w.vits[k].appointments) for k in (B, E))
    d = through(w, meta, plan["id"])
    assert d and d["text"] and d["result"] in ("done", "missed", "interrupted", "refused")
    assert not engine.problems(w)


def test_feedback_follows_the_engine(monkeypatch):
    """A warm sentence only when the other person's feeling really rose."""
    w, meta = met()
    x = w.vits[E]
    it = {"rel": [list(w.vits[B].rel_to(E)), list(x.rel_to(B))], "what": "talk", "target": E}
    assert F.after(w, meta, w.vits[B], x, it)[1] == "note"
    relations.change(w, x, B, ((V.AFFECTION, 1.0),), w.p.relation_step)
    assert F.after(w, meta, w.vits[B], x, it)[1] == "warm"
    relations.change(w, x, B, ((V.AFFECTION, -2.0), (V.RESENTMENT, 1.0)), w.p.relation_step)
    assert F.after(w, meta, w.vits[B], x, it)[1] == "cold"


# -- boundaries ------------------------------------------------------------------------------------------------------------------------
def test_romance_is_for_consenting_adults_who_are_not_family():
    ids = {m.id for m in C.MOVES.values() if m.romance}
    w, meta = snapshot_of(B, "hybrid", minutes=600)
    for who in W.PEOPLE:
        for x in W.PEOPLE:
            if who != x and not relations.can_romance(w, w.vits[who], w.vits[x]):
                assert not ids & set(k for k in C.MOVES if C.status(w, meta, w.vits[who], w.vits[x], C.MOVES[k])), (who, x)
    child = next(k for k, v in w.vits.items() if not v.adult)
    for what in ids:
        with pytest.raises(G.Refused):
            do(w, meta, "intend", what=what, target=child)
        with pytest.raises(G.Refused):
            do(w, meta, "intend", what=what, target=TOM)            # a nephew


def test_first_gestures_can_be_tried_and_feelings_are_not_ordered():
    w, meta = met()
    assert together(w, meta, E)
    menu = moves(w, meta, E)
    assert menu["kiss"]["state"] == "boundary" and not menu["kiss"]["can"] and menu["closer"]["state"] != "boundary"
    before = w.vits[E].rel_to(B)[V.ATTRACTION], w.vits[B].rel_to(E)[V.ATTRACTION]
    said, kind, no = F._said(w, meta, w.vits[B], w.vits[E], "closer", 1, "")
    assert no and "does not see Béatrice that way" in said and (w.vits[E].rel_to(B)[V.ATTRACTION], w.vits[B].rel_to(E)[V.ATTRACTION]) == before
    assert moves(w, meta, E)["closer"]["state"] == "later"            # asked once, and not again the same day


def test_a_request_for_distance_is_respected():
    w, meta = met()
    w.story["wait"][f"{B}>{E}"] = w.time + 3000
    assert moves(w, meta, E)["closer"]["state"] == "boundary"


def test_insisting_has_a_price():
    w, meta = met()
    first = w.vits[E].rel_to(B)[V.AFFECTION] - w.vits[E].rel_to(B)[V.RESENTMENT]
    said_no = 0
    for what in ("know", "interests", "past", "ambitions", "advice", "talk", "coffee", "dinner"):
        try:
            item = A.intend(w, meta, what, E)
        except A.No:
            continue
        d = through(w, meta, item["id"])
        said_no += bool(d) and d["result"] == "refused"
    assert said_no >= 1 and not engine.problems(w)
    assert w.vits[E].rel_to(B)[V.AFFECTION] - w.vits[E].rel_to(B)[V.RESENTMENT] != first


# -- moving ------------------------------------------------------------------------------------------------------------------------------
def test_going_somewhere_takes_the_way_and_no_more():
    w, meta = snapshot_of("vit.nina", "hybrid", minutes=600)
    live(w, meta, 60)
    spot = next(p for p in A.city(w, meta)["places"] if p["kind"] == "public" and p["can"])
    start = w.time
    do(w, meta, "intend", what="go", place=spot["id"])
    while w.pending:
        do(w, meta, "answer", option="")
    assert w.vits["vit.nina"].place == spot["id"] and 0 < w.time - start <= spot["travel"] + 30


def test_doors_stay_closed_with_a_reason():
    w, meta = snapshot_of(B, "hybrid", minutes=840)
    places = {p["id"]: p for p in A.city(w, meta)["places"]}
    shut = [p for p in places.values() if not p["can"] and not p["here"]]
    assert shut and all(p["reason"] for p in shut)
    assert any(p["kind"] == "house" for p in shut)                   # a home is not a public place
    for p in shut[:4]:
        with pytest.raises(G.Refused):
            do(w, meta, "intend", what="go", place=p["id"])


# -- the queue ------------------------------------------------------------------------------------------------------------------------------
def test_queue_keeps_order_and_time_stands_still():
    w, meta = snapshot_of("vit.nina", "hybrid", minutes=600)
    live(w, meta, 60)
    at = w.time
    spots = [p["id"] for p in A.city(w, meta)["places"] if p["kind"] == "public" and p["can"]][:3]
    for p in spots:
        do(w, meta, "intend", what="go", place=p, now=False)
    q = G.view(w, meta)["queue"]["items"]
    assert w.time == at and len(q) == 3 and all(i["minutes"] > 0 for i in q)
    do(w, meta, "reorder", item=q[2]["id"], up=True)
    assert [i["id"] for i in G.view(w, meta)["queue"]["items"]] == [q[0]["id"], q[2]["id"], q[1]["id"]]
    do(w, meta, "cancel", item=q[0]["id"])
    assert len(meta["agency"]["queue"]) == 2 and w.time == at and meta["agency"]["done"][-1]["result"] == "cancelled"
    do(w, meta, "carry")
    while w.pending:
        do(w, meta, "answer", option="")
    last = meta["agency"]["done"][-1]
    assert last["id"] == q[2]["id"] and last["result"] == "done" and W.PLACES[spots[2]][1] in last["text"], last
    with pytest.raises(G.Refused, match="no longer"):
        do(w, meta, "cancel", item=999)


def test_queue_has_a_limit():
    w, meta = snapshot_of("vit.nina", "hybrid", minutes=600)
    spots = [p["id"] for p in A.city(w, meta)["places"] if p["can"]]
    with pytest.raises(G.Refused):
        for n in range(A.LIMIT + 1):
            do(w, meta, "intend", what="go", place=spots[n % len(spots)], now=False)
    assert len(meta["agency"]["queue"]) <= A.LIMIT


def test_a_request_lasts_as_long_as_it_lasts():
    w, meta = met()
    lengths = set()
    for what in ("know", "interests", "advice", "past"):
        start = w.time
        try:
            do(w, meta, "intend", what=what, target=E)
        except G.Refused:
            pass
        lengths.add(w.time - start)
        live(w, meta, 90)
    assert any(n % 60 for n in lengths), lengths


def test_an_empty_queue_changes_nothing():
    a, meta = snapshot_of(E, "hybrid", minutes=1440)
    b, _ = snapshot_of(E, "hybrid", minutes=1440)
    until = a.time + 1440
    while min(a.time, b.time) < until:
        for w, go in ((a, lambda w: A.run(w, meta, until)), (b, lambda w: civic.run(w, until))):
            go(w)
            if w.pending:
                G.control.command(w, "answer", option="")
    assert snapshot.digest(a) == snapshot.digest(b)


def test_a_saved_queue_goes_on_exactly_as_before():
    w, meta = met()
    for what in ("coffee", "past"):
        try:
            do(w, meta, "intend", what=what, target=E, now=False)
        except G.Refused:
            pass
    do(w, meta, "intend", what="go", place=w.vits[B].home, now=False) if w.vits[B].place != w.vits[B].home else None
    w2, meta2 = snapshot.load(snapshot.to_json(w))[0], copy.deepcopy(meta)
    assert meta["agency"]["queue"] and G.valid(meta2)
    live(w, meta, 1440)
    live(w2, meta2, 1440)
    assert snapshot.digest(w) == snapshot.digest(w2) and meta["agency"] == meta2["agency"]


def test_games_saved_before_the_queue_still_open():
    w, meta = snapshot_of(E, "hybrid")
    meta.pop("agency", None)
    assert G.valid(meta) and G.view(w, meta)["queue"]["items"] == []
    meta["agency"] = {"queue": "nonsense"}
    assert not G.valid(meta)


def test_somebody_else_does_not_inherit_the_queue():
    w, meta = met()
    do(w, meta, "intend", what="past", target=E, now=False)
    do(w, meta, "switch", person="vit.raul")
    assert not meta["agency"]["queue"] and w.focus == "vit.raul"
    do(w, meta, "autonomy", level="autonomous")
    with pytest.raises(G.Refused, match="without your help"):
        do(w, meta, "intend", what="talk", target=E)


@pytest.mark.parametrize("who, seed", [(B, 3), ("vit.raul", 4), ("vit.iris", 5), ("vit.caue", 6)])
def test_anything_that_is_offered_can_be_asked(who, seed):
    """Two days of a restless player. Whatever the page offers is accepted by the game, and the world stays sound."""
    w, meta = snapshot_of(who, "hybrid", seed=seed)
    rng, asked = random.Random(seed), 0
    while w.time < 360 + 2 * 1440:
        if w.pending:
            do(w, meta, "answer", option="")
            continue
        x = rng.choice([k for k in W.PEOPLE if k != who])
        can = [m for m in moves(w, meta, x).values() if m["can"]]
        if can and len(meta["agency"]["queue"]) < A.LIMIT:
            m = rng.choice(can)
            do(w, meta, "intend", what=m["id"], target=x, via=rng.choice(m["choices"])["via"] if m["choices"] else "", now=rng.random() < .5 and m["can"] == "now")
            asked += 1
        if not w.pending and w.time < G.end(meta):
            do(w, meta, "advance", minutes=rng.choice((15, 30, 60)))
        if meta["agency"]["queue"] and rng.random() < .15:
            do(w, meta, "cancel", item=rng.choice(meta["agency"]["queue"])["id"]) if not w.pending else None
        for t in texts(G.view(w, meta)["queue"]):
            assert not PORTUGUESE.search(t) and not INTERNAL.search(t), t
    assert asked > 20 and not engine.problems(w) and A.valid(meta["agency"])


@pytest.mark.parametrize("a, b", PAIRS[1:])
def test_other_pairs_meet_by_the_same_rules(a, b):
    w, meta = snapshot_of(a, "hybrid", minutes=600)
    assert not R.acquainted(w, w.vits[a], w.vits[b])
    w, meta = met(a, b)
    item = A.intend(w, meta, "know", b)
    d = through(w, meta, item["id"])
    assert d["text"] and not engine.problems(w)
