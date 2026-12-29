"""The same calculations done in five ways, timed on this machine.

A  reference in pure Python as the project used to run it: up to 16 processes, normal priority
B  the same code inside the balanced profile
C  NumPy in one process
D  CuPy on an NVIDIA card
E  hybrid: the processors prepare or simulate while one process feeds the card

Clocks are read only after the card has finished. Inputs and transfers are part of the time.
Nothing is extrapolated silently: a projected number carries ``measured: false``.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import hardware
from .backend import GB, ROOT, Backend, Batches, pick
from .cases import CASES
from .monitor import Monitor
from .profiles import PROFILES, Profile, active, adjusted, workers

SIZES = (32, 128, 256, 512, 1024, 2048)
FORMER = adjusted(PROFILES["performance"], name="anterior", label="Anterior", ceiling=101, priority="normal")
FORMER_LIMIT = 512  # the former configuration takes the whole computer, so larger batches are projected
WAYS = {
    "A": ("Referência, configuração anterior", "Python puro, até 16 processos em prioridade normal."),
    "B": ("Referência, perfil equilibrado", "O mesmo código com até 4 processos em prioridade baixa e teto de 65% de uso da máquina."),
    "C": ("NumPy", "Matrizes em um processo só."),
    "D": ("Placa de vídeo", "CuPy em um processo só, com a placa já aquecida."),
    "E": ("Híbrido", "Os processos preparam ou simulam e um único processo alimenta a placa."),
}


# -- work done inside a process ---------------------------------------------------------------------------
_cases: dict = {}


def case(name: str):
    if name not in _cases:
        _cases[name] = CASES[name]()  # recordings of the engine come from the cache on disk
    return _cases[name]


def by_reference(job: tuple) -> list:
    """Worlds first .. first + n - 1 by the pure Python reference, one summary per world."""
    name, first, n = job
    c = case(name)
    x = c.inputs(n, first)
    return [{k: _mean(v) for k, v in c.one(x, i).items()} for i in range(n)]


def _mean(v) -> float:
    while isinstance(v, list) and v and isinstance(v[0], list):
        v = [y for row in v for y in row]
    return sum(v) / len(v) if isinstance(v, list) else float(v)


def prepare(job: tuple) -> dict:
    """The part of the inputs that belongs to each world, ready to travel."""
    name, first, n = job
    c = case(name)
    return {k: v for k, v in c.inputs(n, first).items() if hasattr(v, "dtype") and k not in c.shared}


def one_day(seed: int) -> float:
    from ..experiments.metrics import report
    from ..simulation import engine
    from ..simulation.scenario import build
    w = build(seed, "deep", trace=0)
    engine.run_days(w, 1)
    return report(w)["city"]["need_mean"]


def _warm(name: str) -> int:
    if name:
        by_reference((name, 0, 1))
    else:
        one_day(0)
    time.sleep(0.05)
    return os.getpid()


# -- the five ways ---------------------------------------------------------------------------------------------
def with_reference(pool, name: str, n: int, each_s: float) -> float:
    """Seconds for ``n`` worlds. Jobs of about 80 ms keep both the queue and the last wait short."""
    step = max(1, min(round(0.08 / each_s), max(1, n // (2 * pool.size))))
    t = time.perf_counter()
    pool.map(by_reference, [(name, i, min(step, n - i)) for i in range(0, n, step)])
    return time.perf_counter() - t


def in_arrays(b: Backend, c, n: int, burst_ms: float = 0) -> dict:
    """NumPy or CuPy in this process, from the preparation of the inputs to the results in host memory."""
    b.transfer_s, b.sent, b.received = 0.0, 0, 0
    t0 = time.perf_counter()
    x = c.inputs(n)
    t1 = time.perf_counter()
    y = c.send(b, x)
    sent, t2 = b.transfer_s, time.perf_counter()
    plan = Batches(b, c.each, burst_ms, first=n)
    out = plan.run(n, lambda i, j: c.batch(b, y, i, j))
    t3 = time.perf_counter()
    for part in out:
        for v in part.values():
            b.get(v)
    t4 = time.perf_counter()
    return {"seconds": t4 - t0, "prepare_s": t1 - t0, "send_s": sent if b.device else 0.0, "compute_s": t3 - t2, "receive_s": t4 - t3 if b.device else 0.0,
            "sent_mb": b.sent / 2 ** 20, "received_mb": b.received / 2 ** 20, "calls": len(plan.calls), "halvings": plan.halvings}


def hybrid(pool, b: Backend, c, n: int) -> float:
    step = max(8, n // (2 * pool.size))
    t = time.perf_counter()
    y = {k: v for k, v in c.inputs(1).items() if k in c.shared}
    y = c.send(b, y)
    for i, x in pool.stream(prepare, [(c.name, i, min(step, n - i)) for i in range(0, n, step)]):
        m = min(step, n - i * step)
        out = c.batch(b, {**y, **c.send(b, x)}, 0, m)
        for v in out.values():
            b.get(v)
    return time.perf_counter() - t


def repeated(fn, at_least: float = 1.0, most: int = 5) -> list:
    """Repeat a short measurement so that one unlucky moment does not decide."""
    out, t = [], time.perf_counter()
    while len(out) < 3 or time.perf_counter() - t < at_least and len(out) < most:
        out.append(fn())
        if time.perf_counter() - t > 6:
            break
    return out


def row(n: int, seconds: float, days: float, measured: bool = True, **more) -> dict:
    return {"seconds": seconds, "worlds_per_s": n / seconds, "days_per_s": n * days / seconds if days else None, "measured": measured, **more}


# -- cold start ----------------------------------------------------------------------------------------------------
def first_calls(names: list[str]) -> dict:
    """In a new process: opening the card and the first and second batch of 32 worlds of each kernel."""
    b, why = pick("gpu")
    if not b.device:
        return {"unavailable": why}
    out = {"opening_s": b.opening_s, "kernels": {}}
    for k in names:
        c = case(k)
        out["kernels"][k] = {"first_s": in_arrays(b, c, 32)["seconds"], "second_s": in_arrays(b, c, 32)["seconds"]}
    b.close()
    return out


def cold(names: list[str]) -> dict:
    """Two new processes: with no compiled kernel at all, then with the ones the first left on disk."""
    out = {}
    with tempfile.TemporaryDirectory(prefix="vits-cupy-", ignore_cleanup_errors=True) as folder:
        for label in ("nothing_compiled", "compiled_on_disk"):
            t = time.perf_counter()
            r = subprocess.run([sys.executable, "-m", "vits.compute.bench", *names], capture_output=True, text=True, encoding="utf8", cwd=ROOT,
                               env={**os.environ, "CUPY_CACHE_DIR": folder, "PYTHONUTF8": "1"}, timeout=600)
            if r.returncode:
                return {"unavailable": r.stderr.strip().splitlines()[-1][:200] if r.stderr.strip() else "sem resposta"}
            out[label] = {**json.loads(r.stdout), "process_s": time.perf_counter() - t}
    return out


# -- the whole comparison ----------------------------------------------------------------------------------------------
def run(names=None, sizes=SIZES, engine_sizes=SIZES, profile: Profile | None = None, say=print) -> tuple[dict, Monitor]:
    from ..experiments.runner import Pool
    p = profile or active("balanced")
    names = list(names or CASES)
    out: dict = {"profile": p.name, "ways": {k: {"label": a, "text": t} for k, (a, t) in WAYS.items()}, "sizes": list(sizes), "former_limit": FORMER_LIMIT, "kernels": {}, "engine": {"title": "Cidade inteira no motor", "world": "1 dia de 30 pessoas no modo Deep", "days": 1.0}}
    out["ways"]["A"]["workers"], out["ways"]["B"]["workers"] = workers(profile=FORMER), workers(profile=p)
    b, why = pick("gpu", p)
    out["gpu"] = {"used": b.device, "reason": why}
    host = Backend()
    with Monitor() as m:
        m.phase("repouso")
        time.sleep(4)
        with Pool(profile=p) as few:
            for k in names:  # the engine runs once for the recordings, outside every clock
                _cases[k] = CASES[k](few)
        each = {}
        for k in names:
            c = case(k)
            x = c.inputs(2)
            c.one(x, 0)
            each[k] = min(_timed(lambda i=i: c.one(x, i)) for i in (0, 1))
            out["kernels"][k] = {"title": c.title, "world": c.world, "days": c.days or None, "reference_ms_per_world": 1000 * each[k], **{w: {} for w in WAYS}}

        # A and B: the reference, before NumPy or the card heat the machine
        for way, prof, top in (("B", p, 10 ** 9), ("A", FORMER, FORMER_LIMIT)):
            for k in [None, *names]:
                with Pool(profile=prof) as pool:
                    pool.map(_warm, [k] * pool.size * 2)
                    c, place = case(k) if k else None, out["kernels"][k][way] if k else out["engine"].setdefault(way, {})
                    list_, rate = (sizes if k else engine_sizes), None
                    for n in list_:
                        if n > top:
                            place[str(n)] = row(n, n / rate, c.days if k else 1.0, False, repeats=0)
                            continue
                        m.phase(f"{way} {k or 'motor'} {n}")
                        run_once = (lambda n=n: with_reference(pool, k, n, each[k])) if k else (lambda n=n: _timed(lambda: pool.map(one_day, range(n))))
                        spent = repeated(run_once) if n <= 32 else [run_once()]
                        rate = n / min(spent)
                        place[str(n)] = row(n, min(spent), c.days if k else 1.0, repeats=len(spent), held=pool.governor.held)
                    m.phase("intervalo")
                say(f"{way} {k or 'motor'}: {place[str(list_[-1])]['worlds_per_s']:.0f} mundos/s")

        # C and D: arrays in this process
        for way, bk in (("C", host), ("D", b)):
            if way == "D" and not b.device:
                continue
            with hardware.steady():
                for k in names:
                    c, place = case(k), out["kernels"][k][way]
                    in_arrays(bk, c, sizes[0])
                    for n in sizes:
                        got = repeated(lambda n=n: in_arrays(bk, c, n, p.burst_ms if bk.device else 0))
                        best = min(got, key=lambda r: r["seconds"])
                        place[str(n)] = row(n, best["seconds"], c.days, repeats=len(got), spread=max(r["seconds"] for r in got) / best["seconds"] - 1, **{x: v for x, v in best.items() if x != "seconds"})
                    # a few seconds without a pause, long enough for the sensors
                    m.phase(f"{way} {k} contínuo")
                    x = c.inputs(sizes[-1])
                    y, t, worlds = c.send(bk, x), time.perf_counter(), 0
                    if bk.device:
                        bk.pool.free_all_blocks()
                    while time.perf_counter() - t < 3:
                        Batches(bk, c.each, 0, first=sizes[-1]).run(sizes[-1], lambda i, j: c.batch(bk, y, i, j))
                        worlds += sizes[-1]
                    span = time.perf_counter() - t
                    m.phase("intervalo")
                    out["kernels"][k].setdefault("sustained", {})[way] = {"worlds_per_s": worlds / span, "seconds": span, "pool_gb": bk.used() / GB, **m.summary(f"{way} {k} contínuo")}
                    say(f"{way} {k}: {place[str(sizes[-1])]['worlds_per_s']:.0f} mundos/s")

        # E: processes prepare, the card computes
        if b.device:
            with Pool(profile=p) as pool:
                for k in names:
                    pool.map(_warm, [k] * pool.size * 2)
                    c = case(k)
                    hybrid(pool, b, c, sizes[0])
                    m.phase(f"E {k}")
                    for n in sizes:
                        got = repeated(lambda n=n: hybrid(pool, b, c, n))
                        out["kernels"][k]["E"][str(n)] = row(n, min(got), c.days, repeats=len(got))
                    m.phase("intervalo")
                    say(f"E {k}: {out['kernels'][k]['E'][str(sizes[-1])]['worlds_per_s']:.0f} mundos/s")
                out["engine"]["E"] = campaign(pool, b, m)
        m.phase("repouso")
        time.sleep(2)
    b.close()
    for k in names:
        best = {}
        for n in map(str, sizes):
            times = {w: out["kernels"][k][w][n]["seconds"] for w in WAYS if n in out["kernels"][k][w] and w != "A"}
            best[n] = min(times, key=times.get)
        out["kernels"][k]["fastest"] = best
    out["rest"] = m.summary("repouso")
    out["cold"] = cold(names) if out["gpu"]["used"] else {}
    out["phases"] = {n: m.summary(n) for n in dict.fromkeys(r["phase"] for r in m.rows) if n not in ("intervalo", "repouso")}
    return out, m


def campaign(pool, b: Backend, m: Monitor, seeds: int = 32, ballots: int = 20_000) -> dict:
    """What the hybrid is for: the engine lives a campaign once and the card repeats its last day many times."""
    from . import kernels as K, streams as R
    from .record import record
    jobs = [{"what": "ballot", "seed": 900 + s} for s in range(seeds)]
    m.phase("E motor, só gravar")
    t = time.perf_counter()
    pool.map(record, jobs)
    alone = time.perf_counter() - t
    m.phase("E motor com a placa")
    t, inside = time.perf_counter(), 0.0
    for i, r in pool.stream(record, jobs):
        t1 = time.perf_counter()
        ids, how = r["ids"], b.xp.asarray(list(r["how"])).reshape(1, len(r["ids"]), 3)
        out = K.ballots(b, b.xp.asarray(list(r["go"])).reshape(1, -1), how, b.put(R.keys([r["seed"]], "cedula", ids)), 0, ballots)
        b.get(out["wins"])
        inside += time.perf_counter() - t1
    together = time.perf_counter() - t
    m.phase("intervalo")
    return {"campaigns": seeds, "election_days_each": ballots, "recording_only_s": alone, "recording_and_card_s": together, "card_s": inside, "election_days": seeds * ballots}


def _timed(fn) -> float:
    t = time.perf_counter()
    fn()
    return time.perf_counter() - t


if __name__ == "__main__":  # child process of cold()
    print(json.dumps(first_calls(sys.argv[1:])))
