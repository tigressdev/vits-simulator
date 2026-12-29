"""The climate of a couple: a state machine with memory, where every change has a cause.

A phase begins at one level of tension and ends at another (``climate_gap``), so a couple does
not flicker between names. The way out also depends on the way in: after a betrayal the
return passes through reconciliation and an uneasy balance, never straight back to the start,
even when every number is the same as before. Separating and reconciling are choices made by
people in moves.py; this module only recognises what the relation has become.
"""
from __future__ import annotations

from .. import vocab as V
from ..simulation.clock import DAY
from . import bonds, terms as T
from .state import climate, ensure, feel, log, shift, tie

WORN_AT, BAD_AT, FAR_AT = 0.37, 0.58, 0.48
HONEYMOON = 12          # days that a reconciliation shines
COOL = 2                # days a fight lasts by itself
TOPICS = {"ambicao": "a ambição que ocupa a casa toda", "ausencia": "as noites em que um dos dois não está", "dinheiro": "quem decide o dinheiro", "reconhecimento": "o que ninguém agradece",
          "filhos": "o que cada um faria com os filhos", "passado": "um assunto antigo que ninguém nomeia", "futuro": "o que os dois são, afinal", "suspeita": "uma pergunta que não foi feita",
          "familia": "a família do outro", "exclusividade": "a regra que só vale para um"}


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
        if t["kind"] not in T.COUPLE or t["climate"] == T.ENDED:
            continue
        near = bonds.together(w, t["a"], t["b"])
        for i in t["issues"]:
            other = t["b"] if i["who"] == t["a"] else t["a"]
            rough = 0.6 + 0.8 * w.rng.uniform("atrito", key)
            i["load"] = min(1.0, i["load"] + 0.012 * w.p.friction * rough * (1 - i["load"]) - 0.006 * i["load"])
            if near and i["load"] > 0.25:
                r = w.vits[i["who"]].bond(other)
                r[V.RESENTMENT] = min(1.0, r[V.RESENTMENT] + 0.011 * w.p.friction * (i["load"] - 0.25) * (1 - r[V.RESENTMENT]))
        read(w, t)


def read(w, t: dict, cause: str = "") -> None:
    """Adopt the phase the numbers now describe. ``cause`` names the event, when there was one."""
    if t["kind"] not in T.COUPLE or t["climate"] == T.ENDED:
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
        if days >= COOL and S < BAD_AT - half:
            go(T.DISTANT if t["warmth"] < 0.5 else T.UNEASY if scar > 0.3 else T.WORN, "a briga acabou sem conversa")
        return
    if now == T.RECONCILED:
        if S > WORN_AT + half + 0.06:
            go(T.WORN, "o assunto antigo voltou")
        elif days >= HONEYMOON:
            go(T.UNEASY if scar > 0.22 else T.STABLE, "a reconciliação virou rotina")
        return
    if S > BAD_AT + half:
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
        if S < FAR_AT - half - 0.04:
            go(T.THAWING, "um gesto pequeno que o outro aceitou")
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


def after_contact(w, a: str, b: str, act: str, q: float, event: int) -> None:
    """A conversation, a fight or an act of care between two people who are a couple."""
    t = tie(w, a, b)
    if t is None or t["kind"] not in T.COUPLE or t["climate"] == T.ENDED:
        return
    if act in ("discutir", "confrontar", "interrogar") and q < -0.12:
        add_issue(w, t, a, "suspeita" if act == "interrogar" else "", 0.08)
        if t["climate"] not in (T.CONFLICT, T.APART) and (q < -0.3 or t["tension"] > WORN_AT):
            climate(w, t, T.CONFLICT, f"uma discussão que {w.vits[a].name} começou")
            return
    elif q > 0.15:
        for i in t["issues"]:
            i["load"] *= 1 - 0.05 * q
        if q > 0.35 and t["climate"] == T.DISTANT:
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
