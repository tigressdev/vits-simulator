"""The 23 conditions V0.3 planned and never ran, against a base with the same seeds.

    python -m vits.experiments.pending_v03 [folder with the finished lives]

Writes ``reports/v04/V03_PENDING_RESULTS.json`` and ``.md``. The files of ``reports/v03`` are left as they are: that
report was closed with fewer conditions, and its numbers stay what they were.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

from ..compute.backend import ROOT
from . import romance, romance_study as Q

OUT = ROOT / "reports" / "v04"
SAY = {"forma_0.7": "Corte: chance de desistir ou agir que cai com o tempo (forma 0,7)", "forma_1.0": "Corte: chance igual em qualquer dia (forma 1,0)", "forma_2.6": "Corte: chance que cresce muito com o tempo (forma 2,6)", "sem_distorcao": "Boatos passam sem distorção",
       "muita_distorcao": "Boatos muito distorcidos", "boato_forte": "Boatos convencem mais", "sem_memoria": "Lembranças não pesam nas decisões", "L1+O-A": "Dois ramos juntos: L1 e O-A", "K1+K2+K3": "Três ramos juntos: K1, K2 e K3"}
PART = {"traits": "temperamento", "drives": "motivações", "image": "autoimagem", "fears": "medos", "tudo": "as quatro coisas"}


def until(r: dict, day: int) -> dict:
    """The same life read up to a day: the arms of thirty days are compared with the first thirty of the base."""
    r = {**r, "marks": [m for m in r["marks"] if m["day"] <= day + 0.5], "ties": copy.deepcopy(r["ties"])}
    for t in r["ties"].values():
        t["history"] = [h for h in t["history"] if h[0] <= day]
    r["deeds"] = [z for z in r["deeds"] if z[4] <= day]
    for k in ("courts", "known", "turns"):                                 # their first item is the day
        r[k] = [z for z in r[k] if z[0] <= day]
    return r


def title(a: str) -> str:
    if a.startswith("tomas_"):
        _, part, donor = a.split("_")
        return f"Tomás com {PART[part]} de {Q.NAME['vit.' + donor]}"
    return SAY.get(a) or Q.branch_title(a)


def compare() -> dict:
    plan, out = romance.arms(), {}
    base = Q.runs("base")
    names = [a for a in plan if a in SAY or a.startswith("tomas_") or a in ("YI-D", "YI-E", "YI-F", "YI-G")]
    for a in names:
        rows, days = Q.runs(a), plan[a]["days"]
        if not rows:
            continue
        seeds = sorted(set(rows) & set(base))
        side = {s: until(base[s], days) for s in seeds}
        x = {}
        for k, of in Q.OUTCOMES.items():
            d = Q.paired([float(of(side[s])) for s in seeds], [float(of(rows[s])) for s in seeds])
            x[k] = {**{z: round(v, 4) for z, v in d.items()}, "base": round(sum(float(of(side[s])) for s in seeds) / len(seeds), 4)}
        out[a] = {"titulo": title(a), "dias": days, "vidas": len(seeds), "problemas": sum(bool(r["problems"]) for r in rows.values()), "efeitos": x, "claros": [k for k in x if Q.clear(x[k])]}
    return out


def main() -> None:
    if len(sys.argv) > 1:
        romance.HOME = Path(sys.argv[1])
    d = compare()
    n = sum(len(x["efeitos"]) for x in d.values())
    clear = sum(len(x["claros"]) for x in d.values())
    (OUT / "V03_PENDING_RESULTS.json").write_text(json.dumps({"o_que_e": "Diferenças pareadas por semente contra o cenário v03, no último dia da condição.", "comparacoes": n, "intervalos_que_excluem_zero": clear, "condicoes": d}, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    num = lambda z, s=False: Q.number(z, 2, s)  # noqa: E731
    rows = "\n".join(f"| `{a}` | {x['titulo']} | {x['dias']} | {x['vidas']} | {x['problemas']} | " + ("; ".join(f"{k}: {num(x['efeitos'][k]['value'], True)} ({num(x['efeitos'][k]['lo'], True)} a {num(x['efeitos'][k]['hi'], True)})" for k in x["claros"]) or "nenhuma diferença clara") + " |" for a, x in d.items())
    (OUT / "V03_PENDING_RESULTS.md").write_text(f"""# As condições da V0.3 que faltavam

A V0.3 planejou {len(d)} condições que nunca rodaram. Elas rodaram agora, com o motor da V0.3 sem as chaves da V0.4, e com uma base nova de 30 vidas nas mesmas sementes. Os relatórios em `reports/v03` não foram alterados.

Cada linha compara a condição com a base, semente por semente, no último dia da condição. O intervalo é de 95%. São {n} comparações, e {clear} intervalos excluem o zero. Por acaso, sem nenhum efeito real, seriam esperados cerca de {round(0.05 * n)}. Por isso um resultado isolado e próximo de zero é só uma pista.

A base é a mesma para todas as condições. Se as 30 vidas da base saíram por acaso com muitos impulsos de Tomás, várias condições parecem reduzi-los ao mesmo tempo. A queda de 1,1 a 1,4 impulso que se repete em ramos que não falam de Tomás deve ser lida assim, e não como efeito desses ramos.

| Condição | O que muda | Dias | Vidas | Vidas com problema | Diferenças claras |
|---|---|---:|---:|---:|---|
{rows}

Para refazer: `python -m vits.experiments.romance NOME` e depois `python -m vits.experiments.pending_v03`.
""", encoding="utf8", newline="\n")
    print(len(d), "condições,", n, "comparações,", clear, "claras")


if __name__ == "__main__":
    main()
