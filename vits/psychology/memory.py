"""Episodic memory, knowledge and subjective versions of the same event.

An *event* is objective and lives in the chronicle. A *memory* belongs to one person: same
event, own valence, own words. *Knowledge* of a fact is separate from both and records where
it came from. Nobody remembers or knows something without having lived, seen or heard it.

Forgetting follows a power law (Rubin & Wenzel, 1996): slower for important episodes, slower
again each time the memory takes part in a choice. Important memories keep a floor, so the
stories a person tells about themselves do not evaporate in a week.
"""
from __future__ import annotations

DAY = 1440
LIMIT = 40


def salience(m: dict, day: int, p) -> float:
    """0..1. Uses whole days, so it is a pure function of (memory, day) and safe to cache."""
    floor = 0.55 * m["imp"] ** 2
    age = max(0, day - (m["last"] // DAY + 1))
    tau = p.memory_tau_days * (0.5 + 3.0 * m["imp"]) * (1.0 + 0.5 * m["n"])
    return floor + (1.0 - floor) * (1.0 + age / tau) ** (-p.memory_beta)


def remember(w, v, text: str, valence: float, importance: float, about=(), tags=(), act: str = "",
             witnesses=(), event: int | None = None, confidence: float = 1.0, source: str = "vivida") -> dict | None:
    """Store one personal version of an episode. Lite keeps only what is truly important."""
    if not w.on["memory"] and importance < 0.55:
        return None
    m = {"id": w.new_id(), "event": event, "t": w.time, "text": text, "about": [x for x in about if x != v.id],
         "wit": [x for x in witnesses if x != v.id], "val": round(max(-1.0, min(1.0, valence)), 3),
         "imp": round(max(0.05, min(1.0, importance)), 3), "conf": round(confidence, 3), "tags": list(tags), "act": act,
         "src": source if w.on["memory"] else "lite", "n": 0, "last": w.time}
    v.memories.append(m)
    v._cache.recall = None
    if len(v.memories) > LIMIT:
        prune(w, v)
    return m


def prune(w, v) -> None:
    """Forget the faintest. Authored memories and landmarks are the last to go."""
    day = w.time // DAY + 1
    ranked = sorted(v.memories, key=lambda m: (m["src"] == "autoral" or m["imp"] >= 0.8, salience(m, day, w.p), m["id"]))
    gone = {m["id"] for m in ranked[:len(v.memories) - LIMIT]}
    v.memories = [m for m in v.memories if m["id"] not in gone]
    v._cache.recall = None


def recall(w, v) -> tuple[dict, dict]:
    """Signed pull of memories by person and by theme, each in -1..1. Cached for the day.

    Sums are squashed as S / (1 + 1.2 |S|): twenty pleasant coffees do not outweigh everything
    else a person cares about, and one betrayal still stands out.
    """
    day = w.time // DAY + 1
    c = v._cache.recall
    if c is not None and c[0] == day:
        return c[1], c[2]
    parts = None
    if w.story is not None and w.p.memory_roles >= 0.5:
        from ..story import roles as parts
    person: dict[str, float] = {}
    theme: dict[str, float] = {}
    for m in v.memories:
        pull = m["val"] * m["imp"] * m["conf"] * salience(m, day, w.p)
        for who in m["about"]:
            if parts is None:
                person[who] = person.get(who, 0.0) + pull
            else:
                k, a, b = parts.share(w, v, m, who)
                person[who] = person.get(who, 0.0) + k * (a - b) * m["imp"] * m["conf"] * salience(m, day, w.p)
        for tag in m["tags"]:
            theme[tag] = theme.get(tag, 0.0) + pull
    for group in (person, theme):
        for k, s in group.items():
            group[k] = s / (1.0 + 1.2 * abs(s))
    v._cache.recall = (day, person, theme)
    return person, theme


def strongest(w, v, target: str, tags, sign: float = 0.0) -> dict | None:
    """The single memory that weighs most on a choice, used by explanations and reinforcement."""
    day = w.time // DAY + 1
    best, top = None, 0.0
    for m in v.memories:
        if (target and target in m["about"] and _speaks(w, v, m, target)) or any(t in m["tags"] for t in tags):
            x = m["val"] * m["imp"] * m["conf"] * salience(m, day, w.p)
            if sign and x * sign <= 0:
                continue
            if abs(x) > top:
                best, top = m, abs(x)
    return best


def _speaks(w, v, m: dict, who: str) -> bool:
    """Is this memory an opinion about that person, or does it only name them?"""
    if w.story is None or w.p.memory_roles < 0.5:
        return True
    from ..story import roles
    return roles.share(w, v, m, who)[0] > 0


def reinforce(w, v, m: dict | None) -> None:
    if m is not None:
        m["n"] = min(12, m["n"] + 1)
        m["last"] = w.time
        v._cache.recall = None


# -- knowledge --------------------------------------------------------------------------------
def learn(w, v, fid: str, confidence: float, how: str, source: str = "") -> bool:
    """Record that ``v`` now knows a fact. Hearing it again only raises confidence."""
    k = v.knows.get(fid)
    if k is not None:
        k["conf"] = round(max(k["conf"], confidence), 3)
        return False
    v.knows[fid] = {"conf": round(confidence, 3), "how": how, "from": source, "t": w.time, "told": []}
    return True


def known_by(w, fid: str) -> list[str]:
    return [i for i in sorted(w.vits) if fid in w.vits[i].knows]
