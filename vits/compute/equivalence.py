"""Do the batched kernels say what the reference says? World by world, on the same random numbers.

Discrete outputs (who won, which action, which day) must match in every world. Continuous ones
are compared by their largest absolute difference. FP32 is measured so that nobody chooses it by
accident: the laboratory always calculates in FP64.
"""
from __future__ import annotations

from .backend import Backend, pick
from .cases import CASES

TOLERANCE = 1e-9    # FP64 against the reference


def _pairs(name, a, b):
    """Same key of both sides, flattened to plain lists of numbers."""
    import numpy as np
    x, y = np.asarray(a), np.asarray(b)
    if x.shape != y.shape:
        raise ValueError(f"{name}: formas diferentes, {x.shape} e {y.shape}")
    return x.ravel(), y.ravel()


def one(name: str, b: Backend, worlds: int = 24, dtype: str = "float64", pool=None, case=None) -> dict:
    import numpy as np
    c = case or CASES[name](pool)
    x, kind = c.inputs(worlds), getattr(b.xp, dtype)
    got = {k: b.get(v) for k, v in c.batch(b, c.send(b, x, kind), 0, worlds, kind).items()}
    wrong, seen, worst, values = 0, 0, 0.0, 0
    for i in range(worlds):
        want = c.one(x, i)
        for k in want:
            p, q = _pairs(k, got[k][i], want[k])
            if k in c.discrete:
                wrong, seen = wrong + int(np.sum(p != q)), seen + p.size
            else:
                both = ~(np.isnan(p.astype(float)) & np.isnan(q.astype(float)))
                same = p.astype(float)[both] == q.astype(float)[both]
                d = np.abs(p.astype(float)[both][~same] - q.astype(float)[both][~same])
                worst, values = max([worst, *d.tolist()]), values + p.size
    return {"kernel": name, "title": c.title, "device": b.name, "precision": "FP64" if dtype == "float64" else "FP32", "worlds": worlds, "discrete_values": seen, "discrete_different": wrong, "continuous_values": values, "largest_difference": worst,
            "equal": wrong == 0 and worst <= TOLERANCE}


def run(worlds: int = 24, gpu: bool = True, names=None, say=print) -> dict:
    from ..experiments.runner import Pool
    card, why = pick("gpu") if gpu else (Backend(), "não pedido")
    rows = []
    try:
        with Pool(jobs=2) as pool:
            for name in names or CASES:
                case = CASES[name](pool)
                for b in (Backend(), *([card] if card.device else [])):
                    for dtype in ("float64", "float32"):
                        rows.append(one(name, b, worlds, dtype, case=case))
                        r = rows[-1]
                        say(f"{name:<12}{r['device']:<8}{r['precision']} {r['discrete_different']} de {r['discrete_values']} valores discretos diferentes; maior diferença contínua {r['largest_difference']:.1e}")
    finally:
        card.close()
    return {"card": why if card.device else f"sem placa: {why}", "tolerance": TOLERANCE, "rows": rows, "all_equal_fp64": all(r["equal"] for r in rows if r["precision"] == "FP64")}
