"""When does someone get the urge to call a friend, change the routine or have it out?

Each urge has a Weibull proportional-hazard clock (simulation/hazard.py). Context enters as a
covariate that is constant between refreshes; every refresh first accumulates the past with
the old value. The clock only produces an *urge*. Whether it becomes an action still depends
on opportunity, on the other person and on everything else the Vit wants.
"""
from __future__ import annotations

from ..biology.body import read
from ..simulation.hazard import HazardClock
from ..simulation.scheduler import P_IMPULSE
from ..vocab import ATTRACTION, IMPULSES, RESENTMENT, SOCIAL, FUN
from . import emotions

SHAPE = 1.6
SCALE_H = {"contact": 84.0, "novelty": 110.0, "romance": 130.0, "unburden": 170.0, "confront": 220.0}
REFRESH = 360          # minutes between context refreshes
URGE_LASTS = 16 * 60   # an ignored urge fades


def _threshold(w, v, kind: str) -> float:
    return w.content.registry.draw("social.limiar", w.rng, f"{v.id}/{kind}")


def start(w, v) -> None:
    for kind in IMPULSES:
        if kind == "romance" and not v.adult:
            continue
        # people do not start day one all "just renewed": age the clock by a random part of its scale
        age = int(w.rng.fixed("impulso", v.id, kind) * SCALE_H[kind] * 60 * 0.8)
        v.clocks[kind] = HazardClock(SHAPE, SCALE_H[kind], w.time - age, _threshold(w, v, kind))
        v.clocks[kind].updated = w.time


def covariates(w, v) -> dict[str, dict[str, float]]:
    """Additive terms of each log-multiplier, by name (shown in the laboratory)."""
    e = emotions.at(v, w.time)
    tr, needs = v.traits, read(v, w.time, w.p)
    grudge = max((r[RESENTMENT] for r in v.rel.values()), default=0.0)
    pull = max((r[ATTRACTION] for r in v.rel.values()), default=0.0)
    return {
        "contact": {"solidão": 1.4 * (e[2] - 0.2), "extroversão": 1.0 * (tr[2] - 0.5), "necessidade social": 1.0 * (0.5 - needs[SOCIAL] / 100)},
        "novelty": {"tédio": 1.4 * (e[7] - 0.25), "abertura": 1.2 * (tr[0] - 0.5), "tolerância a risco": 0.8 * (tr[7] - 0.5), "diversão": 0.8 * (0.5 - needs[FUN] / 100)},
        "romance": {"atração": 1.8 * (pull - 0.4), "motivação romântica": 1.4 * (v.drives[7] - 0.4), "esperança": 0.6 * (e[6] - 0.4)},
        "unburden": {"estresse": 2.4 * (e[3] - 0.25), "sensibilidade": 0.8 * (tr[4] - 0.5)},
        "confront": {"frustração": 2.0 * (e[1] - 0.18), "ressentimento": 2.2 * (grudge - 0.3), "assertividade": 0.9 * (tr[8] - 0.5)},
    }


def refresh(w, v) -> None:
    """Adopt the current context and schedule whatever will fire before the next refresh."""
    terms = covariates(w, v)
    for kind, clock in v.clocks.items():
        clock.set_context(w.time, sum(terms[kind].values()))
        due = clock.fires_at()
        if due < w.time + REFRESH:
            w.agenda.at(max(due, w.time), "urge", {"v": v.id, "k": kind}, P_IMPULSE, w.rng.tiebreak(due, v.id))


def fire(w, v, kind: str) -> bool:
    clock = v.clocks[kind]
    if clock.paused_at is not None or not clock.ready(w.time):
        return False
    v.urges[kind] = w.time
    clock.renew(w.time, _threshold(w, v, kind))
    v.stats["urges"][kind] = v.stats["urges"].get(kind, 0) + 1
    return True


def strength(v, kind: str, t: int) -> float:
    """Remaining force of an urge that has fired and was not yet acted on."""
    born = v.urges.get(kind)
    if born is None:
        return 0.0
    left = 1.0 - (t - born) / URGE_LASTS
    return left if left > 0 else 0.0


def pause_all(w) -> None:
    for v in w.vits.values():
        for c in v.clocks.values():
            c.pause(w.time)


def resume_all(w) -> None:
    """Clocks continue from the age they had. A pause of zero minutes leaves no trace."""
    for v in w.vits.values():
        slept = max((w.time - c.paused_at for c in v.clocks.values() if c.paused_at is not None), default=0)
        for c in v.clocks.values():
            c.resume(w.time)
        if slept:
            v.urges = {k: t + slept for k, t in v.urges.items()}
            refresh(w, v)
