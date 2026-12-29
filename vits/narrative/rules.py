"""Vocabulary of the story data: conditions a scene may test and effects a choice may have.

Both tables are read by ``content.validate``, so a typo in the TOML files is reported when the
data is loaded. Effects only use the same functions as everyday life (ledger, bonds, memory,
knowledge); a scene has no private way of changing the world.
"""
from __future__ import annotations

from ..content import cents
from ..economy import household
from ..psychology import emotions
from ..psychology.memory import known_by, learn, remember
from ..simulation.clock import DAY, day_of
from ..society import relations
from ..vocab import REL_IX, clamp


# -- conditions -----------------------------------------------------------------------------------
def _agreement(w, x):
    g = relations.agreement(w, x["a"])
    return g is not None and x["b"] in (g["a"], g["b"])


def _cash(w, x):
    have = w.ledger.balance(x["account"])
    return ("below" not in x or have < cents(x["below"])) and ("above" not in x or have > cents(x["above"]))


def _rel(w, x):
    r = w.vits[x["from"]].rel.get(x["to"])
    value = r[REL_IX[x["dim"]]] if r else 0.0
    return x.get("min", -9) <= value <= x.get("max", 9)


PREDICATES = {
    "fact_secret": lambda w, x: x not in w.public,
    "public_fact": lambda w, x: x in w.public,
    "fact_known_by_others": lambda w, x: len([i for i in known_by(w, x["fact"]) if i not in w.fact(x["fact"])["known_by"]]) >= x["min"],
    "knows": lambda w, x: x["fact"] in w.vits[x["vit"]].knows,
    "day": lambda w, x: x.get("min", 0) <= day_of(w.time) <= x.get("max", 10 ** 6),
    "flag": lambda w, x: x in w.flags,
    "flag_not": lambda w, x: x not in w.flags,
    "any": lambda w, x: any(holds(w, [c]) for c in x),
    "obligation": lambda w, x: household.owed(w, x["debtor"]) >= cents(x["min"]),
    "obligation_between": lambda w, x: any(d["debtor"] == x["debtor"] and d["creditor"] == x["creditor"] for d in w.debts),
    "no_debt": lambda w, x: not any(d["debtor"] == x["debtor"] and d["creditor"] == x["creditor"] for d in w.debts),
    "cash": _cash,
    "project": lambda w, x: w.vits[x["vit"]].project["progress"] >= x["min"],
    "rel": _rel,
    "result": lambda w, x: any(r["result"] == x for r in w.result_history),
    "agreement": _agreement,
}


def holds(w, conditions: list[dict]) -> bool:
    """True when every condition is satisfied. Pure."""
    return all(PREDICATES[k](w, x) for c in conditions for k, x in c.items())


# -- effects --------------------------------------------------------------------------------------
class Stage:
    """Who is in the room. Invited people who did not come neither feel nor remember the scene."""

    def __init__(self, seed: dict, present: list[str]):
        self.seed, self.present = seed, present
        self.absent = {x for x in seed["required"] + seed["guests"] if x not in present}

    def reaches(self, who: str) -> bool:
        return who not in self.absent

    def expand(self, who: str) -> list[str]:
        return list(self.present) if who == "presentes" else [who] if self.reaches(who) else []


def _debt(w, s, x):
    household.owe(w, x["debtor"], x["creditor"], cents(x["amount"]), x["reason"], 21, "favor")


def _flag(w, s, x):
    w.flags.setdefault(x, w.time)


def _flag_if_present(w, s, x):
    if x["vit"] in s.present:
        w.flags.setdefault(x["flag"], w.time)


def _relation(w, s, x):
    if s.reaches(x["from"]) and s.reaches(x["to"]):
        dims = tuple((REL_IX[k], v) for k, v in x.items() if k in REL_IX)
        relations.change(w, w.vits[x["from"]], x["to"], dims, 1.0)


def _memory(w, s, x):
    for who in s.expand(x["who"]):
        remember(w, w.vits[who], x["text"], x["valence"], x["importance"], x.get("about", ()), x.get("tags", ()), "cena",
                 s.present, None, 1.0, "vivida" if who in s.present else "soube")


def _reveal(w, s, x):
    from ..society.encounters import react
    from ..society.politics import publish
    here = [w.vits[i] for i in s.present]
    source = s.seed["stage"][0]["actor"]
    if x["to"] == "publico":
        publish(w, x["fact"], here, source)
        return
    for who in (s.present if x["to"] == "presentes" else x["to"]):
        if learn(w, w.vits[who], x["fact"], 1.0 if who in s.present else 0.9, "testemunha" if who in s.present else "contaram", source):
            react(w, w.vits[who], x["fact"], source)


def _emotion(w, s, x):
    deltas = {k: v for k, v in x.items() if k != "who"}
    for who in s.expand(x["who"]):
        emotions.feel(w, w.vits[who], deltas)


def _again(w, s, x):
    state = w.scenes[x["seed"]]
    if state["state"] == "dormente":
        state["armed"] = day_of(w.time) + x["after_days"]


def _news(w, s, x):
    w.tell("manchete", x + ".", s.present, s.seed["place"], 0.8, "city", ["noticia"])


def _pay(w, s, x):
    payer, left = x["from"], cents(x["limit"])
    target = x.get("household_debt")
    for d in sorted((d for d in w.debts if (d["debtor"] == target if target else d["debtor"] == payer and d["creditor"] == x["creditor"])),
                    key=lambda d: (d["due"], d["id"])):
        left -= household.pay_debt(w, d, payer, left)
        if left <= 0:
            return
    if target and left > 0:  # nothing (more) is owed: the money goes to the cash box
        amount = min(left, w.ledger.balance(payer))
        if amount > 0:
            w.ledger.post(w.time, payer, target, amount, "contribuição", f"{w.vits[payer].name} ajudou a casa")


def _project(w, s, x):
    p = w.vits[x["vit"]].project
    p["progress"] = round(clamp(p["progress"] + x["delta"], 0.0, 0.99 if p["progress"] < 1 else 1.0), 4)


def _transfer(w, s, x):
    amount = min(cents(x["amount"]), w.ledger.balance(x["from"]))
    if amount > 0:
        w.ledger.post(w.time, x["from"], x["to"], amount, "transferência", x["memo"])


def _leave_home(w, s, x):
    """Someone who no longer feels safe or respected may move in with a friend who takes them in."""
    v = w.vits[x["who"]]
    if v.home != v.house or not v.adult:
        return
    hurt = [o for o in w.houses[v.home].residents if o != v.id and v.rel_to(o)[1] < x["threshold"]]
    if not hurt:
        return
    for host in x["hosts"]:
        h = w.vits[host]
        if v.rel_to(host)[0] > 0.2 and h.rel_to(v.id)[0] > 0.2 and h.home != v.home:
            move_home(w, v, h.home)
            return


def _forgive(w, s, x):
    for d in [d for d in w.debts if d["debtor"] == x["debtor"] and d["creditor"] == x["creditor"]]:
        w.debts.remove(d)


def _wage(w, s, x):
    job = w.vits[x["vit"]].job
    if job:
        job["wage"] = max(0, job["wage"] + cents(x["delta"]))


def _agree(w, s, x):
    a, b = w.vits[x["a"]], w.vits[x["b"]]
    if a.id in s.present and b.id in s.present and relations.can_romance(w, a, b) and not relations.breaches(w, a, b.id) and not relations.breaches(w, b, a.id):
        relations.agree(w, a.id, b.id, x["kind"])


EFFECTS = {"debt": _debt, "flag": _flag, "flag_if_present": _flag_if_present, "rel": _relation, "memory": _memory, "reveal": _reveal,
           "emotion": _emotion, "again": _again, "news": _news, "pay": _pay, "project": _project, "transfer": _transfer,
           "leave_home": _leave_home, "forgive": _forgive, "wage": _wage, "agreement": _agree}


def apply(w, seed: dict, present: list[str], effects: list[dict]) -> None:
    stage = Stage(seed, present)
    for e in effects:
        for k, x in e.items():
            EFFECTS[k](w, stage, x)


# -- moving house ----------------------------------------------------------------------------------
def move_home(w, v, target: str) -> None:
    """Change where someone lives. The family of origin (v.house) never changes."""
    old, new = w.houses[v.home], w.houses[target]
    old.residents.remove(v.id)
    old.beds.pop(v.id, None)
    new.residents.append(v.id)
    back = target == v.house
    v.home = target
    v.stats["moved"] = day_of(w.time)
    household.assign_beds(w, old)
    household.assign_beds(w, new)
    text = w.content.templates["news"]["volta" if back else "mudanca"].format(nome=v.name, lugar=w.content.places[target]["loc"])
    w.tell("mudanca", text, [v.id], target, 0.8, "city", ["familia"])


def homesick(w, v) -> bool:
    """Daily: someone living elsewhere may go back once things have healed or the welcome wears thin."""
    if v.home == v.house or day_of(w.time) - v.stats.get("moved", 0) < 4:
        return False
    family = [o for o in w.houses[v.house].members if o != v.id]
    warmth = max((v.rel_to(o)[0] - v.rel_to(o)[5] for o in family), default=-1.0)
    worst = min((v.rel_to(o)[1] for o in family), default=-1.0)
    hosts = [o for o in w.houses[v.home].residents if o != v.id]
    welcome = min((w.vits[o].rel_to(v.id)[0] for o in hosts), default=1.0)
    if (warmth > 0.45 and worst > 0.05 and w.rng.uniform("voltar", v.id) < 0.12 + 0.2 * v.drives[10]) or welcome < -0.15:
        move_home(w, v, v.house)
        return True
    return False


__all__ = ["PREDICATES", "EFFECTS", "holds", "apply", "move_home", "homesick", "DAY"]
