"""How long a feeling lasts, how hard it is to turn around and what one break of confidence costs.

Same bench as ``plasticity_lab``: two adults, imposed weeks, no city. It says what the rule can do, never what happens
in Porto da Lua. Every row changes one constant and keeps the seeds.

    python -m vits.experiments.persistence_v04 --jobs 4 --seeds 30
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import fmean

from .plasticity_lab import one
from .v04_report import interval

OUT = Path(__file__).resolve().parents[2] / "reports" / "v04" / "PERSISTENCE_RESULTS.json"
GOOD, BAD, AWFUL = (3, "sair_juntos", 0.6), (3, "sair_juntos", -0.45), (3, "sair_juntos", -0.9)
STRONG = {"attraction": 0.80, "affection": 0.4, "trust": 0.3}
CASES = {
    "ausencia": ("Um mês bom e depois sessenta dias sem contato", {"attraction": 0.20}, [(30, *GOOD), (60, 0, "", 0)]),
    "virada": ("Um mês bom, um mês ruim e outro mês bom", {"attraction": 0.20}, [(30, *GOOD), (30, *BAD), (30, *GOOD)]),
    "virada_forte": ("Paixão de 0,80, um mês péssimo e um mês bom", STRONG, [(30, *GOOD), (30, *AWFUL), (30, *GOOD)]),
    "cresce_e_cai": ("Um mês bom com alguém desconhecido, um mês péssimo e um mês bom", {"attraction": 0.05, "affection": 0.0, "admiration": 0.0, "trust": 0.0}, [(30, *GOOD), (30, *AWFUL), (30, *GOOD)]),
    "quebra": ("Um mês bom, uma quebra de confiança e dois meses bons", {"attraction": 0.20}, [(30, *GOOD), (1, 7, "abalo", 0.6), (59, *GOOD)]),
    "quebra_forte": ("Paixão de 0,80, uma quebra de confiança e dois meses sem contato", STRONG, [(30, *GOOD), (1, 7, "abalo", 0.6), (59, 0, "", 0)]),
}
BASE = {"plastic_attraction": 1.0}
V04 = {**BASE, "pull_consolidation": 0.03}
RULES = {"V0.3": {}, "V0.3.1": BASE, "V0.4": V04, "V0.4, consolidação 0,08": {**BASE, "pull_consolidation": 0.08},
         **{f"V0.4, resistência {n}": {**V04, "pull_reversal": x} for n, x in (("zero", 0.0), ("2,0", 2.0))},
         **{f"V0.4, peso da quebra {n}": {**V04, "pull_shock": x} for n, x in (("zero", 0.0), ("1,0", 1.0))}}
DAYS = (0, 30, 31, 60, 90)


def run(job) -> tuple:
    rule, case, seed = job
    return rule, case, one(case, seed, RULES[rule], cases=CASES)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--seeds", type=int, default=30)
    a = ap.parse_args()
    jobs = [(r, c, s) for c in CASES for r in RULES for s in range(a.seeds)]
    rows: dict = {}
    with ProcessPoolExecutor(min(4, a.jobs)) as pool:
        for r, c, line in pool.map(run, jobs, chunksize=6):
            rows.setdefault((c, r), []).append(line)
    out = {"seeds": a.seeds, "pair": ["vit.eva", "vit.nilo"], "days": DAYS, "rules": RULES, "cases": {}}
    for (c, r), x in rows.items():
        base = rows[c, "V0.4"]
        out["cases"].setdefault(c, {"question": CASES[c][0], "rules": {}})["rules"][r] = {
            "mean": [round(fmean(y[d] for y in x), 3) for d in DAYS], "lowest": round(fmean(min(y[30:]) for y in x), 3),
            "end": [round(z, 3) for z in interval([y[-1] for y in x])],
            "against_v04": [round(z, 3) for z in interval([y[-1] - z[-1] for y, z in zip(x, base)])]}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    for c, x in out["cases"].items():
        print(x["question"])
        for r, y in x["rules"].items():
            print(f"   {r:<28}", y["mean"], "mínimo", y["lowest"], "fim", y["end"], "menos V0.4", y["against_v04"])


if __name__ == "__main__":
    main()
