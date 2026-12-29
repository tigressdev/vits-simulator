"""Small statistical toolbox without dependencies. Checked against SciPy and NumPy in the tests.

Intervals describe uncertainty of the *simulation average* over seeds. They say nothing about
real people: every run comes from the same hypothetical model.
"""
from __future__ import annotations

import math
import random


def mean(xs) -> float:
    xs = list(xs)
    return math.fsum(xs) / len(xs) if xs else 0.0


def sd(xs) -> float:
    xs = list(xs)
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(math.fsum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def quantile(xs, q: float) -> float:
    """Linear interpolation between order statistics (same definition as NumPy's default)."""
    s = sorted(xs)
    if not s:
        return 0.0
    k = q * (len(s) - 1)
    i = int(k)
    return s[i] + (k - i) * (s[min(i + 1, len(s) - 1)] - s[i])


def interval(xs, level: float = 0.95, draws: int = 2000, seed: int = 0, of=mean) -> tuple[float, float]:
    """Percentile bootstrap. Resamples whole runs, which are the independent units."""
    xs = list(xs)
    if len(xs) < 2:
        return (xs[0], xs[0]) if xs else (0.0, 0.0)
    rnd = random.Random(seed)
    n = len(xs)
    stats = sorted(of([xs[int(rnd.random() * n)] for _ in range(n)]) for _ in range(draws))
    a = (1 - level) / 2
    return quantile(stats, a), quantile(stats, 1 - a)


def estimate(xs, **kw) -> dict:
    lo, hi = interval(xs, **kw)
    return {"value": mean(xs), "lo": lo, "hi": hi, "sd": sd(xs), "n": len(list(xs))}


def paired(a, b, **kw) -> dict:
    """Difference b - a within pairs (same seed). ``dz``: mean difference in standard deviations of the differences."""
    diff = [y - x for x, y in zip(a, b, strict=True)]
    out = estimate(diff, **kw)
    out["dz"] = out["value"] / out["sd"] if out["sd"] else 0.0
    out["up"] = sum(d > 0 for d in diff) / len(diff)
    return out


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Interval for a proportion; behaves at 0 and 1, unlike the textbook formula."""
    if n == 0:
        return 0.0, 1.0
    p, den = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / den, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def ranks(xs) -> list[float]:
    order = sorted(range(len(xs)), key=xs.__getitem__)
    out, i = [0.0] * len(xs), 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def pearson(a, b) -> float:
    ma, mb = mean(a), mean(b)
    sab = math.fsum((x - ma) * (y - mb) for x, y in zip(a, b))
    saa, sbb = math.fsum((x - ma) ** 2 for x in a), math.fsum((y - mb) ** 2 for y in b)
    return sab / math.sqrt(saa * sbb) if saa > 0 and sbb > 0 else 0.0


def spearman(a, b) -> float:
    return pearson(ranks(a), ranks(b))


def slope(x, y) -> float:
    mx, my = mean(x), mean(y)
    den = math.fsum((a - mx) ** 2 for a in x)
    return math.fsum((a - mx) * (b - my) for a, b in zip(x, y)) / den if den else 0.0


def recognise(rows: list[dict]) -> dict:
    """Leave-one-seed-out nearest centroid: can a person be told apart by what they do?

    ``rows``: one dictionary per seed, label -> vector. Same procedure used in the audit of 0.1.
    """
    names, n = list(rows[0]), len(rows)
    dim = len(rows[0][names[0]])
    total = {k: [math.fsum(r[k][j] for r in rows) for j in range(dim)] for k in names}
    hits, confusion = 0, {}
    for r in rows:
        centres = {k: [(total[k][j] - r[k][j]) / (n - 1) for j in range(dim)] for k in names}
        for k in names:
            v = r[k]
            guess = min(names, key=lambda m: (sum((a - b) ** 2 for a, b in zip(v, centres[m])), m))
            hits += guess == k
            if guess != k:
                confusion[(k, guess)] = confusion.get((k, guess), 0) + 1
    trials = n * len(names)
    return {"accuracy": hits / trials, "ci": wilson(hits, trials), "chance": 1 / len(names), "trials": trials, "confused": sorted(confusion.items(), key=lambda kv: (-kv[1], kv[0]))[:6]}


def two_way(cells: dict[tuple, list[list[float]]], root: bool = True) -> dict:
    """Split the variation of a behaviour profile among two crossed factors, their combination and chance.

    ``cells[(a, b)]`` holds one vector per seed (balanced design). With ``root`` it works on square
    roots of the shares (Hellinger scale), where straight distances between profiles make sense;
    turn it off for ordinary quantities such as income. Shares are
    omega squared, which removes the part that pure noise would add to each factor.
    """
    levels_a, levels_b = sorted({k[0] for k in cells}), sorted({k[1] for k in cells})
    n = min(len(v) for v in cells.values())
    dim = len(next(iter(cells.values()))[0])
    data = {k: [[math.sqrt(max(0.0, x)) for x in row] if root else row for row in v[:n]] for k, v in cells.items()}
    na, nb = len(levels_a), len(levels_b)
    cell = {k: [mean(r[j] for r in v) for j in range(dim)] for k, v in data.items()}
    ma = {a: [mean(cell[a, b][j] for b in levels_b) for j in range(dim)] for a in levels_a}
    mb = {b: [mean(cell[a, b][j] for a in levels_a) for j in range(dim)] for b in levels_b}
    grand = [mean(ma[a][j] for a in levels_a) for j in range(dim)]
    sq = lambda u, v: math.fsum((x - y) ** 2 for x, y in zip(u, v))  # noqa: E731
    ss_a = n * nb * math.fsum(sq(ma[a], grand) for a in levels_a)
    ss_b = n * na * math.fsum(sq(mb[b], grand) for b in levels_b)
    ss_ab = n * math.fsum(math.fsum((cell[a, b][j] - ma[a][j] - mb[b][j] + grand[j]) ** 2 for j in range(dim)) for a in levels_a for b in levels_b)
    ss_e = math.fsum(sq(r, cell[k]) for k, v in data.items() for r in v)
    df_e = na * nb * (n - 1)
    ms = ss_e / df_e if df_e else 0.0
    total = ss_a + ss_b + ss_ab + ss_e
    share = lambda ss, df: max(0.0, (ss - df * ms) / (total + ms)) if total else 0.0  # noqa: E731
    a, b, ab = share(ss_a, na - 1), share(ss_b, nb - 1), share(ss_ab, (na - 1) * (nb - 1))
    return {"a": a, "b": b, "ab": ab, "chance": max(0.0, 1 - a - b - ab), "n": n, "raw": {"a": ss_a / total, "b": ss_b / total, "ab": ss_ab / total, "chance": ss_e / total} if total else {}}
