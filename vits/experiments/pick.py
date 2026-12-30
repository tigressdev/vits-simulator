"""Chooses which runs are worth reading, by rule, and replays them with full explanations.

Three per storyline, chosen from finished runs at day 60:

- ``frequente``: among the runs of the neutral scenario that ended in the most common state, the
  one closest to all the others (the medoid).
- ``incomum``: the medoid of the rarest ending of the neutral scenario. If every run ended alike,
  the run farthest from the others.
- ``transformacao``: over the neutral scenario and the scenarios written for the storyline, the
  run in which bonds and moods moved most, counting changes of phase and time in crisis.

Nobody reads the runs before choosing. The replay must reproduce the numbers of the stored run,
and the file says so.

    python -m vits.experiments.pick [letters] [--jobs N]
"""
from __future__ import annotations

import json
import math
import time
from collections import Counter

from ..compute.backend import ROOT
from ..story import trajectories as tr, terms as T
from ..story.measures import PEOPLE
from ..story.overlay import parse
from . import romance_study as Q
from .stats import mean, sd

DAY, HOME = 60, ROOT / "stories" / "v03" / "representative_trajectories"
FEEL = ("love", "trust", "attraction", "resentment", "attachment", "hope")
WAYS = ("frequente", "incomum", "transformacao")
# line -> world b, against the neutral city (or against world a): the counterfactuals told in the Chronicles
FORKS = {"A": ("v03", "v03:YI-C"), "B": ("v03", "v03:CF-A0"), "C": ("v03", "v03:IR-C"), "D": ("v03", "v03:IR-F"), "E": ("v03", "v03:IR-E"), "F": ("v03", "v03:CF-NG0"), "G": ("v03", "v03:CF-G1"),
         "H": ("v03", "v03:CF-T1"), "I": ("v03", "v03:CF-N0"), "J": ("v03", "v03:CF-AT0"), "K": ("v03", "v03:K1"), "L": ("v03:L1", "v03:L2"), "M": ("v03", "v03:O-C")}


def arm_of(scenario: str) -> str:
    """Name of the stored arm that ran a scenario as it is, or nothing."""
    from .romance import arms
    want = set(parse(scenario))
    return next((k for k, a in arms().items() if not ({"overrides", "transplant"} & set(a)) and set(parse(a["scenario"])) == want and k != "base180"), "")


def pairs_in(r: dict, sid: str) -> list[str]:
    have = Q.at(r, DAY)["pairs"]
    return [k for k in (T.pair(*p) for p in tr.LINES[sid][0]) if k in have]


def band(rung: int) -> str:
    return "nada" if rung < T.FLIRT else "aproximação" if rung < T.KISS else "envolvimento" if rung < T.OPEN else "às claras"


def ending(r: dict, sid: str, people) -> tuple:
    """The state in which a run leaves the storyline: what the couple is and in what phase, or, where there is no couple, what its people decided."""
    out = [(k, p.get("kind", ""), p.get("climate", ""), band(p.get("rung") or 0)) for k in pairs_in(r, sid) for p in [Q.at(r, DAY)["pairs"][k]]]
    if not out or sid in "KLM":
        out += sorted((s, k, c) for d, s, k, who, c, _ in r["picks"] if who in people[:1] and d <= DAY)
    return tuple(out)


def vector(r: dict, sid: str, people) -> list[float]:
    m, out = Q.at(r, DAY), []
    for p in tr.LINES[sid][0]:
        k = T.pair(*p)
        q = m["pairs"].get(k)
        for side in ("ab", "ba"):
            out += [q[side][Q.IX[d]] if q else 0.0 for d in FEEL]
    for v in people:
        if v in m["mood"]:
            out += m["mood"][v]
    return out


def scaled(rows: list[list[float]]) -> list[list[float]]:
    cols = list(zip(*rows))
    s = [(mean(c), sd(c) or 1.0) for c in cols]
    return [[(x - m) / d for x, (m, d) in zip(r, s)] for r in rows]


def medoid(rows, among) -> int:
    return min(among, key=lambda i: (sum(math.dist(rows[i], rows[j]) for j in among), i))


def movement(r: dict, sid: str, people) -> float:
    """How much the story moved between day 7 and day 60, plus its changes of phase and its crises."""
    a, b, z = Q.at(r, 7), Q.at(r, DAY), 0.0
    for k in pairs_in(r, sid):
        p, q = a["pairs"].get(k), b["pairs"][k]
        if p:
            z += sum(abs(q[s][Q.IX[d]] - p[s][Q.IX[d]]) for s in ("ab", "ba") for d in FEEL)
        phases = [h for h in r["ties"].get(k, {"history": []})["history"] if h[1] in ("clima", "vinculo") and 0 < h[0] <= DAY]
        z += 0.12 * min(len(phases), 10) + 1.2 * Q.share_in(r, k, Q.TROUBLE, DAY)
    z += 0.6 * sum(abs(x - y) for v in people if v in b["mood"] and v in PEOPLE for x, y in zip(a["mood"][v], b["mood"][v]))
    return z


def choose(sid: str) -> list[dict]:
    people = tr.line_of(sid)["people"]
    base = [r for r in Q.runs("base").values() if not r["problems"]]
    ends = [ending(r, sid, people) for r in base]
    count = Counter(ends)
    X = scaled([vector(r, sid, people) for r in base])
    common = count.most_common()
    usual = [i for i, e in enumerate(ends) if e == common[0][0]]
    first = medoid(X, usual)
    if len(count) > 1:
        rare = min(count, key=lambda e: (count[e], str(e)))
        second = medoid(X, [i for i, e in enumerate(ends) if e == rare])
        how = f"final que apareceu em {count[rare]} de {len(base)} vidas do cenário neutro"
    else:
        second = max(range(len(base)), key=lambda i: (sum(math.dist(X[i], x) for x in X), -i))
        how = f"todas as {len(base)} vidas terminaram no mesmo estado; esta é a mais distante das outras"
    out = [{"way": "frequente", "scenario": "v03", "arm": "base", "seed": base[first]["seed"], "why": f"final mais comum, em {common[0][1]} de {len(base)} vidas do cenário neutro; a mais próxima de todas as que terminaram assim"},
           {"way": "incomum", "scenario": "v03", "arm": "base", "seed": base[second]["seed"], "why": how}]
    pool = [("v03", "base", r) for r in base if r["seed"] not in (out[0]["seed"], out[1]["seed"])]
    for s in tr.LINES[sid][1]:
        pool += [(s, arm_of(s), r) for r in Q.runs(arm_of(s)).values() if arm_of(s) and not r["problems"]]
    s, a, r = max(pool, key=lambda z: (movement(z[2], sid, people), -z[2]["seed"]))
    out.append({"way": "transformacao", "scenario": s, "arm": a, "seed": r["seed"], "why": f"maior mudança entre {len(pool)} vidas de {1 + len(tr.LINES[sid][1])} cenários"})
    return out


def replay(job: dict) -> dict:
    out = tr.telling(job["scenario"], job["seed"], DAY, job["sid"], limit=30)
    r = Q.runs(job["arm"])[job["seed"]]
    kept = Q.at(r, DAY)["pairs"]
    out["matches_stored_run"] = all(out["final"][k]["ab"] == kept[k]["ab"] and out["final"][k]["ba"] == kept[k]["ba"] for k in out["final"] if k in kept)
    return {**out, "way": job["way"], "chosen": job["why"]}


def compare(job: dict) -> dict:
    a, b = FORKS[job["sid"]]
    out = tr.fork({"scenario": a}, {"scenario": b}, job["seed"], job["days"], job["sid"])
    return {**out, "storyline": job["sid"], "titles": [Q.branch_title("+".join(parse(x)) or "base") for x in (a, b)], "scenarios": [a, b]}


def work(job: dict) -> dict:
    return compare(job) if job["do"] == "fork" else replay(job)


def save(path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8", newline="\n")


def execute(lines: str = "", jobs: int | None = None, days: int = 45, ways=(*WAYS, "contrafactual")) -> None:
    from .runner import Pool
    todo, t0 = [], time.time()
    for sid in lines or tr.LINES:
        chosen = choose(sid)
        todo += [{"do": "tell", "sid": sid, **c} for c in chosen if c["way"] in ways]
        if "contrafactual" in ways:
            todo.append({"do": "fork", "sid": sid, "seed": chosen[0]["seed"], "days": days})
    with Pool(jobs) as pool:
        for i, out in pool.stream(work, todo):
            j = todo[i]
            if j["do"] == "fork":
                save(ROOT / "stories" / "v03" / "counterfactuals" / f"{j['sid']}.json", out)
            else:
                save(HOME / f"{j['sid']}_{j['way']}.json", out)
            print(j["sid"], j.get("way", "contrafactual"), j.get("scenario", ""), j["seed"], "ok" if out.get("matches_stored_run", True) else "NÃO REPRODUZ", f"{time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(prog="python -m vits.experiments.pick")
    ap.add_argument("lines", nargs="?", default="")
    ap.add_argument("--jobs", type=int, default=None)
    ap.add_argument("--ways", nargs="+", default=(*WAYS, "contrafactual"), choices=(*WAYS, "contrafactual"), help="as duas primeiras só dependem do cenário neutro")
    got = ap.parse_args()
    execute(got.lines.upper(), got.jobs, ways=got.ways)
