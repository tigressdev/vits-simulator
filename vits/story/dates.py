"""Appointments between two people: a time and a place that each of them may or may not honour.

An accepted invitation writes the date in both diaries. On the day, each one decides again
with whatever happened since. Three endings are possible before anything romantic: both come,
only one comes, nobody comes.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..behavior import utility
from ..behavior.activities import free, interrupt, witnesses
from ..behavior.moment import Moment
from ..psychology import drives, emotions
from ..simulation.clock import DAY, day_of, weekday
from ..society import relations, schedule
from . import bonds, chemistry, clocks, couples, echo, moves, openness, plastic, secrets, terms as T
from .state import count, ensure, feel, log, mate, tie

HOURS = {"cafe": (16.5, 10.0, 18.0), "jantar": (19.5, 20.0), "passeio": (17.0, 9.0)}
LENGTH = {"cafe": 70, "jantar": 110, "passeio": 75}
NAME = {"cafe": "Café", "jantar": "Jantar", "passeio": "Caminhada"}
PLACE = {"cafe": "lugar.cafe", "jantar": "lugar.cafe", "passeio": "lugar.orla"}
ROOM = "lugar.pensao"
REST = 1.6              # utils of simply saying good night
PRICE = {"cafe": 250, "jantar": 900, "passeio": 0}
ROOM_PRICE = 600


def plan(w, v, x, kind: str) -> str:
    """First moment in the next days that suits both diaries. Returns the date id, or '' when there is none."""
    from ..narrative.director import cast_free
    t = tie(w, v.id, x.id)
    spot = (t or {}).get("haunt") or PLACE[kind] if kind != "jantar" else PLACE[kind]
    if moves.hidden(w, v.id, x.id) and kind == "jantar" and t is not None and t["rung"] >= T.KISS:
        spot = ROOM
    for d in range(0, 5):
        for h in HOURS[kind]:
            start = w.time - w.time % DAY + d * DAY + round(h * 60)
            end = start + LENGTH[kind]
            if start < w.time + 100 or not schedule.is_open(w, spot, start, LENGTH[kind]):
                continue
            if all(cast_free(w, p.id, start, end, spot) for p in (v, x)):
                return book(w, v, x, kind, spot, start, end)
    log(w, "sem_agenda", [v.id, x.id], "nenhum dia servia aos dois", what=kind)
    return ""


def book(w, v, x, kind: str, place: str, start: int, end: int, label: str = "") -> str:
    did = f"d{w.new_id()}"
    w.story["date"][did] = {"v": v.id, "x": x.id, "kind": kind, "place": place, "t": start, "secret": moves.hidden(w, v.id, x.id)}
    label = label or f"{NAME[kind]}: {v.name} e {x.name}"
    schedule.gather(w, "encontro", place, start, end, label, {v.id: pull(w, v, x), x.id: pull(w, x, v)}, did, latest=end - 25)
    log(w, "marcou", [v.id, x.id], "convite aceito", what=kind, place=place, start=start)
    count(w, "encontros_marcados")
    return did


def call_off(w, a: str, b: str) -> None:
    """A limit undoes what was arranged before it. Going back on it takes a new invitation."""
    for g in w.gatherings.values():
        d = w.story["date"].get(g["ref"]) if g["kind"] == "encontro" else None
        if d is None or {d["v"], d["x"]} != {a, b} or g["state"] != "marcado":
            continue
        g["state"] = "cancelado"
        del w.story["date"][g["ref"]]
        for vid in (a, b):
            v = w.vits[vid]
            v.appointments = [p for p in v.appointments if p["ref"] != g["id"]]
        log(w, "desmarcou", [a, b], "o limite", what=d["kind"], place=d["place"])


def pull(w, me, o) -> float:
    """How much going matters on the day of the promise, in utils."""
    r = me.rel_to(o.id)
    return 1.6 + 1.5 * feel(w, me.id, o.id, T.DESIRE) + 1.2 * feel(w, me.id, o.id, T.HOPE) + 0.8 * r[V.AFFECTION] + 0.9 * feel(w, me.id, o.id, T.ATTACHMENT) - 1.2 * r[V.RESENTMENT]


def appointments(w, v, m, a):
    """On the day: the promise, plus what the person feels now, plus what it would cost."""
    from ..behavior.options import _appointments
    out = _appointments(w, v, m, a)
    for o in out or ():
        d = w.story["date"].get(w.gatherings[o.info["ref"]]["ref"]) if o.info["ref"] in w.gatherings else None
        if d is None:
            continue
        x = w.vits[d["x"] if d["v"] == v.id else d["v"]]
        extra = list(o.extra)
        extra.append(("relation", f"{T.PT['desire']}: {x.name}", 1.1 * feel(w, v.id, x.id, T.DESIRE)))
        cost = moves.fidelity(w, v, x.id, 0.45)
        if cost:
            extra.append(("commitment", f"Acordo com {w.vits[relations.breaches(w, v, x.id)].name}", cost))
        if d["secret"]:
            extra.append(("fear", "Medo de ser visto", -0.7 * secrets.voice(w, v.id)["fear"]))
        o.extra = tuple(extra)
    return out


# -- the hour ----------------------------------------------------------------------------------------------------
def close(w, g: dict, here: list) -> None:
    """End of the date: who came, how it went for each one, and whether somebody takes another step."""
    d = w.story["date"].pop(g["ref"], None)
    if d is None:
        return
    v, x = w.vits[d["v"]], w.vits[d["x"]]
    came = [p for p in (v, x) if p in here]
    for p in came:
        interrupt(w, p, "fim do encontro")
    if len(came) == 2:
        went(w, v, x, d)
    elif came:
        stood_up(w, came[0], x if came[0] is v else v, d)
    else:
        log(w, "desistiram", [v.id, x.id], "nenhum dos dois foi", what=d["kind"], place=d["place"])
        count(w, "encontros_vazios")
    if w.pending is None:
        for p in came:
            if p.act is None:
                free(w, p)


def went(w, v, x, d: dict) -> None:
    a, kind, place = w.content.actions["sair_juntos"], d["kind"], d["place"]
    from ..society.encounters import quality
    shared = w.content.registry.draw("social.qualidade", w.rng, "/".join(sorted((v.id, x.id))), "encontro.comum")
    q = {}
    for me, o, first in ((v, x, True), (x, v, False)):
        z = quality(w, me, o, a, shared, first) + 0.10 * feel(w, me.id, o.id, T.NOVELTY) + 0.12 * feel(w, me.id, o.id, T.DESIRE)
        if relations.breaches(w, me, o.id):
            z -= 0.10 * me.traits[5]
        q[me.id] = max(-1.0, min(1.0, z))
    price = min(PRICE[kind], w.ledger.balance(v.id) // 4) if place != ROOM else min(ROOM_PRICE, w.ledger.balance(v.id) // 3)
    if price > 0:
        w.ledger.post(w.time, v.id, "ext.fornecedores", price, "lazer", f"{NAME[kind].lower()} com {x.name}")
    others = [o for o in witnesses(w, v, place) if o.id != x.id] if place != ROOM else []
    t = tie(w, v.id, x.id)
    e = log(w, "encontro", [v.id, x.id], "os dois foram", what=kind, place=place, start=d["t"], q=[round(q[v.id], 3), round(q[x.id], 3)], seen=[o.id for o in others], secret=d["secret"],
            clima=t["climate"] if t else "", tie=t["kind"] if t else "", rung=t["rung"] if t else 0)
    moves.colour(w, e, "encontro", {"theme": "convite"}, v, x)
    count(w, "encontros")
    from .hooks import fresh as novelty_of
    fresh = 0.35 + 0.65 * novelty_of(w, v.id, x.id)  # an evening out is not one more gesture
    for me, o in ((v, x), (x, v)):
        z = q[me.id]
        size = w.p.relation_step * (0.4 + 1.8 * abs(z)) * (w.p.negativity if z < 0 else fresh)
        relations.change(w, me, o.id, a.good if z >= 0 else a.bad, size)
        relations.touch(w, me, o.id)
        bonds.meet(w, me.id, o.id, z, 1.0, 1.0)
        chemistry.meet(w, me, o, "encontro", z)
        openness.explore(w, me, o, z, 1.0, 0.8)
        plastic.lived(w, me, o, z, 1.0, 0.8, 0.5, "encontro" if w.p.cause_ledger >= 0.5 else "")
        emotions.feel(w, me, {"satisfaction": 0.4 * z, "loneliness": -0.35, "hope": 0.2 * z, "boredom": -0.3} if z > 0 else {"frustration": -0.35 * z, "loneliness": -0.1, "satisfaction": 0.3 * z})
        drives.satisfy(me, w.time, w.p, a.drives, 0.6 + 0.6 * max(0.0, z))
        if z > 0.25 and mate(w, me.id) != o.id:
            clocks.soothe(w, me.id)
        guilt = 0.55 * me.traits[5] if relations.breaches(w, me, o.id) else 0.0
        weight = 0.42 + 0.35 * abs(z) + 0.12 * guilt
        side = "torn" if guilt > 0.2 and z > 0 else "good" if z >= 0 else "bad"
        lines = w.content.templates["memory"]["encontro"][side]
        echo.keep(w, me, lines[int(w.rng.uniform("frase", me.id) * len(lines))].format(alvo=o.name, lugar=w.loc(place, me)), max(0.0, 0.3 + 0.7 * z) if z > 0 else 0.0, max(guilt, -z), min(0.9, weight), [o.id],
                  ["amor", "convite"], "segredo_a_dois" if d["secret"] else "", "", "encontro", [y.id for y in others], event=e["id"])
    if q[v.id] > 0 and q[x.id] > 0:
        moves.reach(w, v, x, T.DATE, f"{NAME[kind].lower()} {w.loc(place)}", 1.0)
    moves.expose(w, v, x, others, {"cafe": 0.36, "passeio": 0.42, "jantar": 0.55}[kind] if place != ROOM else 0.8, e, place)
    couples.after_contact(w, v.id, x.id, "encontro", q[x.id], e["id"])
    if max(q.values()) > -0.3 and serious_talk(w, v, x, place, d.get("talk", "")):
        return
    if q[v.id] > 0.05 and q[x.id] > 0.05:
        step_closer(w, v, x, "beijar", place, night=kind == "jantar" or place == ROOM, mood=q)


def serious_talk(w, v, x, place: str, asked: str = "") -> bool:
    """Two people alone at a table, and one of them came with a question."""
    t = tie(w, v.id, x.id)
    if t is None or t["kind"] not in (T.COURTSHIP, T.AFFAIR) or t["rung"] < T.DATE:
        return False
    who = max((v, x), key=lambda p: (p.id == asked, clocks.strength(w, p.id, T.DECIDE, (x if p is v else v).id), p.id))
    o = x if who is v else v
    if who.id != asked and clocks.strength(w, who.id, T.DECIDE, o.id) <= 0:
        return False
    free = not mate(w, who.id) and not mate(w, o.id)
    if bonds.satisfaction(w, who.id, o.id) < 0.30 and feel(w, who.id, o.id, T.HOPE) < 0.34:
        aid = "terminar"
    elif free and t["rung"] >= T.KISS and (t.get("promised") or {}).get("by") == o.id:
        aid = "combinar_exclusividade"
    else:
        aid = "falar_do_que_somos"
    a = w.content.actions[aid]
    if w.time - who.last.get(f"{aid}>{o.id}", -10 ** 9) < a.cooldown:
        return False
    return step_closer(w, who, o, aid, place, first=who)


def stood_up(w, me, gone, d: dict) -> None:
    """One chair stays empty. The reason may be anything; the one who waited does not know it."""
    e = log(w, "bolo", [gone.id, me.id], "não apareceu", what=d["kind"], place=d["place"], waited=me.id)
    count(w, "bolos")
    bonds.surprise(w, me.id, gone.id, 0.0)
    bonds.wound(w, me.id, gone.id, 0.06)
    relations.change(w, me, gone.id, ((V.TRUST, -0.8), (V.RESENTMENT, 0.7), (V.AFFECTION, -0.2)), 0.10)
    emotions.feel(w, me, {"rejection": 0.3, "loneliness": 0.2, "frustration": 0.2})
    lines = w.content.templates["memory"]["encontro"]["empty"]
    echo.keep(w, me, lines[int(w.rng.uniform("frase", me.id) * len(lines))].format(alvo=gone.name, lugar=w.loc(d["place"], me)), 0.0, 0.6, 0.58, [gone.id], ["amor", "rejeicao", "promessa"], "promessa_quebrada", "", "bolo", event=e["id"])
    relations.touch(w, me, gone.id)


def nerve(w, v, edge: float) -> float:
    """Probability of daring, with the same noise that v has in any other decision."""
    noise = w.p.temperature_deep * v._cache.temperature if w.mode == "deep" else w.p.temperature_lite
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, edge / (1.1 * noise)))))


def step_closer(w, v, x, aid: str, place: str, night: bool = False, first=None, mood: dict | None = None) -> bool:
    """Whoever wants it more may take the next step instead of saying good night. The other answers.

    ``mood``: how the evening went for each one. A good one makes it easier to dare, and if the first
    does not, the other may, with their own reasons and their own courage.
    """
    from ..society.encounters import approach
    first, second = (v, x) if first is v else (v, x) if feel(w, v.id, x.id, T.DESIRE) + 0.3 * v.traits[8] >= feel(w, x.id, v.id, T.DESIRE) + 0.3 * x.traits[8] else (x, v)
    if w.autonomy != "autonomous" and w.focus == first.id:
        return False  # the player decides this step from the menu
    a, s = w.content.actions[aid], w.content.story.moves[aid]
    if not relations.can_romance(w, first, second) or w.story["wait"].get(f"{first.id}>{second.id}", 0) > w.time:
        return False
    m = Moment(w, first)
    o = moves.build(w, first, second, a, s, m, tie(w, first.id, second.id), set(), place)
    z = utility.score(w, first, m, o)[0]
    p = nerve(w, first, z - REST + (w.p.evening_weight * max(0.0, mood[first.id]) if mood else 0.0))
    if w.rng.uniform("iniciativa", first.id) >= p:
        log(w, "quase", [first.id, second.id], "não disse", act=aid, p=round(p, 3), place=place)
        if mood and second.id in mood:
            return step_closer(w, second, first, aid, place, night, second, {second.id: mood[second.id]})
        return False
    o.info = {"noite": night, "encontro": True}
    approach(w, first, o)
    return True


def after_kiss(w, v, x) -> None:
    """Some evenings go on behind a door. Only when both want it, and never described."""
    from ..society.encounters import start
    t = tie(w, v.id, x.id)
    if t is None or t["rung"] < T.KISS:
        return
    a, s = w.content.actions["noite_juntos"], w.content.story.moves["noite_juntos"]
    if v.last.get(f"{a.id}>{x.id}") is not None and w.time - v.last[f"{a.id}>{x.id}"] < a.cooldown:
        return
    if feel(w, v.id, x.id, T.DESIRE) < 0.34 or feel(w, x.id, v.id, T.DESIRE) < 0.30:
        return
    m = Moment(w, v)
    o = moves.build(w, v, x, a, s, m, t, set(), ROOM)
    p = nerve(w, v, utility.score(w, v, m, o)[0] + moves.haste(w, v, x, a.id, s)[1] - REST - 1.0)
    if w.rng.uniform("iniciativa", v.id) >= p:
        return
    from ..society.encounters import consent, decline
    v.last[f"{a.id}>{x.id}"] = v.last[a.id] = w.time
    if not consent(w, v, x, a):
        decline(w, v, x, a)
        return
    fee = min(ROOM_PRICE, w.ledger.balance(v.id) // 3)
    if fee > 0 and w.at.get(ROOM) is not None:
        w.ledger.post(w.time, v.id, "ext.fornecedores", fee, "lazer", "um quarto por uma noite")
    start(w, v, x, a, ROOM, {"encontro": True})


__all__ = ["plan", "book", "close", "appointments", "step_closer", "after_kiss", "day_of", "weekday", "mate", "ensure"]
