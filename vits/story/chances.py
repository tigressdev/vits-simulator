"""Occasions to be near somebody (V0.4, experimental, off by default).

The city of V0.3 is very regular: people see whom they already see. An occasion is a place, an hour
and a reason to go that is not romance. It writes an invitation in the diary of some people; each one
decides whether to go, and each one talks to a few of those who came. That is all it does: nobody is
paired, nothing is confessed, and an evening in which nothing happens is an ordinary evening.

Who is invited depends on taste for that kind of evening, on knowing whoever receives, on having been
out little lately and on luck. Occasions with written guests exist only in scenarios chosen by name.

    w.story["chance"] = {"out": {person: how often lately}, "last": {occasion: time}}
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..simulation import clock
from ..society import relations, schedule
from ..psychology import drives, emotions
from . import bonds, chemistry, echo, openness, plastic, pursuit, terms as T
from .state import count, log, tie

KIND = "convivio"
TURNS = 2               # conversations each person starts


def on(w) -> bool:
    return w.story is not None and w.p.chance_layer >= 0.5 and w.mode == "deep"


def catalogue(w) -> list[dict]:
    return [c for _, c in sorted(w.content.story.chances.items())]


def _book(w) -> dict:
    return w.story.setdefault("chance", {"out": {}, "last": {}})


def taste(w, v, c: dict) -> float:
    """How much somebody would like this evening, before knowing who else goes."""
    s = sum(z * v.drives[V.DRIVE_IX[k]] for k, z in c["drives"].items())
    s += 0.25 * v.traits[2] + 0.35 * max([max(0.0, v.rel_to(h)[V.AFFECTION]) for h in c.get("hosts", ()) if h != v.id], default=0.0)
    if v.id in c.get("hosts", ()):
        s += 0.8
    if c.get("after") and v.job and v.job["active"] and v.job["place"] == c["after"]:
        s += 0.5
    return s


def daily(w) -> None:
    """In the morning: is there something tonight, and who hears about it?"""
    if not on(w):
        return
    b = _book(w)
    for k in sorted(b["out"]):
        b["out"][k] *= 0.93
        if b["out"][k] < 0.02:
            del b["out"][k]
    today = w.time - w.time % clock.DAY
    for c in catalogue(w):
        if clock.weekday(w.time) not in c["weekdays"] or w.time - b["last"].get(c["id"], -10 ** 9) < 4 * clock.DAY:
            continue
        if w.rng.uniform("ocasiao", c["id"]) >= c["chance"]:
            continue
        start = today + round(c["hour"] * 60)
        end = start + c["minutes"]
        if start <= w.time + 30 or not c["place"].startswith("casa.") and not schedule.is_open(w, c["place"], start, c["minutes"]):
            continue
        invite(w, c, start, end)


def invite(w, c: dict, start: int, end: int) -> str:
    from ..narrative.director import cast_free
    b, pool = _book(w), []
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if not v.adult or c.get("guests") and vid not in c["guests"] or not cast_free(w, vid, start, end, c["place"]):
            continue
        luck = w.rng.uniform("convite", vid)
        pool.append((taste(w, v, c) - 0.55 * b["out"].get(vid, 0.0) + 0.9 * luck, vid))
    pool.sort(key=lambda z: (-z[0], z[1]))
    chosen = pool[:c["size"]]
    if len(chosen) < 2:
        return ""
    b["last"][c["id"]] = w.time
    gid = schedule.gather(w, KIND, c["place"], start, end, c["title"], {vid: c.get("pull", 1.5) + 1.2 * min(1.5, s) for s, vid in chosen}, c["id"], latest=end - 30)
    log(w, "ocasiao", [vid for _, vid in chosen], "convite", what=c["id"], place=c["place"], start=start)
    count(w, "ocasioes")
    return gid


def _affinity(w, a, b) -> float:
    r = a.rel_to(b.id)
    return 0.5 + 0.7 * max(0.0, r[V.AFFECTION]) + 0.5 * (1.0 - r[V.FAMILIARITY]) + 0.8 * chemistry.level(w, a.id, b.id) + 0.5 * r[V.ATTRACTION] - 1.4 * r[V.RESENTMENT] - (0.6 if a.home == b.home else 0.0)


def pairs(w, here: list) -> list[tuple]:
    """Who ends up talking to whom. Everybody gets a turn to choose, in a drawn order."""
    order = sorted(here, key=lambda v: (w.rng.uniform("roda.ordem", v.id), v.id))
    out, seen = [], set()
    for _ in range(TURNS):
        for v in order:
            pool = [x for x in here if x is not v and T.pair(v.id, x.id) not in seen]
            if not pool:
                continue
            raw = [math.exp(1.6 * _affinity(w, v, x)) for x in pool]
            u = w.rng.uniform("roda.com", v.id) * sum(raw)
            x = pool[-1]
            for y, z in zip(pool, raw):
                u -= z
                if u < 0:
                    x = y
                    break
            seen.add(T.pair(v.id, x.id))
            out.append((v, x))
    return out


def stirred(w, me, o, z: float) -> bool:
    """A good conversation with somebody who attracts me may leave the wish to see them again. A wish, not a step:
    it takes the place of an urge that would have come from the clock, and each later move is weighed as always."""
    from . import clocks
    pull, key = me.rel_to(o.id)[V.ATTRACTION], f"{me.id}|{T.COURT}"
    if z < 0.25 or pull < 0.30 or not w.on["impulses"] or clocks.strength(w, me.id, T.COURT) > 0 or o.id not in clocks.prospects(w, me):
        return False
    if w.rng.uniform("vontade", me.id) >= 0.8 * pull * (0.4 + 0.6 * chemistry.ease(w, me)):
        return False
    w.story["urge"][key] = [w.time, o.id]
    log(w, "impulso", [me.id, o.id], "Uma noite boa deixou vontade de ver de novo", clock=T.COURT)
    pursuit.wanted(w, me.id, o.id)
    return True


def close(w, g: dict, here: list) -> None:
    """The evening ends. What stays is what each conversation was for each of the two."""
    c, b = w.content.story.chances[g["ref"]], _book(w)
    for v in here:
        b["out"][v.id] = b["out"].get(v.id, 0.0) + 1.0
    if len(here) < 2:
        log(w, "convivio", [v.id for v in here], "quase ninguém foi", what=c["id"], place=g["place"], talks=[])
        return
    from ..society.encounters import quality
    talk = w.content.actions["conversar"]
    talks = []
    for v, x in pairs(w, here):
        shared = w.content.registry.draw("social.qualidade", w.rng, "/".join(sorted((v.id, x.id))), "encontro.comum")
        q = {v.id: quality(w, v, x, talk, shared, True), x.id: quality(w, x, v, talk, shared, False)}
        known = tie(w, v.id, x.id) is not None or f"{v.id}>{x.id}" in w.story["bond"] or f"{x.id}>{v.id}" in w.story["bond"]
        for me, o in ((v, x), (x, v)):
            z = q[me.id]
            relations.change(w, me, o.id, talk.good if z >= 0 else talk.bad, w.p.relation_step * (0.2 + 1.3 * abs(z)) * (w.p.negativity if z < 0 else 1.0))
            relations.touch(w, me, o.id)
            if known:
                bonds.meet(w, me.id, o.id, z, 0.8, 0.0)
            chemistry.meet(w, me, o, "roda", z, 1.0, c.get("near", 1.0))
            plastic.lived(w, me, o, z, 0.9, c.get("private", 0.15), 0.0, KIND)
            openness.explore(w, me, o, z, 0.9, c.get("private", 0.15))
            stirred(w, me, o, z)
            drives.satisfy(me, w.time, w.p, talk.drives, 0.5 if z > 0 else 0.15)
            if abs(z) >= 0.62:
                echo.keep(w, me, f"{c['title']}. {'Fiquei conversando com' if z > 0 else 'Não me entendi com'} {o.name}.", max(0.0, z), max(0.0, -z), 0.30 + 0.25 * abs(z), (o.id,), ("convivio",), "", "", KIND)
        talks.append([v.id, x.id, round(q[v.id], 3), round(q[x.id], 3)])
    for v in here:
        emotions.feel(w, v, {"boredom": -0.15, "loneliness": -0.12, "satisfaction": 0.06})
    log(w, "convivio", [v.id for v in here], c["title"], what=c["id"], place=g["place"], talks=talks)
    count(w, "convivios")
    w.tell(KIND, f"{c['title']}: {len(here)} pessoas {w.loc(g['place'])}.", [v.id for v in here], g["place"], 0.34, "city", ["convivio"])


def inspect(c) -> list[str]:
    bad = []
    for k, x in c.story.chances.items():
        if x["place"] not in c.places:
            bad.append(f"ocasião {k}: lugar desconhecido")
        bad += [f"ocasião {k}: motivação '{d}' desconhecida" for d in x["drives"] if d not in V.DRIVES]
        for vid in (*x.get("hosts", ()), *x.get("guests", ())):
            if vid not in c.vits:
                bad.append(f"ocasião {k}: pessoa desconhecida {vid}")
            elif c.vits[vid]["age"] < 18:
                bad.append(f"ocasião {k}: só adultos")
        if not x.get("basis") or not 0 < x["chance"] <= 1:
            bad.append(f"ocasião {k}: fonte ou frequência faltando")
        if x.get("guests") and not x.get("branch"):
            bad.append(f"ocasião {k}: convidados escritos só existem em cenário experimental")
    for vid, x in c.story.manners.items():
        if vid not in c.vits or c.vits[vid]["age"] < 18:
            bad.append(f"presença de {vid}: só para adultos")
        bad += [f"presença de {vid}: '{s}' desconhecido" for s in x.get("allure", {}) if s not in chemistry.SENSES]
    for vid, x in c.story.horizons.items():
        if vid not in c.vits or c.vits[vid]["age"] < 18:
            bad.append(f"abertura de {vid}: só para adultos")
        if not x.get("basis") or set(x["open"]) - {"f", "m"}:
            bad.append(f"abertura de {vid}: fonte ou gênero inválido")
    return bad


__all__ = ["on", "daily", "invite", "close", "pairs", "taste", "inspect"]
