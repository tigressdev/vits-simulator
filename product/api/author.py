"""The Author Lab: everything the game hides, for the person who writes it. Read only, in English, behind its own switch."""
from __future__ import annotations

import json
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

from vits import __version__, vocab as V
from vits.api import views as lab
from vits.behavior import deciding
from vits.simulation import snapshot
from vits.society import politics, relations
from vits.story import bonds, chemistry, clocks, pursuit, terms as T
from vits.story.state import mate, tie

from .. import civic
from ..localisation import dossiers, words as W
from . import people as P, views as X

PARTS = {"money": "Money", "principles": "Principles", "information": "Information", "social": "Social influence"}
STRATEGY = {"mista": "mixed", "softmax": "softmax", "max": "always the best", "epsilon": "epsilon", "satisficing": "good enough"}
WEIGHTS = (1.0, 1.0, .8, .6)


@lru_cache(maxsize=1)
def archive() -> dict:
    """Volumes II and III of the Story Bible: recorded studies and proposed experiments."""
    return json.loads((Path(__file__).parents[1] / "archive/archive.json").read_text(encoding="utf8"))


def why(en, rows) -> list[dict]:
    return [{"label": en.label(x["label"]), "value": round(x["v"], 3)} for x in rows]


def sheet(w, en, vid: str) -> dict:
    v = w.vits[vid]
    raw = lab.vit(w, vid)
    menu = deciding.menu(w, v)
    log = []
    for e in reversed(v.log[-25:]):
        rows = e.get("why") or []
        rows = [{"label": r[0], "v": r[1]} if isinstance(r, (list, tuple)) else r for r in rows]
        log.append({"when": P.stamp(e["t"]), "label": X.act_label(e.get("act", ""), e.get("target", "")) if e.get("act") in W.ACTIONS else "An answer" if e["kind"] == "resposta" else "A decision", "by": "player" if e.get("by") == "jogador" else "person", "score": e.get("score"), "p": e.get("p"), "among": e.get("n"),
                    "why": why(en, rows)[:6], "others": [{"label": X.act_label(o["act"], o.get("target", "")), "score": o["score"], "p": o["p"]} for o in e.get("others", ())]})
    support = (w.politics.get("civic") or {}).get("support", {})
    return {"person": {"id": vid, "name": W.PEOPLE[vid], "house": v.house, "age": v.age, "face": P.face(w, v), "epithet": dossiers()[vid]["epithet"], "question": dossiers()[vid]["question"]}, "where": P.place(v.place) if v.place else "On the way", "doing": P.activity(w, v),
            "traits": [{"id": x["id"], "name": W.TRAITS.get(x["id"], x["id"]), "value": x["value"], "start": x["start"]} for x in raw["traits"]], "drives": [{"id": x["id"], "name": W.DRIVES[x["id"]], **{k: x[k] for k in ("value", "start", "satiation", "push")}} for x in raw["drives"]],
            "feelings": [{"id": x["id"], "name": W.EMOTIONS[x["id"]], "value": x["value"], "rest": x["rest"]} for x in raw["feelings"]], "needs": [{"id": x["id"], "name": W.NEEDS[x["id"]], "value": x["value"], "left": x["left"]} for x in raw["needs"]],
            "choice": raw["choice"] | {"strategy": STRATEGY.get(raw["choice"]["strategy"], "other")}, "options": [{"label": X.act_label(o["act"], o["target"]), "act": o["act"], "target": o["target"], "score": o["score"], "p": o["p"], "why": why(en, o["why"])} for o in menu["options"][:14] if o["act"] in W.ACTIONS], "decisions": log, "ballot": ballot(w, vid),
            "movement": civic.MOVEMENTS[support[vid]] if vid in support else None, "memories": [X.memory(w, en, m) | {"valence": round(m["val"], 2)} for m in sorted(v.memories, key=lambda m: -m["t"])[:60]],
            "secrets": [X.secret(w, en, v, f) for f in v.knows], "relations": [{"id": o, "name": W.PEOPLE[o], "to": X.gauge(v.rel_to(o)), "back": X.gauge(w.vits[o].rel_to(vid))} for o in sorted(set(v.rel) | {x.id for x in w.vits.values() if vid in x.rel}, key=lambda o: -abs(v.rel_to(o)[0]))]}


def ballot(w, vid: str, weights=None) -> dict | None:
    """Live preference for the station, and how it would read under other weights. Nothing is written to the world."""
    v = w.vits[vid]
    if not v.politics:
        return None
    pref, k = politics.preference(w, v), [x / y for x, y in zip(weights or WEIGHTS, WEIGHTS)]
    rows, keys = [], list(next(iter(pref.values()))["parts"])
    for o in politics.OPTIONS:
        parts = [pref[o]["parts"][key] * (k[i] if i < len(k) else 1) for i, key in enumerate(keys)]
        rows.append({"id": o, "name": W.VOTES[o], "parts": [round(x, 3) for x in parts], "total": round(sum(parts), 3)})
    import math
    top = max(r["total"] for r in rows)
    mass = [math.exp((r["total"] - top) / politics.VOTE_NOISE) for r in rows]
    for r, m in zip(rows, mass):
        r["chance"] = round(m / sum(mass), 4)
    return {"parts": [PARTS.get(x, x.replace("_", " ").capitalize()) for x in keys], "weights": list(weights or WEIGHTS), "rows": rows, "voted": W.VOTES.get(v.voted, "") if v.voted else "", "axes": {a: round(v.politics[a], 2) for a in V.POLITICS}}


def barriers(w, a: str, b: str) -> list[str]:
    """Everything that stands between a and a romance with b, in one direction."""
    x, y, out = w.vits[a], w.vits[b], []
    if not (x.adult and y.adult):
        return ["Not both adults: never possible"]
    if P.kin(w, a, b) not in ("", "wife", "husband"):
        return [f"Family: {P.kin(w, a, b)}"]
    if not relations.can_romance(w, x, y):
        out.append("Excluded by the author’s rules")
    elif not clocks.may(w, x, y):
        out.append(f"{W.PEOPLE[a]} is not drawn to {W.PEOPLE[b]}: orientation or fixed taste")
    wait = w.story["wait"].get(f"{a}>{b}", 0)
    if wait > w.time:
        out.append(f"{W.PEOPLE[b]} asked for space until {P.stamp(wait)['weekday']} {P.stamp(wait)['time']}")
    if pursuit.resting(w, a, b):
        out.append(f"{W.PEOPLE[a]} has stopped trying for now")
    m = mate(w, a)
    if m and m != b:
        out.append(f"{W.PEOPLE[a]} is with {W.PEOPLE[m]}")
    if x.rel_to(b)[V.ATTRACTION] < .3:
        out.append(f"Attraction {x.rel_to(b)[V.ATTRACTION]:.2f}, below the .30 at which a person starts to look for another")
    return out


def pair(w, en, a: str, b: str) -> dict:
    """Two directions side by side, never averaged."""
    def side(x, y):
        full = bonds.full(w, x, y)
        chem = None
        if chemistry.on(w) and clocks.may(w, w.vits[x], w.vits[y]):
            chem = {"Chemistry once noticed": round(chemistry.click(w, x, y), 3), "Noticed so far": round(chemistry.noticed(w, x, y), 3), "Felt so far": round(chemistry.level(w, x, y), 3), "Rank among everybody": round(chemistry.rank(w, x, y), 3)}
        return {"id": x, "name": W.PEOPLE[x], "feelings": X.gauge(w.vits[x].rel_to(y)), "depth": [{"name": W.BONDS[k], "value": full[k]} for k in W.BONDS if k in full], "chemistry": chem, "barriers": barriers(w, x, y)}
    t = tie(w, a, b)
    return {"a": side(a, b), "b": side(b, a), "tie": {"kind": W.TIES.get(t["kind"], ""), "climate": W.CLIMATES.get(t["climate"], ""), "step": W.RUNGS[min(t["rung"], 7)], "public": t["public"], "tension": round(t["tension"], 3), "warmth": round(t["warmth"], 3)} if t else None,
            "events": [X.event(w, en, e) for e in reversed(w.chronicle) if a in e["vits"] and b in e["vits"]][:25]}


def overview(w, en, meta: dict) -> dict:
    s = w.politics.get("civic")
    return {"seed": w.seed, "time": P.stamp(w.time), "minutes": w.time, "engine": __version__, "schema": snapshot.SCHEMA, "mode": w.mode, "scenario": w.scenario, "strategy": STRATEGY.get(w.strategy, "other"), "autonomy": w.autonomy, "digest": snapshot.digest(w), "events": w.agenda.processed, "commands": len(w.commands),
            "mechanisms": dict(w.on), "options": {"auction": meta["auction"], "route": meta["route"], "model": meta["model"]}, "civic": asdict(civic.Model(**s["model"]) if "model" in s else civic.REFERENCE) if s else None,
            "sympathies": {W.PEOPLE[k]: civic.MOVEMENTS[i] for k, i in s["support"].items()} if s else {}, "recent": [X.event(w, en, e) for e in reversed(w.chronicle[-60:])],
            "ties": [{"a": W.PEOPLE[t["a"]], "b": W.PEOPLE[t["b"]], "kind": W.TIES.get(t["kind"], ""), "climate": W.CLIMATES.get(t["climate"], ""), "step": W.RUNGS[min(t["rung"], 7)], "public": t["public"]} for t in w.story["tie"].values() if t["kind"] != T.NONE]}


def export(w, en, meta: dict) -> dict:
    """Diagnostics as a file. No snapshot, no key, no path of the machine."""
    return {"kind": "vits.diagnostics", "version": 1, "overview": overview(w, en, meta), "people": {k: sheet(w, en, k) for k in w.vits}, "republic": X.republic(w, en), "choices": meta["choices"]}
