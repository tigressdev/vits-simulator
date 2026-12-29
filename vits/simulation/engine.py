"""The event loop. Pops events in order and hands each one to the module that owns it.

``advance(w, until)`` may be called with any slicing of time: results are identical because
nothing happens between events and reading the world never changes it. The loop stops early
only when a decision waits for the player (``w.pending``).
"""
from __future__ import annotations

from ..behavior import activities, deciding
from ..biology import sleep
from ..economy import household, market
from ..narrative import director, life
from ..psychology import emotions, impulses
from ..society import encounters, institutions, politics
from .clock import DAY, day_of, weekday
from .scheduler import P_WORLD

CONTEXT_EVERY = impulses.REFRESH
TRAIN_NIGHTS = 3
TRAIN_MINUTE = 160  # 02:40


def open_world(w) -> None:
    """First minute of a scenario: everybody is asleep at home and the calendar starts."""
    w.rng.day = day_of(w.time)
    market.start(w)
    politics.start(w)
    director.start(w)
    for vid in sorted(w.vits):
        v = w.vits[vid]
        impulses.start(w, v)
        if w.on["wants"]:
            life.wants(w, v)
    if not w.on["impulses"]:
        impulses.pause_all(w)
    for house in w.houses.values():
        household.assign_beds(w, house)
        info = w.content.houses[house.id]
        house.expected_cost = round(100 * info["fixed"]) + household.station_fee(w) + 2 * household.food_price(w) * len(house.residents)
    for vid in sorted(w.vits):
        activities.sleep_in(w, w.vits[vid])
    institutions.weekly(w)
    director.daily(w)
    w.agenda.at(w.time, "context", {}, P_WORLD)
    w.agenda.at(DAY + 5 * 60, "daily", {}, P_WORLD)
    w.agenda.at(DAY + TRAIN_MINUTE, "train", {}, P_WORLD)


def advance(w, until: int) -> bool:
    """Process every event up to and including minute ``until``. False when a player decision is pending."""
    agenda = w.agenda
    while w.pending is None:
        t = agenda.peek_time()
        if t is None or t > until:
            w.time = max(w.time, until)
            return True
        t, kind, data = agenda.pop()
        w.time = t
        w.rng.day = t // DAY + 1
        HANDLERS[kind](w, data)
    return False


def run_days(w, days: float) -> bool:
    return advance(w, w.time + round(days * DAY))


# -- world events ----------------------------------------------------------------------------------------
def _daily(w, data) -> None:
    market.daily(w)
    household.daily(w)
    politics.daily(w)
    politics.spread_public(w)
    if weekday(w.time) == 0:
        institutions.weekly(w)
        politics.roster(w)
    for vid in sorted(w.vits):
        life.daily(w, w.vits[vid])
    if w.story is not None:
        from ..story import hooks
        hooks.daily(w)
    director.daily(w)
    _diary(w)
    w.agenda.at(w.time + DAY, "daily", {}, P_WORLD)


def _diary(w) -> None:
    """One line per day for the charts: cheap totals, never read by the simulation."""
    from ..biology.body import read
    needs = [read(v, w.time, w.p) for v in w.vits.values()]
    n = max(1, len(needs))
    w.stats.setdefault("days", []).append({
        "day": day_of(w.time), "needs": [round(sum(x[i] for x in needs) / n, 2) for i in range(6)],
        "wealth": {h: round(sum(w.ledger.balance(a) for a in (h, *w.houses[h].members)) / 100, 2) for h in w.houses},
        "crack": w.city["crack"], "repair": round(w.city["repair"], 4), "vitcoin": w.market["price"],
        "debt": round(sum(d["amount"] for d in w.debts) / 100, 2)})
    del w.stats["days"][:-400]


def _context(w, data) -> None:
    if w.on["impulses"]:
        for vid in sorted(w.vits):
            impulses.refresh(w, w.vits[vid])
        if w.story is not None:
            from ..story import hooks
            hooks.context(w)
    w.agenda.at(w.time + CONTEXT_EVERY, "context", {}, P_WORLD)


def _urge(w, data) -> None:
    impulses.fire(w, w.vits[data["v"]], data["k"])


def _train(w, data) -> None:
    """The night train: whoever sleeps lightly, near the line, in a poor bed, may wake up."""
    reg = w.content.registry
    loud = max(0.2, reg.draw("ruido.trem", w.rng))
    woken = []
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if not v.asleep or not w.on["sleep_noise"]:
            continue
        act = w.acts[v.act]
        noise = w.content.places[act.place].get("noise", 0.4)
        thing = household.thing(w.houses[act.house], act.thing) if act.house else None
        insulation = w.content.objects[thing.type].get("insulation", 0.0) if thing else 0.0
        if w.rng.uniform("trem", vid) < sleep.arousal_probability(w.p, v.body, min(1.0, noise * loud), insulation):
            woken.append(v)
    for v in woken:
        place = v.place
        activities.interrupt(w, v, "barulho")
        minutes = max(4, round(reg.draw("sono.latencia", w.rng, v.id)))
        emotions.feel(w, v, {"stress": 0.07, "frustration": 0.05})
        v.stats["woken"] += 1
        if minutes > 25:
            activities.note(w, v, "sono_ruim", -0.3, 0.32, ("sono",))
        activities.perform(w, [v], w.content.actions["insone"], place, minutes, {})
    w.tell("trem", w.content.templates["news"]["trem"].format(hora="02h40"), [v.id for v in woken], "lugar.estacao", 0.3, "private", ["sono"])
    w.agenda.at(w.time + TRAIN_NIGHTS * DAY, "train", {}, P_WORLD)


def _gather_open(w, data) -> None:
    institutions.open_gathering(w, data["g"])
    g = w.gatherings[data["g"]]
    if g["kind"] == "cena":
        w.agenda.at(w.time + 2, "scene_open", {"s": g["ref"], "n": 0})


def _story(kind: str):
    """Events that only the relationship layer creates."""
    def handler(w, data) -> None:
        from ..story import hooks
        hooks.HANDLERS[kind](w, data)
    return handler


HANDLERS = {
    **{k: _story(k) for k in ("story_urge", "story_letter", "story_word", "story_visitor", "story_departure")},
    "free": deciding.free_event,
    "arrive": lambda w, d: activities.arrive(w, w.acts[d["a"]]),
    "act_end": lambda w, d: activities.finish(w, w.acts[d["a"]]),
    "meal": lambda w, d: encounters.sit_down(w, w.houses[d["h"]], d["v"], d["d"]),
    "urge": _urge,
    "context": _context,
    "daily": _daily,
    "train": _train,
    "misfortune": lambda w, d: household.misfortune(w, w.houses[d["h"]]),
    "gather_open": _gather_open,
    "gather_close": lambda w, d: institutions.close_gathering(w, d["g"]),
    "scene_call": lambda w, d: director.call(w, d["s"], d["t"]),
    "scene_open": lambda w, d: director.open_scene(w, d["s"], d["n"]),
    "scene_stage": lambda w, d: director.run_stage(w, d["s"], d["k"]),
    "assembly_call": lambda w, d: politics.announce(w, d["t"]),
    "vote_intent": lambda w, d: politics.intend(w),
    "vote_open": lambda w, d: politics.open_vote(w),
    "vote_close": lambda w, d: politics.close_vote(w),
}


# -- integrity -------------------------------------------------------------------------------------------
def problems(w) -> list[str]:
    """Invariants that must hold at any instant. Used by tests, the laboratory and long runs."""
    from ..biology.body import read
    from ..psychology.memory import LIMIT
    out = list(w.ledger.problems())
    waiting = {d["v"] for (_, _, _, kind, d) in w.agenda._live.values() if kind == "free"}
    seated = {x for (_, _, _, kind, d) in w.agenda._live.values() if kind == "meal" for x in d["v"]}
    held = {w.pending["vit"], w.pending.get("from", "")} if w.pending else set()
    for v in w.vits.values():
        if any(not 0 <= x <= 100 for x in read(v, w.time, w.p)):
            out.append(f"{v.id}: necessidade fora de 0..100")
        if v.act is None and v.id not in waiting and v.id not in seated and v.id not in held:
            out.append(f"{v.id}: parado sem próximo evento")
        if v.act is not None and (v.act not in w.acts or v.id not in w.acts[v.act].vits):
            out.append(f"{v.id}: atividade inexistente")
        if v.place and v.id not in w.at[v.place]:
            out.append(f"{v.id}: presença inconsistente")
        if len(v.memories) > LIMIT:
            out.append(f"{v.id}: memórias demais")
        if any(not 0 <= x <= 1 for x in (*v.traits, *v.drives, *v.emotions)):
            out.append(f"{v.id}: atributo fora de 0..1")
        for o, r in v.rel.items():
            if o == v.id:
                out.append(f"{v.id}: vínculo consigo")
            if not (-1 <= r[0] <= 1 and -1 <= r[1] <= 1) or any(not 0 <= x <= 1 for x in r[2:]):
                out.append(f"{v.id}->{o}: vínculo fora dos limites")
            if r[2] > 0 and (not v.adult or not w.vits[o].adult):
                out.append(f"{v.id}->{o}: atração envolvendo menor")
    for h in w.houses.values():
        if h.pantry < -1e-9 or h.portions < 0:
            out.append(f"{h.id}: despensa negativa")
        for t in h.things:
            if len(t.users) > w.content.objects[t.type]["capacity"]:
                out.append(f"{h.id}/{t.type}: gente demais")
            for x in t.users:
                if w.vits[x].act is None or w.acts[w.vits[x].act].thing != t.id:
                    out.append(f"{h.id}/{t.type}: usuário fantasma {x}")
    for d in w.debts:
        if d["amount"] <= 0:
            out.append(f"dívida {d['id']} sem valor")
    if w.story is not None:
        from ..story import hooks
        out += hooks.problems(w)
    return out
