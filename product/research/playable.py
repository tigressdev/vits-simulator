"""EXP-P01 to EXP-P11: small paired studies of the playable edition. python -m product.research.playable [processes]

Three seeds (42, 7, 2026) in every condition, one week each, at most two processes. Nothing is tuned towards a couple or a
political result: the same worlds are read for every question. Three seeds show what may happen, never how often.
"""
from __future__ import annotations

import json
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from vits import vocab as V
from vits.simulation import engine, snapshot

from .. import civic
from ..api import author as A, game as G, people as P, views as X
from ..localisation import english, words as W

SEEDS = (42, 7, 2026)
OUT = Path(__file__).parents[2] / "reports/v05/experiments.json"
EVA, BEA, OTT, IRI, ROD, YVO, TOM = "vit.eva", "vit.beatriz", "vit.otavio", "vit.iris", "vit.raul", "vit.yara", "vit.tomas"
KEY = (EVA, BEA, OTT, IRI, ROD, YVO, TOM)
FEEL = ("affection", "trust", "attraction", "respect", "admiration", "resentment", "familiarity")
IX = {"affection": V.AFFECTION, "trust": V.TRUST, "attraction": V.ATTRACTION, "respect": V.RESPECT, "admiration": V.ADMIRATION, "resentment": V.RESENTMENT, "familiarity": V.FAMILIARITY}
CASES = {
    "court, rent unpaid": ("court", replace(civic.BALANCED, name="balanced, rent unpaid", rent_paid=False)),
    "court, signed by David": ("court", replace(civic.BALANCED, name="balanced, signed by David", signature="davi")),
    "court, signed by nobody": ("court", replace(civic.BALANCED, name="balanced, signed by nobody", signature="nobody")),
}


def settle_question(w, meta, rng) -> None:
    """A stand-in for a player: any possible answer with equal chance, never leaving it to the person."""
    q = X.question(w, english(w.content))
    G.command(w, meta, {"type": "answer", "option": rng.choice([o["id"] for o in q["options"] if o["available"]])})


def live(w, meta, until, rng) -> None:
    while w.time < until:
        if w.pending:
            settle_question(w, meta, rng)
        else:
            left = until - w.time
            G.command(w, meta, {"type": "advance", "minutes": next((s for s in reversed(G.STEPS) if s <= left), 15)})


def bare(w) -> str:
    """Digest of the lives alone, without whom the player accompanies or what the trace keeps."""
    return json.dumps([[k, v.place, list(v.drives), sorted((o, list(r)) for o, r in v.rel.items()), len(v.memories), w.ledger.balance(k)] for k, v in sorted(w.vits.items())] + [[h, w.ledger.balance(h)] for h in w.houses])


def feel(w, a, b):
    r = w.vits[a].rel_to(b)
    return {k: round(r[IX[k]], 3) for k in FEEL}


def ties(w):
    return [{"a": t["a"], "b": t["b"], "kind": W.TIES.get(t["kind"], ""), "climate": W.CLIMATES.get(t["climate"], ""), "step": W.RUNGS[min(t["rung"], 7)], "rung": t["rung"], "public": t["public"]} for t in w.story["tie"].values()]


def read(w, meta, start) -> dict:
    en, rep = english(w.content), civic.report(w)
    votes = X.republic(w, en)
    out = {"problems": engine.problems(w), "digest": snapshot.digest(w), "result": votes["result"], "turnout": votes["turnout"], "votes": {o["name"]: o["votes"] for o in votes["options"]}, "polls": [p["shares"] for p in votes["polls"]],
           "cash": {W.HOUSES[h]: [start["cash"][h] / 100, w.ledger.balance(h) / 100] for h in W.HOUSES}, "civic": {k: rep[k] for k in ("history", "output", "pay", "rent")} if rep else None,
           "sympathies": {W.PEOPLE[k]: civic.MOVEMENTS[i] for k, i in w.politics["civic"]["support"].items()} if rep else {}, "ballots": {W.PEOPLE[k]: W.VOTES.get(v.voted, "") for k, v in w.vits.items() if v.adult}, "ties": {"start": start["ties"], "end": ties(w)}, "people": {}}
    for k in KEY:
        me, moved = w.vits[k], []
        for o in me.rel:
            a, b = start["rel"][k].get(o, [0.0] * 7), me.rel_to(o)
            d = (b[V.AFFECTION] - a[V.AFFECTION]) + .7 * (b[V.TRUST] - a[V.TRUST]) - .8 * (b[V.RESENTMENT] - a[V.RESENTMENT])
            moved.append((round(d, 3), o))
        moved.sort()
        seen = [e for e in w.chronicle if k in e["vits"]]
        acts = {}
        for e in seen:
            n = e.get("data", {}).get("act") or e["kind"]
            acts[n] = acts.get(n, 0) + 1
        out["people"][W.PEOPLE[k]] = {"closer": [[W.PEOPLE[o], d] for d, o in moved[::-1][:3] if d > .02], "further": [[W.PEOPLE[o], d] for d, o in moved[:3] if d < -.02], "events": len(seen), "acts": dict(sorted(acts.items(), key=lambda x: -x[1])[:8]), "mood": P.mood(w, me)["word"], "purse": w.ledger.balance(k) / 100, "drives": [[W.DRIVES[V.DRIVES[i]], round(me.drives[i], 2)] for i in sorted(range(len(V.DRIVES)), key=lambda i: -me.drives[i])[:3]],
                                      "moments": [f"{P.stamp(e['t'])['weekday']} {P.stamp(e['t'])['time']}. {x['headline']}: {x['text']}" for e in sorted(sorted(seen, key=lambda e: -e["weight"])[:9], key=lambda e: e["t"]) for x in [X.event(w, en, e)]]}
    return out


def pairs_of(w) -> list[tuple[str, str]]:
    got = {(EVA, BEA), (EVA, TOM), (EVA, ROD), (EVA, "vit.nilo"), (ROD, YVO), (OTT, BEA)}
    for t in w.story["tie"].values():
        if {t["a"], t["b"]} & set(KEY):
            got.add((t["a"], t["b"]))
    for k in (OTT, TOM, IRI, BEA):
        for o in sorted((o for o in w.vits if o != k and w.vits[o].adult and not P.kin(w, k, o)), key=lambda o: -w.vits[k].rel_to(o)[V.ATTRACTION])[:3]:
            got.add((k, o))
    return sorted(got)


def run(job) -> dict:
    name, seed, who, level, route, model, auction = job
    t = time.perf_counter()
    w, meta = G.begin(who, level, seed, "base", auction, "reference")
    if route != "base":
        civic.open_week(w, route, model)
        meta["route"] = route
    start = {"cash": {h: w.ledger.balance(h) for h in W.HOUSES}, "rel": {k: {o: list(r) for o, r in v.rel.items()} for k, v in w.vits.items()}, "ties": ties(w)}
    rng = random.Random(f"player-{seed}")
    live(w, meta, X.WEEK, rng)
    while w.pending:
        settle_question(w, meta, rng)
    out = {"name": name, "seed": seed, "who": W.PEOPLE[who], "level": level, "route": route, "model": asdict(model) if route != "base" else None, "auction": auction, "seconds": round(time.perf_counter() - t, 1), **read(w, meta, start), "choices": [[c["title"], c["label"], c["when"]["weekday"]] for c in meta["choices"]]}
    out["pairs"] = []
    for a, b in pairs_of(w):
        first = start["rel"][a].get(b, [0.0] * 7), start["rel"][b].get(a, [0.0] * 7)
        out["pairs"].append({"a": W.PEOPLE[a], "b": W.PEOPLE[b], "before": [{k: round(r[IX[k]], 3) for k in FEEL} for r in first], "after": [feel(w, a, b), feel(w, b, a)], "barriers": [A.barriers(w, a, b), A.barriers(w, b, a)], "met": sum(a in e["vits"] and b in e["vits"] for e in w.chronicle)})
    return out


def continuation(seed) -> dict:
    """EXP-P09: three days, save, and the same four remaining days with and without the save."""
    w, meta = G.begin(EVA, "hybrid", seed, "private", True, "balanced")
    rng = random.Random(seed)
    live(w, meta, 3 * 1440, rng)
    text, state = snapshot.to_json(w), rng.getstate()
    w2, _ = snapshot.load(text)
    meta2, rng2 = json.loads(json.dumps(meta)), random.Random()
    rng2.setstate(state)
    same, days = [snapshot.digest(w) == snapshot.digest(w2)], []
    for day in range(4, 8):
        live(w, meta, day * 1440, rng)
        live(w2, meta2, day * 1440, rng2)
        same.append(snapshot.digest(w) == snapshot.digest(w2))
        days.append(snapshot.digest(w))
    return {"seed": seed, "pending_at_save": "pending" in text and bool(json.loads(text).get("pending")), "identical": same, "digests": days, "choices": len(meta["choices"])}


def switching(seed) -> dict:
    """EXP-P10: the week of somebody accompanied by nobody else, against the same week with a switch every day."""
    a, ma = G.begin(EVA, "autonomous", seed, "base", False, "reference")
    b, mb = G.begin(EVA, "autonomous", seed, "base", False, "reference")
    en, order, leaks, pages = english(a.content), [EVA, BEA, IRI, OTT, ROD, TOM, YVO], [], []
    for day, who in enumerate(order, 1):
        if who != b.focus:
            before = bare(b)
            G.command(b, mb, {"type": "switch", "person": who})
            leaks += [] if bare(b) == before else [f"switch to {who} moved the world"]
        for w, m in ((a, ma), (b, mb)):
            G.command(w, m, {"type": "advance", "minutes": 1440}) if w.time + 1440 <= X.WEEK else live(w, m, X.WEEK, random.Random(0))
        me, mem = b.vits[who], X.memories(b, en)["memories"]
        mine = {en.memory(m) for m in me.memories}
        leaks += [f"{who} reads a memory of somebody else" for m in mem if m["text"] not in mine]
        leaks += [f"{who} sees a private event" for d in X.gazette(b, en)["days"] for e in d["personal"] if who not in e["people"]]
        pages.append(len(mem))
    return {"seed": seed, "same_lives": bare(a) == bare(b), "leaks": leaks, "memories_shown": pages}


def jobs() -> list[tuple]:
    out = []
    for s in SEEDS:
        out += [("autonomous", s, EVA, "autonomous", "base", civic.REFERENCE, False), ("hybrid", s, EVA, "hybrid", "base", civic.REFERENCE, False), ("auction", s, EVA, "autonomous", "base", civic.REFERENCE, True), ("auction hybrid", s, EVA, "hybrid", "base", civic.REFERENCE, True)]
        out += [(f"{r}, {m.name}", s, EVA, "autonomous", r, m, False) for r in civic.ROUTES for m in (civic.REFERENCE, civic.BALANCED)]
        out += [(n, s, EVA, "autonomous", r, m, False) for n, (r, m) in CASES.items()]
    return out


def main(processes: int = 2) -> None:
    began = time.time()
    with ProcessPoolExecutor(min(processes, 2)) as pool:
        runs, p09, p10 = pool.map(run, jobs()), pool.map(continuation, SEEDS), pool.map(switching, SEEDS)
        runs, p09, p10 = list(runs), list(p09), list(p10)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"seeds": SEEDS, "processes": min(processes, 2), "seconds": round(time.time() - began), "runs": runs, "P09": p09, "P10": p10}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf8", newline="\n")
    print(f"{len(runs)} weeks in {time.time() - began:.0f} s; problems: {sum(len(r['problems']) for r in runs)}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
