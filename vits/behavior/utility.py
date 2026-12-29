"""Utility of an option for one person, and the same number told as reasons.

score = needs + drives + personality + emotion + bond + memory + commitment + urge + habit
        + desire - fear + context - time - money - effort - repetition - overlap - betrayal

Every term has its own scale parameter (data/parameters/model.toml). The total is bounded by
``score_limit``. ``explain`` recomputes the parts with names attached; a test checks that the
named parts always add up to the score that was actually used.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..biology import sleep
from ..biology.body import WEIGHT, discomfort
from ..psychology import emotions, memory
from ..society import relations
from ..vocab import AFFECTION, BLADDER, ENERGY, RESENTMENT, TRUST

PARTS = ("needs", "drives", "personality", "emotion", "relation", "memory", "duty", "impulse", "habit", "want", "fear", "context",
         "time", "money", "effort", "repeat", "overlap", "commitment")
PART_PT = {"needs": "Necessidades", "drives": "Motivações", "personality": "Jeito de ser", "emotion": "Estado de espírito",
           "relation": "Vínculo", "memory": "Lembranças", "duty": "Compromisso", "impulse": "Impulso", "habit": "Experiência",
           "want": "Desejo atual", "fear": "Medo", "context": "Situação", "time": "Tempo", "money": "Dinheiro", "effort": "Esforço",
           "repeat": "Repetição", "overlap": "Atropela compromisso", "commitment": "Acordo com alguém"}
ORDER = {k: i for i, k in enumerate(PARTS)}
COMPANY = {"social": 1.0, "cívico": 1.0, "romance": 0.7, "cuidado": 0.75}  # how much each family of contact satiates


def sleep_forecast(w, v, m, o) -> float:
    """Energy this person expects to recover, using what they know: the bed, the hour and their own body."""
    tau = w.p.sleep_tau_h * 60 / max(0.25, o.scale * (0.72 + 0.56 * v.body[1]))
    minutes = sleep.wake_time(m.needs[ENERGY], tau, m.t + o.travel, v._cache.shift, v.age)
    if m.horizon is not None:
        minutes = min(minutes, max(20, m.horizon - m.t))
    return sleep.expected_gain(m.needs[ENERGY], tau, minutes)


def _need_gains(w, v, m, o):
    a = o.a
    if a.id == "dormir":
        return ((ENERGY, sleep_forecast(w, v, m, o)),)
    if a.id == "cochilar":
        return ((ENERGY, 16.0 * o.scale),)
    k = o.scale * min(1.0, o.minutes / a.minutes) if a.minutes else o.scale
    return tuple((i, g * k if g > 0 else g) for i, g in a.needs)


def _need_value(m, curve, i, gain) -> float:
    level = m.needs[i]
    after = level + gain
    after = 0.0 if after < 0 else 100.0 if after > 100 else after
    return WEIGHT[i] * (m.disc[i] - discomfort(after, curve))


def drive_loadings(v, o):
    if o.a.id == "projeto":
        return tuple((V.DRIVE_IX[k], x) for k, x in v.project["drives"].items())
    if o.appt is not None and o.a.id == "cena":
        return tuple((V.DRIVE_IX[k], x) for k, x in o.appt.get("drives", {}).items())
    return o.a.drives


def _circadian(w, m, o) -> float:
    c = w.p.circadian_weight * m.night
    if o.a.id == "dormir":  # the body only opens the gate about an hour after dusk quiets down
        gate = w.p.circadian_weight * (m.night - 0.22)
        tired = min(1.2, max(0.0, (100 - m.needs[ENERGY]) / 55))
        return gate * tired if gate > 0 else gate * 1.6
    if o.a.group == "rotina" or m.night <= 0.1:
        return 0.0
    return -0.45 * c * min(1.0, o.minutes / 45)


def _company(m, a, pull: float) -> float:
    """Company satiates: the warmest invitation says little to someone who spent the day with people."""
    share = COMPANY.get(a.group, 0.0) if a.social and not a.grudge else 0.0
    return (m.company - 1.0) * share * pull if pull > 0 else 0.0


def _rest(m, a) -> float:
    return 1.9 * a.rest * (1 - m.needs[ENERGY] / 100) ** 1.3


def _overlap(w, v, m, o) -> float:
    """Opportunity cost of an activity that runs over the next commitment."""
    if o.appt is not None or o.a.id in ("trabalhar", "escola"):
        return 0.0
    end = m.t + o.travel + o.minutes
    if m.in_shift:
        lost = min(end, m.shift[1]) - m.t
        return -w.p.overlap_cost * min(1.0, lost / 60) * m.duty if lost > 8 and o.a.group != "rotina" else 0.0
    if m.horizon is not None and o.a.id != "dormir" and o.travel and m.t + o.travel > m.horizon - 10:
        return -w.p.overlap_cost * m.duty * 0.6
    return 0.0


def _want(m, o) -> tuple[float, str]:
    best, text = 0.0, ""
    for x in m.wants.get(o.a.id, ()):
        k = x["match"]
        if "action" not in k and not (o.appt and o.appt.get("seed") == k.get("seed", "")):
            continue
        if "target" in k and o.target != k["target"]:
            continue
        if "place" in k and o.place != k["place"]:
            continue
        if x["weight"] > best:
            best, text = x["weight"], x["text"]
    return best, text


def _theme(m, a) -> float:
    """Average pull of memories that share a theme with the action (one value per action and moment)."""
    x = m.tagged.get(a.ix)
    if x is None:
        x = m.tagged[a.ix] = 0.6 * sum(m.theme.get(tag, 0.0) for tag in a.tags) / len(a.tags)
    return x


def score(w, v, m, o) -> tuple[float, list[float]]:
    p, a, on = w.p, o.a, w.on
    x = [0.0] * 18
    # needs
    curve, disc, needs = p.need_curve, m.disc, m.needs
    s = 0.0
    if a.id == "dormir" or a.id == "cochilar":
        for i, g in _need_gains(w, v, m, o):
            s += _need_value(m, curve, i, g)
    elif a.needs:
        k = o.scale * min(1.0, o.minutes / a.minutes)
        for i, g in a.needs:
            after = needs[i] + (g * k if g > 0 else g)
            after = 0.0 if after < 0 else 100.0 if after > 100 else after
            s += WEIGHT[i] * (disc[i] - discomfort(after, curve))
    x[0] = p.need_weight * s
    # drives: long activities count in full, interrupted ones in part; expected acceptance scales social ones
    push = m.push
    s = 0.0
    for i, load in drive_loadings(v, o):
        s += push[i] * load
    x[1] = s * (o.scale if a.social and not a.grudge else 1.0)
    x[2] = v._cache.affinity[a.ix]
    if m.tilt:
        x[3] = m.tilt[a.group]
    # bond with the person involved
    pull = 0.0
    if o.target:
        r = v.rel_to(o.target)
        s = 0.0
        for i, load in a.bond:
            s += load * r[i]
        x[4] = 0.5 * p.relation_weight * s
        pull = m.person.get(o.target, 0.0) if m.person and o.story is None else 0.0
        if a.grudge:
            pull = -pull
    if on["memory"]:
        if a.tags and o.story is None:
            pull += _theme(m, a)
        x[5] = p.memory_weight * pull
    if a.impulse and v.urges and on["impulses"]:
        x[7] = p.impulse_weight * m.urge(v, a.impulse)
    if on["habits"]:
        h = v.habits.get(a.id)
        if h is not None:
            x[8] = p.habit_weight * (h[0] if h[0] > 0 else p.loss_aversion * h[0])
    if on["wants"]:
        if a.id in m.wants:
            x[9] = p.want_weight * _want(m, o)[0]
        x[10] = -p.fear_weight * v._cache.dread[a.ix][0]
    x[11] = _circadian(w, m, o) + _company(m, a, x[1] + x[4] + x[5]) - a.start_cost
    if a.rest:
        x[11] += _rest(m, a)
    if a.id == "dormir" and m.needs[BLADDER] < 45:
        x[11] -= 2.4 * (1 - m.needs[BLADDER] / 45)
    for part, _, value in o.extra:
        x[ORDER[part]] += value
    # costs
    hours = o.minutes / 60
    if a.id != "dormir" and o.appt is None and a.id not in ("trabalhar", "escola"):
        x[12] = -p.time_cost * hours * (1.0 if m.night < 0.3 else 0.5)
    if o.travel:
        x[12] -= p.walk_cost * o.travel / 60
    if o.cost:
        have = m.purse
        x[13] -= p.money_cost * min(1.0, o.cost / (have + 1)) ** 0.7 * (0.35 + 0.65 * m.tight + 0.3 * v.drives[0])
    if a.effort:
        x[14] = -p.effort_cost * a.effort * hours / 6 * (1.25 - m.needs[ENERGY] / 100)
    if a.habituation:
        last = v.last.get(o.key)
        if last is not None:
            fresh = math.exp(-(m.t - last) / (a.habituation * 60))
            x[15] = -p.repeat_weight * fresh * (1.6 if a.social else 1.5)
    x[16] = _overlap(w, v, m, o)
    if a.adult and o.target:
        if w.story is None:
            hurt = relations.breaches(w, v, o.target)
            if hurt:
                r = v.rel_to(hurt)
                x[17] = -(1.0 + 2.4 * max(0.0, r[AFFECTION]) + 1.6 * v.traits[5] - 1.2 * r[RESENTMENT])
        else:
            from ..story import hooks
            x[17] += hooks.commitment(w, v, o)
    total = sum(x)
    lim = p.score_limit
    return (lim if total > lim else -lim if total < -lim else total), x


# -- explanation ------------------------------------------------------------------------------
FEAR_PT = {"rejeicao": "ouvir um não", "exposicao": "se expor", "ruina": "perder tudo", "divida": "dever", "abandono": "perder alguém",
           "conflito_familiar": "brigar com a família", "fracasso": "fracassar", "irrelevancia": "não importar", "dependencia": "depender dos outros",
           "esquecimento": "ser esquecido", "perda_de_poder": "perder espaço", "traicao": "trair ou ser traído", "injustica": "ser injusto",
           "palco": "falar em público", "conflito": "arrumar briga", "pena": "dar pena"}


def explain(w, v, m, o, parts: list[float], full: bool = True) -> list[dict]:
    """Named reasons, largest first. The values add up to the unclipped score."""
    p, a = w.p, o.a
    lines: list[dict] = []

    def add(part, label, value):
        if abs(value) >= 0.005:
            lines.append({"k": part, "label": label, "v": round(value, 3)})

    for i, g in _need_gains(w, v, m, o):
        after = max(0, min(100, m.needs[i] + g))
        add("needs", f"{V.pt(V.NEEDS[i])}: {m.needs[i]:.0f} → {after:.0f}", p.need_weight * _need_value(m, p.need_curve, i, g))
    k = o.scale if a.social and not a.grudge else 1.0
    for i, load in drive_loadings(v, o):
        add("drives", V.pt(V.DRIVES[i]), m.push[i] * load * k)
    tr = v.traits
    for i, x in a.traits:
        add("personality", V.pt(V.TRAITS[i]), p.personality_weight * x * (tr[i] - 0.5))
    for i, x in a.body:
        add("personality", V.pt(V.BODY[i]), p.personality_weight * x * (v.body[i] - 0.5))
    if m.tilt:
        for name, x in emotions.why(m.emo, v._cache.baseline, p.emotion_weight, a.group):
            add("emotion", V.pt(name), x)
    if o.target:
        r, name = v.rel_to(o.target), w.vits[o.target].name
        for i, x in a.bond:
            add("relation", f"{V.pt(V.RELATION[i])} por {name}" if i != TRUST else f"Confiança em {name}", 0.5 * p.relation_weight * x * r[i])
    given = {}  # parts that arrive with their own label and are listed one by one further down
    for part, _, value in o.extra:
        given[part] = given.get(part, 0.0) + value
    pull = parts[5] - given.get("memory", 0.0)
    if abs(pull) > 1e-12:
        best = memory.strongest(w, v, o.target, a.tags, (-1.0 if a.grudge else 1.0) * pull if o.target else pull)
        add("memory", f"“{best['text']}”" if best else "Lembranças ligadas ao tema", pull)
    if a.impulse and parts[7]:
        add("impulse", f"Impulso: {V.pt(a.impulse).lower()}", parts[7] - given.get("impulse", 0.0))
    if parts[8]:
        add("habit", "Costuma valer a pena" if parts[8] > 0 else "Não costuma dar certo", parts[8])
    if parts[9]:
        add("want", _want(m, o)[1], parts[9])
    dread = parts[10] - given.get("fear", 0.0)
    if abs(dread) > 1e-12:
        add("fear", f"Medo de {FEAR_PT[v._cache.dread[a.ix][1]]}", dread)
    c = _circadian(w, m, o)
    add("context", "Hora de dormir" if a.id == "dormir" and c > 0 else "O corpo pede outra hora", c)
    add("context", "Custa tomar a iniciativa", -a.start_cost)
    if a.rest:
        add("context", "Sem energia para muito mais", _rest(m, a))
    if a.id == "dormir" and m.needs[BLADDER] < 45:
        add("context", "Melhor passar no banheiro antes", -2.4 * (1 - m.needs[BLADDER] / 45))
    c = _company(m, a, parts[1] + parts[4] + parts[5])
    add("context", "Já teve bastante companhia hoje" if c < 0 else "Sente falta de companhia", c)
    for part, label, value in o.extra:
        add(part, label, value)
    walk = f", {o.travel} min a pé" if o.travel else ""
    add("time", f"{o.minutes} min{walk}", parts[12])
    extra_money = sum(x for part, _, x in o.extra if part == "money")
    add("money", f"Custa {o.cost / 100:.2f} coroas".replace(".", ","), parts[13] - extra_money)
    add("effort", "Cansaço", parts[14])
    add("repeat", "Fez isso há pouco", parts[15])
    add("overlap", "Atropela o próximo compromisso", parts[16])
    owed = parts[17] - given.get("commitment", 0.0)
    if abs(owed) > 1e-12:
        add("commitment", f"Acordo com {w.vits[relations.breaches(w, v, o.target)].name}", owed)
    rest = sum(parts) - sum(d["v"] for d in lines)
    add("context", "Detalhes pequenos somados", rest if abs(rest) >= 0.01 else 0.0)
    lines.sort(key=lambda d: -abs(d["v"]))
    return lines
