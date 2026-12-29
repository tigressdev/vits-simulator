"""Weibull proportional-hazard clocks with covariates that change over time.

Vocabulary used across the project (never interchange these):

* intensity               h(t|x) = (k/L)(t/L)^(k-1) exp(b'x)        [events per hour]
* accumulated hazard      H = sum over covariate segments of its integral
* conditional probability P(event in next dt | none so far) = 1 - exp(-dH)
* cumulative probability  P(event since renewal) = 1 - exp(-H)
* desire intensity        psychological pressure; lives in psychology/, not here
* opportunity             whether the world allows the action; lives in behavior/
* execution               the action actually chosen; lives in behavior/

A clock fires when H reaches a unit-exponential threshold E drawn at renewal. When context
changes at time s, H is first accumulated up to s with the OLD multiplier and only then the
new one is adopted, and the firing time is solved again in closed form. The latest covariate
is therefore never applied retroactively and no result depends on a tick size.
"""
from __future__ import annotations

import math


def baseline_cumulative(age_h: float, k: float, scale_h: float) -> float:
    return (age_h / scale_h) ** k if age_h > 0 else 0.0


def intensity(age_h: float, k: float, scale_h: float, log_mult: float = 0.0) -> float:
    if age_h <= 0:
        return 0.0 if k > 1 else (math.exp(log_mult) / scale_h if k == 1 else math.inf)
    return k / scale_h * (age_h / scale_h) ** (k - 1) * math.exp(log_mult)


def segment(age_a: float, age_b: float, k: float, scale_h: float, log_mult: float) -> float:
    """Exact hazard accumulated between two ages under a constant multiplier."""
    return (baseline_cumulative(age_b, k, scale_h) - baseline_cumulative(age_a, k, scale_h)) * math.exp(log_mult)


def solve_age(age_a: float, remaining: float, k: float, scale_h: float, log_mult: float) -> float:
    """Age at which ``remaining`` hazard will have been accumulated, covariates frozen."""
    return scale_h * (baseline_cumulative(age_a, k, scale_h) + remaining * math.exp(-log_mult)) ** (1.0 / k)


class HazardClock:
    """One renewable impulse or failure process. Times are engine minutes; hazard uses hours."""

    __slots__ = ("k", "scale_h", "origin", "updated", "accumulated", "threshold", "log_mult", "paused_at")

    def __init__(self, k: float, scale_h: float, now: int, threshold: float, log_mult: float = 0.0):
        self.k, self.scale_h = k, scale_h
        self.origin = self.updated = now
        self.accumulated = 0.0
        self.threshold = threshold
        self.log_mult = log_mult
        self.paused_at: int | None = None

    def _age(self, t: float) -> float:
        return (t - self.origin) / 60.0

    def accumulate(self, now: int) -> None:
        if self.paused_at is None and now > self.updated:
            self.accumulated += segment(self._age(self.updated), self._age(now), self.k, self.scale_h, self.log_mult)
            self.updated = now

    def set_context(self, now: int, log_mult: float) -> bool:
        """Adopt a new covariate effect from ``now`` on. Returns True when it changed."""
        self.accumulate(now)
        if abs(log_mult - self.log_mult) < 1e-9:
            return False
        self.log_mult = log_mult
        return True

    def fires_at(self) -> int:
        """First whole minute at which the threshold is reached if context stays as it is."""
        remaining = self.threshold - self.accumulated
        if remaining <= 0:
            return self.updated
        age = solve_age(self._age(self.updated), remaining, self.k, self.scale_h, self.log_mult)
        return min(10 ** 9, math.ceil(self.origin + age * 60.0 - 1e-9))

    def ready(self, now: int) -> bool:
        self.accumulate(now)
        return self.accumulated >= self.threshold - 1e-9

    def renew(self, now: int, threshold: float) -> None:
        self.origin = self.updated = now
        self.accumulated = 0.0
        self.threshold = threshold

    def pause(self, now: int) -> None:
        """Freeze the process (used while the Lite mode runs). What was pending stays pending, under its old context."""
        if self.paused_at is None:
            self.paused_at = now

    def resume(self, now: int) -> None:
        if self.paused_at is not None:
            shift = now - self.paused_at
            self.origin += shift
            self.updated += shift
            self.paused_at = None

    def report(self, now: int, horizon_h: float = 24.0) -> dict:
        """The five quantities the laboratory shows side by side. Pure read: no mutation."""
        t = self.paused_at if self.paused_at is not None else now
        a = self._age(self.updated)
        b = max(a, self._age(t))
        total = self.accumulated + segment(a, b, self.k, self.scale_h, self.log_mult)
        ahead = segment(b, b + horizon_h, self.k, self.scale_h, self.log_mult)
        h = intensity(max(b, 1 / 60), self.k, self.scale_h, self.log_mult)
        return dict(age_h=round(b, 3), intensity_per_h=h, accumulated=total, threshold=self.threshold,
                    p_next=-math.expm1(-ahead), horizon_h=horizon_h, p_cumulative=-math.expm1(-total),
                    multiplier=math.exp(self.log_mult), paused=self.paused_at is not None,
                    fired=total >= self.threshold)

    def to_list(self) -> list:
        return [getattr(self, s) for s in self.__slots__]

    @classmethod
    def from_list(cls, data: list) -> "HazardClock":
        c = cls.__new__(cls)
        for s, v in zip(cls.__slots__, data):
            setattr(c, s, v)
        return c


def competing_risks(causes: list[tuple[float, float, float]], uniforms: tuple[float, float]) -> tuple[float, int]:
    """Exact draw for causes sharing one clock: (k, scale_h, log_mult) each.

    First the time, from the total accumulated hazard; then the cause, with probability
    proportional to each cause-specific intensity at that instant (Beyersmann et al., 2009).
    """
    target = -math.log1p(-uniforms[0])

    def total(age):
        return math.fsum(baseline_cumulative(age, k, s) * math.exp(m) for k, s, m in causes)

    lo, hi = 0.0, max(s for _, s, _ in causes)
    while total(hi) < target:
        lo, hi = hi, hi * 2
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if total(mid) < target:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-12 * max(1.0, hi):
            break
    age = 0.5 * (lo + hi)
    rates = [intensity(age, k, s, m) for k, s, m in causes]
    pick, acc = uniforms[1] * math.fsum(rates), 0.0
    for i, r in enumerate(rates):
        acc += r
        if pick < acc:
            return age, i
    return age, len(rates) - 1
