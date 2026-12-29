"""Passing states of one person: how somebody is these days, on top of who they are.

Structure and state are kept apart. Traits and drives stay in ``v.traits`` and ``v.drives`` and
serve work, money, duty and everything public. A *phase* adds to them only inside private life:
looking for somebody, answering somebody, growing close. That is how a very disciplined doctor
can stay a very disciplined doctor in a week in which she is not cautious at all.

Moving between phases is a semi-Markov process with competing risks. Every six hours each other
phase has a rate that depends on emotions, tiredness, what other people did lately and old
memories; leaving gets likelier with time spent. There is no fixed order and no phase is final.

Limits kept by construction: a phase only scales what the person already feels for somebody, so
it cannot create attraction; it adds a motive and never an action; the other person answers on
their own; and nothing here names a condition. People without a written rhythm are untouched.

    w.story["phase"][person] = {now, since, from, cause, seen, acts}
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..psychology import drives as D, emotions
from ..simulation.clock import DAY
from . import echo, terms as T
from .state import feel, log, ties_of, other

STEP = 0.25                 # days between looks
GROWTH = 1.6                # > 1: somebody who just changed rarely changes again at once
FADE = {"admired": 2.5, "pushed": 6.0, "supported": 5.0, "regret": 8.0}   # days
CUES = ("stress", "tedium", "loneliness", "rejected", "confidence", "tired", "at_work", "admired", "pushed", "supported", "close", "pull", "regret", "shadow")
CUE_PT = {"stress": "tensão acumulada", "tedium": "dias iguais", "loneliness": "solidão", "rejected": "um não recente", "confidence": "confiança em si", "tired": "cansaço", "at_work": "o trabalho chamando",
          "admired": "atenção recebida", "pushed": "alguém insistiu", "supported": "ter tido apoio", "close": "alguém por perto", "pull": "atração por alguém", "regret": "algo que pesou depois", "shadow": "lembranças antigas", "": "sem motivo claro"}
SOURCES = ("attention", "admiration", "status", "novelty", "availability", "shared", "validation", "desire")
ATTENTIVE = frozenset(("elogio", "presente", "convite", "cuidado"))
ACTS = 80
AFTER = 10                  # days in which an act still answers for the regret before it


def rhythm(w, vid: str) -> dict | None:
    return w.content.story.rhythms.get(vid) if w.story is not None else None


def of(w, vid: str) -> dict | None:
    return w.story.get("phase", {}).get(vid)


def name(w, vid: str) -> str:
    """Identifier of the present phase, or '' for people without a rhythm."""
    s = of(w, vid)
    return s["now"] if s else ""


def effect(w, vid: str) -> dict | None:
    s = of(w, vid)
    return w.content.story.phases[s["now"]] if s else None


# -- structure plus state ------------------------------------------------------------------------------------------
def mind(w, v) -> tuple[list, list]:
    """Traits and drives that count in private decisions. The very same lists when there is no phase."""
    e = effect(w, v.id)
    if e is None:
        return v.traits, v.drives
    return _moved(v.traits, e["_traits"]), _moved(v.drives, e["_drives"])


def _moved(base: list, delta: tuple) -> list:
    out = list(base)
    for i, x in delta:
        out[i] = min(1.0, max(0.0, out[i] + x))
    return out


class _Self:
    """What ``drives.push`` reads, with other drives."""
    __slots__ = ("drives", "satiation", "sat_t", "_cache")


def lean(w, v, a) -> float:
    """Extra utility of an action for its own sake: the ordinary formula with and without the phase."""
    e = effect(w, v.id)
    if e is None or not (e["_drives"] or e["_traits"]):
        return 0.0
    tr, dr = mind(w, v)
    x = _Self()
    x.drives, x.satiation, x.sat_t, x._cache = dr, v.satiation, v.sat_t, v._cache
    deep = w.mode != "lite"
    now, usual = D.push(x, w.time, w.p, deep), D.push(v, w.time, w.p, deep)
    return sum((now[i] - usual[i]) * z for i, z in a.drives) + w.p.personality_weight * sum(z * (tr[i] - v.traits[i]) for i, z in a.traits)


def warmth(w, v, x, a) -> float:
    """How the phase of v colours a private gesture with x, scaled by what v already feels. Zero for everything else."""
    e = effect(w, v.id)
    if e is None or a.id not in w.content.story.moves or not w.on["relations"]:
        return 0.0
    k = e.get("warm") if a.adult else e.get("care") if a.group == "cuidado" else None
    if not k:
        return 0.0
    r = v.rel_to(x.id)
    value = {"base": 1.0, "attraction": r[V.ATTRACTION], "trust": max(0.0, r[V.TRUST]), "admiration": r[V.ADMIRATION], "novelty": feel(w, v.id, x.id, T.NOVELTY) * r[V.ATTRACTION]}
    return sum(z * value[c] for c, z in k.items())


def closeness(w, vid: str) -> float:
    e = effect(w, vid)
    return 1.0 if e is None else e.get("closeness", 1.0)


def label(w, vid: str) -> str:
    return w.content.story.phases[name(w, vid)]["name"]


# -- what life does to it -----------------------------------------------------------------------------------------------
def cue(w, vid: str, k: str, amount: float) -> None:
    """Something happened that this person will carry for some days."""
    s = of(w, vid)
    if s is not None and amount > 0:
        s["seen"][k] = [min(1.0, level(w, s, k) + amount), w.time]


def level(w, s: dict, k: str) -> float:
    x = s["seen"].get(k)
    return x[0] * math.exp(-(w.time - x[1]) / DAY / FADE[k]) if x else 0.0


def shadow(w, v, refs) -> float:
    """Present weight of the memories the author listed, 0..1. It says that they weigh, not what they must cause."""
    if not w.on["memory"]:
        return 0.0
    return min(1.0, sum(m["imp"] * m["conf"] * echo.sides(m)[1] for m in v.memories if m.get("ref") in refs) / 1.8)


def cues(w, v) -> dict[str, float]:
    """Everything a transition may depend on, right now."""
    from ..society import schedule
    from ..biology.body import read
    s, e, b = of(w, v.id), emotions.at(v, w.time), v._cache.baseline
    ix = V.EMO_IX
    shift = schedule.shift_on(v, w.time)
    near = max((feel(w, v.id, other(t, v.id), T.ATTACHMENT) for t in ties_of(w, v.id) if t["climate"] != T.ENDED), default=0.0)
    drawn = max((r[V.ATTRACTION] for o, r in v.rel.items() if o in w.vits and o not in w.story["away"]), default=0.0)
    out = {"stress": e[ix["stress"]] - b[ix["stress"]], "tedium": e[ix["boredom"]] - b[ix["boredom"]], "loneliness": e[ix["loneliness"]] - b[ix["loneliness"]], "rejected": e[ix["rejection"]] - b[ix["rejection"]],
           "confidence": e[ix["confidence"]] - b[ix["confidence"]], "tired": max(0.0, 1 - read(v, w.time, w.p)[V.ENERGY] / 50), "at_work": float(bool(shift and shift[0] - 60 <= w.time <= shift[1])),
           "close": max(0.0, near - 0.2), "pull": max(0.0, drawn - 0.2), "shadow": shadow(w, v, rhythm(w, v.id)["shadows"])}
    return out | {k: level(w, s, k) for k in FADE}


def rates(w, v, seen: dict | None = None) -> dict[str, tuple[float, str]]:
    """Daily rate of moving to each other phase, and what speeds it up most."""
    r, s = rhythm(w, v.id), of(w, v.id)
    seen = cues(w, v) if seen is None else seen
    age = max(STEP / 2, (w.time - s["since"]) / DAY) / r["stay_days"]
    out = {}
    for j, k in r["to"].items():
        if j != s["now"]:
            terms = {c: z * seen[c] for c, z in k.items() if c != "rate"}
            why = max(terms, key=lambda c: (terms[c], c), default="")
            out[j] = (GROWTH * age ** (GROWTH - 1) / r["stay_days"] * r["_scale"] * k["rate"] * math.exp(max(-3.0, min(2.5, sum(terms.values())))), why if terms.get(why, 0.0) > 0.08 else "")
    return out


def _draw(pool: list[tuple[str, float]], u: float) -> str:
    u *= sum(z for _, z in pool)
    for k, z in pool:
        u -= z
        if u < 0:
            return k
    return pool[-1][0]


def start(w) -> None:
    """Which phase each person with a rhythm is in when the story opens."""
    for vid, r in sorted(w.content.story.rhythms.items()):
        if vid in w.vits and w.vits[vid].adult:
            now = _draw(list(r["opening"].items()), w.rng.fixed("fase", vid))
            back = round(w.rng.fixed("fase.idade", vid) * 0.8 * r["stay_days"] * DAY)
            w.story.setdefault("phase", {})[vid] = {"now": now, "since": w.time - back, "from": "", "cause": "abertura", "seen": {}, "acts": []}


def step(w) -> None:
    """Every six hours, somebody may be in another phase."""
    for vid in sorted(w.story.get("phase", ())):
        if vid in w.story["away"]:
            continue
        v = w.vits[vid]
        out = rates(w, v)
        total = sum(z for z, _ in out.values())
        u, pick = w.rng.uniform("fase", vid), w.rng.uniform("fase", vid)
        if u < 1.0 - math.exp(-total * STEP):
            j = _draw([(k, z) for k, (z, _) in out.items()], pick)
            move(w, vid, j, out[j][1])


def move(w, vid: str, to: str, cause: str) -> None:
    s = of(w, vid)
    old = s["now"]
    s.update(now=to, since=w.time, cause=cause)
    s["from"] = old
    log(w, "fase", [vid], CUE_PT.get(cause, cause), frm=old, to=to)


def lived(w, v, x, a, s: dict, q: dict, done: float, burden: float) -> None:
    """A private contact leaves cues in both. ``burden``: what v carries for having broken a promise of their own."""
    if not w.story.get("phase"):
        return
    kind = s.get("theme", "")
    if q[x.id] > 0 and a.adult and kind in ATTENTIVE:
        cue(w, x.id, "admired", 0.35 * done)
    if q[v.id] > 0 and a.adult and q[x.id] > 0.3:
        cue(w, v.id, "admired", 0.12 * done)
    if a.group == "cuidado":
        for me, o in ((v, x), (x, v)):
            if q[me.id] > 0 and me.rel_to(o.id)[V.TRUST] >= 0.4:
                cue(w, me.id, "supported", 0.25 * done)
    if a.adult:
        me = of(w, v.id)
        if me is not None and s.get("reach", 0) >= T.DATE:
            heavy = q[v.id] < 0 or burden > 0.25
            me["acts"] = [*me["acts"], [w.time, int(heavy), x.id]][-ACTS:]
            if heavy:
                cue(w, v.id, "regret", 0.4)


def refused(w, v, x, a, n: int) -> None:
    """x said no to v. Somebody who keeps asking makes the other close the door."""
    if a.adult and n >= 2:
        cue(w, x.id, "pushed", min(0.6, 0.2 * n))


def befriended(w, v, x, a, q: dict, done: float) -> None:
    """Company outside the romantic moves: a brother, a mother, a friend."""
    if a.group in ("cuidado", "social") and w.story.get("phase"):
        for me, o in ((v, x), (x, v)):
            if q[me.id] > 0.2 and me.rel_to(o.id)[V.TRUST] >= 0.55:
                cue(w, me.id, "supported", 0.04 * done)


# -- attraction that may grow -------------------------------------------------------------------------------------------------
def awaken(w, v, x, a, s: dict, q: dict, done: float) -> None:
    """A good moment brings somebody closer to being drawn to the other, by the paths the author wrote. Money is not one."""
    from .hooks import fresh
    from .clocks import may
    for me, o, first in ((v, x, False), (x, v, True)):
        k = w.content.story.awakenings.get(T.way(me.id, o.id))
        if k is None or q[me.id] <= 0 or s.get("theme") == "dinheiro" or not may(w, me, o):
            continue
        r = me.bond(o.id)
        room = k["ceiling"] - r[V.ATTRACTION]
        if room <= 0:
            continue
        from . import bonds
        dr = mind(w, me)[1]
        have = {"attention": float(first and s.get("theme") in ATTENTIVE), "admiration": r[V.ADMIRATION], "status": max(0.0, bonds.power_gap(w, me.id, o.id)), "novelty": feel(w, me.id, o.id, T.NOVELTY),
                "availability": feel(w, o.id, me.id, T.DISCLOSURE), "shared": min(1.0, w.story["often"].get(T.pair(me.id, o.id), 0.0) / 4),
                "validation": max(0.0, dr[2] - me.drives[2]), "desire": max(0.0, dr[7] - me.drives[7])}
        r[V.ATTRACTION] += k["rate"] * done * min(1.0, 0.4 + q[me.id]) * fresh(w, me.id, o.id) * sum(z * have[c] for c, z in k["from"].items()) * room / k["ceiling"]


# -- reading ---------------------------------------------------------------------------------------------------------------------
def pattern(w, vid: str) -> dict:
    """Did this person repeat what weighed on them, after trying to stop? Counts only; it changes nothing and names nothing.

    ``acts``: private steps taken by own initiative; ``heavy``: those that weighed afterwards; ``again``:
    heavy ones taken within ten days of another heavy one; ``unwanted`` needs three of those and at least
    one moment in between in which the person had closed the door.
    """
    s = of(w, vid)
    if s is None:
        return {}
    heavy = [t for t, h, _ in s["acts"] if h]
    again = [(p, t) for p, t in zip(heavy, heavy[1:]) if t - p <= AFTER * DAY]
    shut = [e["t"] for e in w.story["log"] if e["kind"] == "fase" and e["who"][0] == vid and e["to"] in ("limite", "controle")]
    tried = sum(any(p < z < t for z in shut) for p, t in again)
    return {"acts": len(s["acts"]), "heavy": len(heavy), "again": len(again), "tried": tried, "unwanted": len(again) >= 3 and tried >= 1}


def spent(w, vid: str) -> dict[str, float]:
    """Days in each phase since the opening, from the log."""
    from ..simulation.clock import START
    s, out = of(w, vid), {}
    if s is None:
        return out
    t, now = START, None
    for e in (e for e in w.story["log"] if e["kind"] == "fase" and e["who"][0] == vid):
        out[e["frm"]] = out.get(e["frm"], 0.0) + (e["t"] - t) / DAY
        t, now = e["t"], e["to"]
    now = now or s["now"]
    out[now] = out.get(now, 0.0) + (w.time - t) / DAY
    return {k: round(x, 2) for k, x in out.items()}


def inspect(c) -> list[str]:
    """Phases, rhythms and awakenings written with known words and within bounds."""
    s, bad = c.story, []
    for k, p in s.phases.items():
        for group, names in (("drives", V.DRIVES), ("traits", V.TRAITS)):
            bad += [f"estado {k}: {group}.{n} desconhecido ou fora de -1..1" for n, x in p.get(group, {}).items() if n not in names or not -1 <= x <= 1]
        for group in ("warm", "care"):
            bad += [f"estado {k}: {group}.{n} desconhecido" for n in p.get(group, {}) if n not in ("base", "attraction", "trust", "admiration", "novelty")]
        if p.get("warm", {}).get("base", 0.0) > 0:
            bad.append(f"estado {k}: um estado não pode abrir a porta para qualquer pessoa")
    for vid, r in s.rhythms.items():
        if vid not in c.vits or c.vits[vid]["age"] < 18:
            bad.append(f"ritmo de {vid}: só para adultos da cidade")
        if not r.get("basis") or r.get("canon") not in T.STATUS:
            bad.append(f"ritmo de {vid}: sem fonte")
        for j in {*r["opening"], *r["to"]} ^ set(s.phases):
            bad.append(f"ritmo de {vid}: estado '{j}' faltando ou desconhecido")
        for j, k in r["to"].items():
            bad += [f"ritmo de {vid}, {j}: '{x}' desconhecido" for x in k if x != "rate" and x not in CUES]
            if not k.get("rate", 0) > 0:
                bad.append(f"ritmo de {vid}: '{j}' nunca aconteceria")
    for key, k in s.awakenings.items():
        if {k["who"], k["to"]} - set(c.vits) or min(c.vits[k["who"]]["age"], c.vits[k["to"]]["age"]) < 18:
            bad.append(f"atração {key}: só entre adultos da cidade")
        bad += [f"atração {key}: origem '{x}' desconhecida" for x in k["from"] if x not in SOURCES]
        if not 0 < k["ceiling"] <= 1 or not k.get("basis"):
            bad.append(f"atração {key}: teto ou fonte faltando")
    return bad


def prepare(s) -> None:
    """Index the numbers once per scenario."""
    for p in s.phases.values():
        p["_drives"] = tuple((V.DRIVE_IX[k], x) for k, x in p.get("drives", {}).items() if k in V.DRIVE_IX)
        p["_traits"] = tuple((V.TRAIT_IX[k], x) for k, x in p.get("traits", {}).items() if k in V.TRAIT_IX)
    for r in s.rhythms.values():
        r["_scale"] = 1.0 / sum(k["rate"] for k in r["to"].values())
        r["shadows"] = frozenset(r.get("shadows", ()))
