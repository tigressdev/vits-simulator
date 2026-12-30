"""Experiments E0 to E10 of the V0.3.1 review. Paired seeds, one arm per file, resumable.

    python -m vits.experiments.v031 [--jobs 1] [--seeds 10] [--days 60] [arm ...]

Nothing here is canon. E1 to E5 change one thing at a time, E6 joins the pieces, E7 and E8 take one away.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import time
from collections import Counter

from .. import vocab as V
from ..compute.backend import CACHE
from ..simulation import engine
from ..simulation.clock import DAY
from ..simulation.scenario import build
from ..story import acts, bonds, measures, plastic, standing, terms as T
from ..story.clocks import may
from ..story.state import tie

HOME = CACHE / "v031"
FULL = "V31-P+V31-N+V31-M+V31-S"
EVA = "vit.eva"
PAIRS = tuple((f"vit.{a}", f"vit.{b}") for a, b in (("iris", "ada"), ("iris", "raul"), ("tomas", "noa"), ("tomas", "eva"), ("eva", "nilo"), ("nina", "luca"), ("nina", "caue"), ("nina", "gael"), ("amalia", "teo"), ("raul", "yara")))
FRIENDS = tuple((f"vit.{a}", f"vit.{b}") for a, b in (("eva", "beatriz"), ("eva", "iris"), ("eva", "otavio"), ("eva", "davi"), ("eva", "ines"), ("eva", "raul"), ("eva", "amalia"), ("tomas", "raul"), ("beatriz", "raul"), ("nina", "raul")))
LINE = 0.30                      # the level from which the present game lets somebody flirt


def _arms() -> dict[str, dict]:
    A = {"E0": {"branches": ""}, "E1": {"branches": "V31-P"},
         "E1-lento": {"branches": "V31-P", "overrides": {"pull_rate": 0.05, "evidence_days": 14.0}}, "E1-rapido": {"branches": "V31-P", "overrides": {"pull_rate": 0.20, "evidence_days": 35.0}},
         "E2-atual": {"branches": "EVA-W"}, "E2-revista": {"branches": "EVA-W+V31-N"},
         "E3": {"branches": "EVA-S+V31-S"}, "E4": {"branches": "V31-M"}, "E4-iris-atual": {"branches": "EVA-I"}, "E4-iris-revista": {"branches": "EVA-I+V31-M"},
         "E5": {"branches": "EVA-B+EVA-I+V31-M+V31-S"}, "E6": {"branches": FULL}, "E7": {"branches": "V31-N+V31-M+V31-S"}, "E8": {"branches": "V31-P+V31-N+V31-M"}}
    for i in range(1, 6):
        A[f"EVA-A{i}"] = {"branches": f"{FULL}+EVA-A{i}"}
    A["E6-eva"] = {"branches": f"{FULL}+EVA-W+EVA-S+EVA-B+EVA-I"}
    return A


ARMS = _arms()


def adults(w) -> list[str]:
    return [v.id for v in w.vits.values() if v.adult and v.id not in w.story["away"]]


def _photo(w) -> dict[str, float]:
    """Attraction of every eligible direction, today."""
    who = adults(w)
    return {f"{a}>{b}": round(w.vits[a].rel_to(b)[V.ATTRACTION], 3) for a in who for b in who if a != b and may(w, w.vits[a], w.vits[b])}


def _stand(w) -> dict:
    from ..economy.household import owed
    return {v: {"prestigio": round(standing.prestige(w, v), 3), "seguranca": round(standing.security(w, v), 3), "glamour": round(standing.glamour(w, w.vits[v]), 3), "saldo": w.ledger.balance(v), "deve": owed(w, v),
                "ambicao": {k: round(z, 3) for k, z in standing.ambition(w, w.vits[v]).items()}} for v in adults(w)}


def run(job: dict) -> dict:
    t0 = time.perf_counter()
    w = build(job["seed"], "deep", f"v03:{job['branches']}" if job["branches"] else "v03", job.get("overrides"), trace=0)
    opening, begin = w.time, _photo(w)
    known = {f"{b['from']}>{b['to']}" for b in w.content.story.bonds.values()} | {f"{a}>{b}" for a, x in w.content.vits.items() for b in x["bonds"]}
    ties0, first = set(w.story["tie"]), _stand(w)
    days, hands = [begin], 0
    for d in range(1, job["days"] + 1):
        engine.advance(w, opening + d * DAY)
        days.append(_photo(w))
    S = w.story
    last_met = {k: w.vits[k.split(">")[0]].met.get(k.split(">")[1]) for k in begin}
    # moves: directions whose attraction did something worth reading
    path = {}
    for k in begin:
        x = [p.get(k, 0.0) for p in days]
        if max(x) - min(x) >= 0.08 or max(x) >= LINE or tuple(k.split(">")) in PAIRS or tuple(reversed(k.split(">"))) in PAIRS:
            path[k] = x
    count, turn, evs = Counter(), Counter(), []
    for e in S["log"]:
        for c, a, b in acts.entry(e):
            count[c, a, b] += 1
        if e["kind"] in ("contato", "recusa"):
            turn[acts.classify(e["act"]), "sim" if e["kind"] == "contato" else "sem_resposta" if e.get("unanswered") else "nao"] += 1
        if e["kind"] in ("atracao", "interesse_percebido", "apoio", "limite", "passo", "vinculo"):
            evs.append([measures.day(e["t"]), e["kind"], *e["who"][:2], {k: e[k] for k in ("frm", "to", "cause", "causes", "rung", "n", "what", "amount", "source", "strings", "conditions", "expects", "days") if k in e}])
    for _, src, dst, amount, cat, _ in w.ledger.journal:
        hands += amount if src in w.vits and dst in w.vits and cat in ("ajuda particular", "apoio aos estudos", "empréstimo") else 0
    who = adults(w)
    friends = {}
    for a in who:
        for b in who:
            r = w.vits[a].rel.get(b)
            if a < b and r is not None and w.vits[a].house != w.vits[b].house:
                y = w.vits[b].rel_to(a)
                if min(r[V.AFFECTION], y[V.AFFECTION]) >= 0.30 and min(r[V.TRUST], y[V.TRUST]) >= 0.25:
                    friends[f"{a}|{b}"] = [round(min(r[V.AFFECTION], y[V.AFFECTION]), 3), T.pair(a, b) in S["tie"]]
    eva = w.vits[EVA]
    scene = next((k for k, s in w.scenes.items() if k.startswith("estudos_") and s["log"]), "")
    return {"seed": job["seed"], "days": job["days"], "path": path, "end": days[-1], "start": begin, "known": sorted(k for k in begin if k in known), "met": {k: [round((w.time - z[0]) / DAY, 1), z[1]] for k, z in last_met.items() if z},
            "pairs": {T.pair(a, b): measures.couple(w, a, b) for a, b in PAIRS}, "ties": {k: [t["kind"], t["rung"], t["climate"], k not in ties0] for k, t in S["tie"].items()},
            "count": [[*k, n] for k, n in sorted(count.items())], "turn": [[*k, n] for k, n in sorted(turn.items())], "events": evs, "friends": friends,
            "five": {f"{a}>{b}": standing.friendship(w, a, b) for p in FRIENDS for a, b in (p, p[::-1])}, "stand": [first, _stand(w)], "flow": {k: round(z) for k, z in S["flow"].items()}, "owes": S.get("stand", {}).get("owes", {}),
            "moved": hands, "eva": {"drives": [round(z, 4) for z in eva.drives], "acts": dict(eva.stats["n"]) if "n" in eva.stats else {}, "minutes": dict(eva.stats.get("min", {})), "funding": [scene, [x["choice"] for x in w.scenes[scene]["log"]]] if scene else None,
                                      "dependency": {o: round(bonds.financial_dependency(w, EVA, o), 3) for o in who if o != EVA and bonds.financial_dependency(w, EVA, o) > 0.001}, "agency": {o: round(standing.agency(w, EVA, o), 3) for o in ("vit.raul", "vit.otavio", "vit.beatriz", "vit.tomas")}},
            "pull": {k: [round(s["h"], 3), round(s["h0"], 3), s["n"]] for k, s in S.get("pull", {}).items()}, "log": len(S["log"]), "streams": len(w.rng._streams), "decisions": sum(v.stats["decisions"] for v in w.vits.values()),
            "trail": [hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:6] for p in days],
            "digest": hashlib.sha256(json.dumps(days[-1], sort_keys=True).encode()).hexdigest()[:12], "problems": engine.problems(w), "seconds": round(time.perf_counter() - t0, 2)}


def load(name: str) -> dict[int, dict]:
    p = HOME / f"{name}.jsonl.gz"
    if not p.exists():
        return {}
    out = {}
    with gzip.open(p, "rt", encoding="utf8") as f:
        try:
            for line in f:
                r = json.loads(line)
                out[r["seed"]] = r
        except (EOFError, json.JSONDecodeError):
            pass                 # a run that stopped halfway keeps what was complete
    return out


def main(argv=None) -> None:
    q = argparse.ArgumentParser()
    q.add_argument("arm", nargs="*")
    q.add_argument("--jobs", type=int, default=1)
    q.add_argument("--seeds", type=int, default=10)
    q.add_argument("--days", type=int, default=60)
    q = q.parse_args(argv)
    from ..compute import profiles
    profiles.settle_main() if hasattr(profiles, "settle_main") else None
    HOME.mkdir(parents=True, exist_ok=True)
    for name in q.arm or ARMS:
        old = {s: r for s, r in load(name).items() if r["days"] == q.days}
        todo = [{"seed": s, "days": q.days, **ARMS[name]} for s in range(q.seeds) if s not in old]
        if not todo:
            continue
        t0 = time.perf_counter()
        if q.jobs > 1:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(min(4, q.jobs)) as pool:
                rows = list(pool.map(run, todo))
        else:
            rows = map(run, todo)
        with gzip.open(HOME / f"{name}.jsonl.gz", "wt", encoding="utf8") as f:
            for r in [*old.values(), *rows]:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                f.flush()
        print(f"{name}: {len(todo)} vidas em {time.perf_counter() - t0:.0f} s, {sum(bool(r['problems']) for r in load(name).values())} com problema", flush=True)


if __name__ == "__main__":
    main()
