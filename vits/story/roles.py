"""Who is who inside a memory (V0.3.1, experimental, off by default).

A memory has an ``about`` list. In V0.3 everybody on it receives the whole weight of the memory, so
"Rosa brought me soup when my father forgot my birthday" is a warm memory of the father. A role
says what somebody is doing there; naming a person is not an opinion about that person.

Roles are read from content (``memories/v031_papeis.toml``) by owner and first words. Saved worlds do
not change: the same memory, read with or without roles.
"""
from __future__ import annotations

# how much of the memory speaks about the person in that role
WEIGHT = {"actor": 1.0, "responsible": 1.0, "advisor": 1.0, "target_of_emotion": 1.0, "recipient": 0.5, "beneficiary": 0.4, "witness": 0.15, "mentioned": 0.0}
HEAD = 24


def on(w) -> bool:
    return w.story is not None and w.p.memory_roles >= 0.5


def key(who: str, text: str) -> tuple[str, str]:
    return who, text[:HEAD]


def of(w, v, m: dict, who: str) -> dict | None:
    """Written role of somebody in a memory of v, or None: then the whole memory is about them."""
    if len(m["about"]) < 2:
        return None
    if "of" in m:                               # memories of V0.4 carry the roles of the deed they point at
        return m["of"].get(who)
    k = w.content.story.roles.get(key(v.id, m["text"]))
    return k["of"].get(who) if k else None


def share(w, v, m: dict, who: str) -> tuple[float, float, float]:
    """(weight, good side, bad side) of a memory as an opinion about one person."""
    from .echo import sides
    a, b = sides(m)
    x = of(w, v, m, who) if on(w) else None
    if x is None:
        return 1.0, a, b
    return WEIGHT[x["role"]], x.get("pos", a), x.get("neg", b)


def inspect(c) -> list[str]:
    from .overlay import gather, sources
    outside = {x["id"] for x in gather(sources()[0], "external", "scenarios")}   # visitors exist only in some scenarios
    bad = []
    for (who, head), k in c.story.roles.items():
        if who not in c.vits:
            bad.append(f"papéis: pessoa desconhecida {who}")
        for o, x in k["of"].items():
            if o not in c.vits and o not in outside:
                bad.append(f"papéis de {who}: pessoa desconhecida {o}")
            if x["role"] not in WEIGHT:
                bad.append(f"papéis de {who} em '{head}': papel desconhecido {x['role']}")
    return bad
