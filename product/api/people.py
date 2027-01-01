"""Shared readings of a person: kinship, place, mood. Nothing here changes the world."""
from __future__ import annotations

from vits import vocab as V
from vits.api import views as lab
from vits.simulation import clock
from vits.society import schedule

from ..localisation import words as W

DAY = clock.DAY
MOODS = {  # strongest departure from the person's own baseline -> (noun for the card, sentence)
    "satisfaction": ("Content", "In good spirits"), "frustration": ("Frustrated", "Close to losing patience"), "loneliness": ("Lonely", "Feeling the lack of company"), "stress": ("Tense", "Carrying too much at once"),
    "confidence": ("Confident", "Sure of the ground underfoot"), "jealousy": ("Jealous", "Comparing, and not enjoying it"), "hope": ("Hopeful", "Expecting something good"), "boredom": ("Restless", "In need of something new"),
    "rejection": ("Hurt", "Still hearing a no"), "safety": ("At ease", "Nothing to guard against"),
}
NEED_WORDS = {"hunger": ("Starving", "Could eat", "Well fed"), "energy": ("Exhausted", "Tired", "Rested"), "hygiene": ("Needs a wash", "Fresh enough", "Fresh"), "bladder": ("Urgent", "Soon", "Fine"), "social": ("Lonely", "Could use company", "Good company"), "fun": ("Bored stiff", "Could use some fun", "Entertained")}


def stamp(t: int) -> dict:
    """A moment as the player reads it."""
    return {"t": t, "day": clock.day_of(t), "weekday": W.DAYS[clock.weekday(t)], "time": clock.hhmm(t)} if t >= 0 else {"t": t, "day": 0, "weekday": "", "time": "", "ago": ago(-t)}


def ago(minutes: int) -> str:
    years = minutes / (DAY * 365.25)
    return f"{years:.0f} years ago" if years >= 1.5 else "A year ago" if years >= .9 else f"{max(2, round(years * 12))} months ago" if years > .12 else "Some weeks ago"


def kin(w, a: str, b: str) -> str:
    """What b is to a, read from the family tree. Only what the family itself knows."""
    x, y = w.vits[a], w.vits[b]
    f = y.card.get("gender") == "f"
    up = lambda p: [w.vits[i] for i in p.parents if i in w.vits]  # noqa: E731
    ids = lambda people: {p.id for p in people}  # noqa: E731
    if [a, b] in w.couples or [b, a] in w.couples:
        return W.KIN["spouse"][not f]
    if b in ids(up(x)):
        return W.KIN["parent"][not f]
    if a in ids(up(y)):
        return W.KIN["child"][not f]
    if set(x.parents) & set(y.parents):
        return W.KIN["sibling"][not f]
    if b in ids(g for p in up(x) for g in up(p)):
        return W.KIN["grandparent"][not f]
    if a in ids(g for p in up(y) for g in up(p)):
        return W.KIN["grandchild"][not f]
    if any(set(p.parents) & set(y.parents) for p in up(x)):
        return W.KIN["pibling"][not f]
    if any(set(p.parents) & set(x.parents) for p in up(y)):
        return W.KIN["nibling"][not f]
    if any(set(p.parents) & set(q.parents) for p in up(x) for q in up(y)):
        return W.KIN["cousin"][not f]
    return "relative" if x.house == y.house else ""


def face(w, v) -> str:
    """Which of the drawn expressions fits."""
    if v.asleep:
        return "asleep"
    m = lab.face(w, v)["mouth"]
    return "glad" if m > .32 else "troubled" if m < -.28 else "calm"


def mood(w, v) -> dict:
    rows = lab.feelings_view(w, v)
    top = max(rows, key=lambda r: r["value"] - r["rest"])
    if top["value"] - top["rest"] < .06:
        return {"word": "Steady", "text": "An ordinary day, so far"}
    word, text = MOODS[top["id"]]
    return {"word": word, "text": text}


def activity(w, v) -> str:
    """What a person is doing, as somebody in the same room would say it."""
    act = w.acts.get(v.act)
    if act is None:
        return "waiting for a decision" if w.pending and w.pending.get("vit") == v.id else "deciding what to do next"
    if act.phase == "travel":
        return f"on the way {'home' if act.place == v.home else 'to ' + place(act.place).replace('The ', 'the ', 1)}"
    words = W.ACTIONS.get(act.key)
    others = [x for x in act.vits if x != v.id and x in W.PEOPLE]
    if words is None:
        return "busy"
    if act.key == "projeto":
        return "working on a project"
    return words[1].format(b=W.PEOPLE[others[0]] if others else "somebody")


def place(pid: str) -> str:
    return W.PLACES[pid][0] if pid in W.PLACES else "On the way"


def there(pid: str) -> str:
    """The name inside a sentence: the market, Royal Station."""
    return article(place(pid))


def article(name: str) -> str:
    return "the " + name[4:] if name.startswith("The ") else name


def usual(w, v) -> str:
    """Working hours are public knowledge. Anything else about somebody's whereabouts is not."""
    s = schedule.shift_on(v, w.time)
    return f"Usually {W.PLACES[s[2]][1]} at this hour" if s and s[0] <= w.time <= s[1] and s[2] in W.PLACES else ""


def sees(w, me, other) -> bool:
    """Whether ``me`` can see ``other`` at this moment."""
    return bool(me.place) and me.place == other.place and not me.asleep


def adult(w, a: str, b: str) -> bool:
    return w.vits[a].adult and w.vits[b].adult


def words_of(r) -> list[str]:
    """Plain words for how somebody feels about another person. Thresholds are presentation only."""
    out = []
    if r[V.AFFECTION] > .6:
        out.append("deeply fond")
    elif r[V.AFFECTION] > .25:
        out.append("fond")
    elif r[V.AFFECTION] < -.2:
        out.append("dislike")
    if r[V.TRUST] > .55:
        out.append("trusting")
    elif r[V.TRUST] < -.1:
        out.append("distrustful")
    if r[V.ATTRACTION] > .35:
        out.append("attracted")
    if r[V.ADMIRATION] > .55:
        out.append("admiring")
    if r[V.RESENTMENT] > .3:
        out.append("resentful")
    return out or (["barely acquainted"] if r[V.FAMILIARITY] < .3 else ["cordial"])
