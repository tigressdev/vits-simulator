"""Slow change through significant experience.

Adults move little, adolescents and children more (direction consistent with Roberts, Walton &
Viechtbauer, 2006; magnitudes are design choices). There is a cap on the total distance from
the original temperament, so nobody becomes someone else.

The same crisis teaches different lessons: a child reads it through temperament and through
the adult they trust most, and may come out valuing security, independence or cooperation.
"""
from __future__ import annotations

from ..vocab import DRIVE_IX, TRAIT_IX, clamp
from . import traits as T
from .memory import remember

LESSONS = {
    "security": ({"security": 1.0, "wealth": 0.4}, {"emotionality": 0.9, "conscientiousness": 0.6, "risk_tolerance": -0.7},
                 "Decidi que nunca vou deixar faltar."),
    "autonomy": ({"autonomy": 1.0, "competence": 0.4}, {"assertiveness": 0.9, "openness": 0.4, "agreeableness": -0.6},
                 "Decidi que vou depender só de mim."),
    "cooperation": ({"belonging": 1.0, "justice": 0.5}, {"agreeableness": 0.9, "extraversion": 0.5, "honesty": 0.3},
                    "Entendi que ninguém sai de um aperto sem companhia."),
}


def plasticity(age: int) -> float:
    return 2.6 if age < 13 else 1.9 if age < 18 else 1.3 if age < 26 else 1.0 if age < 60 else 0.6


def shift_traits(w, v, deltas: dict[str, float], importance: float) -> None:
    """One meaningful event nudges temperament, never past the lifetime cap."""
    if not w.on["development"] or importance < 0.5:
        return
    step = w.p.trait_plasticity * importance * plasticity(v.age)
    cap = w.p.trait_drift_cap
    changed = False
    for name, direction in deltas.items():
        i = TRAIT_IX[name]
        new = clamp(v.traits[i] + step * direction, max(0.0, v.traits0[i] - cap), min(1.0, v.traits0[i] + cap))
        changed |= new != v.traits[i]
        v.traits[i] = new
    if changed:
        T.refresh(w, v)


def shift_drives(w, v, deltas: dict[str, float], amount: float) -> None:
    for name, x in deltas.items():
        i = DRIVE_IX[name]
        v.drives[i] = clamp(v.drives[i] + amount * x * (1 - v.drives[i]), 0.0, 1.0)
    T.refresh(w, v)


def interpret_crisis(w, child, cause: str) -> str:
    """A minor draws a lesson from the household's money trouble. Returns the lesson chosen."""
    registry, best, top = w.content.registry, "", -9.0
    adults = [o for o in w.houses[child.house].residents if w.vits[o].adult and o in child.rel]
    model = max(adults, key=lambda o: (child.rel[o][0] + child.rel[o][3], o), default=None)
    for name, (drives, by_trait, _) in LESSONS.items():
        score = sum(x * (child.traits[TRAIT_IX[k]] - 0.5) * 2 for k, x in by_trait.items())
        if model:  # environment: the example of the adult the child looks up to
            score += 0.8 * sum(x * (w.vits[model].drives[DRIVE_IX[k]] - 0.4) for k, x in drives.items())
        score += registry.draw("crianca.interpretacao", w.rng, child.id)
        if score > top:
            best, top = name, score
    drives, _, words = LESSONS[best]
    if w.on["development"]:
        shift_drives(w, child, drives, w.p.drive_plasticity)
    remember(w, child, f"{cause} {words}", -0.4, 0.78, about=[model] if model else [], tags=["dinheiro", "familia", "aprendizado"], act="crise")
    return best
