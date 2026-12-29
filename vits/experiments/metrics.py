"""What a run is measured by. Every function reads a finished world and returns plain numbers.

Behaviour is described by *what people did* (completed activities), never by the attributes
that were supposed to cause it, so a metric cannot confirm personality by construction.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..economy import household, market
from ..psychology import memory
from ..simulation.world import new_stats

BODY = ("rotina", "descanso", "história")  # groups dictated by the body or by the calendar
HELP = ("ajudar", "ensinar", "cozinhar", "mutirao", "turno_estacao", "presentear", "cuidar_da_casa")


def restart(w) -> None:
    """Zero the counters so that a branch is measured from its own start. Projects already used are kept."""
    from ..biology.body import settle
    for v in w.vits.values():
        settle(v, w.time, w.p)  # what was lived before belongs to the previous period
        keep = v.stats["projects"]
        v.stats = new_stats()
        v.stats["projects"] = keep


def actions_of(w) -> list[str]:
    """Free activities, in a fixed order: the axes of a behavioural profile."""
    return [a.id for a in w.content.action_list if a.group not in BODY and a.id not in ("trabalhar", "escola", "a_toa", "votar", "assembleia", "ritual", "compromisso")]


def profile(w, v, axes=None) -> list[float]:
    """Share of each kind of free activity among all the free activities of one person."""
    axes = axes or actions_of(w)
    n = [v.stats["n"].get(a, 0) for a in axes]
    total = sum(n)
    return [x / total for x in n] if total else [0.0] * len(axes)


def shannon(p) -> float:
    return -math.fsum(x * math.log(x) for x in p if x > 0)


def js_distance(p, q) -> float:
    """Jensen-Shannon distance, 0 (identical) to 1 (disjoint). Square root of the divergence in bits."""
    total = 0.0
    for a, b in zip(p, q):
        m = 0.5 * (a + b)
        if a > 0:
            total += 0.5 * a * math.log2(a / m)
        if b > 0:
            total += 0.5 * b * math.log2(b / m)
    return math.sqrt(max(0.0, total))


def gini(values) -> float:
    xs = sorted(max(0.0, float(x)) for x in values)
    total = sum(xs)
    if not xs or total <= 0:
        return 0.0
    n = len(xs)
    return (2 * sum((i + 1) * x for i, x in enumerate(xs)) - (n + 1) * total) / (n * total)


def mean(xs) -> float:
    xs = list(xs)
    return math.fsum(xs) / len(xs) if xs else 0.0


def person(w, v) -> dict:
    """Numbers about one person over the measured period."""
    s, h = v.stats, max(1, v.stats["clock"])
    days = h / 1440
    n = max(1, s["decisions"])
    nights = s["nights"]
    return {"needs": [round(x / h, 3) for x in s["need"]], "low": [round(x / h, 5) for x in s["low"]], "decisions": round(s["decisions"] / days, 3), "entropy": round(s["entropy"] / n, 4),
            "best": round(s["best"] / n, 4), "same": round(s["same"] / n, 4), "profile": [round(x, 5) for x in profile(w, v)], "minutes": {k: round(x / days, 1) for k, x in s["min"].items()},
            "help": round(sum(s["n"].get(a, 0) for a in HELP) / days, 3), "sleep_h": round(s["sleep"] / 60 / days, 3), "sleep_q": round(mean(x[3] for x in nights), 4), "wake_energy": round(mean(x[2] for x in nights), 2),
            "woken": s["woken"], "earned": s["earned"], "wealth": market.wealth(w, v), "met": round(s["met"] / days, 3), "asked": s["asked"], "accepted": s["accepted"], "accidents": s["accidents"], "collapses": s["collapses"],
            "drift": round(mean(abs(a - b) for a, b in zip(v.traits, v.traits0)), 5), "drive_drift": round(mean(abs(a - b) for a, b in zip(v.drives, v.drives0)), 5), "memories": len(v.memories),
            "voted": v.voted, "variety": round(math.exp(shannon(profile(w, v))), 3)}


def city(w, people: dict | None = None) -> dict:
    """Numbers about the whole city over the measured period."""
    people = people or {k: person(w, v) for k, v in w.vits.items()}
    ps = list(people.values())
    homes = {h.id: w.ledger.balance(h.id) + sum(market.wealth(w, w.vits[x]) for x in h.members) - household.owed(w, h.id) for h in w.houses.values()}
    bonds = [r for v in w.vits.values() for r in v.rel.values()]
    asked, accepted = sum(p["asked"] for p in ps), sum(p["accepted"] for p in ps)
    votes = [r for r in w.result_history]
    lived = [sum(1 for m in v.memories if m["src"] != "autoral") for v in w.vits.values()]
    day = w.time // 1440 + 1
    return {
        "needs": [round(mean(p["needs"][i] for p in ps), 3) for i in range(6)], "low": round(mean(mean(p["low"]) for p in ps), 5), "need_mean": round(mean(mean(p["needs"]) for p in ps), 3),
        "decisions": round(mean(p["decisions"] for p in ps), 3), "entropy": round(mean(p["entropy"] for p in ps), 4), "best": round(mean(p["best"] for p in ps), 4), "same": round(mean(p["same"] for p in ps), 4),
        "variety": round(mean(p["variety"] for p in ps), 3), "between": round(between(ps), 4), "met": round(mean(p["met"] for p in ps), 3), "accepted": round(accepted / asked, 4) if asked else 0.0,
        "help": round(mean(p["help"] for p in ps), 4), "sleep_h": round(mean(p["sleep_h"] for p in ps), 3), "accidents": sum(p["accidents"] for p in ps), "collapses": sum(p["collapses"] for p in ps),
        "wealth": homes, "gini_cash": round(gini([w.ledger.balance(h.id) + sum(w.ledger.balance(x) for x in h.members) for h in w.houses.values()]), 4),
        "gini_people": round(gini([p["wealth"] for v, p in zip(w.vits.values(), ps) if v.adult]), 4), "debt": sum(d["amount"] for d in w.debts), "money": sum(b for a, b in w.ledger.balances.items() if not a.startswith("ext.")),
        "resentful": round(mean(1.0 if r[V.RESENTMENT] > 0.3 else 0.0 for r in bonds), 4), "affection": round(mean(r[V.AFFECTION] for r in bonds), 4), "trust": round(mean(r[V.TRUST] for r in bonds), 4), "bonds": len(bonds),
        "memories": round(mean(lived), 3), "salient": round(mean(sum(memory.salience(m, day, w.p) > 0.4 for m in v.memories) for v in w.vits.values()), 3), "drift": round(mean(p["drift"] for p in ps), 5),
        "result": votes[0]["result"] if votes else "", "votes": votes[0]["votes"] if votes else {}, "turnout": votes[0]["turnout"] if votes else 0.0, "rounds": len(votes), "repair": w.city["repair"], "crack": w.city["crack"],
        "scenes": sum(st["runs"] for st in w.scenes.values()), "events": w.agenda.processed, "secrets_out": len(w.public),
    }


def between(ps) -> float:
    """Mean behavioural distance between two different people of the same run."""
    ps = [p for p in ps if sum(p["profile"]) > 0]
    total = n = 0.0
    for i, a in enumerate(ps):
        for b in ps[i + 1:]:
            total += js_distance(a["profile"], b["profile"])
            n += 1
    return total / n if n else 0.0


def report(w) -> dict:
    people = {k: person(w, v) for k, v in w.vits.items()}
    return {"seed": w.seed, "mode": w.mode, "time": w.time, "city": city(w, people), "people": people}


def probe(w) -> dict:
    """Which reasons are decisive right now: for every awake person, does removing one reason change the best option?

    Reading only. Returns how many choices were examined, and how many change for each component.
    """
    from copy import copy
    from ..behavior import deciding
    from ..behavior.utility import PARTS
    from ..biology.body import settle
    flips, seen = dict.fromkeys(PARTS, 0), 0
    for v in w.vits.values():
        if v.asleep or not v.place or v.act is not None and w.acts[v.act].phase != "act":
            continue
        ghost = copy(v)
        ghost.stats = {**v.stats, "need": list(v.stats["need"]), "low": list(v.stats["low"])}
        settle(ghost, w.time, w.p)
        _, options, scored, _ = deciding.survey(w, ghost)
        if len(options) < 2:
            continue
        seen += 1
        totals = [sum(parts) for _, parts in scored]
        best = max(range(len(totals)), key=totals.__getitem__)
        for i, name in enumerate(PARTS):
            without = [t - parts[i] for t, (_, parts) in zip(totals, scored)]
            flips[name] += max(range(len(without)), key=without.__getitem__) != best
    return {"n": seen, "flips": flips}
