"""Gatherings in practice, communities of faith and secular circles.

The engine reads only structural features of a community (secular, hierarchy, openness,
mutual aid, calendar). Its name is a label: swapping two names must not change anything, and
a test checks exactly that. Affiliation, conviction, practice, deference to authority and
tolerance are separate dimensions of each person.
"""
from __future__ import annotations

from ..content import cents
from ..psychology import drives, emotions
from ..simulation import clock
from ..vocab import AFFECTION, FAMILIARITY, TRUST, clamp
from . import relations, schedule


# -- shared machinery -------------------------------------------------------------------------
def join(w, v, gid: str, info: dict) -> str | None:
    """Arrival at a gathering. Returns a reason when it is no longer possible to join."""
    g = w.gatherings.get(gid)
    if g is None or g["state"] in ("fim", "cancelado") or w.time >= g["end"] - 5:
        return "já acabou"
    if v.id not in g["present"]:
        g["present"].append(v.id)
    info["arrived"] = w.time
    return None


def open_gathering(w, gid: str) -> None:
    g = w.gatherings[gid]
    if g["state"] == "marcado":
        g["state"] = "acontecendo"


def close_gathering(w, gid: str) -> None:
    g = w.gatherings.pop(gid)
    if g["state"] == "cancelado":
        return
    here = [w.vits[x] for x in sorted(g["present"]) if w.vits[x].place == g["place"] and w.vits[x].act is not None
            and w.acts[w.vits[x].act].info.get("ref") == gid]
    CLOSE[g["kind"]](w, g, here)


def mingle(w, people, scale: float, loads=((FAMILIARITY, 0.5), (AFFECTION, 0.25))) -> None:
    """Being in the same room. Each person bonds a little with a few others, not with the whole crowd."""
    n = len(people)
    if n < 2:
        return
    for me in people:
        others = sorted((o for o in people if o.id != me.id), key=lambda o: (-me.rel_to(o.id)[FAMILIARITY], o.id))
        for o in others[:3] + ([others[int(w.rng.uniform("roda", me.id) * len(others))]] if len(others) > 3 else []):
            relations.change(w, me, o.id, loads, scale)
            relations.touch(w, me, o.id)


# -- communities ---------------------------------------------------------------------------------
def members(w, cid: str) -> list:
    return [w.vits[x] for x in sorted(w.vits) if w.vits[x].faith["community"] == cid]


def weekly(w) -> None:
    """Every Monday: put each community's rite in the diary of those who might come."""
    monday = w.time - w.time % clock.DAY
    for cid, inst in w.content.institutions.items():
        if inst["kind"] != "comunidade":
            continue
        rite = inst["rite"]
        base = monday + rite["weekday"] * clock.DAY
        start, end = base + round(rite["start"] * 60), base + round(rite["end"] * 60)
        if start <= w.time:
            continue
        invited = {}
        for vid in sorted(w.vits):
            v = w.vits[vid]
            f = v.faith
            if v.age < 6:
                continue
            if f["community"] == cid:
                pull = -0.9 + 3.4 * f["practice"] + 0.7 * f["conviction"] * (0.0 if inst["secular"] else 1.0)
            elif inst["secular"] and not f["community"] and v.age >= 14:
                pull = -1.3 + 1.6 * inst["openness"] * v.traits[0] + 0.5 * v.traits[2]
            else:
                continue
            if pull > -0.6:
                invited[vid] = pull
        if invited:
            schedule.gather(w, "ritual", inst["place"], start, end, rite["label"], invited, cid)


def close_rite(w, g: dict, here: list) -> None:
    inst = w.content.institutions[g["ref"]]
    for v in here:
        f = v.faith
        if f["community"] == g["ref"]:
            f["practice"] = round(clamp(f["practice"] + 0.02 * (1 - f["practice"])), 4)
        elif inst["secular"] and not f["community"]:
            f["visits"] = f.get("visits", 0) + 1
            if f["visits"] >= 2:  # house rule of the circle: whoever shows up twice belongs
                f["community"], f["practice"] = g["ref"], 0.4
                w.tell("comunidade", f"{v.name} passou a frequentar: {inst['name']}.", [v.id], g["place"], 0.45)
        gift = min(cents(0.4 * f["practice"]), w.ledger.balance(v.id) // 12) if v.adult else 0
        if gift > 0:
            w.ledger.post(w.time, v.id, g["ref"], gift, "doações", rite_name(inst))
        emotions.feel(w, v, {"hope": 0.06 * f["conviction"], "loneliness": -0.10})
        from ..behavior.activities import note
        if f["conviction"] > 0.45 and w.rng.uniform("rito", v.id) < 0.25:
            note(w, v, "ritual", 0.5 if len(here) > 1 else -0.2, 0.4, ("fe", "comunidade"), compromisso=g["label"])
    for v in members(w, g["ref"]):
        if v not in here and v.id in g["invited"]:
            v.faith["practice"] = round(clamp(v.faith["practice"] - 0.012), 4)
    mingle(w, here, w.p.relation_step * (0.5 + 0.4 * inst["mutual_aid"]))
    aid(w, g["ref"], inst, here)
    if len(here) >= 2:
        w.tell("ritual", f"{g['label']}: {len(here)} pessoas {w.loc(g['place'])}.", [v.id for v in here], g["place"], 0.32, "city", ["comunidade"])


def rite_name(inst: dict) -> str:
    return inst["rite"]["label"]


def aid(w, cid: str, inst: dict, here: list) -> None:
    """Mutual aid: the common box helps the member household in the tightest spot, if someone shows up."""
    needy = sorted({v.home for v in here if w.houses[v.home].crisis_days >= 2})
    if not needy or w.ledger.balance(cid) < 300:
        return
    house = max(needy, key=lambda h: (w.houses[h].crisis_days, h))
    amount = min(1200, round(w.ledger.balance(cid) * 0.45 * inst["mutual_aid"]))
    if amount < 100:
        return
    w.ledger.post(w.time, cid, house, amount, "ajuda mútua", inst["name"])
    for x in w.houses[house].residents:
        v = w.vits[x]
        if v.adult:
            emotions.feel(w, v, {"stress": -0.12, "hope": 0.12})
    name = w.content.houses[house]["name"] if house in w.content.houses else house
    w.tell("ajuda", f"{inst['name']} fez uma vaquinha para os {name}: {amount / 100:.2f} coroas.".replace(".", ",", 1),
           [v.id for v in here], inst["place"], 0.55, "city", ["comunidade", "dinheiro"])


def close_assembly(w, g: dict, here: list) -> None:
    from .politics import assembly
    mingle(w, here, w.p.relation_step * 0.35, ((FAMILIARITY, 0.6), (4, 0.3)))
    assembly(w, g, here)


def close_shift(w, g: dict, here: list) -> None:
    mingle(w, here, w.p.relation_step * 0.5, ((FAMILIARITY, 0.6), (AFFECTION, 0.3), (TRUST, 0.3)))
    for v in here:
        drives.satisfy(v, w.time, w.p, w.content.actions["turno_estacao"].drives, 0.6)


def close_scene(w, g: dict, here: list) -> None:
    """Scenes resolve themselves (narrative/director.py); nothing is left to do at the end."""


def close_date(w, g: dict, here: list) -> None:
    """An appointment between two people (relationship layer)."""
    from ..story.dates import close
    close(w, g, here)


def close_evening(w, g: dict, here: list) -> None:
    """An occasion of V0.4: some people talked to some people."""
    from ..story.chances import close
    close(w, g, here)


CLOSE = {"convivio": close_evening, "ritual": close_rite, "assembleia": close_assembly, "turno_estacao": close_shift, "cena": close_scene, "encontro": close_date}
