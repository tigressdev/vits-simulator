"""The same results, one world at a time, computed by the engine's own functions in pure Python.

This is the scientific reference. It imports nothing outside the standard library and decides
what the batched kernels must reproduce. Slow on purpose: clarity and shared code come first.
"""
from __future__ import annotations

import math

from ..behavior import choice
from ..biology import genetics
from ..psychology.impulses import REFRESH, SHAPE
from ..simulation.distributions import categorical
from ..simulation.hazard import HazardClock
from ..simulation.rng import RngHub
from ..society import cooperation as coop

DAWN = 1440


def urges(world: dict, seed: int, names: list[str], kinds, scales, start: int, limit_law) -> dict:
    """One world of kernels.urges, with one HazardClock per person and urge."""
    rng, count, first, hazard = RngHub(seed), [], [], []
    for c, (who, kind) in enumerate((n, k) for n in names for k in kinds):
        logs, k = world["logs"][c], c % len(kinds)
        rng.day = start // DAWN + 1
        entity = f"{who}/{kind}"
        clock = HazardClock(SHAPE, scales[k], start - world["ages"][c], limit_law.ppf(rng.uniform("social.limiar", entity)))
        clock.updated = start
        n, when = 0, -1
        for s, m in enumerate(logs):
            t = start + s * REFRESH
            clock.set_context(t, m)
            due = max(clock.fires_at(), t)
            if world["active"][c] and due < t + REFRESH and clock.ready(due):
                rng.day = due // DAWN + 1
                clock.renew(due, limit_law.ppf(rng.uniform("social.limiar", entity)))
                n += 1
                when = due - start if when < 0 else when
        clock.accumulate(start + len(logs) * REFRESH)
        count.append(n)
        first.append(when)
        hazard.append(clock.accumulated)
    return {"count": count, "first": first, "hazard": hazard}


def roof(game, policies, person: list[dict], seed: int, rounds: int) -> dict:
    r = coop.play(game, [coop.Neighbour(p, x) for p, x in zip(policies, person)], rounds, RngHub(seed))
    return {"cooperation": r["cooperation"], "final": sum(r["states"][-10:]) / 10, "payoff": sum(r["payoff"]) / game.n, "states": r["states"]}


def ballots(go, how, seed: int, names: list[str], count: int) -> dict:
    """Elections one voter at a time. ``how`` is a list of three probabilities per adult."""
    rng = RngHub(seed)
    wins, free, votes_sum, moved = [0, 0, 0], [0, 0, 0], [0, 0, 0], 0

    def winner(votes):
        top = max(votes)
        return votes.index(top) if top > 0 and votes.count(top) == 1 else 2
    for d in range(count):
        rng.day = d + 1
        votes, everybody = [0, 0, 0], [0, 0, 0]
        for i, p, q in zip(names, go, how):
            goes = rng.uniform("cedula", i) < p
            o = categorical(rng.uniform("cedula", i), q)
            everybody[o] += 1
            votes[o] += goes
        a, z = winner(votes), winner(everybody)
        wins[a] += 1
        free[z] += 1
        moved += a != z
        votes_sum = [x + y for x, y in zip(votes_sum, votes)]
    return {"wins": [x / count for x in wins], "wins_if_all_voted": [x / count for x in free], "turnout": sum(votes_sum) / count, "votes": [x / count for x in votes_sum], "changed": moved / count}


LINES = ("a", "b", "filho", "irmao", "gente", "ordem", "sozinho", "ausente", "segregacao")  # streams of one lineage experiment


def heredity(seed: int, families: int, generations: int, single: float = 0.3) -> dict:
    rng = RngHub(seed)

    def series(what: str, day: int) -> list[float]:
        rng.day = day
        return [rng.uniform("linhagem", what) for _ in range(families)]
    founder, child = genetics.founder_latent, genetics.child_latent
    a, b = [founder(u) for u in series("a", 1)], [founder(u) for u in series("b", 1)]
    mid = [(x + y) / 2 for x, y in zip(a, b)]
    first = [child([x, y], u, 0.5) for x, y, u in zip(a, b, series("filho", 1))]
    second = [child([x, y], u, 0.5) for x, y, u in zip(a, b, series("irmao", 1))]
    from ..experiments.stats import pearson, slope
    out = {"slope": slope(mid, first), "parent_child": pearson(mid, first), "siblings": pearson(first, second), "apart": math.fsum(abs(x - y) for x, y in zip(first, second)) / families}
    people, variance = [founder(u) for u in series("gente", 1)], []
    for g in range(generations + 1):
        m = math.fsum(people) / families
        variance.append(math.fsum((x - m) ** 2 for x in people) / families)
        if g == generations:
            break
        key, alone, missing, own = (series(k, g + 2) for k in ("ordem", "sozinho", "ausente", "segregacao"))
        mother = [people[i] for i in sorted(range(families), key=key.__getitem__)]
        people = [child([mother[i]] if alone[i] < single else [mother[i], mother[(i + 1) % families]], own[i], missing[i]) for i in range(families)]
    return out | {"variance": variance}


def population(content, copula, seed: int, names: list[str]) -> dict:
    from ..psychology import traits as T
    rng = RngHub(seed)
    rng.day = 1
    people = [T.synthetic_traits(rng, content, i, copula) for i in names]
    return {"traits": people, "drives": [T.synthetic_drives(rng, content, i, t, False) for i, t in zip(names, people)]}


def rescored(decisions: list[dict], kinds: int, group: list[int], weights: list[float], limit: float) -> dict:
    """One variant of the weights over every recorded decision."""
    share, entropy, moved = [0.0] * kinds, 0.0, 0.0
    for d in decisions:
        scores = [max(-limit, min(limit, math.fsum(w * x for w, x in zip(weights, row)))) for row in d["parts"]]
        temp, eps, band = d["rule"]
        p = choice.probabilities(scores, "mista", temp, eps, band)
        for q, a in zip(p, d["act"]):
            share[group[a]] += q
        entropy -= math.fsum(q * math.log(q) for q in p if q > 0)
        moved += 0.5 * math.fsum(abs(x - y) for x, y in zip(p, d["p"]))
    n = len(decisions)
    return {"kinds": [x / n for x in share], "entropy": entropy / n, "moved": moved / n}


def recast(decisions: list[dict], cast: list[dict], contrast: float, relief: float, scale: float, limit: float) -> list[list[list[float]]]:
    """Probabilities [decision][person][option] when each person of the cast faces the same situation."""
    out = []
    for d in decisions:
        rows = []
        for c in cast:
            raw = [(w * (1.0 - relief * s)) ** contrast for w, s in zip(c["weights"], d["satiation"])]
            k = scale / sum(raw)
            scores = []
            for a, rest, crowd, bond, load in zip(d["act"], d["rest"], d["crowd"], d["bonds"], d["loads"]):
                pull = sum(x * k * r for x, r in zip(load, raw))
                scores.append(max(-limit, min(limit, rest + pull + c["affinity"][a] + crowd * max(0.0, pull + bond))))
            rows.append(choice.probabilities(scores, "mista", c["temperature"], c["explore"], d["rule"][2]))
        out.append(rows)
    return out


def distances(probabilities) -> list[list[float]]:
    from ..experiments.metrics import js_distance
    n, people = len(probabilities), len(probabilities[0])
    return [[math.fsum(js_distance(d[i], d[j]) for d in probabilities) / n for j in range(people)] for i in range(people)]


def savings(weeks: list[list[list[int]]], bills: list[float], seed: int, names: list[str], horizon: int) -> list[list[int]]:
    rng, out = RngHub(seed), []
    for blocks, house in zip(weeks, names):
        path, total = [], 0
        for w in range(horizon):
            rng.day = w + 1
            for flow in blocks[min(int(rng.uniform("caixa", house) * len(blocks)), len(blocks) - 1)]:
                total += flow
                path.append(total)
        out.append([next((d for d, x in enumerate(path, 1) if x >= b), 7 * horizon + 1) for b in bills])
    return out
