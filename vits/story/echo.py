"""Memory with two sides, and the same gesture read differently by different people.

Version 0.2 keeps one signed value per memory. Here every memory has a good side and a bad side
that are never cancelled against each other: somebody can miss and dread the same person at
once, and that ambivalence is itself a number that makes people hesitate.

A *theme* is what a gesture is about (money, a promise, being shown in public...). A *reading*
is what that theme means to one person, with the memory it comes from. When Raul offers money,
Beatriz hears control, Vera hears an old promise, Tomás hears relief and a bit of shame: same
event, different experience.
"""
from __future__ import annotations

from ..psychology.memory import remember, salience
from ..simulation.clock import DAY
from . import terms as T
from .state import feel

THEMES_USED = ("dinheiro", "presente", "promessa", "publico", "segredo", "silencio", "elogio", "cuidado", "convite", "passado", "ciume", "desculpa")
# Tags of everyday memories that also speak about a theme.
ALSO = {"dinheiro": ("divida", "vitcoin", "aperto"), "presente": ("presente",), "promessa": ("promessa",), "publico": ("vergonha", "humilhacao", "orgulho"), "segredo": ("segredo", "traicao"),
        "silencio": ("solidao",), "elogio": ("orgulho",), "cuidado": ("cuidado", "familia"), "convite": ("amor", "rejeicao"), "passado": ("amor", "traicao"), "ciume": ("traicao", "rejeicao"),
        "desculpa": ("perdao", "culpa")}
MAX_PULL = 1.1
OTHERS = 0.35   # only with memory_roles: weight left to a memory about another person


def sides(m: dict) -> tuple[float, float]:
    """Good and bad side of a memory. Memories of version 0.2 have only one of them."""
    if "pos" in m:
        return m["pos"], m["neg"]
    return (m["val"], 0.0) if m["val"] >= 0 else (0.0, -m["val"])


class Echo:
    """What comes to mind about somebody and a subject: two separate pulls and the memories behind them."""
    __slots__ = ("pos", "neg", "good", "bad")

    def __init__(self, pos=0.0, neg=0.0, good=None, bad=None):
        self.pos, self.neg, self.good, self.bad = pos, neg, good, bad

    @property
    def ambivalence(self) -> float:
        """1 when both sides weigh the same, 0 when only one speaks."""
        total = self.pos + self.neg
        return 2 * min(self.pos, self.neg) / total * min(1.0, total) if total > 0.02 else 0.0

    @property
    def main(self):
        return self.good if self.pos >= self.neg else self.bad


NOTHING = Echo()


def recall(w, v, about: str = "", theme: str = "") -> Echo:
    """Memories that this person and this subject bring back. Cached until the memories change."""
    if not v.memories or not w.on["memory"]:
        return NOTHING
    cache, day = w.echoes, w.time // DAY + 1
    key = (v.id, about, theme)
    stamp = (day, len(v.memories), v.memories[-1]["id"], sum(m["n"] for m in v.memories))
    if w.p.echo_exact >= 0.5:      # uses stop being counted at 12, but the day of the last use still changes the answer
        stamp += (sum(m["last"] for m in v.memories),)
    got = cache.get(key)
    if got is not None and got[0] == stamp:
        return got[1]
    words = set((theme, *ALSO.get(theme, ()))) if theme else set()
    from . import roles
    roled = roles.on(w)
    pos = neg = best = worst = 0.0
    good = bad = None
    for m in v.memories:
        near = bool(about) and about in m["about"]
        same = bool(words) and not words.isdisjoint(m["tags"])
        if not (near or same):
            continue
        a, b = sides(m)
        part = 1.0
        if near and roled:
            part, a, b = roles.share(w, v, m, about)
            if part == 0.0:                     # only named here: the subject may still ring, the person does not
                if not same:
                    continue
                near, part, (a, b) = False, 1.0, sides(m)
        elif roled and about and m["about"]:   # what somebody else did teaches a little about the subject, not about this person
            part = OTHERS
        k = (1.25 if near and same else 0.9 if near else 0.34) * part * m["imp"] * m["conf"] * salience(m, day, w.p)
        pos += k * a
        neg += k * b
        if k * a > best:
            best, good = k * a, m
        if k * b > worst:
            worst, bad = k * b, m
    out = Echo(pos / (1 + MAX_PULL * pos), neg / (1 + MAX_PULL * neg), good, bad)
    cache[key] = (stamp, out)
    return out


def keep(w, v, text: str, pos: float, neg: float, importance: float, about=(), tags=(), cat: str = "", obj: str = "", act: str = "", witnesses=(), confidence: float = 1.0,
         source: str = "vivida", event: int | None = None) -> dict | None:
    """Store a memory with both sides. Its signed value stays available for version 0.2 rules."""
    m = remember(w, v, text, pos - neg, importance, about, tags, act, witnesses, event, confidence, source)
    if m is not None:
        m.update(pos=round(min(1.0, pos), 3), neg=round(min(1.0, neg), 3), cat=cat, obj=obj)
    return m


# -- readings ---------------------------------------------------------------------------------------------------
def own_reading(w, vid: str, theme: str, giver: str = "") -> dict | None:
    """The authored reading of a theme by somebody. Some of them only exist towards one person."""
    k = w.content.story.readings.get(vid, {}).get(theme)
    return k if k is not None and k.get("toward", giver) == giver else None


def sense(w, vid: str, theme: str, giver: str = "") -> dict:
    """What a theme means to somebody: the authored reading, or the common one."""
    return own_reading(w, vid, theme, giver) or w.content.story.themes[theme]


def appraise(w, x, giver: str, theme: str) -> tuple[float, float, dict]:
    """How x receives a gesture of ``giver``: (warmth it brings, weight it puts on, reading).

    Starts from the personal reading of the theme, moves with trust and scars, and then with
    what x has actually lived about this theme with this person and with anyone.
    """
    from .phases import mind
    k = sense(w, x.id, theme, giver)
    trust = 0.5 * (x.rel_to(giver)[1] + 1.0)
    echo = recall(w, x, giver, theme)
    pos = k["pos"] * (0.55 + 0.65 * trust) + 0.25 * echo.pos
    neg = k["neg"] * (1.30 - 0.80 * trust) + 0.30 * feel(w, x.id, giver, T.SCAR) + 0.25 * echo.neg
    if theme == "dinheiro":  # whoever values autonomy hears a price in every banknote
        neg += w.p.gift_suspicion * 0.16 * max(0.0, mind(w, x)[1][4] - 0.35)
    return min(1.0, pos), min(1.0, neg), k


def awaken(w, v, about: str = "", theme: str = "", amount: float = 1.0) -> dict | None:
    """An object, a place or a sentence brings an old memory back to the surface."""
    from ..psychology.memory import reinforce
    m = recall(w, v, about, theme).main
    if m is not None:
        for _ in range(max(1, round(amount))):
            reinforce(w, v, m)
    return m
