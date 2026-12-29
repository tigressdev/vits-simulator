"""Distribution registry with inverse-CDF sampling.

Every family is sampled through its quantile function: one uniform number gives one value.
This keeps streams short, makes paired seeds comparable and lets a Gaussian copula impose
correlations on any marginal. Bounds are applied by proper truncation (re-mapping the
uniform into [F(lo), F(hi)]), never by clipping, so no probability mass piles up at the edges.

Pure standard library on purpose (portable runtime). tests/test_distributions.py checks
every family against SciPy.
"""
from __future__ import annotations

import math
from statistics import NormalDist

_N = NormalDist()
_EPS = 1e-15


# -- special functions ---------------------------------------------------------------------
def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta function (modified Lentz)."""
    tiny = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        for num in (m * (b - m) * x / ((a + m2 - 1) * (a + m2)),
                    -(a + m) * (a + b + m) * x / ((a + m2) * (a + m2 + 1))):
            d = 1.0 + num * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + num / c
            c = c if abs(c) > tiny else tiny
            h *= c * d
        if abs(c * d - 1.0) < 1e-15:
            break
    return h


def beta_cdf(x: float, a: float, b: float) -> float:
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1 - x) / b


def gamma_cdf(x: float, k: float) -> float:
    """Regularised lower incomplete gamma P(k, x)."""
    if x <= 0:
        return 0.0
    front = math.exp(-x + k * math.log(x) - math.lgamma(k))
    if x < k + 1:
        term = total = 1.0 / k
        n = k
        while abs(term) > abs(total) * 1e-16:
            n += 1
            term *= x / n
            total += term
        return total * front
    b = x + 1 - k
    c, d = 1e300, 1.0 / b
    h = d
    for i in range(1, 400):
        an = -i * (i - k)
        b += 2
        d = an * d + b
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = b + an / c
        c = c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return 1.0 - front * h


def _invert(cdf, pdf, u: float, lo: float, hi: float) -> float:
    """Newton steps kept inside a shrinking bracket; falls back to bisection when they escape."""
    x = 0.5 * (lo + hi)
    for _ in range(200):
        f = cdf(x) - u
        if f < 0:
            lo = x
        else:
            hi = x
        slope = pdf(x)
        nxt = x - f / slope if slope > 0 else lo
        if not lo < nxt < hi:
            nxt = 0.5 * (lo + hi)
        if abs(nxt - x) <= 1e-13 * max(abs(nxt), 1e-6) or hi - lo <= 1e-15 * max(1.0, hi):
            return nxt
        x = nxt
    return x


# -- families --------------------------------------------------------------------------------
class Family:
    """Quantile and CDF of a parametric family. ``discrete`` families return integers."""
    discrete = False
    params: tuple[str, ...] = ()

    def __init__(self, **p):
        missing = [k for k in self.params if k not in p]
        extra = [k for k in p if k not in self.params]
        if missing or extra:
            raise ValueError(f"{type(self).__name__}: missing {missing}, unexpected {extra}")
        self.__dict__.update({k: float(v) for k, v in p.items()})
        self.check()

    def check(self):
        pass

    def _positive(self, *names):
        for n in names:
            if not getattr(self, n) > 0:
                raise ValueError(f"{type(self).__name__}.{n} must be > 0")


class Uniform(Family):
    params = ("lo", "hi")

    def check(self):
        if not self.lo < self.hi:
            raise ValueError("Uniform needs lo < hi")

    def ppf(self, u): return self.lo + (self.hi - self.lo) * u
    def cdf(self, x): return min(1.0, max(0.0, (x - self.lo) / (self.hi - self.lo)))
    def mean(self): return (self.lo + self.hi) / 2


class Normal(Family):
    params = ("mu", "sigma")

    def check(self): self._positive("sigma")
    def ppf(self, u): return self.mu + self.sigma * _N.inv_cdf(min(1 - _EPS, max(_EPS, u)))
    def cdf(self, x): return _N.cdf((x - self.mu) / self.sigma)
    def mean(self): return self.mu


class Lognormal(Family):
    """Parameterised by median and log-scale sigma: both readable by a designer."""
    params = ("median", "sigma")

    def check(self): self._positive("median", "sigma")
    def ppf(self, u): return self.median * math.exp(self.sigma * _N.inv_cdf(min(1 - _EPS, max(_EPS, u))))
    def cdf(self, x): return 0.0 if x <= 0 else _N.cdf(math.log(x / self.median) / self.sigma)
    def mean(self): return self.median * math.exp(self.sigma ** 2 / 2)


class Beta(Family):
    params = ("a", "b")

    def check(self):
        self._positive("a", "b")
        self._log_norm = math.lgamma(self.a + self.b) - math.lgamma(self.a) - math.lgamma(self.b)

    def pdf(self, x):
        return math.exp(self._log_norm + (self.a - 1) * math.log(x) + (self.b - 1) * math.log1p(-x))

    def ppf(self, u): return _invert(lambda x: beta_cdf(x, self.a, self.b), self.pdf, u, 0.0, 1.0)
    def cdf(self, x): return beta_cdf(x, self.a, self.b)
    def mean(self): return self.a / (self.a + self.b)


class Weibull(Family):
    params = ("k", "scale")

    def check(self): self._positive("k", "scale")
    def ppf(self, u): return self.scale * (-math.log1p(-min(u, 1 - _EPS))) ** (1 / self.k)
    def cdf(self, x): return 0.0 if x <= 0 else -math.expm1(-(x / self.scale) ** self.k)
    def mean(self): return self.scale * math.gamma(1 + 1 / self.k)


class Exponential(Family):
    params = ("scale",)

    def check(self): self._positive("scale")
    def ppf(self, u): return -self.scale * math.log1p(-min(u, 1 - _EPS))
    def cdf(self, x): return 0.0 if x <= 0 else -math.expm1(-x / self.scale)
    def mean(self): return self.scale


class Gamma(Family):
    params = ("k", "scale")

    def check(self): self._positive("k", "scale")

    def ppf(self, u):
        k, norm = self.k, math.lgamma(self.k)
        hi = k + 10 * math.sqrt(k) + 10
        while gamma_cdf(hi, k) < u:
            hi *= 2
        return self.scale * _invert(lambda x: gamma_cdf(x, k),
                                    lambda x: math.exp((k - 1) * math.log(x) - x - norm), u, 0.0, hi)

    def cdf(self, x): return gamma_cdf(x / self.scale, self.k)
    def mean(self): return self.k * self.scale


class Bernoulli(Family):
    params, discrete = ("p",), True

    def check(self):
        if not 0 <= self.p <= 1:
            raise ValueError("Bernoulli needs 0 <= p <= 1")

    def ppf(self, u): return int(u > 1 - self.p)
    def cdf(self, x): return 0.0 if x < 0 else (1 - self.p if x < 1 else 1.0)
    def mean(self): return self.p


class _Counting(Family):
    discrete = True

    def ppf(self, u):
        n, pmf = 0, self._first()
        total = pmf
        while total < u and n < 100_000:
            pmf *= self._ratio(n)
            n += 1
            total += pmf
            if pmf < 1e-18 and n > self.mean():
                break
        return n

    def cdf(self, x):
        if x < 0:
            return 0.0
        pmf = total = self._first()
        for n in range(int(x)):
            pmf *= self._ratio(n)
            total += pmf
        return min(1.0, total)


class Poisson(_Counting):
    params = ("rate",)

    def check(self): self._positive("rate")
    def _first(self): return math.exp(-self.rate)
    def _ratio(self, n): return self.rate / (n + 1)
    def mean(self): return self.rate


class NegativeBinomial(_Counting):
    """Mean ``mu`` and dispersion ``r``: variance = mu + mu^2 / r (over-dispersed counts)."""
    params = ("mu", "r")

    def check(self): self._positive("mu", "r")
    def _first(self): return (self.r / (self.r + self.mu)) ** self.r
    def _ratio(self, n): return (n + self.r) / (n + 1) * self.mu / (self.r + self.mu)
    def mean(self): return self.mu


FAMILIES = {c.__name__.lower(): c for c in (Uniform, Normal, Lognormal, Beta, Weibull, Exponential, Gamma,
                                            Bernoulli, Poisson, NegativeBinomial)}


class Truncated:
    """Conditional distribution on [lo, hi]; keeps the shape instead of piling mass on edges."""

    def __init__(self, base: Family, lo: float, hi: float):
        if not lo < hi:
            raise ValueError("Truncated needs lo < hi")
        self.base, self.lo, self.hi = base, lo, hi
        self.discrete = base.discrete
        self.f_lo = base.cdf(lo - 1) if base.discrete else base.cdf(lo)
        self.f_hi = base.cdf(hi)
        if self.f_hi - self.f_lo < 1e-9:
            raise ValueError("bounds leave no probability mass")

    def ppf(self, u): return min(self.hi, max(self.lo, self.base.ppf(self.f_lo + u * (self.f_hi - self.f_lo))))

    def cdf(self, x):
        return min(1.0, max(0.0, (self.base.cdf(min(x, self.hi)) - self.f_lo) / (self.f_hi - self.f_lo)))


def build(family: str, params: dict, bounds=None):
    dist = FAMILIES[family](**params)
    if bounds and family not in ("uniform", "bernoulli"):
        lo, hi = float(bounds[0]), float(bounds[1])
        if lo > -1e12 or hi < 1e12:
            return Truncated(dist, lo, hi)
    return dist


def categorical(u: float, weights) -> int:
    """Index drawn proportionally to non-negative weights."""
    total = math.fsum(weights)
    if not total > 0:
        raise ValueError("categorical needs a positive total weight")
    target, acc, last = u * total, 0.0, 0
    for i, w in enumerate(weights):
        if w < 0:
            raise ValueError("negative weight")
        if w > 0:
            last = i
        acc += w
        if target < acc:
            return i
    return last


class Registry:
    """Named, documented parameters loaded from data/parameters/distributions.toml."""
    REQUIRED = ("id", "meaning", "family", "params", "units", "bounds", "update", "evidence", "effect")
    EVIDENCE = ("hipotético", "direção empírica", "forma empírica", "ordem de grandeza empírica")

    def __init__(self, entries: list[dict]):
        self.entries: dict[str, dict] = {}
        self.dists = {}
        for e in entries:
            missing = [k for k in self.REQUIRED if k not in e]
            if missing:
                raise ValueError(f"distribution {e.get('id')}: missing {missing}")
            if e["evidence"] not in self.EVIDENCE:
                raise ValueError(f"distribution {e['id']}: unknown evidence label {e['evidence']!r}")
            if e["id"] in self.entries:
                raise ValueError(f"duplicate distribution {e['id']}")
            self.entries[e["id"]] = e
            self.dists[e["id"]] = build(e["family"], e["params"], e["bounds"])

    def __getitem__(self, name: str):
        return self.dists[name]

    def draw(self, name: str, rng, entity: str = "", stream: str | None = None) -> float:
        return self.dists[name].ppf(rng.uniform(stream or name, entity))
