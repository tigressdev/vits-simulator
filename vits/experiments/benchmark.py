"""How much the simulation costs: 30 authored people, then 100, 300 and 1,000 generated ones.

Each measurement runs in its own process, one at a time, so memory and time are not shared
with the others. Times depend on the machine, which is recorded next to them.
"""
from __future__ import annotations

import os
import platform
import statistics
import time
import tracemalloc
from concurrent.futures import ProcessPoolExecutor

from ..simulation import engine, snapshot
from ..simulation.scenario import build

SIZES = (("30 Vits de Porto da Lua", "porto_da_lua", 5), ("100 sintéticos", "sintetica:100/1", 3), ("300 sintéticos", "sintetica:300/1", 2), ("1.000 sintéticos", "sintetica:1000/1", 1))


def measure(job: dict) -> dict:
    """One size in one mode. ``memory`` repeats the run with allocation tracing, which is slower, so it is timed apart."""
    t0 = time.perf_counter()
    w = build(1, job["mode"], job["scenario"], trace=0)
    ready = time.perf_counter() - t0
    engine.run_days(w, 1)  # the first day has no history yet
    days, events, decisions = [], w.agenda.processed, sum(v.stats["decisions"] for v in w.vits.values())
    for _ in range(job["days"]):
        t = time.perf_counter()
        engine.run_days(w, 1)
        days.append(time.perf_counter() - t)
    events, decisions = w.agenda.processed - events, sum(v.stats["decisions"] for v in w.vits.values()) - decisions
    t = time.perf_counter()
    text = snapshot.to_json(w)
    saving = time.perf_counter() - t
    t = time.perf_counter()
    snapshot.load(text)
    loading = time.perf_counter() - t
    spent = sum(days)
    out = {"label": job["label"], "mode": job["mode"], "people": len(w.vits), "bonds": sum(len(v.rel) for v in w.vits.values()), "init_s": ready, "day_s": statistics.median(days), "day_min": min(days), "day_max": max(days), "days": job["days"],
           "events_per_day": events / job["days"], "decisions_per_day": decisions / job["days"], "event_us": 1e6 * spent / events, "decision_us": 1e6 * spent / decisions, "ms_per_person_day": 1000 * spent / job["days"] / len(w.vits),
           "simulated_days_per_minute": 60 * job["days"] / spent, "snapshot_kb": len(text.encode("utf8")) / 1024, "save_s": saving, "load_s": loading, "problems": engine.problems(w)}
    if job.get("memory"):
        del w, text
        tracemalloc.start()
        w = build(1, job["mode"], job["scenario"], trace=0)
        engine.run_days(w, 1)
        now, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        out["memory_mb"], out["memory_peak_mb"] = now / 2**20, peak / 2**20
    return out


def phases(job: dict) -> list[dict]:
    """Where the time goes, by module, from the standard profiler (which inflates small functions)."""
    import cProfile
    import pstats
    w = build(1, "deep", job["scenario"], trace=0)
    engine.run_days(w, 1)
    pr = cProfile.Profile()
    pr.enable()
    engine.run_days(w, job["days"])
    pr.disable()
    stats = pstats.Stats(pr)
    by: dict[str, float] = {}
    for (file, _, _), (_, _, own, _, _) in stats.stats.items():
        parts = file.replace("\\", "/").split("/vits/")
        by[parts[1] if len(parts) > 1 else "Python"] = by.get(parts[1] if len(parts) > 1 else "Python", 0.0) + own
    total = sum(by.values())
    return [{"module": k, "share": x / total} for k, x in sorted(by.items(), key=lambda kv: -kv[1])[:10]]


def run(sizes=SIZES, modes=("deep", "lite"), progress=None) -> dict:
    jobs = [{"label": label, "scenario": s, "mode": m, "days": d, "memory": True} for label, s, d in sizes for m in modes]
    rows = []
    for i, j in enumerate(jobs, 1):
        with ProcessPoolExecutor(1) as pool:  # a fresh process per measurement
            rows.append(pool.submit(measure, j).result())
        if progress:
            progress(i, len(jobs))
    with ProcessPoolExecutor(1) as pool:
        where = pool.submit(phases, {"scenario": "porto_da_lua", "days": 4}).result()
    return {"machine": {"cpu": platform.processor(), "logical_cpus": os.cpu_count(), "python": platform.python_version(), "system": f"{platform.system()} {platform.release()}"}, "rows": rows, "profile": where}
