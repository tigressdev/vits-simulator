"""What the accompanied person knows about finding somebody: addresses, numbers, workplaces, events and who could introduce them.

Nothing here looks at where another person really is. A route is what this person could try; whether it works is found out on arrival.
"""
from __future__ import annotations

from vits import vocab as V
from vits.simulation import clock
from vits.society import schedule

from ..api import people as P
from ..localisation import english, words as W

NEAR = .22                  # familiarity from which the engine itself lets people call and visit each other
SIGHT = .02                 # below it, two people have never met
CALLS = (450, 1350)         # minutes of the day in which a telephone may ring
VISITS = (510, 1230)        # and in which one may knock at a door
STAFF = {"lugar.laboratorio": "Only people who work in the north wing go in.", "lugar.varela": "The Varelli offices receive staff only.", "lugar.escola": "Outside school events, only pupils and staff go in.", "lugar.pensao": "The rooms of the guesthouse are private."}
EVENTS = ("ritual", "assembleia", "convivio")


def state(meta: dict) -> dict:
    return meta.setdefault("agency", {"n": 0, "queue": [], "done": [], "contacts": {}, "learned": {}, "asked": {}, "errands": [], "news": []})


# -- knowledge ------------------------------------------------------------------------------------------------
def related(w, me, x) -> bool:
    return me.home == x.home or bool(P.kin(w, me.id, x.id))


def acquainted(w, me, x) -> bool:
    return related(w, me, x) or me.rel_to(x.id)[V.FAMILIARITY] > SIGHT


def _given(meta, me, x, what: str) -> bool:
    return what in state(meta)["contacts"].get(f"{me.id}>{x.id}", ())


def has_number(w, meta, me, x) -> bool:
    """Both own a telephone, and one way or another the number was given."""
    return bool(me.phone and x.phone) and (related(w, me, x) or me.rel_to(x.id)[V.FAMILIARITY] >= NEAR or _given(meta, me, x, "phone"))


def has_address(w, meta, me, x) -> bool:
    return related(w, me, x) or me.rel_to(x.id)[V.FAMILIARITY] >= NEAR or _given(meta, me, x, "address")


def give(meta, a, b) -> list[str]:
    """Two people exchange what they have: numbers if both own a telephone, otherwise addresses."""
    what = "phone" if a.phone and b.phone else "address"
    for one, two in ((a, b), (b, a)):
        row = state(meta)["contacts"].setdefault(f"{one.id}>{two.id}", [])
        if what not in row:
            row.append(what)
    return [what]


def staff_only(w, me, place: str) -> str:
    """Why this person may not simply walk into a place, or ''."""
    if place not in STAFF:
        return ""
    own = [me, *(w.vits[r] for r in w.houses[me.home].residents)]
    if any(v.job and v.job["active"] and v.job["place"] == place for v in own) or place == schedule.SCHOOL_PLACE and 6 <= me.age < 18:
        return ""
    return STAFF[place]


def workplace(w, me, x) -> str:
    """A counter, a stall or an office where anybody may ask for this person. Jobs are public knowledge in a small town."""
    j = x.job
    return j["place"] if j and j["active"] and j["place"].startswith("lugar.") and not staff_only(w, me, j["place"]) else ""


def shift_from(w, x, t: int) -> tuple[int, int] | None:
    """The shift going on at ``t`` or the next one of the week."""
    for d in range(8):
        s = schedule.shift_on(x, t - t % clock.DAY + d * clock.DAY)
        if s and s[1] - 45 > t:
            return s[0], s[1]
    return None


def within(t: int, hours: tuple[int, int]) -> bool:
    return hours[0] <= t % clock.DAY <= hours[1]


def travel(w, me, place: str) -> int:
    return w.content.travel(me.place or me.home, place)


def route(w, meta, me, x, call: bool) -> dict:
    """One honest way to get to somebody. how: here | call | work | over | home | none; at: when it becomes possible."""
    t = w.time
    if me.place and me.place == x.place:
        return {"how": "here", "place": me.place, "travel": 0, "at": 0}
    if call and has_number(w, meta, me, x):
        return {"how": "call", "place": me.place or me.home, "travel": 0, "at": 0 if within(t, CALLS) else _next(t, CALLS[0] + 30)}
    job = workplace(w, me, x)
    go = travel(w, me, job) if job else 0
    s = shift_from(w, x, t + go) if job else None
    if s and s[0] - 5 <= t + go:
        return {"how": "work", "place": job, "travel": go, "at": 0}
    if has_number(w, meta, me, x):
        return {"how": "over", "place": x.home, "travel": travel(w, me, x.home), "at": 0 if within(t, VISITS) else _next(t, VISITS[0] + 30)}
    if has_address(w, meta, me, x):
        return {"how": "home", "place": x.home, "travel": travel(w, me, x.home), "at": 0 if within(t, VISITS) else _next(t, VISITS[0] + 30)}
    if s:
        return {"how": "work", "place": job, "travel": go, "at": max(t, s[0] + 15 - go)}
    return {"how": "none", "place": "", "travel": 0, "at": 0}


def _next(t: int, minute: int) -> int:
    day = t - t % clock.DAY
    return day + minute if day + minute > t else day + clock.DAY + minute


def mutual(w, me, x) -> list[str]:
    """People who could introduce them: known to this person, and visibly connected to the other one."""
    out = []
    for m in w.vits.values():
        if m.id in (me.id, x.id) or m.age < 12 or m.id in w.story["away"] or not related(w, me, m) and me.rel_to(m.id)[V.FAMILIARITY] < NEAR or not related(w, m, x) and m.rel_to(x.id)[V.FAMILIARITY] < NEAR:
            continue
        colleagues = m.job and x.job and m.job["active"] and x.job["active"] and m.job["place"] == x.job["place"]
        if m.home == me.home or related(w, m, x) or colleagues:      # one asks at home first; elsewhere, only where the link is there for all to see
            out.append((-me.rel_to(m.id)[V.TRUST] - .5 * me.rel_to(m.id)[V.AFFECTION], m.id))
    return [k for _, k in sorted(out)][:4]


# -- occasions ------------------------------------------------------------------------------------------------
def title(w, g: dict) -> str:
    from ..api.views import occasion
    return occasion(w, english(w.content), g["label"])


def events(w, me) -> list[dict]:
    """Gatherings of the next days that are announced, or to which this person was invited."""
    out = []
    for g in w.gatherings.values():
        if g["kind"] not in EVENTS or g["state"] not in ("marcado", "acontecendo") or g["start"] - w.time > 8 * clock.DAY or w.time + travel(w, me, g["place"]) > g["end"] - 25:
            continue
        asked = me.id in g["invited"]
        if not asked and (g["kind"] == "convivio" and (not me.adult or g["place"].startswith("casa.")) or g["kind"] == "assembleia" and me.age < 14 or me.age < 6):
            continue
        out.append(g)
    return sorted(out, key=lambda g: (g["start"], g["id"]))


def when(t: int) -> str:
    s = P.stamp(t)
    return f"{s['weekday']} at {s['time']}"


def hours_of(x) -> str:
    """Working days and hours, as printed on a door."""
    j = x.job
    days = [W.DAYS[d] for d in j["days"]]
    return f"{', '.join(days[:-1])} and {days[-1]}" * (len(days) > 1) + days[0] * (len(days) == 1) + f", {clock.hhmm(round(j['start'] * 60))} to {clock.hhmm(round(j['end'] * 60))}"
