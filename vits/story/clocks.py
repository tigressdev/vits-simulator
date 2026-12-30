"""When does somebody look for another person, go back, check a doubt, confess or settle things?

Six mechanisms, six clocks, no single law for all of them. Each is a Weibull proportional
hazard, h(t|x) = (k/L)(t/L)^(k-1) exp(b'x), whose covariates come from the person's own mind and
are refreshed every six hours without ever being applied to the past:

    corte     k = court_shape (1.7)    rises the longer the time without novelty
    vinculo   k = 1.2                  almost constant care for whoever is already there
    saudade   k = relapse_shape (0.7)  strongest right after a break, then rarer
    ciume     k = 1.0                  constant while a doubt lasts
    segredo   k = 0.8                  a secret presses more at first
    decisao   k = 2.2                  ambiguity becomes unbearable with time

When a clock rings there is an urge with a target, chosen among the possible people with
competing-risk weights. The urge is not an action: opportunity, initiative, answer, agreement,
discovery and consequence are separate steps, taken in moves.py, dates.py and secrets.py.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..psychology import emotions
from ..psychology.impulses import REFRESH
from ..psychology.traits import facets
from ..simulation.clock import DAY
from ..simulation.hazard import HazardClock
from ..simulation.scheduler import P_IMPULSE
from ..society import relations
from . import bonds, echo, phases, pursuit, secrets, terms as T
from .state import count, feel, log, mate, other, tie, ties_of

SHAPE = {T.CARE: 1.2, T.CHECK: 1.0, T.CONFESS: 0.8, T.DECIDE: 2.2}
SCALE_H = {T.COURT: 150.0, T.CARE: 58.0, T.LONGING: 190.0, T.CHECK: 60.0, T.CONFESS: 620.0, T.DECIDE: 330.0}
LASTS = 30 * 60          # minutes until an ignored urge fades


def shape(w, k: str) -> float:
    return w.p.court_shape if k == T.COURT else w.p.relapse_shape if k == T.LONGING else SHAPE[k]


def scale(w, k: str) -> float:
    return SCALE_H[k] * (w.p.court_scale if k == T.COURT else 1.0)


def _threshold(w, vid: str, k: str) -> float:
    return w.content.registry.draw("social.limiar", w.rng, f"{vid}/historia.{k}")


# -- whom ----------------------------------------------------------------------------------------------------
def possible(w, v, x) -> bool:
    """Adults, unrelated by blood (known or not), inside the city and not under a boundary."""
    return v.id not in w.story["away"] and x.id not in w.story["away"] and w.story["wait"].get(f"{v.id}>{x.id}", 0) <= w.time and may(w, v, x)


def may(w, v, x) -> bool:
    """Eligible for romance, seen from v: rules of the author plus v's own orientation."""
    from .hooks import drawn
    return relations.can_romance(w, v, x) and drawn(w, v, x)


def prospects(w, v) -> list[str]:
    """People who attract v, other than the one v already has."""
    if not v.adult:
        return []
    m = mate(w, v.id)
    out = []
    for o in sorted(v.rel):
        t = tie(w, v.id, o)
        close = t is not None and t["kind"] in (T.AFFAIR, T.COURTSHIP, T.DATING) and t["climate"] != T.ENDED
        if o != m and (v.rel[o][V.ATTRACTION] >= 0.30 or close) and possible(w, v, w.vits[o]):
            if (t is None or t["climate"] != T.ENDED) and not pursuit.resting(w, v.id, o):
                out.append(o)
    return out


def lost(w, v) -> list[str]:
    """People v had and does not have now."""
    out = []
    for t in ties_of(w, v.id):
        o = other(t, v.id)
        if t["kind"] == T.PAST or t["climate"] in (T.ENDED, T.APART):
            if feel(w, v.id, o, T.ATTACHMENT) >= 0.25 and o in w.vits and possible(w, v, w.vits[o]):
                out.append(o)
    return out


def burdens(w, v) -> list[tuple[str, str]]:
    """(fact, person) pairs that v hides from somebody it would hurt, and who still does not know it from v."""
    out = []
    for fid, k in sorted(w.story["know"][v.id].items()):
        if k["p"] < 0.85:
            continue
        f = secrets.fact(w, fid)
        if v.id not in f.get("involved_characters", ()) and v.id not in f.get("pair", ()):
            continue
        for who in sorted(f.get("hurts", ())):
            if who != v.id and who in w.vits and who not in k["told"] and w.vits[who].age >= secrets.INNOCENT and who not in w.story["away"] and not f.get("silent"):
                out.append((fid, who))
    return out


def ambiguous(w, v) -> list[str]:
    """Ties that ask for a name: something without one, or a union that hurts."""
    out = []
    for t in ties_of(w, v.id):
        o = other(t, v.id)
        if o in w.story["away"] or t["climate"] == T.ENDED:
            continue
        if t["kind"] in (T.COURTSHIP, T.AFFAIR) and t["rung"] >= T.DATE or t["kind"] in (T.MARRIAGE, T.DATING) and t["climate"] in (T.CONFLICT, T.DISTANT, T.APART, T.WORN) and t["tension"] > 0.42:
            out.append(o)
    return out


# -- what speeds each clock up or down -------------------------------------------------------------------------
def covariates(w, v) -> dict[str, dict[str, float]]:
    """Named terms of every log-multiplier. A mechanism that does not apply now is left out."""
    e, base = emotions.at(v, w.time), v._cache.baseline
    tr, dr = phases.mind(w, v)
    me = facets(tr)
    m = mate(w, v.id)
    out: dict[str, dict[str, float]] = {}
    pool = prospects(w, v)
    if pool:
        pull = max(v.rel[o][V.ATTRACTION] * (0.5 + 0.5 * feel(w, v.id, o, T.NOVELTY)) for o in pool)
        out[T.COURT] = {
            "busca de novidade": 1.9 * (me["novelty_seeking"] - 0.5), "vontade de ser admirado": 1.0 * (dr[2] - 0.45) + 0.8 * (dr[7] - 0.4), "tédio": 1.5 * (e[7] - base[7]),
            "atração disponível": 2.2 * (pull - 0.35), "recusa recente": -1.9 * max(0.0, e[8] - base[8]), "orgulho ferido": 1.3 * max(0.0, base[4] - e[4]),
            "autocontrole": -1.2 * ((v._cache.control if tr is v.traits else me["self_control"]) - 0.5), "medo do que vão dizer": -0.6 * (secrets.voice(w, v.id)["fear"] - 0.35), "consequências que já sofreu": -0.8 * echo.recall(w, v, "", "segredo").neg,
            "sossego": -1.6 * quiet(w, v.id)}
        if m:
            out[T.COURT] |= {"compromisso": -1.1 * feel(w, v.id, m, T.COMMITMENT), "apego a quem já está": -0.4 * feel(w, v.id, m, T.ATTACHMENT), "insatisfação em casa": 1.7 * (0.5 - bonds.satisfaction(w, v.id, m)),
                             "admiração por quem já está": -0.3 * v.rel_to(m)[V.ADMIRATION], "vontade de revide": 1.5 * retaliation(w, v, m)}
    if m and m not in w.story["away"]:
        t = tie(w, v.id, m)
        out[T.CARE] = {"satisfação": 1.0 * (bonds.satisfaction(w, v.id, m) - 0.5), "culpa": 1.4 * guilt(w, v, m), "amabilidade": 0.9 * (tr[3] - 0.5), "ressentimento": -1.1 * v.rel_to(m)[V.RESENTMENT],
                       "clima": {T.CONFLICT: -0.9, T.APART: -1.6, T.DISTANT: -0.5, T.RECONCILED: 0.7}.get(t["climate"], 0.0), "saudade de perto": 0.8 * max(0.0, 0.5 - v._cache.baseline[0])}
    gone = lost(w, v)
    if gone:
        o = max(gone, key=lambda z: (bonds.wish_to_reconcile(w, v.id, z), z))
        out[T.LONGING] = {"apego": 2.2 * (feel(w, v.id, o, T.ATTACHMENT) - 0.5), "solidão": 1.3 * (e[2] - base[2]), "lembranças boas": 1.0 * echo.recall(w, v, o).pos, "ressentimento": -1.4 * v.rel_to(o)[V.RESENTMENT],
                          "cicatriz": -0.9 * feel(w, v.id, o, T.SCAR), "compromisso atual": -0.8 * (feel(w, v.id, m, T.COMMITMENT) if m and m != o else 0.0)}
    suspect = doubted(w, v)
    if suspect:
        out[T.CHECK] = {"dúvida": 2.4 * (secrets.doubt(w, v.id, suspect) - 0.35), "ciúme": 1.4 * feel(w, v.id, suspect, T.JEALOUSY), "sensibilidade": 0.8 * (tr[4] - 0.5), "assertividade": 0.6 * (tr[8] - 0.5),
                        "medo de saber": -0.7 * bonds.fear_of_loss(w, v.id, suspect)}
    if burdens(w, v):
        fid, who = max(burdens(w, v), key=lambda z: (v.rel_to(z[1])[V.AFFECTION], z))
        out[T.CONFESS] = {"honestidade": 2.0 * (tr[5] - 0.55), "culpa": 1.4 * echo.recall(w, v, who, "segredo").neg, "estresse": 1.0 * (e[3] - base[3]), "medo de perder": -1.3 * bonds.fear_of_loss(w, v.id, who),
                          "discrição": -0.9 * (secrets.voice(w, v.id)["discretion"] - 0.5)}
    if ambiguous(w, v):
        o = max(ambiguous(w, v), key=lambda z: (bonds.strain(w, v.id, z), z))
        out[T.DECIDE] = {"assertividade": 1.2 * (tr[8] - 0.5), "autonomia": 0.6 * (dr[4] - 0.4), "tensão": 1.8 * (bonds.strain(w, v.id, o) - 0.3), "medo de perder": -0.8 * bonds.fear_of_loss(w, v.id, o),
                         "esperança frustrada": 1.0 * max(0.0, 0.45 - feel(w, v.id, o, T.HOPE))}
    return out


def quiet(w, vid: str) -> float:
    """Refractory period after a memorable encounter, 1 right after and fading."""
    last = w.story["count"].get(f"sossego:{vid}")
    return math.exp(-(w.time - last) / DAY / w.p.satisfied_days) if last is not None else 0.0


def soothe(w, vid: str) -> None:
    w.story["count"][f"sossego:{vid}"] = w.time


def guilt(w, v, about: str) -> float:
    """What v knows to be hiding from ``about``, felt more by honest people."""
    n = sum(1 for _, who in burdens(w, v) if who == about)
    return min(1.0, 0.5 * n) * (0.3 + 0.9 * v.traits[5])


def retaliation(w, v, about: str) -> float:
    """Wish to pay back a betrayal v believes in. Nobody retaliates for what they do not know."""
    best = 0.0
    for fid, k in w.story["know"][v.id].items():
        f = secrets.fact(w, fid)
        if secrets.kind(f) == "caso" and about in f["pair"] and v.id not in f["pair"]:
            best = max(best, k["p"])
    return best * (1.15 - v.traits[3]) * (0.4 + 0.6 * v.rel_to(about)[V.RESENTMENT])


def doubted(w, v) -> str:
    """The person close to v whom v doubts most, if any."""
    best, top = "", 0.15
    for t in ties_of(w, v.id):
        o = other(t, v.id)
        if t["climate"] != T.ENDED and t["kind"] != T.PAST:
            d = secrets.doubt(w, v.id, o)
            if d > top:
                best, top = o, d
    return best


# -- running -----------------------------------------------------------------------------------------------------
def start(w) -> None:
    for vid in sorted(w.vits):
        if w.vits[vid].adult:
            for k in T.CLOCKS:
                age = int(w.rng.fixed("historia", vid, k) * scale(w, k) * 60 * 0.7)
                c = HazardClock(shape(w, k), scale(w, k), w.time - age, _threshold(w, vid, k))
                c.updated, c.paused_at = w.time, w.time
                w.story["clock"][f"{vid}|{k}"] = c.to_list()


def refresh(w) -> None:
    """Adopt the present state of mind of every adult and schedule what will ring before the next look."""
    S = w.story
    phases.step(w)
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if not v.adult or vid in S["away"]:
            continue
        terms = covariates(w, v)
        for k in T.CLOCKS:
            key = f"{vid}|{k}"
            if key not in S["clock"]:
                continue
            c = HazardClock.from_list(S["clock"][key])
            if k not in terms:
                c.pause(w.time)
            else:
                c.resume(w.time)
                c.set_context(w.time, max(-3.5, min(2.6, sum(terms[k].values()))))
                due = c.fires_at()
                if due < w.time + REFRESH:
                    w.agenda.at(max(due, w.time), "story_urge", {"v": vid, "k": k}, P_IMPULSE, w.rng.tiebreak(due, vid))
            S["clock"][key] = c.to_list()


def ring(w, data: dict) -> None:
    """The urge appears, with a person in it."""
    S, vid, k = w.story, data["v"], data["k"]
    key = f"{vid}|{k}"
    if vid in S["away"] or key not in S["clock"]:
        return
    c = HazardClock.from_list(S["clock"][key])
    if c.paused_at is not None or not c.ready(w.time):
        return
    v = w.vits[vid]
    c.renew(w.time, _threshold(w, vid, k))
    S["clock"][key] = c.to_list()
    who = target(w, v, k)
    if not who:
        return
    S["urge"][key] = [w.time, who]
    count(w, f"impulso_{k}")
    if k == T.COURT:
        pursuit.wanted(w, vid, who)
    log(w, "impulso", [vid, who], T.CLOCK_PT[k], clock=k)


def target(w, v, k: str) -> str:
    """Competing risks: each possible person has a cause-specific intensity; one of them is drawn."""
    if k == T.COURT:
        pool = [(o, 1.9 * v.rel_to(o)[V.ATTRACTION] + 1.0 * feel(w, v.id, o, T.NOVELTY) + 1.4 * feel(w, v.id, o, T.DESIRE) + 0.9 * feel(w, v.id, o, T.HOPE) + 0.5 * v.rel_to(o)[V.ADMIRATION]
                 - 1.6 * v.rel_to(o)[V.RESENTMENT] - 1.4 * pursuit.tired(w, v.id, o)) for o in prospects(w, v)]
    elif k == T.CARE:
        m = mate(w, v.id)
        return m if m and m not in w.story["away"] else ""
    elif k == T.LONGING:
        pool = [(o, 3.0 * bonds.wish_to_reconcile(w, v.id, o)) for o in lost(w, v)]
    elif k == T.CHECK:
        return doubted(w, v)
    elif k == T.CONFESS:
        pool = [(who, 2.0 * v.rel_to(who)[V.AFFECTION] + 1.0 * v.rel_to(who)[V.TRUST]) for _, who in burdens(w, v)]
    else:
        pool = [(o, 2.5 * bonds.strain(w, v.id, o) + feel(w, v.id, o, T.ATTACHMENT)) for o in ambiguous(w, v)]
    if not pool:
        return ""
    top = max(z for _, z in pool)
    raw = [math.exp(1.6 * (z - top)) for _, z in pool]
    u, acc = w.rng.uniform("alvo", v.id) * sum(raw), 0.0
    for (o, _), q in zip(pool, raw):
        acc += q
        if u < acc:
            return o
    return pool[-1][0]


def strength(w, vid: str, k: str, who: str = "") -> float:
    """What is left of an urge towards somebody."""
    x = w.story["urge"].get(f"{vid}|{k}")
    if x is None or who and x[1] != who:
        return 0.0
    left = 1.0 - (w.time - x[0]) / LASTS
    return left if left > 0 else 0.0


def urged(w, vid: str) -> dict[str, str]:
    """Living urges of somebody: mechanism -> person."""
    return {k: x[1] for k in T.CLOCKS if (x := w.story["urge"].get(f"{vid}|{k}")) is not None and w.time - x[0] < LASTS}


def spend(w, vid: str, k: str) -> None:
    w.story["urge"].pop(f"{vid}|{k}", None)


def pause_all(w) -> None:
    for key, c in w.story["clock"].items():
        h = HazardClock.from_list(c)
        h.pause(w.time)
        w.story["clock"][key] = h.to_list()
