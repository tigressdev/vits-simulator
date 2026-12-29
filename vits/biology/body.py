"""Needs as continuous quantities integrated in closed form.

Levels go from 0 (critical) to 100 (satisfied). Between two events every rate is constant,
so the level at any instant is known exactly: there is no tick, and looking at a Vit never
changes the Vit (``read`` is pure, only ``settle`` writes and only the engine calls it).
"""
from __future__ import annotations

import math

from ..vocab import BLADDER, ENERGY, FUN, HUNGER, HYGIENE, SOCIAL

HOUR = 60.0
# Relative importance of each need when it is empty (design choice).
_IMPORTANCE = {HUNGER: 1.0, ENERGY: 1.0, HYGIENE: 0.72, BLADDER: 1.1, SOCIAL: 0.62, FUN: 0.6}
WEIGHT = tuple(_IMPORTANCE[i] for i in range(6))


def rates(p, traits, body, age: int) -> tuple:
    """Per-minute decay while awake, plus the waking time constant (minutes)."""
    noise, recovery, appetite, satiety, metabolism, activity, stress = body
    child = age < 13
    return (
        p.hunger_rate / HOUR * (0.72 + 0.36 * appetite + 0.20 * metabolism),
        0.0,
        p.hygiene_rate / HOUR * (0.85 + 0.30 * activity),
        p.bladder_rate / HOUR * (0.92 + 0.16 * metabolism + (0.12 if child else 0.0) + (0.10 if age > 65 else 0.0)),
        p.social_rate / HOUR * (0.40 + 1.20 * traits[2]),
        p.fun_rate / HOUR * (0.62 + 0.40 * traits[0] + 0.36 * traits[6]) * (1.15 if child else 1.0),
        p.wake_tau_h * HOUR * (1.10 - 0.20 * metabolism),
    )


def read(v, t: int, p) -> list[float]:
    """Need levels at time ``t`` under the current activity. Pure: nothing is stored."""
    dt = t - v.needs_t
    n = v.needs
    if dt <= 0:
        return list(n)
    r = v._cache.rates
    g = v.gain
    out = [0.0] * 6
    if v.asleep:
        slow = p.asleep_factor
        for i in (HUNGER, HYGIENE, BLADDER):
            out[i] = max(0.0, n[i] - r[i] * slow * dt)
        for i in (SOCIAL, FUN):
            out[i] = max(0.0, n[i] - r[i] * 0.15 * dt)
        out[ENERGY] = 100.0 - (100.0 - n[ENERGY]) * math.exp(-dt / v.sleep_tau)
        return out
    for i in (HUNGER, HYGIENE, BLADDER, SOCIAL, FUN):
        x = n[i] + ((g[i] if g else 0.0) - r[i]) * dt
        out[i] = 0.0 if x < 0 else 100.0 if x > 100 else x
    tau = r[6]
    drain = (v.effort / HOUR - (g[ENERGY] if g else 0.0)) * tau  # points per minute, times tau
    out[ENERGY] = min(100.0, max(0.0, (n[ENERGY] + drain) * math.exp(-dt / tau) - drain))
    return out


def settle(v, t: int, p) -> None:
    """Commit the closed-form solution up to ``t`` and accumulate the time integrals used in reports."""
    dt = t - v.needs_t
    if dt <= 0:
        return
    after = read(v, t, p)
    integral = v.stats["need"]
    low = v.stats["low"]
    for i in range(6):
        integral[i] += 0.5 * (v.needs[i] + after[i]) * dt
        if after[i] < 25 and v.needs[i] < 25:
            low[i] += dt
    v.stats["clock"] += dt
    v.needs = after
    v.needs_t = t


def time_until(v, need: int, level: float, p, gain=None, effort: float | None = None, asleep: bool | None = None) -> float:
    """Minutes until a need falls to ``level`` with the given activity; inf when it never does."""
    x = v.needs[need]
    if x <= level:
        return 0.0
    r = v._cache.rates
    sleeping = v.asleep if asleep is None else asleep
    if need == ENERGY:
        if sleeping:
            return math.inf
        tau = r[6]
        drain = (v.effort if effort is None else effort) / HOUR * tau
        ratio = (x + drain) / (level + drain) if level + drain > 0 else math.inf
        return tau * math.log(ratio) if ratio < math.inf else math.inf
    g = 0.0 if sleeping else (gain if gain is not None else (v.gain or (0,) * 6))[need]
    fall = r[need] * (p.asleep_factor if sleeping and need in (HUNGER, HYGIENE, BLADDER) else 0.15 if sleeping else 1.0) - g
    return (x - level) / fall if fall > 0 else math.inf


def discomfort(level: float, curve: float) -> float:
    """Convex disutility of a need: flat when satisfied, steep when nearly empty."""
    d = ((100.0 - level) / 100.0) ** curve
    if level < 25.0:
        d += 1.3 * ((25.0 - level) / 25.0) ** 2
    return d
