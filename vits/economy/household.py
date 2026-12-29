"""Household economy: bills, contributions, food, furniture and obligations.

Money sources (documented): institutional revenue, sales to visitors, pensions and odd jobs,
all entering from ``ext.*`` accounts. Sinks: suppliers, utilities, repairs. A bill that cannot
be paid becomes a debt with a creditor and a due date; it is never erased.
"""
from __future__ import annotations

import math

from ..content import cents
from ..psychology import development, emotions
from ..psychology.memory import remember
from ..simulation.clock import DAY, day_of, weekday
from ..simulation.world import Thing
from ..vocab import DRIVE_IX, clamp

GRACE_DAYS = 5
RESERVE = 150        # crowns an institution may keep above twice its opening cash
PORTION_UNITS = 1.0
UNEXPECTED = ("um cano estourado", "a consulta do dentista", "uma janela que não fecha mais", "o remédio da semana",
              "uma multa de lixo na calçada errada", "o uniforme que encolheu", "um curto na cozinha", "a chave perdida")


# -- obligations ------------------------------------------------------------------------------
def owe(w, debtor: str, creditor: str, amount: int, reason: str, due_days: int = GRACE_DAYS, kind: str = "conta") -> dict:
    for d in w.debts:
        if (d["debtor"], d["creditor"], d["reason"]) == (debtor, creditor, reason):
            d["amount"] += amount
            d["original"] += amount
            return d
    d = {"id": w.new_id(), "debtor": debtor, "creditor": creditor, "amount": amount, "original": amount, "reason": reason,
         "created": w.time, "due": w.time + due_days * DAY, "kind": kind}
    w.debts.append(d)
    return d


def pay_debt(w, debt: dict, payer: str, amount: int) -> int:
    """Pay up to ``amount`` of a debt with what the payer has. Returns what was paid."""
    amount = min(amount, debt["amount"], w.ledger.balance(payer))
    if amount <= 0:
        return 0
    w.ledger.post(w.time, payer, debt["creditor"], amount, "dívida", debt["reason"])
    debt["amount"] -= amount
    if debt["amount"] == 0:
        w.debts.remove(debt)
    return amount


def debts_of(w, account: str) -> list[dict]:
    return [d for d in w.debts if d["debtor"] == account]


def owed(w, account: str) -> int:
    return sum(d["amount"] for d in w.debts if d["debtor"] == account)


def late(w, account: str) -> list[dict]:
    return [d for d in w.debts if d["debtor"] == account and d["due"] < w.time]


def bill(w, house, creditor: str, amount: int, category: str, reason: str, due_days: int = GRACE_DAYS) -> int:
    """Charge a household. Whatever the cash box cannot cover turns into debt. Returns the shortfall."""
    paid = min(amount, w.ledger.balance(house.id))
    if paid > 0:
        w.ledger.post(w.time, house.id, creditor, paid, category, reason)
    if amount > paid:
        owe(w, house.id, creditor, amount - paid, reason, due_days)
    return amount - paid


# -- income ------------------------------------------------------------------------------------
def share_of(w, v) -> float:
    """Fraction of income handed to the household. Rises when the family is in trouble and it matters to them."""
    house = w.houses[v.home]
    if v.home != v.house:
        return 0.35 * v.share  # a guest helps, but keeps the own purse
    extra = 0.18 * v.drives[DRIVE_IX["family"]] if house.crisis_days else 0.0
    return clamp(v.share + extra, 0.0, 0.92)


def earn(w, v, source: str, amount: int, category: str, memo: str) -> int:
    """Pay income and split it between the purse and the house. An insolvent employer owes the wage."""
    if amount <= 0:
        return 0
    if not source.startswith("ext."):
        have = w.ledger.balance(source)
        if have < amount:
            owe(w, source, v.id, amount - have, f"salário de {v.name}", 7, "salário")
            amount = have
            if amount <= 0:
                return 0
    w.ledger.post(w.time, source, v.id, amount, category, memo)
    part = round(amount * share_of(w, v))
    if part > 0:
        w.ledger.post(w.time, v.id, v.home, part, "contribuição", f"{v.name} pôs a parte da casa")
    v.stats["earned"] += amount
    return amount


# -- food --------------------------------------------------------------------------------------
def pantry_goal(house) -> float:
    return 3.0 * len(house.residents) + 2


def food_price(w) -> int:
    return max(1, cents(w.p.food_unit_price * w.market["food"]))


def shop(w, v) -> float:
    """Buy groceries for the current home. House cash first, then part of the own purse."""
    house, price = w.houses[v.home], food_price(w)
    units = math.floor(max(0.0, pantry_goal(house) - house.pantry))
    from_house = min(units, w.ledger.balance(house.id) // price)
    from_purse = min(units - from_house, int(w.ledger.balance(v.id) * 0.6) // price)
    for payer, n in ((house.id, from_house), (v.id, from_purse)):
        if n > 0:
            total, market = n * price, round(n * price * 0.3)
            if market:
                w.ledger.post(w.time, payer, "inst.feira", market, "mantimentos", f"{n} porções na feira")
            w.ledger.post(w.time, payer, "ext.fornecedores", total - market, "mantimentos", f"{n} porções na feira")
    house.pantry += from_house + from_purse
    return from_house + from_purse


def edible(content, v, dish: str) -> bool:
    if not dish:
        return True
    has = content.dishes[dish]["contains"]
    if any(a in has for a in v.allergies):
        return False
    return v.diet != "vegana" or not any(x in has for x in ("carne", "ovo", "leite", "peixe", "camarao"))


def cook(w, v) -> str:
    """Turn pantry units into portions. The cook tries to serve something everyone at home can eat."""
    from ..simulation.distributions import categorical
    house = w.houses[v.home]
    care = 0.4 + 0.6 * v.traits[3]
    people = [w.vits[x] for x in house.residents]
    dishes = list(w.content.dishes)
    weights = [(1.0 - 0.8 * care) ** sum(not edible(w.content, x, d) for x in people) * (w.content.dishes[d]["joy"] / 7) *
               (0.35 if d == house.dish else 1.0) for d in dishes]
    house.dish = dishes[categorical(w.rng.uniform("cardapio", house.id), weights)]
    made = int(min(len(people), house.pantry / PORTION_UNITS))
    house.pantry -= made * PORTION_UNITS
    house.portions, house.dish_day = made, day_of(w.time)
    return house.dish


# -- furniture ----------------------------------------------------------------------------------
def failure_hours(w, kind: str, wear_h: float, stream: str) -> float:
    """Total hours of use at which this unit breaks, given that it survived ``wear_h`` (conditional Weibull)."""
    life = w.content.objects[kind].get("life_h")
    if not life:
        return -1.0
    k = w.content.registry.entries["objeto.falha"]["params"]["k"]
    return life * ((wear_h / life) ** k - math.log1p(-w.rng.uniform("falha", stream))) ** (1 / k)


def add_thing(w, house, kind: str, wear: float = 0.0, owner: str = "") -> Thing:
    life = w.content.objects[kind].get("life_h", 0)
    n = max((t.id for t in house.things), default=-1) + 1
    t = Thing(n, kind, failure_hours(w, kind, wear * life, f"{house.id}/{n}"), wear * life, owner, day_of(w.time))
    house.things.append(t)
    return t


def assign_beds(w, house) -> None:
    """Couples share a double bed; the best single beds go to the oldest; whoever is left rotates on the sofa."""
    beds = [t for t in house.things if w.content.objects[t.type]["class"] == "bed"]
    taken: dict[int, int] = {}
    old = {v: b for v, b in house.beds.items() if v in house.residents and any(t.id == b for t in beds)}
    house.beds = {}
    for a, b in w.couples:
        if a in house.residents and b in house.residents and w.vits[a].rel_to(b)[5] < 0.7:
            for t in beds:
                if w.content.objects[t.type]["capacity"] == 2 and t.id not in taken:
                    house.beds[a] = house.beds[b] = t.id
                    taken[t.id] = 2
                    break
    for t in beds:  # personal purchases keep their owner
        if t.owner in house.residents and t.owner not in house.beds and t.id not in taken:
            house.beds[t.owner] = t.id
            taken[t.id] = 1
    rest = [x for x in house.residents if x not in house.beds]
    free = sorted((t for t in beds if t.id not in taken), key=lambda t: (-w.content.objects[t.type]["quality"], t.id))
    if len(rest) > len(free):  # someone has no bed: rotate by day so it is not always the same person
        young = sorted((x for x in rest if w.vits[x].age < 60), key=lambda x: (w.vits[x].age, x))
        for k in range(len(rest) - len(free)):
            if young:
                rest.remove(young[(day_of(w.time) + k) % len(young)])
    elif old and all(x in old for x in rest) and len({old[x] for x in rest}) == len(rest) and not any(old[x] in taken for x in rest):
        house.beds.update({x: old[x] for x in rest})
        return
    for x in sorted(rest, key=lambda x: (-w.vits[x].age, x)):
        if free:
            house.beds[x] = free.pop(0).id


def thing(house, tid: int | None):
    for t in house.things:
        if t.id == tid:
            return t
    return None


def find_thing(w, house, service: str, v=None):
    """Best working, unoccupied object that offers a service. Returns (thing, reason when missing)."""
    best, why = None, "não há em casa"
    objects = w.content.objects
    for t in house.things:
        o = objects[t.type]
        if service not in o["services"]:
            continue
        if t.broken:
            why = "quebrado" if why == "não há em casa" else why
        elif len(t.users) >= o["capacity"]:
            why = "ocupado"
        elif best is None or o["quality"] > objects[best.type]["quality"]:
            best = t
    return best, why


def bed_for(w, house, v):
    """The person's own bed, else any free bed, else the sofa."""
    own = thing(house, house.beds.get(v.id))
    if own is not None and (len(own.users) < w.content.objects[own.type]["capacity"]):
        return own
    claimed = set(house.beds.values())
    for t in house.things:
        if w.content.objects[t.type]["class"] == "bed" and t.id not in claimed and not t.users:
            return t
    for t in house.things:
        if w.content.objects[t.type]["class"] == "sofa" and len(t.users) < w.content.objects[t.type]["capacity"]:
            return t
    return None


def use_thing(w, house, t, hours: float) -> bool:
    """Accumulate wear. Returns True when the object has just failed."""
    if t.fail_h < 0 or t.broken:
        return False
    t.wear_h += hours * (1.15 if tidiness(house, w.time) < 35 else 1.0)
    if t.wear_h >= t.fail_h:
        t.broken = True
        o = w.content.objects[t.type]
        w.tell("quebra", w.content.templates["news"]["quebra"].format(objeto=o["name"], casa=w.content.houses[house.id]["name"]),
               house.residents, house.id, 0.45, "house", ["casa"])
        for x in house.residents:
            emotions.feel(w, w.vits[x], {"frustration": 0.12})
        return True
    return False


def repair(w, v, house, t) -> bool:
    """Try to fix an object: parts cost money, skill decides. Returns success."""
    price = cents(w.content.objects[t.type]["repair"])
    payer = house.id if w.ledger.balance(house.id) >= price else v.id
    if w.ledger.balance(payer) < price:
        return False
    skill = 0.5 + 0.3 * v.traits[1] + 0.3 * v.drives[DRIVE_IX["competence"]]
    if w.rng.uniform("conserto", v.id) > skill:
        return False
    w.ledger.post(w.time, payer, "ext.fornecedores", price, "conserto", w.content.objects[t.type]["name"])
    t.broken = False
    t.wear_h *= 0.45  # an overhaul, not a new unit
    t.fail_h = failure_hours(w, t.type, t.wear_h, f"{house.id}/{t.id}")
    return True


def tidiness(house, t: int) -> float:
    """0..100, falling with time and with the number of people. Pure."""
    return max(0.0, house.tidy - (t - house.tidy_t) / DAY * (7 + 3.2 * len(house.residents)))


def wish(w, v) -> dict | None:
    """The purchase that would help this home most and that it can afford without touching the reserve."""
    house = w.houses[v.home]
    if v.home != v.house:
        return None
    o = w.content.objects
    cash = w.ledger.balance(house.id)
    purse = w.ledger.balance(v.id)
    decides = v.age >= 25
    budget = (max(0, cash - 5 * house.expected_cost) if decides and not house.crisis_days else 0) + int(purse * 0.7)
    have = [o[t.type]["class"] for t in house.things if not t.broken]
    options = []
    if len(house.beds) < len(house.residents) and "sofa" in have:
        options.append(("cama_basica", 2.6, "alguém dorme no sofá", ""))
    for t in house.things:
        if t.broken and o[t.type]["repair"] > 0.12 * o[t.type]["price"]:
            options.append((t.type, 2.0, "o antigo quebrou", ""))
    mine = thing(house, house.beds.get(v.id))
    if mine is not None and mine.type == "cama_basica":
        rough = v.body[0] * w.content.places[house.id]["noise"] + (1 - v.body[1]) * 0.6
        options.append(("cama_premium", 0.7 + 1.9 * rough, "o sono anda ruim", v.id))
    if "tv" not in have:
        options.append(("televisao", 0.9, "a sala está quieta demais", ""))
    if not v.phone and v.age >= 12:
        options.append(("smartphone", 1.3, "todo mundo tem", v.id))
    if "books" not in have:
        options.append(("estante", 0.8, "os livros estão no chão", ""))
    best = None
    for kind, value, reason, owner in options:
        price = cents(o[kind]["price"])
        if price <= budget and (best is None or value > best["value"]):
            best = {"type": kind, "value": value, "reason": reason, "owner": owner, "price": price}
    return best


def buy(w, v, plan: dict):
    """Pay (house reserve first) and bring the object home."""
    house, price = w.houses[v.home], plan["price"]
    from_house = min(price, max(0, w.ledger.balance(house.id) - 5 * house.expected_cost)) if v.age >= 25 else 0
    from_purse = price - from_house
    if w.ledger.balance(v.id) < from_purse:
        return None
    name = w.content.objects[plan["type"]]["name"]
    for payer, amount in ((house.id, from_house), (v.id, from_purse)):
        if amount > 0:
            w.ledger.post(w.time, payer, "ext.fornecedores", amount, "objetos", name)
    if plan["type"] == "smartphone":
        v.phone = True
    for t in [t for t in house.things if t.broken and t.type == plan["type"] and not t.users][:1]:
        house.things.remove(t)
    t = add_thing(w, house, plan["type"], owner=plan["owner"])
    assign_beds(w, house)
    w.tell("compra", w.content.templates["news"]["compra"].format(casa=w.content.houses[house.id]["name"], objeto=name),
           [v.id], house.id, 0.5, "house", ["dinheiro"])
    return t


# -- the day ------------------------------------------------------------------------------------
def station_fee(w) -> int:
    return cents(w.politics["fee"])


def daily(w) -> None:
    """05:00: revenue, pensions, bills, unexpected costs, reminders and the household diary."""
    wd, reg = weekday(w.time), w.content.registry
    for iid, inst in w.content.institutions.items():
        if inst["revenue"] and wd < 5:
            w.ledger.post(w.time, "ext.receita", iid, cents(inst["revenue"]), "receita externa", inst["name"])
        if wd == 0:  # nothing piles up forever: what exceeds the reserve pays running costs
            spare = w.ledger.balance(iid) - cents(2 * inst["cash"] + RESERVE)
            if spare > 0:
                w.ledger.post(w.time, iid, "ext.fornecedores", spare, "custeio", inst["name"])
    for d in [d for d in w.debts if d["kind"] == "salário"]:
        pay_debt(w, d, d["debtor"], w.ledger.balance(d["debtor"]) // 2)
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if v.pension:
            earn(w, v, "ext.previdencia", v.pension, "aposentadoria", "aposentadoria do dia")
    for house in w.houses.values():
        household_day(w, house, wd, reg)


def household_day(w, house, wd: int, reg) -> None:
    info = w.content.houses[house.id]
    fixed = cents(info["fixed"] * w.p.house_cost_scale)
    fee = station_fee(w)
    house.expected_cost = fixed + fee + round(food_price(w) * 2.0 * len(house.residents))
    short = bill(w, house, "ext.servicos", fixed, "contas da casa", "contas da casa")
    if fee > 0:
        from ..society.politics import operator
        short += bill(w, house, operator(w), fee, "taxa da estação", "taxa da estação")
    if wd == 0:  # over-dispersed number of small misfortunes this week
        for _ in range(int(reg.draw("casa.imprevistos", w.rng, house.id))):
            when = w.time + int(w.rng.uniform("imprevisto.quando", house.id) * 6.5 * DAY)
            w.agenda.at(when, "misfortune", {"h": house.id})
    if house.portions and house.dish_day < day_of(w.time) - 1:
        house.portions = 0
    adults = [w.vits[x] for x in house.residents if w.vits[x].adult]
    overdue = late(w, house.id)
    if short or overdue:
        house.crisis_days += 1
        worry = min(1.0, (sum(d["amount"] for d in overdue) + short) / max(1, 3 * house.expected_cost))
        for a in adults:
            emotions.feel(w, a, {"stress": 0.10 + 0.16 * worry, "safety": -0.10 - 0.18 * worry})
        if house.crisis_days == 2 and day_of(w.time) - house.last_crisis > 20:
            crisis(w, house, overdue[0]["reason"] if overdue else "contas da casa")
    else:
        house.crisis_days = 0
        for a in adults:
            emotions.feel(w, a, {"safety": 0.04})
    assign_beds(w, house)
    house.history.append([day_of(w.time), w.ledger.balance(house.id), round(house.pantry, 1), owed(w, house.id),
                          sum(w.ledger.balance(x) for x in house.members)])


def crisis(w, house, reason: str) -> None:
    """The household could not close its books: everybody notices, children draw conclusions."""
    house.last_crisis = day_of(w.time)
    name = w.content.houses[house.id]["name"] if house.id in w.content.houses else house.id
    w.tell("divida", w.content.templates["news"]["divida"].format(casa=name, motivo=reason), house.residents, house.id, 0.62, "house", ["dinheiro"])
    lines = w.content.templates["memory"]["conta_atrasada"]["bad"]
    for x in house.residents:
        v = w.vits[x]
        if v.adult:
            text = lines[int(w.rng.uniform("frase", v.id) * len(lines))]
            remember(w, v, text, -0.5, 0.6, tags=["dinheiro", "familia"], act="crise")
        elif v.age >= 6:
            lesson = development.interpret_crisis(w, v, lines[0])
            v.stats["lessons"].append([day_of(w.time), lesson])


def misfortune(w, house) -> None:
    size = len(house.residents) / 6
    cost = cents(w.content.registry.draw("casa.imprevisto_custo", w.rng, house.id) * (0.6 + 0.4 * size))
    what = UNEXPECTED[int(w.rng.uniform("imprevisto.tipo", house.id) * len(UNEXPECTED))]
    bill(w, house, "ext.servicos", cost, "imprevistos", what, 6)
    if cost > 600:
        name = w.content.houses[house.id]["name"] if house.id in w.content.houses else house.id
        w.tell("imprevisto", w.content.templates["news"]["imprevisto"].format(casa=name, motivo=what), house.residents, house.id, 0.4, "house", ["dinheiro"],
               {"custo": cost / 100})
