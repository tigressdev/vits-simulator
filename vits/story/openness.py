"""Adult ages, and orientation as something a person may still be finding out (V0.4, experimental, off by default).

Two switches that do not depend on each other.

``adult_ages``    No ceiling on the difference of age between adults. Minors, relatives by blood and a
                  no stay absolute. The difference does not vanish: it weighs as a different moment of
                  life and, for whoever has less power, as the fear of depending. It never adds.
``openness_layer``  Five things kept apart: whom somebody may be drawn to (``Story.drawn``), what they
                  call it (``named``), what they have felt (``felt``), how open they are to finding
                  out (``open``) and who knows (``shown``). Only people for whom the author opened
                  that door have one. It is opened by a good person, never by money, insistence or
                  an old wound, and most lives go by without it.

    w.story["self"][person][gender] = {felt, known, t, by}
"""
from __future__ import annotations

from .. import vocab as V
from . import chemistry, terms as T
from .state import feel, log


# -- ages -----------------------------------------------------------------------------------------------------
def ages(w) -> bool:
    return w.story is not None and w.p.adult_ages >= 0.5


def asymmetry(w, v, x) -> tuple[str, float]:
    """What a large difference of age asks of v, in utils (zero or negative), and its name."""
    gap = abs(v.age - x.age)
    if not ages(w) or gap <= 10:
        return "", 0.0
    from . import bonds
    from .moves import caution
    from .state import mate
    if mate(w, v.id) == x.id:
        return "", 0.0
    k = min(1.0, (gap - 10) / 30)
    stage = k * (0.45 + 0.90 * caution(w, v))
    power = max(0.0, bonds.power_gap(w, v.id, x.id)) * (0.3 + 0.9 * v.drives[4]) if v.age < x.age else 0.0
    if power > stage:
        return "Medo de depender de quem tem mais poder", -w.p.age_weight * (stage + power)
    return "Momentos diferentes da vida", -w.p.age_weight * (stage + power)


# -- finding out ------------------------------------------------------------------------------------------------
def on(w) -> bool:
    return w.story is not None and w.p.openness_layer >= 0.5


def includes(w, vid: str, gender: str) -> bool:
    """Has somebody already found out that they may be drawn to this gender?"""
    x = w.story.get("self", {}).get(vid, {}).get(gender) if w.story is not None else None
    return bool(x and x["known"])


def explore(w, me, o, q: float, done: float, near: float) -> None:
    """A good hour with somebody outside what me believed about themselves. ``near``: how personal it was."""
    if not on(w) or q <= 0.1 or done < 0.4 or not (me.adult and o.adult):
        return
    g = o.card["gender"]
    door = w.content.story.horizons.get(me.id, {}).get("open", {}).get(g, 0.0)
    if door <= 0 or g in w.content.story.drawn.get(me.id, {}).get("to", ()) or includes(w, me.id, g):
        return
    from ..society import relations
    if not relations.can_romance(w, me, o):
        return
    c = chemistry.click(w, me.id, o.id)
    if c < 0.35:                                   # no spark, nothing to find out
        return
    r = me.rel_to(o.id)
    x = w.story.setdefault("self", {}).setdefault(me.id, {}).setdefault(g, {"felt": 0.0, "known": False, "t": w.time, "by": ""})
    warm = 0.4 * max(0.0, r[V.TRUST]) + 0.4 * max(0.0, r[V.AFFECTION]) + 0.4 * feel(w, me.id, o.id, T.DISCLOSURE)
    x["felt"] = min(1.0, x["felt"] + w.p.openness_rate * door * c * q * done * (0.3 + 0.7 * near) * (0.25 + warm))
    if x["felt"] >= 0.5:
        x.update(known=True, t=w.time, by=o.id)
        log(w, "descoberta", [me.id, o.id], f"{chemistry.PT[chemistry.strongest(w, me.id, o.id)]} e a confiança", gender=g, private=True)


def problems(w) -> list[str]:
    out = []
    for vid, x in w.story.get("self", {}).items():
        if not w.vits[vid].adult:
            out.append(f"{vid}: descoberta de orientação em menor")
        for g in x:
            if not w.content.story.horizons.get(vid, {}).get("open", {}).get(g):
                out.append(f"{vid}: abertura que a autora não escreveu")
    return out
