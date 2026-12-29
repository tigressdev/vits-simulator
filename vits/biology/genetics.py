"""Inheritance of predispositions (fictional, uncalibrated).

Infinitesimal model on a latent normal scale (Barton, Etheridge & Veber, 2017):

    child = midparent + segregation,   Var(segregation) = V/2 for unrelated parents

which keeps the population variance stable across generations. Version 0.1 added uniform
noise to a midparent average, so variance grew with one parent and shrank with two; the
audit measures it. The observable predisposition is a marginal of the latent value, and four
other sources are kept apart: household environment, individual variation, learning and the
momentary physiological state.
"""
from __future__ import annotations

import math
from statistics import NormalDist

from ..vocab import BODY, clamp

_N = NormalDist()
HERITABLE = 0.6      # share of latent variance transmitted in this fiction; not a heritability estimate
HOUSEHOLD = 0.15     # share explained by growing up in the same house


def founder_latent(u: float) -> float:
    """Transmissible latent component of someone without known parents, N(0, HERITABLE)."""
    return math.sqrt(HERITABLE) * _N.inv_cdf(u)


def child_latent(parents: list[float], u_segregation: float, u_missing: float) -> float:
    """Latent component of a child. A missing parent is drawn from the population, never copied."""
    known = list(parents[:2])
    if len(known) < 2:
        known.append(founder_latent(u_missing))
    return sum(known) / 2 + math.sqrt(HERITABLE / 2) * _N.inv_cdf(u_segregation)


def express(latent: float, u_house: float, u_own: float, marginal) -> float:
    """Observable predisposition: transmitted part + shared home + individual part, then the marginal."""
    own = math.sqrt(1 - HERITABLE - HOUSEHOLD)
    z = latent + math.sqrt(HOUSEHOLD) * _N.inv_cdf(u_house) + own * _N.inv_cdf(u_own)
    return marginal.ppf(clamp(_N.cdf(z), 1e-12, 1 - 1e-12))


def make_body(rng, registry, vid: str, house: str, parent_latents: list[list[float]]) -> tuple[list[float], list[float]]:
    """Body predispositions and transmissible latents for one synthetic Vit."""
    latents, body = [], []
    marginal = registry["corpo.predisposicao"]
    for i, dim in enumerate(BODY):
        given = [pl[i] for pl in parent_latents]
        if given:
            z = child_latent(given, rng.uniform("heranca", vid), rng.uniform("heranca.ausente", vid))
        else:
            z = founder_latent(rng.uniform("heranca", vid))
        latents.append(z)
        body.append(express(z, rng.fixed("lar", house, dim), rng.uniform("corpo", vid), marginal))
    return body, latents
