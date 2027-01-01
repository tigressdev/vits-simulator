"""An understanding nobody said aloud (V0.4, experimental, off by default).

Two people who have lived together for many years may come to leave some things unasked. It is never
an opening condition and never a flag of a couple: it grows on each side apart, only from what that
side already suspects and chose not to turn into a war, and it can end.

It is not permission. It holds inside limits (nothing in public, nobody the other holds dear), it
changes only what the line costs to whoever crosses it, and never what a third person answers. Each
side has its own number, so one may believe in an understanding that the other does not share.

    w.story["tacit"]["a|b"] = {a: 0..1, b: 0..1, on, t}
"""
from __future__ import annotations

from .. import vocab as V
from . import bonds, secrets, terms as T
from .state import feel, log, other, ties_of

YEARS = 8
SHARED = 0.50           # both sides above this: the couple lives by it
LOST = 0.32


def on(w) -> bool:
    return w.story is not None and w.p.tacit_layer >= 0.5


def of(w, a: str, b: str) -> dict | None:
    return w.story.get("tacit", {}).get(T.pair(a, b))


def believes(w, a: str, b: str) -> float:
    x = of(w, a, b) if on(w) else None
    return x[a] if x else 0.0


def _knows(w, a: str, b: str) -> float:
    """How sure a is that b has, or had, somebody else. Reads only the mind of a."""
    best = 0.0
    for fid, k in w.story["know"][a].items():
        f = secrets.fact(w, fid)
        if secrets.kind(f) in secrets.GUILTY and b in f.get("pair", ()) and a not in f.get("pair", ()):
            best = max(best, k["p"])
    return best


def _step(w, a: str, b: str, t: dict) -> float:
    v, r = w.vits[a], w.vits[a].rel_to(b)
    seen = _knows(w, a, b)
    own = any(x["kind"] == T.AFFAIR and x["climate"] != T.ENDED for x in ties_of(w, a) if other(x, a) != b)
    ground = max(seen, 0.5 if own else 0.0)          # somebody with a life of their own also learns what is not asked
    if ground < 0.25:
        return -0.002
    calm = 1.0 - feel(w, a, b, T.JEALOUSY) - 0.8 * r[V.RESENTMENT] - 0.5 * t["tension"]
    leave_be = 0.45 * v.drives[4] + 0.35 * (1.0 - v.drives[12]) + 0.35 * max(0.0, r[V.AFFECTION]) + 0.25 * bonds.satisfaction(w, a, b)
    return w.p.tacit_rate * ground * (0.55 * calm + 0.65 * leave_be - 0.55)


def daily(w) -> None:
    if not on(w):
        return
    book = w.story.setdefault("tacit", {})
    from .state import years
    for key in sorted(w.story["tie"]):
        t = w.story["tie"][key]
        a, b = t["a"], t["b"]
        if t["kind"] != T.MARRIAGE or years(w, t) < YEARS or {a, b} & set(w.story["away"]):
            continue
        if t["climate"] == T.ENDED:
            book.pop(key, None)
            continue
        x = book.setdefault(key, {a: 0.0, b: 0.0, "on": False, "t": w.time})
        for one, two in ((a, b), (b, a)):
            x[one] = min(1.0, max(0.0, x[one] + _step(w, one, two, t)))
            if t["climate"] in (T.CONFLICT, T.APART):
                x[one] *= 0.95
            for fid in w.story["open"]:                 # what everybody knows is no longer unsaid
                f = secrets.fact(w, fid)
                if secrets.kind(f) in secrets.GUILTY and two in f.get("pair", ()) and one not in f.get("pair", ()):
                    x[one] *= 0.90
        if not x["on"] and min(x[a], x[b]) >= SHARED:
            x.update(on=True, t=w.time)
            log(w, "entendimento", [a, b], "o que cada um percebeu e preferiu não perguntar", levels=[round(x[a], 3), round(x[b], 3)], limits=["nada em público", "ninguém querido do outro"])
        elif x["on"] and min(x[a], x[b]) < LOST:
            x.update(on=False, t=w.time)
            log(w, "fim_do_entendimento", [a, b], "um dos dois deixou de aceitar o silêncio", levels=[round(x[a], 3), round(x[b], 3)])


def ease(w, a: str, b: str, third: str) -> float:
    """Factor on what crossing the line costs a, given what a believes that b lets be. Never below 0.6."""
    k = believes(w, a, b)
    if k <= 0:
        return 1.0
    v = w.vits[a]
    if w.vits[b].rel_to(third)[V.AFFECTION] >= 0.40:                      # not somebody dear to the other
        return 1.0
    if v.place and not v.place.startswith("casa.") and len(w.at.get(v.place, ())) > 2:   # not in front of the city
        return 1.0
    return 1.0 - 0.40 * k


def problems(w) -> list[str]:
    out = []
    for k, x in w.story.get("tacit", {}).items():
        a, b = k.split("|")
        if not (0 <= x[a] <= 1 and 0 <= x[b] <= 1):
            out.append(f"{k}: entendimento fora de 0..1")
        if x["on"] and w.story["tie"][k]["kind"] != T.MARRIAGE:
            out.append(f"{k}: entendimento fora de uma união longa")
    return out
