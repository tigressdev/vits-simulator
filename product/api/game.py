"""One campaign: how it begins, what the player may ask of it, and what changed afterwards. The engine does all the living."""
from __future__ import annotations

from vits.experiments.v04 import ARMS, build
from vits.simulation import clock, control
from vits.simulation.scenario import content_for

from .. import agency as A, civic
from ..localisation import english, words as W
from . import people as P, views as X

LEVELS = {"directed": ("Directed", "They wait for your word."), "hybrid": ("Hybrid", "They live, and ask you about what matters."), "autonomous": ("Autonomous", "They live alone. You watch.")}
STEPS = (15, 30, 60, 180, 720, 1440)
SEEDS = 1_000_000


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
            and ("agency" not in meta or A.valid(meta["agency"])) and meta.get("route") in civic.SCENARIOS and meta.get("model") in civic.MODELS and meta.get("first") in W.PEOPLE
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
            "queue": A.view(w, meta), "menu": X.menu(w, en) if q is None and not over and w.autonomy != "autonomous" else None}


# -- what the player can do -------------------------------------------------------------------------------------
def advance(w, meta, minutes: int = 15, **_) -> None:
    if minutes not in STEPS:
        raise Refused("Time moves in steps of 15 minutes to one day.")
    if w.pending:
        raise Refused("There is a decision to make first.")
    if w.time >= end(meta):
        raise Refused("The week is over. Read how it went before beginning the next one.")
    A.run(w, meta, min(w.time + minutes, end(meta)))


def present(w, meta) -> None:
    """Whether the player may ask for something at this moment."""
    if w.autonomy == "autonomous":
        raise Refused(f"{W.PEOPLE[w.focus]} is living without your help. Choose Hybrid or Directed to take part.")
    if w.pending:
        raise Refused("There is a decision to make first.")
    if w.time >= end(meta):
        raise Refused("The week is over.")


def see_through(w, meta, item: dict) -> None:
    """Let time pass for as long as one request takes, and no longer. A night or a shift only needs to have begun."""
    tried = item["tries"]

    def over() -> bool:
        if not any(x is item for x in A.state(meta)["queue"]):
            return True
        if item["state"] == "waiting" and item["tries"] > tried and item["at"] > w.time:        # nobody answered: the time until the next attempt belongs to the player
            return True
        doing = w.acts.get(w.vits[w.focus].act)
        return item["what"] == "own" and item["state"] == "acting" and doing is not None and doing.phase == "act" and doing.end - w.time > 60
    while w.time < end(meta) and not w.pending and not over():
        if not A.run(w, meta, end(meta), over):
            break
    if any(x is item for x in A.state(meta)["queue"]) and item["what"] == "own" and item["state"] != "waiting" and not w.pending:
        meta["said"] = f"{W.PEOPLE[w.focus]} is {W.ACTIONS[item['own'][0]][1].format(b=W.PEOPLE.get(item['own'][1], ''))}."


def act(w, meta, act: str = "", target: str = "", place: str = "", now: bool = True, **_) -> None:
    """One of the things that the accompanied person could do of their own accord."""
    present(w, meta)
    menu = X.menu(w, english(w.content))
    if not any(o["act"] == act and o["target"] == target and (not place or o["place"] == place) for o in menu["options"]):
        why = next((x["reason"] for x in menu["unavailable"] if x["act"] == act), "This is no longer possible. The moment has passed.")
        raise Refused(why)
    item = ask(A.add, w, meta, "own", target, now=now, own=(act, target, place))
    if now:
        see_through(w, meta, item)
    else:
        meta["said"] = f"In the queue: {A.title(w, item)[0].lower()}{A.title(w, item)[1:]}."


def ask(fn, *args, **more):
    try:
        return fn(*args, **more)
    except A.No as e:
        raise Refused(str(e)) from None


def intend(w, meta, what: str = "", target: str = "", via: str = "", place: str = "", now: bool = True, **_) -> None:
    """Something the player wants, whether or not it had crossed this person's mind."""
    present(w, meta)
    item = ask(A.intend, w, meta, what, target, via, place, now)
    soon = now and not item["at"] and not item["gid"]
    if soon:
        see_through(w, meta, item)
    else:
        meta["said"] = f"In the queue: {A.title(w, item)}."


def carry(w, meta, item: int = 0, **_) -> None:
    """Follow one request of the queue to its end."""
    present(w, meta)
    queue = A.state(meta)["queue"]
    it = next((x for x in queue if x["id"] == item or not item), None)
    if it is None:
        raise Refused("This is no longer in the queue." if item else "The queue is empty.")
    see_through(w, meta, it)


def cancel(w, meta, item: int = 0, **_) -> None:
    if w.pending:
        raise Refused("There is a decision to make first.")
    meta["said"] = ask(A.cancel, w, meta, item)


def reorder(w, meta, item: int = 0, up: bool = True, **_) -> None:
    ask(A.reorder, w, meta, item, up)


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
        A.run(w, meta, min(w.time + 5, end(meta)))


def autonomy(w, meta, level: str = "", **_) -> None:
    if level not in LEVELS:
        raise Refused("Choose Directed, Hybrid or Autonomous.")
    if w.pending and level == "autonomous":
        control.command(w, "answer", option="")
    if level == "autonomous":
        A.leave(w, meta)
    control.command(w, "autonomy", autonomy=level, vit=w.focus)


def switch(w, meta, person: str = "", **_) -> None:
    if person not in W.PEOPLE:
        raise Refused("Nobody by that name lives in Port-Lune.")
    if w.pending:
        raise Refused(f"{W.PEOPLE[w.focus]} is in the middle of a decision. Answer, or leave it to them, before you go.")
    if person != w.focus:
        A.leave(w, meta)
    control.command(w, "autonomy", autonomy=w.autonomy, vit=person)


def stop(w, meta, **_) -> None:
    if w.pending:
        raise Refused("There is a decision to make first.")
    under_way = next((x for x in A.state(meta)["queue"] if x["state"] != "waiting"), None)
    if under_way:
        meta["said"] = ask(A.cancel, w, meta, under_way["id"])
        return
    try:
        control.command(w, "stop", vit=w.focus)
    except control.CommandError:
        raise Refused("This cannot be interrupted now.") from None


def onward(w, meta, **_) -> None:
    if w.time < end(meta):
        raise Refused("This week is not over yet.")
    meta["weeks"] += 1


COMMANDS = {"advance": (advance, {"minutes": int}), "act": (act, {"act": str, "target": str, "place": str, "now": bool}), "intend": (intend, {"what": str, "target": str, "via": str, "place": str, "now": bool}), "carry": (carry, {"item": int}), "cancel": (cancel, {"item": int}), "reorder": (reorder, {"item": int, "up": bool}), "answer": (answer, {"option": str}), "autonomy": (autonomy, {"level": str}), "switch": (switch, {"person": str}), "stop": (stop, {}), "onward": (onward, {})}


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
    news = A.state(meta)["news"]
    news.clear()
    run(w, meta, **args)
    told = [dict(n) for n in news]
    news.clear()
    return outcome(w, before, meta.pop("said", ""), told) if kind != "switch" else {"lines": [], "events": []}


def mark(w) -> dict:
    me = w.vits[w.focus]
    return {"who": me.id, "event": w.chronicle[-1]["id"] if w.chronicle else 0, "rel": {k: list(r) for k, r in me.rel.items()}, "memory": {m["id"] for m in me.memories}, "purse": w.ledger.balance(me.id), "t": w.time}


def outcome(w, before: dict, said: str = "", told=()) -> dict:
    """Visible consequences: what happened, what was felt about it, what will be remembered."""
    en, me = english(w.content), w.vits[before["who"]]
    events = [X.event(w, en, e) | ({"people": [me.id]} if e["scope"] == "private" and e["kind"] not in ("encontro", "segredo") else {}) for e in w.chronicle if e["id"] > before["event"] and X.visible(w, me, e)]
    lines = [{"kind": "note", "text": said, "people": []}] * bool(said) + list(told)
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
