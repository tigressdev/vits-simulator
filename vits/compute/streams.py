"""The engine's random streams and quantile functions, for whole arrays at once.

Because the generator is counter based (simulation/rng.py), value ``n`` of day ``d`` of a stream
is a pure function of its key. The same function runs here on arrays, on the processor or on the
card, and returns the same 52 random bits as the reference. That removes the usual obstacle to
comparing backends: both sides read identical random numbers, so any difference is numerical.
"""
from __future__ import annotations

from ..simulation import distributions as D
from ..simulation.rng import DAY_GAMMA, GAMMA, MASK, derive_key


def keys(seeds, subsystem: str, entities):
    """Stream keys, shape (seeds, entities). Text hashing stays on the processor."""
    import numpy as np
    entities = list(entities)
    return np.fromiter((derive_key(s, subsystem, e) for s in seeds for e in entities), np.uint64, len(seeds) * len(entities)).reshape(len(seeds), len(entities))


def fixed_keys(seeds, *parts):
    """Keys of ``RngHub.fixed``: ``parts`` is a list of tuples, one per column."""
    import numpy as np
    return np.fromiter((derive_key(s, "fixed", *p) for s in seeds for p in parts), np.uint64, len(seeds) * len(parts)).reshape(len(seeds), len(parts))


def mix64(xp, z):
    u = xp.uint64
    z = (z ^ (z >> u(30))) * u(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> u(27))) * u(0x94D049BB133111EB)
    return z ^ (z >> u(31))


def to_unit(xp, z, dtype=None):
    """The open interval (0, 1). In single precision the top value is kept below one."""
    x = ((z >> xp.uint64(12)).astype(xp.float64) + 0.5) * 2.0 ** -52
    return x if dtype is None or dtype == xp.float64 else xp.clip(x.astype(dtype), 1e-7, 1 - 1e-7)


def fixed(xp, key):
    return to_unit(xp, mix64(xp, key))


def base(xp, key, day: int):
    """State of a stream at the start of a day (1, 2, ...)."""
    return mix64(xp, key ^ xp.uint64(day * DAY_GAMMA & MASK))


def nth(xp, start, n, dtype=None):
    """Value number ``n`` (1, 2, ...) after ``base``. ``n`` may be an integer or an array."""
    step = xp.uint64(n * GAMMA & MASK) if isinstance(n, int) else n.astype(xp.uint64) * xp.uint64(GAMMA)
    return to_unit(xp, mix64(xp, start + step), dtype)


def block(xp, key, day: int, count: int, dtype=None):
    """The first ``count`` values of a day, on a new last axis."""
    n = xp.arange(1, count + 1, dtype=xp.uint64) * xp.uint64(GAMMA)
    return to_unit(xp, mix64(xp, base(xp, key, day)[..., None] + n), dtype)


# -- quantiles ------------------------------------------------------------------------------------
def ppf(b, law, u):
    """Quantile of a registry distribution over an array, with the same truncation rule."""
    xp = b.xp
    if isinstance(law, D.Truncated):
        return xp.clip(ppf(b, law.base, law.f_lo + u * (law.f_hi - law.f_lo)), law.lo, law.hi)
    if isinstance(law, D.Uniform):
        return law.lo + (law.hi - law.lo) * u
    if isinstance(law, D.Beta):
        return b.special.betaincinv(law.a, law.b, u)
    if isinstance(law, D.Exponential):
        return -law.scale * xp.log1p(-xp.minimum(u, 1 - D._EPS))
    if isinstance(law, D.Weibull):
        return law.scale * (-xp.log1p(-xp.minimum(u, 1 - D._EPS))) ** (1 / law.k)
    z = b.special.ndtri(xp.clip(u, D._EPS, 1 - D._EPS))
    if isinstance(law, D.Normal):
        return law.mu + law.sigma * z
    if isinstance(law, D.Lognormal):
        return law.median * xp.exp(law.sigma * z)
    raise NotImplementedError(f"{type(law).__name__} has no array version")
