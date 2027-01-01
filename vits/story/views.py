"""One fact, several memories (V0.4, experimental, off by default).

A *deed* is what happened: who did what, with whom, when, where, who saw, whether both agreed. It is
written once and never touched again; a checksum proves it. A *view* is an ordinary memory of
``psychology.memory`` that points at a deed and adds the role of whoever remembers and what they
read in it. Two people may read the same evening in opposite ways and both are honest.

A view may change later, when the relation changed: the old reading is kept, the deed is not touched.
A deed that others were not meant to see is closed: nobody hears about it from here. Authored
memories never have a deed, so nothing the author reserved can travel by this road.

    w.story["deed"][id] = {t, act, place, who: [agent, other], seen, agreed, closed, sum}
    memory += {deed, role, read, of, past}
"""
from __future__ import annotations

import hashlib
import json
import math

from .. import vocab as V
from ..simulation.clock import DAY
from . import echo, terms as T
from .state import feel, log

KEEP = 500
ROLES = ("agiu", "recebeu", "viu", "ouviu")
#: reading -> (what it adds to the good side, to the bad side)
READS = {"acolhimento": (0.14, -0.05), "gratidao": (0.12, 0.0), "conquista": (0.12, 0.03), "obrigacao": (-0.05, 0.15), "disputa": (-0.04, 0.17), "distancia": (-0.12, 0.05), "simples": (0.0, 0.0)}
READ_PT = {"acolhimento": "um gesto de carinho", "gratidao": "algo a agradecer", "conquista": "uma vitória pessoal", "obrigacao": "uma cobrança", "disputa": "uma disputa", "distancia": "uma hora sem importância", "simples": "o que aconteceu"}


def on(w) -> bool:
    return w.story is not None and w.p.private_memory >= 0.5


def _sum(d: dict) -> str:
    return hashlib.sha256(json.dumps({k: d[k] for k in ("t", "act", "place", "who", "seen", "agreed", "closed")}, sort_keys=True).encode()).hexdigest()[:12]


def deed(w, act: str, place: str, a: str, b: str, seen, agreed: bool, closed: bool, event: int = 0) -> int:
    """Write down what happened. Nothing in the engine changes it afterwards."""
    d = {"t": w.time, "act": act, "place": place, "who": [a, b], "seen": sorted(seen), "agreed": agreed, "closed": closed, "event": event}
    d["sum"] = _sum(d)
    did = w.new_id()
    book = w.story.setdefault("deed", {})
    book[str(did)] = d
    if len(book) > KEEP + 100:
        used = {str(m["deed"]) for v in w.vits.values() for m in v.memories if "deed" in m}
        for k in [k for k in book if k not in used][:len(book) - KEEP]:
            del book[k]
    return did


def lean(w, v, o: str, role: str) -> dict[str, float]:
    """How inclined somebody is to each reading, from who they are and from what they feel about the other."""
    r, d, t = v.rel_to(o), v.drives, v.traits
    x = w.vits[o]
    peers = 1.0 - min(1.0, abs(v.age - x.age) / 40)
    same = 0.35 if v.house == x.house else 0.0
    out = {"acolhimento": 1.0 * max(0.0, r[V.AFFECTION]) + 0.6 * max(0.0, r[V.TRUST]) + 0.3 * t[3],
           "gratidao": (0.7 if role == "recebeu" else 0.1) * (0.4 + t[3]) * (0.5 + max(0.0, r[V.AFFECTION])),
           "conquista": 0.9 * d[2] * (0.4 + r[V.ATTRACTION]) * (1.0 if role == "agiu" else 0.6),
           "obrigacao": 0.8 * d[4] * (0.3 + r[V.RESENTMENT] + max(0.0, -r[V.TRUST])) * (1.2 if role == "recebeu" else 0.7),
           "disputa": 1.1 * d[2] * (0.25 + r[V.RESENTMENT] + 0.5 * r[V.ADMIRATION]) * (0.4 + peers * 0.4 + same),
           "distancia": 0.5 * (1.0 - r[V.FAMILIARITY]) * (1.0 - max(0.0, r[V.AFFECTION])), "simples": 0.55}
    return out


def read(w, v, o: str, role: str, pos: float, neg: float) -> tuple[str, float, float]:
    """The reading of somebody who was there, and both sides after it."""
    pull = lean(w, v, o, role)
    names = list(READS)
    raw = [math.exp(3.0 * pull[k]) for k in names]
    u = w.rng.uniform("leitura", v.id) * sum(raw)
    pick = names[-1]
    for k, z in zip(names, raw):
        u -= z
        if u < 0:
            pick = k
            break
    a, b = READS[pick]
    s = w.p.view_spread
    return pick, min(1.0, max(0.0, pos + s * a)), min(1.0, max(0.0, neg + s * b))


def attach(w, v, m: dict | None, did: int, role: str, reading: str, of: dict) -> None:
    if m is not None:
        r = v.rel_to(m["about"][0]) if m["about"] else None
        m.update(deed=did, role=role, read=reading, of=of, mood=round(r[V.AFFECTION] - r[V.RESENTMENT], 3) if r else 0.0)


def witnesses(w, v, x, did: int, d_closed: bool, seen: list, text: str, q: dict) -> None:
    """Up to two adults who were there keep a small memory. It is about whoever acted; the other is only named."""
    if d_closed:
        return
    pool = [o for o in seen if o.adult and o.id not in (v.id, x.id)]
    for o in sorted(pool, key=lambda z: (-z.rel_to(v.id)[V.FAMILIARITY] - z.rel_to(x.id)[V.FAMILIARITY], z.id))[:2]:
        close = max(o.rel_to(v.id)[V.FAMILIARITY], o.rel_to(x.id)[V.FAMILIARITY])
        if w.rng.uniform("reparou", o.id) > 0.25 + 0.35 * close:
            continue
        tone = 0.5 * (q[v.id] + q[x.id])
        name, pos, neg = read(w, o, v.id, "viu", max(0.0, 0.35 * tone), max(0.0, -0.45 * tone))
        m = echo.keep(w, o, text, pos, neg, 0.30 + 0.15 * abs(tone), (v.id, x.id), (), "", "", "viu", (), source="testemunhada", event=None)
        attach(w, o, m, did, "viu", name, {v.id: {"role": "actor"}, x.id: {"role": "mentioned"}})


def tell(w, v, x) -> dict | None:
    """v tells x about something v lived or saw. x keeps a version of their own, worth less and marked as heard."""
    if not (on(w) and v.adult and x.adult):
        return None
    pool = [m for m in v.memories if "deed" in m and m.get("role") in ("agiu", "recebeu", "viu") and x.id not in m["about"] and w.time - m["t"] < 20 * DAY and x.id not in m.get("told", ())
            and not w.story["deed"].get(str(m["deed"]), {"closed": True})["closed"] and x.id not in w.story["deed"][str(m["deed"])]["who"]]
    if not pool:
        return None
    m = max(pool, key=lambda z: (z["imp"], z["id"]))
    m.setdefault("told", []).append(x.id)
    trust = max(0.0, x.rel_to(v.id)[V.TRUST])
    of = {o: {"role": "actor" if i == 0 else "mentioned"} for i, o in enumerate(m["about"])}
    got = echo.keep(w, x, f"{v.name} me contou: {m['text'][0].lower()}{m['text'][1:]}", 0.6 * m["pos"], 0.6 * m["neg"], 0.6 * m["imp"], m["about"], (), "", "", "ouviu", (), confidence=round(0.35 + 0.35 * trust, 3), source="contada")
    attach(w, x, got, m["deed"], "ouviu", m["read"], of)
    return got


def daily(w) -> None:
    """Now and then somebody looks at an old scene with other eyes. Only the memory moves."""
    if not on(w) or w.time // DAY % 5:
        return
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if not v.adult or w.rng.uniform("releitura", vid) > 0.25:
            continue
        best, gap = None, 0.25
        for m in v.memories:
            if "deed" in m and m["about"] and len(m.get("past", ())) < 4:
                r = v.rel_to(m["about"][0])
                z = r[V.AFFECTION] - r[V.RESENTMENT] - m["mood"]
                if abs(z) > gap:
                    best, gap = m, abs(z)
        if best is None:
            continue
        r = v.rel_to(best["about"][0])
        now = r[V.AFFECTION] - r[V.RESENTMENT]
        z = max(-0.5, min(0.5, now - best["mood"]))
        best.setdefault("past", []).append([w.time, best["pos"], best["neg"], best["read"]])
        best["pos"] = round(min(1.0, max(0.0, best["pos"] + 0.35 * z)), 3)
        best["neg"] = round(min(1.0, max(0.0, best["neg"] - 0.35 * z)), 3)
        best["val"] = round(max(-1.0, min(1.0, best["pos"] - best["neg"])), 3)
        best["read"], best["mood"] = "acolhimento" if z > 0 else "disputa" if v.drives[2] > 0.5 else "obrigacao", round(now, 3)
        v._cache.recall = None
        for k in [k for k in w.echoes if k[0] == vid]:
            del w.echoes[k]
        log(w, "releitura", [vid, best["about"][0]], "a relação mudou desde então", deed=best["deed"], read=best["read"])


def contrast(w, did) -> dict[str, dict]:
    """Every version of one deed: who remembers it, in which role, what they read in it."""
    return {v.id: {"papel": m["role"], "leitura": READ_PT[m["read"]], "bom": m["pos"], "ruim": m["neg"], "origem": m["src"], "certeza": m["conf"], "texto": m["text"], "mudou": len(m.get("past", ()))}
            for v in w.vits.values() for m in v.memories if m.get("deed") == int(did)}


def problems(w) -> list[str]:
    out, book = [], w.story.get("deed", {})
    for k, d in book.items():
        if d["sum"] != _sum(d):
            out.append(f"fato {k}: foi alterado depois de escrito")
    for v in w.vits.values():
        for m in v.memories:
            if "deed" not in m:
                continue
            d = book.get(str(m["deed"]))
            if d is None:
                out.append(f"{v.id}: lembrança de um fato que não existe")
            elif m["role"] in ("agiu", "recebeu") and v.id != d["who"][0 if m["role"] == "agiu" else 1]:
                out.append(f"{v.id}: papel errado no fato {m['deed']}")
            elif d["closed"] and v.id not in d["who"]:
                out.append(f"{v.id}: soube de um fato reservado por esta via")
    return out


__all__ = ["on", "deed", "read", "attach", "witnesses", "tell", "daily", "contrast", "problems", "feel", "T"]
