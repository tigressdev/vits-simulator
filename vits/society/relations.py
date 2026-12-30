"""Directed bonds, kinship, compatibility and romantic agreements.

A -> B and B -> A are different lists of seven numbers. Attraction, desire (an urge),
opportunity (being able to meet), consent (the other person's own decision), commitment (an
agreement) and violation are separate steps handled in separate places.
"""
from __future__ import annotations

from ..vocab import (AFFECTION, ATTRACTION, FAMILIARITY, RELATION, RESENTMENT, TRUST, clamp)
from ..psychology import emotions
from ..psychology.memory import learn, remember

SIGNED = (True, True, False, False, False, False, False)  # affection and trust go from -1 to 1


def kinship(w, a: str, b: str) -> str:
    """'self', 'parent', 'child', 'sibling', 'spouse', 'near' (up to cousins) or ''."""
    key = (a, b)
    known = w.kin.get(key)
    if known is not None:
        return known
    va, vb = w.vits[a], w.vits[b]

    def ancestors(x, depth=3):
        out, layer = {x: 0}, [x]
        for d in range(1, depth + 1):
            layer = [p for y in layer for p in (w.vits[y].parents if y in w.vits else ())]
            for p in layer:
                out.setdefault(p, d)
        return out

    if a == b:
        kind = "self"
    elif b in va.parents:
        kind = "parent"
    elif a in vb.parents:
        kind = "child"
    elif set(va.parents) & set(vb.parents):
        kind = "sibling"
    elif [a, b] in w.couples or [b, a] in w.couples or any({a, b} == {g["a"], g["b"]} and g["kind"] == "exclusivo" for g in w.agreements):
        kind = "spouse"
    elif set(ancestors(a)) & set(ancestors(b)) or va.house == vb.house:
        kind = "near"
    else:
        kind = ""
    if kind != "spouse":  # agreements can end, blood does not
        w.kin[key] = kind
    return kind


def can_romance(w, a, b) -> bool:
    """Adults only, not relatives, no large age gap for the very young."""
    if not (a.adult and b.adult) or a.id == b.id:
        return False
    gap = abs(a.age - b.age)
    if w.story is not None:
        from ..story import hooks
        if hooks.blood(w, a.id, b.id):
            return False
        if gap > 16 and hooks.allowed_gap(w, a, b) or w.p.adult_ages >= 0.5:  # V0.4: between adults the difference weighs, it does not forbid
            gap = 0
    if gap > 16 or (min(a.age, b.age) < 21 and gap > 6):
        return False
    kind = kinship(w, a.id, b.id)
    return kind in ("", "spouse")


def compatibility(w, a: str, b: str) -> float:
    """Symmetric fit between two temperaments and world views, -1..1. Cached."""
    key = (a, b) if a < b else (b, a)
    if w.story is not None and w.p.echo_exact >= 0.5:      # V0.4: somebody may join another community along the way
        return _fit(w, key, (*key, w.vits[key[0]].faith["community"], w.vits[key[1]].faith["community"]))
    return _fit(w, key, key)


def _fit(w, key, slot) -> float:
    c = w.compat.get(slot)
    if c is None:
        x, y = w.vits[key[0]], w.vits[key[1]]
        tx, ty = x.traits0, y.traits0
        c = 0.55 * (tx[3] + ty[3] - 1.0) - 0.45 * abs(tx[0] - ty[0]) - 0.25 * abs(tx[2] - ty[2]) - 0.35 * max(0.0, tx[8] + ty[8] - 1.2)
        shared = sum(min(p, q) for p, q in zip(x.drives0, y.drives0)) / max(1e-9, min(sum(x.drives0), sum(y.drives0)))
        c += 0.9 * (shared - 0.55)
        if x.politics and y.politics:
            far = sum(abs(x.politics[k] - y.politics[k]) for k in ("property", "distribution", "regime", "culture")) / 8
            closed = 1.0 - 0.5 * (x.politics["openness"] + y.politics["openness"])
            c -= 0.7 * far * closed
        if x.faith["community"] != y.faith["community"]:
            # distance between communities only matters through intolerance, whatever their names are
            c -= 0.25 * (1.0 - 0.5 * (x.faith["tolerance"] + y.faith["tolerance"]))
        c = w.compat[slot] = clamp(c + 0.18 + 0.30 * (w.rng.fixed("afinidade", *key) - 0.5), -1.0, 1.0)
    return c


def chemistry(w, a: str, b: str) -> float:
    """Spontaneous attraction of a towards b. Directed: b towards a is another draw."""
    return w.content.registry["social.quimica"].ppf(w.rng.fixed("quimica", a, b))


def change(w, a, b: str, deltas, scale: float) -> list[tuple[str, float]]:
    """Move a's view of b. Gains shrink near the ceiling, losses near the floor."""
    r = a.bond(b)
    full = w.on["relations"]
    top = 1.0  # what a scar still allows somebody to trust
    if w.story is not None:
        from ..story import hooks
        from ..story.state import ceiling
        top = ceiling(w, a.id, b)
    out = []
    for i, x in deltas:
        if not full and i not in (AFFECTION, FAMILIARITY):
            continue
        if i == ATTRACTION and x > 0 and w.story is not None and not hooks.drawn(w, a, w.vits[b]):
            continue
        d = x * scale
        if d < 0 and i <= TRUST and w.story is not None:  # a shared life absorbs part of a bad day
            d *= 1.0 - (0.65 if i == AFFECTION else 0.35) * hooks.root(w, a.id, b)
        lo = -1.0 if SIGNED[i] else 0.0
        room = (1.0 - r[i]) if d > 0 else (r[i] - lo)
        new = clamp(r[i] + d * min(1.0, room), lo, 1.0)
        if i == TRUST and d > 0 and new > top:
            new = max(r[i], top)
        if abs(new - r[i]) >= 5e-4:
            out.append((RELATION[i], round(new - r[i], 4)))
        r[i] = new
    return out


def touch(w, a, b: str) -> None:
    """Remember when a last dealt with b (drives habituation and slow drift)."""
    m = a.met.get(b)
    if m is None:
        a.met[b] = [w.time, 1]
    else:
        m[0], m[1] = w.time, m[1] + 1


def _drawn(w, v, o) -> bool:
    from ..story import hooks
    return hooks.drawn(w, v, o)


def drift(w, v) -> None:
    """Once a day: resentment cools, unattended familiarity fades, chemistry grows with contact."""
    if not w.on["relations"]:
        return
    for other in sorted(v.rel):
        r = v.rel[other]
        r[RESENTMENT] *= 0.982 + 0.012 * v.traits[4]
        last = v.met.get(other)
        days = (w.time - last[0]) / 1440 if last else 30.0
        if days > 7 and other not in w.houses[v.home].residents:
            r[FAMILIARITY] *= 0.996
        if r[ATTRACTION] > 0 or r[FAMILIARITY] > 0.35:
            o = w.vits[other]
            if can_romance(w, v, o) and (w.story is None or _drawn(w, v, o)):
                goal = max(r[ATTRACTION] * (1.0 - 0.4 * r[RESENTMENT]), chemistry(w, v.id, other) * (0.4 + 0.6 * r[FAMILIARITY]) * (0.5 + 0.5 * max(0.0, r[AFFECTION])))
                r[ATTRACTION] += 0.05 * (goal - r[ATTRACTION])


# -- agreements -----------------------------------------------------------------------------
LABELS = {"exclusivo": "compromisso exclusivo", "aberto": "acordo aberto", "sem_rotulo": "acordo sem rótulo"}


def agreement(w, a: str, b: str | None = None) -> dict | None:
    for g in w.agreements:
        if a in (g["a"], g["b"]) and (b is None or b in (g["a"], g["b"])):
            return g
    return None


def partner(w, a: str) -> str:
    g = agreement(w, a)
    return "" if g is None else (g["b"] if g["a"] == a else g["a"])


def agree(w, a: str, b: str, kind: str) -> dict:
    for g in [x for x in w.agreements if {a, b} & {x["a"], x["b"]}]:
        w.agreements.remove(g)
    g = {"a": a, "b": b, "kind": kind, "since": w.time}
    w.agreements.append(g)
    names = w.vits[a].name, w.vits[b].name
    w.tell("acordo", w.content.templates["news"]["acordo"].format(nome=names[0], alvo=names[1], tipo=LABELS[kind]), [a, b], weight=0.7, tags=["amor"])
    return g


def breaches(w, v, other: str) -> str:
    """Name of the partner betrayed if ``v`` gets romantic with ``other``; '' when nothing is broken."""
    g = agreement(w, v.id)
    if g is None or other in (g["a"], g["b"]) or g["kind"] != "exclusivo":
        return ""
    return partner(w, v.id)


def record_breach(w, v, other: str, witnesses) -> None:
    """An agreement was broken. Only the two and whoever saw it know; it can travel as gossip."""
    hurt = breaches(w, v, other)
    if not hurt or w.story is not None:  # the relationship layer keeps its own record of facts and witnesses
        return
    fid = f"fato.d{w.new_id()}"
    w.facts[fid] = {"id": fid, "title": "Um acordo quebrado", "secrecy": 0.7, "about": [v.id, other],
                    "text": f"{v.name} teve um encontro romântico com {w.vits[other].name}, apesar do compromisso com {w.vits[hurt].name}.",
                    "harm": {v.id: 0.6, hurt: 0.7}, "known_by": [], "breach": [v.id, other, hurt]}
    for who in {v.id, other} | {x.id for x in witnesses}:
        learn(w, w.vits[who], fid, 1.0, "testemunha" if who not in (v.id, other) else "origem")
    v.stats["breaches"] = v.stats.get("breaches", 0) + 1
    if any(x.id == hurt for x in witnesses):
        discover_breach(w, w.vits[hurt], fid)


def discover_breach(w, hurt, fid: str) -> None:
    fact = w.fact(fid)
    who, other, _ = fact["breach"]
    if hurt.id != fact["breach"][2]:
        return
    change(w, hurt, who, ((TRUST, -1.0), (RESENTMENT, 1.0), (AFFECTION, -0.5)), 0.42)
    change(w, hurt, other, ((RESENTMENT, 1.0), (TRUST, -0.6)), 0.25)
    emotions.feel(w, hurt, {"jealousy": 0.7, "rejection": 0.5, "stress": 0.4, "satisfaction": -0.4})
    remember(w, hurt, w.content.templates["memory"]["traicao"]["bad"][0].format(alvo=w.vits[who].name), -0.95, 0.95, [who, other], ["traicao", "amor"], "traicao")
    r = hurt.rel_to(who)
    if r[TRUST] < 0.1 or r[RESENTMENT] > 0.55:
        g = agreement(w, hurt.id, who)
        if g:
            w.agreements.remove(g)
            w.tell("rompimento", w.content.templates["news"]["rompimento"].format(nome=hurt.name, alvo=w.vits[who].name), [hurt.id, who], weight=0.85, tags=["amor"])
