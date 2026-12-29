"""The situation of one person at the instant of a decision, computed once and then only read."""
from __future__ import annotations

from ..biology.body import discomfort
from ..biology.sleep import circadian
from ..economy.household import owed
from ..psychology import drives, emotions, impulses, memory
from ..simulation.clock import DAY, weekday
from ..society import schedule
from ..vocab import BLADDER, ENERGY, HUNGER, SOCIAL

EMPTY: dict = {}


def appetite(social: float) -> float:
    """Appetite for company: 1 at a social level of 45, almost gone at 83, a little extra when lonely."""
    return max(0.05, min(1.15, (85.0 - social) / 40.0))


class Moment:
    __slots__ = ("t", "hour", "wd", "needs", "disc", "push", "emo", "tilt", "person", "theme", "purse", "cash", "tight",
                 "shift", "in_shift", "horizon", "night", "critical", "guilt", "wanted", "queue", "duty", "company", "wants", "tagged")

    def __init__(self, w, v):
        p, t, on = w.p, w.time, w.on
        self.t, self.hour, self.wd = t, (t % DAY) / 60, weekday(t)
        self.needs = v.needs
        self.disc = [discomfort(x, p.need_curve) for x in v.needs]
        self.push = drives.push(v, t, p, on["drives"])
        if on["emotions"]:
            self.emo = emotions.at(v, t)
            self.tilt = emotions.tilt(self.emo, v._cache.baseline, p.emotion_weight)
        else:
            self.emo = v._cache.baseline
            self.tilt = EMPTY
        self.person, self.theme = memory.recall(w, v) if on["memory"] else (EMPTY, EMPTY)
        self.purse = w.ledger.balance(v.id)
        self.cash = w.ledger.balance(v.home)
        # how much money matters right now: 0 comfortable .. 1 cornered
        debt = owed(w, v.id) + (owed(w, v.home) if v.adult else 0)
        cushion = self.purse + 0.5 * self.cash
        self.tight = max(0.0, min(1.0, 0.15 + (debt + 600 - cushion) / 6000)) if cushion < 6600 + debt else 0.0
        self.shift = schedule.shift_on(v, t)
        self.in_shift = bool(self.shift and self.shift[0] - 5 <= t < self.shift[1] - 20)
        self.horizon = schedule.horizon(w, v, t)
        self.night = circadian(t, v._cache.shift)
        low = [(v.needs[i], i) for i in (BLADDER, HUNGER, ENERGY) if v.needs[i] < p.need_critical]
        self.critical = min(low)[1] if low else None
        self.guilt = EMPTY
        self.wanted = {x["match"]["target"] for x in v.wants if "target" in x["match"]} if on["wants"] else EMPTY
        # wants indexed by action, and theme memories averaged per action (filled on demand by utility.py)
        self.wants: dict[str, list] = {}
        self.tagged: dict[int, float] = {}
        if on["wants"]:
            for x in v.wants:
                for a in x["match"].get("action", ("cena",)):
                    self.wants.setdefault(a, []).append(x)
        self.queue = False
        self.company = appetite(v.needs[SOCIAL])
        # how binding a commitment feels to this person
        self.duty = 0.5 + 0.8 * v.traits[1] + 0.2 * v.traits[5]

    def urge(self, v, kind: str) -> float:
        return impulses.strength(v, kind, self.t)
