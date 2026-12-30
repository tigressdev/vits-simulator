"""World -> plain dictionaries for the interface and for exports. Reading only.

The interface never computes simulation results: words, faces, forecasts and explanations all
come from here, from the same functions the engine uses to decide.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..behavior.choice import settings
from ..behavior.options import words
from ..biology import body
from ..economy import household, market
from ..narrative import rules
from ..psychology import drives as D, emotions as E, impulses, memory, selfimage, traits as T
from ..simulation import clock
from ..simulation.world import FEATURES, World
from ..society import politics, relations, schedule

SECTION = {  # chronicle kind -> newspaper section
    "cena": "historias", "ausencia": "historias", "manchete": "historias", "marco": "historias", "revelacao": "historias", "importacao": "historias",
    "assembleia": "estacao", "votacao": "estacao", "resultado": "estacao", "campanha": "estacao", "protesto": "estacao", "interdicao": "estacao", "obra": "estacao",
    "encontro": "lacos", "acordo": "lacos", "rompimento": "lacos", "mudanca": "lacos", "descoberta": "lacos", "segredo": "lacos", "ajuda": "lacos",
    "divida": "dinheiro", "compra": "dinheiro", "imprevisto": "dinheiro",
}
URGENT = {0: "Está com o estômago roncando.", 1: "Está caindo de sono.", 3: "Precisa de um banheiro, e já."}
NEED_WORDS = {
    "hunger": ("com muita fome", "com fome", "sem fome"), "energy": ("sem energia", "com cansaço", "com disposição"),
    "hygiene": ("precisando de banho", "com um banho vencendo", "de banho tomado"), "bladder": ("sem poder esperar", "vai precisar parar logo", "sem pressa"),
    "social": ("com falta de gente", "com vontade de conversar", "com companhia em dia"), "fun": ("no limite do tédio", "querendo distração", "com diversão em dia"),
}
# The same activity seen by the person who did not start it.
RECEIVING = {"ajudar": "recebendo ajuda de {}", "ensinar": "aprendendo com {}", "presentear": "recebendo um agrado de {}", "pedir_desculpas": "ouvindo as desculpas de {}",
             "cobrar": "ouvindo {} cobrar uma dívida", "pedir_emprestimo": "ouvindo um pedido de {}", "confrontar": "ouvindo as queixas de {}", "desabafar": "ouvindo o desabafo de {}"}


def clean(x, digits: int = 3):
    return round(x, digits) if isinstance(x, float) else x


def cr(centavos: int) -> float:
    return round(centavos / 100, 2)


# -- time ------------------------------------------------------------------------------------
def clock_view(w: World) -> dict:
    t = w.time
    return {"t": t, "day": clock.day_of(t), "time": clock.hhmm(t), "weekday": clock.WEEKDAYS[clock.weekday(t)], "minute": t % clock.DAY, "light": round(clock.daylight(t), 3)}


def when(t: int) -> dict:
    return {"t": t, "day": clock.day_of(t), "time": clock.hhmm(t), "weekday": clock.WEEKDAYS[clock.weekday(t)]}


# -- people ----------------------------------------------------------------------------------
def doing(w, v) -> dict:
    """What this person is doing right now, in words, with place, partner and expected end."""
    if v.act is None:
        return {"key": "", "text": "pensando no que fazer", "until": None, "with": [], "phase": "act", "to": ""}
    act = w.acts[v.act]
    a = w.content.actions[act.key]
    others = [x for x in act.vits if x != v.id]
    target = others[0] if others else act.info.get("target", "")
    text = a.doing.format(**words(w, act.info, target if target in w.vits else "", act.place))
    if others and v.id != act.vits[0] and act.key in RECEIVING:
        text = RECEIVING[act.key].format(w.vits[act.vits[0]].name)
    if act.phase == "travel":
        text = f"a caminho: {w.content.places[act.place]['short'] if act.place != v.home else 'casa'}"
    return {"key": act.key, "text": text, "since": act.start, "until": act.end, "with": others, "phase": act.phase, "to": act.place if act.phase == "travel" else "",
            "group": a.group, "ordered": bool(act.info.get("ordem"))}


def face(w, v) -> dict:
    """Expression for the portrait, derived from the state: mouth and brow in -1..1, eyes 0 (closed) .. 1."""
    e, b = E.at(v, w.time), v._cache.baseline
    needs = body.read(v, w.time, w.p)
    worst = min(needs)
    joy = 0.10 + 3.4 * (e[0] - b[0]) + 1.6 * (e[6] - b[6]) + 0.5 * (e[4] - b[4])
    pain = 2.4 * (e[1] - b[1]) + 1.6 * (e[2] - b[2]) + 1.5 * (e[8] - b[8]) + 1.3 * (e[3] - b[3]) + 0.9 * max(0.0, (22 - worst) / 22)
    tense = 2.6 * (e[1] - b[1]) + 1.8 * (e[3] - b[3]) + 1.2 * (e[5] - b[5]) + 0.5 * (e[8] - b[8])
    return {"mouth": round(V.clamp(joy - pain, -1.0, 1.0), 2), "brow": round(V.clamp(tense, -1.0, 1.0), 2),
            "eyes": 0.0 if v.asleep else round(V.clamp(0.45 + needs[V.ENERGY] / 110), 2)}


# Words for the state that stands out most, compared with how far each state usually wanders in
# this city (mean and spread measured over 8 seeds and 10 days). Presentation only.
MOODS = (
    ("de bem com a vida", "com o ânimo baixo", 0.05, 0.07), ("com irritação", "com paciência", 0.05, 0.045), ("sentindo solidão", "em boa companhia", -0.10, 0.045), ("sob tensão", "com calma", -0.03, 0.055),
    ("com confiança", "com insegurança", -0.01, 0.06), ("com ciúme", "", 0.0, 0.03), ("com esperança", "sem esperança", 0.11, 0.055), ("com tédio", "com a cabeça ocupada", -0.03, 0.065),
    ("sentindo rejeição", "", 0.11, 0.11), ("com segurança", "com medo do amanhã", 0.01, 0.05))


def mood(w, v) -> str:
    """A few words for how the person is: an urgent need first, then the most unusual feeling."""
    if v.asleep:
        return "dormindo"
    needs = body.read(v, w.time, w.p)
    i = min(range(6), key=needs.__getitem__)
    if needs[i] < 18:
        return NEED_WORDS[V.NEEDS[i]][0]
    best, words_ = 1.0, "em um dia comum"
    for x, rest, (high, low, usual, spread) in zip(E.at(v, w.time), v._cache.baseline, MOODS):
        z = (x - rest - usual) / spread
        name = high if z > 0 else low
        if name and abs(z) > best:
            best, words_ = abs(z), name
    return words_


def person(w, v) -> dict:
    """The short form used by lists, by the street and by every link to a person."""
    return {"id": v.id, "name": v.name, "house": v.house, "home": v.home, "age": v.age, "role": v.card.get("role", ""), "look": v.card.get("look", {}),
            "gender": v.card.get("gender", ""), "place": v.place, "doing": doing(w, v), "asleep": v.asleep, "face": face(w, v), "mood": mood(w, v)}


KIN = {"parent": ("pai", "mãe"), "child": ("filho", "filha"), "sibling": ("irmão", "irmã"), "spouse": ("marido", "esposa")}


def kin_word(w, a: str, b: str) -> str:
    """What b is to a, with grammatical agreement. Only relations that can be read from the family tree."""
    x, y = w.vits[a], w.vits[b]
    f = y.card.get("gender") == "f"
    kind = relations.kinship(w, a, b)
    if kind in KIN:
        return KIN[kind][f]
    if kind != "near":
        return ""
    up = lambda p: [q for i in p.parents if i in w.vits for q in [w.vits[i]]]  # noqa: E731
    grand = [g.id for p in up(x) for g in up(p)]
    if b in grand:
        return ("avô", "avó")[f]
    if a in [g.id for p in up(y) for g in up(p)]:
        return ("neto", "neta")[f]
    great = [h.id for p in up(x) for g in up(p) for h in up(g)]
    if b in great:
        return ("bisavô", "bisavó")[f]
    if a in [h.id for p in up(y) for g in up(p) for h in up(g)]:
        return ("bisneto", "bisneta")[f]
    if any(set(p.parents) & set(y.parents) for p in up(x)):
        return ("tio", "tia")[f]
    if any(set(p.parents) & set(x.parents) for p in up(y)):
        return ("sobrinho", "sobrinha")[f]
    if any(set(p.parents) & set(q.parents) for p in up(x) for q in up(y)):
        return ("primo", "prima")[f]
    return "parente"


def needs_view(w, v) -> list[dict]:
    """Level, trend and how long until it bothers, from the same closed-form law the engine uses."""
    now, later = body.read(v, w.time, w.p), body.read(v, w.time + 10, w.p)
    out = []
    for i, k in enumerate(V.NEEDS):
        ghost_left = None
        if now[i] > 25:
            level = _Shadow(v, now, w.time)
            left = body.time_until(level, i, 25.0, w.p)
            ghost_left = None if left == math.inf or left > 4 * clock.DAY else round(left)
        step = later[i] - now[i]
        out.append({"id": k, "name": V.pt(k), "value": round(now[i], 1), "trend": 1 if step > 0.15 else -1 if step < -0.15 else 0, "left": ghost_left,
                    "word": NEED_WORDS[k][0 if now[i] < 25 else 1 if now[i] < 55 else 2]})
    return out


class _Shadow:
    """The person with needs brought up to date, so that forecasts never touch the real one."""
    __slots__ = ("needs", "asleep", "effort", "gain", "sleep_tau", "_cache")

    def __init__(self, v, needs, t):
        self.needs, self.asleep, self.effort, self.gain, self.sleep_tau, self._cache = needs, v.asleep, v.effort, v.gain, v.sleep_tau, v._cache


def feelings_view(w, v) -> list[dict]:
    e, b = E.at(v, w.time), v._cache.baseline
    return [{"id": k, "name": V.pt(k), "value": round(x, 3), "rest": round(y, 3)} for k, x, y in zip(V.EMOTIONS, e, b)]


def bond_words(r) -> list[str]:
    """Plain words for a directed bond. Thresholds are presentation only."""
    out = []
    if r[V.AFFECTION] > 0.6:
        out.append("gosta muito")
    elif r[V.AFFECTION] > 0.25:
        out.append("gosta")
    elif r[V.AFFECTION] < -0.2:
        out.append("não gosta")
    if r[V.TRUST] > 0.55:
        out.append("confia")
    elif r[V.TRUST] < -0.1:
        out.append("desconfia")
    if r[V.ATTRACTION] > 0.35:
        out.append("sente atração")
    if r[V.ADMIRATION] > 0.55:
        out.append("admira")
    if r[V.RESPECT] > 0.6:
        out.append("respeita")
    if r[V.RESENTMENT] > 0.3:
        out.append("guarda mágoa")
    return out or (["mal conhece"] if r[V.FAMILIARITY] < 0.3 else ["só convive"])


def relations_view(w, v) -> list[dict]:
    """Both directions, never merged. Includes people who know v and are unknown to v."""
    names = set(v.rel) | {o.id for o in w.vits.values() if v.id in o.rel}
    out = []
    for o in sorted(names):
        x = w.vits[o]
        a, b = v.rel_to(o), x.rel_to(v.id)
        deal = relations.agreement(w, v.id, o)
        met = v.met.get(o)
        out.append({"id": o, "kin": kin_word(w, v.id, o), "to": V.named(V.RELATION, a, 3), "back": V.named(V.RELATION, b, 3), "words": bond_words(a), "back_words": bond_words(b),
                    "agreement": deal["kind"] if deal else "", "last": when(met[0]) if met and met[0] > 0 else None, "times": met[1] if met else 0,
                    "note": v.card.get("notes", {}).get(o, ""),
                    "strength": round(abs(a[0]) + abs(a[1]) * 0.6 + a[2] * 0.8 + a[5] * 0.9 + 0.3 * a[6], 3)})
    out.sort(key=lambda d: (-d["strength"], d["id"]))
    return out


KEPT = "Uma noite de que lembra em pedaços. Não conta a ninguém, e a interface também não."


def memories_view(w, v) -> list[dict]:
    day = clock.day_of(w.time)
    kept = {m["id"] for m in w.content.story.memories if m.get("reserved")} if w.story is not None else ()
    out = [{"id": m["id"], "t": m["t"], "when": when(m["t"]) if m["t"] >= 0 else None, "ago_days": max(0, (w.time - m["t"]) // clock.DAY), "text": KEPT if m.get("ref") in kept else m["text"], "about": m["about"],
            "witnesses": m["wit"], "valence": m["val"], "importance": m["imp"], "confidence": m["conf"], "salience": round(memory.salience(m, day, w.p), 3), "recalled": m["n"],
            "tags": m["tags"], "source": m["src"], "event": m["event"]} for m in v.memories]
    out.sort(key=lambda d: (-d["salience"] * (0.35 + d["importance"]), -d["t"]))
    return out


HOW = {"origem": "sabe desde antes", "testemunha": "estava lá", "contaram": "ouviu de", "público": "soube pela cidade", "descoberta própria": "descobriu"}


def knowledge_view(w, v) -> list[dict]:
    out = []
    for fid, k in v.knows.items():
        f = w.fact(fid)
        out.append({"id": fid, "title": f.get("title", "Um segredo"), "text": f["text"], "how": HOW.get(k["how"], k["how"]), "from": k["from"], "confidence": k["conf"], "when": when(k["t"]),
                    "public": fid in w.public, "told": k["told"], "secrecy": f["secrecy"]})
    out.sort(key=lambda d: (-d["secrecy"], d["id"]))
    return out


def nights_view(records: list) -> list[dict]:
    """Sleep per waking day, last two weeks. Someone who wakes at three and goes back to bed had one night, not two."""
    days: dict[int, list[float]] = {}
    for day, minutes, energy, quality in records:
        if day > 1:  # the simulation opens in the middle of the first night
            d = days.setdefault(day, [0, 0.0, 0.0])
            d[0], d[1], d[2] = d[0] + minutes, energy, d[2] + quality * minutes
    if not days:
        return []
    return [{"day": k, "hours": round(m / 60, 2), "energy": e, "quality": round(q / max(1, m), 3)}
            for k, (m, e, q) in ((k, days.get(k, [0, 0.0, 0.0])) for k in range(max(min(days), max(days) - 13), max(days) + 1))]


def impulses_view(w, v) -> list[dict]:
    """The Weibull clocks, with the five quantities that must not be confused (docs/04)."""
    terms = impulses.covariates(w, v)
    out = []
    for kind, c in v.clocks.items():
        r = c.report(w.time)
        out.append({"id": kind, "name": V.pt(kind), "shape": c.k, "scale_h": c.scale_h, **{k: round(x, 5) if isinstance(x, float) else x for k, x in r.items()},
                    "terms": [{"label": k, "v": round(x, 3)} for k, x in terms[kind].items()], "urge": round(impulses.strength(v, kind, w.time), 3),
                    "fired": v.stats["urges"].get(kind, 0)})
    return out


def family_view(w, v) -> dict:
    def listed(ids):
        return [i for i in ids if i in w.vits]
    kids = [x.id for x in w.vits.values() if v.id in x.parents]
    sib = [x.id for x in w.vits.values() if x.id != v.id and set(x.parents) & set(v.parents)]
    mate = relations.partner(w, v.id)
    return {"parents": listed(v.parents), "children": sorted(kids, key=lambda i: -w.vits[i].age), "siblings": sorted(sib, key=lambda i: -w.vits[i].age), "partner": mate or "",
            "note": v.card.get("absent_parent", "")}


def agenda_view(w, v) -> list[dict]:
    out = [{"label": a["label"], "place": a["place"], "start": when(a["start"]), "end": when(a["end"]), "kind": a["kind"], "pull": a["pull"], "declined": a["declined"]} for a in v.appointments if a["end"] > w.time]
    s = schedule.next_shift(v, w.time)
    if s:
        out.append({"label": v.job["title"] if s[3] == "job" else "Escola", "place": s[2], "start": when(s[0]), "end": when(s[1]), "kind": s[3], "pull": 0, "declined": False})
    out.sort(key=lambda d: d["start"]["t"])
    return out


def account_name(w, a: str) -> str:
    if a in w.vits:
        return w.vits[a].name
    if a in w.houses:
        return f"Caixa dos {w.content.houses[a]['name']}"
    if a in w.content.institutions:
        return w.content.institutions[a]["name"]
    return {"ext.receita": "De fora da cidade", "ext.clientes": "Fregueses", "ext.visitantes": "Visitantes", "ext.previdencia": "Previdência", "ext.abertura": "Saldo inicial",
            "ext.fornecedores": "Fornecedores", "ext.servicos": "Contas e serviços", "ext.gas": "Gás", "ext.oficina": "Oficina", "ext.telhadista": "Telhadista"}.get(a, a.replace("ext.", "").replace("_", " ").capitalize())


def movements(w, accounts, limit: int = 30) -> list[dict]:
    mine = set(accounts)
    out = []
    for t, src, dst, amount, category, memo in w.ledger.recent(accounts, limit):
        inside = src in mine and dst in mine
        out.append({"when": when(t), "from": account_name(w, src), "to": account_name(w, dst), "amount": cr(amount if dst in mine else -amount), "internal": inside, "category": category, "memo": memo})
    return out


def debts_view(w, accounts) -> list[dict]:
    mine = set(accounts)
    return [{"id": d["id"], "debtor": account_name(w, d["debtor"]), "creditor": account_name(w, d["creditor"]), "owes": d["debtor"] in mine, "amount": cr(d["amount"]), "original": cr(d["original"]), "reason": d["reason"],
             "due": when(d["due"]), "late": d["due"] < w.time} for d in sorted(w.debts, key=lambda d: d["due"]) if d["debtor"] in mine or d["creditor"] in mine]


def purse_view(w, v) -> dict:
    j = v.job
    flows = {k: cr(x) for k, x in sorted(w.ledger.totals.get(v.id, {}).items(), key=lambda kv: -abs(kv[1])) if k != "saldo inicial"}
    return {"wallet": cr(w.ledger.balance(v.id)), "vitcoin": v.vitcoin / market.UNIT, "vitcoin_value": cr(v.vitcoin * w.market["price"] // market.UNIT),
            "job": {"title": j["title"], "employer": account_name(w, j["employer"]), "place": j["place"], "days": j["days"], "start": j["start"], "end": j["end"], "wage": cr(j["wage"]), "active": j["active"],
                    "stall": bool(j.get("stall"))} if j else None,
            "pension": cr(v.pension), "share": round(household.share_of(w, v), 2) if v.adult else 0.0, "debts": debts_view(w, [v.id]), "flows": flows, "moves": movements(w, [v.id], 24), "phone": v.phone}


def politics_of(w, v) -> dict | None:
    if not v.politics:
        return None
    pref = politics.preference(w, v)
    best, margin = politics.favourite(w, v)
    return {"axes": [{"id": k, "name": V.pt(k), "value": round(v.politics[k], 2), "poles": list(poles)} for k, poles in V.AXIS_POLES.items()],
            "openness": round(v.politics["openness"], 2), "engagement": round(v.politics["engagement"], 2), "leaning": best, "margin": round(margin, 3), "voted": v.voted,
            "options": [{"id": o, "name": w.content.options[o]["name"], "u": round(pref[o]["u"], 3), "parts": [{"k": k, "label": politics.PART_PT[k], "v": round(x, 3)} for k, x in pref[o]["parts"].items()],
                         "money": [{"label": k, "v": round(x, 3)} for k, x in pref[o]["money"]], "facts": [{"title": w.fact(f).get("title", ""), "v": x} for f, x in pref[o]["facts"]]} for o in politics.OPTIONS],
            "turnout": [{"label": k, "v": round(x, 3)} for k, x in politics.turnout_terms(w, v)]}


def vit(w, vid: str) -> dict:
    """The complete record. Fields that only the narrator or the laboratory should see are under ``behind``."""
    v = w.vits[vid]
    t = v.card
    seen, n = selfimage.public(w, vid)
    sat = D.satiation_at(v, w.time, w.p)
    push = D.push(v, w.time, w.p, w.on["drives"])
    community = v.faith["community"]
    strategy, temp, eps, band = settings(w, v)
    out = person(w, v)
    out.update({
        "voice": t.get("voice", ""), "bio": t.get("bio", ""), "public": t.get("public", ""), "contradiction": t.get("contradiction", ""), "hook": t.get("hook", ""), "humor": t.get("humor", ""),
        "aspiration": t.get("aspiration", ""), "education": t.get("education", ""), "v01": t.get("v01"),
        "needs": needs_view(w, v), "feelings": feelings_view(w, v), "agenda": agenda_view(w, v), "queue": [_order_label(w, q) for q in v.queue],
        "traits": [{"id": k, "name": V.pt(k), "value": round(v.traits[i], 3), "start": round(v.traits0[i], 3)} for i, k in enumerate(V.TRAITS)],
        "facets": [{"id": k, "name": V.pt(k), "value": round(x, 3)} for k, x in T.facets(v.traits).items()],
        "drives": sorted(({"id": k, "name": V.pt(k), "value": round(v.drives[i], 3), "start": round(v.drives0[i], 3), "satiation": round(sat[i], 3), "push": round(push[i], 3)} for i, k in enumerate(V.DRIVES)),
                         key=lambda d: -d["value"]),
        "image": [{"id": k, "name": V.pt(k), "believes": round(v.self_image[i], 3), "acts": round(v.behaviour[i], 3), "seems": round(seen[i], 3) if n else None} for i, k in enumerate(V.IMAGE)], "observers": n,
        "body": [{"id": k, "name": V.pt(k), "value": round(v.body[i], 3)} for i, k in enumerate(V.BODY)], "allergies": v.allergies, "diet": v.diet,
        "faith": {"community": community, "name": w.content.institutions[community]["name"] if community else "", **{k: round(v.faith[k], 2) for k in ("conviction", "practice", "authority", "tolerance")}},
        "politics": politics_of(w, v),
        "fears": [{"text": f["text"], "weight": f["weight"]} for f in v.fears], "wants": [{"text": x["text"], "weight": round(x["weight"], 2), "source": x["src"]} for x in sorted(v.wants, key=lambda x: -x["weight"])],
        "milestones": [{"text": m["text"], "done": m["done"]} for m in v.milestones], "project": {"name": v.project["name"], "progress": round(v.project["progress"], 3), "sessions": v.project["sessions"]},
        "family": family_view(w, v), "purse": purse_view(w, v), "stats": stats_view(v),
        "choice": {"strategy": strategy, "temperature": round(temp, 3), "exploration": round(eps, 4), "band": round(band, 3)},
        "controlled": w.focus == v.id and w.autonomy != "autonomous", "followed": w.focus == v.id,
        "behind": {"secret": t.get("secret", "")},
    })
    return out


def _order_label(w, q: dict) -> str:
    a = w.content.actions[q["act"]]
    return a.label.format(**words(w, {}, q.get("target", ""), q.get("place", "")))


def stats_view(v) -> dict:
    s, h = v.stats, max(1, v.stats["clock"])
    nights = nights_view(s["nights"])
    return {"needs": [round(x / h, 1) for x in s["need"]], "low": [round(x / h, 4) for x in s["low"]], "days": round(h / clock.DAY, 2), "decisions": s["decisions"],
            "entropy": round(s["entropy"] / max(1, s["decisions"]), 3), "best": round(s["best"] / max(1, s["decisions"]), 3),
            "sleep_h": round(sum(x["hours"] for x in nights) / len(nights), 2) if nights else None, "nights": nights,
            "woken": s["woken"], "accidents": s["accidents"], "minutes": dict(sorted(s["min"].items(), key=lambda kv: -kv[1])), "actions": dict(sorted(s["n"].items(), key=lambda kv: -kv[1])[:12]),
            "met": s["met"], "asked": s["asked"], "accepted": s["accepted"], "lessons": s["lessons"], "earned": cr(s["earned"]), "projects": s["projects"]}


# -- homes -----------------------------------------------------------------------------------
def house_line(w, h) -> dict:
    info = w.content.houses[h.id]
    cash, owed = w.ledger.balance(h.id), household.owed(w, h.id)
    per_day = max(1, h.expected_cost)
    days = cash / per_day
    state = "no vermelho" if owed and cash < owed and days < 1.5 else "contando moeda" if days < 4 else "fechando o mês" if days < 14 else "com folga"
    return {"id": h.id, "name": info["name"], "title": info["title"], "colors": info["colors"], "crest": info["crest"], "cash": cr(cash), "debt": cr(owed), "state": state, "crisis": h.crisis_days > 0,
            "home": [x for x in h.residents if w.vits[x].place == h.id], "residents": h.residents, "members": h.members, "conflict": info.get("conflict", ""), "days_of_cash": round(days, 1)}


def house(w, hid: str) -> dict:
    h, info = w.houses[hid], w.content.houses[hid]
    o = w.content.objects
    net = market.net_worth(w, h)
    accounts = [hid]
    flows: dict[str, float] = {}
    for k, x in w.ledger.totals.get(hid, {}).items():
        if k != "saldo inicial":
            flows[k] = cr(x)
    things = []
    for t in h.things:
        spec = o[t.type]
        life = spec.get("life_h")
        things.append({"id": t.id, "type": t.type, "name": spec["name"], "icon": spec["icon"], "quality": spec["quality"], "price": spec["price"], "broken": t.broken, "users": t.users, "note": spec.get("note", ""),
                       "wear": round(min(1.0, t.wear_h / life), 3) if life else None, "used_by": [x for x, b in h.beds.items() if b == t.id], "repair": spec.get("repair")})
    without = [x for x in h.residents if x not in h.beds]
    out = house_line(w, h)
    out.update({
        "quote": info.get("quote", ""), "quote_by": info.get("quote_by", ""), "biography": info.get("biography", ""), "public_history": info.get("public_history", ""), "everyday": info.get("everyday", ""),
        "wealth_origin": info.get("wealth_origin", ""), "assets_note": info.get("assets_note", ""), "behind": {"secret": info.get("private_secret", "")},
        "net": {k: cr(x) for k, x in net.items()}, "expected_cost": cr(h.expected_cost), "fee": cr(household.station_fee(w)), "pantry": round(h.pantry, 1), "pantry_goal": household.pantry_goal(h),
        "portions": h.portions, "dish": w.content.dishes[h.dish]["name"] if h.dish else "", "tidy": round(household.tidiness(h, w.time)), "noise": w.content.places[hid].get("noise", 0.5),
        "things": things, "no_bed": without, "debts": debts_view(w, accounts), "flows": dict(sorted(flows.items(), key=lambda kv: -kv[1])), "moves": movements(w, accounts, 40),
        "history": [{"day": d[0], "cash": cr(d[1]), "pantry": d[2], "debt": cr(d[3]), "purses": cr(d[4])} for d in h.history[-90:]],
        "tree": tree(w, h.members),
    })
    return out


def tree(w, members: list[str]) -> list[dict]:
    """Generations of a household: 0 is the oldest. Partners share a generation."""
    depth: dict[str, int] = {}

    def level(x: str) -> int:
        if x not in depth:
            depth[x] = 0
            inside = [p for p in w.vits[x].parents if p in members]
            depth[x] = 1 + max(level(p) for p in inside) if inside else 0
        return depth[x]
    for m in members:
        level(m)
    for a, b in w.couples:
        if a in depth and b in depth:
            depth[a] = depth[b] = max(depth[a], depth[b])
    return [{"id": m, "generation": depth[m], "parents": [p for p in w.vits[m].parents if p in members]} for m in sorted(members, key=lambda m: (depth[m], -w.vits[m].age))]


# -- the city ----------------------------------------------------------------------------------
def entry(w, e: dict) -> dict:
    return {"id": e["id"], "when": when(e["t"]), "kind": e["kind"], "section": SECTION.get(e["kind"], "cotidiano"), "text": e["text"], "vits": e["vits"], "place": e["place"],
            "place_name": w.content.places[e["place"]]["short"] if e["place"] else "", "weight": e["weight"], "scope": e["scope"], "tags": e["tags"], "detail": e.get("detail")}


def timeline(w, section: str = "", vit: str = "", house: str = "", before: int = 0, limit: int = 60, floor: float = 0.0, public: bool = False) -> dict:
    out, more = [], False
    members = set(w.houses[house].members) if house in w.houses else None
    for e in reversed(w.chronicle):
        if before and e["id"] >= before or e["weight"] < floor or public and e["scope"] != "city":
            continue
        if section and SECTION.get(e["kind"], "cotidiano") != section or vit and vit not in e["vits"] or members is not None and not members & set(e["vits"]):
            continue
        if len(out) == limit:
            more = True
            break
        out.append(entry(w, e))
    return {"entries": out, "more": more}


def threads(w) -> list[dict]:
    """Loose ends worth a look, each one read from the state. Nothing is announced that was not planned."""
    out, t = [], w.time
    for g in sorted(w.gatherings.values(), key=lambda g: g["start"]):
        if g["state"] in ("cancelado", "encerrado") or not t - 30 < g["start"] < t + clock.DAY or g["kind"] not in ("cena", "assembleia", "ritual"):
            continue
        seed = w.content.seeds.get(g["ref"]) if g["kind"] == "cena" else None
        out.append({"kind": g["kind"], "title": g["label"], "text": seed["logline"] if seed else f"{len(g['invited'])} pessoas pretendem ir.", "when": when(g["start"]), "place": g["place"],
                    "vits": seed["required"] if seed else g["invited"][:6], "rank": 3.0 if seed else 2.4 if g["kind"] == "assembleia" else 1.2})
    p = w.politics
    if p["state"] in ("campanha", "votacao"):
        left = p["vote_day"] - clock.day_of(t)
        if 0 <= left <= 3:
            text = "As urnas estão abertas." if p["state"] == "votacao" else "A cidade vota hoje." if left == 0 else "A cidade vota amanhã." if left == 1 else f"Faltam {left} dias para a cidade votar."
            out.append({"kind": "votacao", "title": "O futuro da estação", "text": text, "when": when(clock.at(p["vote_day"], 8)), "place": "lugar.estacao", "vits": [], "rank": 2.6 - 0.2 * left})
    for h in w.houses.values():
        due = [d for d in household.debts_of(w, h.id) if d["due"] < t + 2 * clock.DAY]
        if due:
            d = min(due, key=lambda d: d["due"])
            name = w.content.houses[h.id]["name"]
            out.append({"kind": "conta", "title": f"Conta na porta dos {name}", "text": f"{d['reason'][0].upper()}{d['reason'][1:]}: {cr(d['amount']):.2f} coroas".replace(".", ",", 1) + (", já vencida." if d["due"] < t else "."),
                        "when": when(d["due"]), "place": h.id, "vits": [], "house": h.id, "rank": 1.9 + 0.2 * (d["due"] < t)})
    for v in w.vits.values():
        needs = body.read(v, t, w.p)
        i = min((0, 1, 3), key=needs.__getitem__)  # only what the body cannot postpone
        if needs[i] < 14 and not v.asleep:
            out.append({"kind": "necessidade", "title": v.name, "text": URGENT[i], "when": when(t), "place": v.place, "vits": [v.id], "rank": 1.3 + (14 - needs[i]) / 20})
    wishes = sorted(((x["weight"], v.id, x) for v in w.vits.values() for x in v.wants[:2]), key=lambda x: (-x[0], x[1]))
    houses: set[str] = set()
    for weight, vid, x in wishes:
        if w.vits[vid].house in houses:
            continue
        houses.add(w.vits[vid].house)
        out.append({"kind": "desejo", "title": w.vits[vid].name, "text": x["text"], "when": None, "place": "", "vits": [vid], "rank": 0.6 + weight})
        if len(houses) == 3:
            break
    out.sort(key=lambda d: (-d["rank"], d["title"]))
    return out[:7]


def headline(w) -> dict | None:
    """The most important public news of the last day and a half, newest first when tied."""
    fresh = [e for e in w.chronicle if e["scope"] == "city" and e["t"] > w.time - 36 * 60 and e["weight"] >= 0.4]
    if not fresh:
        return None
    return entry(w, max(fresh, key=lambda e: (e["weight"] - 0.25 * (w.time - e["t"]) / clock.DAY, e["id"])))


def overview(w) -> dict:
    return {
        "clock": clock_view(w), "seed": w.seed, "mode": w.mode, "scenario": w.scenario, "autonomy": w.autonomy, "focus": w.focus, "strategy": w.strategy,
        "pending": pending(w), "alerts": [{**a, "when": when(a["t"])} for a in w.alerts[-6:]],
        "vits": [person(w, v) for v in w.vits.values()], "houses": [house_line(w, h) for h in w.houses.values()],
        "headline": headline(w), "threads": threads(w),
        "city": {"crack": round(w.city["crack"], 2), "repair": round(w.city["repair"], 4), "closed": w.city["closed"], "regime": w.politics.get("regime", "atual"), "vote": w.politics["state"], "vote_day": w.politics["vote_day"],
                 "result": w.politics["result"], "vitcoin": cr(w.market["price"])},
        "events": w.agenda.processed, "commands": len(w.commands),
    }


def pending(w) -> dict | None:
    if w.pending is None:
        return None
    p = dict(w.pending)
    p["when"] = when(p["t"])
    if p["kind"] == "cena":
        p["cast"] = [x for x in w.content.seeds[p["seed"]]["required"]]
    return p


def places(w) -> list[dict]:
    return [{"id": p["id"], "name": p["name"], "short": p["short"], "loc": p["loc"], "kind": p["kind"], "x": p["x"], "y": p["y"], "open": p.get("open"), "noise": p.get("noise")} for p in w.content.places.values()]


def station(w) -> dict:
    p, st, cal, city = w.politics, w.content.politics["station"], w.content.politics["calendar"], w.city
    adults = [v for v in w.vits.values() if v.politics]
    leaning = []
    for v in adults:
        best, margin = politics.favourite(w, v)
        leaning.append({"id": v.id, "option": best, "margin": round(margin, 3), "voted": v.voted, "engagement": round(v.politics["engagement"], 2)})
    ballots = [r for r in w.result_history]
    return {
        "state": p["state"], "round": p["round"], "vote_day": p["vote_day"], "vote_hours": [cal["vote_open"], cal["vote_close"]], "result": p["result"], "votes": p["votes"], "turnout": p["turnout"], "eligible": p["eligible"], "regime": p["regime"], "fee": p["fee"], "stall_rent": p["stall_rent"],
        "options": [{"id": o, "name": w.content.options[o]["name"], "text": w.content.options[o]["text"]} for o in politics.OPTIONS],
        "polls": [{"day": x[0], **dict(zip(politics.OPTIONS, x[1:]))} for x in p["polls"]], "leaning": sorted(leaning, key=lambda d: (-d["margin"], d["id"])),
        "assemblies": [{"when": when(a["t"]), "present": a["present"], "speakers": a["speakers"], "split": a["split"], "revealed": [w.fact(f).get("title", f) for f in a["revealed"]]} for a in p["assemblies"]],
        "history": [{**r, "when": when(r["t"])} for r in ballots],
        "crack": round(city["crack"], 3), "crack_start": st["crack_mm"], "closing": st["closing_mm"], "growth": st["growth_mm_day"], "repair": city["repair"], "closed": city["closed"], "hours": round(city["hours"], 1),
        "fund": cr(w.ledger.balance("inst.fundo")), "station_cash": cr(w.ledger.balance("inst.estacao")), "repair_cost": st["repair_cost"],
        "facts": [{"id": f, "title": w.fact(f).get("title", ""), "text": w.fact(f)["text"], "when": when(t)} for f, t in sorted(w.public.items(), key=lambda kv: kv[1])],
        "spent": cr(-sum(w.ledger.totals.get(a, {}).get("obra da ala norte", 0) for a in ("inst.fundo", "inst.estacao", "inst.varela"))),
        "communities": [{"id": i["id"], "name": i["name"], "creed": i["creed"], "rite": i["rite"], "place": i["place"], "secular": i["secular"], "cash": cr(w.ledger.balance(i["id"])),
                         "members": [v.id for v in w.vits.values() if v.faith["community"] == i["id"]]} for i in w.content.institutions.values() if i["kind"] == "comunidade"],
        "institutions": [{"id": i["id"], "name": i["name"], "kind": i["kind"], "cash": cr(w.ledger.balance(i["id"])), "start": i["cash"], "decides": i["decides"]} for i in w.content.institutions.values() if i["kind"] != "comunidade"],
        "market": {"price": cr(w.market["price"]), "history": [cr(x) for x in w.market["history"]], "food": round(w.market["food"], 3)},
    }


def seeds(w) -> list[dict]:
    """The story base: what can happen, what already happened and what is written but not programmed yet."""
    out = []
    for s in w.content.seeds.values():
        st = w.scenes.get(s["id"])
        item = {"id": s["id"], "title": s["title"], "logline": s["logline"], "status": s["status"], "houses": s["houses"], "place": s.get("place", ""), "state": st["state"] if st else "", "runs": st["runs"] if st else 0,
                "misses": st["misses"] if st else 0, "log": [], "stages": []}
        for stage in s.get("stage", ()):
            item["stages"].append({"id": stage["id"], "actor": stage["actor"], "prompt": stage["prompt"], "choices": [{"id": c["id"], "label": c["label"], "cost": c["cost"]} for c in stage["choice"]]})
        if st:
            item["ready"] = rules.holds(w, s["when"])
            for x in st["log"]:
                stage = next(y for y in s["stage"] if y["id"] == x["stage"])
                c = next(y for y in stage["choice"] if y["id"] == x["choice"])
                item["log"].append({"when": when(x["t"]), "vit": x["vit"], "by": x["by"], "label": c["label"], "outcome": c["outcome"]})
        out.append(item)
    return out


def decisions(w, vid: str) -> list[dict]:
    """Recorded decisions, newest first, exactly as they were scored at the time."""
    out = []
    for e in reversed(w.vits[vid].log):
        d = {**e, "when": when(e["t"])}
        if e["kind"] == "resposta":  # what someone else proposed, and the yes or no this person gave
            d["label"] = w.content.actions[e["act"]].label.replace("{alvo}", w.vits[vid].name)
            d["why"] = [{"label": V.pt(k), "v": x} for k, x in e["why"]]
        out.append(d)
    return out


# -- laboratory --------------------------------------------------------------------------------
def laboratory(w) -> dict:
    c = w.content
    return {
        "features": [{"id": k, "text": text, "on": w.on[k], "forced": k in w.switches} for k, text in FEATURES.items()], "strategy": w.strategy, "seed": w.seed, "mode": w.mode, "scenario": w.scenario,
        "params": [{"id": k, "name": m["name"], "group": m["group"], "value": clean(getattr(w.p, k), 6), "default": m["value"], "range": m["range"], "unit": m["unit"], "meaning": m["meaning"], "evidence": m.get("evidence", "hipotético")} for k, m in c.param_meta.items()],
        "distributions": [distribution(c, k) for k in c.registry.entries], "commands": [{**x, "when": when(x["t"])} for x in w.commands[-40:]],
        "content": c.hash, "events": w.agenda.processed, "ledger": {"entries": w.ledger.entries, "external": {account_name(w, k): cr(-x) for k, x in w.ledger.external().items()}, "problems": w.ledger.problems()},
        "days": w.stats.get("days", [])[-120:],
    }


def distribution(c, name: str) -> dict:
    """Documentation of one random variable plus quantiles read from the law itself (not from samples)."""
    e = c.registry.entries[name]
    out = {k: e.get(k) for k in ("id", "meaning", "family", "params", "units", "bounds", "correlations", "update", "evidence", "effect")}
    try:
        law = c.registry[name]
        out["quantiles"] = [round(float(law.ppf(q)), 4) for q in (0.01, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99)]
    except Exception:  # a vector law (categorical) has no scalar quantiles
        out["quantiles"] = None
    return out
