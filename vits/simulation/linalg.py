"""Small dense linear algebra for correlation matrices (standard library only).

Used to validate, repair and sample correlated latent variables. Matrices here are at most
about 20 x 20, so clarity wins over speed.
"""
from __future__ import annotations

import math
from statistics import NormalDist

_N = NormalDist()


def jacobi_eigen(a: list[list[float]], tol: float = 1e-12) -> tuple[list[float], list[list[float]]]:
    """Eigenvalues and eigenvectors (columns) of a symmetric matrix."""
    n = len(a)
    a = [row[:] for row in a]
    v = [[float(i == j) for j in range(n)] for i in range(n)]
    for _ in range(100 * n * n):
        p, q, big = 0, 1, 0.0
        for i in range(n):
            for j in range(i + 1, n):
                if abs(a[i][j]) > big:
                    p, q, big = i, j, abs(a[i][j])
        if big < tol:
            break
        theta = (a[q][q] - a[p][p]) / (2 * a[p][q])
        t = math.copysign(1, theta) / (abs(theta) + math.hypot(theta, 1)) if theta else 1.0
        c = 1 / math.hypot(t, 1)
        s = t * c
        for k in range(n):
            a[k][p], a[k][q] = c * a[k][p] - s * a[k][q], s * a[k][p] + c * a[k][q]
        for k in range(n):
            a[p][k], a[q][k] = c * a[p][k] - s * a[q][k], s * a[p][k] + c * a[q][k]
        for k in range(n):
            v[k][p], v[k][q] = c * v[k][p] - s * v[k][q], s * v[k][p] + c * v[k][q]
    return [a[i][i] for i in range(n)], v


def check_correlation(r: list[list[float]], tol: float = 1e-9) -> list[str]:
    """Human-readable list of problems; empty when the matrix is a valid correlation matrix."""
    n, problems = len(r), []
    for i in range(n):
        if len(r[i]) != n:
            return ["matriz não é quadrada"]
        if abs(r[i][i] - 1) > tol:
            problems.append(f"diagonal {i} vale {r[i][i]}")
        for j in range(i):
            if abs(r[i][j] - r[j][i]) > tol:
                problems.append(f"assimetria em ({i},{j})")
            if abs(r[i][j]) > 1 + tol:
                problems.append(f"correlação fora de [-1,1] em ({i},{j})")
    if not problems and min(jacobi_eigen(r)[0]) < -tol:
        problems.append("não é semidefinida positiva")
    return problems


def nearest_correlation(r: list[list[float]], floor: float = 1e-6, iterations: int = 200) -> list[list[float]]:
    """Alternating projections with Dykstra's correction (after Higham, 2002)."""
    n = len(r)
    y = [row[:] for row in r]
    corr = [[0.0] * n for _ in range(n)]
    for _ in range(iterations):
        x_in = [[y[i][j] - corr[i][j] for j in range(n)] for i in range(n)]
        w, v = jacobi_eigen(x_in)
        w = [max(floor, e) for e in w]
        x = [[math.fsum(v[i][k] * w[k] * v[j][k] for k in range(n)) for j in range(n)] for i in range(n)]
        corr = [[x[i][j] - x_in[i][j] for j in range(n)] for i in range(n)]
        nxt = [[1.0 if i == j else 0.5 * (x[i][j] + x[j][i]) for j in range(n)] for i in range(n)]
        delta = max(abs(nxt[i][j] - y[i][j]) for i in range(n) for j in range(n))
        y = nxt
        if delta < 1e-10:
            break
    return y


def cholesky(r: list[list[float]]) -> list[list[float]]:
    n = len(r)
    low = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = r[i][j] - math.fsum(low[i][k] * low[j][k] for k in range(j))
            if i == j:
                if s < -1e-10:
                    raise ValueError("matrix is not positive semi-definite")
                low[i][i] = math.sqrt(max(s, 0.0))
            else:
                low[i][j] = s / low[j][j] if low[j][j] > 1e-12 else 0.0
    return low


class GaussianCopula:
    """Correlated uniforms: z ~ N(0, R), u = Phi(z). Any marginal can then be applied."""

    def __init__(self, names: list[str], pairs: dict[tuple[str, str], float]):
        self.names = list(names)
        idx = {n: i for i, n in enumerate(self.names)}
        r = [[float(i == j) for j in range(len(names))] for i in range(len(names))]
        for (a, b), rho in pairs.items():
            r[idx[a]][idx[b]] = r[idx[b]][idx[a]] = float(rho)
        self.requested = r
        self.problems = check_correlation(r)
        self.repaired = bool(self.problems)
        self.matrix = nearest_correlation(r) if self.repaired else r
        self.low = cholesky(self.matrix)

    def latent(self, uniforms: list[float]) -> list[float]:
        z = [_N.inv_cdf(u) for u in uniforms]
        return [math.fsum(self.low[i][k] * z[k] for k in range(i + 1)) for i in range(len(z))]

    def uniforms(self, uniforms: list[float]) -> dict[str, float]:
        return {n: min(1 - 1e-15, max(1e-15, _N.cdf(x))) for n, x in zip(self.names, self.latent(uniforms))}
