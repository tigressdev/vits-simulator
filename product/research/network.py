"""The charter without the influence of trusted people: python -m product.research.network

Six weeks, two processes. Compare with the "council, balanced" rows of experiments.json.
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from product import civic
from product.research import playable as R

OUT = Path(__file__).parents[2] / "reports/v05/network_probe.json"
MODELS = (("no network", replace(civic.BALANCED, name="balanced, no network", network=0.0)), ("no network or inertia", replace(civic.BALANCED, name="balanced, no network or inertia", network=0.0, inertia=0.0)))

if __name__ == "__main__":
    jobs = [(name, seed, R.EVA, "autonomous", "council", model, False) for name, model in MODELS for seed in R.SEEDS]
    with ProcessPoolExecutor(2) as pool:
        rows = [{k: r[k] for k in ("name", "seed", "result", "votes", "civic")} for r in pool.map(R.run, jobs)]
    OUT.write_text(json.dumps(rows), encoding="utf8")
    for r in rows:
        print(r["name"], r["seed"], [h["counts"] for h in r["civic"]["history"]], list(r["votes"].values()))
