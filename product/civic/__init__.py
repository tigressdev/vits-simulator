"""Optional political economy of Port-Lune, layered over an unchanged engine.

Each assumption is its own field of ``Model``. ``REFERENCE`` is the first version, kept bit for bit as the point of
comparison; ``BALANCED`` is the alternative reviewed in docs/v05/POLITICAL_MODEL_REVIEW.md. With no model at all the
simulation is exactly the historical one. None of this is an empirically validated model of any real society.

Inspired by Weber's ideal types (traditional, charismatic and legal-rational authority), used here as *reasons to
accept an authority*, never as ideologies. Four things are therefore kept apart, and reported apart:

    ideology       values held by each person; read from the engine, never changed here
    sympathy       the movement somebody would back today
    legitimacy     on which grounds somebody accepts authority
    vote           cast in the engine's own referendum, one person at a time
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from random import Random

from vits import vocab as V
from vits.simulation import clock, engine

COURT, PRIVATE, COUNCIL, NONE = range(4)
ROUTES = ("court", "private", "council")
LEADS = ("vit.otavio", "vit.raul", "vit.davi")
MOVEMENTS = ("Restoration League", "Industrial Liberals", "Communist Circle", "Independent")
AUTHORITY = ("Traditional", "Charismatic", "Legal-rational")
SCENARIOS = {
    "base": ("Original simulation", "No industrial scheme. The families, their debts and the station vote, as they are."),
    "court": ("The royal trust", "Ottavio offers the old court’s seal as collateral. The Varelli works would lease the de Valence warehouses."),
    "private": ("Private industrial expansion", "Rodolfo proposes a second workshop under private ownership. David wants a guarantee for the night shift."),
    "council": ("The workers’ charter", "David calls for elected shop stewards and a share of the order for the neighbourhood."),
}
PLANS = {"court": (1600, 600, 600), "private": (2200, 800, 0), "council": (1800, 1400, 0)}   # cents a day: proceeds, wages, rent
SHARES = (("casa.monteiro", 2), ("casa.prado", 4), ("casa.salles", 4))                       # wages // n
HOUR = 18 * 60
SIGNED = {"otavio": COURT, "raul": PRIVATE, "davi": COUNCIL}
STANCE = (2, 1, 0)                                                                            # movement -> station option of the reference model


@dataclass(frozen=True)
class Model:
    name: str = "reference"
    income: bool = True              # the industrial order pays wages, rent and proceeds
    persuasion: bool = True          # sympathy nudges the preference for the station
    mobilisation: bool = True        # sympathisers of the Circle may take to the streets
    strikes: bool = True             # mobilisation may stop the works
    network: float = .13             # weight of trusted people
    reputation: float = .32          # weight of the leader's standing with this person
    mandate: float = .18             # bonus of whichever route is in force
    inertia: float = .18
    threshold: float = .52           # below it, no movement convinces
    material: str = "household"      # "household": everyone in a house shares the gain in full | "person": earners more than the rest
    strike_rule: str = "threshold"   # "threshold": three active people, charter immune | "chance": grows with numbers, charter included
    vote_link: str = "fixed"         # "fixed": movement -> option | "values": the option closest to one's own values
    legitimacy: str = "raw"          # "raw": largest score | "relative": compared with the rest of the city
    nudge: float = .045
    rent_paid: bool = True           # False: the lease is signed but its rent never reaches the de Valence household
    signature: str = "route"         # whose name is on the scheme: "route" (the movement that proposed it), "otavio", "raul", "davi" or "nobody"


REFERENCE = Model()
BALANCED = Model(name="balanced", mandate=.06, material="person", strike_rule="chance", vote_link="values", legitimacy="relative")
MODELS = {m.name: m for m in (REFERENCE, BALANCED)}


def open_week(w, route: str, model: Model = REFERENCE) -> None:
    if route not in SCENARIOS:
        raise ValueError("unknown scenario")
    if route != "base":
        w.politics["civic"] = {"route": route, "records": [], "support": {}, "active": [], "gross": 0, "pay": 0, "rent": 0} | ({} if model == REFERENCE else {"model": asdict(model)})


def run(w, until: int, advance=engine.advance) -> bool:
    """Advance the engine, settling the order every evening. Returns False when the engine waits for the player.

    ``advance`` is the loop that lets time pass; the player's queue brings its own, made of the same events."""
    s = w.politics.get("civic")
    while s:
        due = len(s["records"]) * clock.DAY + HOUR
        if due > until:
            break
        if not advance(w, due):
            return False
        settle(w, s)
    return advance(w, until)


def _person(w, v, m: Model, s: dict, rent: int) -> dict:
    """What bears on one person today."""
    d, t = v.drives, v.traits
    regime, prop = v.politics["regime"], v.politics["property"]
    justice, tradition = d[V.DRIVE_IX["justice"]], d[V.DRIVE_IX["tradition"]]
    pressure = max(0, 1 - w.ledger.balance(v.house) / 100 / 70)
    gains = [.38 * (v.house == "casa.valenca" and rent > 0), .35 * (v.house == "casa.varela"), .46 * pressure]
    if m.material == "person":       # a household's money reaches its members, but not as if each had earned it
        size = len(w.houses[v.house].residents) or 1
        share = .45 + .55 * (1.0 if v.job else 1 / size)
        gains = [g * share for g in gains]
    return {"values": [-regime + .3 * tradition, -prop + .3 * d[V.DRIVE_IX["wealth"]], prop + .35 * justice], "gains": gains, "pressure": pressure, "justice": justice,
            "tradition": tradition + .3 * max(0, -regime), "rules": t[V.TRAIT_IX["conscientiousness"]] + .25 * justice}


def settle(w, s: dict) -> None:
    m = Model(**s["model"]) if "model" in s else REFERENCE
    n, route, ledger = len(s["records"]) + 1, s["route"], w.ledger
    seed = w.origin["seed"]
    here = ROUTES.index(route) if m.signature == "route" else SIGNED.get(m.signature, NONE)
    gross, wage, rent = PLANS[route] if m.income else (0, 0, 0)
    if not m.rent_paid:
        rent = 0
    strike = False
    if m.strikes and m.strike_rule == "threshold":
        strike = len(s["active"]) >= 3 and route != "council"
    elif m.strikes and s["active"]:          # no threshold and no immunity: a charter only makes stopping less likely
        strike = Random(f"civic-strike-{seed}-{n}").random() < min(.85, .11 * len(s["active"])) * (.45 if route == "council" else 1.0)
    if strike:
        gross //= 2
    if gross:
        ledger.post(w.time, "ext.export", "inst.varela", gross, "export")
        if rent:
            ledger.post(w.time, "inst.varela", "casa.valenca", rent, "lease")
        for house, part in SHARES:
            ledger.post(w.time, "inst.varela", house, wage // part, "contract")
    s["gross"] += gross
    s["pay"] += wage
    s["rent"] += rent
    prev, new, active, counts, grounds = s["support"], {}, [], [0] * 4, {}
    for k, v in sorted(w.vits.items()):
        if not v.adult or not v.politics:
            continue
        rng = Random(f"civic-{seed}-{n}-{k}")
        x = _person(w, v, m, s, rent)
        peers = [0.0] * 3
        for other, r in sorted(v.rel.items()):
            i = prev.get(other, NONE)
            if i < 3:
                peers[i] += max(0, r[V.TRUST]) * r[V.FAMILIARITY]
        charisma, scores = 0, []
        for i, leader in enumerate(LEADS):
            r = v.rel.get(leader, [0] * 7)
            voice = w.vits[leader].traits[V.TRAIT_IX["assertiveness"]]
            standing = voice * (r[V.RESPECT] + r[V.ADMIRATION] + r[V.TRUST]) / 3
            charisma = max(charisma, standing + .2 * voice)
            authority = .13 * x["tradition"] * (i == 0) + .12 * x["rules"] * (i == here)
            scores.append(authority + x["values"][i] + x["gains"][i] + m.reputation * standing + m.network * min(peers[i], 3) + m.mandate * (i == here) + m.inertia * (prev.get(k) == i) + rng.uniform(-.27, .27))
        grounds[k] = (x["tradition"], charisma, x["rules"])
        i = max(range(3), key=scores.__getitem__)
        if scores[i] < m.threshold:
            i = NONE
        new[k] = i
        counts[i] += 1
        if i == COUNCIL and rng.random() < (.03 + .2 * x["pressure"] + .15 * x["justice"] + .14 * v.politics["engagement"] + .14 * (route != "council") + .15 * (k in s["active"])) and m.mobilisation:
            active.append(k)
        if i != NONE and not v.voted and m.persuasion:
            if m.vote_link == "fixed":
                pos = STANCE[i]
            else:                    # a movement can only strengthen an option its supporter could already defend
                likes = (v.politics["property"], -v.politics["property"], .15)
                pos = max(range(3), key=lambda j: likes[j] + .25 * (STANCE[i] == j))
            v.stance[pos] = min(1.2, v.stance[pos] + m.nudge)
    s.update(active=active, support=new)
    record = {"day": n, "authority": authority_of(grounds, m.legitimacy), "counts": counts, "active": len(active), "strike": strike, "output": gross / 100}
    s["records"].append(record)


def authority_of(grounds: dict[str, tuple], how: str) -> list[int]:
    """People by the ground on which they accept authority."""
    out = [0] * 3
    if how == "relative":            # the three scores live on different scales: compare each with the city's own spread
        rows = list(grounds.values())
        mean = [sum(r[i] for r in rows) / len(rows) for i in range(3)]
        sd = [max(1e-9, (sum((r[i] - mean[i]) ** 2 for r in rows) / len(rows)) ** .5) for i in range(3)]
        grounds = {k: tuple((r[i] - mean[i]) / sd[i] for i in range(3)) for k, r in grounds.items()}
    for r in grounds.values():
        out[max(range(3), key=r.__getitem__)] += 1
    return out


def report(w) -> dict | None:
    """Aggregates only. Who supports what is private and belongs to the Author Lab."""
    s = w.politics.get("civic")
    if not s:
        return None
    title, story = SCENARIOS[s["route"]]
    return {"route": s["route"], "title": title, "story": story, "model": s.get("model", {}).get("name", "reference"), "movements": list(MOVEMENTS), "authority": list(AUTHORITY),
            "history": s["records"], "output": s["gross"] / 100, "pay": s["pay"] / 100, "rent": s["rent"] / 100}


__all__ = ["AUTHORITY", "BALANCED", "MODELS", "MOVEMENTS", "Model", "REFERENCE", "SCENARIOS", "open_week", "replace", "report", "run", "settle"]
