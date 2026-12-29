"""Lite and Deep side by side: same people, same seed, two levels of depth."""
from __future__ import annotations

from .metrics import js_distance, mean
from .runner import Pool, branch

ROWS = (  # key in metrics.city, label, unit, decimals, how to read it
    ("need_mean", "Bem-estar das necessidades", "0 a 100", 1, "Média das seis necessidades."),
    ("decisions", "Decisões por pessoa", "por dia", 1, "Quantas vezes cada Vit escolheu o que fazer."),
    ("entropy", "Imprevisibilidade", "nats", 2, "0 quer dizer que a melhor opção sempre vence."),
    ("variety", "Variedade de atividades", "atividades", 1, "Quantas atividades livres diferentes ocupam a vida de cada um."),
    ("between", "Distância entre pessoas", "0 a 1", 2, "Quanto o dia de um difere do dia do outro."),
    ("same", "Repetição imediata", "fração", 3, "Escolhas iguais à anterior."),
    ("met", "Encontros", "por dia", 2, "Conversas, ajudas, brigas e passeios iniciados por pessoa."),
    ("help", "Atos de cuidado", "por dia", 2, "Ajudar, ensinar, cozinhar, presentear, mutirão."),
    ("memories", "Lembranças vividas", "por pessoa", 1, "Episódios que alguém guardou."),
    ("drift", "Mudança de temperamento", "0 a 1", 4, "Distância média entre os traços de agora e os do começo."),
    ("sleep_h", "Horas de sono", "por dia", 1, ""),
)


def compare(seed: int, days: float, seeds: int, recipe: dict, state: dict | None, vit: str, progress=None) -> dict:
    """Paired runs. With ``state`` the two branches start from that instant instead of the opening."""
    if state is not None:
        jobs = [{"state": state, "mode": m, "days": days, "keep": 14} for m in ("lite", "deep")]
    else:
        jobs = [{"seed": seed + k, "mode": m, "days": days, "keep": 14 if k == 0 else 0, **recipe} for k in range(seeds) for m in ("lite", "deep")]
    with Pool(need=len(jobs)) as pool:
        runs = pool.map(branch, jobs, progress)
    lite, deep = runs[0::2], runs[1::2]
    who = [k for k in lite[0]["people"]]
    out = {"days": days, "seeds": len(lite), "from_now": state is not None, "seed": seed, "rows": [], "people": []}
    for key, label, unit, digits, note in ROWS:
        a, b = [r["city"][key] for r in lite], [r["city"][key] for r in deep]
        out["rows"].append({"id": key, "label": label, "unit": unit, "note": note, "digits": digits, "lite": round(mean(a), 5), "deep": round(mean(b), 5),
                            "lite_range": [min(a), max(a)], "deep_range": [min(b), max(b)]})
    for k in who:
        d = mean(js_distance(a["people"][k]["profile"], b["people"][k]["profile"]) for a, b in zip(lite, deep))
        out["people"].append({"id": k, "distance": round(d, 4)})
    out["people"].sort(key=lambda x: -x["distance"])
    out["results"] = {m: [r["city"]["result"] for r in rs if r["city"]["result"]] for m, rs in (("lite", lite), ("deep", deep))}
    out["wealth"] = {m: {h: round(mean(r["city"]["wealth"][h] for r in rs) / 100, 2) for h in rs[0]["city"]["wealth"]} for m, rs in (("lite", lite), ("deep", deep))}
    out["events"] = {"lite": runs[0].get("events", []), "deep": runs[1].get("events", [])}
    out["problems"] = [p for r in runs for p in r["problems"]]
    if vit in who:
        def minutes(rs):
            groups = sorted({g for r in rs for g in r["people"][vit]["minutes"]})
            return {g: round(mean(r["people"][vit]["minutes"].get(g, 0.0) for r in rs), 1) for g in groups}
        out["vit"] = {"id": vit, "lite": minutes(lite), "deep": minutes(deep), "needs": {"lite": [round(mean(r["people"][vit]["needs"][i] for r in lite), 1) for i in range(6)],
                                                                                         "deep": [round(mean(r["people"][vit]["needs"][i] for r in deep), 1) for i in range(6)]}}
    return out
