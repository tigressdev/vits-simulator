"""Stable traits, derived facets and the per-Vit cache of everything that depends on them.

Nine traits are stored. Candidates that overlap (curiosity, self-control, empathy, novelty
seeking, adaptability) are computed from them, so the same disposition is never counted
twice in a decision.
"""
from __future__ import annotations

from .. import vocab as V
from ..biology.body import rates
from ..biology.sleep import chronotype
from ..simulation.linalg import GaussianCopula

O, C, E, A, N, H, I, R, S = range(9)  # openness ... assertiveness, in vocab order (N = emotionality)


def facets(tr) -> dict[str, float]:
    return {
        "curiosity": 0.8 * tr[O] + 0.2 * (1 - tr[N]),
        "self_control": 0.55 * tr[C] + 0.45 * (1 - tr[I]),
        "empathy": 0.6 * tr[A] + 0.25 * tr[N] + 0.15 * tr[H],
        "novelty_seeking": 0.5 * tr[O] + 0.3 * tr[R] + 0.2 * tr[I],
        "adaptability": 0.45 * tr[O] + 0.35 * (1 - tr[N]) + 0.2 * tr[A],
    }


def emotion_baseline(tr) -> list[float]:
    """Resting level of each psychological state (order of vocab.EMOTIONS)."""
    n = tr[N]
    return [0.52 - 0.12 * (n - 0.5), 0.10 + 0.12 * n, 0.10 + 0.14 * tr[E], 0.12 + 0.26 * n,
            0.32 + 0.40 * tr[S], 0.02, 0.42 - 0.14 * (n - 0.5) + 0.16 * (tr[O] - 0.5),
            0.14 + 0.20 * tr[O], 0.04 + 0.12 * n, 0.70 - 0.18 * (n - 0.5)]


class Cache:
    """Pure function of saved state; never persisted."""
    __slots__ = ("rates", "affinity", "baseline", "temperature", "shift", "fear", "control", "recall", "wants", "top", "dread", "ref")


def refresh(w, v) -> None:
    """Rebuild the derived values after creation, loading or any change of trait or drive."""
    tr, body, p = v.traits, v.body, w.p
    c = Cache()
    c.rates = rates(p, tr, body, v.age)
    c.affinity = [p.personality_weight * (sum(x * (tr[i] - 0.5) for i, x in a.traits)
                                          + sum(x * (body[i] - 0.5) for i, x in a.body)) for a in w.content.action_list]
    c.baseline = emotion_baseline(tr)
    c.temperature = 0.6 + 0.8 * tr[I]
    c.shift = chronotype(v.age, tr)
    c.control = 0.55 * tr[C] + 0.45 * (1 - tr[I])
    c.fear = {}
    for f in v.fears:
        for tag in f["tags"]:
            c.fear[tag] = max(c.fear.get(tag, 0.0), f["weight"])
    calm = 1.0 - 0.45 * tr[R] - 0.15 * tr[S]  # courage does not erase a fear, it makes it cheaper
    c.dread = [max(((c.fear.get(t, 0.0) * calm, t) for t in a.fears), default=(0.0, ""), key=lambda z: z[0]) for a in w.content.action_list]
    c.recall = None
    c.wants = v.wants
    order = sorted(range(len(v.drives)), key=lambda i: (-v.drives[i], i))
    c.top = tuple(order[:3])
    c.ref = w.content.story.reference.get(v.id) if getattr(w.content, "story", None) is not None else None
    v._cache = c


def synthetic_traits(rng, content, vid: str, copula: GaussianCopula) -> list[float]:
    """Correlated latent normals mapped to the documented Beta marginal."""
    u = copula.uniforms([rng.uniform("traco", vid) for _ in V.TRAITS])
    marginal = content.registry["traco.latente"]
    return [marginal.ppf(u[t]) for t in V.TRAITS]


def synthetic_drives(rng, content, vid: str, traits: list[float], minor: bool) -> list[float]:
    marginal = content.registry["drive.peso"]
    out = []
    for d in V.DRIVES:
        shift = sum(x * (traits[V.TRAIT_IX[t]] - 0.5) for t, x in content.drive_shift[d].items())
        value = V.clamp(marginal.ppf(rng.uniform("drive", vid)) + shift, 0.02, 0.98)
        out.append(0.0 if minor and d == "romance" else value)
    return out


def make_copula(content) -> GaussianCopula:
    return GaussianCopula(list(V.TRAITS), content.trait_pairs)
