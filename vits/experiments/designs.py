"""Workers of the experiments: one job in, one dictionary of measurements out.

Top-level functions, so they can run in other processes. Each job names its worker (``do``) and
carries its seed. Arms that share a seed also share every random stream that the treatment does
not touch, which is what makes paired differences precise.
"""
from __future__ import annotations

import copy
import random
import statistics

from .. import vocab as V
from ..biology import genetics
from ..content import cents, load
from ..economy import household, market
from ..simulation import clock, engine, snapshot
from ..simulation.rng import RngHub
from ..simulation.scenario import build, content_for
from ..society import cooperation as coop, politics
from . import metrics

DAY = clock.DAY


def transplant(w, slot: str, donor: str) -> None:
    """Give the temperament and the motivations of one person to the life of another.

    House, job, body, bonds, memories, faith and political attitudes stay with the slot. Authored
    wants and milestones name specific people, so they are removed from every arm.
    """
    v, d = w.vits[slot], w.content.vits[donor]
    v.traits = [float(d["traits"][k]) for k in V.TRAITS]
    v.drives = [float(d["drives"].get(k, 0.12)) for k in V.DRIVES]
    v.traits0, v.drives0 = list(v.traits), list(v.drives)
    v.self_image = [float(d["self_image"][k]) for k in V.IMAGE]
    v.fears = [dict(f) for f in d["fear"]]
    v.wants, v.milestones = [], []


def cross(job: dict) -> dict:
    """EXP-01 and EXP-02: one personality living one life."""
    w = build(job["seed"], "deep", tweak=lambda w: transplant(w, job["slot"], job["donor"]), trace=0)
    engine.run_days(w, job["days"])
    p = metrics.person(w, w.vits[job["slot"]])
    m = p["minutes"]
    return {"profile": p["profile"], "minutes": m, "people": sum(m.get(k, 0) for k in ("social", "cuidado", "romance", "conflito")), "making": m.get("criação", 0) + m.get("lazer", 0),
            "income": p["earned"] / 100 / job["days"], "needs": metrics.mean(p["needs"]), "entropy": p["entropy"], "problems": engine.problems(w)}


def remembering(job: dict) -> dict:
    """EXP-03: with and without episodic memory. Also asks which reasons decide."""
    w = build(job["seed"], "deep", switches=None if job["memory"] else {"memory": False}, trace=0)
    end, flips, seen = w.time + round(job["days"] * DAY), {}, 0
    while w.time < end:
        engine.advance(w, min(end, w.time + 180))
        if job["memory"]:
            got = metrics.probe(w)
            seen += got["n"]
            for k, n in got["flips"].items():
                flips[k] = flips.get(k, 0) + n
    window = 5 * DAY
    met = [e for e in w.chronicle if e["kind"] == "encontro"]
    back = {"bom": [0, 0], "ruim": [0, 0]}
    for i, e in enumerate(met):
        if e["t"] > w.time - window:
            continue
        for me, q in e["detail"]["q"].items():
            kind = "bom" if q >= 0.35 else "ruim" if q <= -0.25 else ""
            if not kind:
                continue
            other = next(x for x in e["vits"] if x != me)
            back[kind][1] += 1
            back[kind][0] += any(x["vits"][0] == me and other in x["vits"] for x in _until(met, i + 1, e["t"] + window))
    return {"city": metrics.city(w), "back": {k: a / n if n else None for k, (a, n) in back.items()}, "pairs": {k: n for k, (_, n) in back.items()}, "flips": {k: n / max(1, seen) for k, n in flips.items()},
            "examined": seen, "problems": engine.problems(w)}


def _until(events: list, start: int, limit: int):
    for e in events[start:]:
        if e["t"] > limit:
            return
        yield e


def depth(job: dict) -> dict:
    """EXP-04: the same city in one of the two modes."""
    import time
    w = build(job["seed"], job["mode"], trace=0)
    t0 = time.perf_counter()
    engine.run_days(w, job["days"])
    spent = time.perf_counter() - t0
    r = metrics.report(w)
    return {"city": r["city"], "profiles": {k: p["profile"] for k, p in r["people"].items()}, "ms_day": 1000 * spent / job["days"], "bytes": len(snapshot.to_json(w).encode("utf8")), "problems": engine.problems(w)}


def lineage(job: dict) -> dict:
    """EXP-05, first part: families without simulation, to check the inheritance rule itself."""
    rnd = random.Random(job["seed"])
    u = lambda: min(1 - 1e-12, max(1e-12, rnd.random()))  # noqa: E731
    n = job["families"]
    mid, first, second = [], [], []
    for _ in range(n):
        a, b = genetics.founder_latent(u()), genetics.founder_latent(u())
        mid.append((a + b) / 2)
        first.append(genetics.child_latent([a, b], u(), u()))
        second.append(genetics.child_latent([a, b], u(), u()))
    people, spread = [genetics.founder_latent(u()) for _ in range(n)], []
    for _ in range(9):
        spread.append(statistics.pvariance(people))
        rnd.shuffle(people)
        people = [genetics.child_latent([people[i], people[(i + 1) % n]] if rnd.random() < 0.7 else [people[i]], u(), u()) for i in range(n)]
    from .stats import pearson, slope
    return {"slope": slope(mid, first), "parent_child": pearson(mid, first), "siblings": pearson(first, second), "apart": metrics.mean(abs(a - b) for a, b in zip(first, second)), "variance": spread}


PATHS = (("noise_sensitivity", "woken", "Sono leve e noites interrompidas"), ("sleep_recovery", "sleep_h", "Recuperação e horas de sono"), ("appetite", "meals", "Apetite e refeições"),
         ("activity", "washes", "Atividade e banhos"))


def heirs(job: dict) -> dict:
    """EXP-05, second part: do inherited bodies show in behaviour, and how loosely?"""
    from .stats import pearson
    w = build(job["seed"], "deep", f"sintetica:{job['people']}/{job['seed']}", trace=0)
    engine.run_days(w, job["days"])
    eat = ("comer_em_casa", "lanchar", "comer_fora", "refeicao_comunitaria", "almoco_no_trabalho", "refeicao_em_familia")

    def seen(v):
        s, days = v.stats, v.stats["clock"] / DAY
        return {"woken": s["woken"] / days, "sleep_h": s["sleep"] / 60 / days, "meals": sum(s["n"].get(k, 0) for k in eat) / days, "washes": s["n"].get("tomar_banho", 0) / days}
    lived = {k: seen(v) for k, v in w.vits.items()}
    out = {}
    for body, act, _ in PATHS:
        i = V.BODY_IX[body]
        out[body] = pearson([v.body[i] for v in w.vits.values()], [lived[k][act] for k in w.vits])
        kids = [(v, [w.vits[p] for p in v.parents]) for v in w.vits.values() if v.parents]
        out[f"{body}>family"] = pearson([metrics.mean(p.body[i] for p in ps) for _, ps in kids], [v.body[i] for v, _ in kids])
        out[f"{act}>family"] = pearson([metrics.mean(lived[p.id][act] for p in ps) for _, ps in kids], [lived[v.id][act] for v, _ in kids])
    return {"r": out, "kids": sum(bool(v.parents) for v in w.vits.values()), "problems": engine.problems(w)}


def roof(job: dict) -> dict:
    """EXP-06: many repetitions of one configuration of the roof game."""
    g = coop.RoofGame(cost=job["cost"])
    base = build(0, "deep", trace=0) if job.get("cast") else None
    adults = [v for v in base.vits.values() if v.adult] if base else []
    rates, states, final, pay = [], None, [], []
    for s in range(job["seeds"]):
        rnd = random.Random(1000 + s)
        if base:
            players = [coop.Neighbour("personalidade", coop.neighbour_from(v, base)) for v in rnd.sample(adults, g.n)]
        else:
            players = [coop.Neighbour(p, {"trust": 0.3 + 0.5 * rnd.random(), "cooperation": 0.3 + 0.5 * rnd.random(), "security": 0.2 + 0.6 * rnd.random(), "reputation_care": rnd.random(), "threshold": 0.3 + 0.3 * rnd.random()})
                       for p in job["policies"]]
        r = coop.play(g, players, job["rounds"], RngHub(s))
        rates.append(r["cooperation"])
        final.append(metrics.mean(r["states"][-10:]))
        pay.append(metrics.mean(r["payoff"]))
        states = r["states"] if states is None else [a + b for a, b in zip(states, r["states"])]
    return {"rates": rates, "states": [x / job["seeds"] for x in states], "final": final, "pay": pay}


def ballot(job: dict) -> dict:
    """EXP-07: the campaign and the first vote on the station."""
    w = build(job["seed"], job["mode"], switches=job.get("switches"), trace=0)
    engine.advance(w, clock.at(7, 8))
    wish = politics.poll(w)
    engine.advance(w, clock.at(7, 17.2))
    p = w.result_history[0]
    top = sorted(wish.values(), reverse=True)
    lead = max(wish, key=lambda k: (wish[k], k))
    talks = [a["present"] for a in w.politics["assemblies"]]
    return {"result": p["result"], "votes": p["votes"], "turnout": p["turnout"], "wish": wish, "everybody": "adiamento" if top[0] == top[1] else lead, "voted": {v.id: v.voted for v in w.vits.values() if v.politics},
            "assembly": metrics.mean(talks), "margin": p["votes"]["cooperativa"] - p["votes"]["concessao"], "problems": engine.problems(w)}


def blow(job: dict) -> dict:
    """EXP-08: the same unexpected bill arrives at one household. Followed for four weeks."""
    w = build(job["seed"], "deep", trace=0)
    engine.advance(w, clock.at(3, 12))
    if job["house"]:
        household.bill(w, w.houses[job["house"]], "ext.servicos", cents(job["bill"]), "imprevistos", "a parede que caiu", 6)
    before = {h: 0 for h in w.houses}
    metrics.restart(w)
    engine.run_days(w, job["days"])
    out = {}
    for h in w.houses.values():
        rows = [r for r in h.history if r[0] > 3]
        out[h.id] = {"debt_days": sum(r[3] > 0 for r in rows), "debt": [r[3] / 100 for r in rows], "cash": [r[1] / 100 for r in rows], "needs": metrics.mean(metrics.mean(metrics.person(w, w.vits[x])["needs"]) for x in h.members),
                     "safety": metrics.mean(_safety(w, w.vits[x]) for x in h.members), "aid": w.ledger.totals.get(h.id, {}).get("ajuda mútua", 0) / 100, "purses": rows[-1][4] / 100 if rows else 0,
                     "lessons": [x[1] for m in h.members for x in w.vits[m].stats["lessons"]]}
    return {"houses": out, "start": before, "problems": engine.problems(w)}


def _safety(w, v) -> float:
    from ..psychology import emotions
    return emotions.at(v, w.time)[9] - v._cache.baseline[9]


def fortunes(job: dict) -> dict:
    """EXP-08, second part: inequality and mobility in a generated city."""
    from .stats import spearman
    w = build(job["seed"], "deep", f"sintetica:{job['people']}/{job['seed']}", trace=0)

    def wealth():
        return {h.id: max(0, w.ledger.balance(h.id) + sum(market.wealth(w, w.vits[x]) for x in h.members)) for h in w.houses.values()}
    start = wealth()
    path = [metrics.gini(start.values())]
    for _ in range(job["days"] // 5):
        engine.run_days(w, 5)
        path.append(metrics.gini(wealth().values()))
    end = wealth()
    ids = list(start)
    return {"gini": path, "rank": spearman([start[i] for i in ids], [end[i] for i in ids]), "owing": sum(household.owed(w, h) > 0 for h in ids) / len(ids), "problems": engine.problems(w)}


def nights(job: dict) -> dict:
    """EXP-09: one bed, one body and one street, everything else equal."""
    c = copy.copy(load())
    c.places = {k: dict(p) for k, p in c.places.items()}
    vid = job["vit"]
    home = c.vits[vid]["house"]
    c.places[home]["noise"] = job["noise"]

    def tweak(w):
        v, house = w.vits[vid], w.houses[home]
        v.body[0] = job["sensitivity"]
        mine = household.add_thing(w, house, job["bed"], 0.1, owner=vid)  # everybody else keeps their own bed
        house.beds[vid] = mine.id
    w = build(job["seed"], "deep", content=c, tweak=tweak, trace=0)
    engine.run_days(w, job["days"])
    v = w.vits[vid]
    p = metrics.person(w, v)
    awake = p["minutes"]
    return {"quality": p["sleep_q"], "hours": p["sleep_h"], "woken": p["woken"] / job["days"], "energy": p["wake_energy"], "free": sum(awake.get(k, 0) for k in ("lazer", "criação", "social", "cuidado", "cívico", "espírito", "romance")) / 60,
            "mean_energy": p["needs"][1], "stress": _stress(w, v), "problems": engine.problems(w)}


def _stress(w, v) -> float:
    from ..psychology import emotions
    return emotions.at(v, w.time)[3]


def seasons(job: dict) -> dict:
    """EXP-10: half a year in windows of thirty days."""
    import time
    w = build(job["seed"], "deep", trace=0)
    out = []
    for k in range(job["windows"]):
        metrics.restart(w)
        e0, t0 = w.agenda.processed, time.perf_counter()
        engine.run_days(w, 30)
        c = metrics.city(w)
        out.append({k2: c[k2] for k2 in ("need_mean", "low", "entropy", "between", "same", "variety", "resentful", "affection", "trust", "money", "gini_cash", "memories", "drift", "met", "collapses", "debt", "bonds")}
                   | {"events": (w.agenda.processed - e0) / 30, "ms": 1000 * (time.perf_counter() - t0) / 30, "bytes": len(snapshot.to_json(w).encode("utf8")), "chronicle": len(w.chronicle)})
    return {"windows": out, "problems": engine.problems(w), "result": w.result_history[0]["result"], "repair": w.city["repair"], "solvent": min(w.ledger.balance(i) for i in content_for("porto_da_lua").institutions)}


def morris(job: dict) -> dict:
    """Sensitivity: one point of a Morris trajectory (all parameters set, one seed)."""
    w = build(job["seed"], "deep", overrides=job["params"], trace=0)
    engine.run_days(w, job["days"])
    c = metrics.city(w)
    wish = c["votes"]
    return {"need_mean": c["need_mean"], "entropy": c["entropy"], "between": c["between"], "met": c["met"], "resentful": c["resentful"], "turnout": c["turnout"],
            "margin": wish.get("cooperativa", 0) - wish.get("concessao", 0), "debt": c["debt"] / 100, "problems": engine.problems(w)}


def record(job: dict) -> dict:
    """EXP-11 to EXP-16: the engine writes down situations that the batched kernels will repeat."""
    from ..compute.record import record as write_down
    return write_down(job)


WORK = {f.__name__: f for f in (cross, remembering, depth, lineage, heirs, roof, ballot, blow, fortunes, nights, seasons, morris, record)}


def work(job: dict) -> dict:
    """Run one job in whatever process receives it."""
    return WORK[job["do"]]({k: v for k, v in job.items() if k != "do"})
