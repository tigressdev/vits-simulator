"""Runs many independent simulations at the same time and returns plain measurements.

Every job is a dictionary, so it can be printed, stored next to its result and repeated alone.
Parallelism never changes a result: a job depends only on its own fields (see tests). How many
processes run, and with what priority, comes from the resource profile (vits/compute/profiles.py).
"""
from __future__ import annotations

import time
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

from ..compute.profiles import Governor, Profile, active, settle, workers
from ..simulation import engine, snapshot
from ..simulation.scenario import build
from . import metrics


def branch(job: dict) -> dict:
    """One run, from the opening or from a saved state, measured from where it starts.

    Fields: days, mode, seed or state, scenario, overrides, switches, trace, keep (events to return).
    """
    if "state" in job:
        w, _ = snapshot.load(job["state"])
        from ..simulation import control
        if w.pending:
            control.answer(w)
        w.autonomy = "autonomous"
        if job.get("mode"):
            control.set_mode(w, job["mode"])
        metrics.restart(w)
        start = w.time
    else:
        w = build(job.get("seed", 0), job.get("mode", "deep"), job.get("scenario", "porto_da_lua"), job.get("overrides"), job.get("switches"), trace=job.get("trace", 0))
        start = w.time
    t0 = time.perf_counter()
    engine.advance(w, start + round(job["days"] * 1440))
    out = metrics.report(w)
    out["seconds"] = round(time.perf_counter() - t0, 3)
    out["problems"] = engine.problems(w)
    if job.get("keep"):
        from ..api.views import entry
        news = [e for e in w.chronicle if e["t"] > start and e["scope"] != "private"]
        out["events"] = [entry(w, e) for e in sorted(sorted(news, key=lambda e: -e["weight"])[:job["keep"]], key=lambda e: e["t"])]
    return out


class Pool:
    """A polite process pool. Use as a context manager.

    ``jobs`` is an explicit number of processes, ``need`` the most that could be useful. Jobs are
    handed out one by one while the governor sees room, so a busy computer slows the batch down
    instead of the other way round.
    """

    def __init__(self, jobs: int | None = None, need: int | None = None, profile: Profile | None = None):
        self.profile = profile or active()
        self.size = max(1, min(workers(jobs, self.profile), need or 10 ** 6))
        self.governor = Governor(self.size, self.profile.ceiling)
        self._pool = ProcessPoolExecutor(self.size, initializer=settle, initargs=(self.profile.priority,))

    def stream(self, fn, items):
        """(index, result) of each job as it finishes, so the parent can work on one while the others run."""
        items = list(items)
        queue, running = deque(range(len(items))), {}
        while queue or running:
            open_ = self.governor.slots()
            room = open_ + (max(1, self.size // 4) if open_ == self.size else 0)  # one waiting job hides our own latency
            while queue and len(running) < room:
                i = queue.popleft()
                running[self._pool.submit(fn, items[i])] = i
            finished, _ = wait(running, timeout=1.0 if queue else None, return_when=FIRST_COMPLETED)
            for f in finished:
                yield running.pop(f), f.result()

    def map(self, fn, items, progress=None) -> list:
        """Ordered results of ``fn`` over ``items``. ``progress(done, total)`` is called as they finish."""
        items = list(items)
        out = [None] * len(items)
        for done, (i, r) in enumerate(self.stream(fn, items), 1):
            out[i] = r
            if progress:
                progress(done, len(items))
        return out

    def close(self, wait: bool = True) -> None:
        self._pool.shutdown(wait=wait, cancel_futures=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


__all__ = ["Pool", "branch", "workers"]
