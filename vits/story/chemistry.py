"""Physical chemistry (V0.4, experimental, off by default).

What one body notices in another: presence, voice, looks, nearness, humour. It is a different thing
from good conversation, care, admiration, novelty and intimacy, which keep their own places in
``plastic.appraise``. Three rules hold by construction:

    individual   every direction a>b has its own draws and every a has their own tastes, so nobody is
                 attractive to everybody. An authored presence moves the odds, never the outcome
    lived        nothing is felt at a distance: it has to be noticed, face to face, a little each time
    not an act   it changes what is felt now and what the next good hour may teach. It never answers
                 for the other person, never proposes and never weighs in a refusal

    w.story["chem"]["a>b"] = [noticed 0..1, contacts, first time, told]
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..psychology import emotions
from . import plastic
from .state import log

SENSES = ("presenca", "voz", "aparencia", "proximidade", "humor")
PT = {"presenca": "a presença", "voz": "a voz", "aparencia": "a aparência", "proximidade": "a proximidade", "humor": "o humor"}
SPREAD = 0.13           # standard deviation of a weighted mean of five even draws, about
CLOSE = {"passagem": 0.05, "roda": 0.16, "conversa": 0.14, "intima": 0.26, "encontro": 0.36}


def on(w) -> bool:
    return w.story is not None and w.p.chemistry_layer >= 0.5 and plastic.on(w)


def manner(w, vid: str) -> dict:
    """What the author approved about how somebody carries themselves. Empty for almost everybody."""
    return w.content.story.manners.get(vid, {})


def _tastes(w, a: str) -> list[float]:
    x = [0.3 + 1.4 * w.rng.fixed("gosto", a, s) for s in SENSES]
    n = sum(x)
    return [z / n for z in x]


def ease(w, v) -> float:
    """How easily somebody is struck by another person, 0..1. The temperament they began with, not virtue."""
    own, t = manner(w, v.id).get("spark"), v.traits0
    return own if own is not None else min(0.9, max(0.1, 0.5 + 0.30 * (t[7] - 0.5) + 0.20 * (t[0] - 0.5) - 0.25 * (t[1] - 0.5)))


def felt(w, a: str, b: str) -> list[float]:
    """Each sense of a about b, 0..1. The presence of b moves it by at most a quarter."""
    show = manner(w, b).get("allure", {})
    return [min(1.0, max(0.0, w.rng.fixed("sentido", a, b, s) + 0.5 * (show.get(s, 0.5) - 0.5))) for s in SENSES]


def _z(w, a: str, b: str) -> float:
    """Where b stands for a, in standard deviations from the middle."""
    key = ("quimica fisica", a, b)
    got = w.compat.get(key)
    if got is None:
        got = w.compat[key] = (sum(k * x for k, x in zip(_tastes(w, a), felt(w, a, b))) - 0.5) / SPREAD
    return got


def click(w, a: str, b: str) -> float:
    """Chemistry of a for b once fully noticed, 0..1. b for a is another draw. Most pairs have little."""
    return 1.0 / (1.0 + math.exp(-1.7 * (_z(w, a, b) - 1.5 + 1.2 * ease(w, w.vits[a]))))


def rank(w, a: str, b: str) -> float:
    """The same impression as a position among all, 0..1, half of the people above the middle."""
    return 1.0 / (1.0 + math.exp(-1.7 * _z(w, a, b)))


def blend(w, a: str, b: str, other: float) -> float:
    """Body and everything else in one taste. It changes who, not how much people like each other on the whole."""
    u = min(0.995, max(0.005, other))
    return 1.0 / (1.0 + math.exp(-1.7 * (0.60 * math.log(u / (1.0 - u)) / 1.7 + 0.80 * _z(w, a, b))))


def strongest(w, a: str, b: str) -> str:
    return max(zip((k * x for k, x in zip(_tastes(w, a), felt(w, a, b))), SENSES))[1]


def noticed(w, a: str, b: str) -> float:
    x = w.story.get("chem", {}).get(f"{a}>{b}")
    return x[0] if x else 0.0


def level(w, a: str, b: str) -> float:
    """What a has felt of it so far."""
    return click(w, a, b) * noticed(w, a, b)


def part(w, me, o) -> tuple[str, float, float] | None:
    """(name, weight, value) for the appraisal of an hour. Below the middle it says "nice person, no spark", above it adds."""
    n = noticed(w, me.id, o.id)
    if n < 0.15:
        return None
    value = 2.0 * rank(w, me.id, o.id) - 1.0
    return f"quimica:{strongest(w, me.id, o.id)}", w.p.chemistry_weight * (0.35 + 0.65 * ease(w, me)) * n, value * n


def mood(w, me) -> float:
    """The same person on another day: worry and tiredness dull it."""
    e, b = emotions.at(me, w.time), me._cache.baseline
    return min(1.4, max(0.4, 1.0 + 0.8 * (e[0] - b[0]) - 0.9 * (e[3] - b[3])))


def meet(w, me, o, how: str, q: float = 0.2, done: float = 1.0, boost: float = 1.0) -> None:
    """me was near o. ``how`` is how near. Only people who may be drawn to each other get a record."""
    if not on(w) or done < 0.4:
        return
    from .clocks import may
    if not may(w, me, o):
        return
    book, key = w.story.setdefault("chem", {}), f"{me.id}>{o.id}"
    x = book.setdefault(key, [0.0, 0, w.time, False])
    x[0] = min(1.0, x[0] + CLOSE[how] * boost * done * (1.0 - x[0]))
    x[1] += 1
    c = level(w, me.id, o.id)
    if not x[3] and c >= 0.30:
        x[3] = True
        log(w, "quimica", [me.id, o.id], PT[strongest(w, me.id, o.id)], level=round(c, 3), how=how)
    if q <= -0.2 or c < 0.12:
        return
    r = me.bond(o.id)
    goal = min(0.90, 0.12 + 0.78 * c) * (1.0 - 0.6 * r[V.RESENTMENT])
    if goal > r[V.ATTRACTION]:         # an impression of now: it fades in days unless something repeats it
        r[V.ATTRACTION] += w.p.chemistry_spark * CLOSE[how] / CLOSE["encontro"] * boost * mood(w, me) * (goal - r[V.ATTRACTION])
        if plastic.on(w):
            plastic.ensure(w, me, o)


def crossings(w) -> None:
    """People who happen to be in the same public place notice each other a little. Twice a day, nobody is moved."""
    if not on(w) or w.time % 1440 not in (720, 1080):
        return
    for place in sorted(w.at):
        if not place.startswith("lugar."):
            continue
        here = [v for v in (w.vits[x] for x in sorted(w.at[place])) if v.adult and not v.asleep]
        for i, a in enumerate(here[:-1]):
            b = here[i + 1 + int(w.rng.uniform("cruzar", a.id) * (len(here) - i - 1))]
            meet(w, a, b, "passagem")
            meet(w, b, a, "passagem")


def problems(w) -> list[str]:
    from .clocks import may
    out = []
    for k, x in w.story.get("chem", {}).items():
        a, b = k.split(">")
        if not 0 <= x[0] <= 1:
            out.append(f"{k}: química fora de 0..1")
        if not may(w, w.vits[a], w.vits[b]):
            out.append(f"{k}: química entre pessoas que não podem")
    return out
