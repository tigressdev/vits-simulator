"""The climate of a couple: a state machine with memory, where every change has a cause.

A phase begins at one level of tension and ends at another (``climate_gap``), so a couple does
not flicker between names. The way out also depends on the way in: after a betrayal the
return passes through reconciliation and an uneasy balance, never straight back to the start,
even when every number is the same as before. Separating and reconciling are choices made by
people in moves.py; this module only recognises what the relation has become.
"""
from __future__ import annotations

from .. import vocab as V
from ..psychology import emotions
from ..simulation.clock import DAY
from ..society import relations
from . import bonds, echo, terms as T
from .state import climate, count, ensure, feel, log, shift, tie

WORN_AT, BAD_AT, FAR_AT = 0.37, 0.58, 0.48
HONEYMOON = 12          # days that a reconciliation shines
COOL = (2.0, 5.0)       # days a fight lasts by itself, before both get tired of it
ROUGH = {T.CONFLICT: 0.7, T.DISTANT: 0.55, T.THAWING: 0.6, T.RECONCILED: 0.35, T.SUSPICIOUS: 1.1}   # people who avoid each other also clash less
TOPICS = {"ambicao": "a ambição que ocupa a casa toda", "ausencia": "as noites em que um dos dois não está", "dinheiro": "quem decide o dinheiro", "reconhecimento": "o que ninguém agradece",
          "filhos": "o que cada um faria com os filhos", "passado": "um assunto antigo que ninguém nomeia", "futuro": "o que os dois são, afinal", "suspeita": "uma pergunta que não foi feita",
          "familia": "a família do outro", "liberdade": "quanto de si cada um quer entregar", "exclusividade": "a regra que só vale para um"}


def measure(w, t: dict) -> tuple[float, float]:
    """Warmth and tension of the couple. Tension leans towards whoever suffers most."""
    a, b = t["a"], t["b"]
    s, z = bonds.strain(w, a, b), bonds.strain(w, b, a)
    return 0.5 * (bonds.warmth(w, a, b) + bonds.warmth(w, b, a)), 0.6 * max(s, z) + 0.4 * min(s, z)


def suspicion(w, t: dict) -> tuple[float, str]:
    """Strongest doubt one of them has about the other, and who has it."""
    from .secrets import doubt
    return max((doubt(w, x, y), x) for x, y in ((t["a"], t["b"]), (t["b"], t["a"])))


def daily(w) -> None:
    """Unsolved subjects weigh a little more, then the phase of each couple is read again."""
    for key in sorted(w.story["tie"]):
        t = w.story["tie"][key]
        t["thaw"] *= 0.985
        if not T.bound(t) or t["climate"] == T.ENDED:
            continue
        near = bonds.together(w, t["a"], t["b"])
        for i in t["issues"]:
            other = t["b"] if i["who"] == t["a"] else t["a"]
            rough = 0.6 + 0.8 * w.rng.uniform("atrito", key)
            i["load"] = min(1.0, max(0.0, i["load"] + 0.006 * w.p.friction * rough * (1 - i["load"]) + 0.035 * (i.get("root", 0.0) - i["load"])))
            if near and i["load"] > 0.25:
                r = w.vits[i["who"]].bond(other)
                r[V.RESENTMENT] = min(1.0, r[V.RESENTMENT] + 0.011 * w.p.friction * (i["load"] - 0.25) * (1 - r[V.RESENTMENT]))
        if near and t["climate"] != T.APART:
            chafe(w, t)
        elif not near:
            silence(w, t)
        overdue(w, t)
        read(w, t)


def chafe(w, t: dict) -> None:
    """Daily life goes wrong in small ways, about subjects that already existed. Satisfied people let more of it pass."""
    for who, o in ((t["a"], t["b"]), (t["b"], t["a"])):
        v = w.vits[who]
        silent = (w.time - v.met[o][0]) / DAY if o in v.met else 0.0
        if silent > 1.1:  # under the same roof, and a whole day without a word
            add_issue(w, t, who, "ausencia", 0.05)
        pool = [i for i in t["issues"] if i["who"] == who and i["load"] > 0.12]
        if not pool:
            continue
        top = max(i["load"] for i in pool)
        tone = 1.25 - bonds.satisfaction(w, who, o)
        p = 0.30 * w.p.friction * t.get("rough", 1.0) * top * tone * ROUGH.get(t["climate"], 1.0) * (1.0 + 0.8 * max(0.0, emotions.at(v, w.time)[3] - v._cache.baseline[3]))
        if w.rng.uniform("dia_ruim", who) >= p:
            continue
        u, acc = w.rng.uniform("dia_ruim.assunto", who) * sum(i["load"] for i in pool), 0.0
        i = pool[-1]
        for j in pool:
            acc += j["load"]
            if u < acc:
                i = j
                break
        size = 0.5 * w.p.relation_step * t.get("rough", 1.0) * (0.5 + i["load"]) * tone
        relations.change(w, v, o, ((V.RESENTMENT, 1.0), (V.AFFECTION, -0.4), (V.TRUST, -0.15)), size)
        i["load"] = min(1.0, i["load"] + 0.07 * (1 - i["load"]))
        emotions.feel(w, v, {"frustration": 0.18, "satisfaction": -0.06})
        log(w, "atrito", [who, o], i.get("text", TOPICS.get(i["topic"], "")), topic=i["topic"], text=i.get("text", TOPICS.get(i["topic"], "")), load=round(i["load"], 3), place=v.home)
        count(w, "atritos")


def overdue(w, t: dict) -> None:
    """A promise about the two of them has a date, even when nobody said which."""
    p = t.get("promised")
    if not p or p["kept"] or p.get("broken"):
        return
    if t["public"] or relations.agreement(w, t["a"], t["b"]):
        p["kept"] = True
        return
    if w.time - p["t"] < w.p.promise_days * DAY:
        return
    p["broken"] = True
    who = t["b"] if t["a"] == p["by"] else t["a"]
    v = w.vits[who]
    old = echo.recall(w, v, "", "promessa").neg
    bonds.wound(w, who, p["by"], 0.10 * (1 + old))
    bonds.surprise(w, who, p["by"], 0.0)
    add_issue(w, t, who, "futuro", 0.25)
    relations.change(w, v, p["by"], ((V.TRUST, -1.0), (V.RESENTMENT, 0.9), (V.RESPECT, -0.5)), 0.12 * (1 + old))
    emotions.feel(w, v, {"rejection": 0.25, "frustration": 0.2, "hope": -0.2})
    e = log(w, "promessa", [p["by"], who], "o prazo passou sem que ninguém o dissesse em voz alta", days=round((w.time - p["t"]) / DAY), place=v.home, tie=t["kind"])
    lines = w.content.story.templates["memorias"]["promessa"]
    text = lines[int(w.rng.uniform("frase.historia", who) * len(lines))].format(alvo=w.vits[p["by"]].name)
    echo.keep(w, v, text, 0.0, 0.55, 0.62 + 0.2 * old, [p["by"]], ["promessa", "amor"], "promessa_quebrada", act="promessa", event=e["id"])
    count(w, "promessas_quebradas")


def silence(w, t: dict) -> None:
    """Two people who live apart, and a telephone that did not ring. Irregular attention keeps hope alive and expensive."""
    for who, o in ((t["a"], t["b"]), (t["b"], t["a"])):
        gap = bonds.gap_days(w, who, o)
        if gap < 2.5 or who in w.story["away"] or o in w.story["away"]:
            continue
        if w.rng.uniform("silencio", who) >= 0.30 * feel(w, who, o, T.ATTACHMENT) * (0.4 + feel(w, who, o, T.HOPE)):
            continue
        v = w.vits[who]
        bonds.surprise(w, who, o, 0.12)
        add_issue(w, t, who, "ausencia", 0.07)
        relations.change(w, v, o, ((V.RESENTMENT, 0.5), (V.TRUST, -0.3)), 0.35 * w.p.relation_step)
        emotions.feel(w, v, {"loneliness": 0.14, "rejection": 0.07, "hope": -0.05})
        log(w, "espera", [who, o], "nenhuma notícia", days=round(gap, 1), place=v.home, tie=t["kind"], rung=t["rung"])
        count(w, "esperas")


def read(w, t: dict, cause: str = "") -> None:
    """Adopt the phase the numbers now describe. ``cause`` names the event, when there was one."""
    if not T.bound(t) or t["climate"] == T.ENDED:
        return
    t["warmth"], t["tension"] = (round(x, 4) for x in measure(w, t))
    now, S, half = t["climate"], t["tension"], 0.5 * w.p.climate_gap
    days = (w.time - t["entered"]) / DAY
    doubt, who = suspicion(w, t)
    name = w.vits[who].name
    scar = max(feel(w, t["a"], t["b"], T.SCAR), feel(w, t["b"], t["a"], T.SCAR))

    def go(new, why):
        climate(w, t, new, cause or why)

    if now == T.APART:
        return  # only a decision ends a separation
    if now == T.CONFLICT:
        if days >= COOL[0] + (COOL[1] - COOL[0]) * w.rng.fixed("briga", t["a"], t["b"], t["entered"]):
            vent(w, t)
            t["warmth"], t["tension"] = (round(x, 4) for x in measure(w, t))
            go(T.DISTANT if t["tension"] > WORN_AT + half or t["warmth"] < 0.45 else T.UNEASY if scar > 0.22 else T.WORN, "a briga cansou antes dos dois")
        return
    if now == T.RECONCILED:
        if S > WORN_AT + half + 0.06:
            go(T.WORN, "o assunto antigo voltou")
        elif days >= HONEYMOON:
            go(T.UNEASY if scar > 0.22 else T.STABLE, "a reconciliação virou rotina")
        return
    if S > BAD_AT + half + (0.10 if now in (T.DISTANT, T.THAWING) else 0.0):
        go(T.CONFLICT, f"{name} não aguentou mais calar" if doubt > 0.45 else "tensão acumulada")
        return
    if now == T.SUSPICIOUS:
        if doubt < 0.22:
            go(T.UNEASY if scar > 0.22 else T.WORN, "a dúvida perdeu força")
        return
    if doubt > 0.34:
        go(T.SUSPICIOUS, f"{name} começou a desconfiar")
        return
    if now == T.STABLE:
        if S > WORN_AT + half:
            go(T.WORN, "coisas pequenas demais para uma briga")
    elif now == T.WORN:
        if S < WORN_AT - half:
            go(T.UNEASY if scar > 0.3 else T.STABLE, "os dias melhoraram")
        elif S > FAR_AT + half and t["warmth"] < 0.52:
            go(T.DISTANT, "cada um foi para um canto da casa")
    elif now == T.DISTANT:
        if S < FAR_AT - half - 0.04 and days >= 3:
            go(T.THAWING, "o silêncio ficou mais incômodo do que o assunto")
    elif now == T.THAWING:
        if S < WORN_AT:
            go(T.UNEASY if scar > 0.22 else T.STABLE, "a distância passou")
        elif S > FAR_AT + half:
            go(T.DISTANT, "a tentativa cansou")
    elif now == T.UNEASY:
        if S > WORN_AT + half + 0.03:
            go(T.WORN, "o cuidado extra acabou")
        elif scar < 0.2 and S < WORN_AT - half and days > 20:
            go(T.STABLE, "deixaram de contar os dias")


def vent(w, t: dict) -> None:
    """What was said in a fight no longer has to be kept. It also leaves a mark."""
    for x, y in ((t["a"], t["b"]), (t["b"], t["a"])):
        r = w.vits[x].bond(y)
        r[V.RESENTMENT] *= 0.80
        b = ensure(w, x, y)
        b[T.SCAR] = min(1.0, b[T.SCAR] + 0.02 * (1 - b[T.SCAR]))
        b[8] = max(b[8], b[T.SCAR])
    for i in t["issues"]:
        i["load"] *= 0.85


def after_contact(w, a: str, b: str, act: str, q: float, event: int) -> None:
    """A conversation, a fight or an act of care between two people who are a couple."""
    t = tie(w, a, b)
    if t is None or not T.bound(t) or t["climate"] == T.ENDED:
        return
    if act in ("discutir", "confrontar", "interrogar") and q < -0.12:
        add_issue(w, t, a, "suspeita" if act == "interrogar" else "", 0.08)
        if t["climate"] not in (T.CONFLICT, T.APART) and (q < -0.3 or t["tension"] > WORN_AT):
            climate(w, t, T.CONFLICT, f"uma discussão que {w.vits[a].name} começou")
            return
    elif q > 0.15:
        for i in t["issues"]:
            i["load"] *= 1 - 0.012 * q
        if q > 0.35 and t["climate"] == T.DISTANT and (w.time - t["entered"]) / DAY >= 2 and w.rng.uniform("gesto", T.pair(a, b)) < 0.30:
            climate(w, t, T.THAWING, "uma conversa que não terminou mal")
            return
    read(w, t, "")


def add_issue(w, t: dict, who: str, topic: str, load: float) -> None:
    """A subject between two people gets heavier, or appears."""
    pool = [i for i in t["issues"] if i["who"] == who and (not topic or i["topic"] == topic)]
    if pool:
        i = max(pool, key=lambda i: (i["load"], i["topic"]))
        i["load"] = min(1.0, i["load"] + load * (1 - i["load"]))
    elif topic:
        t["issues"].append({"topic": topic, "who": who, "load": round(load, 3), "text": TOPICS[topic]})


def separate(w, t: dict, who: str, cause: str) -> None:
    """One of them asks for time apart. Living under the same roof does not prevent it."""
    climate(w, t, T.APART, cause)
    o = t["b"] if t["a"] == who else t["a"]
    bonds.wound(w, o, who, 0.10)
    bonds.surprise(w, o, who, 0.05)
    bonds.surprise(w, who, o, 0.25)


def reconcile(w, t: dict, cause: str) -> None:
    """Both said yes. Old scars stay under the new days."""
    if not climate(w, t, T.RECONCILED, cause):
        return
    t["repairs"] += 1
    for a, b in ((t["a"], t["b"]), (t["b"], t["a"])):
        bonds.mend(w, a, b, 0.25)
        x = ensure(w, a, b)
        x[T.NOVELTY] = min(1.0, x[T.NOVELTY] + 0.18)
        x[T.DESIRE] = min(1.0, x[T.DESIRE] + 0.15)
        bonds.surprise(w, a, b, 0.9)
        shift(w, a, b, {"attachment": 0.06, "commitment": 0.10})
        r = w.vits[a].bond(b)
        r[V.RESENTMENT] *= 0.72
        r[V.AFFECTION] = min(1.0, r[V.AFFECTION] + 0.06 * (1 - r[V.AFFECTION]))
    for i in t["issues"]:
        i["load"] *= 0.6


def end(w, t: dict, who: str, cause: str) -> bool:
    """The relation is over. Impossible while the author preserves the couple, and said so in the log."""
    from ..society import relations
    if t["preserved"] and w.p.author_preserves >= 0.5:
        log(w, "preservado", [t["a"], t["b"]], "decisão autoral: este casal não encerra a união", by=who)
        return False
    if t["climate"] == T.ENDED:
        return False
    climate(w, t, T.ENDED, cause)
    g = relations.agreement(w, t["a"], t["b"])
    if g:
        w.agreements.remove(g)
        if t["public"]:
            w.tell("rompimento", w.content.templates["news"]["rompimento"].format(nome=w.vits[who].name, alvo=w.vits[t["b"] if t["a"] == who else t["a"]].name), [t["a"], t["b"]], weight=0.85, tags=["amor"])
    o = t["b"] if t["a"] == who else t["a"]
    bonds.wound(w, o, who, 0.16)
    for a, b in ((o, who), (who, o)):
        bonds.surprise(w, a, b, 0.0)
    return True
