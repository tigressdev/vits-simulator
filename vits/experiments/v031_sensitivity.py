"""E9: how much each number of the new attraction rule matters. Scripted laboratory, one coefficient at a time.

    python -m vits.experiments.v031_sensitivity [seeds]      about 15 minutes with one process
"""
from __future__ import annotations

import sys
import time

from ..simulation.scenario import build
from . import plasticity_lab as L
from .v031_study import write

KEYS = ("spark_step", "spark_days", "evidence_days", "pull_threshold", "pull_reversal", "pull_rate", "pull_line", "pull_shock", "pull_forget_days", "pull_gain")
CASES = ("fraca_boas", "fraca_amizade", "fraca_confidencias", "forte_ruins", "forte_uma_ruim", "duas_noites", "trinta_e_ausencia")


def expected(p50: dict[str, list[float]]) -> dict[str, bool]:
    """What the rule must keep doing whatever the coefficient: directions, not target values."""
    x = p50
    return {"interesse pode nascer": x["fraca_boas"][90] >= 0.30, "amizade não vira paixão na maioria": x["fraca_amizade"][90] < 0.30, "experiências ruins encerram": x["forte_ruins"][90] < 0.40,
            "uma noite ruim não encerra": x["forte_uma_ruim"][90] > 0.60, "duas noites passam": x["duas_noites"][37] - 0.20 < 0.6 * max(0.01, x["duas_noites"][7] - 0.20), "um mês deixa mais que duas noites": x["trinta_e_ausencia"][90] > x["duas_noites"][90],
            "sem saltos": max(abs(b - a) for c in x.values() for a, b in zip(c, c[1:])) < 0.15}


def main(seeds: int) -> None:
    write("LABORATORY.json", {"nota": "CALCULADO em laboratório com roteiro imposto. Regra atual (v03) e regra nova (v031), mediana e 80% do meio, 30 sementes.", **L.study(30)})
    spec = build(0, "deep", "v03").content.param_meta
    t0, out = time.perf_counter(), {}
    for k in ("referência", *KEYS):
        for side in (("",) if k == "referência" else ("mínimo", "máximo")):
            value = None if not side else spec[k]["range"][side == "máximo"]
            rows = {c: [L.one(c, s, {"plastic_attraction": 1.0} | ({k: value} if side else {})) for s in range(seeds)] for c in CASES}
            p = {c: L.spread(r) for c, r in rows.items()}
            mid = {c: x["p50"] for c, x in p.items()}
            out[f"{k} {side}".strip()] = {"valor": value, "dia_90": {c: [x["p10"][90], x["p50"][90], x["p90"][90]] for c, x in p.items()}, "comportamento": expected(mid)}
            print(k, side, value, {c: z[90] for c, z in mid.items()}, [n for n, ok in expected(mid).items() if not ok], f"{time.perf_counter() - t0:.0f}s", flush=True)
    write("SENSITIVITY_ANALYSIS.json", {"nota": "CALCULADO em laboratório com roteiro imposto: diz o que a regra consegue fazer, não o que acontece na cidade.", "sementes": seeds, "perguntas": {c: L.CASES[c][0] for c in CASES}, "resultado": out})


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
