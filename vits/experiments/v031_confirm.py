"""Confirmation with 30 paired seeds over 90 days: present rule, learned attraction alone, complete model.

    python -m vits.experiments.v031_confirm <folder with the finished arms>     writes reports/v031/CONFIRMATION.json
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from . import v031 as X, v031_study as S
from .report import rounded


def confirm(home: str) -> dict:
    X.HOME = Path(home)
    out = {"nota": "Observado: contagens por vida. Calculado: intervalos de 95% sobre vidas pareadas.", "versoes": {}}
    for arm in ("E0", "E1", "E6"):
        s = S.summary(arm)
        runs = X.load(arm)
        s.pop("amizade_em_cinco"), s.pop("primeiro_dia_diferente", None)
        s["interesses_que_acabaram"] = dict(Counter(k for r in runs.values() for k in S.ends(r)["gone"]).most_common())
        s["interesses_que_nasceram"] = S.emergent(arm)
        out["versoes"][arm] = s
    return rounded(out)


if __name__ == "__main__":
    got = confirm(sys.argv[1])
    with open(S.OUT / "CONFIRMATION.json", "w", encoding="utf8", newline="\n") as f:
        json.dump(got, f, ensure_ascii=False, indent=1)
    for a, s in got["versoes"].items():
        print(a, s["vidas"], s["com_problema_de_integridade"], {k: s["medidas"][k]["value"] for k in ("nascem", "acabam", "pares_novos", "obrigacoes_abertas", "interesse_percebido", "aceitos_%", "amizades", "reciprocidade_%")}, s["causas"])
        print("  ", {k: [d["value"], d["lo"], d["hi"]] for k, d in s.get("diferenca", {}).items() if d["lo"] > 0 or d["hi"] < 0})
