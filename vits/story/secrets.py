"""Truth, knowledge, belief, suspicion and rumour, kept apart.

* A *fact* has a truth value that nothing said about it can change.
* *Knowing* belongs to a person: a certainty, a way of having learned and a source.
* Hearsay has a ceiling (``rumour_ceiling``): repeating a story never turns it into knowledge.
* A story may change on the way. The changed version is stored as a version, or as a new claim
  that is false, and it spreads by the same rules as the true one.
* Decisions only read what the person deciding knows or believes. ``doubt`` and ``certainty``
  are the only doors, and both ask for the name of who is asking.

Nobody under 16 is told about adult relationships.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..psychology import emotions
from ..simulation.clock import DAY
from . import bonds, echo, terms as T
from .state import count, log, mate, other, tie

SURE = frozenset(("viveu", "testemunhou", "prova", "confissao", "origem"))
HEARSAY = frozenset(("contaram", "boato"))
LEVEL_P = {T.KNOWS: 1.0, T.BELIEVES: 0.72, T.SUSPECTS: 0.36, T.UNAWARE: 0.0}
INNOCENT = 16           # nobody younger hears about adult relationships
CLUE_DAYS = 24
GUILTY = ("caso", "romance")


def short(vid: str) -> str:
    return vid.split(".")[-1]


# -- facts ---------------------------------------------------------------------------------------------------
def fact(w, fid: str) -> dict:
    f = w.story["fact"].get(fid)
    if f is not None:
        return f
    return w.content.story.facts[fid]


def kind(f: dict) -> str:
    return f.get("kind", "")


def is_true(f: dict) -> bool:
    return f.get("true", True)


def saying(w, fid: str, version: int = 0) -> str:
    """The sentence people actually pronounce when they pass it on."""
    f = fact(w, fid)
    v = versions(w, fid)
    return v[version]["text"] if version < len(v) else f.get("short", f["title"])


def versions(w, fid: str) -> list[dict]:
    store = w.story["told"]
    if fid not in store:
        store[fid] = [{"text": fact(w, fid).get("short", fact(w, fid)["title"]), "exact": True, "by": ""}]
    return store[fid]


def open_facts(w) -> None:
    """Who knows, believes or suspects what on the first morning."""
    s = w.content.story
    for fid in sorted(s.facts):
        f = s.facts[fid]
        if fid in w.content.facts:
            continue  # facts of version 0.2 keep their own mechanism (v.knows); here they are only registered
        for group, level in (("known_by", T.KNOWS), ("believed_by", T.BELIEVES), ("suspected_by", T.SUSPECTS)):
            for k in f.get(group, ()):
                if k["vit"] in w.vits:
                    _write(w, k["vit"], fid, k.get("p", LEVEL_P[level]), k.get("how", "origem"), k.get("from", ""), bool(k.get("settled", True)))
    for k in s.know:
        if k["vit"] in w.vits:
            p = k.get("p", LEVEL_P[k.get("level", T.KNOWS)])
            if p <= 0:
                w.story["know"][k["vit"]].pop(k["fact"], None)
            else:
                _write(w, k["vit"], k["fact"], p, k["how"], k.get("from", ""), bool(k.get("settled", True)))
    for c in s.clues:
        drop_clue(w, c["fact"], c["what"], c["place"], c["strength"], c.get("holder", ""), c["text"], days=c.get("days", 100000), only=c.get("only", ()))


def _write(w, vid: str, fid: str, p: float, how: str, source: str, settled: bool) -> None:
    w.story["know"][vid][fid] = {"p": p, "how": how, "from": source, "t": w.time, "v": 0, "told": [], "settled": settled, "denied": 0}


def certainty(w, vid: str, fid: str) -> float:
    k = w.story["know"][vid].get(fid)
    return k["p"] if k else 0.0


def level(k: dict | None) -> str:
    """Name of a state of mind. Only direct ways of learning can be called knowledge."""
    if k is None or k["p"] < 0.12:
        return T.UNAWARE
    if k["p"] < 0.55:
        return T.SUSPECTS
    return T.KNOWS if k["how"] in SURE and k["p"] >= 0.85 else T.BELIEVES


def doubt(w, x: str, about: str) -> float:
    """How much x suspects that ``about`` hides somebody. Reads only the mind of x."""
    best = 0.0
    for fid, k in w.story["know"][x].items():
        if k["settled"] or k["p"] <= best:
            continue
        f = fact(w, fid)
        if kind(f) in GUILTY and about in f["pair"] and x not in f["pair"]:
            best = k["p"]
    return best


def suspected(w, x: str, about: str) -> str:
    """The unsolved doubt of x about somebody that weighs most, as a fact id."""
    pool = [(k["p"], fid) for fid, k in w.story["know"][x].items() if not k["settled"] and k["p"] >= 0.15 and kind(fact(w, fid)) in GUILTY and about in fact(w, fid)["pair"] and x not in fact(w, fid)["pair"]]
    return max(pool)[1] if pool else ""


def rival(w, x: str, about: str) -> str:
    """Whom x believes to be the other person in the life of ``about``."""
    fid = suspected(w, x, about)
    return next((p for p in fact(w, fid)["pair"] if p != about), "") if fid else ""


# -- learning ----------------------------------------------------------------------------------------------------
def learn(w, vid: str, fid: str, push: float, how: str, source: str = "", cause: str = "", version: int = 0, quiet: bool = False) -> bool:
    """Certainty grows by ``push`` of what was missing. Returns True when a threshold was crossed."""
    f, v = fact(w, fid), w.vits[vid]
    if v.age < INNOCENT and f.get("adult", kind(f) in GUILTY):
        return False
    mind = w.story["know"][vid]
    k = mind.get(fid)
    before, had = level(k), k["p"] if k else 0.0
    p = 1.0 - (1.0 - had) * (1.0 - min(1.0, push))
    if how in HEARSAY:
        p = max(had, min(p, w.p.rumour_ceiling))
    elif how in ("indicio", "deduziu"):
        p = max(had, min(p, 0.82))
    if k is None:
        k = mind[fid] = {"p": p, "how": how, "from": source, "t": w.time, "v": version, "told": [], "settled": False, "denied": 0}
    else:
        k["p"] = p
        if how in SURE or k["how"] not in SURE and p > had:
            k["how"], k["from"] = how, source or k["from"]
    after = level(k)
    if after == before:
        return False
    rank = (T.UNAWARE, T.SUSPECTS, T.BELIEVES, T.KNOWS)
    if rank.index(after) < rank.index(before):
        return False
    if not quiet:
        log(w, "soube", [vid], cause or how, fid=fid, level=after, how=how, src=source, p=round(p, 2), true=is_true(f))
    if after in (T.BELIEVES, T.KNOWS) and before in (T.UNAWARE, T.SUSPECTS):
        react(w, vid, fid, how, source)
    elif after == T.SUSPECTS:
        _uneasy(w, vid, fid)
    elif after == T.KNOWS and k["denied"]:  # the lie weighs as much as what it was hiding
        for u in f.get("pair", ()):
            if u != vid:
                bonds.wound(w, vid, u, 0.12 * k["denied"])
    return True


def _uneasy(w, vid: str, fid: str) -> None:
    f, v = fact(w, fid), w.vits[vid]
    if kind(f) in GUILTY:
        for u in f["pair"]:
            if u == mate(w, vid) or tie(w, vid, u):
                from .state import ensure
                x = ensure(w, vid, u)
                x[T.JEALOUSY] += 0.30 * (0.5 + 0.7 * v.traits[4]) * (1 - x[T.JEALOUSY])
                emotions.feel(w, v, {"jealousy": 0.25, "stress": 0.12})


def react(w, vid: str, fid: str, how: str, source: str) -> None:
    """What believing it does to the person: bonds, scar, mood, a memory, and the climate at home."""
    from . import couples
    f, v = fact(w, fid), w.vits[vid]
    harm = f.get("hurts", {}).get(vid, 0.0)
    guilty = [u for u in f.get("pair", f.get("blame", ())) if u != vid and u in w.vits]
    if w.p.carry_layer >= 0.5:
        from . import carry
        for u in guilty:                         # what it did to somebody else, seen by whoever admired u
            others = {o: z for o, z in f.get("hurts", {}).items() if o not in (vid, u) and o in w.vits}
            if others:
                o = max(sorted(others), key=lambda z: others[z])
                near = 0.5 + 0.5 * max(0.0, v.rel_to(o)[V.AFFECTION])
                carry.revise(w, v, u, others[o] * near * (0.5 if kind(f) in GUILTY else 1.0), f"soube o que aquilo fez a {w.vits[o].name}")
    old = f.get("years_ago", 0) > 1 and not f.get("ongoing", False)
    if kind(f) in GUILTY:
        for u in guilty:
            t = tie(w, vid, u)
            if t and t["kind"] in T.COUPLE | {T.COURTSHIP} and t["climate"] != T.ENDED:
                harm = max(harm, {T.MARRIAGE: 0.9, T.DATING: 0.85, T.AFFAIR: 0.35, T.COURTSHIP: 0.45}[t["kind"]] * (0.75 if old else 1.0))
    if harm <= 0:
        return
    soft = 0.78 if how == "confissao" else 1.0
    for u in guilty:
        t = tie(w, vid, u)
        partner = bool(t and t["kind"] in T.COUPLE | {T.COURTSHIP} and t["climate"] != T.ENDED)
        k = harm * soft * (1.0 if partner else 0.45)
        from ..society import relations
        relations.change(w, v, u, ((V.TRUST, -1.0), (V.RESENTMENT, 0.85), (V.AFFECTION, -0.30), (V.RESPECT, -0.45)), 0.42 * k)
        if partner or kind(f) not in GUILTY:
            bonds.wound(w, vid, u, 0.42 * k)
        if partner:
            from .state import ensure
            x = ensure(w, vid, u)
            x[T.JEALOUSY] += 0.6 * k * (1 - x[T.JEALOUSY])
            bonds.surprise(w, vid, u, 0.0 if not old else 0.2)
            couples.add_issue(w, t, vid, "passado" if old else "suspeita", 0.45 * k)
    emotions.feel(w, v, {"jealousy": 0.5 * harm if kind(f) in GUILTY else 0.0, "rejection": 0.4 * harm, "stress": 0.35 * harm, "satisfaction": -0.3 * harm})
    who = guilty[0] if guilty else ""
    echo.keep(w, v, f.get("felt", {}).get(vid) or phrase(w, "descobriu", vid, who, f), 0.0, min(1.0, 0.5 + 0.45 * harm), 0.62 + 0.33 * harm, guilty, ["segredo", "traicao" if kind(f) in GUILTY else "verdade"],
              "traicao" if kind(f) in GUILTY else "descoberta", act="descoberta", source="vivida" if how in SURE else "soube")
    count(w, "descobertas")
    m = mate(w, vid)
    if m and m in guilty:
        t = tie(w, vid, m)
        from .state import climate
        if t["climate"] not in (T.APART, T.CONFLICT):
            climate(w, t, T.SUSPICIOUS if how in HEARSAY or how == "indicio" else T.CONFLICT, f"{v.name} soube: {f.get('short', f['title'])}")


def phrase(w, key: str, vid: str, who: str, f: dict) -> str:
    """A first-person sentence from the authored templates."""
    lines = w.content.story.templates["memorias"][key]
    text = lines[int(w.rng.uniform("frase.historia", vid) * len(lines))]
    return text.format(alvo=w.vits[who].name if who else "alguém", titulo=f.get("title", ""))


# -- betrayal as a fact ----------------------------------------------------------------------------------------------
def affair(w, a: str, b: str) -> str:
    """Id of the fact that these two are close now. A story of the past keeps its own id and its own truth."""
    fid = f"caso.{'.'.join(sorted((short(a), short(b))))}"
    old = w.content.story.facts.get(fid)
    return f"{fid}.agora" if old is not None and not old.get("ongoing", False) else fid


def record(w, a: str, b: str, seen, depth: float, event: int, place: str) -> str:
    """Two people were close. If somebody was owed the truth, this is now a fact with witnesses."""
    t = tie(w, a, b)
    owed = {x: m for x, m in ((a, mate(w, a)), (b, mate(w, b))) if m and m not in (a, b)}
    if not owed and (t is None or t["public"]):
        return ""
    fid = affair(w, a, b)
    F = w.story["fact"]
    if fid not in F and fid in w.content.story.facts:  # an authored story that is still going on
        old = w.content.story.facts[fid]
        F[fid] = {**{k: z for k, z in old.items() if not k.startswith("_")}, "id": fid, "true": True, "born": w.time, "times": 0, "hurts": dict(old.get("hurts", {}))}
    elif fid not in F:
        names = sorted((w.vits[a].name, w.vits[b].name))
        F[fid] = {"id": fid, "title": f"{names[0]} e {names[1]}", "short": f"{names[0]} e {names[1]} andam se encontrando", "actual_truth": f"{names[0]} e {names[1]} se encontram às escondidas.",
                  "kind": "caso" if owed else "romance", "pair": sorted((a, b)), "true": True, "adult": True, "secrecy": 0.8, "ongoing": True, "born": w.time, "years_ago": 0, "times": 0, "canon_status": "simulado",
                  "hurts": {m: 0.9 for m in owed.values()}, "involved_characters": sorted((a, b))}
        for x in (a, b):
            _write(w, x, fid, 1.0, "viveu", "", True)
        if t:
            t["fact"] = fid
    F[fid]["times"] += 1
    if owed:
        F[fid]["kind"] = "caso"
        F[fid]["hurts"].update({m: 0.9 for m in owed.values()})
        count(w, "infracoes")
    for x in sorted({o.id for o in seen} - {a, b}):
        if depth >= 0.35 and w.vits[x].age >= INNOCENT:
            learn(w, x, fid, 0.35 + 0.6 * depth, "testemunhou" if depth >= 0.6 else "indicio", "", f"viu os dois {w.loc(place)}")
    return fid


def close(w, fid: str) -> None:
    """The affair is over. What is known about it stays known."""
    if fid and fid not in w.story["fact"] and w.content.story.facts.get(fid, {}).get("ongoing"):
        w.story["fact"][fid] = {**{k: z for k, z in w.content.story.facts[fid].items() if not k.startswith("_")}, "id": fid, "true": True, "born": w.time, "times": 0}
    f = w.story["fact"].get(fid)
    if f:
        f["ongoing"] = False


# -- clues -------------------------------------------------------------------------------------------------------------
def drop_clue(w, fid: str, what: str, place: str, strength: float, holder: str, text: str, days: float = CLUE_DAYS, only=()) -> None:
    w.story["clue"].append({"id": w.new_id(), "fid": fid, "what": what, "place": place, "s": strength, "holder": holder, "text": text, "until": w.time + round(days * DAY), "seen": [], "only": list(only)})


def trace(w, who: str, with_: str, fid: str) -> None:
    """A hidden encounter may leave something behind in the house of whoever has a partner there."""
    if not fid or w.rng.uniform("rastro", who) >= w.p.trace_rate * (1.35 - 0.7 * w.vits[who]._cache.control):
        return
    kinds = w.content.story.templates["rastros"]
    names = sorted(kinds)
    what = names[int(w.rng.uniform("rastro.tipo", who) * len(names))]
    drop_clue(w, fid, what, w.vits[who].home, 0.30 + 0.35 * w.rng.uniform("rastro.forca", who), who, kinds[what].format(nome=w.vits[who].name, alvo=w.vits[with_].name))
    count(w, "rastros")


def notice(w) -> None:
    """Once a day, whoever lives with a clue may see it. Attention grows with doubt."""
    S = w.story
    S["clue"] = [c for c in S["clue"] if c["until"] > w.time]
    for c in S["clue"]:
        house = w.houses.get(c["place"])
        near = sorted(house.residents) if house else [v for v in sorted(w.vits) if w.vits[v].job and w.vits[v].job["place"] == c["place"]]
        f = fact(w, c["fid"])
        for vid in near:
            v = w.vits[vid]
            if vid in c["seen"] or vid == c["holder"] or vid in f.get("pair", ()) or v.age < INNOCENT or vid in S["away"] or c["only"] and vid not in c["only"]:
                continue
            eye = 0.5 + 0.8 * v.traits[0] * 0.8 + 1.6 * (doubt(w, vid, c["holder"]) if c["holder"] else certainty(w, vid, c["fid"]))
            if w.rng.uniform("reparou", vid) < w.p.attention_rate * eye:
                find(w, vid, c)


def find(w, vid: str, c: dict) -> None:
    v = w.vits[vid]
    c["seen"].append(vid)
    e = log(w, "achou", [vid] + ([c["holder"]] if c["holder"] else []), "estava à vista", fid=c["fid"], what=c["what"], text=c["text"], place=c["place"])
    echo.keep(w, v, f"{c['text']}", 0.0, 0.25 + 0.5 * c["s"], 0.42 + 0.4 * c["s"], [c["holder"]] if c["holder"] else [], ["segredo", "ciume" if kind(fact(w, c["fid"])) in GUILTY else "verdade"], "descoberta", c["what"], "achado", event=e["id"])
    learn(w, vid, c["fid"], c["s"], "prova" if c["s"] >= 0.9 else "indicio", "", c["what"])
    count(w, "indicios")


# -- talk ----------------------------------------------------------------------------------------------------------------
def voice(w, vid: str) -> dict[str, float]:
    """How somebody deals with other people's secrets. Traits give the first guess, the author corrects it."""
    v = w.vits[vid]
    tr, dr = v.traits, v.drives
    out = {"willing": 0.25 + 0.40 * tr[2] + 0.20 * tr[0] - 0.15 * tr[1], "discretion": 0.20 + 0.45 * tr[1] + 0.30 * (1 - tr[2]) + 0.15 * tr[5], "loyalty": 0.15 + 0.35 * tr[3] + 0.25 * tr[5] + 0.30 * dr[10],
           "curiosity": 0.20 + 0.55 * tr[0] + 0.15 * tr[2], "credibility": 0.20 + 0.40 * tr[5] + 0.30 * tr[1], "interest": 0.5 * dr[3] + 0.3 * dr[1] + 0.2 * dr[2], "moral": 0.45 * dr[11] + 0.30 * tr[5] + 0.25 * dr[12],
           "revenge": 0.30 * (1 - tr[3]) + 0.15 * tr[6], "fear": 0.70 - 0.40 * tr[7] - 0.25 * tr[8]}
    own = w.content.story.gossip.get(vid, {})
    return {k: min(1.0, max(0.0, own.get(k, x))) for k, x in out.items()}


def urge_to_tell(w, v, x, fid: str) -> float:
    """Net wish of v to tell x this. Negative when affection, fear or decency speak louder."""
    f, k, me = fact(w, fid), w.story["know"][v.id][fid], voice(w, v.id)
    pair = f.get("pair", ())
    trust = v.rel_to(x.id)[V.TRUST]
    out = 0.55 * me["willing"] + 0.30 * me["curiosity"] + 0.35 * max(0.0, trust) - 0.75 * me["discretion"] * (0.5 + 0.5 * f.get("secrecy", 0.5)) - 0.25 * me["fear"]
    for u in (*pair, *f.get("hurts", {})):
        if u == v.id:
            out -= 1.1
        elif u in w.vits:
            r = v.rel_to(u)
            out -= 0.55 * me["loyalty"] * max(0.0, r[V.AFFECTION])
            out += 0.9 * me["revenge"] * r[V.RESENTMENT] if u in pair else 0.0
    if x.id in f.get("hurts", {}) and x.id not in pair:  # telling the person who is being fooled
        out += 0.75 * me["moral"] - 0.45 * me["fear"] + 0.25 * max(0.0, v.rel_to(x.id)[V.AFFECTION])
    if k["p"] < 0.5:
        out -= 0.25
    return out


def tellable(w, v, x) -> str:
    """The story v would most like to tell x now, or ''. Uses only what v knows."""
    best, top = "", 0.30
    for fid, k in w.story["know"][v.id].items():
        f = fact(w, fid)
        if k["p"] < 0.3 or x.id in k["told"] or f.get("publicly_known") or f.get("silent") or {v.id, x.id} & {*f.get("pair", ()), *f.get("involved_characters", ())}:
            continue  # one's own secret is confided, not gossiped, and nobody gossips about people to their face
        if x.age < INNOCENT or not f.get("short") and kind(f) not in GUILTY:
            continue
        will = urge_to_tell(w, v, x, fid)
        if will > top:
            best, top = fid, will
    return best


def pass_on(w, v, x, fid: str, place: str, seen=(), intentional: bool = True, how: str = "") -> str:
    """One mouth, one ear. Certainty falls with distrust and the story may change on the way. Returns the sentence said."""
    k = w.story["know"][v.id][fid]
    f = fact(w, fid)
    if x.id not in k["told"]:
        k["told"].append(x.id)
    first_hand = v.id in f.get("pair", ()) or k["how"] in SURE and v.id in f.get("involved_characters", ())
    how = how or ("confissao" if first_hand else "contaram")
    version, target = k["v"], fid
    if how != "confissao" and w.rng.uniform("distorcao", v.id) < w.p.distortion * (1.3 - 0.8 * v.traits[1]):
        version, target = distort(w, v, fid, k["v"])
    trust = 0.5 * (x.rel_to(v.id)[V.TRUST] + 1.0)
    belief = (0.92 if how == "confissao" else k["p"] * (0.35 + 0.45 * voice(w, v.id)["credibility"] + 0.30 * trust) * w.content.registry.draw("rumor.fidelidade", w.rng, v.id))
    before = certainty(w, x.id, target)
    crossed = learn(w, x.id, target, belief, how, v.id, f"{v.name} contou", version)
    mind = w.story["know"][x.id].get(target)
    if mind and crossed:
        mind["v"] = version
    w.story["path"].append([w.time, target, v.id, x.id, round(k["p"], 3), round(before, 3), round(certainty(w, x.id, target), 3), version, intentional, place, len(seen), fid])
    log(w, "contou", [v.id, x.id], "conversa", fid=target, version=version, said=saying(w, target, version), new=before < 0.12, place=place, intentional=intentional, true=is_true(fact(w, target)))
    count(w, "boatos")
    for o in seen:  # walls have ears
        if o.id != x.id and o.age >= INNOCENT and w.rng.uniform("ouvido", o.id) < 0.10 + 0.25 * voice(w, o.id)["curiosity"]:
            b = certainty(w, o.id, target)
            learn(w, o.id, target, 0.6 * belief, "boato", v.id, f"ouviu {v.name} contar", version)
            w.story["path"].append([w.time, target, v.id, o.id, round(k["p"], 3), round(b, 3), round(certainty(w, o.id, target), 3), version, False, place, len(seen), fid])
    return saying(w, target, version)


def distort(w, v, fid: str, version: int) -> tuple[int, str]:
    """Another detail, or another name. A changed name makes a new claim, and that claim is false."""
    f, all_ = fact(w, fid), versions(w, fid)
    count(w, "distorcoes")
    pair = f.get("pair", ())
    if len(pair) == 2 and kind(f) in GUILTY and w.rng.uniform("distorcao.nome", v.id) < 0.22:
        keep = pair[int(w.rng.uniform("distorcao.quem", v.id) * 2)]
        pool = sorted((o for o, r in w.vits[keep].rel.items() if w.vits[o].adult and o not in pair and o != v.id and w.vits[o].house != w.vits[keep].house and r[V.FAMILIARITY] >= 0.3
                       and o not in w.story["away"]), key=lambda o: (-w.vits[keep].rel[o][V.FAMILIARITY], o))[:4]
        if pool:
            swap = pool[int(w.rng.uniform("distorcao.quem", v.id) * len(pool))]
            return 0, rumour(w, keep, swap, v.id, fid)
    spice = w.content.story.templates["distorcoes"]
    base = f.get("short", f["title"])
    text = spice[int(w.rng.uniform("distorcao.texto", v.id) * len(spice))].format(caso=base[0].lower() + base[1:] if not base.split()[0] in {x.name for x in w.vits.values()} else base)
    for i, x in enumerate(all_):
        if x["text"] == text:
            return i, fid
    all_.append({"text": text, "exact": False, "by": v.id})
    return len(all_) - 1, fid


def rumour(w, a: str, b: str, origin: str, parent: str = "") -> str:
    """A claim about two people that is not true. It lives and spreads like any other."""
    fid = f"boato.{'.'.join(sorted((short(a), short(b))))}"
    real = affair(w, a, b)
    if real in w.story["fact"] or any(kind(f) in GUILTY and set(f.get("pair", ())) == {a, b} and is_true(f) for f in w.content.story.facts.values()):
        return real if real in w.story["fact"] else next(i for i, f in w.content.story.facts.items() if kind(f) in GUILTY and set(f.get("pair", ())) == {a, b})
    if fid not in w.story["fact"]:
        names = sorted((w.vits[a].name, w.vits[b].name))
        w.story["fact"][fid] = {"id": fid, "title": f"{names[0]} e {names[1]} (boato)", "short": f"{names[0]} e {names[1]} têm alguma coisa", "actual_truth": "Não aconteceu.", "kind": "caso", "pair": sorted((a, b)), "true": False,
                                "adult": True, "secrecy": 0.4, "ongoing": True, "born": w.time, "years_ago": 0, "times": 0, "parent": parent, "origin": origin, "canon_status": "simulado",
                                "hurts": {m: 0.8 for m in (mate(w, a), mate(w, b)) if m and m not in (a, b)}, "involved_characters": sorted((a, b))}
        count(w, "boatos_falsos")
        log(w, "boato", [a, b], "a história mudou de nome no caminho" if parent else "alguém inventou", fid=fid, by=origin)
    return fid


# -- questions -----------------------------------------------------------------------------------------------------------------
def question(w, v, y, fid: str, place: str) -> str:
    """v asks y about it. y decides alone: tells, denies or says nothing. Returns the answer."""
    f, k = fact(w, fid), w.story["know"][v.id][fid]
    guilty = y.id in f.get("pair", ()) and is_true(f)
    knows = certainty(w, y.id, fid) > 0.8
    if not guilty and not knows:
        answer, options = "nega", {"nega": 1.0}  # nothing to confess
    else:
        fear = bonds.fear_of_loss(w, y.id, v.id)
        guilt = min(1.0, echo.recall(w, y, v.id, "segredo").neg + 0.5 * y.traits[5])
        me = voice(w, y.id)
        score = {"confessa": 1.5 * y.traits[5] + 0.8 * guilt + 0.9 * k["p"] - 1.2 * fear - 0.4 * me["fear"] + 0.4 * bonds.love(w, y.id, v.id),
                 "nega": 1.0 * (1 - y.traits[5]) + 0.9 * fear + 0.5 * me["fear"] - 0.7 * k["p"] + 0.35,
                 "cala": 0.35 + 0.6 * (1 - y.traits[2]) + 0.35 * me["discretion"] - 0.2 * k["p"]}
        top = max(score.values())
        raw = {a: math.exp((s - top) / 0.45) for a, s in score.items()}
        total = sum(raw.values())
        options = {a: r / total for a, r in raw.items()}
        u, acc, answer = w.rng.uniform("resposta", y.id), 0.0, "cala"
        for a, q in options.items():
            acc += q
            if u < acc:
                answer = a
                break
    e = log(w, "pergunta", [v.id, y.id], "dúvida", fid=fid, answer=answer, chances={a: round(q, 2) for a, q in options.items()}, truth=guilty, p=round(k["p"], 2), place=place)
    count(w, f"pergunta_{answer}")
    if answer == "confessa":
        told = w.story["know"][y.id].get(fid)
        if told and v.id not in told["told"]:
            told["told"].append(v.id)
        learn(w, v.id, fid, 1.0, "confissao", y.id, f"{y.name} contou a verdade")
        w.story["know"][v.id][fid]["settled"] = True
        echo.keep(w, y, phrase(w, "confessou", y.id, v.id, f), 0.30, 0.50, 0.75, [v.id], ["segredo", "verdade", "culpa"], "perdao" if bonds.love(w, v.id, y.id) > 0.6 else "decepcao_familiar", event=e["id"])
        emotions.feel(w, y, {"stress": -0.18, "rejection": 0.1})
    elif answer == "nega":
        trust = 0.5 * (v.rel_to(y.id)[V.TRUST] + 1.0)
        k["p"] *= 1.0 - 0.62 * trust
        k["denied"] += 1 if guilty else 0
        if not is_true(f):
            count(w, "acusacoes_falsas")
            from ..society import relations
            relations.change(w, y, v.id, ((V.RESENTMENT, 0.9), (V.TRUST, -0.6)), 0.14)
            log(w, "acusacao_falsa", [v.id, y.id], "um boato", fid=fid)
        if k["p"] < 0.2:
            k["settled"] = True
    else:
        learn(w, v.id, fid, 0.18, "deduziu", y.id, f"o silêncio de {y.name}")
    return answer


def search(w, v, about: str) -> bool:
    """Looks for something to be sure. Finds only what exists."""
    fid = suspected(w, v.id, about)
    if not fid:
        return False
    k = w.story["know"][v.id][fid]
    f = fact(w, fid)
    pool = [c for c in w.story["clue"] if v.id not in c["seen"] and c["place"] == v.home and set(fact(w, c["fid"]).get("pair", ())) & {about} and (not c["only"] or v.id in c["only"])]
    e = None
    if pool and w.rng.uniform("busca", v.id) < 0.62:
        find(w, v.id, max(pool, key=lambda c: (c["s"], -c["id"])))
        found = True
    else:
        k["p"] *= 0.80
        found = False
        e = log(w, "procurou", [v.id, about], "dúvida", fid=fid, found=False)
        if k["p"] < 0.15:
            k["settled"] = True
        echo.keep(w, v, phrase(w, "procurou", v.id, about, f), 0.05, 0.35, 0.45, [about], ["segredo", "culpa"], "", event=e["id"])
    count(w, "buscas")
    return found


def settle(w, vid: str, about: str) -> None:
    """Whatever vid knew about ``about`` no longer asks for an answer (forgiven, or simply accepted)."""
    for fid, k in w.story["know"][vid].items():
        if about in fact(w, fid).get("pair", ()):
            k["settled"] = True


def publish(w, fid: str, cause: str) -> None:
    """It became public. Adults learn it; the reputation of those involved pays."""
    f = fact(w, fid)
    if fid in w.story["open"]:
        return
    w.story["open"][fid] = w.time
    log(w, "publico", f.get("pair", f.get("involved_characters", []))[:4], cause, fid=fid, true=is_true(f))
    for vid in sorted(w.vits):
        if vid not in w.story["away"]:
            learn(w, vid, fid, 0.95, "prova" if is_true(f) else "boato", "", cause, quiet=True)


def is_public(w, fid: str) -> bool:
    return bool(fact(w, fid).get("publicly_known")) or fid in w.story["open"]


def between(w, a: str, b: str) -> list[str]:
    """Facts that involve both, whatever their truth."""
    out = [fid for fid, f in w.content.story.facts.items() if {a, b} <= set(f.get("pair", ()))]
    return out + [fid for fid, f in w.story["fact"].items() if {a, b} == set(f["pair"])]


__all__ = ["fact", "certainty", "level", "doubt", "learn", "react", "record", "trace", "notice", "voice", "tellable", "pass_on", "rumour", "question", "search", "publish", "other"]
