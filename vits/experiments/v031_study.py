"""What the V0.3.1 arms showed. Reads finished lives and the scripted laboratory, writes the JSON files of reports/v031.

    python -m vits.experiments.v031_study

Lives are the unit of every interval: ten lives with a hundred directions each are ten observations.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

from ..compute.backend import ROOT
from ..story import acts
from . import v031 as X
from .stats import estimate, mean, paired, wilson

OUT = ROOT / "reports" / "v031"
LINE = X.LINE
GONE = 0.15                      # an interest that was above LINE and fell below this one has ended
NAMES = {"E0": "Regra atual", "E1": "Só atração aprendida", "E1-lento": "Aprende devagar", "E1-rapido": "Aprende depressa", "E2-atual": "Eva ambiciosa, regra atual", "E2-revista": "Eva ambiciosa, sem supressão", "E3": "Prestígio e casa Valença",
         "E4": "Papéis nas lembranças", "E4-iris-atual": "Conselho de Íris, regra atual", "E4-iris-revista": "Conselho de Íris, com papéis", "E5": "Amizades de Eva", "E6": "Modelo completo", "E7": "Completo sem plasticidade", "E8": "Completo sem dinheiro e prestígio",
         "EVA-A1": "Dinheiro do pai", "EVA-A2": "Edital da escola", "EVA-A3": "Crédito do banco", "EVA-A4": "Convite de Otávio", "EVA-A5": "Carta dos Valença", "E6-eva": "Completo com a Eva experimental"}
AGAINST = {"E4-iris-revista": "E4-iris-atual", "E2-revista": "E2-atual"} | {f"EVA-A{i}": "E6" for i in range(1, 6)} | {"E7": "E6", "E8": "E6"}


def ends(r) -> dict:
    """Interests born and ended in one life. Born: started under 0.30 and passed it. Ended: from 0.30 or more to under 0.15."""
    born, gone = {}, {}
    for k, x in r["path"].items():
        if x[0] < LINE and x[-1] >= LINE:
            born[k] = next(d for d, z in enumerate(x) if z >= LINE)
        if max(x) >= LINE and x[-1] < GONE:
            gone[k] = max(d for d, z in enumerate(x) if z >= LINE) + 1
    return {"born": born, "gone": gone}


def mutual(photo: dict) -> set[str]:
    return {"|".join(sorted(k.split(">"))) for k, z in photo.items() if z >= LINE and photo.get(">".join(reversed(k.split(">"))), 0) >= LINE}


def life(r) -> dict[str, float]:
    """One number per measure for one life."""
    e, c = ends(r), Counter()
    for k, a, b, n in r["count"]:
        c[k] += n
    turn = {(k, how): n for k, how, n in r["turn"]}
    asked = {how: turn.get(("romantic_initiative", how), 0) for how in ("sim", "nao", "sem_resposta")}
    drawn = [k for k, z in r["end"].items() if z >= LINE]
    move = lambda d: mean([abs(x[min(d, len(x) - 1)] - x[0]) for x in r["path"].values()])  # noqa: E731
    out = {"nascem": len(e["born"]), "acabam": len(e["gone"]), "direcoes_acima_de_030": len(drawn), "reciprocidade_%": 100 * sum(">".join(reversed(k.split(">"))) in drawn for k in drawn) / max(1, len(drawn)),
           "pares_novos": len(mutual(r["end"]) - mutual(r["start"])), "maior_variacao_em_um_dia": max((abs(b - a) for x in r["path"].values() for a, b in zip(x, x[1:])), default=0),
           "variacao_7d": move(7), "variacao_30d": move(30), "variacao_60d": move(60), "amizades": len(r["friends"]), "amizades_sem_romance": sum(not t for _, t in r["friends"].values()),
           "pedidos_romanticos": sum(asked.values()), "aceitos_%": 100 * asked["sim"] / max(1, sum(asked.values())), "transferido_entre_pessoas": r["moved"], "obrigacoes_abertas": sum(z >= 0.1 for z in r["owes"].values()),
           "interesse_percebido": sum(x[1] == "interesse_percebido" for x in r["events"]), "decisoes": r["decisions"], "segundos": r["seconds"], "fluxos_de_sorteio": r["streams"]}
    return out | {f"atos_{k}": c[k] for k in acts.CLASSES}


def summary(arm: str) -> dict | None:
    runs = X.load(arm)
    if not runs:
        return None
    rows = {s: life(r) for s, r in runs.items()}
    keys = list(next(iter(rows.values())))
    base = AGAINST.get(arm, "E0")
    ref = {s: life(r) for s, r in X.load(base).items()} if base != arm else {}
    both = sorted(rows.keys() & ref.keys())
    out = {"nome": NAMES[arm], "vidas": len(rows), "dias": next(iter(runs.values()))["days"], "com_problema_de_integridade": sum(bool(r["problems"]) for r in runs.values()), "medidas": {k: estimate([r[k] for r in rows.values()]) for k in keys}}
    if both and arm != "E0":
        out["comparado_com"] = base
        out["diferenca"] = {k: paired([ref[s][k] for s in both], [rows[s][k] for s in both]) for k in keys if k != "segundos"}
        old = X.load(base)
        out["primeiro_dia_diferente"] = {s: next((d for d, (a, b) in enumerate(zip(runs[s]["trail"], old[s]["trail"])) if a != b), None) for s in both}
    out["pares"] = {f"{a}>{b}": {"inicio": estimate([r["start"].get(f"{a}>{b}", 0) for r in runs.values()])["value"], "fim": estimate([r["end"].get(f"{a}>{b}", 0) for r in runs.values()]), "faixa": [min(r["end"].get(f"{a}>{b}", 0) for r in runs.values()), max(r["end"].get(f"{a}>{b}", 0) for r in runs.values())]}
                    for p in X.PAIRS for a, b in (p, p[::-1])}
    out["causas"] = causes(runs)
    out["matriz"] = {"inicio": next(iter(runs.values()))["start"], "fim": {k: round(mean([r["end"][k] for r in runs.values()]), 3) for k in next(iter(runs.values()))["end"]}}
    out["amizade_em_cinco"] = {k: {q: round(mean([r["five"][k][q] for r in runs.values()]), 3) for q in x} for k, x in next(iter(runs.values()))["five"].items()}
    return out


def causes(runs) -> dict:
    up, down = Counter(), Counter()
    for r in runs.values():
        for _, kind, a, b, x in r["events"]:
            if kind == "atracao" and x["causes"]:
                (up if x["to"] > x["frm"] else down)[x["causes"][0][0]] += 1
    return {"sobe": dict(up.most_common()), "desce": dict(down.most_common())}


def emergent(arm: str) -> dict:
    """Directions with no written bond (canon or story) in which attraction passed 0.30, and who acted on it."""
    runs, seen = X.load(arm), defaultdict(list)
    for s, r in runs.items():
        for k, d in ends(r)["born"].items():
            seen[k].append({"semente": s, "dia": d, "fim": r["end"][k], "volta": r["end"].get(">".join(reversed(k.split(">"))), 0), "escrito": k in r["known"],
                            "laco": r["ties"].get("|".join(sorted(k.split(">")))), "causas": [c[0] for x in r["events"] if x[1] == "atracao" and f"{x[2]}>{x[3]}" == k and x[4]["to"] > x[4]["frm"] for c in x[4]["causes"][:1]]})
    return {k: {"vidas": len(v), "de": len(runs), "ic95": wilson(len(v), len(runs)), "vinculo_escrito": v[0]["escrito"], "reciproco": sum(x["volta"] >= LINE for x in v), "com_laco": sum(bool(x["laco"] and x["laco"][3]) for x in v), "casos": v}
            for k, v in sorted(seen.items(), key=lambda z: -len(z[1]))}


def funding() -> dict:
    out = {}
    for i in range(1, 6):
        arm = f"EVA-A{i}"
        runs = X.load(arm)
        if not runs:
            continue
        choice, who = Counter(), Counter()
        for r in runs.values():
            f = r["eva"]["funding"]
            choice[f[1][-1] if f else "não chegou"] += 1
            for x in r["events"]:
                if x[1] == "apoio":
                    who[x[2]] += 1
        out[arm] = {"nome": NAMES[arm], "vidas": len(runs), "escolhas": dict(choice), "quem_aparece": dict(who), "agencia": {o: round(mean([r["eva"]["agency"][o] for r in runs.values()]), 3) for o in next(iter(runs.values()))["eva"]["agency"]},
                    "atracao_de_eva_mudou": {k: [round(mean([r["start"].get(k, 0) for r in runs.values()]), 3), round(mean([r["end"].get(k, 0) for r in runs.values()]), 3)] for k in ("vit.eva>vit.tomas", "vit.eva>vit.nilo")},
                    "romance_eva_otavio": sum("vit.eva|vit.otavio" in r["ties"] for r in runs.values())}
    return out


def eva_values() -> dict:
    """What Eva did with her days when wealth was made to matter more."""
    out = {}
    for arm in ("E0", "E2-atual", "E2-revista"):
        runs = X.load(arm)
        if runs:
            total = Counter()
            for r in runs.values():
                total.update(r["eva"]["minutes"])
            out[arm] = {"nome": NAMES[arm], "horas_por_dia": {k: round(z / 60 / sum(r["days"] for r in runs.values()), 3) for k, z in total.most_common(16)}}
    return out


def table() -> dict:
    return {a: s for a in X.ARMS if (s := summary(a))}


def write(name: str, what) -> None:
    from .report import rounded
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(rounded(what), ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")


def main() -> None:
    t = table()
    note = "Rótulos: matriz, pares, medidas e causas são OBSERVADOS nas vidas simuladas; intervalos e diferenças são CALCULADOS sobre elas."
    write("BASELINE_COMPARISON.json", {"nota": note, "E0": t["E0"], "E6": t.get("E6"), "E1": t.get("E1")})
    write("EXPERIMENT_RESULTS.json", {"nota": note, "limiares": {"interesse": LINE, "fim": GONE}, "bracos": {a: {k: z for k, z in s.items() if k != "matriz"} for a, s in t.items()}, "financiamento": funding(), "laboratorio": {k: x for k, x in json.loads((OUT / "LABORATORY.json").read_text(encoding="utf8")).items() if k != "nota"} if (OUT / "LABORATORY.json").exists() else {}, "tempo_de_eva": eva_values()})
    write("EMERGENT_PAIRS.json", {"nota": note, **{a: emergent(a) for a in ("E0", "E1", "E6") if a in t}})
    for a, s in t.items():
        m = s["medidas"]
        print(f"{a:<16}{s['vidas']:>3} vidas", *(f"{k} {m[k]['value']:.2f}" for k in ("nascem", "acabam", "pares_novos", "direcoes_acima_de_030", "maior_variacao_em_um_dia", "amizades", "pedidos_romanticos", "aceitos_%", "segundos")), sep="  ")


if __name__ == "__main__":
    main()
