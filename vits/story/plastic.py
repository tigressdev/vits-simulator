"""Attraction that can be learned, and unlearned (V0.3.1, experimental, off by default).

With ``plastic_attraction = 0`` nothing here runs and attraction keeps the rule of V0.3: a usual
level that hardly moves pulls every change back in about two weeks.

With ``plastic_attraction = 1`` attraction has three layers, each with its own clock:

    predisposition   a fixed draw per direction (``relations.chemistry``) and what the author wrote.
                     It says how far a good experience may take somebody, not where it ends.
    habitual (h)     what a has learned to feel about b. Moves only by evidence, in steps.
    passing          r[ATTRACTION] - h: this evening, this dress, this compliment. Fades in days.

Every contact is appraised by the one who lived it. The appraisal is a weighted mean of what a can
perceive (how the hour went, admiration, respect, trust, confidences, attention, novelty, values,
resentment), and the weights come from a's own drives and traits: the same evening teaches
different things to different people. It is compared with what a already expected of b, so an old
resentment is not a new disappointment every day. Evidence accumulates and leaks. It moves the habitual level
only after a threshold, which is higher when it contradicts the last change (hysteresis). A break
of confidence acts at once. Nothing here chooses a partner, and nobody ineligible gets a record.

    w.story["pull"]["a>b"] = {h, h0, x, e, dir, n, why, told, best, t}
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..simulation.clock import DAY
from ..society import relations
from . import terms as T
from .state import feel, log

ATT = V.ATTRACTION
WHY_PT = {"convivio": "a convivência", "admiracao": "admiração", "respeito": "respeito", "confianca": "confiança", "intimidade": "confidências trocadas", "atencao": "atenção recebida",
          "novidade": "novidade", "valores": "valores em comum ou em choque", "magoa": "mágoa", "prestigio": "prestígio", "abalo": "uma quebra de confiança", "recusa": "recusas", "distancia": "distância"}


#: A thing of value changed hands. Accepting it teaches nothing about wanting the giver; feeling bought still can put somebody off.
MATERIAL = frozenset(("dar_dinheiro", "pedir_emprestimo", "oferecer_presente"))
#: With ``cause_ledger`` the company of an hour is told by what filled it, never by a word that fits everything.
HOUR = {"conversar": "uma conversa que fluiu ou não", "puxar_assunto": "o assunto que um puxou", "desabafar": "um desabafo", "confidenciar": "um segredo dividido", "ajudar": "ajuda no dia a dia", "ensinar": "o que um ensinou ao outro",
        "debater": "um debate", "fofocar": "rir dos outros juntos", "telefonar": "ligações", "mensagem": "mensagens", "relembrar": "lembranças em comum", "elogiar": "elogios", "flertar": "um flerte", "sair_juntos": "um passeio a dois",
        "encontro": "uma saída combinada", "convivio": "uma noite entre muita gente", "beijar": "um beijo", "noite_juntos": "a noite que passaram", "cuidar_do_outro": "cuidado recebido", "conversa_franca": "uma conversa franca",
        "perguntar_passado": "perguntas sobre a vida do outro", "convidar_cafe": "um convite para café", "convidar_jantar": "um convite para jantar", "discutir": "uma discussão", "confrontar": "um confronto", "cobrar": "uma cobrança",
        "pedir_desculpas": "um pedido de desculpas", "presentear": "um presente", "oferecer_presente": "um presente", "dar_dinheiro": "dinheiro dado", "pedir_emprestimo": "um empréstimo", "declarar_se": "uma declaração",
        "falar_do_que_somos": "a pergunta sobre o que eram", "tentar_reconciliacao": "uma tentativa de reatar", "perdoar": "um perdão", "contar_a_verdade": "uma verdade contada", "assumir_em_publico": "ser apresentado diante de todos"}
GIFTS = MATERIAL | {"presentear"}


def why_pt(k: str) -> str:
    if k in WHY_PT:
        return WHY_PT[k]
    group, _, x = k.partition(":")
    if group == "quimica":
        from .chemistry import PT
        return PT[x]
    return HOUR.get(x, x.replace("_", " "))


def on(w) -> bool:
    return w.story is not None and w.p.plastic_attraction >= 0.5


def of(w, a: str, b: str) -> dict | None:
    return w.story.get("pull", {}).get(f"{a}>{b}") if w.story is not None else None


def ensure(w, v, x) -> dict | None:
    """The record of v about x, or None when v could never be drawn to x: age, blood, orientation, authored limits."""
    book = w.story.setdefault("pull", {})
    k = f"{v.id}>{x.id}"
    s = book.get(k)
    if s is None:
        from .clocks import may
        if not may(w, v, x):
            return None
        h = v.rel_to(x.id)[ATT]
        s = book[k] = {"h": h, "h0": h, "e": 0.0, "dir": 0, "n": 0, "why": {}, "told": h, "best": h, "t": w.time,
                       "x": appraise(w, v, x, 0.2, 0.0)[0]}      # what v already knew, and felt drawn in spite of
    return s


def taste(w, a: str, b: str) -> float:
    """Percentile of the fixed chemistry of a for b, 0..1."""
    u = w.rng.fixed("quimica", a, b)
    from . import chemistry
    return 0.45 * u + 0.55 * chemistry.click(w, a, b) if chemistry.on(w) else u


def reach(w, a: str, b: str, s: dict, good: float) -> float:
    """How far this can go: predisposition opens the way, and exceptional experience widens it."""
    return min(0.95, max(0.30 + 0.55 * taste(w, a, b), s["h0"] + 0.10) + 0.50 * max(0.0, good - 0.5))


def appraise(w, me, o, q: float, attention: float) -> tuple[float, dict[str, float]]:
    """What this hour says about o to somebody like me: (-1..1, signed share of each aspect)."""
    r, d, t = me.rel_to(o.id), me.drives, me.traits
    ix = V.DRIVE_IX
    part = {
        "convivio": (0.30 + 0.35 * d[ix["affection"]], q),
        "admiracao": (0.10 + 0.20 * d[ix["knowledge"]] + 0.20 * d[ix["competence"]], (r[V.ADMIRATION] - 0.25) / 0.75),
        "respeito": (0.10 + 0.20 * d[ix["autonomy"]], (r[V.RESPECT] - 0.25) / 0.75),
        "confianca": (0.12 + 0.20 * d[ix["security"]], r[V.TRUST]),
        "intimidade": (0.10 + 0.25 * t[4], 2.0 * feel(w, me.id, o.id, T.DISCLOSURE) - 0.2),
        "novidade": (0.10 * d[ix["adventure"]] + 0.10 * t[0], feel(w, me.id, o.id, T.NOVELTY)),
        "magoa": (0.45 if r[V.RESENTMENT] > 0.08 else 0.0, -r[V.RESENTMENT] - 0.5 * feel(w, me.id, o.id, T.SCAR)),
    }
    if attention:
        part["atencao"] = (0.12 + 0.30 * d[ix["recognition"]], attention)
    if me.politics and o.politics:
        far = sum(abs(me.politics[k] - o.politics[k]) for k in ("property", "distribution", "regime", "culture")) / 8
        part["valores"] = (0.30 * me.politics["engagement"] * (1.0 - me.politics["openness"]), 0.6 - 2.4 * far)
    if w.p.status_layer >= 0.5:
        from . import standing
        part["prestigio"] = (0.45 * standing.glamour(w, me), 2.0 * standing.prestige(w, o.id) - 0.7)
    from . import chemistry
    spark = chemistry.part(w, me, o) if chemistry.on(w) else None
    if spark:
        part[spark[0]] = spark[1:]
    total = sum(k for k, _ in part.values())
    share = {n: k * max(-1.0, min(1.0, z)) / total for n, (k, z) in part.items() if k > 0}
    return sum(share.values()), share


def lived(w, me, o, q: float, done: float, romantic: float, attention: float = 0.0, act: str = "") -> None:
    """One contact, seen from me. ``romantic`` 0..1 is how private it was; ``attention`` is what o showed."""
    if not on(w) or done < 0.4:
        return
    s = ensure(w, me, o)
    if s is None:
        return
    p, r = w.p, me.bond(o.id)
    from .hooks import fresh
    good, share = appraise(w, me, o, q, attention)
    weight = done * (0.30 + 0.70 * romantic) * (fresh(w, me.id, o.id) if good > 0 else 1.0)
    s["n"] += 1
    line = min(p.pull_line, s["x"] - 0.08)        # an old flaw is not news: only worse than expected disappoints
    if act and w.p.cause_ledger >= 0.5:
        share[f"hora:{act}"] = share.pop("convivio")
    if act in (GIFTS if w.p.cause_ledger >= 0.5 else MATERIAL) and good >= line:
        return
    s["x"] += 0.03 * weight * (good - s["x"])
    if good >= line:                              # worth something: can only bring closer to what it is worth
        # good company is not courtship: without romance in the hour, what it teaches depends on chemistry
        warm = romantic + (1.0 - romantic) * (0.30 + 0.70 * taste(w, me.id, o.id) ** 2)
        goal = reach(w, me.id, o.id, s, good) * min(1.0, max(0.0, good) / 0.75) * warm
        gap = max(0.0, goal - s["h"])
        if gap and q > 0:                         # a quality discovered now also shows now, and fades unless it repeats
            r[ATT] = min(1.0, r[ATT] + p.spark_step * weight * q * max(0.0, goal - r[ATT]))
    else:                                         # image against reality: the higher it stood, the more there is to lose
        gap = -(line - good) * (0.35 + s["h"]) * w.p.negativity
    if gap > 0:                                   # evidence never says more than what is left to learn: many good talks do not add up to a passion
        s["e"] = max(s["e"], min(s["e"] + p.pull_gain * weight * gap, gap))
    elif gap < 0:                                 # and a loss cannot be larger than what there was
        s["e"] = min(s["e"], max(s["e"] + weight * gap, -s["h"]))
    if gap:
        side = 1.0 if gap > 0 else -1.0
        for n, z in share.items():
            if z * side > 0:
                s["why"][n] = s["why"].get(n, 0.0) + side * weight * abs(gap) * abs(z)


def shock(w, a: str, b: str, depth: float) -> None:
    """A break of confidence. Attraction is hurt less than trust: wanting somebody one does not trust stays possible."""
    s = of(w, a, b) if on(w) else None
    if s is None:
        return
    v = w.vits[a]
    cut = w.p.pull_shock * depth * (0.6 + 0.8 * v.traits[5]) * s["h"]
    _move(w, a, b, s, -cut, "abalo")
    s["why"]["abalo"] = s["why"].get("abalo", 0.0) - cut
    s["e"] = min(s["e"], 0.0) - 0.5 * depth * s["h"]


def refused(w, v, x, clear: float) -> None:
    """Nobody insists forever inside: an unanswered interest is also evidence, stronger when the no was clear."""
    s = of(w, v.id, x.id) if on(w) else None
    if s is not None:
        z = 0.10 * clear * (0.4 + s["h"]) * (1.2 - v.traits[8] * 0.5)
        s["e"] -= z
        s["why"]["recusa"] = s["why"].get("recusa", 0.0) - z


def _move(w, a: str, b: str, s: dict, step: float, cause: str = "") -> None:
    r = w.vits[a].bond(b)
    new = min(0.98, max(0.0, s["h"] + step))
    step = new - s["h"]
    s["h"] = new
    r[ATT] = min(1.0, max(0.0, r[ATT] + step))
    s["best"], s["t"] = max(s["best"], new), w.time
    if abs(new - s["told"]) >= 0.10 or (new - 0.30) * (s["told"] - 0.30) < 0 and abs(new - s["told"]) >= 0.03:
        up = new > s["told"]
        why = {k: z for k, z in s["why"].items() if (z > 0) == up}
        top = sorted(why, key=lambda k: (-abs(why[k]), k))[:2] or ([cause] if cause else [])
        log(w, "atracao", [a, b], " e ".join(why_pt(k) for k in top) or "sem motivo claro", frm=round(s["told"], 3), to=round(new, 3), causes=[[k, round(why.get(k, 0.0), 4)] for k in top], n=s["n"])
        s["told"] = new


def settle_in(w, v, a: str, b: str, s: dict, r: list) -> None:
    """What keeps being felt becomes a habit (V0.4). Only while they keep meeting, and never past how far it can go."""
    met = v.met.get(b)
    if s["n"] < 5 or met is None or w.time - met[0] > 5 * DAY or r[V.RESENTMENT] > 0.35 or s["e"] < 0:
        return
    room = min(r[ATT], reach(w, a, b, s, 0.0)) - s["h"]
    if room > 0.01:
        now = r[ATT]
        _move(w, a, b, s, w.p.pull_consolidation * room)
        r[ATT] = now                       # the same feeling, now part of the habit: nothing is added


def daily(w) -> None:
    """One step per day for every record, always in the same order."""
    if not on(w):
        return
    p = w.p
    book = w.story.setdefault("pull", {})
    keep, leak = math.exp(-1 / p.spark_days), math.exp(-1 / p.evidence_days)
    if not w.story.get("pull_open"):              # everybody who already feels something starts from what they feel
        w.story["pull_open"] = True
        for vid in sorted(w.vits):
            v = w.vits[vid]
            for o in sorted(v.rel):
                if v.rel[o][ATT] > 0 and o in w.vits:
                    ensure(w, v, w.vits[o])
    for key in sorted(book):
        s = book[key]
        a, b = key.split(">")
        v = w.vits[a]
        r = v.bond(b)
        if p.pull_consolidation > 0:
            settle_in(w, v, a, b, s, r)
        r[ATT] = min(1.0, max(0.0, s["h"] + (r[ATT] - s["h"]) * keep))
        size, side = abs(s["e"]), 1 if s["e"] > 0 else -1
        gate = p.pull_threshold * (1.0 + (p.pull_reversal if s["dir"] and side != s["dir"] else 0.0))
        if size > gate:                           # enough of the same evidence: the habit itself moves, and spends it
            step = min(0.03, p.pull_rate * (size - gate))
            s["e"] -= side * step
            s["dir"] = side
            _move(w, a, b, s, side * step)
        s["e"] *= leak
        for n in s["why"]:                        # reasons age together with the evidence they explain
            s["why"][n] *= leak
        met = v.met.get(b)
        gap = (w.time - met[0]) / DAY if met else 60.0
        if gap > 7 and s["h"] > 0:                # forgetting is slow, slower where there is attachment, and never complete
            floor = 0.5 * s["best"]
            if s["h"] > floor:
                s["h"] = floor + (s["h"] - floor) * math.exp(-1 / (p.pull_forget_days * (1.0 + 2.0 * feel(w, a, b, T.ATTACHMENT))))


def problems(w) -> list[str]:
    """Integrity: finite, bounded, and never about people who may not be drawn to each other."""
    out = []
    from .clocks import may
    for k, s in w.story.get("pull", {}).items():
        a, b = k.split(">")
        if not (0 <= s["h"] <= 1 and math.isfinite(s["e"])):
            out.append(f"{k}: atração aprendida fora de 0..1")
        if not may(w, w.vits[a], w.vits[b]):
            out.append(f"{k}: atração aprendida entre pessoas que não podem")
    return out


__all__ = ["on", "of", "lived", "shock", "refused", "daily", "problems", "appraise", "relations"]
