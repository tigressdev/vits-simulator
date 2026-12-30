"""What one part of life gives to another (V0.4, experimental, off by default).

Being heard by somebody one looks up to may stay as confidence, and confidence may be spent on
something that has nothing to do with that person. The road is always the same and always through
memory: an hour lived, what was read in it, confidence in oneself, the will to work on something of
one's own, and sometimes a door that opens. Every step can fail, and no step is about love: nothing
here reads or writes attraction.

    w.story["worth"][person] = {"x": 0..1, "from": {who: share}, "told": level}
    w.story["doors"][person] = when somebody last offered something

Two more things live here because they are the other face of admiration:

    an offer     somebody of standing opens a door, at times with a condition. It can be refused
    a reading    learning that an admired person harmed somebody else wears trust, respect and
                 admiration down, a little at a time. Attraction is left alone: it follows, or not,
                 from the hours that come after
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..psychology import emotions
from ..simulation.clock import DAY
from .state import count, log

OWN = frozenset(("projeto", "estudar", "campanha"))     # things done for oneself
SKIP = frozenset(("beijar", "noite_juntos", "flertar", "dar_dinheiro", "presentear", "oferecer_presente", "historia", "descoberta", "terminar"))
READ = {"conquista": 1.3, "acolhimento": 0.8, "gratidao": 0.7, "simples": 0.7, "distancia": 0.0, "disputa": 0.3, "obrigacao": -0.4}
FADE = 60.0             # days
SHARE = 0.25            # the most one person can give
REST = 25               # days between two offers to the same person
PT = {"valores": "o que acredita ser justo", "autonomia": "não querer depender", "nome": "querer ser reconhecido", "dinheiro": "precisar do dinheiro", "admiracao": "admirar quem ofereceu"}


def on(w) -> bool:
    return w.story is not None and w.p.carry_layer >= 0.5


def of(w, vid: str) -> float:
    x = w.story.get("worth", {}).get(vid) if on(w) else None
    return x["x"] if x else 0.0


def regard(v, o: str) -> float:
    r = v.rel_to(o)
    return max(0.0, 0.6 * r[V.ADMIRATION] + 0.4 * r[V.RESPECT])


def capacity(v) -> float:
    """What somebody can do with confidence: it opens the door, it does not write the proposal."""
    return 0.25 + 0.30 * v.traits[1] + 0.25 * v.traits[0] + 0.20 * v.drives[9]


def daily(w) -> None:
    """At night, the hours of the day with people one looks up to settle as confidence, or take some away."""
    if not on(w):
        return
    book, keep = w.story.setdefault("worth", {}), math.exp(-1 / FADE)
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if not v.adult or vid in w.story["away"]:
            continue
        x = book.setdefault(vid, {"x": 0.0, "from": {}, "told": 0.0})
        x["x"] *= keep
        x["from"] = {o: z * keep for o, z in x["from"].items() if z > 0.002}
        day = {}                              # one hour per person and per day: the one that weighed most
        for m in v.memories:
            if m["t"] <= w.time - DAY or not m["about"] or m["act"] in SKIP or m["src"] != "vivida":
                continue
            o = m["about"][0]
            k = regard(v, o) if o in w.vits and w.vits[o].house != v.house else 0.0      # being loved at home is something else
            if k < 0.20:
                continue
            tone = m["val"] * (READ[m["read"]] if m["val"] > 0 and "read" in m else 1.0)
            step = w.p.carry_rate * m["imp"] * k * (0.5 + v.drives[2]) * tone
            if abs(step) > abs(day.get(o, 0.0)):
                day[o] = step
        for o, step in sorted(day.items()):
            if step > 0:                                                               # nobody can be the whole mirror
                step *= max(0.0, 1.0 - x["from"].get(o, 0.0) / SHARE)
            x["x"] = min(1.0, max(0.0, x["x"] + (step * (1.0 - x["x"]) if step > 0 else step)))
            if step > 0:
                x["from"][o] = x["from"].get(o, 0.0) + step
        if abs(x["x"] - x["told"]) >= 0.12:
            up, who = x["x"] > x["told"], max(sorted(x["from"]), key=lambda z: x["from"][z], default="")
            log(w, "confianca", [vid, who] if who else [vid], "ter sido ouvido por alguém que admira" if up else "o efeito passou, ou veio uma crítica", frm=round(x["told"], 3), to=round(x["x"], 3))
            x["told"] = x["x"]


def motive(w, v) -> tuple:
    """One more reason to do something of one's own."""
    z = of(w, v.id)
    return (("context", "Confiança que ficou de ter sido ouvido", w.p.carry_weight * z * capacity(v)),) if z > 0.03 else ()


# -- a door that opens ------------------------------------------------------------------------------------------
def progressed(w, v, before: float, after: float) -> None:
    """Work that reaches the middle or the end can be seen by somebody who already respects who made it."""
    if not on(w) or not v.adult or not any(before < z <= after for z in (0.5, 1.0)):
        return
    book = w.story.setdefault("doors", {})
    if w.time - book.get(v.id, -10 ** 9) < REST * DAY:       # somebody was offered something a short while ago
        return
    from . import bonds, standing
    pool = []
    for o in sorted(w.vits):
        x = w.vits[o]
        if x.adult and x.house != v.house and o not in w.story["away"]:
            k = x.rel_to(v.id)
            reach = max(0.0, standing.prestige(w, o) - standing.prestige(w, v.id) + 0.10) + max(0.0, bonds.power_gap(w, v.id, o))   # liking the work is not enough: one has to be able to open something
            z = max(0.0, 0.5 * k[V.RESPECT] + 0.5 * k[V.ADMIRATION] - 0.4 * k[V.RESENTMENT]) * min(1.0, reach)
            if z > 0.04:
                pool.append((z, o))
    miss = 1.0
    for z, _ in pool:
        miss *= 1.0 - min(0.6, z)
    if not pool or w.rng.uniform("porta", v.id) >= (1.0 - miss) * (0.4 + 0.6 * capacity(v)):
        log(w, "sem_porta", [v.id], "o trabalho avançou e ninguém de fora se ofereceu", project=v.project["name"], known=len(pool))
        return
    u = w.rng.uniform("porta.quem", v.id) * sum(z for z, _ in pool)
    who = pool[-1][1]
    for z, o in pool:
        u -= z
        if u < 0:
            who = o
            break
    x = w.vits[who]
    apart = 0.5 * abs(x.drives[11] - v.drives[11]) + 0.5 * x.drives[3]              # different ideas of what is fair, and a taste for deciding
    strings = apart if w.rng.uniform("porta.condicao", who) < apart else 0.0
    amount = round(3000 + 6000 * w.rng.uniform("porta.valor", v.id)) // 100 * 100
    need = 1.0 - standing.security(w, v.id)
    for_, against = {"dinheiro": 0.8 * need, "nome": 0.9 * v.drives[2], "admiracao": 0.7 * regard(v, who)}, {"valores": 1.6 * strings * v.drives[11], "autonomia": 1.6 * strings * v.drives[4]}
    p = 1.0 / (1.0 + math.exp(-3.0 * (0.25 + sum(for_.values()) / 2 - sum(against.values()))))
    yes = w.rng.uniform("porta.resposta", v.id) < p
    side = for_ if yes else against if strings else for_
    why = max(sorted(side), key=lambda k: side[k])
    log(w, "porta", [v.id, who], PT[why] if yes or strings else "preferiu seguir por conta própria", accepted=yes, p=round(p, 3), strings=round(strings, 3), amount=amount, project=v.project["name"])
    book[v.id] = w.time
    count(w, "portas_aceitas" if yes else "portas_recusadas")
    from ..society import relations
    if yes:
        from ..economy.household import earn
        earn(w, v, "ext.clientes", amount, "trabalho próprio", v.project["name"])
        if standing.on(w):
            standing.benefit(w, who, v.id, amount, "oportunidade", strings)
        emotions.feel(w, v, {"satisfaction": 0.15, "confidence": 0.12})
    else:
        emotions.feel(w, v, {"confidence": 0.06, "stress": 0.05})
        if strings:
            relations.change(w, v, who, ((V.ADMIRATION, -0.6), (V.TRUST, -0.4)), 0.12 * strings)


# -- another look at somebody admired ---------------------------------------------------------------------------
def revise(w, v, o: str, harm: float, cause: str) -> float:
    """v comes to believe that o harmed somebody else. Returns how much the opinion fell. Attraction is not touched."""
    if not on(w) or harm <= 0 or o not in w.vits or o == v.id or not v.adult:
        return 0.0
    care = 0.55 * v.drives[11] + 0.45 * v.traits[5]                               # justice and honesty
    k = min(1.0, harm) * care * (1.0 - 0.35 * max(0.0, v.rel_to(o)[V.AFFECTION]))   # fond people look for excuses first
    from ..society import relations
    before = regard(v, o)
    relations.change(w, v, o, ((V.ADMIRATION, -1.0), (V.RESPECT, -0.7), (V.TRUST, -0.9)), 0.45 * k)
    log(w, "revisao", [v.id, o], cause, frm=round(before, 3), to=round(regard(v, o), 3), harm=round(harm, 3))
    return before - regard(v, o)


def problems(w) -> list[str]:
    return [f"{k}: confiança que ficou fora de 0..1" for k, x in w.story.get("worth", {}).items() if not 0 <= x["x"] <= 1]
