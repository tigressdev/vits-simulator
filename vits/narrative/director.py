"""Storylets: situations that become possible, are offered, and are resolved by the people in them.

dormente -> marcada -> acontecendo -> resolvida (or back to dormente after a missed date)

The director never picks an outcome. It checks conditions, invites people through their diary
(they may not come) and asks the actor to choose with the same drives, traits, bonds, fears
and memories used everywhere else. With a player in charge of that actor, the player chooses.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..behavior import choice as C
from ..psychology import drives, emotions, selfimage
from ..simulation import clock
from ..society import schedule
from . import rules

MAX_MISSES = 5


def start(w) -> None:
    w.scenes = {sid: {"state": "dormente", "armed": 0, "runs": 0, "misses": 0, "gid": "", "log": []}
                for sid, s in w.content.seeds.items() if s["status"] == "implementada" and set(s["houses"]) <= set(w.houses)}


def cast_free(w, vid: str, start: int, end: int, place: str) -> bool:
    """Nobody is summoned over a shift elsewhere or over another commitment."""
    v = w.vits[vid]
    if w.story is not None and vid in w.story["away"]:
        return False
    s = schedule.shift_on(v, start)
    if s and s[0] - 30 < end and start < s[1] + 10 and s[2] != place:
        return False
    return not any(a["start"] - 20 < end and start < a["end"] + 10 for a in v.appointments)


def daily(w) -> None:
    """05:00 (and the opening minute): look for situations that are ripe today."""
    day, wd = clock.day_of(w.time), clock.weekday(w.time)
    for sid, st in w.scenes.items():
        seed = w.content.seeds[sid]
        if st["state"] != "dormente" or seed.get("follow_up") and not st["armed"]:
            continue
        if day > seed["days"][1]:
            st["state"] = "encerrada"
            continue
        if day < max(seed["days"][0], st["armed"]) or wd not in seed.get("weekdays", range(7)) or not rules.holds(w, seed["when"]):
            continue
        t = clock.at(day, seed["hour"])
        call = max(w.time + 1, t - round(seed.get("lead_h", 6) * 60))
        if t > w.time + 30:
            st["state"] = "marcada"
            w.agenda.at(call, "scene_call", {"s": sid, "t": t})


def call(w, sid: str, t: int) -> None:
    """The invitation reaches people's diaries, if the moment still makes sense."""
    seed, st = w.content.seeds[sid], w.scenes[sid]
    end = t + seed["minutes"]
    if not rules.holds(w, seed["when"]) or not all(cast_free(w, x, t, end, seed["place"]) for x in seed["required"]):
        st["state"], st["armed"] = "dormente", max(st["armed"], clock.day_of(w.time) + 1)
        return
    invited = dict.fromkeys(seed["required"], 6.5)
    for g in seed["guests"]:
        if cast_free(w, g, t, end, seed["place"]):
            near = max(w.vits[g].rel_to(x)[0] for x in seed["required"])
            invited[g] = 2.4 + 1.8 * near
    st["gid"] = schedule.gather(w, "cena", seed["place"], t, end, seed["title"], invited, sid)
    for x in invited:
        for a in w.vits[x].appointments:
            if a["ref"] == st["gid"]:
                a["seed"] = sid


def present(w, sid: str) -> list[str]:
    g = w.gatherings.get(w.scenes[sid]["gid"])
    if g is None:
        return []
    return [x for x in sorted(g["present"]) if w.vits[x].act is not None and w.acts[w.vits[x].act].info.get("ref") == g["id"]
            and w.acts[w.vits[x].act].phase == "act"]


def open_scene(w, sid: str, attempt: int = 0) -> None:
    """The hour has come. Wait a little for whoever is late, then start or give up."""
    seed, st = w.content.seeds[sid], w.scenes[sid]
    here = present(w, sid)
    missing = [x for x in seed["required"] if x not in here]
    if missing:
        if attempt < min(4, seed["minutes"] // 9):
            w.agenda.at(w.time + 5, "scene_open", {"s": sid, "n": attempt + 1})
        else:
            miss(w, sid, here, missing)
        return
    st["state"] = "acontecendo"
    w.tell("cena", f"{seed['title']}. {seed['opening']}", here, seed["place"], 0.78, "city", ["historia"], {"seed": sid, "momento": "abertura"})
    w.agenda.at(w.time + 3, "scene_stage", {"s": sid, "k": seed["stage"][0]["id"]})


def miss(w, sid: str, here: list[str], missing: list[str]) -> None:
    seed, st = w.content.seeds[sid], w.scenes[sid]
    g = w.gatherings[st["gid"]]
    g["state"] = "cancelado"
    names = " e ".join(w.vits[x].name for x in missing)
    w.tell("ausencia", seed["absence"].format(ausente=names), here + missing, seed["place"], 0.6, "city", ["historia"], {"seed": sid})
    st["misses"] += 1
    st["state"] = "dormente" if st["misses"] < MAX_MISSES else "encerrada"
    st["armed"] = clock.day_of(w.time) + seed.get("retry_days", 2)
    from ..behavior.activities import interrupt, free
    for x in here:
        v = w.vits[x]
        emotions.feel(w, v, {"frustration": 0.12, "loneliness": 0.05})
        interrupt(w, v, "ninguém veio")
        free(w, v)


# -- choosing ---------------------------------------------------------------------------------------
def contributions(w, v, stage: dict) -> list[list[tuple[str, str, str, float]]]:
    """What pulls each alternative, as numbers: (part, dimension, other person, utils). No words are built here.

    Pure. The score comes from these numbers alone, so asking for an explanation, or not, can
    never change what somebody chooses.
    """
    p, on, t = w.p, w.on, w.time
    push = drives.push(v, t, p, on["drives"])
    emo, base = (emotions.at(v, t) if on["emotions"] else v._cache.baseline), v._cache.baseline
    person = {}
    if on["memory"]:
        from ..psychology.memory import recall
        person = recall(w, v)[0]
    out = []
    for c in stage["choice"]:
        image, x = c.get("image", {}), [("context", "", "", c.get("base", 0.0))]  # weight of the situation itself
        x += [("drives", k, "", push[V.DRIVE_IX[k]] * z) for k, z in c.get("drives", {}).items()]
        x += [("personality", k, "", p.personality_weight * z * (v.traits[V.TRAIT_IX[k]] - 0.5)) for k, z in c.get("traits", {}).items()]
        for who, dims in c.get("bonds", {}).items():
            r = v.rel_to(who)
            x += [("relation", k, who, 0.5 * p.relation_weight * z * r[V.REL_IX[k]]) for k, z in dims.items()]
            if who in person:
                x.append(("memory", "", who, p.memory_weight * person[who] * (1 if sum(dims.values()) > 0 else -1)))
        if w.story is not None and "ties" in c:
            from ..story.state import feel
            from ..story.terms import BOND_IX
            for who, dims in c["ties"].items():
                x += [("relation", k, who, 0.5 * p.tie_weight * z * feel(w, v.id, who, BOND_IX[k])) for k, z in dims.items()]
        if on["wants"]:
            worst = max(((v._cache.fear.get(f, 0.0), f) for f in c.get("fears", ())), default=(0.0, ""))
            if worst[0]:
                x.append(("fear", worst[1], "", -p.fear_weight * worst[0] * (1 - 0.45 * v.traits[7] - 0.15 * v.traits[8])))
        if on["self_image"]:
            x += [("self", k, "", 1.1 * z * (v.self_image[V.IMAGE_IX[k]] - 0.5)) for k, z in image.items()]
        nerve = image.get("courage", 0.0)
        if on["emotions"] and nerve:
            x.append(("emotion", "confidence", "", p.emotion_weight * 0.8 * nerve * (emo[4] - base[4])))
            x.append(("emotion", "stress", "", -p.emotion_weight * 0.6 * nerve * (emo[3] - base[3])))
        out.append(x)
    return out


def total(terms) -> float:
    """Score of an alternative: the exact sum, whatever the explanation later rounds or leaves out."""
    return math.fsum(z[3] for z in terms)


def _label(w, c: dict, part: str, key: str, who: str) -> str:
    if part == "context":
        return c.get("base_why") or c["cost"].rstrip(".")
    if part == "relation":
        from ..story.terms import BOND_IX, PT
        return f"{PT[key]}: {w.vits[who].name}" if key in BOND_IX else f"{V.pt(key)} por {w.vits[who].name}"
    if part == "memory":
        return f"O que viveu com {w.vits[who].name}"
    if part == "fear":
        from ..behavior.utility import FEAR_PT
        return f"Medo de {FEAR_PT[key]}"
    if part == "self":
        return f"Quem acredita ser: {V.pt(key).lower()}"
    if part == "emotion":
        return {"confidence": "Confiança em si hoje", "stress": "Estresse hoje"}[key]
    return V.pt(key)


def reasons(w, c: dict, terms) -> list[dict]:
    """The same numbers told as reasons, largest first."""
    lines = [{"k": part, "label": _label(w, c, part, key, who), "v": round(z, 3)} for part, key, who, z in terms if abs(z) >= 0.005]
    lines.sort(key=lambda d: -abs(d["v"]))
    return lines


def weigh(w, v, stage: dict) -> list[dict]:
    """Every alternative with its score and its named reasons. Pure; also used by the interface."""
    return [{"id": c["id"], "label": c["label"], "cost": c["cost"], "score": total(x), "why": reasons(w, c, x),
             "blocked": "" if rules.holds(w, c.get("requires", [])) else "não tem como agora"}
            for c, x in zip(stage["choice"], contributions(w, v, stage))]


def run_stage(w, sid: str, k: str, alone: bool = False) -> None:
    """The actor of this moment chooses. ``alone``: the player handed the decision back."""
    seed, st = w.content.seeds[sid], w.scenes[sid]
    stage = next(s for s in seed["stage"] if s["id"] == k)
    here = present(w, sid)
    if stage["actor"] not in here:
        conclude(w, sid)
        return
    v = w.vits[stage["actor"]]
    options = weigh(w, v, stage)
    if v.id == w.focus and w.autonomy != "autonomous" and not alone:
        w.pending = {"kind": "cena", "vit": v.id, "seed": sid, "stage": k, "t": w.time, "title": seed["title"], "text": stage["prompt"],
                     "options": [{**{x: o[x] for x in ("id", "label", "cost", "blocked")}, "score": round(o["score"], 3), "why": o["why"][:4]} for o in options]}
        return
    fit = [o for o in options if not o["blocked"]]
    strategy, _, _, band = C.settings(w, v)
    # one weighty choice sums many motives, so it needs a wider scale than a daily one
    temp = w.p.temperature_scene * (v._cache.temperature if w.on["variability"] else 0.45)
    probs = C.probabilities([o["score"] for o in fit], "max" if strategy == "max" else "softmax", temp, 0.0, band)
    pick = fit[C.pick(probs, w.rng.uniform("cena", v.id))]
    for o, q in zip(fit, probs):
        o["p"] = round(q, 4)
    resolve(w, sid, k, pick["id"], "vit", options)


def resolve(w, sid: str, k: str, choice: str, by: str, options: list[dict] | None = None) -> None:
    """Apply the consequences of one choice."""
    seed, st = w.content.seeds[sid], w.scenes[sid]
    stage = next(s for s in seed["stage"] if s["id"] == k)
    c = next(x for x in stage["choice"] if x["id"] == choice)
    v, here = w.vits[stage["actor"]], present(w, sid)
    if options is None:
        options = weigh(w, v, stage)
    chosen = next(o for o in options if o["id"] == choice)
    st["log"].append({"t": w.time, "stage": k, "choice": choice, "by": by, "vit": v.id})
    w.tell("cena", c["outcome"], here, seed["place"], 0.92, "city", ["historia"],
           {"seed": sid, "stage": k, "choice": choice, "by": by, "vit": v.id, "label": c["label"], "why": chosen["why"][:6]})
    if w.trace == 2 or w.trace == 1 and w.focus == v.id:
        v.log.append({"t": w.time, "kind": "cena", "title": seed["title"], "text": stage["prompt"], "pick": choice, "by": by,
                      "options": [{**o, "score": round(o["score"], 3)} for o in options]})
        del v.log[:-16]
    drives.satisfy(v, w.time, w.p, [(V.DRIVE_IX[d], x) for d, x in c.get("drives", {}).items()], 1.0)
    selfimage.observe(w, v, [(V.IMAGE_IX[d], x) for d, x in c.get("image", {}).items()], [w.vits[x] for x in here if x != v.id], 2.0)
    rules.apply(w, seed, here, c["effects"])
    if "next" in c:
        w.agenda.at(w.time + 5, "scene_stage", {"s": sid, "k": c["next"]})
    else:
        conclude(w, sid)


def conclude(w, sid: str) -> None:
    seed, st = w.content.seeds[sid], w.scenes[sid]
    st["runs"] += 1
    if "cooldown_days" in seed:
        st["state"], st["armed"] = "dormente", clock.day_of(w.time) + seed["cooldown_days"]
    else:
        st["state"] = "resolvida"
