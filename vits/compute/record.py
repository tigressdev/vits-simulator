"""Runs the reference engine and writes down what the batched studies need.

Nothing is approximated here: covariates, scores, probabilities and balances are read from the
simulation as they happen. The engine is not modified; the decision recorder listens to one
function while its own world runs. Flat arrays travel cheaply between processes.
"""
from __future__ import annotations

import contextlib
from array import array

from .. import vocab as V
from ..behavior import choice, deciding
from ..behavior.utility import COMPANY, PARTS, drive_loadings
from ..content import load
from ..psychology import drives as drive_law, impulses
from ..simulation import clock, engine
from ..simulation.scenario import build
from ..society import politics

DAY = clock.DAY
SEGMENT = impulses.REFRESH
URGES = V.IMPULSES


def people(w) -> list[str]:
    return sorted(w.vits)


# -- urges ----------------------------------------------------------------------------------------
def life(job: dict) -> dict:
    """The path of every Weibull covariate, one value per person, urge and six-hour segment, and when each urge fired."""
    w = build(job["seed"], "deep", trace=0)
    ids, segments = people(w), round(job["days"] * DAY / SEGMENT)
    start, logs, fired = w.time, array("d"), []
    active = [[k in w.vits[i].clocks for k in URGES] for i in ids]
    origin = {(i, k): w.vits[i].clocks[k].origin for i in ids for k in w.vits[i].clocks}
    ages = [[(start - origin[i, k]) if (i, k) in origin else 0 for k in URGES] for i in ids]
    for s in range(segments):
        engine.advance(w, start + s * SEGMENT)
        for a, i in enumerate(ids):
            clocks = w.vits[i].clocks
            for c, k in enumerate(URGES):
                logs.append(clocks[k].log_mult if k in clocks else 0.0)
                if k in clocks and clocks[k].origin != origin[i, k]:
                    origin[i, k] = clocks[k].origin
                    fired.append((a, c, clocks[k].origin - start))
        # an urge cannot fire twice between two refreshes, so looking at every refresh misses nothing
    engine.advance(w, start + segments * SEGMENT - 1)
    for a, i in enumerate(ids):
        for c, k in enumerate(URGES):
            if (i, k) in origin and w.vits[i].clocks[k].origin != origin[i, k]:
                fired.append((a, c, w.vits[i].clocks[k].origin - start))
    return {"seed": job["seed"], "ids": ids, "segments": segments, "logs": logs, "active": active, "ages": ages, "fired": sorted(fired), "problems": engine.problems(w)}


# -- decisions --------------------------------------------------------------------------------------------
@contextlib.contextmanager
def listening(hear):
    """Call ``hear(w, v, m, options, scored, probs, i)`` before each choice is carried out."""
    original = deciding.carry_out

    def heard(w, v, m, options, scored, probs, i, blocked, by):
        if probs:
            hear(w, v, m, options, scored, probs, i)
        original(w, v, m, options, scored, probs, i, blocked, by)
    deciding.carry_out = heard
    try:
        yield
    finally:
        deciding.carry_out = original


def decisions(job: dict) -> dict:
    """Every choice of a stretch of the week: the eighteen parts of every option and the rule that chose."""
    w = build(job["seed"], "deep", trace=0)
    ids = {k: n for n, k in enumerate(people(w))}
    engine.advance(w, w.time + round(job.get("skip", 1.0) * DAY))
    out = {k: array("d") for k in ("parts", "rule", "odds", "loads", "satiation", "crowd")} | {k: array("i") for k in ("sizes", "who", "act", "chosen", "time")}
    deep = job.get("loads", False)

    def hear(w, v, m, options, scored, probs, i):
        strategy, temp, eps, band = choice.settings(w, v)
        out["sizes"].append(len(options))
        out["who"].append(ids[v.id])
        out["chosen"].append(i)
        out["time"].append(w.time)
        out["rule"].extend((temp, eps if strategy == "mista" else 0.0, band))
        out["odds"].extend(probs)
        for o, (_, parts) in zip(options, scored):
            out["parts"].extend(parts)
            out["act"].append(o.a.ix)
        if deep:
            out["satiation"].extend(drive_law.satiation_at(v, w.time, w.p))
            for o in options:
                out["crowd"].append((m.company - 1.0) * COMPANY.get(o.a.group, 0.0) if o.a.social and not o.a.grudge else 0.0)
                row = [0.0] * len(V.DRIVES)
                k = o.scale if o.a.social and not o.a.grudge else 1.0
                for d, x in drive_loadings(v, o):
                    row[d] += x * k
                out["loads"].extend(row)
    with listening(hear):
        engine.advance(w, w.time + round(job["days"] * DAY))
    return {"seed": job["seed"], "days": job["days"], **out, "problems": engine.problems(w)}


# -- the ballot ---------------------------------------------------------------------------------------------
def ballot(job: dict) -> dict:
    """What each adult is likely to do on the morning of the vote, and what then happened."""
    import math
    w = build(job["seed"], job.get("mode", "deep"), trace=0)
    cal = w.content.politics["calendar"]
    engine.advance(w, clock.at(cal["vote_day"], 6) - 1)
    ids = [i for i in people(w) if w.vits[i].politics]
    engine.advance(w, clock.at(cal["vote_day"], 6))  # the morning when each adult decides whether to go
    go, how = array("d"), array("d")
    for i in ids:
        v = w.vits[i]
        go.append(1 / (1 + math.exp(-sum(x for _, x in politics.turnout_terms(w, v)))))
        pref = politics.preference(w, v)
        best = max(x["u"] for x in pref.values())
        raw = [math.exp((pref[o]["u"] - best) / politics.VOTE_NOISE) for o in politics.OPTIONS]
        how.extend(r / sum(raw) for r in raw)
    engine.advance(w, clock.at(cal["vote_day"], cal["vote_close"]) + 1)
    r = w.result_history[0]
    return {"seed": job["seed"], "ids": ids, "go": go, "how": how, "result": politics.OPTIONS.index(r["result"]), "votes": [r["votes"][o] for o in politics.OPTIONS], "voted": [w.vits[i].voted for i in ids], "problems": engine.problems(w)}


# -- money ------------------------------------------------------------------------------------------------------
def cash(job: dict) -> dict:
    """Net daily flow of each household in centavos: cash, purses and debts together."""
    w = build(job["seed"], "deep", trace=0)
    engine.run_days(w, job["days"])
    homes = sorted(w.houses, key=lambda h: w.content.houses[h]["order"])
    net = [[r[1] + r[4] - r[3] for r in w.houses[h].history] for h in homes]
    return {"seed": job["seed"], "homes": homes, "net": net, "days": [r[0] for r in w.houses[homes[0]].history], "problems": engine.problems(w)}


RECORDERS = {f.__name__: f for f in (life, decisions, ballot, cash)}


def record(job: dict) -> dict:
    return RECORDERS[job["what"]]({k: v for k, v in job.items() if k != "what"})


# -- recordings on disk --------------------------------------------------------------------------------------
def fingerprint() -> str:
    """Changes whenever the engine or the authored content changes, so an old recording is never reused."""
    from hashlib import blake2b
    from pathlib import Path
    root, h = Path(__file__).resolve().parents[1], blake2b(digest_size=8)
    for folder in ("simulation", "behavior", "psychology", "biology", "society", "economy", "narrative"):
        for f in sorted((root / folder).glob("*.py")):
            h.update(f.read_bytes())
    for f in ("content.py", "vocab.py", "compute/record.py"):
        h.update((root / f).read_bytes())
    h.update(load().hash.encode())
    return h.hexdigest()


def gather(jobs: list[dict], pool=None, progress=None) -> list[dict]:
    """Recordings for a list of jobs, from the cache of this machine or from the engine."""
    import json
    from hashlib import blake2b

    import numpy as np

    from .backend import CACHE
    folder, mark = CACHE / "records", fingerprint()
    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder / f"{j['what']}-{blake2b((mark + json.dumps(j, sort_keys=True)).encode(), digest_size=8).hexdigest()}.npz" for j in jobs]
    missing = [i for i, p in enumerate(paths) if not p.is_file()]

    def keep(i: int, r: dict) -> None:
        part = paths[i].with_suffix(".part")
        with part.open("wb") as f:
            np.savez(f, meta=np.array(json.dumps({k: v for k, v in r.items() if not isinstance(v, array)})), **{k: np.asarray(v) for k, v in r.items() if isinstance(v, array)})
        part.replace(paths[i])
    if missing:
        todo = [jobs[i] for i in missing]
        for i, r in zip(missing, pool.map(record, todo, progress) if pool else map(record, todo)):
            keep(i, r)
    out = []
    for p in paths:
        with np.load(p, allow_pickle=False) as z:
            out.append(json.loads(str(z["meta"])) | {k: z[k] for k in z.files if k != "meta"})
    return out


__all__ = ["PARTS", "SEGMENT", "URGES", "ballot", "cash", "decisions", "fingerprint", "gather", "life", "people", "record"]
