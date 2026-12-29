"""Fictional market of Vitcoin and daily food prices. No real asset, feed or trading API.

The log-price reverts to its mean and has bounded shocks, so there are scares and euphoria
but no trend to learn from. The counterparty is the Bolsa da Lua, a finite account: when it
has no cash, nobody can sell.
"""
from __future__ import annotations

import math

from ..content import cents

BASE = 1600          # centavos per coin in equilibrium
UNIT = 1000          # one coin = 1000 units, so holdings are whole numbers
REVERSION = 0.10
HISTORY = 120


def start(w) -> None:
    w.market = {"x": 0.0, "price": BASE, "history": [BASE], "food": 1.0}


def daily(w) -> None:
    m = w.market
    m["x"] = (1 - REVERSION) * m["x"] + w.content.registry.draw("vitcoin.choque", w.rng)
    m["price"] = round(BASE * math.exp(m["x"]))
    m["history"] = (m["history"] + [m["price"]])[-HISTORY:]
    m["food"] = 1.0 + 0.10 * (2 * w.rng.uniform("feira.preco") - 1)


def plan(w, v) -> dict | None:
    """What this person would do with coins today: a risk-taste and mood rule, not advice."""
    m, purse, coins = w.market, w.ledger.balance(v.id), v.vitcoin
    recent = m["history"][-4:]
    momentum = math.log(recent[-1] / recent[0]) if len(recent) > 1 else 0.0
    taste = v.traits[7] - 0.5
    needy = any(d["debtor"] == v.id and d["due"] < w.time + 2 * 1440 for d in w.debts) or purse < 300
    if coins and (needy or m["x"] > 0.35 - 0.3 * taste):
        amount = coins if needy and taste < 0.2 else coins // 2
        value = amount * m["price"] // UNIT
        if value > 0 and w.ledger.balance("inst.bolsa") >= value:
            return {"side": "vender", "units": amount, "value": value}
    if taste > 0.05 and purse >= 500 and (momentum > 0.02 or m["x"] < -0.15):
        value = int(purse * min(0.6, 0.15 + taste))
        units = value * UNIT // m["price"]
        value = units * m["price"] // UNIT
        if units > 0 and value > 0:
            return {"side": "comprar", "units": units, "value": value}
    return None


def execute(w, v, order: dict) -> float:
    """Settle the order at today's price. Returns the perceived result, -1..1."""
    if order["side"] == "vender":
        w.ledger.post(w.time, "inst.bolsa", v.id, order["value"], "Vitcoin", "venda")
        v.vitcoin -= order["units"]
    else:
        w.ledger.post(w.time, v.id, "inst.bolsa", order["value"], "Vitcoin", "compra")
        v.vitcoin += order["units"]
    h = w.market["history"]
    trend = math.log(h[-1] / h[-3]) if len(h) > 2 else 0.0
    return max(-1.0, min(1.0, (4 if v.vitcoin else 2) * trend + (0.25 if order["side"] == "vender" else 0.0)))


def wealth(w, v) -> int:
    """Liquid personal assets in centavos (cash and coins at today's price)."""
    return w.ledger.balance(v.id) + v.vitcoin * w.market["price"] // UNIT


def net_worth(w, house) -> dict:
    """Assets kept apart on purpose: cash is not wealth, and neither is prestige or power."""
    info = w.content.houses.get(house.id, {})
    things = sum(round(cents(w.content.objects[t.type]["price"]) * (0.5 if not t.broken else 0.1)) for t in house.things)
    cash = w.ledger.balance(house.id)
    purses = sum(wealth(w, w.vits[x]) for x in house.members)
    debt = sum(d["amount"] for d in w.debts if d["debtor"] == house.id or d["debtor"] in house.members)
    real = cents(info.get("property_value", 0))
    return {"cash": cash, "purses": purses, "things": things, "property": real, "debt": debt, "net": cash + purses + things + real - debt}
