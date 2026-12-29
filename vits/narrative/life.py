"""What happens to a person between scenes: wants that come and go, milestones, projects, change.

Wants are proposed by the situation (money, bonds, moods, home) and weighted by drives. They
only add a bounded term to the utility of matching actions.
"""
from __future__ import annotations

from ..behavior.options import guilt_towards
from ..biology.body import read
from ..economy import household
from ..psychology import development, drives as D, emotions, selfimage
from ..psychology.memory import remember
from ..simulation.clock import DAY, day_of
from ..society import relations
from ..vocab import AFFECTION, ATTRACTION, DRIVES, FAMILIARITY, FUN, RESENTMENT, SOCIAL
from . import rules

MAX_WANTS = 3

# How a remembered landmark bends temperament. Signs follow the theme; size is set in development.py.
LANDMARKS = {
    "traicao": {"agreeableness": -0.8, "emotionality": 0.6}, "rejeicao": {"emotionality": 0.7, "extraversion": -0.4},
    "verdade": {"honesty": 0.8, "assertiveness": 0.4}, "culpa": {"conscientiousness": 0.4, "emotionality": 0.4},
    "orgulho": {"conscientiousness": 0.6, "assertiveness": 0.6}, "perdao": {"agreeableness": 0.8, "emotionality": -0.3},
    "humilhacao": {"emotionality": 0.6, "assertiveness": -0.5}, "familia": {"agreeableness": 0.4}, "comunidade": {"extraversion": 0.4, "agreeableness": 0.4},
    "protesto": {"assertiveness": 0.7, "risk_tolerance": 0.4}, "descoberta": {"openness": 0.7}, "medo": {"emotionality": 0.6, "risk_tolerance": -0.5},
}


def daily(w, v) -> None:
    relations.drift(w, v)
    selfimage.daily(w, v)
    milestones(w, v)
    mature(w, v)
    if v.home != v.house:
        rules.homesick(w, v)
    project(w, v)
    if w.on["wants"]:
        wants(w, v)


# -- milestones and change ----------------------------------------------------------------------------
def milestones(w, v) -> None:
    for m in v.milestones:
        if not m["done"] and rules.holds(w, m["when"]):
            m["done"] = day_of(w.time)
            w.tell("marco", w.content.templates["news"]["marco"].format(nome=v.name, texto=m["text"]), [v.id], v.place, 0.7, "city", ["marco"])
            remember(w, v, f"Consegui: {m['text'][0].lower()}{m['text'][1:]}.", 0.8, 0.8, tags=["orgulho", "marco"], act="marco")
            emotions.feel(w, v, {"satisfaction": 0.4, "confidence": 0.25, "hope": 0.2})


def mature(w, v) -> None:
    """Yesterday's most important experience leaves a small mark. One landmark a day at most."""
    recent = [m for m in v.memories if w.time - DAY < m["t"] <= w.time and m["imp"] >= 0.7 and m["src"] != "autoral"]
    if not recent:
        return
    m = max(recent, key=lambda m: (m["imp"] * abs(m["val"]), m["id"]))
    deltas: dict[str, float] = {}
    for tag in m["tags"]:
        for k, x in LANDMARKS.get(tag, {}).items():
            deltas[k] = deltas.get(k, 0.0) + (x if m["val"] >= 0 or x < 0 or tag in ("traicao", "rejeicao", "culpa", "humilhacao", "medo") else -0.5 * x)
    if deltas:
        development.shift_traits(w, v, deltas, m["imp"])


def project(w, v) -> None:
    """A finished project leaves room for another, drawn from what moves the person."""
    pr = v.project
    if pr["progress"] < 1:
        return
    pr.setdefault("ended", day_of(w.time))
    if day_of(w.time) - pr["ended"] < 2:
        return
    ideas = w.content.templates["projects"]
    ranked = sorted((d for d in ideas), key=lambda d: (-v.drives[DRIVES.index(d)] * (0.8 + 0.4 * w.rng.uniform("ideia", v.id)), d))
    for d in ranked:
        names = [n for n in ideas[d] if n not in v.stats["projects"]]
        if names:
            name = names[int(w.rng.uniform("ideia", v.id) * len(names))]
            v.stats["projects"].append(name)
            second = ranked[1] if ranked[0] == d else ranked[0]
            v.project = {"name": name, "drives": {d: 0.7, second: 0.3}, "progress": 0.0, "sessions": 0}
            return


# -- wants ----------------------------------------------------------------------------------------------
def candidates(w, v) -> list[tuple[float, str, dict, dict]]:
    """(strength, template, match, words) for everything the situation suggests."""
    out, day = [], day_of(w.time)
    emo = emotions.at(v, w.time)
    needs = read(v, w.time, w.p)
    dr = v.drives
    best = max(((r[AFFECTION] + 0.3 * r[FAMILIARITY], o) for o, r in v.rel.items() if r[AFFECTION] > 0.25), default=None)
    if best and (needs[SOCIAL] < 55 or emo[2] > v._cache.baseline[2] + 0.05):
        out.append((0.45 + 0.5 * dr[5], "companhia", {"action": ["conversar", "telefonar", "desabafar"], "target": best[1]}, {"alvo": best[1]}))
    away = [(r[AFFECTION] * min(1.0, (w.time - v.met[o][0]) / (6 * DAY)), o) for o, r in v.rel.items()
            if r[AFFECTION] > 0.45 and o in v.met and w.vits[o].home != v.home]
    if away and max(away)[0] > 0.3:
        out.append((max(away)[0] * (0.6 + 0.5 * dr[5]), "saudade", {"action": ["conversar", "telefonar", "ajudar", "presentear"], "target": max(away)[1]}, {"alvo": max(away)[1]}))
    pull = max(((r[ATTRACTION], o) for o, r in v.rel.items() if r[ATTRACTION] > 0.35 and relations.can_romance(w, v, w.vits[o])
                and not relations.breaches(w, v, o)), default=None)
    if pull:
        out.append((pull[0] * (0.4 + 0.9 * dr[7]), "romance", {"action": ["sair_juntos", "flertar", "conversar"], "target": pull[1]}, {"alvo": pull[1]}))
    grudge = max(((r[RESENTMENT], o) for o, r in v.rel.items() if r[RESENTMENT] > 0.32), default=None)
    if grudge:
        firm = v.traits[8] > 0.5
        out.append((grudge[0] * (0.7 + 0.5 * (v.traits[8] if firm else v.traits[3])), "tirar_satisfacao" if firm else "fazer_as_pazes",
                    {"action": ["confrontar"] if firm else ["conversar", "pedir_desculpas"], "target": grudge[1]}, {"alvo": grudge[1]}))
    guilt = guilt_towards(w, v)
    if guilt:
        who = max(guilt, key=lambda o: (guilt[o], o))
        out.append((0.5 + 0.6 * guilt[who] * v.traits[5], "desculpas", {"action": ["pedir_desculpas"], "target": who}, {"alvo": who}))
    if v.adult:
        purse, debt = w.ledger.balance(v.id), household.owed(w, v.id) + household.owed(w, v.home)
        if debt or purse < 500:
            out.append((0.4 + 0.5 * dr[1] + 0.3 * dr[0], "dinheiro", {"action": ["bico", "trabalhar", "pagar_contas"]}, {}))
        if v.politics and v.politics["engagement"] > 0.55 and w.politics["state"] == "campanha":
            out.append((0.8 * v.politics["engagement"], "convencer", {"action": ["debater", "campanha", "protestar", "assembleia"]}, {}))
    if needs[FUN] < 45 or emo[7] > v._cache.baseline[7] + 0.08:
        out.append((0.35 + 0.6 * dr[14], "novidade", {"action": ["explorar", "caminhar", "musica"]}, {}))
    if 0.55 <= v.project["progress"] < 1:
        out.append((0.5 + 0.5 * v.traits[1], "terminar", {"action": ["projeto"]}, {"projeto": v.project["name"]}))
    if household.tidiness(w.houses[v.home], w.time) < 35 and v.age >= 12:
        out.append((0.2 + 0.7 * v.traits[1], "arrumar", {"action": ["cuidar_da_casa"]}, {}))
    if v.age >= 14 and w.city["repair"] < 1:
        out.append((0.75 * (0.5 * dr[6] + 0.5 * dr[11]), "ala_norte", {"action": ["mutirao", "turno_estacao"]}, {}))
    out.append((0.62 * dr[8], "aprender", {"action": ["ler", "estudar", "ensinar"]}, {}))
    out.append((0.60 * dr[16], "criar", {"action": ["musica", "projeto"]}, {}))
    out.append((0.60 * dr[13], "silencio", {"action": ["recolher_se", "ritual"]}, {}))
    return out


def wants(w, v) -> None:
    now = w.time
    for x in v.wants:
        x["weight"] = round(x["weight"] * (0.985 if x["src"] == "autoral" else 0.90), 4)
    v.wants = [x for x in v.wants if x["weight"] >= 0.22 and x["until"] > now]
    room = MAX_WANTS - len(v.wants)
    if room <= 0:
        return
    active = {(x["key"], x["match"].get("target", "")) for x in v.wants}
    pool = sorted(((s * (0.75 + 0.5 * w.rng.uniform("desejo", v.id)), k, m, t) for s, k, m, t in candidates(w, v)), key=lambda x: (-x[0], x[1]))
    for s, key, match, fill in pool:
        if (key, match.get("target", "")) in active or s < 0.34:
            continue
        text = w.content.templates["wants"][key]
        text = text[int(w.rng.uniform("desejo.frase", v.id) * len(text))]
        if "alvo" in fill:
            fill = dict(fill, alvo=w.vits[fill["alvo"]].name)
        v.wants.append({"key": key, "text": text.format(**fill), "match": match, "weight": round(min(1.0, s), 4), "src": "gerado", "born": now, "until": now + 6 * DAY})
        room -= 1
        if room <= 0:
            return


def fulfil(w, v, action: str, target: str = "", place: str = "", quality: float = 0.5) -> None:
    """Doing what one wanted: a small joy, and the want loosens its grip."""
    if not v.wants or not w.on["wants"] or quality <= 0:
        return
    for x in v.wants:
        m = x["match"]
        if action in m.get("action", ()) and m.get("target", target) == target and m.get("place", place) == place:
            emotions.feel(w, v, {"satisfaction": 0.18 * x["weight"], "hope": 0.05})
            x["weight"] = round(x["weight"] * (0.62 if "target" in m else 0.75), 4)


__all__ = ["daily", "fulfil", "wants", "candidates", "D"]
