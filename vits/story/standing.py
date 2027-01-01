"""Money, prestige, obligation and ambition as separate things (V0.3.1, experimental, off by default).

There is no rule from wealth to attraction. What exists are readings and paths that depend on who
looks and on what happened:

    security      how far somebody is from running out of money
    prestige      how the city looks at somebody: regard of others and the name of the house
    ambition      what somebody wants to reach, by kind. Money is one of seven
    glamour       how much prestige itself appeals to somebody. The only door from here to attraction
    fascination   being drawn to the world of a house, which is not being drawn to anybody in it
    dependency    share of the money that comes from one person (``bonds.financial_dependency``)
    obligation    what somebody feels they owe. Makes it harder to refuse a favour. For a romantic
                  request it only ever weighs against: nobody here says yes because they owe
    interest      what a could reach through b. A reason to come closer that is not affection, and
                  that the other person may notice

    w.story["stand"] = {"owes": {"a>b": x}, "eye": {"a>b": x}, "got": [[t, a, b, kind, amount]]}
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..simulation.clock import DAY
from ..society import relations
from . import bonds
from .state import log

KINDS = ("renda", "reconhecimento", "saber", "independencia", "criacao", "politica", "patrimonio")
FRIENDLY = frozenset(("conversar", "telefonar", "ajudar", "debater", "elogiar", "relembrar"))
FAVOUR = frozenset(("pedir_emprestimo", "ajudar", "conversar", "ensinar", "debater", "desabafar"))
OWE_DAYS = 45.0
EYE_DAYS = 20.0


def on(w) -> bool:
    return w.story is not None and w.p.status_layer >= 0.5


def calm(w) -> bool:
    """V0.4: small favours are forgotten soon and an interest has to be strong, and fresh, to be noticed."""
    return w.p.status_calibration >= 0.5


def book(w) -> dict:
    return w.story.setdefault("stand", {"owes": {}, "eye": {}, "got": []})


def card(w, vid: str) -> dict:
    return w.content.story.standings.get(vid, {})


# -- readings ---------------------------------------------------------------------------------------------
def security(w, vid: str) -> float:
    """0: the next bill is a problem. 1: money is not a subject."""
    v = w.vits[vid]
    from ..economy.household import owed
    cushion = w.ledger.balance(vid) + 0.5 * w.ledger.balance(v.house) + 1.5 * bonds.income(w, vid) - owed(w, vid)
    return 1.0 / (1.0 + math.exp(-(cushion - 9000.0) / 6000.0))


def prestige(w, vid: str) -> float:
    """How the city looks at somebody, 0..1: the name of the house and the regard of those who know them. Not money.

    Summed in name order: a loaded world lists people in another order, and the last digit would differ.
    """
    v = w.vits[vid]
    seen = [0.5 * (r[V.ADMIRATION] + r[V.RESPECT]) for x in (w.vits[k] for k in sorted(w.vits)) if x.house != v.house for r in (x.rel.get(vid),) if r is not None and r[V.FAMILIARITY] >= 0.2]
    regard = sum(seen) / len(seen) if seen else 0.2
    name = w.content.story.standings.get(v.house, {}).get("name", 0.4)
    return min(1.0, 0.5 * name + 0.9 * regard)


def ambition(w, v) -> dict[str, float]:
    """What somebody wants to reach. Derived from the drives already written, unless a scenario says otherwise."""
    d = {k: v.drives[i] for k, i in V.DRIVE_IX.items()}
    out = {"renda": d["wealth"], "reconhecimento": d["recognition"], "saber": 0.6 * d["knowledge"] + 0.4 * d["competence"], "independencia": d["autonomy"], "criacao": d["creativity"],
           "politica": 0.5 * d["power"] + 0.5 * d["justice"], "patrimonio": 0.5 * d["wealth"] + 0.5 * d["security"]}
    return out | card(w, v.id).get("ambition", {})


def glamour(w, v) -> float:
    """How much prestige itself attracts. A hypothesis of design, independent of gender and of money."""
    own = card(w, v.id).get("glamour")
    d = v.drives
    return own if own is not None else max(0.0, 0.5 * d[V.DRIVE_IX["recognition"]] + 0.25 * d[V.DRIVE_IX["tradition"]] + 0.15 * d[V.DRIVE_IX["power"]] - 0.30 * d[V.DRIVE_IX["justice"]])


def opens(w, a: str, b: str) -> dict[str, float]:
    """What b could open for a. Doors, not feelings."""
    x, gap, name = w.vits[b], max(0.0, bonds.power_gap(w, a, b)), prestige(w, b)
    lead = 0.5 * max(0.0, x.drives[V.DRIVE_IX["knowledge"]]) + 0.5 * x.drives[V.DRIVE_IX["competence"]] if x.age > w.vits[a].age + 5 else 0.0
    office = 0.5 if x.id in ("vit.marta", "vit.gael") else 0.0
    return {"renda": gap, "patrimonio": 0.6 * gap, "reconhecimento": max(0.0, name - 0.35), "saber": lead, "politica": office, "independencia": 0.0, "criacao": 0.0}


def interest(w, v, b: str) -> tuple[float, str]:
    """The strongest thing v could reach through b: (0..1, kind)."""
    want, door = ambition(w, v), opens(w, v.id, b)
    best = max(KINDS, key=lambda k: (max(0.0, want[k] - 0.45) * door[k], k))
    return min(1.0, 2.2 * max(0.0, want[best] - 0.45) * door[best]), best


def fascination(w, v, b: str) -> float:
    return card(w, v.id).get("fascination", {}).get(w.vits[b].house, 0.0)


def owes(w, a: str, b: str) -> float:
    return w.story.get("stand", {}).get("owes", {}).get(f"{a}>{b}", 0.0)


def agency(w, a: str, b: str) -> float:
    """How freely a can say no to b: own means, little owed, few strings. A reading, for reports and limits."""
    return min(1.0, max(0.0, 1.0 - bonds.financial_dependency(w, a, b) * (1.2 - 0.6 * security(w, a)) - 0.35 * owes(w, a, b)))


# -- what a benefit leaves ----------------------------------------------------------------------------------
def benefit(w, giver: str, a: str, amount: float, kind: str, strings: float = 0.3) -> None:
    """a received something from ``giver``. ``strings``: how much was expected in return, as a perceives it."""
    if not on(w) or a not in w.vits or giver == a:
        return
    v, S = w.vits[a], book(w)
    S["got"].append([w.time, giver, a, kind, round(amount)])
    del S["got"][:-600]
    if giver not in w.vits:
        return
    size = amount / (amount + 0.35 * bonds.income(w, a) + 2500.0) if amount else 0.05
    norm = 0.5 * v.traits[5] + 0.5 * v.traits[3]                        # honesty and agreeableness: the norm of giving back
    k, back = f"{a}>{giver}", f"{giver}>{a}"
    x = S["owes"].get(k, 0.0)
    if calm(w) and x == 0.0 and size * (0.35 + 0.65 * norm) * (0.5 + strings) < w.p.favour_floor:
        return                                                         # a hand with the shopping is not a debt
    S["owes"][k] = x + (1 - x) * min(1.0, size * (0.35 + 0.65 * norm) * (0.5 + strings))
    if back in S["owes"]:                                              # giving is also the way to stop owing
        S["owes"][back] *= 1.0 - min(0.8, size + 0.10)


def approach(w, v, b: str, act: str) -> tuple[str, str, float] | None:
    """A reason to come closer that is not affection. Only friendly acts, never romantic ones."""
    if not on(w) or act not in FRIENDLY or not v.adult or w.vits[b].age < 18 or w.vits[b].house == v.house:
        return None
    z, kind = interest(w, v, b)
    world = fascination(w, v, b)
    if z < (w.p.interest_floor if calm(w) else 0.05) and not world:
        return None
    if world > z:
        return "want", f"Curiosidade pelo mundo da casa de {w.vits[b].name}", w.p.status_weight * world
    return "want", f"O que {w.vits[b].name} pode abrir: {kind}", w.p.status_weight * z


def answer(w, x, v, a) -> list[tuple[str, float]]:
    """What x owes v, inside an answer. Never a reason to say yes to a romantic request."""
    k = owes(w, x.id, v.id) if on(w) else 0.0
    if k < 0.03:
        return []
    if a.adult:
        return [("não quer que pareça pagamento", -2.0 * k * (0.4 + 0.6 * x.drives[V.DRIVE_IX["autonomy"]]))]
    return [("sente que deve um favor", 1.2 * k)] if a.id in FAVOUR else []


def lived(w, v, x, a, q: dict, done: float) -> None:
    """Ordinary contact: help is a benefit, and somebody who comes for what they can get may be noticed."""
    if not on(w) or done < 0.4:
        return
    if a.id in ("ajudar", "ensinar") and q[x.id] > 0:
        benefit(w, v.id, x.id, 0, "mentoria" if a.id == "ensinar" else "favor", 0.1)
    if not (v.adult and x.adult) or a.id not in FRIENDLY:
        return
    z, kind = interest(w, v, x.id)
    hidden = z * (1.0 - v.traits[5]) * (1.0 - max(0.0, v.rel_to(x.id)[V.AFFECTION]))   # honest or fond people are not hiding anything
    if calm(w):                         # having something to gain is not coming for it: what else brings v here is taken away first
        r = v.rel_to(x.id)
        hidden *= max(0.0, 1.0 - max(1.2 * r[V.ATTRACTION], r[V.AFFECTION], 0.8 * r[V.TRUST]) / max(z, 0.05))
    S, k = book(w), f"{x.id}>{v.id}"
    if hidden < 0.05 or calm(w) and (z < w.p.interest_floor or w.time - S.setdefault("seen", {}).get(k, -10 ** 9) < 60 * DAY):
        return
    from . import echo
    wary = 0.35 + 0.35 * (1.0 - x.traits[3]) + 0.30 * echo.recall(w, x, v.id, "dinheiro").neg   # a past exploitation by v makes x wary of v, not of everybody
    S["eye"][k] = S["eye"].get(k, 0.0) + 1.6 * hidden * wary * done
    if S["eye"][k] > 0.6:
        S["eye"][k] = 0.0
        if calm(w):
            S["seen"][k] = w.time
        relations.change(w, x, v.id, ((V.TRUST, -1.0), (V.RESPECT, -0.5), (V.AFFECTION, -0.3)), 0.10)
        log(w, "interesse_percebido", [x.id, v.id], f"{w.vits[x.id].name} percebeu que o assunto era outro: {kind}", what=kind)


def daily(w) -> None:
    if not on(w):
        return
    S = book(w)
    for name, days in (("owes", OWE_DAYS), ("eye", EYE_DAYS)):
        keep = math.exp(-1 / days)
        for k in sorted(S[name]):
            S[name][k] *= keep if name == "eye" or not calm(w) or S[name][k] >= 0.12 else math.exp(-1 / 20)
            if S[name][k] < 0.01:
                del S[name][k]


def friendship(w, a: str, b: str) -> dict[str, float]:
    """Five different answers to "what is b to a". They are allowed to disagree."""
    r = w.vits[a].rel_to(b)
    return {"gosta": round(r[V.AFFECTION], 3), "confia": round(r[V.TRUST], 3), "admira": round(r[V.ADMIRATION], 3), "precisa": round(bonds.financial_dependency(w, a, b), 3),
            "se_beneficia": round(interest(w, w.vits[a], b)[0], 3), "deve": round(owes(w, a, b), 3)}


def problems(w) -> list[str]:
    return [f"{k}: obrigação fora de 0..1" for k, x in w.story.get("stand", {}).get("owes", {}).items() if not 0 <= x <= 1]


__all__ = ["DAY", "on", "benefit", "approach", "answer", "lived", "daily"]
