"""What comes after a conversation that was asked for: an answer, an appointment, a number, something learned.

Every sentence here is read from a change that already happened in the world, or from a decision that the other person
just took. Reactions are described only as far as somebody at the same table would notice them.
"""
from __future__ import annotations

import math

from vits import vocab as V
from vits.api import views as lab
from vits.simulation import clock
from vits.society import encounters, relations, schedule
from vits.story import chances, hooks
from vits.story.state import mate, tie

from ..api import people as P
from ..localisation import english, words as W
from . import catalogue as C, reach as R
from .reach import state

ERRAND = 50                                                        # minutes until somebody has passed a word on
SEEN = {"está trabalhando": "{b} is working.", "tem compromisso": "{b} has to be somewhere soon.", "cansaço": "{b} is tired.", "isso são horas": "It is not the hour for it.", "exausto demais para decidir": "{b} is too tired."}
TONE = {  # interaction: how it was received, warm | flat | sore
    "": ("{b} seemed glad of the conversation.", "{a} and {b} talked about this and that.", "The conversation with {b} did not go well."),
    "introduce": ("{b} was glad to meet {a}.", "{a} and {b} know each other now.", "{a} and {b} met, and it did not go well."),
    "mentor": ("{b} appreciated the guidance.", "{b} listened, without much enthusiasm.", "{b} did not care to be taught."),
    "advice": ("{b} was pleased to be asked.", "{b} gave an answer, and no more.", "{b} found the question out of place."),
    "mind": ("{b} took the compliment to heart.", "{b} let the compliment pass.", "{b} took it for flattery."),
    "support": ("{b} was touched.", "{b} noticed the gesture.", "{b} would rather have been left alone."),
    "help": ("{b} was grateful for the help.", "{b} accepted the help.", "{a} and {b} got in each other’s way."),
    "present": ("{b} liked the gift.", "{b} said thank you.", "{b} did not like the gift."),
    "flirt": ("{b} flirted back.", "{b} smiled, and changed the subject.", "{b} was uncomfortable."),
    "appearance": ("{b} liked hearing it.", "{b} said thank you.", "{b} did not like the remark."),
    "closer": ("{b} stayed longer than necessary.", "{b} was polite.", "{b} kept a distance."),
    "debate": ("{b} enjoyed the debate.", "Neither {a} nor {b} changed sides.", "The debate with {b} turned sour."),
    "argue": ("{a} and {b} cleared the air.", "Neither {a} nor {b} gave way.", "It left a mark on both."),
    "confront": ("{b} listened to the end.", "Neither {a} nor {b} gave way.", "It left a mark on both."),
    "call": ("{b} was glad of the call.", "A short call with {b}.", "The call with {b} did not go well."),
    "meeting": ("{b} came, and it was a good hour.", "{b} came.", "{b} came, and it was not a good hour."),
    "kiss": ("{b} kissed back.", "{b} let the moment pass.", "It was not the right moment, and {b} said so."),
    "play": ("{a} and {b} had fun.", "{a} and {b} passed the time.", "It ended in a sulk."),
}
# how much more an invitation asks than a conversation
SHIFT = {"coffee": -.5, "dinner": -1.1, "walk": -.3, "home": -.9, "event": -.4, "auction": -.4}
ASKED = {"coffee": "coffee", "dinner": "dinner", "walk": "a walk", "home": "a visit", "event": "the invitation", "auction": "the auction"}


# -- answers -------------------------------------------------------------------------------------------------------
def willing(w, x, me, shift: float, extra=()) -> tuple[bool, str]:
    """The engine's own answer to a conversation, and what this request asks beyond it. Returns the answer and a reason that can be said aloud."""
    terms = [t for t in encounters.respond(w, x, me, w.content.actions["conversar"])["terms"] if t[0] not in ("está trabalhando", "tem compromisso", "isso são horas")]
    terms += [("o que o convite pede", shift - .5 * (1 - min(1.0, 3 * x.rel_to(me.id)[V.FAMILIARITY]))), *extra]
    total = sum(z for _, z in terms)
    p = 1 / (1 + math.exp(-max(-40.0, min(40.0, total / w.p.accept_temperature))))
    low = min(terms, key=lambda t: t[1])
    return w.rng.uniform("pedido.resposta", x.id) < p, SEEN.get(low[0], "").format(b=W.PEOPLE[x.id]) if low[1] < -.6 else ""


def refusal(w, me, x, what: str) -> str:
    """A no, with its reason only when the reason is there for anybody to see."""
    b = W.PEOPLE[x.id]
    row = next((e for e in reversed(x.log) if e.get("kind") == "resposta" and e.get("who") == me.id and e["t"] == w.time), None)
    low = min(row["why"], key=lambda z: z[1], default=["", 0]) if row else ["", 0]
    why = SEEN.get(low[0], "").format(b=b) if low[1] <= -.5 else ""
    if what in C.MOVES and C.carrier(w, me, x, C.MOVES[what]) == "conversar":          # the subject never came up
        return f"{b} did not want to talk just then. {why}".strip()
    head = {"kiss": f"{b} turned away.", "exclusive": f"{b} does not want to promise that.", "loan": f"{b} would rather not lend money.", "call": f"{b} could not talk."}.get(what, f"{b} said no.")
    return f"{head} {why}".strip()


def cut(w, me, x, took: int) -> str:
    """Why something ended before its time, as far as one can tell."""
    from . import BODY, needs
    a, b = W.PEOPLE[me.id], W.PEOPLE[x.id]
    low = [(z, i) for i, z in enumerate(needs(w, me)) if i in BODY and z < 7]
    if low:
        return f"Interrupted after {took} minutes: {a} {BODY[min(low)[1]].replace(' first', '')}."
    for v, name in ((me, a), (x, b)):
        h = [p for p in v.appointments if not p["declined"] and 0 <= p["start"] - w.time < 90]
        s = schedule.shift_on(v, w.time)
        if h or s and 0 <= s[0] - w.time < 75:
            return f"Interrupted after {took} minutes: {name} had to leave for {'an appointment' if h else 'work'}."
    return f"Interrupted after {took} minutes: {b} had to go."


def stood_up(w, me, x) -> str:
    from vits.psychology import emotions
    relations.change(w, me, x.id, ((V.TRUST, -.5), (V.RESENTMENT, .4)), w.p.relation_step)
    emotions.feel(w, me, {"rejection": .12, "frustration": .1})
    return f"{W.PEOPLE[x.id]} did not come. {W.PEOPLE[me.id]} waited, and went home with the answer."


# -- what was said ----------------------------------------------------------------------------------------------------
def tone(now, then) -> float:
    return (now[0] - then[0]) + .7 * (now[1] - then[1]) - .8 * (now[5] - then[5]) + .4 * (now[2] - then[2]) + .3 * (now[3] - then[3]) + .3 * (now[4] - then[4])


def after(w, meta, me, x, it: dict) -> tuple[str, str, bool]:
    """The end of a conversation. Returns what the player reads, whether it was warm, and whether something was turned down."""
    a, b, mv = W.PEOPLE[me.id], W.PEOPLE[x.id], C.MOVES.get(it["what"])
    d = tone(x.rel_to(me.id), it["rel"][1]) if it["rel"] else 0.0
    k = 0 if d > .008 else 2 if d < -.004 else 1
    words = TONE.get(it["what"], TONE[""])[k].format(a=a, b=b)
    kind, follow = ("warm", "note", "cold")[k], mv.follow if mv else ""
    if it.get("kept"):
        words = ""
    if it["what"] == "introduce":              # however it went, two people who exchanged names are no longer strangers
        for v, o in ((me, x), (x, me)):
            relations.change(w, v, o.id, ((V.FAMILIARITY, .4),), w.p.relation_step)
    if follow == "intro":
        said, kind = _ask_around(w, meta, me, x, it)
        return said, kind, kind != "warm"
    if follow == "exchange":
        said, kind = _exchange(w, meta, me, x)
        return said, kind, kind != "warm"
    if follow.startswith("plan:"):
        said, kind = _invite(w, meta, me, x, follow[5:], it)
        return f"{words} {'All the same, ' if k == 2 and kind == 'warm' and words else ''}{said}".strip(), kind, kind == "cold"
    if follow in LEARN and k != 2:
        said = LEARN[follow](w, meta, me, x)
        if said:
            return f"{words} {said}", kind, False
    if it["what"] in C.SOFT and C.carrier(w, me, x, mv) == "conversar":
        return _said(w, meta, me, x, it["what"], k, words)
    if follow == "mind":
        relations.change(w, x, me.id, ((V.RESPECT, .5), (V.AFFECTION, .2)) if k == 0 else ((V.TRUST, -.3),), w.p.relation_step * (k != 1))
    if follow == "advice" and k != 2:          # to ask is to recognise, and to be asked is to be recognised
        relations.change(w, me, x.id, ((V.ADMIRATION, .5), (V.RESPECT, .3)), w.p.relation_step)
        relations.change(w, x, me.id, ((V.RESPECT, .4),), w.p.relation_step)
    if it["what"] in ("date", "date_dinner"):
        d = next((z for z in w.story["date"].values() if {z["v"], z["x"]} == {me.id, x.id}), None)
        return (f"{b} said yes. {R.when(d['t'])}, {W.PLACES[d['place']][1]}.", "warm", False) if d else (f"{b} said yes, but no day suited both.", "note", False)
    if it["what"] == "exclusive":
        g = relations.agreement(w, me.id, x.id)
        return (f"{a} and {b} came to an understanding.", "warm", False) if g else (f"{b} listened. They did not come to an understanding.", "note", True)
    if it["what"] in ("space", "break_up"):
        return f"{a} said it. {b} heard it.", "note", False
    return words, kind, False


def _said(w, meta, me, x, what: str, k: int, words: str) -> tuple[str, str, bool]:
    """Something personal, said by somebody who feels no more than that yet. The other person answers for themselves."""
    a, b = W.PEOPLE[me.id], W.PEOPLE[x.id]
    if what == "appearance":
        relations.change(w, x, me.id, ((V.AFFECTION, .2),) if k == 0 else ((V.TRUST, -.2),), w.p.relation_step * (k != 1))
        return words, ("warm", "note", "cold")[k], False
    state(meta)["asked"][f"{me.id}>{x.id}:{what}"] = w.time + 2 * clock.DAY
    other, r = mate(w, x.id), x.rel_to(me.id)
    if other and other != me.id:
        return _note(meta, me, x, f"{b} is with {W.PEOPLE[other]}, and said so."), "note", True
    if k == 2 or not hooks.drawn(w, x, me):
        relations.change(w, x, me.id, ((V.TRUST, -.3 if k == 2 else .1),), w.p.relation_step)
        return f"{b} was {'uncomfortable, and said so' if k == 2 else 'kind about it, and does not see ' + a + ' that way'}.", "cold" if k == 2 else "note", True
    if r[V.ATTRACTION] >= .2 or r[V.TRUST] >= .2:
        return f"{b} does not rule it out. Neither of them is in a hurry.", "warm", False
    return f"{b} would first like to know {a} better.", "note", False


def _exchange(w, meta, me, x) -> tuple[str, str]:
    b = W.PEOPLE[x.id]
    yes, why = willing(w, x, me, -.2)
    if not yes:
        state(meta)["asked"][f"{me.id}>{x.id}:exchange"] = w.time + clock.DAY
        return f"{b} would rather not, for now. {why}".strip(), "note"
    what = R.give(meta, me, x)[0]
    return f"{W.PEOPLE[me.id]} and {b} exchanged {'numbers' if what == 'phone' else 'addresses'}.", "warm"


def _taste(w, x, g: dict) -> float:
    if g["kind"] == "convivio":
        return .6 * min(1.5, chances.taste(w, x, w.content.story.chances[g["ref"]]))
    if g["kind"] == "ritual":
        f = x.faith
        return .9 * f["practice"] if f["community"] == g["ref"] else -.4 if w.content.institutions[g["ref"]]["secular"] else -1.2
    return .6 * (x.drives[V.DRIVE_IX["justice"]] - .4)


def _invite(w, meta, me, x, kind: str, it: dict) -> tuple[str, str]:
    from . import add, book, host, join, title
    a, b = W.PEOPLE[me.id], W.PEOPLE[x.id]
    gid, g = "", None
    if kind in ("event", "auction"):
        gid = it["via"] if kind == "event" else (C.auction(w) or {"id": ""})["id"]
        g = w.gatherings.get(gid)
        if kind == "event" and g is None:
            return "By then it was over.", "note"
    taste = _taste(w, x, g) if g else .6 * min(1.5, chances.taste(w, x, w.content.story.chances[C.AUCTION])) if kind == "auction" else 0.0
    yes, why = willing(w, x, me, SHIFT[kind], [("gosto pelo programa", taste)])
    if not yes:
        state(meta)["asked"][f"{me.id}>{x.id}:{it['what']}"] = w.time + clock.DAY
        return f"{b} declined {ASKED[kind]}. {why}".strip(), "cold"
    if kind not in ("event", "auction"):
        got = book(w, meta, me, x, kind)
        if got is None:
            return f"{b} said yes, but no hour of the next days suits both.", "note"
        g = w.gatherings[got["gid"]]
        return f"{b} accepted: {R.when(g['start'])}, {W.PLACES[g['place']][1]}.", "warm"
    if not gid:
        gid = host(w, me, x)
        if not gid:
            return f"{b} would like to, but the next auction does not suit both.", "note"
        g = w.gatherings[gid]
    elif x.id not in g["invited"]:
        g["invited"] = sorted([*g["invited"], x.id])
        r = x.rel_to(me.id)
        schedule.appoint(w, x, g["kind"], g["place"], g["start"], g["end"], g["label"], 1.6 + .8 * max(0.0, r[V.AFFECTION]) + taste, gid, g["end"] - 30)
    join(w, me, gid)
    if not any(i["gid"] == gid for i in state(meta)["queue"]):
        title(w, add(w, meta, "attend", gid=gid, force=True))
    return f"{b} accepted: {P.article(R.title(w, g))}, {R.when(g['start'])}.", "warm"


# -- introductions --------------------------------------------------------------------------------------------------------
def _ask_around(w, meta, me, m, it: dict) -> tuple[str, str]:
    """The friend agrees or not. Then the other person is asked, which takes a little while."""
    b, name = W.PEOPLE[it["target"]], W.PEOPLE[m.id]
    yes, why = willing(w, m, me, .2, [("quem vai apresentar", .8 * m.rel_to(it["target"])[V.AFFECTION] - .8 * m.rel_to(it["target"])[V.RESENTMENT])])
    if not yes:
        state(meta)["asked"][f"{me.id}>{it['target']}:ask_introduction"] = w.time + clock.DAY // 2
        return f"{name} would rather not get involved. {why}".strip(), "note"
    state(meta)["errands"].append({"me": me.id, "via": m.id, "target": it["target"], "due": w.time + ERRAND})
    return f"{name} will speak to {b}.", "warm"


def errands(w, meta) -> None:
    from . import tell
    s = state(meta)
    for e in [e for e in s["errands"] if e["due"] <= w.time]:
        me, m, x = w.vits[e["me"]], w.vits[e["via"]], w.vits[e["target"]]
        if x.asleep or not R.within(w.time, R.CALLS):
            e["due"] = w.time + 60
            continue
        s["errands"].remove(e)
        b, name = W.PEOPLE[x.id], W.PEOPLE[m.id]
        r = x.rel_to(m.id)
        yes, _ = willing(w, x, me, -.2, [("quem apresenta", .9 * r[V.TRUST] + .5 * r[V.AFFECTION] - .8 * r[V.RESENTMENT])])
        if yes:
            what = R.give(meta, me, x)[0]
            relations.change(w, x, me.id, ((V.FAMILIARITY, .6), (V.TRUST, .8 * max(0.0, r[V.TRUST]))), w.p.relation_step)        # a part of the trust in whoever introduces
            relations.change(w, me, x.id, ((V.FAMILIARITY, .6),), w.p.relation_step)
            text = f"{name} spoke to {b}, who would be glad to hear from {W.PEOPLE[me.id]}. {name} passed on {'the number' if what == 'phone' else 'the address'}."
        else:
            s["asked"][f"{me.id}>{x.id}:ask_introduction"] = w.time + 2 * clock.DAY
            text = f"{name} spoke to {b}, who would rather leave it for another time."
        if me.id == w.focus:
            tell(meta, text, "warm" if yes else "note", [x.id, m.id])


# -- what one learns about somebody ------------------------------------------------------------------------------------------
def _note(meta, me, x, text: str) -> str:
    rows = state(meta)["learned"].setdefault(f"{me.id}>{x.id}", [])
    if text and text not in rows:
        rows.append(text)
        del rows[:-12]
    return text


def _likes(w, x) -> list[str]:
    pool = [a for a in w.content.solo if a.group in ("lazer", "criação") and a.id in W.ACTIONS and a.id not in ("a_toa", "projeto", "rever_lembranca", "escolher_a_si")]
    return [W.ACTIONS[a.id][1].format(b="") for a in sorted(pool, key=lambda a: (-x._cache.affinity[a.ix], a.id))[:2]]


def _interests(w, meta, me, x) -> str:
    one, two = _likes(w, x)
    return _note(meta, me, x, f"{W.PEOPLE[x.id]} is happiest {one} or {two}.")


def _know(w, meta, me, x) -> str:
    b = W.PEOPLE[x.id]
    work = f"works {W.PLACES[x.job['place']][1]}, {R.hours_of(x)}" if x.job and x.job["active"] and x.job["place"] in W.PLACES else "goes to school" if x.age < 18 else "has no regular job"
    return _note(meta, me, x, f"{b} {work}.")


def _ambitions(w, meta, me, x) -> str:
    en, b = english(w.content), W.PEOPLE[x.id]
    top = max((i for i in range(len(V.DRIVES)) if V.DRIVES[i] != "romance"), key=lambda i: x.drives[i])
    if x.rel_to(me.id)[V.TRUST] >= .3 and x.wants:
        t = en.text(max(x.wants, key=lambda z: z["weight"])["text"])
        if t:
            return _note(meta, me, x, f"{b} told {W.PEOPLE[me.id]}: “{t}”")
    what = en.key("project/" + x.id)
    return _note(meta, me, x, f"What moves {b} most: {W.DRIVES[V.DRIVES[top]].lower()}." + (f" There is a project, too: {what}." if what else ""))


def _past(w, meta, me, x) -> str:
    """One of their own memories from before. What is painful, or about love or about other families, only for people they trust; what the author closed, never."""
    en, trust, told = english(w.content), x.rel_to(me.id)[V.TRUST], state(meta)["learned"].get(f"{me.id}>{x.id}", [])
    pool = [m for m in x.memories if m["t"] < 0 and not en.reserved(m) and m["src"] in ("viu", "viveu", "autoral", "") and (trust >= .35 or m["val"] > .1 and not {"amor", "segredo", "culpa"} & set(m["tags"]) and all(k in w.vits and w.vits[k].house == x.house for k in m["about"]))]
    for m in sorted(pool, key=lambda m: (-m["val"], m["id"])):
        text = f"{W.PEOPLE[x.id]} told {W.PEOPLE[me.id]}: “{en.memory(m)}”"
        if text not in told:
            return _note(meta, me, x, text)
    return f"{W.PEOPLE[x.id]} did not say much about it."


def _family(w, meta, me, x) -> str:
    from ..api.views import STATES
    return _note(meta, me, x, f"At home, {W.PEOPLE[x.id]} says: {STATES[lab.house_line(w, w.houses[x.home])['state']].lower()}. {P.mood(w, x)['text']}.") if x.home in w.houses and x.home in W.HOUSES else ""


def _boundaries(w, meta, me, x) -> str:
    """An honest question gets an honest answer, if there is enough trust to give one."""
    a, b, r = W.PEOPLE[me.id], W.PEOPLE[x.id], x.rel_to(me.id)
    if r[V.TRUST] < .04:
        return f"{b} does not know {a} well enough to answer that."
    m, t = mate(w, x.id), tie(w, me.id, x.id)
    if m and m != me.id:
        return _note(meta, me, x, f"{b} is with {W.PEOPLE[m]}, and said so.")
    if t and t["climate"] == "fim":
        return _note(meta, me, x, f"For {b}, what there was is over.")
    if not hooks.drawn(w, x, me):
        return _note(meta, me, x, f"{b} values the company and does not see it as a romance.")
    return _note(meta, me, x, f"{b} would not mind seeing where this goes." if r[V.ATTRACTION] >= .3 else f"{b} is content with things as they are.")


LEARN = {"interests": _interests, "know": _know, "ambitions": _ambitions, "past": _past, "family": _family, "boundaries": _boundaries}
