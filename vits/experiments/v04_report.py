"""Numbers and tables of the V0.4 experiments. Reads the files of ``v04`` and writes plain results.

    python -m vits.experiments.v04_report reports/v04 [--tag confirma]
"""
from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter
from pathlib import Path
from statistics import fmean

from ..story import terms as T
from .v04 import ARMS, HOME, load

PAIRS = tuple("|".join(sorted((f"vit.{a}", f"vit.{b}"))) for a, b in (("iris", "ada"), ("iris", "raul"), ("raul", "yara"), ("eva", "nilo"), ("tomas", "noa"), ("tomas", "eva"), ("nina", "luca"), ("nina", "caue"), ("nina", "gael"), ("eva", "otavio"), ("beatriz", "raul"), ("eva", "beatriz"), ("caue", "rosa"), ("nina", "tomas")))
MEASURES = {
    "casais_novos": "Pares que chegaram ao beijo e não existiam no começo, por vida",
    "pares_que_conversam": "Pares de casas diferentes que conversaram, por vida",
    "concentracao": "Parte das conversas que fica com os 10 pares mais frequentes",
    "insistencia": "Avanços depois de três recusas, entre pessoas que não são um casal, por vida",
    "maior_busca": "Maior número de avanços sem um sim na mesma direção",
    "desistencias": "Vezes em que alguém parou de procurar, por vida",
    "retornos": "Vezes em que quem era procurado veio por vontade própria",
    "interesses_percebidos": "Vezes em que alguém percebeu interesse por dinheiro ou nome",
    "obrigacoes": "Dívidas de favor acima de 0,10 no último dia",
    "viradas": "Mudanças de sentido na atração aprendida",
    "quedas": "Quedas bruscas de atração por mágoa grave",
    "atracoes_que_cruzam": "Direções que passaram de 0,30 sem ter começado lá",
    "atracoes_que_somem": "Direções que começaram acima de 0,30 e terminaram abaixo",
    "versoes_diferentes": "Parte dos fatos lembrados por duas pessoas ou mais em que as leituras diferem",
    "casamentos_em_crise": "Casamentos que passaram por separação, por vida",
    "satisfacao_dos_casamentos": "Menor satisfação entre os dois, média dos casamentos",
    "agentes": "Adultos que fizeram ao menos um avanço romântico, por vida",
    "segundos": "Tempo de cálculo por vida",
}


def measure(r: dict) -> dict[str, float]:
    tried = r["tried"].values()
    alone = [x["go"] for x in tried if not x["yes"]]
    k = r["kinds"]
    return {"casais_novos": sum(p not in r["old"] for p in r["close"]), "pares_que_conversam": r["reach"], "concentracao": r["top10"], "insistencia": sum(x["after3"] for d, x in r["tried"].items() if T.pair(*d.split(">")) not in r["close"]), "maior_busca": max(alone, default=0),
            "desistencias": k.get("desistencia", 0), "retornos": k.get("interesse_renovado", 0), "interesses_percebidos": k.get("interesse_percebido", 0), "obrigacoes": r["owes"], "viradas": r["turns"], "quedas": r["shocks"],
            "atracoes_que_cruzam": sum(z >= 0.30 and r["start"].get(p, 0) < 0.30 for p, z in r["end"].items()), "atracoes_que_somem": sum(z >= 0.30 and r["end"].get(p, 0) < 0.30 for p, z in r["start"].items()),
            "versoes_diferentes": r["differ"] / r["shared"] if r["shared"] else math.nan, "casamentos_em_crise": len(r["apart"]), "satisfacao_dos_casamentos": fmean(r["satisfaction"].values()) if r["satisfaction"] else math.nan,
            "agentes": len({p.split(">")[0] for p in r["tried"]}), "segundos": r["seconds"]}


def interval(xs: list[float], n: int = 2000) -> list[float]:
    """Mean and 95% bootstrap interval. The unit is the life."""
    xs = [x for x in xs if not math.isnan(x)]
    if not xs:
        return [math.nan] * 3
    g = random.Random(20261230)
    m = sorted(fmean(g.choices(xs, k=len(xs))) for _ in range(n))
    return [round(fmean(xs), 4), round(m[int(0.025 * n)], 4), round(m[int(0.975 * n)], 4)]


def share(k: int, n: int) -> list[float]:
    """Proportion with the Wilson interval."""
    z, p = 1.96, k / n
    c, h = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(p, 3), round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def arm(rows: dict[int, dict]) -> dict:
    ms = {s: measure(r) for s, r in rows.items()}
    n, new, ends = len(rows), Counter(), Counter()
    for r in rows.values():
        new.update(p for p in r["close"] if p not in r["old"])
        ends[tuple(sorted(p for p in r["final"] if p not in r["old"]))] += 1
    aus, causes = Counter(), Counter()
    for r in rows.values():
        aus.update({k[9:]: z for k, z in r["again"].items() if k.startswith("ausencia:")})
        causes.update(r["causes"])
    return {"vidas": n, "dias": next(iter(rows.values()))["days"], "sementes": sorted(rows), "medidas": {k: interval([m[k] for m in ms.values()]) for k in MEASURES},
            "pares": {p: {"beijo": share(sum(p in r["close"] for r in rows.values()), n), "atracao": [interval([r["end"].get(f"{x}>{y}", 0.0) for r in rows.values()])[0] for x, y in (p.split("|"), p.split("|")[::-1])]} for p in PAIRS},
            "novos": {p: k for p, k in new.most_common()}, "casais_diferentes": len(new), "conjuntos_diferentes": len(ends), "ausencia": dict(aus), "causas": {k: z for k, z in causes.most_common()},
            "descobertas": Counter(f"{v}:{g}" for r in rows.values() for v, x in r["self"].items() for g, z in x.items() if z[1]), "entendimentos": Counter(k for r in rows.values() for k, x in r["tacit"].items() if x[-1]),
            "problemas": sum(bool(r["problems"]) for r in rows.values()), "vazamentos": sum(r["leaks"] for r in rows.values()), "barrados": sum(len(r["barred"]) for r in rows.values())}


def paired(a: dict[int, dict], b: dict[int, dict]) -> dict:
    """b minus a on the same seeds."""
    both = sorted(set(a) & set(b))
    x, y = {s: measure(a[s]) for s in both}, {s: measure(b[s]) for s in both}
    return {k: interval([y[s][k] - x[s][k] for s in both]) for k in MEASURES}


def collect(tag: str = "") -> dict:
    rows = {k: load(k + (f"@{tag}" if tag else "")) for k in ARMS}
    rows = {k: r for k, r in rows.items() if r}
    out = {"arms": {k: arm(r) for k, r in rows.items()}, "diferencas": {}}
    for k in rows:
        for base in ("V03", "V031", "TUDO"):
            if base in rows and base != k and (base != "TUDO" or k[:4] == "sem-" or k[:2] == "P-" or k == "N5"):
                out["diferencas"][f"{k} - {base}"] = paired(rows[base], rows[k])
    return out


def plain(x):
    """No NaN in the file: what was not measured is null."""
    if isinstance(x, dict):
        return {k: plain(z) for k, z in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(z) for z in x]
    return None if isinstance(x, float) and math.isnan(x) else x


def main(argv=None) -> None:
    q = argparse.ArgumentParser()
    q.add_argument("folder", type=Path)
    q.add_argument("--tag", default="")
    q = q.parse_args(argv)
    q.folder.mkdir(parents=True, exist_ok=True)
    data = collect(q.tag)
    name = f"EXPERIMENT_RESULTS{'_' + q.tag.upper() if q.tag else ''}.json"
    (q.folder / name).write_text(json.dumps(plain({"medidas": MEASURES, "bracos": {k: ARMS[k] for k in data["arms"]}, **data}), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(name, {k: a["vidas"] for k, a in data["arms"].items()})


__all__ = ["MEASURES", "PAIRS", "measure", "arm", "paired", "collect", "HOME", "T"]
if __name__ == "__main__":
    main()
