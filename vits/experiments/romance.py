"""EXP-R01 to EXP-R15: controlled experiments with the story layer.

Every arm is a named scenario plus, sometimes, parameters or a transplant. Arms share seeds, so a
difference is always taken inside a pair of runs whose random streams start identical. The arms are
stored one by one in ``.cache/romance/<arm>.jsonl.gz``: stopping and starting again repeats nothing.

    python -m vits.experiments.romance [arm ...]      run what is missing (all arms by default)
"""
from __future__ import annotations

import gzip
import json
import math
import sys
import time
from pathlib import Path

from .. import vocab as V
from ..compute.backend import CACHE
from ..narrative import director
from ..simulation import engine
from ..simulation.clock import DAY
from ..simulation.scenario import build
from ..story import measures

HOME = CACHE / "romance"
MARKS = (7, 30, 60, 90, 180)


# -- one run ------------------------------------------------------------------------------------------------------
def _transplant(w, slot: str, donor: str, parts) -> None:
    """Move named parts of one mind into the life of another. Never the whole bundle under one name."""
    v, d = w.vits[slot], w.content.vits[donor]
    if "traits" in parts:
        v.traits = [float(d["traits"][k]) for k in V.TRAITS]
        v.traits0 = list(v.traits)
    if "drives" in parts:
        v.drives = [float(d["drives"].get(k, 0.12)) for k in V.DRIVES]
        v.drives0 = list(v.drives)
    if "image" in parts:
        v.self_image = [float(d["self_image"][k]) for k in V.IMAGE]
    if "fears" in parts:
        v.fears = [dict(f) for f in d["fear"]]


def run(job: dict) -> dict:
    """seed, scenario, days, and optionally overrides, switches, transplant=[slot, donor, parts]."""
    picks, original = [], director.resolve

    def spy(w, sid, k, choice, by, options=None):
        if options:
            who = next(s for s in w.content.seeds[sid]["stage"] if s["id"] == k)["actor"]
            free = {o["id"]: o["score"] for o in options if not o["blocked"]}
            top, heat = max(free.values()), 0.9 * w.vits[who]._cache.temperature
            z = {i: math.exp((s - top) / heat) for i, s in free.items()}
            picks.append([measures.day(w.time), sid, k, who, choice, round(z.get(choice, 0.0) / sum(z.values()), 3)])
        return original(w, sid, k, choice, by, options)

    tweak = None
    if job.get("transplant"):
        def tweak(w):
            _transplant(w, *job["transplant"])
    t0 = time.perf_counter()
    director.resolve = spy
    try:
        w = build(job["seed"], job.get("mode", "deep"), job["scenario"], job.get("overrides"), job.get("switches"), trace=0, **({"tweak": tweak} if tweak else {}))
        start, marks = w.time, []
        for d in [m for m in MARKS if m < job["days"]] + [job["days"]]:
            engine.advance(w, start + d * DAY)
            marks.append(measures.mark(w))
    finally:
        director.resolve = original
    nina = w.vits["vit.nina"].project
    return {"seed": job["seed"], "marks": marks, **measures.account(w), "picks": picks, "nina": round(nina["progress"], 3) if nina else None, "problems": engine.problems(w), "seconds": round(time.perf_counter() - t0, 2)}


# -- arms ------------------------------------------------------------------------------------------------------------
def arm(scenario: str, seeds: int = 30, days: int = 60, **more) -> dict:
    return {"scenario": scenario, "seeds": seeds, "days": days, **more}


def arms() -> dict[str, dict]:
    """Name -> plan, most useful first. One factor at a time against the shared base, plus a few small factorials."""
    A = {"base": arm("v03", 100, 90), "base180": arm("v03", 30, 180)}
    for b in ("CF-A0", "YI-A", "YI-C", "CT-A2", "CT-A3"):
        A[b] = arm(f"v03:{b}", 60, 90)
    for b in ("CF-IR0", "CT-IR1", "CT-IR2", "IR-H"):  # the author's update of Íris: before, without states, without the memories, with the hypothesis
        A[b] = arm(f"v03:{b}", 60 if b == "CF-IR0" else 30, 90)
    for b in ("YI-B", "CT-A1"):
        A[b] = arm(f"v03:{b}", 30, 90)
    A["YI-C+CT-A2"], A["YI-C+CT-A3"] = arm("v03:CT-A2+YI-C", 30, 90), arm("v03:CT-A3+YI-C", 30, 90)
    A["sem_apego"] = arm("v03", 30, 90, overrides={"attachment_weight": 0.0})
    A["sem_cicatriz"] = arm("v03:YI-C", 30, 90, overrides={"scar_ceiling": 0.0, "scar_echo": 0.0, "climate_gap": 0.0})
    for b in ("CF-T1", "CF-G1", "CF-NG0"):
        A[b] = arm(f"v03:{b}", 60)
    A["CF-G1+CF-NG0"], A["CT-G3"] = arm("v03:CF-G1+CF-NG0"), arm("v03:CT-G3")
    for b in ("T-A", "T-B", "T-C", "N-A", "N-B", "N-C", "N-D", "N-E", "N-F", "N-G", "CF-N0", "AT-A", "AT-B", "AT-C", "AT-D", "AT-E", "AT-F", "AT-G", "CF-AT0",
              "L1", "L2", "L3", "O-B", "O-C", "O-D", "O-E", "O-F", "K1", "K2", "K3", "IR-A", "IR-B", "IR-C", "IR-D", "IR-E", "IR-F",
              "NG-A", "NG-B", "NG-C", "NG-D", "NG-E", "NG-F", "CT-R1", "YI-D", "YI-E", "YI-F", "YI-G"):
        A[b] = arm(f"v03:{b}")
    A["L1+O-A"], A["K1+K2+K3"] = arm("v03:L1+O-A"), arm("v03:K1+K2+K3")
    for name, value in (("forma_0.7", 0.7), ("forma_1.0", 1.0), ("forma_2.6", 2.6)):
        A[name] = arm("v03", 30, 60, overrides={"court_shape": value})
    A["sem_distorcao"], A["muita_distorcao"] = arm("v03", 30, 60, overrides={"distortion": 0.0}), arm("v03", 30, 60, overrides={"distortion": 0.55})
    A["boato_forte"] = arm("v03", 30, 60, overrides={"rumour_ceiling": 0.92})
    A["sem_memoria"] = arm("v03", 30, 60, overrides={"echo_weight": 0.0})
    for donor in ("davi", "nilo"):
        for part in ("traits", "drives", "image", "fears"):
            A[f"tomas_{part}_{donor}"] = arm("v03", 30, 30, transplant=["vit.tomas", f"vit.{donor}", [part]])
        A[f"tomas_tudo_{donor}"] = arm("v03", 30, 30, transplant=["vit.tomas", f"vit.{donor}", ["traits", "drives", "image", "fears"]])
    return A


# -- running and reading ---------------------------------------------------------------------------------------------
def load(name: str) -> list[dict]:
    p = HOME / f"{name}.jsonl.gz"
    if not p.exists():
        return []
    rows = {}
    with gzip.open(p, "rt", encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            rows[r["seed"]] = r
    return [rows[s] for s in sorted(rows)]


def execute(names=None, say=print, jobs: int | None = None) -> None:
    from .runner import Pool
    HOME.mkdir(parents=True, exist_ok=True)
    plan, t0 = arms(), time.time()
    with Pool(min(4, jobs) if jobs else None) as pool:
        for name in names or plan:
            a = dict(plan[name])
            n, have = a.pop("seeds"), {r["seed"] for r in load(name)}
            jobs = [{**a, "seed": s} for s in range(n) if s not in have]
            if not jobs:
                continue
            t1, bad = time.time(), 0
            for _, r in pool.stream(run, jobs):
                bad += bool(r["problems"])
                with gzip.open(HOME / f"{name}.jsonl.gz", "at", encoding="utf8") as f:   # one gzip member per run: a cut never loses the others
                    f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
            say(f"{name}: {len(jobs)} x {a['days']} dias em {time.time() - t1:.0f} s, {bad} com problema de integridade; total {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(prog="python -m vits.experiments.romance", description="Roda os experimentos da camada de histórias. Interromper e repetir o comando continua de onde parou.")
    ap.add_argument("arm", nargs="*", help="nomes dos experimentos; sem nenhum, roda todos")
    ap.add_argument("--jobs", type=int, default=None, help="processos ao mesmo tempo (no máximo 4)")
    got = ap.parse_args()
    unknown = set(got.arm) - set(arms())
    if unknown:
        sys.exit(f"experimento desconhecido: {', '.join(sorted(unknown))}")
    execute(got.arm or None, jobs=got.jobs)
