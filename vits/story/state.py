"""What the relationship layer remembers while a world runs. Plain data, saved inside the world.

``w.story`` is None in version 0.2 scenarios. Otherwise it is a dictionary with:

    bond   "a>b" -> eight extra dimensions of what a feels about b, plus the deepest scar so far
    tie    "a|b" -> the relation as a shared fact: kind, climate, step of intimacy, dates, open issues
    know   person -> fact -> certainty, how it was learned, from whom, which version, who was told
    fact   facts and rumours created during the run (authored ones live in content.story.facts)
    log    what happened, in order, with its cause
    path   every passage of a secret from one person to another
    told   the versions of each story in circulation; open: what became public and when
    clock, urge, wait, date, flow, clue, away, count: see the module that owns each one

Every change of a tie goes through ``move`` or ``climate`` and leaves a cause behind.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..simulation.clock import DAY, START
from . import terms as T

LOG_LIMIT = 6000
NEW = (0.0, 0.05, 0.0, 0.0, 0.15, 0.0, 0.25)  # someone just introduced
BLANK = [0.0] * 9
PEAK = 8


def blank() -> dict:
    return {"bond": {}, "tie": {}, "know": {}, "fact": {}, "log": [], "path": [], "clock": {}, "urge": {}, "wait": {}, "date": {}, "flow": {}, "clue": [],
            "away": {}, "count": {}, "told": {}, "open": {}, "flags": [], "said": {}, "often": {}, "level": {}, "days": None}


# -- bonds -----------------------------------------------------------------------------------------------
def row(w, a: str, b: str) -> list[float] | None:
    return w.story["bond"].get(f"{a}>{b}")


def feel(w, a: str, b: str, i: int) -> float:
    """One extra dimension of a towards b. Without a record, only novelty has a natural value."""
    x = w.story["bond"].get(f"{a}>{b}")
    if x is not None:
        return x[i]
    return max(0.0, 1.0 - w.vits[a].rel_to(b)[V.FAMILIARITY]) if i == T.NOVELTY else 0.0


def ensure(w, a: str, b: str) -> list[float]:
    """Record for writing. The first one is read from the seven basic dimensions."""
    key = f"{a}>{b}"
    x = w.story["bond"].get(key)
    if x is None:
        r = w.vits[a].rel_to(b)
        warm, known = max(0.0, r[V.AFFECTION]), r[V.FAMILIARITY]
        scar = 0.45 * r[V.RESENTMENT]
        x = w.story["bond"][key] = [0.55 * warm * known, 0.0, max(0.05, 1.0 - 0.9 * known), 0.5 * r[V.ATTRACTION], 0.15 + 0.25 * max(0.0, r[V.TRUST]), 0.0, scar,
                                    0.45 * max(0.0, r[V.TRUST]) * known, scar]
    return x


def shift(w, a: str, b: str, deltas: dict, scale: float = 1.0) -> dict[str, float]:
    """Move extra dimensions of a towards b. Gains shrink near one and losses near zero."""
    x, out = ensure(w, a, b), {}
    for name, d in deltas.items():
        i = T.BOND_IX[name]
        d *= scale
        new = min(1.0, max(0.0, x[i] + d * ((1.0 - x[i]) if d > 0 else x[i])))
        if abs(new - x[i]) >= 5e-4:
            out[name] = round(new - x[i], 3)
        x[i] = new
    if x[T.SCAR] > x[PEAK]:
        x[PEAK] = x[T.SCAR]
    return out


def ceiling(w, a: str, b: str) -> float:
    """Highest trust that still fits after what happened: the scar keeps the rest."""
    x = w.story["bond"].get(f"{a}>{b}")
    return 1.0 if x is None else 1.0 - w.p.scar_ceiling * x[T.SCAR]


# -- ties ------------------------------------------------------------------------------------------------
def tie(w, a: str, b: str) -> dict | None:
    return w.story["tie"].get(T.pair(a, b))


def ties_of(w, a: str) -> list[dict]:
    """Ties of somebody, in a stable order. Indexed, because every decision asks."""
    ix = w.ties_by
    if ix is None:
        ix = w.ties_by = {}
        for k in sorted(w.story["tie"]):
            t = w.story["tie"][k]
            ix.setdefault(t["a"], []).append(t)
            ix.setdefault(t["b"], []).append(t)
    return ix.get(a, [])


def other(t: dict, a: str) -> str:
    return t["b"] if t["a"] == a else t["a"]


def over(t: dict) -> bool:
    """A story that ended, whether or not both agree that it did."""
    return t["kind"] == T.PAST or t["climate"] == T.ENDED


def mate(w, a: str) -> str:
    """The person a is publicly married to or dating, while that lasts."""
    for t in ties_of(w, a):
        if t["kind"] in (T.MARRIAGE, T.DATING) and t["climate"] != T.ENDED:
            return other(t, a)
    return ""


def years(w, t: dict | None) -> float:
    return 0.0 if t is None else max(0.0, (w.time - t["since"]) / DAY / 365.25)


def make_tie(w, a: str, b: str, kind: str, cause: str, rung: int = 0, since: int | None = None, **more) -> dict:
    t = {"a": min(a, b), "b": max(a, b), "kind": kind, "climate": T.STABLE, "rung": rung, "since": w.time if since is None else since, "public": kind in (T.MARRIAGE, T.DATING),
         "entered": w.time, "last": -10 ** 9, "issues": [], "preserved": False, "tension": 0.0, "warmth": 0.0, "history": [], "repairs": 0, "apart": 0, "fact": "", "gap": 0.0, "thread": 0.0,
         "stepped": w.time, "thaw": 0.0, "rough": 1.0, "hold": 1.0}
    t.update(more)
    w.story["tie"][T.pair(a, b)] = t
    w.ties_by = None
    t["history"].append([w.time, "vinculo", "", kind, cause])
    return t


def climate(w, t: dict, new: str, cause: str) -> bool:
    """Change the phase of a couple. Refuses to do it without saying why."""
    if not cause:
        raise ValueError("a change of climate needs a cause")
    if new == t["climate"]:
        return False
    old = t["climate"]
    t["climate"], t["entered"] = new, w.time
    t["history"].append([w.time, "clima", old, new, cause])
    log(w, "clima", [t["a"], t["b"]], cause, frm=old, to=new)
    if new == T.APART:
        t["apart"] += 1
    return True


def climb(w, a: str, b: str, rung: int, cause: str, kind: str = "") -> dict:
    """Reach a step of intimacy, or change what the tie is. Never goes down: what happened, happened."""
    t = tie(w, a, b) or make_tie(w, a, b, kind or T.COURTSHIP, cause)
    if rung > t["rung"]:
        t["history"].append([w.time, "passo", t["rung"], rung, cause])
        t["rung"], t["stepped"] = rung, w.time
        log(w, "passo", [a, b], cause, rung=rung)
    if kind and kind != t["kind"]:
        t["history"].append([w.time, "vinculo", t["kind"], kind, cause])
        log(w, "vinculo", [a, b], cause, frm=t["kind"], to=kind)
        t["stepped"] = w.time
        if over(t):  # the years apart do not count as life in common, except for the thread that never broke
            if w.time - t["entered"] > 2 * 365 * DAY and kind != T.PAST:  # intimacy of another age has to be learned again
                t["rung"] = max(rung, T.PERSONAL)
            t["gap"] = round(t["gap"] + (1 - t["thread"]) * (w.time - t["entered"]) / DAY / 365.25, 4)
        t["kind"], t["entered"] = kind, w.time
        if kind in (T.MARRIAGE, T.DATING):
            t["public"], t["climate"] = True, T.STABLE
        elif t["climate"] == T.ENDED:
            t["climate"] = T.THAWING if t["rung"] >= T.KISS or kind == T.AFFAIR else T.STABLE
            t["history"].append([w.time, "clima", T.ENDED, t["climate"], cause])
    return t


# -- log ---------------------------------------------------------------------------------------------------
def log(w, kind: str, who, cause: str = "", **more) -> dict:
    e = {"id": w.new_id(), "t": w.time, "kind": kind, "who": list(who), "cause": cause, **more}
    L = w.story["log"]
    L.append(e)
    if len(L) > LOG_LIMIT:  # small talk goes first; turning points stay
        old, recent = L[:LOG_LIMIT // 2], L[LOG_LIMIT // 2:]
        w.story["log"] = [x for x in old if x["kind"] not in ("contato", "impulso", "recusa", "quase")][-LOG_LIMIT // 4:] + recent
    return e


def count(w, name: str, n: int = 1) -> None:
    c = w.story["count"]
    c[name] = c.get(name, 0) + n


# -- opening -------------------------------------------------------------------------------------------------
def open_story(w) -> None:
    """Write the past into a freshly built world, before anybody decides anything."""
    from . import secrets
    s = w.content.story
    S = w.story = blank()
    for vid in sorted(w.vits):
        S["know"][vid] = {}
    for b in s.bonds.values():
        v = w.vits.get(b["from"])
        if v is None or b["to"] not in w.vits:
            continue
        r = v.rel.setdefault(b["to"], list(NEW))
        extra = {k: float(x) for k, x in b.items() if k in T.BOND_IX}
        for k, x in b.items():
            if k in V.REL_IX:
                r[V.REL_IX[k]] = float(x)
        if b.get("note"):
            v.card.setdefault("notes", {})[b["to"]] = b["note"]
        if extra:
            x = ensure(w, b["from"], b["to"])
            for k, z in extra.items():
                x[T.BOND_IX[k]] = z
            x[PEAK] = max(b.get("peak", 0.0), x[T.SCAR])
    for vid in sorted(w.vits):  # attraction that already existed gets its own record
        v = w.vits[vid]
        for o in sorted(v.rel):
            if v.adult and w.vits[o].adult and v.rel[o][V.ATTRACTION] >= 0.2:
                ensure(w, vid, o)
            v.met.setdefault(o, [START - round((1 + 8 * w.rng.fixed("ultimo_contato", *sorted((vid, o)))) * DAY), round(30 * v.rel[o][V.FAMILIARITY])])
    for key in sorted(s.ties):
        x = s.ties[key]
        if x["a"] not in w.vits or x["b"] not in w.vits:
            continue
        since = START - round(x.get("years", 0) * 365.25 + x.get("days", 0)) * DAY
        ended = "ended_years" in x
        t = make_tie(w, x["a"], x["b"], x["kind"], x.get("basis", "história anterior"), x.get("rung", T.OPEN if x["kind"] == T.MARRIAGE else T.PERSONAL), since,
                     climate=x.get("climate", T.ENDED if ended else T.STABLE), public=x.get("public", x["kind"] in (T.MARRIAGE, T.DATING)),
                     issues=[dict(i, root=round(0.85 * i["load"], 3)) for i in x.get("issues", ())], preserved=bool(x.get("preserved")), fact=x.get("fact", ""), haunt=x.get("haunt", ""), thread=x.get("thread", 0.0), thaw=x.get("thaw", 0.0),
                     stepped=START - round(x.get("stepped_days", 14) * DAY), rough=x.get("rough", 1.0), hold=x.get("hold", 1.0))
        t["entered"] = START - round(x.get("ended_years", x.get("climate_days", 30) / 365.25) * 365.25) * DAY
        t["last"] = t["entered"] if ended or x["kind"] == T.PAST else START - round(x.get("last_days", 1) * DAY)
        for one, two in ((t["a"], t["b"]), (t["b"], t["a"])):
            ensure(w, one, two)
    for m in s.memories:
        if m["who"] in w.vits:
            old_memory(w, w.vits[m["who"]], m)
    secrets.open_facts(w)
    S["flags"] = sorted(set(s.flags))
    for f in S["flags"]:
        w.flags.setdefault(f, w.time)


def old_memory(w, v, m: dict) -> dict:
    """An authored memory with both of its sides. The signed value only summarises them for version 0.2 code."""
    when = START - round(m.get("years", 0) * 365.25 + m.get("days", 0)) * DAY
    x = {"id": w.new_id(), "event": None, "t": when, "text": m["text"], "about": [o for o in m.get("about", ()) if o != v.id], "wit": [], "val": round(m["pos"] - m["neg"], 3),
         "imp": m["importance"], "conf": m.get("confidence", 1.0), "tags": list(m.get("tags", ())), "act": "historia", "src": "autoral", "n": m.get("repeated", 0), "last": when,
         "pos": m["pos"], "neg": m["neg"], "cat": m.get("cat", ""), "obj": m.get("object", ""), "where": m.get("place", ""), "ref": m.get("id", "")}
    v.memories.append(x)
    v._cache.recall = None
    return x


def begin(w) -> None:
    """After the city has gone to sleep on its first night: start the clocks and send visitors away."""
    from . import clocks, phases, visitors
    visitors.hide(w)
    phases.start(w)
    clocks.start(w)


def shared_years(w, a: str, b: str) -> float:
    """How much of a life two people share, 0..1. Grows fast at first and never quite ends."""
    t = tie(w, a, b)
    if t is None:
        return 0.0
    n = years(w, t) - t["gap"]
    if over(t):
        n -= (1 - t["thread"]) * (w.time - t["entered"]) / DAY / 365.25
    return 1.0 - math.exp(-max(0.0, n) / 9.0)
