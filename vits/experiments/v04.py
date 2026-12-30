"""Experiments of V0.4. Paired seeds, one file per arm, resumable. Reading only: nothing here moves the world.

    python -m vits.experiments.v04 [--jobs 4] [--seeds 12] [--first 0] [--days 60] [arm ...]
    python -m vits.experiments.v04 --matrix reports/v04        writes the matrix of arms, nothing runs

Nothing here is canon and no arm is asked to reach a number.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .. import vocab as V
from ..compute.backend import CACHE
from ..simulation import engine
from ..simulation.clock import DAY
from ..simulation.scenario import build
from ..story import acts, bonds, plastic, terms as T
from ..story.clocks import may
from ..story.state import tie

HOME = CACHE / "v04"
FULL = "V31-P+V31-N+V31-M+V31-S"
PIECES = {"L": "causas específicas", "C": "consolidação", "Q": "química física", "E": "ocasiões", "I": "iniciativa e cansaço", "M": "memória subjetiva", "A": "sem teto de idade", "O": "orientação em descoberta", "S": "status com limiares", "T": "entendimento tácito", "F": "fichas aprovadas"}
WHOLE = "+".join(f"V4-{k}" for k in PIECES)
LINE = 0.30


def _arms() -> dict[str, dict]:
    A = {"V03": {"branches": "", "what": "V0.3, tudo desligado"}, "V031": {"branches": FULL, "what": "V0.3.1 completa"}}
    for k, name in PIECES.items():
        A[f"so-{k}"] = {"branches": f"{FULL}+V4-{k}" + ("+V4-Q" if k in "FO" else ""), "what": f"V0.3.1 e {name}" + (" (com química)" if k in "FO" else "")}
    A["convivio"] = {"branches": f"{FULL}+V4-L+V4-C+V4-Q+V4-E", "what": "V0.3.1, causas, consolidação, química e ocasiões"}
    A["TUDO"] = {"branches": f"{FULL}+{WHOLE}", "what": "V0.4 completa"}
    for k, name in PIECES.items():
        if k != "L":
            A[f"sem-{k}"] = {"branches": f"{FULL}+" + "+".join(f"V4-{x}" for x in PIECES if x != k), "what": f"V0.4 sem {name}"}
    A["N5"] = {"branches": f"V31-P+V31-M+V31-S+V4-N5+{WHOLE}", "what": "V0.4 com drive_independence em 0,5"}
    for k, name in (("JANTAR", "jantar de Íris e Raul"), ("LUCA", "Luca em descoberta"), ("EVABEA", "Eva e Beatriz no leilão")):
        A[f"P-{k}"] = {"branches": f"{FULL}+{WHOLE}+P4-{k}", "what": f"V0.4 e a proposta: {name}"}
    return A


ARMS = _arms()
KEEP = ("passo", "vinculo", "limite", "desistencia", "ausencia", "interesse_renovado", "descoberta", "entendimento", "fim_do_entendimento", "atracao", "quimica", "releitura", "clima", "boato", "convivio", "ocasiao", "interesse_percebido")


def _photo(w, pairs) -> dict[str, float]:
    return {k: round(w.vits[a].rel_to(b)[V.ATTRACTION], 3) for k, a, b in pairs}


def _close(w) -> dict[str, int]:
    """Couples and almost couples today, by how far they went."""
    return {k: t["rung"] for k, t in w.story["tie"].items() if t["climate"] != T.ENDED and t["kind"] != T.PAST and t["rung"] >= T.KISS}


def run(job: dict) -> dict:
    t0 = time.perf_counter()
    w = build(job["seed"], "deep", f"v03:{job['branches']}" if job["branches"] else "v03", job.get("overrides"), trace=0)
    S, opening = w.story, w.time
    who = [v.id for v in w.vits.values() if v.adult]
    pairs = [(f"{a}>{b}", a, b) for a in who for b in who if a != b]
    begin, ties0 = _photo(w, pairs), set(S["tie"])
    met0 = {k: (w.vits[a].met.get(b) or (0, 0))[1] for k, a, b in pairs}
    marriages = {k for k, t in S["tie"].items() if t["kind"] == T.MARRIAGE}
    shocks, turns, dirs = Counter(), 0, {}
    was = plastic.shock

    def shock(w_, a, b, depth):              # counted, not changed
        shocks[f"{a}>{b}"] += 1
        return was(w_, a, b, depth)
    plastic.shock = shock
    last, tried, evs, talks, weeks, kissed, apart = 0, {}, [], Counter(), [begin], {}, set()
    kinds, causes, again = Counter(), Counter(), Counter()
    try:
        for d in range(1, job["days"] + 1):
            engine.advance(w, opening + d * DAY)
            for e in S["log"]:
                if e["id"] <= last:
                    continue
                k, day = e["kind"], e["t"] // DAY + 1
                kinds[k] += 1
                if k in ("contato", "recusa"):
                    c = acts.classify(e["act"])
                    if c == "romantic_initiative":
                        x = tried.setdefault(">".join(e["who"][:2]), {"go": 0, "yes": 0, "no": 0, "mute": 0, "after3": 0, "days": []})
                        if x["no"] >= 3:
                            x["after3"] += 1
                        x["go"] += 1
                        x["yes" if k == "contato" else "mute" if e.get("unanswered") else "no"] += 1
                        x["days"].append(day)
                elif k == "convivio":
                    again["conversas_em_ocasiao"] += len(e["talks"])
                elif k == "atracao":
                    for name, z in e.get("causes", ()):
                        causes[name] += 1
                elif k == "ausencia":
                    again[f"ausencia:{e['what']}"] += 1
                if k in KEEP:
                    evs.append([day, k, e["who"][:8] if k in ("convivio", "ocasiao") else e["who"][:2], e["cause"], {z: e[z] for z in ("frm", "to", "level", "rung", "what", "go", "yes", "no", "mute", "feels", "gender", "place", "days", "read") if z in e}])
            last = max((e["id"] for e in S["log"]), default=last)
            for k, s in S.get("pull", {}).items():
                if s["dir"] and dirs.get(k, s["dir"]) != s["dir"]:
                    turns += 1
                if s["dir"]:
                    dirs[k] = s["dir"]
            for k, r in _close(w).items():
                kissed.setdefault(k, d)
            apart |= {k for k in marriages if S["tie"][k]["climate"] in (T.APART, T.ENDED)}
            if d % 7 == 0 or d == job["days"]:
                weeks.append(_photo(w, pairs))
    finally:
        plastic.shock = was
    end = weeks[-1]
    for k, a, b in pairs:                    # every contact of the engine, not only those of the romantic layer
        n = (w.vits[a].met.get(b) or (0, 0))[1] - met0[k]
        if a < b and n > 0:
            talks[f"{a}|{b}"] = n
    cross = {k: n for k, n in talks.items() if w.vits[k.split("|")[0]].home != w.vits[k.split("|")[1]].home}
    top = sorted(cross.values(), reverse=True)
    views, leaks = {}, 0
    for v in w.vits.values():
        for m in v.memories:
            if "deed" in m:
                views.setdefault(m["deed"], []).append((v.id, m["role"], m["read"], m["conf"], m["src"]))
    many = [x for x in views.values() if len(x) >= 2]
    secret = [v for v, k in S["know"].items() if "plantao.iris" in k and v != "vit.iris"]
    stand = S.get("stand", {})
    out = {"seed": job["seed"], "days": job["days"],
           "end": {k: z for k, z in end.items() if z >= 0.05}, "start": {k: z for k, z in begin.items() if z >= 0.05},
           "path": {k: [p[k] for p in weeks] for k in end if max(p[k] for p in weeks) >= LINE or max(p[k] for p in weeks) - min(p[k] for p in weeks) >= 0.15},
           "close": kissed, "final": _close(w), "old": sorted(k for k in kissed if k in ties0), "apart": sorted(apart), "tried": tried, "kinds": dict(kinds), "causes": dict(causes), "again": dict(again),
           "events": evs, "reach": len(cross), "talks": sum(top), "top10": round(sum(top[:10]) / max(1, sum(top)), 3), "shocks": sum(shocks.values()), "turns": turns,
           "owes": sum(z >= 0.10 for z in stand.get("owes", {}).values()), "owes_any": len(stand.get("owes", {})),
           "deeds": len(S.get("deed", {})), "shared": len(many), "differ": sum(len({x[2] for x in z}) > 1 for z in many), "heard": sum(x[1] == "ouviu" for z in views.values() for x in z), "saw": sum(x[1] == "viu" for z in views.values() for x in z), "leaks": len(secret) + leaks,
           "self": {k: {g: [round(x["felt"], 3), x["known"], x["by"]] for g, x in z.items()} for k, z in S.get("self", {}).items()}, "tacit": {k: [round(z, 3) for n, z in x.items() if n not in ("on", "t")] + [x["on"]] for k, x in S.get("tacit", {}).items()},
           "satisfaction": {k: round(min(bonds.satisfaction(w, *k.split("|")), bonds.satisfaction(w, *k.split("|")[::-1])), 3) for k in marriages},
           "barred": sorted(k for k, a, b in pairs if end[k] > begin[k] + 0.02 and not may(w, w.vits[a], w.vits[b])), "problems": engine.problems(w), "seconds": round(time.perf_counter() - t0, 2)}
    t = tie(w, "vit.iris", "vit.raul")
    out["iris_raul"] = t["rung"] if t else 0
    return out


def load(name: str) -> dict[int, dict]:
    p, out = HOME / f"{name}.jsonl.gz", {}
    if p.exists():
        with gzip.open(p, "rt", encoding="utf8") as f:
            try:
                for line in f:
                    r = json.loads(line)
                    out[r["seed"]] = r
            except (EOFError, json.JSONDecodeError):
                pass                 # a run that stopped halfway keeps what was complete
    return out


def matrix(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    rows = [{"braco": k, "descricao": a["what"], "ramos": a["branches"] or "nenhum", "parametros": json.dumps(a.get("overrides", {}))} for k, a in ARMS.items()]
    from . import eva_v04
    rows += [{"braco": f"EVA-{k}", "descricao": f"Laboratório de Eva: {eva_v04.LABEL[k]}", "ramos": b, "parametros": "{}"} for k, b in eva_v04.ARMS.items()]
    (folder / "EXPERIMENT_MATRIX.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    with (folder / "EXPERIMENT_MATRIX.csv").open("w", encoding="utf8", newline="") as f:
        c = csv.DictWriter(f, rows[0], lineterminator="\n")
        c.writeheader()
        c.writerows(rows)


def main(argv=None) -> None:
    q = argparse.ArgumentParser()
    q.add_argument("arm", nargs="*")
    q.add_argument("--jobs", type=int, default=2)
    q.add_argument("--seeds", type=int, default=12)
    q.add_argument("--first", type=int, default=0)
    q.add_argument("--days", type=int, default=60)
    q.add_argument("--tag", default="", help="separate file, for a pilot or a changed parameter")
    q.add_argument("--set", nargs="*", default=[], metavar="param=value")
    q.add_argument("--matrix", type=Path)
    q = q.parse_args(argv)
    if q.matrix:
        return matrix(q.matrix)
    HOME.mkdir(parents=True, exist_ok=True)
    over = {k: float(z) for k, z in (x.split("=") for x in q.set)}
    with ProcessPoolExecutor(min(4, q.jobs)) as pool:
        for name in q.arm or ARMS:
            file = name + (f"@{q.tag}" if q.tag else "")
            old = {s: r for s, r in load(file).items() if r["days"] == q.days}
            todo = [{"seed": s, "days": q.days, "branches": ARMS[name]["branches"], "overrides": over or None} for s in range(q.first, q.first + q.seeds) if s not in old]
            if not todo:
                continue
            t0 = time.perf_counter()
            rows = list(pool.map(run, todo))
            with gzip.open(HOME / f"{file}.jsonl.gz", "wt", encoding="utf8") as f:
                for r in sorted([*old.values(), *rows], key=lambda r: r["seed"]):
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"{file}: {len(todo)} vidas em {time.perf_counter() - t0:.0f} s, {sum(bool(r['problems']) for r in rows)} com problema", flush=True)


if __name__ == "__main__":
    main()
