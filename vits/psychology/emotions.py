"""Transient psychological states. They relax to a personal resting level in closed form.

These are gameplay states, never diagnoses, and no state is tied to ideology, faith, wealth
or law-breaking.

Satisfaction and hope are felt against expectation: an event moves them by how far it differs
from what usually happens to that person (after Rutledge et al., 2014). Adaptation is partial,
because lasting circumstances do leave a mark on well-being (Diener, Lucas & Scollon, 2006).
Without it everybody drifts to the same contentment, since pleasant moments outnumber bad ones.
"""
from __future__ import annotations

import math

from ..vocab import EMO_IX, EMOTIONS

# Hours to lose about 63% of a deviation from the resting level (design hypothesis).
TAU_H = (10.0, 9.0, 20.0, 18.0, 72.0, 48.0, 96.0, 6.0, 40.0, 72.0)
_RATE = tuple(1.0 / (h * 60.0) for h in TAU_H)
_ADAPTS = {EMO_IX["satisfaction"]: 0, EMO_IX["hope"]: 1}
USUAL = (0.05, 0.03)  # expectation of an ordinary event when the story opens
_NEGATIVE = frozenset(EMO_IX[k] for k in ("frustration", "loneliness", "stress", "jealousy", "rejection"))

# How a deviation from rest tilts each family of actions (utils before emotion_weight).
EFFECT = {
    "social": {"loneliness": 1.2, "rejection": -0.8, "stress": -0.2, "confidence": 0.3},
    "romance": {"confidence": 0.8, "rejection": -1.3, "hope": 0.5, "loneliness": 0.7, "stress": -0.4},
    "conflito": {"frustration": 1.4, "jealousy": 1.1, "stress": 0.4, "confidence": 0.4},
    "cuidado": {"satisfaction": 0.4, "stress": -0.2},
    "lazer": {"boredom": 1.1, "stress": 0.4, "frustration": 0.3},
    "descanso": {"stress": 0.8, "frustration": 0.2, "boredom": -0.5},
    "criação": {"hope": 0.6, "confidence": 0.5, "boredom": 0.5, "stress": -0.5},
    "espírito": {"stress": 0.7, "loneliness": 0.6, "hope": -0.3},
    "cívico": {"confidence": 0.6, "hope": 0.6, "stress": -0.5, "frustration": 0.3},
    "trabalho": {"stress": -0.4, "confidence": 0.2, "safety": -0.6},
    "compra": {"safety": 0.6, "stress": 0.1},
    "rotina": {},
    "história": {"confidence": 0.3, "stress": -0.2},
}
_EFFECT = {g: tuple((EMO_IX[k], x) for k, x in d.items()) for g, d in EFFECT.items()}


def at(v, t: int) -> list[float]:
    """State at time ``t``. Pure."""
    dt = t - v.emo_t
    if dt <= 0:
        return list(v.emotions)
    base = v._cache.baseline
    return [b + (e - b) * math.exp(-dt * r) for e, b, r in zip(v.emotions, base, _RATE)]


def feel(w, v, deltas, scale: float = 1.0) -> None:
    """Apply an emotional event. Stress-prone bodies feel negative events more strongly."""
    if not w.on["emotions"]:
        return
    now, expect = at(v, w.time), v.expect
    fragile = 0.7 + 0.6 * v.body[6]
    for k, x in (deltas.items() if isinstance(deltas, dict) else deltas):
        i = EMO_IX[k] if isinstance(k, str) else k
        x *= scale
        j = _ADAPTS.get(i)
        if j is not None:
            usual = expect[j]
            expect[j] += w.p.hedonic_rate * (x - usual)
            x -= w.p.hedonic_adaptation * usual
        d = max(-1.0, min(1.0, x * fragile if i in _NEGATIVE and x > 0 else x))
        now[i] += d * ((1.0 - now[i]) if d > 0 else now[i])
    v.emotions = now
    v.emo_t = w.time


def tilt(current: list[float], base: list[float], weight: float) -> dict[str, float]:
    """Contribution of the emotional state to every action family."""
    dev = [c - b for c, b in zip(current, base)]
    return {g: weight * sum(x * dev[i] for i, x in pairs) for g, pairs in _EFFECT.items()}


def why(current, base, weight: float, group: str) -> list[tuple[str, float]]:
    """The same number, split by state, for the explanation panel."""
    return [(EMOTIONS[i], weight * x * (current[i] - base[i])) for i, x in _EFFECT[group]]
