"""Motivational competition: several drives push at once and saturate when attended to.

pressure_d = weight_d * (1 - k * satiation_d)
share_d    = pressure_d^g / sum(pressure^g)          (divisive normalisation)

No drive has a script attached. Two people with the same dominant drive still diverge
because the remaining sixteen, the traits and the situation also enter the sum.

Since the shares add up to one, raising a drive takes push from all the others, even when no choice
puts them in conflict. ``drive_independence`` (V0.3.1, 0 by default) measures the sum against the
person as written instead of as they are now: a new ambition adds its own push and competes for
hours, money and satiation, not for the right of the others to exist.
"""
from __future__ import annotations

import math

DAY = 1440.0


def satiation_at(v, t: int, p) -> list[float]:
    f = math.exp(-(t - v.sat_t) / (p.drive_recovery_days * DAY)) if t > v.sat_t else 1.0
    return [s * f for s in v.satiation]


def push(v, t: int, p, full: bool) -> list[float]:
    """Utility per unit of loading for each drive. ``full`` is False in Lite: top three, no satiation."""
    g = p.drive_contrast
    w = v.drives
    if not full:
        top = v._cache.top
        total = sum(w[i] ** g for i in top) or 1.0
        out = [0.0] * len(w)
        for i in top:
            out[i] = p.drive_weight * w[i] ** g / total
        return out
    f = math.exp(-(t - v.sat_t) / (p.drive_recovery_days * DAY)) if t > v.sat_t else 1.0
    k = p.drive_satiation * f
    raw = [(x * (1.0 - k * s)) ** g for x, s in zip(w, v.satiation)]
    total = sum(raw)
    free = getattr(p, "drive_independence", 0.0)
    if free and v._cache.ref:
        total = (1.0 - free) * total + free * sum((x * (1.0 - k * s)) ** g for x, s in zip(v._cache.ref, v.satiation))
    scale = p.drive_weight / (total or 1.0)
    return [x * scale for x in raw]


def satisfy(v, t: int, p, loadings, amount: float) -> None:
    """Acting on a drive relieves its pressure for a while."""
    now = satiation_at(v, t, p)
    for i, x in loadings:
        if x > 0:
            now[i] += (1.0 - now[i]) * min(1.0, 0.55 * x * amount)
    v.satiation = now
    v.sat_t = t
