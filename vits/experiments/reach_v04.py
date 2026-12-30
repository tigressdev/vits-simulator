"""What can happen between two people, and what never could (audit of V0.4). Experiments only: the engine is not changed.

    python -m vits.experiments.reach_v04 --fixed                    gates and ceilings over many seeds, no city runs
    python -m vits.experiments.reach_v04 --script scripts           two people, imposed weeks, no city (also absence, fallen, minds)
    python -m vits.experiments.reach_v04 [--jobs 4] [--seeds 12] [--days 60] [arm ...]      twice the seeds for the arms in WIDE

Three kinds of evidence, never mixed:

    calculated   the functions of the game asked directly, over seeds
    script       two people of the cast receive a fixed sequence of hours; the rules do the rest
    city         a whole life. A *condition* is written on the first day (controlled); an *ablation* replaces one
                 function while the life runs and is undone afterwards. Neither exists in the game

No arm asks for a couple. No replacement names a person. Nothing here is canon.
"""
from __future__ import annotations

import argparse
import gzip
import json
import random
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from types import SimpleNamespace

from .. import vocab as V
from ..behavior import deciding, options
from ..compute.backend import CACHE
from ..simulation import engine
from ..simulation.clock import DAY
from ..simulation.scenario import build
from ..society import encounters, relations
from ..story import acts, bonds, carry, chemistry, clocks, moves, openness, plastic, pursuit, terms as T, views, visitors
from ..story.state import ensure, feel, tie
from . import eva_v04 as eva
from .eva_v04 import BEA, EVA, IX, OTA

HOME = CACHE / "reach_v04"
ATT, AFF, ADM, TRU, RSP = V.ATTRACTION, V.AFFECTION, V.ADMIRATION, V.TRUST, V.RESPECT
LINE = 0.30
FOUR = ((EVA, BEA), (BEA, EVA), (EVA, OTA), (OTA, EVA))
NILO, DAVI = "vit.nilo", "vit.davi"
GAME = f"{eva.WHOLE}+V4-R"

# -- conditions written on the first day -----------------------------------------------------------------------------
#: way -> attraction; "known": people who, in this arm only, already know they may be drawn to women
WANT = 0.45
ARMS: dict[str, dict] = {
    "C0": {"what": "Eva do dossiê, com ocasiões; nada escrito em atração", "kind": "controle"},
    "R02": {"what": "as mesmas regras, em sementes cujo sorteio fixo dá química alta nos dois sentidos com Otávio", "kind": "condição", "seeds": "quimica"},
    "R03": {"what": "Eva já deseja Otávio (0,45); ele não", "kind": "condição", "want": {(EVA, OTA): WANT}},
    "R04": {"what": "Eva e Otávio já se desejam (0,45)", "kind": "condição", "want": {(EVA, OTA): WANT, (OTA, EVA): WANT}},
    "R04-sem-prudencia": {"what": "R04 sem o peso da diferença de idade e poder", "kind": "ablação", "want": {(EVA, OTA): WANT, (OTA, EVA): WANT}, "over": {"age_weight": 0.0}},
    "R04-mais-prudencia": {"what": "R04 com o dobro desse peso", "kind": "ablação", "want": {(EVA, OTA): WANT, (OTA, EVA): WANT}, "over": {"age_weight": 2.2}},
    "R04B": {"what": "Eva e Beatriz já se desejam (0,45) e sabem", "kind": "condição", "want": {(EVA, BEA): WANT, (BEA, EVA): WANT}, "known": (EVA, BEA)},
    "R05": {"what": "Eva já deseja os dois (0,45) e sabe; eles não", "kind": "condição", "want": {(EVA, OTA): WANT, (EVA, BEA): WANT}, "known": (EVA,)},
    "R06": {"what": "Eva já deseja Beatriz e descobre o caso do lote", "kind": "condição", "want": {(EVA, BEA): WANT}, "known": (EVA,), "branches": eva.ARMS["DILEMA"]},
    "SEM-EVA": {"what": "Eva viaja no primeiro dia e não volta: o que Beatriz e Otávio fazem sem ela", "kind": "condição", "away": (EVA,)},
    "SEM-ESCRITO": {"what": "quem não é casal começa sem a atração que a ficha escreve; afeto e história ficam", "kind": "condição", "written": "apaga"},
    "ESCRITO-SORTEADO": {"what": "a mesma quantidade de atração escrita, dada a pares sorteados que não a tinham", "kind": "condição", "written": "sorteia"},
    "SEM-FICHA": {"what": "os pares livres com amizade escrita dos dois lados começam como desconhecidos: some a ficha inteira", "kind": "condição", "written": "apaga tudo"},
    "FICHA-SORTEADA": {"what": "a ficha inteira desses pares, com afeto, confiança e atração, dada a pares sorteados de desconhecidos", "kind": "condição", "written": "sorteia tudo"},
    "I-laco": {"what": "boas conversas repetidas também criam registro de laço", "kind": "ablação", "swap": ("laco",)},
    "I-limiar": {"what": "o relógio da corte considera quem atrai a partir de 0,20", "kind": "ablação", "swap": ("limiar",)},
    "I-porta": {"what": "a descoberta não exige química mínima de 0,35", "kind": "ablação", "swap": ("porta",)},
    "I-admira": {"what": "uma boa conversa com alguém competente também ensina admiração", "kind": "ablação", "swap": ("admira",)},
    "I-pergunta": {"what": "perguntar sobre a vida do outro deixa de exigir flerte", "kind": "ablação", "swap": ("pergunta",)},
    "I-procura": {"what": "admirar alguém também dá vontade de conversar com essa pessoa", "kind": "ablação", "swap": ("procura",)},
    "I-juntos": {"what": "laço, admiração, procura e pergunta juntos", "kind": "ablação", "swap": ("laco", "admira", "procura", "pergunta")},
    "J0": {"what": "a cidade com as fichas do jogo, sem o dossiê e sem as ocasiões do laboratório", "kind": "controle", "branches": GAME},
    "J-juntos": {"what": "as mesmas quatro mudanças, com as fichas do jogo", "kind": "ablação", "branches": GAME, "swap": ("laco", "admira", "procura", "pergunta")},
}


#: more lives where the question is about the whole city
WIDE = ("C0", "SEM-EVA", "SEM-ESCRITO", "ESCRITO-SORTEADO", "SEM-FICHA", "FICHA-SORTEADA", *(k for k in ARMS if k.startswith("I-")))


# -- one function replaced while a life runs -----------------------------------------------------------------------------
def _laco():
    """Attachment and confidences may start from talking, after five good hours, for any two adults."""
    was = moves.after

    def after(w, act, a, s, v, x, q, done, seen):
        if s is None and done >= 0.4 and v.adult and x.adult and min(q.values()) > 0.15:
            for me, o in ((v, x), (x, v)):
                if (me.met.get(o.id) or (0, 0))[1] >= 5:
                    ensure(w, me.id, o.id)
        return was(w, act, a, s, v, x, q, done, seen)
    return [(moves, "after", after)]


def _limiar():
    def prospects(w, v):
        from ..story.state import mate
        if not v.adult:
            return []
        m, out = mate(w, v.id), []
        for o in sorted(v.rel):
            t = tie(w, v.id, o)
            close = t is not None and t["kind"] in (T.AFFAIR, T.COURTSHIP, T.DATING) and t["climate"] != T.ENDED
            if o != m and (v.rel[o][ATT] >= 0.20 or close) and clocks.possible(w, v, w.vits[o]) and (t is None or t["climate"] != T.ENDED) and not pursuit.resting(w, v.id, o):
                out.append(o)
        return out
    return [(clocks, "prospects", prospects)]


def _porta():
    was = openness.explore

    def explore(w, me, o, q, done, near):
        real = chemistry.click
        try:                                            # the floor is passed, the speed keeps the real chemistry
            c = real(w, me.id, o.id)
            if c >= 0.35:
                return was(w, me, o, q, done, near)
            openness.chemistry = SimpleNamespace(click=lambda *_: 0.35, PT=chemistry.PT, strongest=chemistry.strongest)
            return was(w, me, o, q * c / 0.35 if q * c / 0.35 > 0.1 else 0.0, done, near)
        finally:
            openness.chemistry = chemistry
    return [(openness, "explore", explore)]


def _admira():
    """What a good hour shows of somebody: competence and knowledge, whoever they are."""
    was = moves.after

    def after(w, act, a, s, v, x, q, done, seen):
        if a.id in ("conversar", "telefonar", "debater") and done >= 0.4:
            for me, o in ((v, x), (x, v)):
                show = 0.5 * o.drives[V.DRIVE_IX["competence"]] + 0.5 * o.drives[V.DRIVE_IX["knowledge"]]
                if q[me.id] > 0.15 and show > me.rel_to(o.id)[ADM]:
                    relations.change(w, me, o.id, ((ADM, 0.8), (RSP, 0.4)), w.p.relation_step * (0.2 + 1.5 * q[me.id]) * show)
        return was(w, act, a, s, v, x, q, done, seen)
    return [(moves, "after", after)]


def _pergunta(content):
    """Asking about somebody's life becomes a question between friends: no flirt needed, no step taken."""
    a, s = content.actions["perguntar_passado"], content.story.moves["perguntar_passado"]
    was = moves.circle

    def circle(w, v, here, urged):
        out = was(w, v, here, urged)
        pool = sorted((o for o in here if o not in out and v.rel_to(o)[AFF] >= 0.20 and w.vits[o].adult), key=lambda o: (-v.rel_to(o)[AFF], o))
        return {**out, **{o: set() for o in pool[:1]}}
    return [(moves, "circle", circle), (a, "adult", False), (s, "step", 0), (s, "reach", 0)]


def _procura(content):
    """Admiring somebody is one more reason to talk to them. Today it is none. Same size as the weight of trust in a confidence."""
    a, was = content.actions["conversar"], options.interest

    def interest(v, m, other):
        r = v.rel.get(other)
        return was(v, m, other) + (0.45 * r[ADM] if r is not None else 0.0)
    return [(options, "interest", interest), (a, "bond", (*a.bond, (ADM, 0.6)))]


@contextmanager
def swapped(names, content):
    done = []
    try:
        for n in names:
            for where, key, new in ({"pergunta": _pergunta, "procura": _procura}[n](content) if n in ("pergunta", "procura") else {"laco": _laco, "limiar": _limiar, "porta": _porta, "admira": _admira}[n]()):
                if isinstance(where, dict):
                    done.append((where, key, where.get(key)))
                    where[key] = new
                else:
                    done.append((where, key, getattr(where, key)))
                    setattr(where, key, new)
        yield
    finally:
        for where, key, old in reversed(done):
            if isinstance(where, dict):
                where[key] = old
            else:
                setattr(where, key, old)


#: couples and affairs of the opening night, as every report of V0.4 counts them
OLD = frozenset(("vit.davi|vit.ines", "vit.ivo|vit.marta", "vit.luca|vit.nina", "vit.noa|vit.tomas", "vit.raul|vit.yara"))


def together(w) -> frozenset:
    """Pairs that are already a couple, or an affair, when the city opens."""
    return OLD | frozenset(k for k, t in w.story["tie"].items() if t["rung"] >= T.KISS and t["climate"] != T.ENDED and t["kind"] != T.PAST)


def rewrite(w, how: str, seed: int) -> dict:
    """Moves the attraction written on the first day away from the pairs that have it, to ask what the written start decides.

    Only pairs who may love each other and are not a couple yet. The draw depends on the seed alone, never on who would look good together."""
    who, old = sorted(v.id for v in w.vits.values() if v.adult), together(w)
    free = [(a, b) for i, a in enumerate(who) for b in who[i + 1:] if f"{a}|{b}" not in old and clocks.may(w, w.vits[a], w.vits[b]) and clocks.may(w, w.vits[b], w.vits[a])]
    if how.endswith("tudo"):
        return _rewrite_all(w, free, how, seed)
    look = lambda a, b: (w.vits[a].rel_to(b)[ATT], w.vits[b].rel_to(a)[ATT])  # noqa: E731
    had, bare = [p for p in free if min(look(*p)) >= 0.20], [p for p in free if max(look(*p)) < 0.05]
    given = [look(*p) for p in had]
    for a, b in had:
        w.vits[a].bond(b)[ATT] = w.vits[b].bond(a)[ATT] = 0.0
    new = random.Random(f"escrito/{seed}").sample(bare, len(had)) if how == "sorteia" else []
    for (a, b), z in zip(new, given):
        w.vits[a].bond(b)[ATT], w.vits[b].bond(a)[ATT] = z
        ensure(w, a, b)
        ensure(w, b, a)
    return {"apagados": [f"{a}|{b}" for a, b in had], "escritos": [f"{a}|{b}" for a, b in new]}


def _rewrite_all(w, free: list, how: str, seed: int) -> dict:
    """The same question for the whole written record: the seven feelings and the slow ones (attachment, desire, hope, confidences)."""
    bond = w.story["bond"]
    calm = lambda a, b: all(abs(z) < 0.15 for x, y in ((a, b), (b, a)) for z in w.vits[x].rel_to(y)[:6])  # noqa: E731
    had, bare = [p for p in free if min(w.vits[p[0]].rel_to(p[1])[AFF], w.vits[p[1]].rel_to(p[0])[AFF]) >= 0.20], [p for p in free if calm(*p)]
    cards = []
    for a, b in had:
        cards.append([(list(w.vits[x].rel_to(y)), bond.pop(f"{x}>{y}", None)) for x, y in ((a, b), (b, a))])
        for x, y in ((a, b), (b, a)):
            w.vits[x].bond(y)[:] = [0.0] * len(w.vits[x].bond(y))
    new = random.Random(f"ficha/{seed}").sample(bare, len(had)) if how == "sorteia tudo" else []
    for (a, b), sides in zip(new, cards):
        for (x, y), (rel, z) in zip(((a, b), (b, a)), sides):
            w.vits[x].bond(y)[:] = rel
            if z is not None:
                bond[f"{x}>{y}"] = z
    return {"apagados": [f"{a}|{b}" for a, b in had], "escritos": [f"{a}|{b}" for a, b in new]}


def world(arm: str, seed: int, trace: int = 1):
    """A world of this arm on its first day."""
    c = ARMS[arm]
    w = build(seed, "deep", f"v03:{c.get('branches', eva.ARMS['DOSSIE'])}", c.get("over"), trace=trace)
    for who in c.get("away", ()):
        visitors.leave(w, who, visitors.FOREVER)
    for who in c.get("known", ()):
        w.story.setdefault("self", {}).setdefault(who, {})["f"] = {"felt": 0.5, "known": True, "t": w.time, "by": ""}
    for (a, b), z in c.get("want", {}).items():
        w.vits[a].bond(b)[ATT] = z
        ensure(w, a, b)
    if c.get("written"):
        w.lab = rewrite(w, c["written"], seed)
    return w


# -- a whole life --------------------------------------------------------------------------------------------------------
KEEP = eva.KEEP + ("impulso", "quase", "passo", "marcou", "encontro", "bolo", "clima")


def run(job: dict) -> dict:
    t0, cpu = time.perf_counter(), time.process_time()
    w = world(job["arm"], job["seed"])
    c, S, opening = ARMS[job["arm"]], w.story, w.time
    who = [v.id for v in w.vits.values() if v.adult]
    others = [o for o in who if o != EVA]
    held: dict[str, dict] = {}
    was = deciding.carry_out

    def carry_out(w_, v, m, every, scored, probs, i, blocked, by):         # reads what was possible and what was chosen
        for k, o in enumerate(every):
            if o.a.adult and o.target and v.rel_to(o.target)[ATT] >= LINE:
                h = held.setdefault(f"{v.id}>{o.target}", {"open": 0, "did": 0, "p": 0.0, "against": {}, "for": {}})
                h["open"] += 1
                h["did"] += k == i
                h["p"] += probs[k] if probs else 0.0
                for _, label, z in o.extra:
                    side = h["against" if z < 0 else "for"]
                    side[label] = round(side.get(label, 0.0) + z, 3)
        return was(w_, v, m, every, scored, probs, i, blocked, by)

    def photo(d):
        shots.append([d, {o: [[round(w.vits[a].rel_to(b)[i], 3) for i in IX] for a, b in ((EVA, o), (o, EVA))] for o in others},
                      {f"{a}>{b}": [round(feel(w, a, b, i), 3) for i in (T.ATTACHMENT, T.DESIRE, T.HOPE, T.DISCLOSURE)] for a, b in FOUR}])
    shots, evs, last = [], [], 0
    att0 = {f"{a}>{b}": w.vits[a].rel_to(b)[ATT] for a in who for b in who if a != b}
    top = dict(att0)
    ties0, met0 = set(S["tie"]), {(a, b): (w.vits[a].met.get(b) or (0, 0))[1] for a in who for b in who if a < b}
    adm0 = sum(w.vits[a].rel_to(b)[ADM] for a in who for b in who if a != b)
    rows0 = set(S["bond"])
    photo(0)
    deciding.carry_out = carry_out
    try:
        with swapped(c.get("swap", ()), w.content):
            for d in range(1, job["days"] + 1):
                engine.advance(w, opening + d * DAY)
                for e in S["log"]:
                    if e["id"] > last and e["kind"] in KEEP and set(e["who"][:2]) & {EVA, BEA, OTA}:
                        evs.append([e["t"] // DAY + 1, e["kind"], e["who"][:4], e["cause"], {z: e[z] for z in (*eva.EXTRA, "clock", "q", "seen", "place") if z in e}])
                last = max((e["id"] for e in S["log"]), default=last)
                for k in top:
                    a, b = k.split(">")
                    top[k] = max(top[k], w.vits[a].rel_to(b)[ATT])
                if d % 3 == 0:
                    photo(d)
    finally:
        deciding.carry_out = was
    kissed = sorted(k for k, t in S["tie"].items() if k not in ties0 and t["rung"] >= T.KISS or k in ties0 and t["rung"] >= T.KISS and t["kind"] not in (T.MARRIAGE, T.PAST))
    talks = {o: (w.vits[EVA].met.get(o) or (0, 0))[1] - met0[tuple(sorted((EVA, o)))] for o in others}
    knows = [[v, f, k["p"], k.get("how", ""), k.get("from", "")] for v, x in sorted(S["know"].items()) for f, k in x.items() if {EVA, BEA} <= set(S["fact"].get(f, {}).get("pair", ())) or {EVA, OTA} <= set(S["fact"].get(f, {}).get("pair", ()))]
    talked = lambda a, b: (w.vits[a].met.get(b) or (0, 0))[1] - met0[a, b]  # noqa: E731
    fresh = {}                                                             # pairs that began with no record of any kind
    for a, b in met0:
        if not {f"{a}>{b}", f"{b}>{a}"} & rows0 and talked(a, b) >= 8 and w.vits[a].home != w.vits[b].home:
            fresh[f"{a}|{b}"] = [talked(a, b), *([f"{x}>{y}" in S["bond"], *(round(z, 3) for z in (*(w.vits[x].rel_to(y)[i] for i in (AFF, TRU, ADM, ATT)), feel(w, x, y, T.ATTACHMENT), feel(w, x, y, T.DISCLOSURE)))] for x, y in ((a, b), (b, a)))]
    people = {v: {"projects": list(w.vits[v].stats["projects"]), "progress": round(w.vits[v].project["progress"], 3) if w.vits[v].project else None, "min": {k: round(z) for k, z in w.vits[v].stats["min"].items()},
                  "talks": {o: talked(*sorted((v, o))) for o in who if o != v and talked(*sorted((v, o))) > 0}, "wants": {k.split(">")[1]: round(z, 3) for k, z in top.items() if k.startswith(f"{v}>") and z >= 0.15},
                  "ties": {o: [t["kind"], t["rung"], t["climate"]] for o in who for t in (tie(w, v, o),) if o != v and t}} for v in (EVA, BEA, OTA)}
    return {"arm": job["arm"], "written": getattr(w, "lab", None), "people": people, "fresh": fresh, "cpu": round(time.process_time() - cpu, 1), "seed": job["seed"], "days": job["days"], "shots": shots, "events": evs, "held": {k: {**h, "p": round(h["p"], 3)} for k, h in held.items()}, "talks": {o: n for o, n in talks.items() if n > 0},
            "worth": round(S.get("worth", {}).get(EVA, {}).get("x", 0.0), 3), "projects": list(w.vits[EVA].stats["projects"]), "progress": round(w.vits[EVA].project["progress"], 3),
            "ties": {o: [t["kind"], t["rung"], t["climate"]] for o in others for t in (tie(w, EVA, o),) if t}, "knows": knows, "self": {k: {g: [round(x["felt"], 3), x["known"], x["by"]] for g, x in z.items()} for k, z in S.get("self", {}).items()},
            "city": {"kissed": kissed, "crossed": sorted(k for k, z in top.items() if z >= LINE > att0[k]), "faded": sorted(k for k, z in att0.items() if z >= LINE > w.vits[k.split(">")[0]].rel_to(k.split(">")[1])[ATT]),
                     "rows": len(S["bond"]), "pairs": {f"{a}|{b}": (w.vits[a].met.get(b) or (0, 0))[1] - n for (a, b), n in met0.items() if (w.vits[a].met.get(b) or (0, 0))[1] > n},
                     "end": {k: round(w.vits[k.split(">")[0]].rel_to(k.split(">")[1])[ATT], 3) for k, z in top.items() if z >= 0.15}, "almost": dict(Counter(">".join(e["who"][:2]) for e in S["log"] if e["kind"] == "quase" and len(e["who"]) > 1)), "admiration": round(sum(w.vits[a].rel_to(b)[ADM] for a in who for b in who if a != b) - adm0, 3), "talks": sum((w.vits[a].met.get(b) or (0, 0))[1] - n for (a, b), n in met0.items()),
                     "tired": sum(e["kind"] == "desistencia" for e in S["log"]), "limits": sum(e["kind"] == "limite" for e in S["log"])},
            "barred": sorted(k for k, z in att0.items() if w.vits[k.split(">")[0]].rel_to(k.split(">")[1])[ATT] > z + 0.02 and not clocks.may(w, *(w.vits[x] for x in k.split(">")))),
            "problems": engine.problems(w), "seconds": round(time.perf_counter() - t0, 1)}


# -- calculated: no city, many seeds ---------------------------------------------------------------------------------------
STATES = {"primeiro dia do jogo": None, "admiração do dossiê": (0.0, 0.20, 0.50, 0.25, 0.50, 0.0, 0.30, 0.0, 0.7), "amizade formada": (0.0, 0.55, 0.60, 0.55, 0.60, 0.0, 0.60, 0.45, 0.4)}


@contextmanager
def _posed(w, a, b, pose):
    """a feels this about b, only while the question is asked."""
    v = w.vits[a]
    old, row = v.rel.get(b), w.story["bond"].get(f"{a}>{b}")
    try:
        if pose is not None:
            r = [0.0] * 7
            for i, z in zip(IX, pose):
                r[i] = z
            v.rel[b] = r
            x = [0.0] * 9
            x[T.DISCLOSURE], x[T.NOVELTY] = pose[7], pose[8]
            w.story["bond"][f"{a}>{b}"] = x
        yield
    finally:
        for book, k, z in ((v.rel, b, old), (w.story["bond"], f"{a}>{b}", row)):
            if z is None:
                book.pop(k, None)
            else:
                book[k] = z


def goal(w, a: str, b: str, q: float, romantic: float) -> float:
    """The habitual attraction this kind of hour can teach, repeated for ever. The formula of ``plastic.lived``."""
    v, x = w.vits[a], w.vits[b]
    good, _ = plastic.appraise(w, v, x, q, 0.5 * romantic)
    warm = romantic + (1 - romantic) * (0.30 + 0.70 * plastic.taste(w, a, b) ** 2)
    return plastic.reach(w, a, b, {"h0": 0.0}, good) * min(1.0, max(0.0, good) / 0.75) * warm


def fixed(seeds: int = 1000, ways=(*FOUR, (EVA, NILO), (NILO, EVA), (EVA, DAVI), (DAVI, EVA))) -> dict:
    w = build(0, "deep", f"v03:{GAME}", None, trace=0)
    out = {"seeds": seeds, "ways": {}}
    for a, b in ways:
        v, x = w.vits[a], w.vits[b]
        door = w.content.story.horizons.get(a, {}).get("open", {}).get(x.card["gender"], 0.0)
        out["ways"][f"{a}>{b}"] = {"can_romance": relations.can_romance(w, v, x), "drawn": clocks.may(w, v, x), "door": door, "age": [openness.asymmetry(w, v, x)[0], round(openness.asymmetry(w, v, x)[1], 3)],
                                   "row": f"{a}>{b}" in w.story["bond"], "opening": [round(v.rel_to(b)[i], 3) for i in IX], "click": [], "taste": [], "fit": [], "quality": [], "goal": {}}
    for s in range(seeds):
        w.rng.seed = s
        w.compat.clear()
        for a, b in ways:
            k = out["ways"][f"{a}>{b}"]
            k["click"].append(chemistry.click(w, a, b))
            k["taste"].append(plastic.taste(w, a, b))
            k["fit"].append(relations.compatibility(w, a, b))
            v, x = w.vits[a], w.vits[b]
            r = v.rel_to(b)
            k["quality"].append(0.16 + 0.40 * r[AFF] + 0.20 * r[TRU] - 0.55 * r[V.RESENTMENT] + 0.26 * k["fit"][-1])
            for name, pose in STATES.items():
                with _posed(w, a, b, pose):
                    for hour, q, romantic in (("conversa boa", 0.45, 0.0), ("confidência boa", 0.45, 0.45), ("encontro bom", 0.45, 0.80)):
                        k["goal"].setdefault(f"{name}|{hour}", []).append(goal(w, a, b, q, romantic))
    for k in out["ways"].values():
        n = seeds
        at = lambda xs, u: round(sorted(xs)[round(u * (n - 1))], 3)  # noqa: E731
        k["p_door"] = round(sum(c >= 0.35 for c in k["click"]) / n, 3)
        k["p_spark"] = round(sum(0.12 + 0.78 * c >= LINE for c in k["click"]) / n, 3)
        k["over"] = {g: round(sum(z >= LINE for z in xs) / n, 3) for g, xs in k["goal"].items()}
        for name in ("click", "taste", "fit", "quality"):
            k[name] = [at(k[name], u) for u in (0.1, 0.5, 0.9)]
        k["goal"] = {g: [at(xs, u) for u in (0.1, 0.5, 0.9)] for g, xs in k["goal"].items()}
    return out


# -- posed: one afternoon, one state, and what the rules make of it ------------------------------------------------------
KINDS = {"romance": lambda a: a.adult and a.group in ("romance", "social", "cuidado"), "confidência": lambda a: a.id in ("desabafar", "confidenciar"), "conversa": lambda a: a.id in ("conversar", "brincar", "ajudar", "ensinar", "debater", "fofocar")}


def bring(w, *people: str, place: str = "lugar.cafe") -> None:
    """Puts people in a room, awake and free. The day begins at dawn: without this they are asleep, and count as absent."""
    for x in people:
        v = w.vits[x]
        w.move(v, place)
        v.act, v.asleep = None, False


def posed(who: str, poses: dict[str, tuple], seeds: int = 40, over=None, back: dict | None = None, known: bool = True, urge: str = "") -> dict:
    """Chances of each kind of act, among everything ``who`` could do with these people, on meeting them in the café at half past seven.

    ``urge``: the courtship clock has already rung for this person. Without it nobody imagines a romantic step.
    Every number comes from the decision functions of the game, asked once per seed. Nobody acts. Also returns the
    largest reasons against the most likely romantic act and the chance that the other person says yes to an invitation."""
    out = {o: {k: [] for k in (*KINDS, "sim ao café", "sim ao flerte", "valor de conversar", "interesse")} | {"contra": Counter()} for o in poses}
    none = []
    for s in range(seeds):
        w = build(300 + s, "deep", f"v03:{GAME}", over, trace=0)
        w.time += 13 * 60 + 30
        v = w.vits[who]
        bring(w, who, *poses)
        for x in (v, *(w.vits[o] for o in poses)):
            x.needs[:] = [max(70.0, z) for z in x.needs]
        if known:
            for z in (who, *poses):
                for g in ("f", "m"):
                    w.story.setdefault("self", {}).setdefault(z, {})[g] = {"felt": 0.5, "known": True, "t": w.time, "by": ""}
        for o, pose in poses.items():
            for one, two, z in ((who, o, pose), (o, who, (back or {}).get(o))):
                if z is None:
                    continue
                r = w.vits[one].bond(two)
                for i, k in zip(IX, z):
                    r[i] = k
                ensure(w, one, two)
        if urge:
            w.story["urge"][f"{who}|{T.COURT}"] = [w.time, urge]
        m, every, scored, _ = deciding.survey(w, v)
        both = [(o, z) for o, z in zip(every, scored) if o.target in poses]
        every, scored = [o for o, _ in both], [z for _, z in both]
        probs = deciding.C.probabilities([x for x, _ in scored], *deciding.C.settings(w, v))
        seen = 0.0
        for o in poses:
            mine = [k for k, x in enumerate(every) if x.target == o]
            for name, test in KINDS.items():
                out[o][name].append(sum(probs[k] for k in mine if test(every[k].a)))
            love = [k for k in mine if KINDS["romance"](every[k].a)]
            seen += sum(probs[k] for k in love)
            if love:
                k = max(love, key=lambda k: probs[k])
                for _, label, z in every[k].extra:
                    if z < -0.05:
                        out[o]["contra"][label] += z / seeds
            out[o]["valor de conversar"].append(max(scored[k][0] for k in mine if every[k].a.id == "conversar"))   # raw: a share saturates with one person in the room
            out[o]["interesse"].append(options.interest(v, m, o))
            for name, act in (("sim ao café", "convidar_cafe"), ("sim ao flerte", "flertar")):
                out[o][name].append(encounters.respond(w, w.vits[o], v, w.content.actions[act])["p"])
        none.append(1.0 - seen)
    mean = lambda xs: round(sum(xs) / len(xs), 3)  # noqa: E731
    return {"ninguém": mean(none), **{o: {k: mean(x) if isinstance(x, list) else {n: round(z, 2) for n, z in x.most_common()[:-6:-1]} for k, x in d.items()} for o, d in out.items()}}


def bright(n: int, first: int = 1000, ways=((EVA, OTA), (OTA, EVA)), least: float = 0.60) -> list[int]:
    """Seeds whose fixed draw gives high chemistry both ways. Chosen before any life runs."""
    w = build(0, "deep", f"v03:{eva.ARMS['DOSSIE']}", None, trace=0)
    out, s = [], first
    while len(out) < n:
        w.rng.seed = s
        w.compat.clear()
        if all(chemistry.click(w, a, b) >= least for a, b in ways):
            out.append(s)
        s += 1
    return out


# -- script: two people, imposed hours, no city --------------------------------------------------------------------------------
def hour(w, a: str, b: str, act: str, qa: float, qb: float | None = None) -> None:
    """One hour both lived, through the same door the city uses."""
    v, x, k = w.vits[a], w.vits[b], w.content.actions[act]
    q = {a: qa, b: qa if qb is None else qb}
    for me, o in ((v, x), (x, v)):
        z = q[me.id]
        relations.change(w, me, o.id, k.good if z >= 0 else k.bad, w.p.relation_step * (0.2 + 1.5 * abs(z)) * (w.p.negativity if z < 0 else 1.0))
        relations.touch(w, me, o.id)
    fake = SimpleNamespace(id=w.new_id(), info={}, place="lugar.cafe", start=w.time, key=act)
    moves.after(w, fake, k, moves.spec(w, k), v, x, q, 1.0, [])


def night(w, *who) -> None:
    w.time += DAY
    bonds.daily(w)
    for a in who:
        relations.drift(w, w.vits[a])
    plastic.daily(w)
    pursuit.daily(w)
    views.daily(w)
    carry.daily(w)


def scripted(seed: int, a: str, b: str, weekly: float, act: str, q: float, days: int = 90, pose=None, stop: int = 0, swap=(), known=False, back: int = 0, seen_by=False) -> list:
    """Every day: seven dimensions of a about b, plus attachment, desire, hope and confidences."""
    w = build(seed, "deep", f"v03:{GAME}", None, trace=0)
    if known:
        w.story.setdefault("self", {})[a] = {"f": {"felt": 0.5, "known": True, "t": w.time, "by": ""}}
    if pose:
        for one, two in ((a, b), (b, a)):
            r = w.vits[one].bond(two)
            for i, z in zip(IX, pose):
                r[i] = z
        if pose[0] > 0:
            ensure(w, a, b)
            ensure(w, b, a)
    side = lambda x, y: [round(w.vits[x].rel_to(y)[i], 4) for i in IX] + [round(feel(w, x, y, i), 4) for i in (T.ATTACHMENT, T.DESIRE, T.HOPE, T.DISCLOSURE)]  # noqa: E731
    read = lambda: side(a, b)  # noqa: E731
    out, owed = [read()], 0.0
    with swapped(swap, w.content):
        for d in range(days):
            if not stop or d < stop or back and d >= back:
                owed += weekly / 7
                while owed >= 1:
                    owed -= 1
                    w.time += 960
                    hour(w, a, b, act, q)
                    w.time -= 960
            night(w, a, b)
            out.append(read())
    return [side(a, b), side(b, a)] if seen_by else out


def crossed(paths: list[list]) -> dict:
    """How many lives ended a script with attraction at the line, and the middle value of each dimension."""
    mid = lambda xs: round(sorted(xs)[len(xs) // 2], 3)  # noqa: E731
    return {"n": len(paths), "chegam": sum(max(d[0] for d in p) >= LINE for p in paths), "fim": [mid([p[-1][i] for p in paths]) for i in range(11)],
            "caminho": [[k, *(mid([p[k][i] for p in paths]) for i in (0, 1, 2, 3, 7, 10))] for k in range(0, len(paths[0]), 6)]}


def scripts(n: int = 16) -> dict:
    """Every script of the audit: same seeds in every line."""
    zero, book, friends = None, STATES["admiração do dossiê"][:7], STATES["amizade formada"][:7]
    seeds, out = range(200, 200 + n), {}
    for way in FOUR:
        a, b = way
        known = b == BEA or a == BEA
        for start, pose in (("do zero", zero), ("com a admiração do dossiê", book), ("com amizade formada", friends)):
            for act, weekly in (("conversar", 3), ("desabafar", 3)):
                out[f"{a}>{b}|{start}|{act} {weekly}x"] = crossed([scripted(s, a, b, weekly, act, 0.45, pose=pose, known=known) for s in seeds])
    for name in ("laco", "admira"):
        out[f"{EVA}>{BEA}|do zero|conversar 3x|{name}"] = crossed([scripted(s, EVA, BEA, 3, "conversar", 0.45, swap=(name,)) for s in seeds])
    out[f"{EVA}>{BEA}|do zero|ensinar 1x"] = crossed([scripted(s, BEA, EVA, 1, "ensinar", 0.45) for s in seeds])
    return out


def absence(n: int = 16) -> dict:
    """Thirty days of closeness, thirty of silence, thirty of meeting again. With and without a wish written at the start."""
    out = {}
    for name, att in (("sem desejo", 0.0), ("com desejo", WANT)):
        pose = (att, 0.35, 0.50, 0.35, 0.50, 0.0, 0.45)
        ps = [scripted(s, EVA, OTA, 3, "conversar", 0.45, pose=pose, stop=30, back=60) for s in range(200, 200 + n)]
        out[name] = {"dias": [0, 30, 60, 90], "valores": [[round(sorted(p[d][i] for p in ps)[n // 2], 3) for i in range(11)] for d in (0, 30, 60, 90)]}
    return out


def fallen(harm: float = 0.8, n: int = 16) -> dict:
    """What believing in a harm takes from each thing Eva feels about Beatriz, on the day and two months later without talking."""
    rows = []
    for s in range(200, 200 + n):
        w = build(s, "deep", f"v03:{GAME}", None, trace=0)
        r = w.vits[EVA].bond(BEA)
        for i, z in zip(IX, (WANT, 0.40, 0.60, 0.40, 0.60, 0.0, 0.50)):
            r[i] = z
        w.story.setdefault("self", {})[EVA] = {"f": {"felt": 0.5, "known": True, "t": w.time, "by": ""}}
        ensure(w, EVA, BEA)
        look = lambda: [round(w.vits[EVA].rel_to(BEA)[i], 3) for i in IX]  # noqa: E731
        a = look()
        carry.revise(w, w.vits[EVA], BEA, harm, "um dano a outra pessoa")
        b = look()
        for _ in range(60):
            night(w, EVA, BEA)
        rows.append([a, b, look()])
    return {"dano": harm, "momentos": ["antes", "no dia", "60 dias depois"], "valores": [[round(sorted(r[k][i] for r in rows)[n // 2], 3) for i in range(7)] for k in range(3)]}


def minds(n: int = 24) -> dict:
    """The conceptual tests of the audit, each with the pair of states that isolates the question."""
    p = lambda att=0.0, aff=0.4, adm=0.4, tr=0.35, rs=0.45, res=0.0, fam=0.5: (att, aff, adm, tr, rs, res, fam)  # noqa: E731
    ask = lambda who, poses, urge="", over=None: posed(who, poses, n, over, urge=urge)  # noqa: E731
    out = {"admira, não deseja": ask(EVA, {BEA: p(adm=0.8)}), "não admira, não deseja": ask(EVA, {BEA: p(adm=0.0)}), "confia, não deseja": ask(EVA, {BEA: p(tr=0.8)}),
           "deseja, não confia": ask(EVA, {BEA: p(att=0.6, tr=-0.3)}, BEA), "deseja e confia": ask(EVA, {BEA: p(att=0.6, tr=0.7)}, BEA),
           "deseja, desaprova": ask(EVA, {OTA: p(att=0.6, adm=0.0, rs=0.0, res=0.3)}, OTA), "deseja, aprova": ask(EVA, {OTA: p(att=0.6, adm=0.6, rs=0.6)}, OTA),
           "deseja os dois": ask(EVA, {BEA: p(att=0.6), OTA: p(att=0.6)}), "deseja os dois, vontade agora": ask(EVA, {BEA: p(att=0.6), OTA: p(att=0.6)}, OTA)}
    for who in (BEA, OTA):
        for name, k in (("sem prudência", 0.0), ("como no jogo", None), ("o dobro de prudência", 2.2)):
            out[f"{who} deseja Eva, {name}"] = ask(who, {EVA: p(att=0.6)}, EVA, None if k is None else {"age_weight": k})
    return out


def stages(n: int = 40, days: int = 120, ways=((EVA, BEA), (BEA, EVA), (EVA, OTA)), away=()) -> dict:
    """Four different things, dated one by one, with three confidences a week: noticing, finding out, being drawn, and only then imagining a step.

    Nothing is known beforehand and no orientation is changed: the discovery opens, or not, by the rules of the game."""
    out = {}
    for a, b in ways:
        rows = []
        for s in range(200, 200 + n):
            w = build(s, "deep", f"v03:{GAME}", None, trace=0)
            for who in away:
                visitors.leave(w, who, visitors.FOREVER)
            g, day, owed = w.vits[b].card["gender"], {"notou": None, "descobriu": None, "atraída": None, "imaginou um passo": None}, 0.0
            clear = clocks.may(w, w.vits[a], w.vits[b])
            for d in range(1, days + 1):
                owed += 3 / 7
                while owed >= 1:
                    owed -= 1
                    w.time += 960
                    hour(w, a, b, "desabafar", 0.45)
                    w.time -= 960
                night(w, a, b)
                now = {"notou": chemistry.noticed(w, a, b) >= LINE, "descobriu": not clear and w.story.get("self", {}).get(a, {}).get(g, {}).get("known", False), "atraída": w.vits[a].rel_to(b)[ATT] >= LINE,
                       "imaginou um passo": b in clocks.prospects(w, w.vits[a])}
                for k, z in now.items():
                    if z and day[k] is None:
                        day[k] = d
            rows.append({"seed": s, "click": round(chemistry.click(w, a, b), 3), "gosto": round(plastic.taste(w, a, b), 3), "afeto": round(w.vits[a].rel_to(b)[AFF], 3), "abre": openness.on(w) and not clear, **day})
        out[f"{a}>{b}"] = rows
    return out


def others() -> dict:
    """The same hours with Eva out of the city: the people Beatriz and Otávio talk to most among those they could love, and Vera, through whom Beatriz found out in whole lives.

    Chosen by the talks of the control, never by who would look good together. Noa stays off the scene, as Helen asked."""
    return stages(ways=((BEA, "vit.raul"), (BEA, "vit.luca"), (BEA, "vit.vera"), (OTA, "vit.nina"), (OTA, "vit.marta")), away=(EVA,))


ACTS = (("conversar", 3), ("desabafar", 3), ("confidenciar", 1), ("ajudar", 1), ("ensinar", 1), ("debater", 1), ("perguntar_passado", 1))


def emergence(n: int = 6) -> dict:
    """Two people with nothing written about each other, ninety days of one kind of hour. What each side ends up feeling.

    The pairs are everybody's, not only Eva's: two friends of the same age, a mentor and a student, two people who could never be a couple."""
    pairs = {"amizade da mesma idade": ("vit.nilo", "vit.luca"), "mentoria": (BEA, EVA), "sem romance possível": ("vit.celia", BEA), "romance possível": (OTA, "vit.celia")}
    out = {}
    for name, (a, b) in pairs.items():
        for act, weekly in ACTS:
            for swap in ((), ("laco", "admira")):
                ends = [(scripted(s, a, b, weekly, act, 0.45, swap=swap, seen_by=True)) for s in range(200, 200 + n)]
                mid = lambda xs: round(sorted(xs)[len(xs) // 2], 3)  # noqa: E731
                out[f"{name}|{act}|{'com as mudanças' if swap else 'hoje'}"] = [[mid([e[k][i] for e in ends]) for i in range(11)] for k in (0, 1)]
    return out


def retreat(n: int = 24) -> dict:
    """Both feel the same wish. One proposes, the other steps back. What is left in each of them that day and a month later."""
    out = {}
    for name, (a, b) in {"Eva propõe, Otávio recua": (EVA, OTA), "Otávio propõe, Eva recua": (OTA, EVA)}.items():
        rows = []
        for s in range(200, 200 + n):
            w = build(s, "deep", f"v03:{GAME}", None, trace=0)
            for x, y in ((a, b), (b, a)):
                r = w.vits[x].bond(y)
                for i, z in zip(IX, (0.6, 0.4, 0.45, 0.4, 0.45, 0.0, 0.5)):
                    r[i] = z
                ensure(w, x, y)
            look = lambda: [[round(w.vits[x].rel_to(y)[i], 3) for i in IX] + [round(feel(w, x, y, T.DESIRE), 3), round(feel(w, x, y, T.HOPE), 3)] for x, y in ((a, b), (b, a))]  # noqa: E731
            act = w.content.actions["convidar_cafe"]
            reply = encounters.respond(w, w.vits[b], w.vits[a], act)
            first = look()
            moves.declined(w, w.vits[a], w.vits[b], act, moves.spec(w, act), reply)
            day = look()
            wait = (w.story["wait"][f"{a}>{b}"] - w.time) / DAY
            image = dict(w.vits[b].stats.get("image", {}))
            for _ in range(30):
                night(w, a, b)
            rows.append({"p_sim": reply["p"], "motivo": min(reply["terms"], key=lambda z: z[1])[0], "espera_dias": round(wait, 1), "antes": first, "no_dia": day, "um_mes": look(), "culpa": image})
        mid = lambda k, side: [round(sorted(r[k][side][i] for r in rows)[n // 2], 3) for i in range(9)]  # noqa: E731
        out[name] = {"n": n, "chance_de_sim": round(sum(r["p_sim"] for r in rows) / n, 3), "motivos": dict(Counter(r["motivo"] for r in rows)), "espera_dias": round(sum(r["espera_dias"] for r in rows) / n, 1),
                     "quem_propôs": {k: mid(k, 0) for k in ("antes", "no_dia", "um_mes")}, "quem_recuou": {k: mid(k, 1) for k in ("antes", "no_dia", "um_mes")}}
    return out


def influence() -> dict:
    """What the weight of a difference reads: age, money, office and temper. And what it does not read: who teaches whom, and who opens doors."""
    w = build(0, "deep", f"v03:{GAME}", None, trace=0)
    ask = lambda a, b: openness.asymmetry(w, w.vits[a], w.vits[b])  # noqa: E731
    out = {"pares": {f"{a}>{b}": [ask(a, b)[0], round(ask(a, b)[1], 3), round(bonds.power_gap(w, a, b), 3)] for a, b in (*FOUR, (EVA, NILO), ("vit.noa", OTA), ("vit.luca", BEA), ("vit.ines", BEA))}}
    before = ask(EVA, BEA), ask(BEA, EVA)
    for _ in range(12):
        w.time += 960
        hour(w, BEA, EVA, "ensinar", 0.5)
        w.time -= 960
        night(w, BEA, EVA)
    w.story.setdefault("stand", {}).setdefault("owes", {})[f"{EVA}>{BEA}"] = 0.6
    out["depois de doze aulas e um favor devido"] = {"muda para Eva": ask(EVA, BEA)[1] != before[0][1], "muda para Beatriz": ask(BEA, EVA)[1] != before[1][1], "antes": [round(z[1], 3) for z in before], "depois": [round(ask(EVA, BEA)[1], 3), round(ask(BEA, EVA)[1], 3)]}
    out["chance de um sim com a dívida"] = {}
    for says, asks in ((EVA, BEA), (EVA, OTA), (BEA, EVA), (OTA, EVA)):      # the one who owes answers; then the one who is owed
        for debt, key in ((0.0, ""), (0.6, f"{says}>{asks}"), (0.6, f"{asks}>{says}")):
            line = {}
            for act in ("conversar", "convidar_cafe", "flertar", "beijar"):
                ps = []
                for s in range(300, 324):
                    w = build(s, "deep", f"v03:{GAME}", None, trace=0)
                    w.time += 13 * 60 + 30
                    for x, y in ((asks, says), (says, asks)):
                        if BEA in (x, y):                            # both already know, so that only the debt changes
                            w.story.setdefault("self", {}).setdefault(x, {})["f"] = {"felt": 0.5, "known": True, "t": w.time, "by": ""}
                        r = w.vits[x].bond(y)
                        for i, q in zip(IX, (0.25 if x == says else 0.6, 0.4, 0.45, 0.4, 0.45, 0.0, 0.5)):
                            r[i] = q
                        bring(w, x)
                        ensure(w, x, y)
                    if key:
                        w.story.setdefault("stand", {}).setdefault("owes", {})[key] = debt
                    ps.append(encounters.respond(w, w.vits[says], w.vits[asks], w.content.actions[act])["p"])
                line[act] = round(sum(ps) / len(ps), 3)
            out["chance de um sim com a dívida"][f"{says} responde a {asks}|" + ("sem dívida" if not key else "quem responde deve" if key.startswith(says) else "quem pede deve")] = line
    return out


def consent(n: int = 24) -> dict:
    """Chance of a yes to each step, by what the person who answers feels. The one who asks wants it in every line."""
    out = {}
    pose = lambda att, aff=0.4: (att, aff, 0.45, 0.4, 0.45, 0.0, 0.5)  # noqa: E731
    for name, z in (("não sente nada", 0.0), ("sente alguma coisa", 0.25), ("deseja", 0.6)):
        for asks, says in ((OTA, EVA), (EVA, OTA)):
            line = {}
            for act in ("conversar", "convidar_cafe", "flertar", "beijar"):
                ps = []
                for s in range(300, 300 + n):
                    w = build(s, "deep", f"v03:{GAME}", None, trace=0)
                    w.time += 13 * 60 + 30
                    for x, y, k in ((asks, says, 0.6), (says, asks, z)):
                        r = w.vits[x].bond(y)
                        for i, q in zip(IX, pose(k)):
                            r[i] = q
                        bring(w, x)
                        ensure(w, x, y)
                    ps.append(encounters.respond(w, w.vits[says], w.vits[asks], w.content.actions[act])["p"])
                line[act] = round(sum(ps) / n, 3)
            out[f"{says} {name}, {asks} pede"] = line
    return out


SCRIPTS = ("scripts", "absence", "fallen", "minds", "stages", "others", "emergence", "retreat", "influence", "consent")


def load(name: str) -> dict[int, dict]:
    p = HOME / f"{name}.jsonl.gz"
    if not p.exists():
        return {}
    with gzip.open(p, "rt", encoding="utf8") as f:
        return {r["seed"]: r for r in map(json.loads, f)}


def seeds_of(name: str, n: int) -> list[int]:
    return bright(n) if ARMS[name].get("seeds") == "quimica" else list(range(200, 200 + n))


def main(argv=None) -> None:
    q = argparse.ArgumentParser()
    q.add_argument("arm", nargs="*")
    q.add_argument("--jobs", type=int, default=2)
    q.add_argument("--seeds", type=int, default=12)
    q.add_argument("--days", type=int, default=60)
    q.add_argument("--fixed", type=int, nargs="?", const=1000)
    q.add_argument("--script", choices=SCRIPTS)
    q = q.parse_args(argv)
    HOME.mkdir(parents=True, exist_ok=True)
    if q.fixed:
        (HOME / "fixed.json").write_text(json.dumps(fixed(q.fixed), ensure_ascii=False, indent=1), encoding="utf8")
        return
    if q.script:
        (HOME / f"{q.script}.json").write_text(json.dumps(globals()[q.script](), ensure_ascii=False, indent=1), encoding="utf8")
        return
    with ProcessPoolExecutor(min(4, q.jobs)) as pool:
        for name in q.arm or ARMS:
            old = {s: r for s, r in load(name).items() if r["days"] == q.days}
            todo = [{"seed": s, "days": q.days, "arm": name} for s in seeds_of(name, q.seeds * (2 if name in WIDE else 1)) if s not in old]
            if not todo:
                continue
            t0 = time.perf_counter()
            rows = list(pool.map(run, todo))
            with gzip.open(HOME / f"{name}.jsonl.gz", "wt", encoding="utf8") as f:
                for r in sorted([*old.values(), *rows], key=lambda r: r["seed"]):
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"{name}: sementes {todo[0]['seed']} a {todo[-1]['seed']}, {len(todo)} vidas de {q.days} dias em {time.perf_counter() - t0:.0f} s, {sum(bool(r['problems']) for r in rows)} com problema, {sum(bool(r['barred']) for r in rows)} com par impedido", flush=True)


__all__ = ["ARMS", "acts", "run", "fixed", "scripted", "load", "world"]

if __name__ == "__main__":
    main()
