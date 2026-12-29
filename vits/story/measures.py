"""Numbers taken from a world with a story: day by day while it runs, or once at the end.

Reading only. Nothing here changes the world or draws a random number.
"""
from __future__ import annotations

from collections import Counter

from ..psychology import emotions
from ..simulation.clock import DAY, START, day_of
from . import bonds, phases, terms as T
from .state import tie

FOCUS = (("vit.raul", "vit.yara"), ("vit.iris", "vit.raul"), ("vit.ivo", "vit.yara"), ("vit.ada", "vit.iris"), ("vit.noa", "vit.tomas"), ("vit.eva", "vit.tomas"), ("vit.gael", "vit.noa"),
         ("vit.luca", "vit.nina"), ("vit.caue", "vit.nina"), ("vit.gael", "vit.nina"), ("vit.amalia", "vit.teo"), ("vit.ivo", "vit.marta"), ("vit.davi", "vit.ines"), ("vit.eva", "vit.nilo"))
DIMS = ("affection", "trust", "attraction", "admiration", "respect", "resentment", "attachment", "commitment", "novelty", "desire", "hope", "jealousy", "scar", "satisfaction", "love", "fear_of_loss")
PEOPLE = ("vit.raul", "vit.yara", "vit.iris", "vit.ada", "vit.noa", "vit.tomas", "vit.eva", "vit.nina", "vit.luca", "vit.caue", "vit.gael", "vit.amalia", "vit.teo", "vit.beatriz", "vit.vera", "vit.otavio",
          "vit.ines", "vit.davi", "vit.ivo", "vit.marta")
MOOD = ("satisfaction", "frustration", "loneliness", "stress", "confidence", "jealousy")


def watch(w, pairs) -> None:
    """Ask for a daily row about some pairs of people."""
    w.story["days"] = {"pairs": [list(p) for p in pairs], "rows": []}


def track(w) -> None:
    rows = []
    for a, b in w.story["days"]["pairs"]:
        t = tie(w, a, b)
        rows.append([bonds.full(w, a, b), bonds.full(w, b, a), t["climate"] if t else "", t["tension"] if t else 0.0, t["rung"] if t else 0])
    w.story["days"]["rows"].append([day_of(w.time), rows])


def day(t: int) -> float:
    """Days since the opening minute."""
    return round((t - START) / DAY, 2)


def couple(w, a: str, b: str) -> dict:
    """Both directions of a bond and the state of the tie, if there is one."""
    x, y, t = bonds.full(w, a, b), bonds.full(w, b, a), tie(w, a, b)
    out = {"ab": [round(x[k], 3) for k in DIMS], "ba": [round(y[k], 3) for k in DIMS]}
    if t:
        out |= {"kind": t["kind"], "climate": t["climate"], "rung": t["rung"], "tension": round(t["tension"], 3), "apart": t["apart"], "repairs": t["repairs"]}
    return out


def mark(w) -> dict:
    """A photograph of the couples and of the people under study."""
    from ..vocab import EMOTIONS
    ix = [EMOTIONS.index(k) for k in MOOD]
    pairs = {T.pair(a, b): couple(w, a, b) for a, b in FOCUS}
    for key, t in sorted(w.story["tie"].items()):
        if key not in pairs:
            pairs[key] = couple(w, t["a"], t["b"])
    mood = {}
    for vid in PEOPLE:
        e = emotions.at(w.vits[vid], w.time)
        mood[vid] = [round(e[i], 3) for i in ix]
    return {"day": day(w.time), "pairs": pairs, "mood": mood}


def account(w) -> dict:
    """Everything that happened between people, as compact rows a study can count."""
    S = w.story
    deeds, known, solo, turns = Counter(), [], Counter(), []
    for e in S["log"]:
        k, who = e["kind"], e["who"]
        if k == "contato":
            q = e.get("q") or (0, 0)
            deeds[e["act"], who[0], who[1], "sim" if q[1] >= 0 else "mal"] += 1
        elif k == "recusa":
            deeds[e["act"], who[0], who[1], "sem_resposta" if e.get("unanswered") else "nao"] += 1
        elif k == "impulso":
            deeds["impulso:" + e["clock"], who[0], who[1], ""] += 1
        elif k == "encontro":
            deeds["encontro", who[0], who[1], "sim" if min(e.get("q") or (0, 0)) >= 0 else "mal"] += 1
        elif k == "soube":
            known.append([day(e["t"]), who[0], e["fid"], e["level"], e["how"], e.get("src", ""), e.get("true", True)])
        elif k in ("clima", "passo", "vinculo", "publico", "acusacao_falsa", "boato", "limite", "chegada", "partida", "preservado", "bolo"):
            turns.append([day(e["t"]), k, *who, e.get("to", e.get("rung", e.get("fid", ""))), e["cause"]])
        else:
            solo[k, who[0]] += 1
    count = {k: n for k, n in S["count"].items() if not k.startswith(("vez:", "nao:", "sossego:", "so:", "firme"))}
    courts = [[day(e["t"]), *e["who"]] for e in S["log"] if e["kind"] == "impulso" and e["clock"] == T.COURT]
    return {"deeds": [[*k, n] for k, n in sorted(deeds.items())], "solo": [[*k, n] for k, n in sorted(solo.items())], "known": known, "turns": turns, "courts": courts, "count": count, "log": len(S["log"]), "path": len(S["path"]),
            "phases": {v: {"spent": phases.spent(w, v), "pattern": phases.pattern(w, v), "walk": [[day(e["t"]), e["frm"], e["to"], e["cause"]] for e in S["log"] if e["kind"] == "fase" and e["who"][0] == v]} for v in S.get("phase", ())},
            "ties": {k: {"kind": t["kind"], "history": [[day(h[0]), *h[1:]] for h in t["history"]]} for k, t in sorted(S["tie"].items())}}
