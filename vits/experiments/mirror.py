"""EXP-R12: the same city with every gender and every orientation exchanged.

Who may be attracted to whom stays exactly as it was, so any difference between the two cities
would be a prejudice of the engine: a rule that reads gender or orientation where it should not.

    python -m vits.experiments.mirror
"""
from __future__ import annotations

import copy
import json
import time

from ..compute.backend import ROOT
from ..simulation import engine
from ..simulation.scenario import build

SWAP = {"f": "m", "m": "f"}
SCENARIOS = ("v03", "v03:IR-D", "v03:N-G", "v03:L1+O-C", "v03:T-A")


def mirrored(w):
    w.content = copy.copy(w.content)
    w.content.story = copy.copy(w.content.story)
    w.content.story.drawn = {k: {**v, "to": tuple(SWAP[g] for g in v["to"])} for k, v in w.content.story.drawn.items()}
    for v in w.vits.values():
        v.card = {**v.card, "gender": SWAP[v.card["gender"]]}
    return w


def compare(seed: int, scenario: str, days: float) -> dict:
    a, b = build(seed, "deep", scenario, trace=0), mirrored(build(seed, "deep", scenario, trace=0))
    for w in (a, b):
        engine.run_days(w, days)
    log = [[(e["t"], e["kind"], e["who"], e.get("act"), e.get("q")) for e in w.story["log"]] for w in (a, b)]
    return {"seed": seed, "scenario": scenario, "entries": len(log[0]), "same": log[0] == log[1] and a.story["bond"] == b.story["bond"]}


def study(days: int = 10, seeds: int = 2) -> dict:
    t0 = time.perf_counter()
    rows = [compare(s, k, days) for k in SCENARIOS for s in range(seeds)]
    return {"days": days, "runs": len(rows), "identical": sum(r["same"] for r in rows), "entries": sum(r["entries"] for r in rows), "rows": rows, "seconds": round(time.perf_counter() - t0, 1)}


if __name__ == "__main__":
    out = study()
    (ROOT / "reports" / "v03" / "identity_symmetry.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8", newline="\n")
    print({k: v for k, v in out.items() if k != "rows"})
