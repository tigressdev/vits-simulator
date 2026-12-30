"""One run told as a story, and two runs that start alike and stop being alike.

``telling`` runs a scenario and keeps what a reader needs about some people: what was true at
the start, the events that turned something, why each one decided what they decided, how the
bonds moved and what stayed open. ``fork`` runs two worlds from the same seed that differ in one
thing and finds the first moment at which they part. Both only read what the engine recorded.
"""
from __future__ import annotations

from .. import vocab as V
from ..simulation import engine
from ..simulation.clock import DAY, START
from ..simulation.scenario import build
from . import bonds, measures, narrator, overlay, secrets, terms as T
from .state import tie

# storyline -> pairs that carry it, the first one being its axis, and the scenarios where it is studied besides the neutral one
LINES = {
    "A": ((("vit.raul", "vit.yara"),), ("v03:YI-C", "v03:CF-A0")),
    "B": ((("vit.ivo", "vit.yara"), ("vit.raul", "vit.yara"), ("vit.ivo", "vit.marta")), ("v03:YI-C", "v03:YI-A")),
    "C": ((("vit.iris", "vit.raul"), ("vit.raul", "vit.yara")), ("v03:YI-A", "v03:IR-C")),
    "D": ((("vit.ada", "vit.iris"), ("vit.iris", "vit.raul")), ("v03:IR-F", "v03:IR-A")),
    "E": ((("vit.ada", "vit.iris"),), ("v03:IR-D",)),
    "F": ((("vit.gael", "vit.noa"), ("vit.noa", "vit.tomas")), ("v03:NG-C", "v03:NG-F")),
    "G": ((("vit.noa", "vit.tomas"),), ("v03:CF-G1", "v03:CT-G3")),
    "H": ((("vit.noa", "vit.tomas"), ("vit.eva", "vit.tomas")), ("v03:T-A", "v03:T-C")),
    "I": ((("vit.luca", "vit.nina"), ("vit.caue", "vit.nina"), ("vit.gael", "vit.nina")), ("v03:N-C", "v03:N-F")),
    "J": ((("vit.amalia", "vit.teo"),), ("v03:AT-E", "v03:AT-B")),
    "K": ((("vit.beatriz", "vit.otavio"),), ("v03:K1+K2+K3", "v03:K2")),
    "L": ((("vit.otavio", "vit.vera"),), ("v03:L1", "v03:L3")),
    "M": ((("vit.cecilia", "vit.otavio"), ("vit.otavio", "vit.vera")), ("v03:O-C", "v03:O-D")),
}
WEIGHT = {"vinculo": 9, "publico": 8, "achou": 7, "limite": 6.5, "acusacao_falsa": 7, "soube": 5.5, "passo": 6, "clima": 5.5, "carta": 6, "bolo": 5, "chegada": 5, "partida": 5, "preservado": 8, "boato": 4, "sozinho": 5, "fase": 4.2,
          "promessa": 5, "encontro": 3, "atrito": 2.2, "quase": 1.8, "espera": 2, "recusa": 1.6, "lembranca": 1.2, "contato": 1.0}
ACTS = {"tentar_reconciliacao": 6, "terminar": 8, "separar_se": 9, "encerrar_uniao": 9, "beijar": 4, "declarar_se": 6, "interrogar": 6, "contar_a_verdade": 8, "perdoar": 6, "falar_do_que_somos": 5, "combinar_exclusividade": 7,
        "assumir_em_publico": 7, "dar_dinheiro": 5, "conversa_franca": 2.5, "pedir_espaco": 6, "convidar_cafe": 2.4, "confidenciar": 4.5, "contar_boato": 2.0, "oferecer_presente": 1.8, "perguntar_passado": 1.8}


WINDOWS = 6


def line_of(sid: str) -> dict:
    return next(s for s in overlay.gather(overlay.sources()[0], "storyline") if s["id"] == sid)


# -- one run --------------------------------------------------------------------------------------------------------
def play(scenario: str, seed: int, days: int, mode: str = "deep", pairs=(), overrides=None, switches=None, tweak=None):
    """A traced world after ``days``, with a daily row for each pair, and a photograph of its first minute."""
    w = build(seed, mode, scenario, overrides, switches, trace=1, tweak=tweak)
    pairs = [p for p in pairs if p[0] in w.vits and p[1] in w.vits]
    first = {T.pair(*p): measures.couple(w, *p) for p in pairs}
    measures.watch(w, pairs)
    engine.run_days(w, days)
    return w, first


def told(w, people, limit: int = 26) -> list[dict]:
    """Turning points among some people, in order, each with its sentence. Everyday gestures enter once and carry their count."""
    people, rows, often = set(people), [], {}
    for e in w.story["log"]:
        who = e["who"]
        if not people & set(who) or e["kind"] in narrator.SILENT_KINDS:
            continue
        inside = sum(x in people for x in who) / len(who)
        key = (e["kind"], e.get("act") or e.get("what") or e.get("to") or e.get("rung") or e.get("fid") or "", *who)
        n = often[key] = often.get(key, 0) + 1
        z = ACTS.get(e.get("act"), 1.0) if e["kind"] == "contato" else WEIGHT.get(e["kind"], 1.0)
        z *= 1.0 if inside == 1 else 0.55
        z *= 1.0 if n == 1 else 0.42 if n == 2 else 0.16
        if e["kind"] == "contato" and min(e.get("q") or (0,)) < -0.2:
            z += 1.0
        rows.append((z, e, key))
    for e in w.chronicle:
        if e["kind"] == "cena" and people & set(e["vits"]) and "historia" in e["tags"]:
            by = e.get("detail", {}).get("vit", "")
            rows.append(((7.5 if by in people else 4.5) if by else 5.0 if len(people & set(e["vits"])) > 1 or len(people) == 1 else 2.5, e, ("cena", e["id"])))
    order = lambda r: (-r[0], r[1]["t"], r[1]["id"])
    best, width = [], max(1, w.time - START) / WINDOWS
    for i in range(WINDOWS):  # every part of the run is heard: a loud first week does not silence the last one
        best += sorted((r for r in rows if i * width <= r[1]["t"] - START < (i + 1) * width), key=order)[:limit // (WINDOWS + 2)]
    have = {r[1]["id"] for r in best}
    best += [r for r in sorted(rows, key=order) if r[1]["id"] not in have][:limit - len(best)]
    out = []
    for _, e, key in sorted(best, key=lambda r: (r[1]["t"], r[1]["id"])):
        if e["kind"] == "cena":
            d = e.get("detail", {})
            out.append({"id": e["id"], "day": measures.day(e["t"]), "kind": "cena", "who": e["vits"], "text": e["text"], "scene": d.get("seed", ""), "choice": d.get("label", ""), "by": d.get("vit", ""),
                        "why": [x["label"] for x in d.get("why", ())[:3]]})
            continue
        text = narrator.line(w, e)
        if text:
            out.append({"id": e["id"], "day": measures.day(e["t"]), "kind": e["kind"], "who": e["who"], "text": text, "act": e.get("act", ""), "cause": e.get("cause", ""), "times": often[key]})
    return out


def minds(w, people) -> list[dict]:
    """What each of these people believes about the guarded facts, next to what is true."""
    out = []
    for vid in people:
        for fid, k in sorted(w.story["know"].get(vid, {}).items()):
            f = secrets.fact(w, fid)
            if k["p"] >= 0.12 and secrets.kind(f) in ("caso", "romance", "familia", "parentesco"):
                out.append({"who": vid, "fact": fid, "says": secrets.saying(w, fid, k["v"]), "level": secrets.level(k), "p": round(k["p"], 2), "how": k["how"], "from": k["from"], "true": secrets.is_true(f)})
    return out


def open_ends(w, pairs) -> list[str]:
    """What the run leaves hanging, read from the state: nothing here is a prediction."""
    out = []
    for a, b in pairs:
        x, y, t = w.vits[a].name, w.vits[b].name, tie(w, a, b)
        if t is None:
            out.append(f"{x} e {y} não têm uma relação amorosa neste ponto.")
            continue
        for i in sorted(t["issues"], key=lambda i: -i["load"])[:1]:
            if i["load"] >= 0.25 and i.get("text"):
                out.append(f"Entre {x} e {y} continua um assunto: {i['text']}.")
        ab, ba = bonds.full(w, a, b), bonds.full(w, b, a)
        if t["kind"] == T.COURTSHIP and T.DATE <= t["rung"] < T.OPEN:
            out.append(f"{x} e {y} ainda não deram um nome ao que têm.")
        for p, q, one, two in ((a, b, ab, ba), (b, a, ba, ab)):
            if one["attraction"] - two["attraction"] > 0.35 and one["attraction"] > 0.4:
                out.append(f"{w.vits[p].name} quer mais do que {w.vits[q].name}.")
        for vid, o in ((a, b), (b, a)):
            fid = secrets.suspected(w, vid, o)
            if fid:
                out.append(f"{w.vits[vid].name} ainda desconfia de {w.vits[o].name}.")
    return list(dict.fromkeys(out))


def telling(scenario: str, seed: int, days: int, sid: str, mode: str = "deep", limit: int = 26, **more) -> dict:
    pairs = LINES[sid][0]
    w, first = play(scenario, seed, days, mode, pairs, **more)
    here = [p for p in pairs if T.pair(*p) in first]
    s = line_of(sid)
    people = [p for p in dict.fromkeys([*s["people"], *(x for p in here for x in p)]) if p in w.vits]
    evolution = {T.pair(*p): [[d, *[round(rows[i][j][k], 3) for j in (0, 1) for k in ("love", "trust", "attraction", "resentment")], rows[i][2], round(rows[i][3], 3), rows[i][4]] for d, rows in w.story["days"]["rows"]]
                 for i, p in enumerate(here)}
    last = {T.pair(*p): measures.couple(w, *p) for p in here}
    return {"storyline": sid, "scenario": scenario, "seed": seed, "mode": mode, "days": days, "people": people, "initial": first, "events": told(w, people, limit), "evolution": evolution,
            "climates": {k: [[measures.day(h[0]), *h[1:]] for h in w.story["tie"][k]["history"] if h[0] > START] for k in last if k in w.story["tie"]},
            "final": last, "minds": minds(w, people), "open": open_ends(w, here), "problems": engine.problems(w), "entries": len(w.story["log"])}


# -- two runs -----------------------------------------------------------------------------------------------------------
def _same(a: dict, b: dict) -> bool:
    return a["t"] == b["t"] and a["kind"] == b["kind"] and a["who"] == b["who"] and a.get("act") == b.get("act") and a.get("q") == b.get("q")


def parting(a, b, people=(), visible: bool = False) -> dict | None:
    """First entry of the log, optionally about some people, that the two worlds do not share. ``visible`` leaves thoughts and urges out."""
    pick = lambda w: [e for e in w.story["log"] if (not people or set(e["who"]) & set(people)) and not (visible and (e["kind"] in narrator.SILENT_KINDS or e["kind"] == "lembranca"))]
    A, B = pick(a), pick(b)
    for x, y in zip(A, B):
        if not _same(x, y):
            return {"index": A.index(x), "day": measures.day(min(x["t"], y["t"])), "a": _entry(a, x), "b": _entry(b, y)}
    if len(A) != len(B):
        w, e = (a, A[len(B)]) if len(A) > len(B) else (b, B[len(A)])
        return {"index": min(len(A), len(B)), "day": measures.day(e["t"]), "a": _entry(a, e) if w is a else None, "b": _entry(b, e) if w is b else None}
    return None


def _entry(w, e: dict) -> dict:
    return {"id": e["id"], "day": measures.day(e["t"]), "kind": e["kind"], "act": e.get("act", ""), "who": e["who"], "text": narrator.line(w, e) or narrator_plain(w, e)}


def narrator_plain(w, e: dict) -> str:
    """Entries the narrator keeps silent about still need a name when two runs are compared."""
    names = " e ".join(w.vits[x].name for x in e["who"] if x in w.vits)
    what = {"impulso": f"{names}: um impulso ({T.CLOCK_PT.get(e.get('clock'), '')})", "marcou": f"{names} marcaram um encontro", "sem_agenda": f"{names} não acharam um dia em comum", "contou": f"{names}: uma história passou adiante",
            "pergunta": f"{names}: uma pergunta foi feita", "vinculo": f"{names}: o vínculo mudou"}
    return what.get(e["kind"], f"{names}: {e['kind']}") + "."


def tuned(who: str = "", traits: dict | None = None, drives: dict | None = None, mood: dict | None = None, bond: list | None = None, forget=(), learn=()):
    """A change made at the first minute, before anybody acts: the only difference between the two worlds."""
    def tweak(w):
        from .state import ensure
        v = w.vits.get(who)
        if v is not None:
            for names, values, now, start in ((V.TRAITS, traits, v.traits, v.traits0), (V.DRIVES, drives, v.drives, v.drives0)):
                for k, x in (values or {}).items():
                    now[names.index(k)] = start[names.index(k)] = min(1.0, max(0.0, float(x)))
            for k, x in (mood or {}).items():
                v.emotions[V.EMOTIONS.index(k)] = min(1.0, max(0.0, float(x)))
        for b in bond or ():
            a, o = b["from"], b["to"]
            for k, x in b.items():
                if k in V.REL_IX:
                    w.vits[a].rel_to(o)[V.REL_IX[k]] = float(x)
                elif k in T.BOND_IX:
                    ensure(w, a, o)[T.BOND_IX[k]] = float(x)
        for vid, fid in forget:
            w.story["know"][vid].pop(fid, None)
        for vid, fid in learn:
            secrets.learn(w, vid, fid, 1.0, "origem", cause="hipótese do experimento", quiet=True)
    return tweak


def fork(a: dict, b: dict, seed: int, days: int, sid: str = "", pairs=(), people=()) -> dict:
    """Two worlds with the same seed. ``a`` and ``b`` hold scenario, overrides, switches, tweak and mode."""
    pairs = pairs or (LINES[sid][0] if sid else ())
    A, fa = play(seed=seed, days=days, pairs=pairs, **a)
    B, fb = play(seed=seed, days=days, pairs=pairs, **b)
    people = tuple(people) or tuple(dict.fromkeys(x for p in pairs for x in p))
    both = [p for p in pairs if T.pair(*p) in fa and T.pair(*p) in fb]
    out = {"seed": seed, "days": days, "people": list(people), "first_anywhere": parting(A, B), "first_here": parting(A, B, people, True), "worlds": []}
    for name, w, first in (("a", A, fa), ("b", B, fb)):
        out["worlds"].append({"name": name, "initial": {T.pair(*p): first[T.pair(*p)] for p in both}, "final": {T.pair(*p): measures.couple(w, *p) for p in both}, "events": told(w, people, 14),
                              "climates": {T.pair(*p): [[measures.day(h[0]), *h[1:]] for h in t["history"] if h[0] > START] for p in both if (t := tie(w, *p))}, "open": open_ends(w, both), "problems": engine.problems(w)})
    return out


__all__ = ["LINES", "telling", "fork", "tuned", "parting", "play", "told", "DAY"]
