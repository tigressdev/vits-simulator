"""Sleep: two-process recovery, furniture, noise and stress.

Homeostatic pressure follows the two-process model (Borbely; Daan, Beersma & Borbely, 1984):
energy decays exponentially while awake and recovers exponentially asleep, and a circadian
cosine moves the threshold for falling asleep and waking up. Furniture, noise, stress and
the personal predisposition only change the recovery time constant.
"""
from __future__ import annotations

import math

from ..vocab import ENERGY

DAY = 1440


def circadian(t: int, shift: float = 0.0) -> float:
    """+1 at the biological night (03:00), -1 twelve hours later. ``shift`` in hours, later is positive."""
    return math.cos(2 * math.pi * ((t % DAY) / 60 - 3.0 - shift) / 24)


def chronotype(age: int, traits) -> float:
    """Hours of delay of the biological clock: adolescents later, old people earlier."""
    base = 0.9 if 13 <= age <= 24 else -0.9 if age >= 65 else -0.6 if age < 13 else 0.0
    return base - 0.9 * (traits[1] - 0.5)


def quality(p, body, stress: float, bed_quality: float, insulation: float, noise: float, sensitive: bool) -> dict:
    """Multiplier of recovery speed, with each factor kept apart so it can be explained."""
    f = {"cama": bed_quality, "corpo": 0.72 + 0.56 * body[1]}
    if sensitive:
        f["ruido"] = 1 - p.noise_loss * body[0] * noise * (1 - insulation)
        f["estresse"] = 1 - p.stress_sleep_loss * stress * (0.4 + 0.6 * body[6])
    q = 1.0
    for x in f.values():
        q *= x
    f["total"] = max(0.25, q)
    return f


def wake_time(energy: float, tau: float, now: int, shift: float, age: int, longest: int = 13 * 60) -> int:
    """First ten-minute mark at which recovered energy crosses the circadian waking threshold."""
    ease = 3.0 if age >= 65 else -2.0 if age < 18 else 0.0
    t = 10
    while t < longest:
        e = 100 - (100 - energy) * math.exp(-t / tau)
        if e >= 88.0 + 6.0 * circadian(now + t, shift) - ease:
            return t
        t += 10
    return longest


def expected_gain(energy: float, tau: float, minutes: float) -> float:
    return (100 - energy) * (1 - math.exp(-minutes / tau))


def arousal_probability(p, body, noise: float, insulation: float) -> float:
    """Chance that one passing train wakes this person: cumulative probability of a small hazard."""
    exposure = noise * (1 - insulation) * (0.15 + 0.85 * body[0])
    return -math.expm1(-p.wake_by_noise * exposure)


__all__ = ["circadian", "chronotype", "quality", "wake_time", "expected_gain", "arousal_probability", "ENERGY"]
