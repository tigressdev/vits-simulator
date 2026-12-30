"""How the eight extra dimensions move on their own, and the readings computed from them.

Stored dimensions have separate causal roles:

    attachment   what makes losing somebody costly and going back likely. Slow.
    commitment   the decision to stay. Investment model: satisfaction + investment + attachment - alternatives.
    novelty      what is still unknown. Spent by contact, partly restored by absence.
    desire       accumulates while there is attraction and novelty; drops after it is satisfied.
    hope         expected future of the tie. Moves by surprise, which is why irregular attention keeps it alive.
    jealousy     fast alarm. Fades in days when nothing feeds it.
    scar         hysteresis: lowers the ceiling of trust, amplifies new offences, never fully leaves.
    disclosure   what a has told b about herself. Source of closeness and of exposure.

Love, fear of loss, dependency, power, vulnerability and the wish to reconcile are readings: they
combine stored numbers, money and history, so nothing is counted twice in a decision.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..simulation.clock import DAY
from . import phases, terms as T
from .state import PEAK, ensure, feel, mate, other, row, shared_years, tie, ties_of, years

AFF, TRU, ATT, ADM, RES, RST, FAM = range(7)
FLOW_DAYS = 30.0
KIN_CHILDREN = 0.12


def courtable(w, a: str, b: str) -> bool:
    """Only two adults who are not blood relatives can hold a romantic dimension at all."""
    from .hooks import blood
    return min(w.vits[a].age, w.vits[b].age) >= 18 and not blood(w, a, b)


def together(w, a: str, b: str) -> bool:
    va, vb = w.vits[a], w.vits[b]
    return va.home == vb.home and a not in w.story["away"] and b not in w.story["away"]


def gap_days(w, a: str, b: str) -> float:
    m = w.vits[a].met.get(b)
    return (w.time - m[0]) / DAY if m else 60.0


# -- slow change -------------------------------------------------------------------------------------------
def daily(w) -> None:
    """One step per day for every record, always in the same order."""
    p = w.p
    keep_desire, keep_hope = math.exp(-1 / p.desire_days), math.exp(-1 / p.hope_days)
    keep_jealousy, keep_scar, keep_attachment = math.exp(-1 / p.jealousy_days), math.exp(-1 / p.scar_days), math.exp(-1 / p.attachment_days)
    from . import plastic
    learns = plastic.on(w)
    for key in sorted(w.story["bond"]):
        a, b = key.split(">")
        va, r, x = w.vits[a], w.vits[a].rel_to(b), w.story["bond"][key]
        t, near, gap = tie(w, a, b), together(w, a, b), gap_days(w, a, b)
        x[T.JEALOUSY] *= keep_jealousy
        floor = p.repair_floor * x[PEAK]
        if x[T.SCAR] > floor:
            x[T.SCAR] = floor + (x[T.SCAR] - floor) * keep_scar
        # attachment: fed by living together, eroded by absence down to what the shared past sustains
        root = 0.75 * shared_years(w, a, b)
        if near and t is not None and t["kind"] in T.COUPLE:
            goal = min(1.0, max(0.0, t["hold"] * (0.55 + 0.40 * root + 0.30 * (satisfaction(w, a, b) - 0.40))))
            x[T.ATTACHMENT] += 0.010 * (goal - x[T.ATTACHMENT])
        elif gap > 3 and x[T.ATTACHMENT] > root:
            x[T.ATTACHMENT] = root + (x[T.ATTACHMENT] - root) * keep_attachment
        # novelty: daily life wears it down, distance brings part of it back
        roof = max(0.05, 1.0 - 0.8 * r[FAM])
        if near:
            x[T.NOVELTY] += 0.03 * (0.05 - x[T.NOVELTY]) if x[T.NOVELTY] > 0.05 else 0.0
        elif gap > 2 and x[T.NOVELTY] < roof:
            x[T.NOVELTY] += p.novelty_return * (roof - x[T.NOVELTY])
        # desire: builds up while something pulls, leaks away by itself
        pull = r[ATT] * (0.40 + 0.60 * x[T.NOVELTY]) * (0.55 + 0.45 * phases.mind(w, va)[1][7]) * max(0.0, 1 - 0.7 * r[RST])
        x[T.DESIRE] = x[T.DESIRE] * keep_desire + p.desire_rate * pull * (1 - x[T.DESIRE])
        base = grounds(w, a, b, t)
        x[T.HOPE] = base + (x[T.HOPE] - base) * keep_hope
        if courtable(w, a, b):
            x[T.COMMITMENT] += p.commitment_rate * (stay(w, a, b, t) - x[T.COMMITMENT])
        else:
            x[T.COMMITMENT] = x[T.DESIRE] = x[T.JEALOUSY] = 0.0
        for i in range(8):
            x[i] = min(1.0, max(0.0, x[i]))
        if b in va.rel:  # strangers share one read-only default: nothing of theirs to settle
            settle(w, key, r, x, plastic.of(w, a, b) is not None if learns else False)
    often, less = w.story["often"], math.exp(-1 / 5.0)
    for k in sorted(often):
        often[k] *= less
        if often[k] < 0.02:
            del often[k]
    fade = math.exp(-1 / FLOW_DAYS)
    flow = w.story["flow"]
    for k in sorted(flow):
        flow[k] *= fade
        if flow[k] < 5:
            del flow[k]


def settle(w, key: str, r: list, x: list, learned: bool = False) -> None:
    """Adaptation: people get used to each other, for better and for worse.

    Affection, trust, attraction, admiration and respect are pulled back to a usual level, and the
    usual level follows them much more slowly. After a wound the way back up is slower and the
    usual level sinks faster, so the same kindness no longer brings the couple to the same place.
    """
    p, level = w.p, w.story["level"].get(key)
    if level is None:
        level = w.story["level"][key] = [round(z, 6) for z in r[:5]]
    for i in range(5):
        if learned and i == ATT:  # attraction with its own record: see plastic.py
            continue
        gap = r[i] - level[i]
        if gap < 0:
            level[i] += gap / p.level_days * (1.0 + 6.0 * x[T.SCAR])
            r[i] -= gap / p.adapt_days * (1.0 - x[T.SCAR]) ** 2
        else:
            level[i] += gap / p.level_days
            r[i] -= gap / p.adapt_days


def grounds(w, a: str, b: str, t: dict | None) -> float:
    """Level of hope that facts alone sustain, before any surprise."""
    if t is None:
        return 0.10
    named = {T.MARRIAGE: 0.62, T.DATING: 0.55, T.AFFAIR: 0.22, T.COURTSHIP: 0.24, T.PAST: 0.10}.get(t["kind"], 0.1)
    return named * (0.55 + 0.45 * trust01(w, a, b)) * (0.4 if t["climate"] in (T.APART, T.ENDED) else 1.0)


def stay(w, a: str, b: str, t: dict | None) -> float:
    """Where commitment is heading (Rusbult's investment model, with the weights of this project)."""
    base = {T.MARRIAGE: 0.24, T.DATING: 0.16, T.AFFAIR: 0.04, T.COURTSHIP: 0.0}.get(t["kind"], 0.0) if t is not None and t["climate"] != T.ENDED else 0.0
    invested = shared_years(w, a, b) + KIN_CHILDREN * len(set(children(w, a)) & set(children(w, b)))
    x = base + 0.26 * satisfaction(w, a, b) + 0.22 * min(1.0, invested) + 0.24 * feel(w, a, b, T.ATTACHMENT) * w.p.attachment_weight - 0.30 * alternatives(w, a, b)
    return min(1.0, max(0.0, x))


def children(w, a: str) -> list[str]:
    return [k for k, v in w.vits.items() if a in v.parents]


def alternatives(w, a: str, b: str) -> float:
    """The best other possibility a believes to have: desire weighted by hope."""
    best = 0.0
    for t in ties_of(w, a):
        o = other(t, a)
        if o != b and t["climate"] != T.ENDED and t["kind"] != T.PAST:
            best = max(best, feel(w, a, o, T.DESIRE) * (0.4 + 0.6 * feel(w, a, o, T.HOPE)) + 0.35 * feel(w, a, o, T.ATTACHMENT))
    return min(1.0, best)


# -- readings ------------------------------------------------------------------------------------------------
def trust01(w, a: str, b: str) -> float:
    return 0.5 * (w.vits[a].rel_to(b)[TRU] + 1.0)


def warmth(w, a: str, b: str) -> float:
    r = w.vits[a].rel_to(b)
    return min(1.0, 0.32 * max(0.0, r[AFF]) + 0.16 * trust01(w, a, b) + 0.12 * r[ADM] + 0.10 * r[RES] + 0.12 * r[ATT] + 0.18 * feel(w, a, b, T.ATTACHMENT))


def strain(w, a: str, b: str) -> float:
    """Everything a holds against staying: resentment, distrust, alarm, scars and unsolved subjects."""
    r, t = w.vits[a].rel_to(b), tie(w, a, b)
    load = max((i["load"] for i in t["issues"] if i["who"] == a), default=0.0) if t else 0.0
    return min(1.0, 0.44 * r[RST] + 0.20 * (1 - trust01(w, a, b)) + 0.18 * feel(w, a, b, T.JEALOUSY) + 0.12 * feel(w, a, b, T.SCAR) + 0.26 * load)


def satisfaction(w, a: str, b: str) -> float:
    return min(1.0, max(0.0, 0.42 + 0.95 * (warmth(w, a, b) - 0.45) - 0.95 * (strain(w, a, b) - 0.15)))


def love(w, a: str, b: str) -> float:
    r = w.vits[a].rel_to(b)
    return min(1.0, 0.36 * max(0.0, r[AFF]) + 0.30 * feel(w, a, b, T.ATTACHMENT) + 0.12 * r[ADM] + 0.12 * r[RES] + 0.10 * trust01(w, a, b))


def fear_of_loss(w, a: str, b: str) -> float:
    t = tie(w, a, b)
    threat = {T.APART: 1.0, T.CONFLICT: 0.7, T.DISTANT: 0.6, T.SUSPICIOUS: 0.6, T.WORN: 0.25}.get(t["climate"], 0.0) if t else 0.0
    return min(1.0, feel(w, a, b, T.ATTACHMENT) ** 0.8 * (0.52 + 0.33 * feel(w, a, b, T.COMMITMENT) + 0.22 * threat) * w.p.attachment_weight)


def emotional_dependency(w, a: str, b: str) -> float:
    """How much of the affection in a's life comes from b, for somebody who values autonomy less or more."""
    v = w.vits[a]
    others = sorted((max(0.0, r[AFF]) for o, r in v.rel.items() if o != b), reverse=True)[:4]
    alone = 1.0 - min(1.0, sum(others) / 2.4)
    return min(1.0, feel(w, a, b, T.ATTACHMENT) * (0.45 + 0.55 * alone) * (1.15 - 0.6 * v.drives[4]))


def income(w, a: str) -> float:
    """Monthly earnings of somebody, in centavos."""
    v = w.vits[a]
    pay = v.job["wage"] * len(v.job["days"]) * 4.3 if v.job and v.job["active"] else 0.0
    return pay + 30.0 * v.pension


def financial_dependency(w, a: str, b: str) -> float:
    """Share of a's money that comes from b."""
    got = w.story["flow"].get(f"{b}>{a}", 0.0)
    return got / (got + income(w, a) + 1500.0) if got else 0.0


def power_gap(w, a: str, b: str) -> float:
    """What b could do to a's life that a could not do back: money, age and office. -1..1."""
    def weight(x):
        v = w.vits[x]
        return math.log1p((w.ledger.balance(x) + 0.5 * w.ledger.balance(v.house) + 3 * income(w, x)) / 5000.0) + 0.8 * v.drives[3] + 0.012 * min(70, v.age)
    return math.tanh(0.45 * (weight(b) - weight(a)))


def vulnerability(w, a: str, b: str) -> float:
    """What b could use against a: things told, minus the confidence that b would not."""
    return min(1.0, feel(w, a, b, T.DISCLOSURE) * (1.25 - 0.7 * trust01(w, a, b)) + 0.25 * max(0.0, power_gap(w, a, b)) * feel(w, a, b, T.DISCLOSURE))


def forgiveness(w, a: str, b: str) -> float:
    x = row(w, a, b)
    return 1.0 if x is None or x[PEAK] < 0.05 else 1.0 - x[T.SCAR] / x[PEAK]


def wish_to_reconcile(w, a: str, b: str) -> float:
    r = w.vits[a].rel_to(b)
    x = 0.62 * feel(w, a, b, T.ATTACHMENT) * w.p.attachment_weight + 0.30 * fear_of_loss(w, a, b) + 0.22 * max(0.0, r[AFF]) - 0.42 * r[RST] - 0.30 * feel(w, a, b, T.SCAR)
    return min(1.0, max(0.0, x))


def reading(w, a: str, b: str) -> dict[str, float]:
    """All readings of a towards b, for reports and the interface."""
    out = {"love": love, "satisfaction": satisfaction, "fear_of_loss": fear_of_loss, "emotional_dependency": emotional_dependency, "financial_dependency": financial_dependency,
           "power_gap": power_gap, "vulnerability": vulnerability, "wish_to_reconcile": wish_to_reconcile, "forgiveness": forgiveness}
    return {k: round(f(w, a, b), 3) for k, f in out.items()} | {"shared_identity": round(shared_years(w, a, b), 3)}


def full(w, a: str, b: str) -> dict[str, float]:
    """Seven basic dimensions, eight extra ones and the readings."""
    r = w.vits[a].rel_to(b)
    return {k: round(r[i], 3) for i, k in enumerate(V.RELATION)} | {k: round(feel(w, a, b, i), 3) for i, k in enumerate(T.BOND)} | reading(w, a, b)


# -- events that touch the extra dimensions -------------------------------------------------------------------
def surprise(w, a: str, b: str, signal: float, weight: float = 1.0) -> float:
    """A sign about the future of the tie, 0 (terrible) to 1 (excellent). What moves hope is the difference. Small gestures weigh less."""
    x = ensure(w, a, b)
    error = signal - x[T.HOPE]
    x[T.HOPE] = min(1.0, max(0.0, x[T.HOPE] + weight * w.p.hope_rate * error))
    return error


def wound(w, a: str, b: str, depth: float) -> float:
    """A break of confidence. Hurts more where it had already hurt. Returns how deep it went."""
    x = ensure(w, a, b)
    depth = min(1.0, depth * (1.0 + w.p.scar_echo * x[T.SCAR]))
    x[T.SCAR] += depth * (1.0 - x[T.SCAR])
    x[PEAK] = max(x[PEAK], x[T.SCAR])
    r = w.vits[a].bond(b)
    r[TRU] = min(r[TRU], ceiling(w, a, b))
    from . import plastic
    plastic.shock(w, a, b, depth)
    return depth


def mend(w, a: str, b: str, amount: float) -> None:
    """Repair after an apology that was heard. It has a floor: part of the worst moment stays."""
    x = ensure(w, a, b)
    floor = w.p.repair_floor * x[PEAK]
    if x[T.SCAR] > floor:
        x[T.SCAR] = floor + (x[T.SCAR] - floor) * (1.0 - amount)


def ceiling(w, a: str, b: str) -> float:
    from .state import ceiling as top
    return top(w, a, b)


def meet(w, a: str, b: str, q: float, done: float, romantic: float) -> None:
    """What one encounter leaves in a. ``romantic``: 0 for friendly contact, 1 for a date."""
    x, p = ensure(w, a, b), w.p
    from .hooks import fresh
    step = p.tie_step * done * fresh(w, a, b) * phases.closeness(w, a)
    if q > 0:
        x[T.ATTACHMENT] += step * (0.25 + 0.75 * romantic) * q * (1 - x[T.ATTACHMENT])
        x[T.DISCLOSURE] += step * 0.6 * q * (1 - x[T.DISCLOSURE])
        x[T.DESIRE] += 0.10 * romantic * q * w.vits[a].rel_to(b)[ATT] * (1 - x[T.DESIRE])
    x[T.NOVELTY] -= p.novelty_loss * (0.25 + 0.75 * romantic) * done * x[T.NOVELTY]
    if romantic:
        surprise(w, a, b, 0.5 + 0.45 * q)


def married(w, a: str) -> str:
    m = mate(w, a)
    t = tie(w, a, m) if m else None
    return m if t and t["kind"] == T.MARRIAGE else ""


__all__ = ["daily", "reading", "full", "love", "satisfaction", "strain", "warmth", "fear_of_loss", "wish_to_reconcile", "surprise", "wound", "mend", "meet", "years"]
