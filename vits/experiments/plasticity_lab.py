"""Controlled lives of one feeling: the same scripted weeks under the rule of V0.3 and under learned attraction.

No city runs here. Two adults of the cast receive a fixed sequence of contacts, with a fixed quality, and the
functions of the game do the rest (``relations.change``, ``bonds.meet``, ``plastic.lived`` and the daily steps).
The seed only changes the fixed chemistry between the two. The script is imposed, so a result here says what the
rule can do, never what happens in the city.
"""
from __future__ import annotations

import json
import sys

from .. import vocab as V
from ..simulation.clock import DAY
from ..simulation.scenario import build
from ..society import relations
from ..story import bonds, plastic
from ..story.state import ensure

ATT = V.ATTRACTION
#: name -> (question, start of the seven dimensions, [(days, contacts per week, action, quality)])
CASES = {
    "fraca_boas": ("0,10 e muitas experiências boas", {"attraction": 0.10}, [(90, 3, "sair_juntos", 0.55)]),
    "fraca_amizade": ("0,10 e só conversa boa, sem nada romântico", {"attraction": 0.10, "affection": 0.5, "trust": 0.5}, [(90, 4, "conversar", 0.5)]),
    "fraca_confidencias": ("0,10, confidências e admiração", {"attraction": 0.10, "admiration": 0.6, "respect": 0.6, "trust": 0.5}, [(90, 3, "desabafar", 0.55)]),
    "forte_ruins": ("0,80 e experiências ruins repetidas", {"attraction": 0.80, "affection": 0.4, "trust": 0.3}, [(90, 2, "sair_juntos", -0.45)]),
    "forte_uma_ruim": ("0,80, uma experiência ruim e a vida segue bem", {"attraction": 0.80, "affection": 0.4, "trust": 0.3}, [(30, 2, "sair_juntos", 0.4), (1, 7, "sair_juntos", -0.6), (59, 2, "sair_juntos", 0.4)]),
    "forte_morna": ("0,80 e encontros mornos", {"attraction": 0.80, "affection": 0.4, "trust": 0.3}, [(90, 2, "sair_juntos", 0.15)]),
    "sem_confianca": ("0,60 sem confiança", {"attraction": 0.60, "trust": -0.3}, [(90, 2, "flertar", 0.35)]),
    "admira_sem_atracao": ("0,05 e muita admiração, contato raro", {"attraction": 0.05, "admiration": 0.85, "respect": 0.8, "affection": 0.4, "trust": 0.5}, [(90, 1, "debater", 0.4)]),
    "duas_noites": ("0,20, duas noites ótimas e mais nada", {"attraction": 0.20}, [(7, 2, "sair_juntos", 0.8), (83, 0, "", 0)]),
    "trinta_e_ausencia": ("0,20, um mês bom e depois sessenta dias sem contato", {"attraction": 0.20}, [(30, 3, "sair_juntos", 0.6), (60, 0, "", 0)]),
    "so_dinheiro": ("0,10, dinheiro duas vezes por semana e mais nada", {"attraction": 0.10}, [(90, 2, "dar_dinheiro", 0.5)]),
    "sem_valor": ("0,10, os mesmos contatos sem nada de bom neles", {"attraction": 0.10}, [(90, 2, "dar_dinheiro", 0.0)]),
    "vai_e_volta": ("0,40, um encontro bom e um ruim, alternados", {"attraction": 0.40}, [(90, 3, "sair_juntos", "alterna")]),
}


def one(case: str, seed: int, overrides: dict | None = None, pair=("vit.eva", "vit.nilo"), cases=CASES) -> list[float]:
    """Attraction of the first towards the second at the end of each day, day 0 included."""
    _, start, script = cases[case]
    w = build(seed, "deep", "v03", overrides)
    v, x = (w.vits[k] for k in pair)
    r = v.bond(x.id)
    r[:] = [start.get(k, d) for k, d in zip(V.RELATION, (0.25, 0.25, 0.1, 0.3, 0.35, 0.0, 0.45))]
    w.story["bond"].pop(f"{v.id}>{x.id}", None)
    w.story["level"].pop(f"{v.id}>{x.id}", None)
    ensure(w, v.id, x.id)
    out, n, owed = [r[ATT]], 0, 0.0
    for days, weekly, act, q in script:
        for _ in range(days):
            owed += weekly / 7
            while owed >= 1:
                owed -= 1
                if act == "abalo":                # a break of confidence is not a contact
                    plastic.shock(w, v.id, x.id, q)
                    continue
                a = w.content.actions[act]
                z = (0.6 if n % 2 == 0 else -0.45) if q == "alterna" else q
                n += 1
                size = w.p.relation_step * (0.2 + 1.5 * abs(z)) * (w.p.negativity if z < 0 else 1.0)
                relations.change(w, v, x.id, a.good if z >= 0 else a.bad, size)
                relations.touch(w, v, x.id)
                romantic = 1.0 if a.adult else 0.0
                bonds.meet(w, v.id, x.id, z, 1.0, romantic)
                from ..story.moves import INNER
                plastic.lived(w, v, x, z, 1.0, max(romantic * 0.8, INNER.get(act, 0.0)), 0.5 * romantic, act)
            w.time += DAY
            bonds.daily(w)
            relations.drift(w, v)
            plastic.daily(w)
            out.append(r[ATT])
    return [round(z, 4) for z in out]


def spread(rows: list[list[float]]) -> dict:
    """Median and central 80% per day."""
    cols = [sorted(c) for c in zip(*rows)]
    at = lambda c, u: round(c[round(u * (len(c) - 1))], 3)  # noqa: E731
    return {"p10": [at(c, 0.1) for c in cols], "p50": [at(c, 0.5) for c in cols], "p90": [at(c, 0.9) for c in cols]}


def study(seeds: int = 30, overrides: dict | None = None, cases=CASES) -> dict:
    out = {}
    for k in cases:
        out[k] = {"question": CASES[k][0]}
        for rule, flag in (("v03", 0.0), ("v031", 1.0)):
            if overrides and not flag:
                continue
            out[k][rule] = spread([one(k, s, {**(overrides or {}), "plastic_attraction": flag}) for s in range(seeds)])
    return out


if __name__ == "__main__":
    got = study(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf8") as f:
            json.dump(got, f, ensure_ascii=False)
    for k, x in got.items():
        print(f"{x['question']:<58}", *(f"{rule}: " + "  ".join(f"d{d} {x[rule]['p10'][d]:.2f}/{x[rule]['p50'][d]:.2f}/{x[rule]['p90'][d]:.2f}" for d in (7, 30, 90)) for rule in ("v03", "v031")), sep="\n   ")
