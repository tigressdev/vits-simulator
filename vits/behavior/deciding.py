"""One decision, from the situation to the act: eligible options, scores, choice, record.

The record (``v.log``) is written after the choice and reads nothing random, so turning the
trace on or off never changes a simulation.
"""
from __future__ import annotations

import math

from ..biology.body import settle
from ..psychology import memory
from ..society import schedule
from ..simulation.clock import DAY
from ..vocab import BLADDER, ENERGY, HUNGER, NEEDS, pt
from . import activities, choice as C, utility
from .moment import Moment
from .options import available, label_of

RELIEF = {
    BLADDER: frozenset(("usar_banheiro", "esperar")),
    ENERGY: frozenset(("dormir", "cochilar")),
    HUNGER: frozenset(("comer_em_casa", "lanchar", "cozinhar", "comer_fora", "refeicao_comunitaria", "almoco_no_trabalho")),
}
LOG = 16


def free_event(w, data) -> None:
    v = w.vits[data["v"]]
    if v.act is None:
        decide(w, v)


def survey(w, v):
    """Situation, eligible options and their scores. Pure apart from committing elapsed time."""
    m = Moment(w, v)
    blocked: list = []
    options = available(w, v, m, blocked)
    if m.critical is not None:
        relief = [o for o in options if o.a.id in RELIEF[m.critical]]
        if not relief and m.critical == HUNGER:
            relief = [o for o in options if o.a.id == "fazer_compras"]
        options = relief or options
    scored = [utility.score(w, v, m, o) for o in options]
    return m, options, scored, blocked


def decide(w, v) -> None:
    settle(v, w.time, w.p)
    schedule.expire(w, v)
    if v.needs[BLADDER] < 1.0:
        activities.accident(w, v)
    if v.needs[ENERGY] < 1.5:
        activities.collapse(w, v)
        return
    steer = w.autonomy if v.id == w.focus else "autonomous"
    m, options, scored, blocked = survey(w, v)
    if steer != "autonomous":
        if v.queue and obey(w, v, m, options, scored, blocked):
            return
        if steer == "directed" and m.critical is None:  # the body still answers for itself in an emergency
            activities.stand_by(w, v)
            return
        if steer == "hybrid":
            keep = [k for k, o in enumerate(options) if not (o.a.major and w.time - v.last.get(f"não>{o.key}", -DAY) < DAY)]
            options, scored = [options[k] for k in keep], [scored[k] for k in keep]
    strategy, temp, eps, band = C.settings(w, v)
    scores = [s for s, _ in scored]
    probs = C.probabilities(scores, strategy, temp, eps, band)
    i = C.pick(probs, w.rng.uniform("escolha", v.id))
    if steer == "hybrid" and options[i].a.major:
        ask(w, v, m, options, scored, i)
        return
    best = max(probs)
    v.stats["decisions"] += 1
    v.stats["entropy"] += -math.fsum(q * math.log(q) for q in probs if q > 1e-12)
    v.stats["best"] += scores[i] >= max(scores) - 1e-12
    v.stats["surprise"] += best > 0.6 and probs[i] < 0.1
    v.stats["same"] += options[i].a.id == v.stats["prev"]
    v.stats["prev"] = options[i].a.id
    carry_out(w, v, m, options, scored, probs, i, blocked, "vit")


def carry_out(w, v, m, options, scored, probs, i: int, blocked, by: str) -> None:
    o, (total, parts) = options[i], scored[i]
    if w.on["memory"] and abs(parts[5]) > 0.35:  # taking part in a choice keeps a memory alive
        sign = -parts[5] if o.a.grudge else parts[5]
        memory.reinforce(w, v, memory.strongest(w, v, o.target, o.a.tags, sign))
    if w.trace == 2 or w.trace == 1 and v.id == w.focus:
        record(w, v, m, options, scored, probs, i, blocked, by)
    activities.begin(w, v, o)


def record(w, v, m, options, scored, probs, i, blocked, by: str) -> None:
    order = sorted(range(len(options)), key=lambda k: (-scored[k][0], k))
    top = [k for k in order if k != i][:3]
    o = options[i]
    seen, why_not = set(), []
    for a, why in blocked:
        if a.id not in seen and why:
            seen.add(a.id)
            why_not.append([a.label.split("{")[0].strip() or a.id, why])
    v.log.append({
        "t": w.time, "kind": "decisao", "act": o.a.id, "target": o.target, "place": o.place, "label": label_of(w, o), "by": by,
        "score": round(scored[i][0], 3), "p": round(probs[i], 4) if probs else 1.0, "n": len(options),
        "critical": m.critical, "needs": [round(x, 1) for x in m.needs],
        "why": utility.explain(w, v, m, o, scored[i][1]),
        "others": [{"label": label_of(w, options[k]), "act": options[k].a.id, "target": options[k].target, "score": round(scored[k][0], 3),
                    "p": round(probs[k], 4) if probs else 0.0, "why": utility.explain(w, v, m, options[k], scored[k][1])[:4]} for k in top],
        "blocked": why_not[:10],
    })
    del v.log[:-LOG]


# -- player in charge ----------------------------------------------------------------------------------
def alert(w, v, text: str, kind: str = "aviso") -> None:
    w.alerts.append({"t": w.time, "vit": v.id, "text": text, "kind": kind})
    del w.alerts[:-30]


def obey(w, v, m, options, scored, blocked) -> bool:
    """Carry out the first queued order that is possible right now."""
    while v.queue:
        order = v.queue.pop(0)
        for i, o in enumerate(options):
            if o.a.id == order["act"] and o.target == order.get("target", "") and order.get("place", o.place) == o.place:
                carry_out(w, v, m, options, scored, [], i, blocked, "jogador")
                return True
        a = w.content.actions[order["act"]]
        why = next((x for b, x in blocked if b.id == order["act"] and x), "não é possível agora")
        if m.critical is not None and order["act"] not in RELIEF[m.critical]:
            why = f"{pt(NEEDS[m.critical]).lower()} no limite"
        elif a.below and any(m.needs[k] > x for k, x in a.below):
            why = "não precisa agora"
        alert(w, v, f"{a.label.split('{')[0].strip()}: {why}.", "recusa")
    return False


def ask(w, v, m, options, scored, i: int) -> None:
    """Hybrid mode: a major decision waits for the player. The simulation stops here."""
    scores = [s for s, _ in scored]
    order = sorted(range(len(options)), key=lambda k: (-scores[k], k))
    keep = [i] + [k for k in order if k != i and not options[k].a.major][:3]
    wish = label_of(w, options[i])
    w.pending = {"kind": "maior", "vit": v.id, "t": w.time, "title": "Uma decisão grande", "text": f"{v.name} está pensando nisto: {wish[0].lower()}{wish[1:]}.",
                 "options": [{"id": options[k].key, "label": label_of(w, options[k]), "cost": "", "score": round(scores[k], 3), "blocked": "",
                              "why": utility.explain(w, v, m, options[k], scored[k][1])[:4]} for k in keep]}


def settle_major(w, v, key: str, asked: dict, by: str = "jogador") -> None:
    """The player answered: take that exact option, which is still available because time stood still.

    Turning a big step down is remembered for a day, so the same question does not come back at once.
    """
    m, options, scored, blocked = survey(w, v)
    i = next(k for k, o in enumerate(options) if o.key == key)
    if asked["options"][0]["id"] != key:
        v.last[f"não>{asked['options'][0]['id']}"] = w.time
    carry_out(w, v, m, options, scored, [], i, blocked, by)


def menu(w, v) -> dict:
    """Everything this person could do now, ranked, plus what is blocked. Read-only for the interface."""
    from copy import copy
    ghost = copy(v)  # settle() must not commit time from a mere look
    ghost.stats = {**v.stats, "need": list(v.stats["need"]), "low": list(v.stats["low"])}
    settle(ghost, w.time, w.p)
    m, options, scored, blocked = survey(w, ghost)
    strategy, temp, eps, band = C.settings(w, v)
    probs = C.probabilities([s for s, _ in scored], strategy, temp, eps, band)
    order = sorted(range(len(options)), key=lambda k: (-scored[k][0], k))
    return {"options": [{"act": options[k].a.id, "target": options[k].target, "place": options[k].place, "label": label_of(w, options[k]),
                         "group": options[k].a.group, "score": round(scored[k][0], 3), "p": round(probs[k], 4),
                         "why": utility.explain(w, ghost, m, options[k], scored[k][1])[:5]} for k in order],
            "blocked": [[a.label.split("{")[0].strip() or a.id, why] for a, why in blocked if why]}
