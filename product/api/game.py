"""One campaign: how it begins, what the player may ask of it, and what changed afterwards. The engine does all the living."""
from __future__ import annotations

from vits.experiments.v04 import ARMS, build
from vits.simulation import clock, control
from vits.simulation.scenario import content_for

from .. import civic
from ..localisation import english, words as W
from . import people as P, views as X

LEVELS = {"directed": ("Directed", "They wait for your word."), "hybrid": ("Hybrid", "They live, and ask you about what matters."), "autonomous": ("Autonomous", "They live alone. You watch.")}
STEPS = (15, 30, 60, 180, 720, 1440)
SEEDS = 1_000_000
PATIENCE = 90               # minutes the game follows an order before giving the word back


class Refused(Exception):
    """A request that cannot be met, explained to the player."""


def scenario(auction: bool) -> str:
    return "v03:" + ARMS["P-EVABEA" if auction else "TUDO"]["branches"]


def content(auction: bool = True):
    return content_for(scenario(auction))


def begin(character: str, autonomy: str, seed: int, route: str, auction: bool, model: str) -> tuple[object, dict]:
    if character not in W.PEOPLE:
        raise Refused("Choose somebody to accompany.")
    if autonomy not in LEVELS or route not in civic.SCENARIOS or model not in civic.MODELS:
        raise Refused("One of the options is not part of this edition.")
    if not 0 <= seed < SEEDS:
        raise Refused("The seed is a number from 0 to 999999.")
    w = build(seed, "deep", scenario(auction), trace=1)
    opening = {v.id: {k: [round(x, 4) for x in r] for k, r in v.rel.items()} for v in w.vits.values()}
    control.command(w, "autonomy", autonomy=autonomy, vit=character)
    civic.open_week(w, route, civic.MODELS[model])
    return w, {"opening": opening, "choices": [], "weeks": 1, "auction": auction, "route": route, "model": model, "first": character, "speed": "normal"}


def valid(meta) -> bool:
    """Shape of the part of a save that the engine does not check."""
    return (isinstance(meta, dict) and isinstance(meta.get("opening"), dict) and isinstance(meta.get("choices"), list) and isinstance(meta.get("weeks"), int) and 1 <= meta["weeks"] <= 520 and isinstance(meta.get("auction"), bool)
            and meta.get("route") in civic.SCENARIOS and meta.get("model") in civic.MODELS and meta.get("first") in W.PEOPLE
            and all(k in W.PEOPLE and isinstance(r, dict) and all(o in W.PEOPLE and isinstance(x, list) and len(x) == 7 and all(isinstance(n, (int, float)) for n in x) for o, x in r.items()) for k, r in meta["opening"].items())
            and all(isinstance(c, dict) and set(c) == {"t", "person", "title", "label", "when"} and isinstance(c["t"], int) and c["person"] in W.PEOPLE and isinstance(c["title"], str) and isinstance(c["label"], str) and len(c["title"]) + len(c["label"]) < 400 for c in meta["choices"]))


def end(meta: dict) -> int:
    return meta["weeks"] * X.WEEK


def card(w, meta: dict) -> dict:
    """What the list of saved games shows."""
    return {"person": w.focus, "name": W.PEOPLE[w.focus], "house": W.HOUSES[w.vits[w.focus].house], "day": clock.day_of(w.time), "label": f"{P.stamp(w.time)['weekday']}, {P.stamp(w.time)['time']}", "week": meta["weeks"], "route": civic.SCENARIOS[meta["route"]][0], "seed": w.seed, "autonomy": LEVELS[w.autonomy][0]}


def view(w, meta: dict) -> dict:
    """The Life screen and everything the frame around it needs."""
    en = english(w.content)
    q = X.question(w, en)
    over = w.time >= end(meta)
    return {"time": X.time_of(w), "life": X.life(w, en), "question": q, "weekOver": over and q is None, "week": meta["weeks"], "settings": {"autonomy": w.autonomy, "autonomyName": LEVELS[w.autonomy][0], "route": meta["route"], "routeName": civic.SCENARIOS[meta["route"]][0], "auction": meta["auction"], "model": meta["model"], "seed": w.seed},
            "menu": X.menu(w, en) if q is None and not over and w.autonomy != "autonomous" else None}


# -- what the player can do -------------------------------------------------------------------------------------
def advance(w, meta, minutes: int = 15, **_) -> None:
    if minutes not in STEPS:
        raise Refused("Time moves in steps of 15 minutes to one day.")
    if w.pending:
        raise Refused("There is a decision to make first.")
    if w.time >= end(meta):
        raise Refused("The week is over. Read how it went before beginning the next one.")
    civic.run(w, min(w.time + minutes, end(meta)))


def act(w, meta, act: str = "", target: str = "", place: str = "", **_) -> None:
    me = w.vits[w.focus]
    name = W.PEOPLE[me.id]
    if w.autonomy == "autonomous":
        raise Refused(f"{name} is living without your help. Choose Hybrid or Directed to take part.")
    if w.pending:
        raise Refused("There is a decision to make first.")
    if w.time >= end(meta):
        raise Refused("The week is over.")
    en = english(w.content)
    menu = X.menu(w, en)
    if not any(o["act"] == act and o["target"] == target and (not place or o["place"] == place) for o in menu["options"]):
        why = next((x["reason"] for x in menu["unavailable"] if x["act"] == act), "This is no longer possible. The moment has passed.")
        raise Refused(why)
    other = w.vits.get(target)
    start, refused, alerts, fond = w.time, me.stats["refused"], len(w.alerts) and w.alerts[-1]["t"], list(me.rel_to(target)) if other else []
    control.command(w, "order", vit=me.id, act=act, target=target, place=place, now=True)
    order, doing, begun = me.queue[0] if me.queue else None, None, False
    limit = min(w.time + PATIENCE, end(meta))
    while w.time < limit and not w.pending:
        if not civic.run(w, min(w.time + 5, limit)):
            break
        waiting = any(x is order for x in me.queue)
        doing = w.acts.get(me.act)
        now = doing is not None and doing.key == act and (not target or target in doing.vits or doing.info.get("alvo") == target)
        begun = begun or now or not waiting and max(me.last.get(act, -1), me.last.get(f"{act}>{target}", -1)) >= start
        if now and doing.phase == "act" and doing.end - w.time > 60:      # a night, a shift: the order is under way and time is the player's again
            break
        if not waiting and not now:
            break
    words, b = W.ACTIONS[act], W.PEOPLE.get(target, "")
    if any(x is order for x in me.queue):
        meta["said"] = f"{name} is in the middle of something and will get to it: {X.act_label(act, target)[0].lower()}{X.act_label(act, target)[1:]}."
    elif me.stats["refused"] > refused:
        cold = other is not None and (me.rel_to(target)[0] < fond[0] or me.rel_to(target)[5] > fond[5])
        meta["said"] = f"{b} said no." if cold else f"{b or 'The other person'} could not be reached."
    elif doing is not None and doing.key == act and doing.phase == "travel":
        meta["said"] = f"{name} is on the way."
    elif begun:
        busy = doing is not None and doing.key == act and doing.phase == "act"
        meta["said"] = f"{name} is {words[1].format(b=b)}." if busy else f"{name} {words[2].format(b=b)}."
    elif w.alerts and w.alerts[-1]["t"] >= start and w.alerts[-1]["t"] != alerts and w.alerts[-1]["kind"] == "recusa" and w.alerts[-1]["vit"] == me.id:
        meta["said"] = X.refusal(w, w.alerts[-1], en)
    elif not w.pending:
        meta["said"] = f"Something else came up before {name} could do it."


def answer(w, meta, option: str = "", **_) -> None:
    en = english(w.content)
    q = X.question(w, en)
    if q is None:
        raise Refused("No decision is waiting.")
    chosen = next((o for o in q["options"] if o["id"] == option), None)
    if option and (chosen is None or not chosen["available"]):
        raise Refused(chosen["reason"] if chosen else "That was not one of the options.")
    t = w.time
    control.command(w, "answer", option=option)
    meta["choices"].append({"t": t, "person": q["person"], "title": q["title"], "label": chosen["label"] if chosen else "Left to them", "when": P.stamp(t)})
    del meta["choices"][:-400]
    name = W.PEOPLE[q["person"]]
    if not chosen:
        meta["said"] = f"You left the decision to {name}."
    elif q["kind"] == "voto":
        meta["said"] = f"{name} put a folded paper in the ballot box."
    elif q["kind"] == "resposta":
        meta["said"] = f"{name} said {'yes' if option == 'sim' else 'no'}."
    else:
        meta["said"] = f"{name}’s decision: {chosen['label'][0].lower()}{chosen['label'][1:]}."
    if w.time < end(meta) and not w.pending:
        civic.run(w, min(w.time + 5, end(meta)))


def autonomy(w, meta, level: str = "", **_) -> None:
    if level not in LEVELS:
        raise Refused("Choose Directed, Hybrid or Autonomous.")
    if w.pending and level == "autonomous":
        control.command(w, "answer", option="")
    control.command(w, "autonomy", autonomy=level, vit=w.focus)


def switch(w, meta, person: str = "", **_) -> None:
    if person not in W.PEOPLE:
        raise Refused("Nobody by that name lives in Port-Lune.")
    if w.pending:
        raise Refused(f"{W.PEOPLE[w.focus]} is in the middle of a decision. Answer, or leave it to them, before you go.")
    control.command(w, "autonomy", autonomy=w.autonomy, vit=person)


def stop(w, meta, **_) -> None:
    if w.pending:
        raise Refused("There is a decision to make first.")
    try:
        control.command(w, "stop", vit=w.focus)
    except control.CommandError:
        raise Refused("This cannot be interrupted now.") from None


def onward(w, meta, **_) -> None:
    if w.time < end(meta):
        raise Refused("This week is not over yet.")
    meta["weeks"] += 1


COMMANDS = {"advance": (advance, {"minutes": int}), "act": (act, {"act": str, "target": str, "place": str}), "answer": (answer, {"option": str}), "autonomy": (autonomy, {"level": str}), "switch": (switch, {"person": str}), "stop": (stop, {}), "onward": (onward, {})}


def command(w, meta: dict, data: dict) -> dict:
    """Carry out one validated command and describe what the accompanied person could notice of it."""
    kind = data.get("type")
    if not isinstance(kind, str) or kind not in COMMANDS:
        raise Refused("The game does not know this command.")
    run, shape = COMMANDS[kind]
    args = {k: v for k, v in data.items() if k != "type"}
    for k, v in args.items():
        if k not in shape or type(v) is not shape[k] or isinstance(v, str) and len(v) > 80:
            raise Refused("The command is not complete.")
    before = mark(w)
    meta.pop("said", None)
    run(w, meta, **args)
    return outcome(w, before, meta.pop("said", "")) if kind != "switch" else {"lines": [], "events": []}


def mark(w) -> dict:
    me = w.vits[w.focus]
    return {"who": me.id, "event": w.chronicle[-1]["id"] if w.chronicle else 0, "rel": {k: list(r) for k, r in me.rel.items()}, "memory": {m["id"] for m in me.memories}, "purse": w.ledger.balance(me.id), "t": w.time}


def outcome(w, before: dict, said: str = "") -> dict:
    """Visible consequences: what happened, what was felt about it, what will be remembered."""
    en, me = english(w.content), w.vits[before["who"]]
    events = [X.event(w, en, e) | ({"people": [me.id]} if e["scope"] == "private" and e["kind"] not in ("encontro", "segredo") else {}) for e in w.chronicle if e["id"] > before["event"] and X.visible(w, me, e)]
    lines = [{"kind": "note", "text": said, "people": []}] if said else []
    for m in me.memories:
        if m["id"] not in before["memory"]:
            lines.append({"kind": "memory", "text": en.memory(m), "people": [x for x in m["about"] if x in W.PEOPLE]})
    moved = []
    for k, r in me.rel.items():
        old = before["rel"].get(k, [0.0] * 7)
        d = (r[0] - old[0]) + .7 * (r[1] - old[1]) - .8 * (r[5] - old[5])
        if abs(d) >= .03 and k in W.PEOPLE:
            moved.append((abs(d), k, d))
    for _, k, d in sorted(moved, reverse=True)[:3]:
        size = "a little " if abs(d) < .1 else ""
        lines.append({"kind": "warm" if d > 0 else "cold", "text": f"{W.PEOPLE[me.id]} feels {size}{'closer to' if d > 0 else 'further from'} {W.PEOPLE[k]}.", "people": [k]})
    cents = w.ledger.balance(me.id) - before["purse"]
    if abs(cents) >= 100:
        lines.append({"kind": "money", "text": f"{'+' if cents > 0 else '−'}{abs(cents) / 100:.0f} crowns", "people": []})
    return {"lines": lines[:9 if w.time - before["t"] <= 180 else 5], "events": sorted(events, key=lambda e: -e["weight"])[:6], "minutes": w.time - before["t"]}
