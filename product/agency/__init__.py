"""What the player asks for, carried out in the accompanied person's own time.

The queue lives in the save, next to the world. The engine keeps deciding what people want; this module only turns a
request into the same acts that the engine would use, starts it when it can start, and reads what came of it. Time passes
as long as the act takes. Whoever is approached answers with the engine's own decision, drawn when the moment comes.

With an empty queue the clock is the engine's clock, event by event: a game in which nothing is asked is not touched.
"""
from __future__ import annotations

import math
from functools import partial

from vits import vocab as V
from vits.behavior import activities, deciding
from vits.behavior.options import Option, approachable
from vits.biology import body
from vits.narrative.director import cast_free
from vits.simulation import clock, engine
from vits.society import encounters, schedule
from vits.story import chances

from .. import civic
from ..api import people as P
from ..localisation import english, words as W
from . import catalogue as C, follow as F, reach as R
from .reach import state

LIMIT = 8                   # requests in the queue
WAIT = 45                   # minutes of waiting for somebody who is busy
LATE = 35                   # minutes of waiting for somebody who promised to come
HOLD = 10
TRIES, AGAIN = 5, 25         # calls that are repeated when nobody answers, and minutes between them
STAY = 20                   # how long one remains somewhere after arriving, before life goes on
KEEP = 20                   # finished requests that are remembered
PLANS = {  # kind: place, hours that are proposed, minutes, price in cents, rounds of talk
    "coffee": ("lugar.cafe", (16.5, 10.0, 18.0, 9.0), 70, 250, 2), "dinner": ("lugar.cafe", (19.5, 20.0, 19.0), 110, 900, 3), "walk": ("lugar.orla", (17.0, 9.0, 11.0, 18.0), 60, 0, 2), "home": ("", (17.0, 15.0, 10.5, 18.5), 90, 0, 2),
}
PLAN_NAMES = {"coffee": "Coffee", "dinner": "Dinner", "walk": "A walk", "home": "A visit"}
OWN = {"own", "go", "attend", "meeting"}
BODY = {V.BLADDER: "needs the bathroom first", V.HUNGER: "has to eat first", V.ENERGY: "is too tired and has to sleep first"}


class No(Exception):
    """A request that cannot be met, explained to the player."""


# -- the clock ----------------------------------------------------------------------------------------------------
def run(w, meta: dict, until: int, stop=None) -> bool:
    s = state(meta)
    if not s["queue"] and not s["errands"]:
        return civic.run(w, until)
    return civic.run(w, until, partial(_advance, meta=meta, stop=stop))


def _advance(w, until: int, meta: dict, stop=None) -> bool:
    """The engine's loop, with a look at the queue after every event."""
    tick(w, meta)
    while w.pending is None:
        if stop and stop():
            return False
        t = w.agenda.peek_time()
        if t is None or t > until:
            w.time = max(w.time, until)
            return True
        t, kind, data = w.agenda.pop()
        w.time, w.rng.day = t, t // clock.DAY + 1
        engine.HANDLERS[kind](w, data)
        tick(w, meta)
    return False


def tick(w, meta: dict) -> None:
    s = state(meta)
    if w.pending:
        return
    if s["errands"]:
        F.errands(w, meta)
    if w.autonomy == "autonomous" or not s["queue"]:
        return
    me = w.vits[w.focus]
    for _ in range(LIMIT + 2):
        it = _next(w, s, me)
        if it is None or not _step(w, meta, me, it) or w.pending:
            return


def leave_at(w, me, it: dict) -> int:
    """When to set out for something that has an hour."""
    if it["gid"] and it["gid"] in w.gatherings:
        g = w.gatherings[it["gid"]]
        return g["start"] - R.travel(w, me, g["place"]) - 5
    return it["at"]


def _next(w, s: dict, me) -> dict | None:
    """The request under way; otherwise whatever has an hour that has come; otherwise the first in line."""
    q = s["queue"]
    for it in q:
        if it["state"] != "waiting":
            return it
    due = [it for it in q if (it["at"] or it["gid"]) and leave_at(w, me, it) <= w.time]
    plain = [it for it in q if not it["at"] and not it["gid"]]
    return (due or plain or [None])[0]


def needs(w, v) -> list[float]:
    return list(body.read(v, w.time, w.p))


def holding(w, me) -> bool:
    return me.act is None or bool(w.acts[me.act].info.get("ordem"))


def obstacle(w, me, it: dict) -> str:
    """What keeps a request from starting this minute, or ''."""
    low = [(x, i) for i, x in enumerate(needs(w, me)) if i in BODY and x < w.p.need_critical]
    name = W.PEOPLE[me.id]
    if low:
        return f"{name} {BODY[min(low)[1]]}."
    if me.act is None:
        return ""
    act = w.acts[me.act]
    if act.phase == "travel":
        return f"{name} is on the way somewhere."
    if act.key in ("cena", "votar"):
        return f"{name} cannot leave in the middle of this."
    if holding(w, me) or it["now"] or it["at"] or it["gid"]:
        return ""
    return f"After what {name} is doing now."


def _step(w, meta, me, it: dict) -> bool:
    """Move one request forward. True when it is over and the next one may be looked at."""
    if it["state"] == "waiting":
        if obstacle(w, me, it):
            return _expired(w, meta, me, it)
        it["began"] = w.time
        return BEGIN.get(it["what"], _person)(w, meta, me, it)
    if it["state"] == "travelling":
        return _arriving(w, meta, me, it)
    if it["state"] == "looking":
        return _engage(w, meta, me, it)
    if it["state"] == "expecting":
        return _expect(w, meta, me, it)
    if it["act"] in w.acts:
        return False
    return _concluded(w, meta, me, it)


def _expired(w, meta, me, it) -> bool:
    """Something with an hour that could not be kept."""
    g = w.gatherings.get(it["gid"]) if it["gid"] else None
    if it["gid"] and (g is None or g["state"] in ("fim", "cancelado") or w.time > g["end"] - 25):
        return finish(w, meta, it, "missed", f"{W.PEOPLE[me.id]} could not make it in time.")
    return False


def finish(w, meta, it: dict, result: str, text: str, kind: str = "note") -> bool:
    s = state(meta)
    s["queue"] = [x for x in s["queue"] if x is not it]
    s["done"].append({"id": it["id"], "label": title(w, it), "target": it["target"], "t": w.time, "result": result, "text": text})
    del s["done"][:-KEEP]
    tell(meta, text, kind, [it["target"]] if it["target"] else [])
    return True


def tell(meta, text: str, kind: str = "note", people=()) -> None:
    state(meta)["news"].append({"kind": kind, "text": text, "people": list(people)})
    del state(meta)["news"][:-12]


# -- moving ----------------------------------------------------------------------------------------------------------
def _clear(w, me) -> None:
    if me.act is not None:
        activities.interrupt(w, me, "comando")


def _hold(w, me, minutes: int = HOLD) -> None:
    """Stay where one is, for a purpose. The engine's own way of waiting for a word."""
    _clear(w, me)
    activities.perform(w, [me], w.content.actions["a_toa"], me.place or me.home, minutes, {"ordem": True})


def _walk(w, me, it: dict, place: str, stay: int = 3) -> bool:
    it["state"], it["place"] = "travelling", place
    _clear(w, me)
    it["act"] = activities.depart(w, me, "a_toa", place, max(1, w.content.travel(me.place or me.home, place)), {"ordem": True, "minutes": stay, "thing": None}).id
    return False


def _go(w, meta, me, it) -> bool:
    place, name = it["place"], W.PEOPLE[me.id]
    if me.place == place:
        _hold(w, me, STAY)
        return finish(w, meta, it, "done", f"{name} is already {W.PLACES[place][1]}.")
    why = closed(w, meta, me, place)
    if why:
        _resume(w, me)
        return finish(w, meta, it, "failed", why)
    return _walk(w, me, it, place, STAY)


def _resume(w, me) -> None:
    if me.act is None:
        activities.free(w, me)


def closed(w, meta, me, place: str) -> str:
    """Why this person cannot go to a place now, or ''."""
    name = W.PEOPLE[me.id]
    at = w.time + R.travel(w, me, place)
    if place == me.home:
        return ""
    if place.startswith("casa."):
        people = [w.vits[x] for x in w.houses[place].members] if place in w.houses else []
        if not any(R.has_address(w, meta, me, x) for x in people):
            return f"{name} knows nobody there well enough to knock."
        return "" if R.within(at, R.VISITS) else "It is not an hour for visits."
    why = R.staff_only(w, me, place)
    if why:
        return why
    if not schedule.is_open(w, place, at, 20):
        return f"{P.place(place)} is closed at that hour."
    if me.age < 13 and at % clock.DAY > 1110:
        return f"{name} is too young to be out this late."
    return ""


def _arriving(w, meta, me, it) -> bool:
    act, name = w.acts.get(me.act), W.PEOPLE[me.id]
    if act is not None and act.phase == "travel":
        return False
    if it["how"] == "over":                                     # the engine has already put them together, or not
        if act is not None and it["target"] in act.vits:
            it["state"], it["act"] = "acting", act.id
            return False
        return finish(w, meta, it, "missed", f"{W.PEOPLE[it['target']]} was no longer free when {name} arrived.")
    if it["what"] in ("attend", "meeting"):
        if act is not None and act.info.get("ref") == it["gid"]:
            it["act"] = act.id
            it["state"] = "expecting" if it["what"] == "meeting" else "acting"
            return it["what"] == "meeting" and _expect(w, meta, me, it)
        return finish(w, meta, it, "missed", f"It was over when {name} arrived.")
    if me.place != it["place"]:
        return finish(w, meta, it, "interrupted", f"{name} did not get there.")
    if it["what"] == "go":
        here = [x for x in sorted(w.at.get(me.place, ())) if x != me.id and not w.vits[x].asleep]
        return finish(w, meta, it, "done", f"{name} is {W.PLACES[me.place][1]}." + (f" {C.names(w, *here[:4]).replace(' or ', ' and ')} {'is' if len(here) == 1 else 'are'} there." if here else " Nobody else is there."))
    if act is None and not schedule.is_open(w, me.place, w.time):
        return finish(w, meta, it, "failed", f"{P.place(me.place)} was closed.")
    it["state"], it["since"] = "looking", w.time
    return _engage(w, meta, me, it)


# -- with somebody -----------------------------------------------------------------------------------------------------
def contact_of(it: dict) -> str:
    """Whom one has to speak to: the person it is about, or whoever is asked to help."""
    return it["via"] if it["what"] == "ask_introduction" else it["target"]


def _person(w, meta, me, it) -> bool:
    """Find the way to somebody, as far as this person knows."""
    x, mv, a = w.vits[contact_of(it)], C.MOVES[it["what"]], W.PEOPLE[me.id]
    b = W.PEOPLE[x.id]
    if it["what"] != "ask_introduction":
        now = C.status(w, meta, me, x, mv)
        if now is None or not now["can"]:
            _resume(w, me)
            return finish(w, meta, it, "failed", now["reason"] if now else "This no longer makes sense between them.")
    r = R.route(w, meta, me, x, mv.mode in ("any", "call"))
    it["how"], it["since"] = r["how"], w.time
    if mv.mode == "over" and r["how"] != "here":
        r = it | {"how": "over"}
        it["how"] = "over"
    if r["how"] == "here":
        it["state"], it["place"] = "looking", me.place
        return _engage(w, meta, me, it)
    if r["how"] == "call":
        if r["at"]:
            it["at"] = r["at"]
            return False
        act = mv.act if mv.mode == "call" or mv.act in ("convidar_cafe", "convidar_jantar") else "telefonar"
        return _approach(w, meta, me, it, x, act)
    if r["how"] == "over":
        return _approach(w, meta, me, it, x, _carrier(w, me, x, mv), visit=True)
    if r["how"] in ("work", "home"):
        if r["at"] > w.time:
            it["at"] = r["at"]
            return False
        return _walk(w, me, it, r["place"])
    _resume(w, me)
    return finish(w, meta, it, "failed", f"{a} has no way of finding {b}.")


def _carrier(w, me, x, mv) -> str:
    return C.carrier(w, me, x, mv) or "conversar"


def _engage(w, meta, me, it) -> bool:
    """In the same place. Wait for a moment that suits the other person, then begin."""
    x, mv, a = w.vits[contact_of(it)], C.MOVES[it["what"]], W.PEOPLE[me.id]
    b = W.PEOPLE[x.id]
    if x.place != me.place or not me.place:
        host = next((k for k in sorted(w.at.get(me.place, ())) if k != me.id and w.vits[k].home == me.place and not w.vits[k].asleep), "") if me.place == x.home else ""
        if host and w.time - it["since"] < WAIT:             # somebody is at home, and a visitor may wait a little
            if me.act is None or not holding(w, me):
                _hold(w, me)
            return False
        _resume(w, me)
        if host:
            return finish(w, meta, it, "missed", f"{b} was out. {a} waited {w.time - it['since']} minutes with {W.PEOPLE[host]}.")
        return finish(w, meta, it, "missed", f"{b} was not there." if it["since"] == w.time else f"{b} left before {a} had a chance.")
    if mv.follow == "find":
        _hold(w, me, STAY)
        return finish(w, meta, it, "done", f"{a} found {b} {W.PLACES[me.place][1]}.")
    if not approachable(w, x):
        if w.time - it["since"] >= WAIT:
            _resume(w, me)
            return finish(w, meta, it, "missed", f"{b} had no moment to spare. {a} waited {w.time - it['since']} minutes.")
        if me.act is None or not holding(w, me):
            _hold(w, me)
        return False
    if it["what"] != "ask_introduction" and it["since"] != w.time and mv.act and (no := C._company(w, me, x, _carrier(w, me, x, mv))):
        _resume(w, me)
        return finish(w, meta, it, "failed", no[1])
    if mv.follow == "exchange" or mv.follow.startswith("plan:") and _just_spoke(w, me, x):       # a question at the end of a conversation
        _hold(w, me, 3)
        it["state"], it["act"], it["kept"] = "acting", me.act, True
        return False
    return _approach(w, meta, me, it, x, _carrier(w, me, x, mv))


def _just_spoke(w, me, x) -> bool:
    m = me.met.get(x.id)
    return bool(m and 0 <= w.time - m[0] <= 30)


def _approach(w, meta, me, it, x, act: str, visit: bool = False) -> bool:
    """Ask, the engine's way. The answer is not known before this line."""
    a, b, A = W.PEOPLE[me.id], W.PEOPLE[x.id], w.content.actions[act]
    _clear(w, me)
    asked, last = x.stats["asked"], me.last.get(f"{act}>{x.id}")
    it["rel"] = [list(me.rel_to(x.id)), list(x.rel_to(me.id))]
    info = {"visita": True} if visit else {}
    if act in ("confidenciar", "fofocar"):
        from vits.behavior.options import tellable
        from vits.story import moves
        info["fato"] = moves.own_secret(w, me, x.id) if act == "confidenciar" else tellable(w, me, x)
    encounters.approach(w, me, Option(A, "lugar.orla" if act == "sair_juntos" else x.home if visit else me.place or me.home, target=x.id, info=info, story=w.content.story.moves.get(act)))
    now = w.acts.get(me.act)
    if now is not None and x.id in now.vits:
        it["state"], it["act"], it["nominal"], it["since"] = "acting", now.id, now.nominal, w.time
        return False
    if now is not None and now.phase == "travel":
        it["state"], it["act"], it["place"], it["how"], it["nominal"] = "travelling", now.id, now.place, "over", A.minutes
        return False
    if x.stats["asked"] == asked:                                # nobody said no: nobody was there to say it
        for k in (act, f"{act}>{x.id}"):
            me.last.pop(k, None)
        if last is not None:
            me.last[f"{act}>{x.id}"] = last
        if act == "mensagem":
            return finish(w, meta, it, "done", f"{a} left {b} a message. The answer comes when {b} reads it.")
        if it["tries"] < TRIES:                                  # one rings again later; life goes on in between
            it["tries"], it["state"], it["at"] = it["tries"] + 1, "waiting", w.time + AGAIN
            tell(meta, f"{b} did not pick up. {a} will try again at {clock.hhmm(it['at'])}.", "note", [x.id])
            return True
        R.state(meta)["asked"][f"{me.id}>{it['target']}:{it['what']}"] = w.time + 40
        return finish(w, meta, it, "missed", f"{b} did not pick up. {a} tried {TRIES + 1} times.")
    return finish(w, meta, it, "refused", F.refusal(w, me, x, it["what"]), "cold")


def _concluded(w, meta, me, it) -> bool:
    """An act is over. What came of it is read from the world, never written here."""
    a = W.PEOPLE[me.id]
    if it["what"] == "attend":
        return finish(w, meta, it, "done", f"{a} was at {P.article(title(w, it))}.")
    if it["what"] == "own":
        return finish(w, meta, it, "done", f"{a} {W.ACTIONS[it['own'][0]][2].format(b=W.PEOPLE.get(it['own'][1], ''))}.")
    x = w.vits[contact_of(it)]
    took = w.time - it["since"]
    if not it.get("kept") and took < .4 * it["nominal"]:
        return finish(w, meta, it, "interrupted", F.cut(w, me, x, took))
    if it["what"] == "meeting":
        g = w.gatherings.get(it["gid"])
        if it["rounds"] > 1 and g is not None and w.time + 15 < g["end"] and x.place == me.place and approachable(w, x) and not any(contact_of(y) == x.id and y is not it and not y["at"] and y["what"] not in OWN for y in state(meta)["queue"]):
            it["rounds"] -= 1
            return _talk(w, me, x, it)
        _resume(w, me)
    said, kind, no = F.after(w, meta, me, x, it)
    return finish(w, meta, it, "refused" if no else "done", said, kind)


# -- with an hour --------------------------------------------------------------------------------------------------------
def _attend(w, meta, me, it) -> bool:
    """Go to a gathering and stay, as anybody in whose diary it is written."""
    g, a = w.gatherings.get(it["gid"]), W.PEOPLE[me.id]
    if g is None or g["state"] in ("fim", "cancelado") or w.time + R.travel(w, me, g["place"]) > g["end"] - 20:
        _resume(w, me)
        return finish(w, meta, it, "missed", f"{a} could not make it in time.")
    diary = next((p for p in me.appointments if p["ref"] == g["id"]), None)
    act, info = w.content.actions[g["kind"]], {"compromisso": g["label"], "ref": g["id"]} | ({"appt": diary["id"]} if diary else {})
    _clear(w, me)
    go = w.content.travel(me.place or me.home, g["place"])
    it["state"], it["place"] = "travelling", g["place"]
    minutes = max(10, g["end"] - w.time - go)
    if go:
        it["act"] = activities.depart(w, me, act.id, g["place"], go, info | {"minutes": minutes, "thing": None}).id
        return False
    activities.arrive_at(w, me, act, g["place"], minutes, info)
    return _arriving(w, meta, me, it)


def _expect(w, meta, me, it) -> bool:
    """Waiting at the table for somebody who said yes some days ago and decides again today."""
    x, g, a = w.vits[it["target"]], w.gatherings.get(it["gid"]), W.PEOPLE[me.id]
    there = x.place == me.place and bool(me.place) and x.act is not None and (w.acts[x.act].info.get("ref") == it["gid"] or approachable(w, x)) or x.place == me.place and x.act is None and bool(me.place)
    if me.place != it["place"]:
        return finish(w, meta, it, "interrupted", f"{a} had to leave before {W.PEOPLE[x.id]} came.")
    if there and g is not None and w.time >= g["start"] - 10:
        kind = it["plan"]
        price = min(PLANS[kind][3], w.ledger.balance(me.id) // 4)
        if price > 0:
            w.ledger.post(w.time, me.id, "ext.fornecedores", price, "lazer", f"{g['label']}")
        it["rel"] = [list(me.rel_to(x.id)), list(x.rel_to(me.id))]
        return _talk(w, me, x, it)
    if g is None or w.time >= g["start"] + LATE:
        _clear(w, me)
        _resume(w, me)
        return finish(w, meta, it, "missed", F.stood_up(w, me, x), "cold")
    if me.act is None:
        _hold(w, me, max(4, min(HOLD, g["start"] + LATE - w.time)))
    return False


def _talk(w, me, x, it) -> bool:
    """They agreed to meet and both came. From here it is an ordinary conversation."""
    encounters.start(w, me, x, w.content.actions["conversar"], me.place, {})
    act = w.acts[me.act]
    it["state"], it["act"], it["nominal"], it["since"] = "acting", act.id, act.nominal, w.time
    return False


def book(w, meta, me, x, kind: str) -> dict | None:
    """First hour of the next days that suits both diaries, written in both."""
    place, hours, minutes, _, rounds = PLANS[kind]
    place = place or me.home
    for d in range(6):
        for h in hours:
            start = w.time - w.time % clock.DAY + d * clock.DAY + round(h * 60)
            if start < w.time + 90 or not schedule.is_open(w, place, start, minutes) or not all(cast_free(w, p.id, start, start + minutes, place) for p in (me, x)):
                continue
            r = x.rel_to(me.id)
            pull = 1.8 + .9 * max(0.0, r[V.AFFECTION]) + .6 * r[V.TRUST] - 1.2 * r[V.RESENTMENT]
            gid = schedule.gather(w, "encontro", place, start, start + minutes, f"Encontro: {me.name} e {x.name}", {me.id: 3.0, x.id: pull}, "", latest=start + minutes - 25)      # no reference: to the engine this is an appointment, not a date
            for one, two in ((me, x), (x, me)):
                next(p for p in one.appointments if p["ref"] == gid)["label"] = f"Encontro com {two.name}"
            return add(w, meta, "meeting", x.id, gid=gid, plan=kind, rounds=rounds, force=True)
    return None


def host(w, me, x) -> str:
    """The family that holds the auctions announces one. Who else hears of it is the engine's usual draw."""
    c = w.content.story.chances[C.AUCTION]
    for d in range(8):
        start = w.time - w.time % clock.DAY + d * clock.DAY + round(c["hour"] * 60)
        end = start + c["minutes"]
        if clock.weekday(start) not in c["weekdays"] or start < w.time + 180 or not cast_free(w, x.id, start, end, c["place"]) or not cast_free(w, me.id, start, end, c["place"]):
            continue
        pool = sorted(((-chances.taste(w, v, c) - .9 * w.rng.uniform("leilao.convite", v.id), v.id) for v in w.vits.values() if v.adult and v.id not in (me.id, x.id) and cast_free(w, v.id, start, end, c["place"])))
        guests = [me.id, x.id, *(k for _, k in pool[:c["size"] - 2])]
        gid = schedule.gather(w, "convivio", c["place"], start, end, c["title"], {v: c.get("pull", 1.5) + 1.2 * min(1.5, chances.taste(w, w.vits[v], c)) for v in guests}, c["id"], latest=end - 30)
        w.story.setdefault("chance", {"out": {}, "last": {}})["last"][c["id"]] = start
        return gid
    return ""


def join(w, me, gid: str) -> None:
    """Write a gathering in the diary."""
    g = w.gatherings[gid]
    if me.id not in g["invited"]:
        g["invited"] = sorted([*g["invited"], me.id])
    if not any(p["ref"] == gid for p in me.appointments):
        schedule.appoint(w, me, g["kind"], g["place"], g["start"], g["end"], g["label"], 3.0, gid, g["end"] - 30)


# -- one's own affairs ----------------------------------------------------------------------------------------------------------
def _own(w, meta, me, it) -> bool:
    """Something from the engine's own list of what this person could do."""
    act, target, place = it["own"]
    _clear(w, me)
    body.settle(me, w.time, w.p)
    m, options, scored, blocked = deciding.survey(w, me)
    i = next((k for k, o in enumerate(options) if o.a.id == act and o.target == target and (not place or o.place == place)), None)
    if i is None:
        _resume(w, me)
        why = next((x for b, x in blocked if b.id == act and x), "")
        return finish(w, meta, it, "failed", f"{W.ACTIONS[act][0].format(b=W.PEOPLE.get(target, ''))}: {english(w.content).reason(why)}")
    refused = me.stats["refused"]
    deciding.carry_out(w, me, m, options, scored, [], i, blocked, "jogador")
    if me.act is None:
        return finish(w, meta, it, "refused", F.refusal(w, me, w.vits[target], "") if target and me.stats["refused"] > refused else "It came to nothing.", "cold")
    it["state"], it["act"], it["since"], it["nominal"] = "acting", me.act, w.time, 1
    now = w.acts[me.act]
    if now.phase == "travel":
        it["nominal"] = now.nominal
    return False


BEGIN = {"own": _own, "go": _go, "attend": _attend, "meeting": _attend}


# -- asking --------------------------------------------------------------------------------------------------------------------------
def add(w, meta, what: str, target: str = "", via: str = "", place: str = "", now: bool = False, at: int = 0, gid: str = "", own=(), plan: str = "", rounds: int = 0, force: bool = False) -> dict:
    s = state(meta)
    if len(s["queue"]) >= LIMIT and not force:
        raise No(f"There are already {LIMIT} things in the queue. Let some of them happen, or take one out.")
    s["n"] += 1
    it = {"id": s["n"], "what": what, "target": target, "via": via, "place": place, "now": now, "at": at, "gid": gid, "own": list(own), "plan": plan, "rounds": rounds, "state": "waiting", "how": "", "act": 0, "since": 0, "began": 0, "nominal": 0, "tries": 0, "rel": []}
    if now:
        k = next((i for i, x in enumerate(s["queue"]) if x["state"] == "waiting"), len(s["queue"]))
        s["queue"].insert(k, it)
    else:
        s["queue"].append(it)
    return it


def intend(w, meta, what: str, target: str = "", via: str = "", place: str = "", now: bool = True) -> dict:
    """Check a request against what this person knows and can do, and put it in line."""
    me, name = w.vits[w.focus], W.PEOPLE[w.focus]
    if what == "go":
        if place not in W.PLACES or place not in w.content.places or place == "casa.pensao":
            raise No("There is no such place in Port-Lune.")
        why = closed(w, meta, me, place) or C.committed(w, me, R.travel(w, me, place))
        if why:
            raise No(why)
        return add(w, meta, "go", place=place, now=now)
    if what == "attend":
        g = next((g for g in R.events(w, me) if g["id"] == via), None)
        if g is None:
            raise No("This is not announced, or is already over.")
        if any(i["gid"] == via for i in state(meta)["queue"]):
            raise No("It is already in the diary.")
        join(w, me, via)
        it = add(w, meta, "attend", gid=via)
        title(w, it)
        return it
    if what not in C.MOVES or target not in w.vits or target == me.id:
        raise No("The game does not know this request.")
    x = w.vits[target]
    st = C.status(w, meta, me, x, C.MOVES[what])
    if st is None:
        raise No(f"This does not belong between {name} and {W.PEOPLE[target]}.")
    if not st["can"]:
        raise No(st["reason"] or st["stateName"])
    if st["choices"]:
        if via not in [c["via"] for c in st["choices"]]:
            if via or what == "event":
                raise No("Choose one of the possibilities.")
            via = st["choices"][0]["via"]
    elif via:
        raise No("The game does not know this request.")
    return add(w, meta, what, target, via=via, now=now and st["can"] == "now", at=st["at"])


def cancel(w, meta, number: int) -> str:
    """Take a request back. Something promised to another person is called off, not forgotten."""
    s, me = state(meta), w.vits[w.focus]
    it = next((x for x in s["queue"] if x["id"] == number), None)
    if it is None:
        raise No("This is no longer in the queue.")
    act = w.acts.get(me.act)
    if it["state"] != "waiting" and act is not None and act.phase == "travel":
        act.info["minutes"] = 1 if "minutes" in act.info else 0
    s["queue"] = [x for x in s["queue"] if x is not it]
    text = f"{title(w, it)}: taken out of the queue."
    if it["gid"] and it["gid"] in w.gatherings:
        g = w.gatherings[it["gid"]]
        for v in [w.vits[k] for k in g["invited"]] if it["what"] == "meeting" else [me]:
            v.appointments = [p for p in v.appointments if p["ref"] != it["gid"]]
        if it["what"] == "meeting":
            g["state"] = "cancelado"
            text = f"{W.PEOPLE[me.id]} called it off."
    if it["state"] != "waiting" and act is not None and act.phase == "act" and act.key not in ("cena", "votar"):
        activities.interrupt(w, me, "comando")
        activities.free(w, me)
        text = f"{W.PEOPLE[me.id]} stopped."
    s["done"].append({"id": it["id"], "label": title(w, it), "target": it["target"], "t": w.time, "result": "cancelled", "text": text})
    del s["done"][:-KEEP]
    return text


def reorder(w, meta, number: int, up: bool) -> None:
    """Change places with the neighbour in line. What has an hour keeps its hour."""
    q = state(meta)["queue"]
    i = next((k for k, x in enumerate(q) if x["id"] == number), None)
    free = [k for k, x in enumerate(q) if x["state"] == "waiting" and not x["at"] and not x["gid"]]
    if i not in free:
        raise No("This one cannot be moved: it is under way, or it has an hour of its own.")
    j = free.index(i) + (-1 if up else 1)
    if not 0 <= j < len(free):
        raise No("It is already at that end of the line.")
    q[i], q[free[j]] = q[free[j]], q[i]


def drop_all(meta) -> None:
    state(meta)["queue"].clear()


def leave(w, meta) -> None:
    """The accompanied person changes: what was asked of the one before is dropped, promises stay in the diary."""
    drop_all(meta)


# -- the view -------------------------------------------------------------------------------------------------------------------------
def title(w, it: dict) -> str:
    b = W.PEOPLE.get(it["target"], "")
    if it["what"] == "own":
        return W.ACTIONS[it["own"][0]][0].format(b=W.PEOPLE.get(it["own"][1], ""))
    if it["what"] == "go":
        return f"Go {'home' if w.vits[w.focus].home == it['place'] else 'to ' + P.there(it['place'])}"
    if it["what"] == "attend":
        g = w.gatherings.get(it["gid"])
        return it.setdefault("name", R.title(w, g)) if g else it.get("name", "An appointment")
    if it["what"] == "meeting":
        return f"{PLAN_NAMES[it['plan']]} with {b}"
    if it["what"] == "break_up":
        x = w.vits[it["target"]]
        return C.ENDINGS[C.ending(w, w.vits[w.focus], x)].format(b=b)
    if it["what"] == "ask_introduction":
        return f"Ask {W.PEOPLE[it['via']]} for an introduction to {b}"
    return C.label(C.MOVES[it["what"]], b)


def _phase(w, me, it: dict, first: bool = True) -> tuple[str, str]:
    """Where a request stands: a word and a sentence."""
    a = W.PEOPLE[me.id]
    b = W.PEOPLE.get(contact_of(it), "") if it["what"] not in ("own", "go", "attend") else ""
    act = w.acts.get(me.act)
    if it["state"] == "waiting":
        t = leave_at(w, me, it) if it["at"] or it["gid"] else 0
        if t > w.time:
            g = w.gatherings.get(it["gid"]) if it["gid"] else None
            return "Scheduled", f"{R.when(g['start'])}, {W.PLACES[g['place']][1]}. {a} leaves at {clock.hhmm(t)}." if g else f"{a} starts on {R.when(t)}."
        return "Waiting", (obstacle(w, me, it) or "Next.") if first else "After the one before."
    if it["state"] == "travelling" or act is not None and act.phase == "travel":
        return "Travelling", f"On the way {'home' if it['place'] == me.home else 'to ' + P.there(it['place']) if it['place'] in W.PLACES else ''}, arriving at {clock.hhmm(act.end) if act else ''}."
    if it["state"] == "looking":
        return "Waiting for a moment", f"{b} is {'busy' if w.vits[contact_of(it)].place == me.place else 'out'}. {a} waits until {clock.hhmm(it['since'] + WAIT)} at most."
    if it["state"] == "expecting":
        return "Waiting", f"{a} is there. {b} has not come yet."
    talk = act is not None and len(act.vits) > 1
    return "Interacting" if talk else "Under way", P.activity(w, me)[0].upper() + P.activity(w, me)[1:] + (" by telephone" if act is not None and "remoto" in act.info else "") + "."


def estimate(w, meta, me, it: dict) -> int:
    """Minutes this is likely to take, from how long such things take. What is under way has an end."""
    act = w.acts.get(me.act)
    if it["state"] == "acting" and act is not None:
        return max(0, act.end - w.time)
    if it["what"] == "own":
        return round(w.content.actions[it["own"][0]].minutes)
    if it["what"] == "go":
        return R.travel(w, me, it["place"])
    if it["gid"]:
        g = w.gatherings.get(it["gid"])
        return g["end"] - g["start"] if g else 0
    mv = C.MOVES[it["what"]]
    far = max(0, act.end - w.time) if it["state"] == "travelling" and act is not None else R.route(w, meta, me, w.vits[contact_of(it)], mv.mode != "face")["travel"] if it["state"] == "waiting" else 0
    return far + C.minutes_of(w, mv)


def view(w, meta) -> dict:
    """The queue as the player reads it."""
    s, me = state(meta), w.vits[w.focus]
    act, rows = w.acts.get(me.act), []
    free = [x["id"] for x in s["queue"] if x["state"] == "waiting" and not x["at"] and not x["gid"]]
    for it in s["queue"]:
        word, text = _phase(w, me, it, it["id"] not in free[1:])
        rows.append({"id": it["id"], "label": title(w, it), "target": it["target"], "state": word, "text": text, "minutes": estimate(w, meta, me, it), "active": it["state"] != "waiting", "scheduled": word == "Scheduled", "up": it["id"] in free[1:], "down": it["id"] in free[:-1]})
    phase = "waiting" if act is None else "travelling" if act.phase == "travel" else "together" if len(act.vits) > 1 else "alone"
    return {"items": rows, "limit": LIMIT, "now": {"doing": P.activity(w, me), "phase": phase, "phaseName": {"waiting": "Between two things", "travelling": "Travelling", "together": "Interacting", "alone": "On their own"}[phase], "until": P.stamp(act.end)["time"] if act and act.end > w.time else "", "left": max(0, act.end - w.time) if act else 0,
            "with": [x for x in act.vits if x != me.id and x in W.PEOPLE] if act else [], "canStop": bool(act and act.phase == "act" and act.key not in ("cena", "votar"))},
            "done": [{"id": d["id"], "label": d["label"], "target": d["target"], "when": P.stamp(d["t"]), "result": d["result"], "resultName": RESULTS[d["result"]], "text": d["text"]} for d in reversed(s["done"])][:8]}


RESULTS = {"done": "Done", "refused": "Declined", "missed": "Missed", "interrupted": "Interrupted", "cancelled": "Cancelled", "failed": "Not possible"}


def city(w, meta) -> dict:
    """Where this person could go, who can be seen there, and what is announced."""
    me, rows = w.vits[w.focus], []
    queued = {i["gid"]: i["id"] for i in state(meta)["queue"] if i["gid"]}
    for pid, place in w.content.places.items():
        if pid not in W.PLACES or pid in ("casa.pensao", "lugar.pensao"):
            continue
        why = "" if pid == me.place else closed(w, meta, me, pid) or C.committed(w, me, R.travel(w, me, pid))
        hours = place.get("open")
        house = pid.startswith("casa.")
        known = [x.id for x in w.vits.values() if R.workplace(w, me, x) == pid and x.id != me.id and R.acquainted(w, me, x)] if not house else [x for x in w.houses[pid].members if x != me.id and R.acquainted(w, me, w.vits[x])]
        rows.append({"id": pid, "name": P.place(pid), "at": W.PLACES[pid][1], "kind": "home" if pid == me.home else "house" if house else "public", "here": pid == me.place, "travel": R.travel(w, me, pid), "x": round(place["x"], 1), "y": round(place["y"], 1), "hours": f"{hours[0]:02d}:00 to {hours[1]:02d}:00" if hours else "Always open" if not house else "",
                     "can": not why and pid != me.place, "reason": why, "known": known[:6], "warning": C.leaving_work(w, me, 0) if pid != me.place and not why else ""})
    rows.sort(key=lambda r: (not r["here"], r["kind"] != "home", r["kind"] == "house", not r["can"], r["travel"], r["name"]))
    return {"places": rows, "events": [{"id": g["id"], "label": R.title(w, g), "when": R.when(g["start"]), "until": P.stamp(g["end"])["time"], "where": P.place(g["place"]), "invited": me.id in g["invited"], "queued": queued.get(g["id"], 0)} for g in R.events(w, me)]}


def valid(s) -> bool:
    """Shape of the saved queue. Everything here came from outside when a save is imported."""
    def text(x, n=400):
        return isinstance(x, str) and len(x) <= n
    people, whole = W.PEOPLE, lambda x: type(x) is int and abs(x) < 10 ** 9
    pairs = lambda d: isinstance(d, dict) and all(isinstance(k, str) and len(k.split(":")[0].split(">")) == 2 and set(k.split(":")[0].split(">")) <= set(people) for k in d)  # noqa: E731
    if not isinstance(s, dict) or set(s) != {"n", "queue", "done", "contacts", "learned", "asked", "errands", "news"} or not whole(s["n"]) or not pairs(s["contacts"]) or not pairs(s["learned"]) or not pairs(s["asked"]):
        return False
    if not all(isinstance(s[k], list) for k in ("queue", "done", "errands", "news")) or len(s["queue"]) > 3 * LIMIT or len(s["done"]) > KEEP:
        return False
    for it in s["queue"]:
        if not isinstance(it, dict) or not {"id", "what", "target", "via", "place", "now", "at", "gid", "own", "plan", "rounds", "state", "how", "act", "since", "began", "nominal", "tries", "rel"} <= set(it) or it["what"] not in C.MOVES and it["what"] not in OWN:
            return False
        if it["target"] not in people and (it["target"] or it["what"] not in ("own", "go", "attend")) or it["what"] == "ask_introduction" and it["via"] not in people or it["state"] not in ("waiting", "travelling", "looking", "expecting", "acting") or it["place"] and it["place"] not in W.PLACES:
            return False
        if not all(whole(it[k]) for k in ("id", "at", "rounds", "act", "since", "began", "nominal", "tries")) or type(it["now"]) is not bool or not all(text(it[k], 80) for k in ("via", "gid", "how", "plan")) or it["what"] == "meeting" and it["plan"] not in PLANS or not text(it.get("name", ""), 120):
            return False
        if it["what"] == "own" and not (isinstance(it["own"], list) and len(it["own"]) == 3 and it["own"][0] in W.ACTIONS and (not it["own"][1] or it["own"][1] in people) and (not it["own"][2] or it["own"][2] in W.PLACES)):
            return False
        if it["rel"] and not (isinstance(it["rel"], list) and len(it["rel"]) == 2 and all(isinstance(r, list) and len(r) == 7 and all(isinstance(z, (int, float)) and math.isfinite(z) for z in r) for r in it["rel"])):
            return False
    return (all(isinstance(d, dict) and set(d) == {"id", "label", "target", "t", "result", "text"} and whole(d["id"]) and whole(d["t"]) and d["result"] in RESULTS and text(d["label"]) and text(d["text"], 900) and (not d["target"] or d["target"] in people) for d in s["done"])
            and all(isinstance(e, dict) and set(e) == {"me", "via", "target", "due"} and {e["me"], e["via"], e["target"]} <= set(people) and whole(e["due"]) for e in s["errands"])
            and all(isinstance(n, dict) and set(n) == {"kind", "text", "people"} and text(n["text"], 900) and n["kind"] in ("note", "warm", "cold") and isinstance(n["people"], list) and set(n["people"]) <= set(people) for n in s["news"])
            and all(isinstance(x, list) and set(x) <= {"phone", "address"} for x in s["contacts"].values()) and all(isinstance(x, list) and len(x) <= 12 and all(text(t, 900) for t in x) for x in s["learned"].values()) and all(whole(x) for x in s["asked"].values()))


__all__ = ["No", "run", "intend", "cancel", "reorder", "view", "city", "state", "valid", "add", "leave"]
