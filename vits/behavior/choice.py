"""Turning scores into one choice. Strategies are pure functions of scores and one uniform.

max      always the best option (useful as a benchmark: fully predictable)
softmax  P(i) proportional to exp(U_i / T): good options compete, bad ones almost never win
mista    softmax plus a small, bounded chance of trying something nearly as good

Exploration never reaches options far from the best, so chance cannot produce behaviour that
contradicts the person.
"""
from __future__ import annotations

import math

STRATEGIES = ("mista", "softmax", "max")


def probabilities(scores: list[float], strategy: str, temperature: float, eps: float, band: float) -> list[float]:
    best = max(scores)
    if strategy == "max":
        i = scores.index(best)
        return [1.0 if j == i else 0.0 for j in range(len(scores))]
    raw = [math.exp((s - best) / temperature) for s in scores]
    total = sum(raw)
    if strategy == "softmax" or eps <= 0:
        return [r / total for r in raw]
    near = [s >= best - band for s in scores]
    n = sum(near)
    return [(1 - eps) * r / total + (eps / n if ok else 0.0) for r, ok in zip(raw, near)]


def pick(probs: list[float], u: float) -> int:
    acc, last = 0.0, 0
    for i, q in enumerate(probs):
        if q > 0:
            acc += q
            last = i
            if u < acc:
                return i
    return last


def settings(w, v) -> tuple[str, float, float, float]:
    """Strategy and personal noise. Lite is calmer by design; exploration belongs to curious people."""
    p = w.p
    if not w.on["variability"]:
        return ("max" if w.strategy == "max" else "softmax"), p.temperature_lite, 0.0, p.explore_band
    return w.strategy, p.temperature_deep * v._cache.temperature, p.explore_rate * (0.4 + 1.2 * v.traits[0]), p.explore_band
