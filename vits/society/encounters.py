"""Meetings between people: invitation, consent, conversation and what each side takes home.

The person approached decides with their own utility. Quality is drawn for the pair (half of
the deviation is shared) and for each side, so two people can leave the same conversation
with different memories of it.
"""
from __future__ import annotations

import math

from ..behavior.activities import (account, depart, free, interrupt, learn_from, note, perform, witnesses)
from ..behavior.moment import appetite
from ..behavior.options import BUSY, approachable, words
from ..biology.body import settle
from ..content import cents
from ..economy import household
from ..psychology import drives, emotions, selfimage
from ..psychology.memory import learn, recall
from ..simulation.clock import DAY
from ..vocab import (AFFECTION, ATTRACTION, ENERGY, FAMILIARITY, HUNGER, HYGIENE, RELATION, RESENTMENT, SOCIAL, TRUST, clamp)
from . import relations, schedule

REMOTE = frozenset(("telefonar",))


# -- consent --------------------------------------------------------------------------------
def respond(w, x, v, a) -> dict:
    """Does ``x`` accept what ``v`` proposes? Returns the decision and its named terms."""
    r, terms = x.rel_to(v.id), [("disposição geral", a.accept_base)]
    for i, load in a.accept:
        terms.append((RELATION[i], load * r[i]))
    terms.append(("vontade de companhia", (1.5 if a.group != "conflito" else 0.0) * (appetite(x.needs[SOCIAL]) - 0.75)))
    if w.time % DAY < 330 or w.time % DAY > 1350:
        terms.append(("isso são horas", -1.8))
    terms.append(("temperamento", 0.7 * (x.traits[2] - 0.5) + 0.4 * (x.traits[3] - 0.5)))
    if x.act is not None and w.acts[x.act].key in BUSY:
        terms.append(("está trabalhando", -0.9 if a.minutes <= 30 else -2.2))
    if x.needs[ENERGY] < 25:
        terms.append(("cansaço", -1.0))
    if v.needs[HYGIENE] < 20:
        terms.append(("aparência", -0.5))
    h = schedule.horizon(w, x, w.time)
    if h is not None and w.time + a.minutes * 0.7 > h:
        terms.append(("tem compromisso", -1.3))
    if w.on["emotions"]:
        e, b = emotions.at(x, w.time), x._cache.baseline
        terms.append(("humor", 0.8 * (e[0] - b[0]) - 0.9 * (e[3] - b[3]) + 0.5 * (e[2] - b[2])))
    if w.on["memory"]:
        terms.append(("lembranças", 1.5 * recall(w, x)[0].get(v.id, 0.0)))
    if a.adult:
        if not relations.can_romance(w, x, v):
            return {"yes": False, "p": 0.0, "terms": [("não é uma possibilidade", -99.0)]}
        hurt = relations.breaches(w, x, v.id)
        if hurt:
            terms.append(("compromisso com outra pessoa", -(1.5 + 2.4 * max(0.0, x.rel_to(hurt)[AFFECTION]) + 1.6 * x.traits[5])))
    if w.story is not None:
        from ..story import hooks
        terms = hooks.answer(w, x, v, a, terms)
    if a.id == "pedir_emprestimo":
        purse = w.ledger.balance(x.id)
        terms.append(("folga no bolso", 1.6 * math.tanh((purse - 1500) / 2500) + 0.6 * (x.traits[3] - 0.5) + 0.6 * (x.drives[10] - 0.5) * (v.house == x.house)))
    total = sum(t for _, t in terms)
    prob = 1 / (1 + math.exp(-max(-40.0, min(40.0, total / w.p.accept_temperature))))
    return {"yes": w.rng.uniform("consentimento", x.id) < prob, "p": round(prob, 3), "terms": terms}


# -- approaching -----------------------------------------------------------------------------
def approach(w, v, o) -> None:
    """Start of an interaction: by phone, face to face, or walking to where the other person should be."""
    a, x = o.a, w.vits[o.target]
    if w.story is not None and _hold(w, v, x, o):
        return
    info = {k: z for k, z in o.info.items() if k in ("fato", "noite", "encontro")}
    v.last[f"{a.id}>{x.id}"] = v.last[a.id] = w.time
    if a.impulse and w.on["impulses"]:
        v.urges.pop(a.impulse, None)
    if a.remote and (w.story is None or x.place != (v.place or v.home)):
        if w.story is not None and o.story is not None and not reachable(w, x):
            from ..story import moves
            moves.leave_word(w, v, x, a)
            return
        if not reachable(w, x) or not consent(w, v, x, a):
            decline(w, v, x, a, unanswered=not reachable(w, x))
            return
        start(w, v, x, a, v.place or v.home, info)
        return
    if o.info.get("visita"):
        if v.phone and x.phone:  # arranged beforehand: the other person waits
            if not reachable(w, x) or x.place in ("", None) or not consent(w, v, x, a):
                decline(w, v, x, a, unanswered=not reachable(w, x))
                return
            place = x.place if a.id != "sair_juntos" else "lugar.orla"
            travel = max(1, w.content.travel(v.place or v.home, place))
            interrupt(w, x, "convite")
            perform(w, [x], w.content.actions["esperar"], x.place, travel + 3, {"espera": v.id})
            depart(w, v, a.id, place, travel, dict(info, alvo=x.id, combinado=True))
        else:
            place = o.place if a.id != "sair_juntos" else x.home
            depart(w, v, a.id, place, max(1, w.content.travel(v.place or v.home, place)), dict(info, alvo=x.id))
        return
    if not approachable(w, x) or x.place != (v.place or v.home) or not consent(w, v, x, a):
        decline(w, v, x, a)
        return
    start(w, v, x, a, v.place or v.home, info)


def _hold(w, v, x, o) -> bool:
    """Somebody asks something of the person the player accompanies: the answer belongs to the player."""
    if x.id != w.focus or w.autonomy == "autonomous" or o.story is None or w.reply is not None and w.reply.get("player"):
        return False
    from ..story import moves
    if o.a.id in moves.ENDING or not (o.a.adult or o.a.major) or o.a.remote and not reachable(w, x) or not o.a.remote and x.place != (v.place or v.home):
        return False
    from ..behavior.options import words
    text = o.a.label.format(**words(w, o.info, x.id, o.place))
    w.pending = {"kind": "resposta", "vit": x.id, "from": v.id, "t": w.time, "title": f"{v.name} espera uma resposta", "text": f"{v.name}: {text[0].lower()}{text[1:]}.",
                 "ask": {"act": o.a.id, "place": o.place, "travel": o.travel, "info": dict(o.info)},
                 "options": [{"id": "sim", "label": "Aceitar", "cost": "", "score": 0.0, "blocked": "", "why": []}, {"id": "nao", "label": "Recusar", "cost": "", "score": 0.0, "blocked": "", "why": []}]}
    return True


def reply(w, asked: dict, yes: bool | None) -> None:
    """The player answered for the person who was asked, or handed the answer back (None)."""
    from ..behavior.options import Option
    v, x, k = w.vits[asked["from"]], w.vits[asked["vit"]], asked["ask"]
    a = w.content.actions[k["act"]]
    w.reply = {"player": True, "yes": yes, "p": 1.0 if yes else 0.0, "terms": [("escolha do jogador", 0.0)]}
    approach(w, v, Option(a, k["place"], k["travel"], target=x.id, info=dict(k["info"]), story=w.content.story.moves.get(a.id)))
    w.reply = None
    for p in (v, x):
        if p.act is None:
            free(w, p)


def reachable(w, x) -> bool:
    """Would this person pick up the phone right now?"""
    return not x.asleep and (x.act is None or w.acts[x.act].phase == "act" and approachable(w, x))


def meet(w, v, a, info: dict) -> None:
    """Arrival at the other person's place."""
    x = w.vits[info["alvo"]]
    extra = {k: z for k, z in info.items() if k == "fato"}
    waiting = x.act is not None and w.acts[x.act].info.get("espera") == v.id
    if info.get("combinado"):
        if waiting:
            start(w, v, x, a, v.place, extra)
        else:
            free(w, v)
        return
    if x.place != v.place or not approachable(w, x):
        v.stats["closed_doors"] += 1
        v.last[f"porta>{x.id}"] = w.time
        emotions.feel(w, v, {"frustration": 0.08, "loneliness": 0.06})
        if v.rel_to(x.id)[AFFECTION] > 0.4:
            note(w, v, "porta", -0.2, 0.25, (), (x.id,), alvo=x.name)
        free(w, v)
        return
    if consent(w, v, x, a):
        start(w, v, x, a, v.place, extra)
    else:
        decline(w, v, x, a)


def consent(w, v, x, a) -> bool:
    settle(x, w.time, w.p)
    answer = w.reply if w.reply is not None and w.reply.get("player") and w.reply["yes"] is not None else respond(w, x, v, a)
    if w.story is not None:
        w.reply = answer
    x.stats["asked"] += 1
    x.stats["accepted"] += answer["yes"]
    if w.trace == 2 or w.trace == 1 and w.focus in (v.id, x.id):
        x.log.append({"t": w.time, "kind": "resposta", "act": a.id, "who": v.id, "yes": answer["yes"], "p": answer["p"],
                      "why": [[n, round(z, 3)] for n, z in answer["terms"] if abs(z) >= 0.01]})
        del x.log[:-16]
    return answer["yes"]


def decline(w, v, x, a, unanswered: bool = False) -> None:
    """A no. It costs a few minutes and, for some people, a bit of pride."""
    v.stats["refused"] += 1
    if not unanswered:
        sting = 0.10 + 0.14 * v.traits[4] + (0.22 if a.adult else 0.0)
        emotions.feel(w, v, {"rejection": sting, "confidence": -0.05})
        relations.change(w, v, x.id, ((AFFECTION, -0.25), (RESENTMENT, 0.25)), w.p.relation_step)
        learn_from(w, v, a, -0.35)
        if a.adult or v.rel_to(x.id)[AFFECTION] > 0.45:
            note(w, v, "recusa", -0.35, 0.3 + (0.25 if a.adult else 0.0), ("rejeicao",) + (("amor",) if a.adult else ()), (x.id,), alvo=x.name)
    if w.story is not None:
        from ..story import hooks
        hooks.declined(w, v, x, a, unanswered)
        w.reply = None
    w.agenda.at(w.time + 3, "free", {"v": v.id}, 4, w.rng.tiebreak(w.time + 3, v.id))


def start(w, v, x, a, place: str, info: dict) -> None:
    for one in (v, x):  # stopping work for a chat uses up the break
        if one.act is not None and w.acts[one.act].key in BUSY or schedule.at_shift(one, w.time):
            one.last["~pausa"] = w.time
    interrupt(w, x, "encontro")
    if v.act is not None:
        interrupt(w, v, "encontro")
    minutes = a.minutes * w.content.registry.draw("acao.duracao", w.rng, v.id)
    here = place
    if a.id == "sair_juntos" and place != "lugar.orla":
        minutes += w.content.travel(place, "lugar.orla")
        here = "lugar.orla"
    if a.cost:
        pay = min(a.cost, w.ledger.balance(v.id))
        if pay:
            w.ledger.post(w.time, v.id, "ext.fornecedores", pay, "presentes" if a.id in ("presentear", "oferecer_presente") else "lazer", a.label.format(alvo=x.name))
    info = dict(info, alvo=x.id)
    if a.remote and (w.story is None or x.place != place):
        _remote(w, v, x, a, max(3, round(minutes)), info)
    else:
        perform(w, [v, x], a, here, max(4, round(minutes)), info)


def _remote(w, v, x, a, minutes: int, info: dict) -> None:
    """A call keeps each person where they are."""
    place_v, place_x = v.place or v.home, x.place
    act = perform(w, [v, x], a, place_v, minutes, info)
    w.move(x, place_x)
    act.info["remoto"] = place_x


# -- quality -----------------------------------------------------------------------------------
CONFLICT = {"discutir": -0.30, "confrontar": -0.16, "cobrar": -0.18}


def quality(w, me, other, a, shared: float, initiator: bool) -> float:
    r = me.rel_to(other.id)
    q = 0.16 + 0.40 * r[AFFECTION] + 0.20 * r[TRUST] - 0.55 * r[RESENTMENT] + 0.26 * relations.compatibility(w, me.id, other.id)
    if a.id in CONFLICT:
        q = CONFLICT[a.id] + 0.35 * (other.traits[3] - 0.4) + 0.3 * (other.traits[5] - 0.5) + 0.25 * r[AFFECTION] + 0.15 * (me._cache.control - 0.5)
    elif a.id == "desabafar":
        q += 0.35 * (0.6 * other.traits[3] + 0.25 * other.traits[4] + 0.15 * other.traits[5] - 0.45) if initiator else -0.05
    elif a.id == "ensinar":
        q += 0.25 * ((me if initiator else other).traits[1] - 0.45)
    elif a.id == "debater" and me.politics and other.politics:
        far = sum(abs(me.politics[k] - other.politics[k]) for k in ("property", "distribution", "regime", "culture")) / 8
        q += 0.10 - 0.95 * far * (1.25 - me.politics["openness"])
    elif a.adult:
        q += 0.45 * r[ATTRACTION] - 0.12
    elif a.id in ("presentear", "ajudar") and not initiator:
        q += 0.14
    if w.on["emotions"]:
        e, b = emotions.at(me, w.time), me._cache.baseline
        q += 0.30 * (e[0] - b[0]) - 0.35 * (e[3] - b[3]) - 0.20 * (e[1] - b[1])
    if other.needs[HYGIENE] < 20:
        q -= 0.12
    if me.needs[HUNGER] < 20 or me.needs[ENERGY] < 18:
        q -= 0.12
    own = w.content.registry.draw("social.qualidade", w.rng, me.id, "encontro")
    dev = 0.7071 * (shared + own)
    return clamp(q + (dev if w.on["variability"] else 0.35 * dev), -1.0, 1.0)


def conclude(w, act, a, people, done: float) -> None:
    """Consequences for both sides: needs were integrated already; here come bonds, moods and memories."""
    v, x = people
    pair = "/".join(sorted((v.id, x.id)))
    shared = w.content.registry.draw("social.qualidade", w.rng, pair, "encontro.comum")
    q = {v.id: quality(w, v, x, a, shared, True), x.id: quality(w, x, v, a, shared, False)}
    if done < 0.4:  # cut short: little happened
        q = {k: z * 0.4 for k, z in q.items()}
    p, detail = w.p, {}
    if w.story is not None:
        from ..story import hooks, narrator
    for me, other, first in ((v, x, True), (x, v, False)):
        z = q[me.id]
        account(me, a, w.time - act.start) if first else _count_received(me, a, w.time - act.start)
        size = p.relation_step * (0.2 + 1.5 * abs(z)) * (0.35 + 0.65 * done)
        if z < 0:
            size *= p.negativity
        elif w.story is not None:
            size *= hooks.fresh(w, v.id, x.id)
        if a.group == "cuidado":
            size *= 0.6 if first else 1.15
        detail[me.id] = relations.change(w, me, other.id, a.good if z >= 0 else a.bad, size)
        relations.touch(w, me, other.id)
        mood = {"satisfaction": 0.34 * z, "loneliness": -0.30 * done} if z >= 0 else {"frustration": -0.35 * z, "satisfaction": 0.25 * z, "stress": -0.12 * z}
        if a.adult and z > 0:
            mood["hope"] = 0.25 * z
        emotions.feel(w, me, mood)
        drives.satisfy(me, w.time, p, a.drives, done * (0.5 + 0.5 * z) if z > 0 else 0.15)
        if w.story is None or a.id not in w.content.story.moves:
            _remember(w, me, other, a, z, first, act)
    if a.emotions:
        emotions.feel(w, v, a.emotions, done * (1.0 if q[v.id] > 0 else 0.3))
    learn_from(w, v, a, q[v.id])
    from ..narrative.life import fulfil
    fulfil(w, v, a.id, x.id, act.place, q[v.id])
    fulfil(w, x, a.id, v.id, act.place, q[x.id])
    seen = [x] + [o for o in witnesses(w, v, act.place) if o.id != x.id and "remoto" not in act.info]
    selfimage.observe(w, v, a.image, seen, done)
    if a.id in EFFECT:
        EFFECT[a.id](w, v, x, act, q, done, seen)
    told = None
    if w.story is not None:
        told = hooks.after(w, act, a, v, x, q, done, seen)
    heat = max(abs(q[v.id]), abs(q[x.id]))
    weight = 0.10 + 0.38 * heat + (0.20 if a.group in ("romance", "conflito") else 0.0)
    if told is not None:
        if weight > 0.24 and not told.get("cut"):
            w.tell("encontro", narrator.line(w, told), [v.id, x.id], act.place, weight, hooks.scope(w, a, v, x), a.tags, {"act": a.id, "q": {k: round(z, 2) for k, z in q.items()}, "delta": detail, "story": told["id"]})
    elif weight > 0.24:
        text = f"{v.name} {a.past.format(**words(w, {}, x.id, act.place))}"
        if "remoto" not in act.info and act.place not in (v.home,) and not a.adult:
            text += f" {w.loc(act.place)}"
        scope = "private" if a.id in ("desabafar", "fofocar") else "house" if act.place.startswith("casa.") else "city"
        w.tell("encontro", text + ".", [v.id, x.id], act.place, weight, scope, a.tags,
               {"act": a.id, "q": {k: round(z, 2) for k, z in q.items()}, "delta": detail})
    v.stats["met"] += 1


def _count_received(me, a, elapsed: int) -> None:
    n, m = me.stats["got"], me.stats["min"]
    n[a.id] = n.get(a.id, 0) + 1
    m[a.group] = m.get(a.group, 0) + elapsed


def _remember(w, me, other, a, z: float, first: bool, act) -> None:
    last = me.met.get(other.id)
    rare = 0.10 if last is None or last[1] < 3 else 0.0
    weight = 0.12 + 0.55 * abs(z) + rare + (0.18 if a.group in ("romance", "conflito") else 0.0)
    if weight < 0.36:
        return
    pool = w.content.templates["memory"]
    key = a.id if first or f"{a.id}_alvo" not in pool else f"{a.id}_alvo"
    if key in pool:
        note(w, me, key, z, min(0.85, weight), a.tags, (other.id,), alvo=other.name,
             lugar=w.loc(act.place, me) if "remoto" not in act.info else "por telefone")


# -- effects of specific interactions -----------------------------------------------------------
def _gossip(w, v, x, act, q, done, seen):
    fid = act.info.get("fato")
    if fid and fid in v.knows and done > 0.4:
        tell(w, v, x, fid)


def tell(w, v, x, fid: str) -> None:
    """Pass a fact on. Certainty decays with each mouth and with distrust of the teller."""
    v.knows[fid]["told"].append(x.id)
    fidelity = w.content.registry.draw("rumor.fidelidade", w.rng, v.id)
    conf = v.knows[fid]["conf"] * fidelity * (0.7 + 0.3 * max(0.0, x.rel_to(v.id)[TRUST]))
    if learn(w, x, fid, conf, "contaram", v.id):
        f = w.fact(fid)
        react(w, x, fid, v.id)
        w.tell("segredo", f"{v.name} contou a {x.name}: {f['text']}", [v.id, x.id], x.place, 0.5, "private", ["segredo"], {"fato": fid})


def react(w, x, fid: str, source: str = "") -> None:
    """What learning a fact does to the listener's bonds and mood."""
    f = w.fact(fid)
    if "breach" in f:
        relations.discover_breach(w, x, fid)
        return
    for who, harm in f["harm"].items():
        if who == x.id:
            emotions.feel(w, x, {"stress": 0.2 * harm, "rejection": 0.15 * harm})
            continue
        r = x.rel_to(who)
        kind = 1.0 if x.id in f["about"] else 0.45  # it hurts more when it concerns oneself
        justice = x.drives[11]
        relations.change(w, x, who, ((TRUST, -0.8 * harm), (RESENTMENT, 0.5 * harm * (0.4 + justice)), (4, -0.3 * harm)), 0.16 * kind * (1.1 - 0.5 * max(0.0, r[AFFECTION])))


def _talk_politics(w, v, x, act, q, done, seen):
    from .politics import persuade
    persuade(w, v, x, q[x.id], done)
    persuade(w, x, v, q[v.id], done * 0.8)


def _apologise(w, v, x, act, q, done, seen):
    if q[x.id] > 0:
        emotions.feel(w, v, {"stress": -0.15, "satisfaction": 0.1})


def _date(w, v, x, act, q, done, seen):
    if done > 0.3 and w.story is None:
        others = [o for o in seen if o.id != x.id]
        relations.record_breach(w, v, x.id, others)
        relations.record_breach(w, x, v.id, others)


def _commit(w, v, x, act, q, done, seen):
    if q[v.id] <= 0.05 or q[x.id] <= 0.05:
        return
    def settled(z):
        return 0.5 * z.drives[10] + 0.3 * z.drives[12] + 0.3 * z.drives[0] + 0.3 * z.drives[5] - 0.6 * z.drives[4] - 0.3 * z.drives[14]
    s = settled(v) + settled(x)
    relations.agree(w, v.id, x.id, "exclusivo" if s > 0.25 else "sem_rotulo" if s > -0.45 else "aberto")


def _lend(w, v, x, act, q, done, seen):
    amount = min(2000, int(w.ledger.balance(x.id) * 0.25))
    if amount < 100:
        return
    w.ledger.post(w.time, x.id, v.id, amount, "empréstimo", f"{x.name} emprestou a {v.name}")
    household.owe(w, v.id, x.id, amount, f"empréstimo de {x.name}", 12, "pessoal")
    emotions.feel(w, v, {"stress": -0.15, "safety": 0.12})


def _collect(w, v, x, act, q, done, seen):
    for d in [d for d in w.debts if d["creditor"] == v.id and d["debtor"] == x.id]:
        able = max(0, w.ledger.balance(x.id) - 150)
        paid = household.pay_debt(w, d, x.id, round(able * (0.35 + 0.6 * x.traits[5])))
        if paid:
            relations.change(w, v, x.id, ((TRUST, 0.6), (RESENTMENT, -0.8)), w.p.relation_step)
            w.tell("divida", f"{x.name} pagou {paid / 100:.2f} coroas a {v.name}.".replace(".", ",", 1), [v.id, x.id], act.place, 0.45, "private", ["divida"])
        if d in w.debts:
            d["due"] = w.time + 4 * DAY


def _clear_air(w, v, x, act, q, done, seen):
    if q[x.id] > 0.1:
        relations.change(w, x, v.id, ((RESENTMENT, -0.6), (4, 0.4)), w.p.relation_step)


EFFECT = {"fofocar": _gossip, "debater": _talk_politics, "pedir_desculpas": _apologise, "flertar": _date, "sair_juntos": _date,
          "propor_acordo": _commit, "pedir_emprestimo": _lend, "cobrar": _collect, "confrontar": _clear_air}


# -- the table ------------------------------------------------------------------------------------
def serve(w, cook) -> None:
    """Food is ready: whoever is home, awake, hungry enough and free sits down together."""
    house = w.houses[cook.home]
    guests = []
    for vid in sorted(w.at[house.id]):
        x = w.vits[vid]
        if x.id == cook.id or x.home != house.id or not approachable(w, x):
            continue
        settle(x, w.time, w.p)
        if x.needs[HUNGER] < 80 and household.edible(w.content, x, house.dish):
            guests.append(x)
    guests = guests[:max(0, house.portions - 1)]
    if not guests or not household.edible(w.content, cook, house.dish):
        return
    for x in guests:
        interrupt(w, x, "jantar")
    house.portions -= len(guests) + 1
    a = w.content.actions["refeicao_em_familia"]
    w.agenda.at(w.time, "meal", {"h": house.id, "v": [cook.id] + [x.id for x in guests], "d": house.dish}, 2)


def sit_down(w, house, ids: list[str], dish: str) -> None:
    people = [w.vits[x] for x in ids if w.vits[x].act is None and w.vits[x].place == house.id]
    if len(people) < 2:
        house.portions += len(ids)
        for v in people:
            free(w, v)
        return
    a = w.content.actions["refeicao_em_familia"]
    perform(w, people, a, house.id, a.minutes, {"prato": w.content.dishes[dish]["name"], "prato_id": dish})


def conclude_meal(w, act, a, people, done: float) -> None:
    """A shared meal: many small bonds, sometimes a silence that says more."""
    shared = w.content.registry.draw("social.qualidade", w.rng, act.place, "encontro.comum")
    for me in people:
        account(me, a, w.time - act.start)
        me.last[a.id] = w.time
        others = [o for o in people if o.id != me.id]
        warm = sum(me.rel_to(o.id)[AFFECTION] - 1.3 * me.rel_to(o.id)[RESENTMENT] for o in others) / len(others)
        own = w.content.registry.draw("social.qualidade", w.rng, me.id, "encontro")
        q = clamp(0.10 + 0.55 * warm + (0.7071 if w.on["variability"] else 0.25) * (shared + own), -1, 1)
        for o in others:
            loads = ((AFFECTION, 0.5), (FAMILIARITY, 0.4), (TRUST, 0.2)) if q >= 0 else ((AFFECTION, -0.4), (RESENTMENT, 0.3))
            relations.change(w, me, o.id, loads, w.p.relation_step * (0.15 + 0.6 * abs(q)) * done / math.sqrt(len(others)))
            relations.touch(w, me, o.id)
        emotions.feel(w, me, {"loneliness": -0.25 * done, "satisfaction": 0.2 * q} if q >= 0 else {"stress": -0.15 * q})
        drives.satisfy(me, w.time, w.p, a.drives, 0.7 * done)
        if abs(q) > 0.5:
            note(w, me, a.id, q, 0.3 + 0.2 * abs(q), ("familia", "comida"), [o.id for o in others])
    if len(people) >= 4:
        w.tell("mesa", f"{len(people)} pessoas à mesa {w.loc(act.place)}: {act.info['prato']}.", act.vits, act.place, 0.26, "house", ["familia"])


__all__ = ["approach", "meet", "conclude", "conclude_meal", "serve", "sit_down", "respond", "tell", "react", "cents", "free"]
