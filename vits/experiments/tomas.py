"""Tomás in numbers: how impulses come back, and what may follow when a woman does not answer.

A reduced model, not the engine. It isolates two questions that the full city answers with
too much noise and repeats each one thousands of times:

A  Recurrence. Intervals between impulses when the hazard falls, stays, rises or changes in steps,
   with the same average interval, with and without the quiet days after a good evening.
B  No answer. From the first refusal of Olga, seven things may happen first. They are competing
   risks: each has its own Weibull hazard with proportional covariates that move with what happens.
   He may only try again when the pause imposed by the last refusal is over, and she never owes him
   anything. No outcome is a reward, and none of them turns him into a faithful partner.

    h_j(t | x) = (k_j / L_j) (t / L_j)^(k_j - 1) exp(b_j' x(t))

Every coefficient of part B is an authorial assumption. The output says how much each one matters.
Needs NumPy. Run with ``python -m vits.experiments.tomas``.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DAYS = 180
MEAN_H = 134.0          # average interval of the engine clock: 150 h x gamma(1 + 1/1.7)
SHAPES = {"caindo (k = 0,7)": 0.7, "constante (k = 1)": 1.0, "subindo (k = 1,7, a do motor)": 1.7, "subindo muito (k = 2,6)": 2.6}
STEPS = ((0.0, 0.2), (48.0, 1.0), (168.0, 1.8))      # hours since the last impulse -> relative hazard

# outcome: shape, scale in days, covariates. x: refusals (0..1), pride, novelty (0..1), respect, warmth from elsewhere, honesty, contact (0..1)
X = ("recusas", "orgulho", "novidade", "respeito", "outra_pessoa", "honestidade", "convivência")
CAUSES = {
    "perda de interesse": (1.3, 75.0, (0.9, -0.2, -1.6, -0.3, 0.5, 0.0, -0.6)),
    "frustração": (0.9, 95.0, (1.6, 1.4, 0.4, -1.2, -0.5, -0.4, 0.2)),
    "admiração": (1.4, 110.0, (0.7, 0.6, 0.3, 1.8, -0.2, 0.5, 0.9)),
    "apego": (1.8, 170.0, (-0.6, 0.0, 0.2, 0.8, -1.0, 0.2, 1.6)),
    "afastamento": (1.0, 100.0, (1.2, -0.3, -0.5, 0.7, 0.0, 0.5, -0.4)),
    "reflexão sobre si": (2.0, 190.0, (1.5, -0.9, -0.3, 0.9, -0.4, 1.4, 0.3)),
    "deslocamento para outra": (1.1, 70.0, (0.7, 0.7, 0.8, -0.6, 1.5, -0.7, -0.3)),
}


def np():
    import numpy
    return numpy


def tomas() -> dict:
    """What the reduced model takes from the character of the engine."""
    from ..psychology.traits import facets
    from ..simulation.scenario import build
    w = build(0, "deep", "v03")
    v = w.vits["vit.tomas"]
    return {"recognition": v.drives[2], "romance": v.drives[7], "honesty": v.traits[5], "agreeableness": v.traits[3], "assertiveness": v.traits[8], "novelty_seeking": facets(v.traits)["novelty_seeking"]}


# -- A ----------------------------------------------------------------------------------------------------------------
def intervals(rng, law, n: int, m: int):
    """n lives x m intervals, in hours, by inversion of the integrated hazard."""
    N = np()
    e = rng.exponential(size=(n, m))
    if isinstance(law, float):
        return MEAN_H / math.gamma(1 + 1 / law) * e ** (1 / law)
    def of(scale):
        t, left, done = N.zeros_like(e), e.copy(), N.zeros(e.shape, bool)
        for i, (start, rate) in enumerate(STEPS):
            end = STEPS[i + 1][0] if i + 1 < len(STEPS) else math.inf
            room = (end - start) * rate / scale
            here = ~done & (left <= room)
            t[here] = start + left[here] * scale / rate
            done |= here
            left = N.where(done, left, left - room)
        return t
    low, high = 1.0, 2000.0
    for _ in range(40):  # the scale that gives the common average
        mid = 0.5 * (low + high)
        low, high = (mid, high) if of(mid).mean() < MEAN_H else (low, mid)
    return of(0.5 * (low + high))


def recurrence(n: int = 4000, seed: int = 12) -> dict:
    N, out = np(), {}
    horizon, grid, width = DAYS * 24.0, np().arange(0, 24 * 21 + 1, 12.0), 24.0
    for name, law in {**SHAPES, "em degraus": STEPS}.items():
        for rest in (0.0, 72.0):
            rng = N.random.Generator(N.random.Philox(seed))
            gaps = intervals(rng, law, n, 400)
            quiet = rest * (rng.random(gaps.shape) < 0.35)      # a third of the impulses ends in an evening that satisfies
            at = N.cumsum(gaps + quiet, axis=1)
            assert at[:, -1].min() > horizon
            inside = at <= horizon
            count = inside.sum(axis=1)
            first = (gaps + quiet)[:, :10].ravel()      # the first ten intervals of each life: nearly free of length bias
            risk = N.array([(first > a).sum() for a in N.arange(0, 24 * 15, width)])
            died = N.array([((first > a) & (first <= a + width)).sum() for a in N.arange(0, 24 * 15, width)])
            row = {"survival": [round(float((first > g).mean()), 4) for g in grid], "hazard_per_day": [round(float(d / r), 4) if r > 200 else None for d, r in zip(died, risk)],
                   "events": {"mean": round(float(count.mean()), 2), "sd": round(float(count.std(ddof=1)), 2), "p5": int(N.percentile(count, 5)), "p95": int(N.percentile(count, 95)),
                              "dispersion": round(float(count.var(ddof=1) / count.mean()), 3)},
                   "interval_h": {"mean": round(float(first.mean()), 1), "median": round(float(N.median(first)), 1), "cv": round(float(first.std() / first.mean()), 3)},
                   "histogram": N.bincount(count, minlength=60)[:60].tolist(), "two_in_two_days": round(float((first <= 48).mean()), 3)}
            if isinstance(law, float) and not rest:
                lam = MEAN_H / math.gamma(1 + 1 / law)
                row["error_vs_formula"] = round(max(abs(float((first > g).mean()) - math.exp(-(g / lam) ** law)) for g in grid), 4)
            out[f"{name}{', com sossego' if rest else ''}"] = row
    return {"n": n, "days": DAYS, "grid_h": grid.tolist(), "laws": out}


# -- B ----------------------------------------------------------------------------------------------------------------
def silence(n: int, him: dict, seed: int = 7, beta=None, scale=None, shape=None, keep: bool = False, **change) -> dict:
    """n lives from the first refusal on, in six-hour steps with piecewise constant covariates."""
    N = np()
    rng = N.random.Generator(N.random.Philox(seed))
    names = list(CAUSES)
    k = N.array([CAUSES[c][0] for c in names]) if shape is None else shape
    lam = N.array([CAUSES[c][1] for c in names]) * (1.0 if scale is None else scale)
    B = N.array([CAUSES[c][2] for c in names]) if beta is None else beta
    spread = rng.normal(size=(n, 5))
    pride = N.clip(0.55 * him["recognition"] + 0.35 * him["assertiveness"] + 0.10 * spread[:, 0] + change.get("orgulho", 0.0), 0, 1)
    honest = N.clip(him["honesty"] + 0.08 * spread[:, 1] + change.get("honestidade", 0.0), 0, 1)
    respect = N.clip(0.45 + 0.12 * spread[:, 2] + change.get("respeito", 0.0), 0, 1)
    other = N.clip(0.45 + 0.20 * spread[:, 3] + change.get("outra_pessoa", 0.0), 0, 1)
    touch = N.clip(0.40 + 0.15 * spread[:, 4] + change.get("convivência", 0.0), 0, 1)
    seek = min(1.0, max(0.0, him["novelty_seeking"] + change.get("busca", 0.0)))
    refusals, novelty = N.ones(n), N.full(n, 0.95)
    wait = 24 * 0.8 * (0.6 + 2.2 * 0.95) * N.ones(n)
    urge = rng.exponential(size=n)      # the clock of the urge: k = 1.7, scale 150 h, restarted at every refusal
    born = N.zeros(n)
    log_urge = 1.9 * (seek - 0.5) + 1.0 * (him["recognition"] - 0.45) + 0.8 * (him["romance"] - 0.4)
    drawn, spent = rng.exponential(size=(n, len(names))), N.zeros((n, len(names)))
    cause, when = N.full(n, -1), N.full(n, DAYS * 1.0)
    step, asked = 6.0, N.ones(n)
    for s in range(int(DAYS * 24 / step)):
        a, b = s * step, (s + 1) * step
        live = cause < 0
        if not live.any():
            break
        x = N.stack([1 - N.exp(-0.45 * refusals), pride, novelty, respect, other, honest, touch], axis=1)
        eta = N.clip((x - 0.5) @ B.T, -3.5, 3.5)
        add = ((b / 24 / lam) ** k - (a / 24 / lam) ** k) * N.exp(eta)
        after = spent + add
        with N.errstate(divide="ignore", invalid="ignore"):
            frac = N.where(after >= drawn, (drawn - spent) / add, N.inf)
        first = frac.argmin(axis=1)
        hit = live & N.isfinite(frac.min(axis=1))
        cause[hit], when[hit] = first[hit], (a + step * frac.min(axis=1)[hit]) / 24
        spent = after
        # he may look for her again: only after the pause, only when the urge comes, and she says no
        free = (cause < 0) & (b > wait)
        age_a, age_b = N.maximum(0, a - born), N.maximum(0, b - born)
        urge = N.where(free, urge - ((age_b / 150) ** 1.7 - (age_a / 150) ** 1.7) * math.exp(log_urge), urge)
        go = free & (urge <= 0) & (novelty > 0.25)
        fresh = rng.exponential(size=n)
        refusals = refusals + go
        asked = asked + go
        clear = 0.95
        wait = N.where(go, b + 24 * N.minimum(45, (0.8 + 1.1 * (refusals - 1)) * (0.6 + 2.2 * clear)), wait)
        born, urge = N.where(go, b, born), N.where(go, fresh, urge)
        novelty = N.where(go, novelty * 0.93, novelty) * math.exp(-step / 24 / 160)
    share = {c: round(float((cause == i).mean()), 4) for i, c in enumerate(names)}
    share["nada mudou em 180 dias"] = round(float((cause < 0).mean()), 4)
    out = {"n": n, "share": share, "attempts": {"mean": round(float(asked.mean()), 2), "p95": int(N.percentile(asked, 95)), "one": round(float((asked == 1).mean()), 3)},
           "median_day": round(float(N.median(when[cause >= 0])), 1) if (cause >= 0).any() else None}
    if keep:
        days = list(range(0, DAYS + 1, 6))
        out["days"] = days
        out["incidence"] = {c: [round(float(((cause == i) & (when <= d)).mean()), 4) for d in days] for i, c in enumerate(names)}
        out["survival"] = [round(float(1 - ((cause >= 0) & (when <= d)).mean()), 4) for d in days]
        out["order"] = [[int(c), round(float(t), 2)] for c, t in zip(cause[:12], when[:12])]
    return out


VARIANTS = {
    "Tomás como está escrito": {},
    "menos fome de novidade": {"busca": -0.35},
    "mais respeito por ela desde o começo": {"respeito": 0.25},
    "mais orgulho": {"orgulho": 0.2},
    "mais honesto": {"honestidade": 0.3},
    "ninguém mais por perto": {"outra_pessoa": -0.4},
    "outra pessoa por perto": {"outra_pessoa": 0.4},
    "convivem todos os dias": {"convivência": 0.35},
}


def sensitivity(n: int, him: dict, seed: int = 7) -> list[dict]:
    """One assumption at a time, same random numbers: how far the shares move, in points."""
    N, rows = np(), []
    base, names = silence(n, him, seed)["share"], list(CAUSES)
    def move(label, **kw):
        got = silence(n, him, seed, **kw)["share"]
        far = {c: round(100 * (got[c] - base[c]), 1) for c in base}
        top = max(far, key=lambda c: abs(far[c]))
        rows.append({"assumption": label, "largest": top, "points": far[top], "total_points": round(sum(abs(x) for x in far.values()) / 2, 1)})
    B0 = N.array([CAUSES[c][2] for c in names])
    for j, x in enumerate(X):
        for f in (0.0, 1.5):
            B = B0.copy()
            B[:, j] *= f
            move(f"peso de “{x}” {'zerado' if f == 0 else '50% maior'}", beta=B)
    for i, c in enumerate(names):
        for f in (0.7, 1.4):
            L = N.ones(len(names))
            L[i] = f
            move(f"tempo típico de “{c}” x {str(f).replace('.', ',')}", scale=L)
    move("todos os riscos constantes no tempo (k = 1)", shape=N.ones(len(names)))
    return sorted(rows, key=lambda r: -r["total_points"])


def interval(p: float, n: int) -> list[float]:
    """Wilson 95%."""
    z = 1.96
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z / (1 + z * z / n) * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)
    return [round(mid - half, 4), round(mid + half, 4)]


def study(n: int = 4000) -> dict:
    t0, him = time.perf_counter(), tomas()
    out = {"character": {k: round(v, 3) for k, v in him.items()}, "recurrence": recurrence(n), "causes": {c: {"shape": k, "scale_days": s, "weights": dict(zip(X, b))} for c, (k, s, b) in CAUSES.items()},
           "variants": {name: silence(n, him, keep=True, **ch) for name, ch in VARIANTS.items()}}
    for v in out["variants"].values():
        v["interval"] = {c: interval(p, n) for c, p in v["share"].items()}
    out["seeds_agree"] = [silence(n, him, seed)["share"] for seed in (8, 9)]
    out["sensitivity"] = sensitivity(n, him)
    out["seconds"] = round(time.perf_counter() - t0, 1)
    return out


if __name__ == "__main__":
    got = study()
    path = ROOT / "reports" / "v03" / "tomas_math.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(got, ensure_ascii=False, indent=1), encoding="utf8", newline="\n")
    for name, r in got["recurrence"]["laws"].items():
        print(name, r["events"], r["interval_h"], r["two_in_two_days"], r.get("error_vs_formula", ""))
    for name, r in got["variants"].items():
        print(name, r["share"], r["attempts"], r["median_day"])
    print(got["seeds_agree"])
    for r in got["sensitivity"][:10]:
        print(r)
    print(got["character"], got["seconds"], "s")
