"""Three portraits of the same person that are allowed to disagree.

believed   what the Vit thinks of themself
behaviour  running average of what the Vit actually does
views      what each other person who watched has concluded

Contradiction is kept, not repaired: a proud idler may stay a proud idler for years. A large
gap between belief and conduct is mildly uncomfortable and pulls belief slowly, faster for
honest people.
"""
from __future__ import annotations

from ..vocab import IMAGE, clamp
from . import emotions

RATE = 0.07        # weight of one full action in the behaviour trace
VIEW_RATE = 0.16   # weight of one observation in someone else's opinion


def initial_behaviour(v) -> list[float]:
    """Starting conduct implied by traits (not by belief, so contradictions exist from day one)."""
    t = v.traits
    return [clamp(0.25 + 0.5 * t[3]), clamp(0.2 + 0.6 * t[1]), clamp(0.25 + 0.3 * t[7] + 0.2 * t[8]),
            clamp(0.2 + 0.6 * t[2]), clamp(0.2 + 0.6 * t[5]), clamp(0.2 + (0.5 * v.politics["engagement"] if v.politics else 0.1))]


def observe(w, v, loadings, witnesses, amount: float = 1.0) -> None:
    """Update conduct and the opinion of whoever was actually there."""
    if not loadings or not w.on["self_image"]:
        return
    for i, x in loadings:
        goal = clamp(0.5 + 0.5 * x)
        v.behaviour[i] += RATE * amount * abs(x) * (goal - v.behaviour[i])
    for other in witnesses:
        if other.id == v.id:
            continue
        view = other.views.get(v.id)
        if view is None:
            view = other.views[v.id] = [0.5] * len(IMAGE)
        for i, x in loadings:
            view[i] += VIEW_RATE * amount * abs(x) * (clamp(0.5 + 0.5 * x) - view[i])


def public(w, vid: str) -> tuple[list[float], int]:
    """Average opinion among people who have one, and how many they are."""
    seen = [w.vits[o].views[vid] for o in sorted(w.vits) if vid in w.vits[o].views]
    if not seen:
        return [0.5] * len(IMAGE), 0
    return [sum(s[i] for s in seen) / len(seen) for i in range(len(IMAGE))], len(seen)


def daily(w, v) -> None:
    """Dissonance: small discomfort now, slow revision of belief."""
    if not w.on["self_image"]:
        return
    gap = [b - s for b, s in zip(v.behaviour, v.self_image)]
    worst = max(gap, key=abs)
    if worst < -0.3:
        emotions.feel(w, v, {"stress": 0.05 * -worst, "confidence": -0.04 * -worst})
    pull = 0.01 + 0.03 * v.traits[5]
    v.self_image = [clamp(s + pull * g) for s, g in zip(v.self_image, gap)]
