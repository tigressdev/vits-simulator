"""How much did scores built from rounded explanations change what people choose in scenes?

Version 0.2 added up contributions rounded to three decimals, dropping those under 0.005, because
the score was read from the explanation. Version 0.3 adds up the exact numbers. This script lives
through the same scenes and compares both sums at every choice. Writes reports/v03/director_scoring.json.
"""
from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SEEDS, DAYS = range(40), 24


def rounded(terms) -> float:
    """The sum of version 0.2."""
    return round(sum(sorted((round(z[3], 3) for z in terms if abs(z[3]) >= 0.005), key=lambda z: -abs(z))), 4)


def exact(terms) -> float:
    return math.fsum(z[3] for z in terms)


def life(seed: int) -> list[dict]:
    from vits.behavior import choice as C
    from vits.narrative import director
    from vits.simulation import engine
    from vits.simulation.scenario import build
    rows, original = [], director.run_stage

    def watched(w, sid, k, alone=False):
        seed_, stage = w.content.seeds[sid], next(s for s in w.content.seeds[sid]["stage"] if s["id"] == k)
        if stage["actor"] in director.present(w, sid):
            v = w.vits[stage["actor"]]
            terms = [t for t, c in zip(director.contributions(w, v, stage), stage["choice"]) if director.rules.holds(w, c.get("requires", []))]
            temp = w.p.temperature_scene * v._cache.temperature
            a, b = [rounded(t) for t in terms], [exact(t) for t in terms]
            p, q = (C.probabilities(x, "softmax", temp, 0.0, 0.0) for x in (a, b))
            # chance that one uniform picks different options under the two sums (area between the cumulative curves)
            edges = sorted({0.0, 1.0, *(sum(p[:i]) for i in range(len(p))), *(sum(q[:i]) for i in range(len(q)))})
            split = sum(y - x for x, y in zip(edges, edges[1:]) if C.pick(p, (x + y) / 2) != C.pick(q, (x + y) / 2))
            rows.append({"cena": sid, "momento": k, "nota": max(abs(x - y) for x, y in zip(a, b)), "chance": max(abs(x - y) for x, y in zip(p, q)), "troca": split,
                         "ordem": max(range(len(a)), key=a.__getitem__) != max(range(len(b)), key=b.__getitem__)})
        original(w, sid, k, alone)

    director.run_stage = watched
    w = build(seed, "deep", trace=0)
    engine.run_days(w, DAYS)
    return rows


def main() -> None:
    with ProcessPoolExecutor(4) as pool:
        rows = [r for part in pool.map(life, SEEDS) for r in part]
    n = len(rows)
    out = {"o_que_e": "Efeito de trocar a soma de contribuições arredondadas pela soma exata nas escolhas de cena.", "sementes": len(SEEDS), "dias": DAYS, "escolhas": n,
           "maior_diferenca_de_nota": round(max(r["nota"] for r in rows), 5), "media_da_diferenca_de_nota": round(sum(r["nota"] for r in rows) / n, 5),
           "maior_diferenca_de_probabilidade": round(max(r["chance"] for r in rows), 6), "media_da_diferenca_de_probabilidade": round(sum(r["chance"] for r in rows) / n, 6),
           "trocas_esperadas": round(sum(r["troca"] for r in rows), 4), "trocas_por_mil_escolhas": round(1000 * sum(r["troca"] for r in rows) / n, 4),
           "favorito_diferente": sum(r["ordem"] for r in rows)}
    path = ROOT / "reports" / "v03" / "director_scoring.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
