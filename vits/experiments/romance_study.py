"""Reads the finished arms and answers EXP-R01 to EXP-R15 with numbers, intervals and charts.

The unit is the run (a seed). Arms share seeds, so differences are always paired: the same seed
in the arm and in the base, on the same day. Intervals are percentile bootstraps over seeds, or
Wilson for proportions. They describe a hypothetical model, never real people.
"""
from __future__ import annotations

import math
from collections import Counter
from functools import lru_cache

from ..story import terms as T
from ..story.measures import DIMS, FOCUS, MOOD
from . import romance
from .charts import HUES, REST, chart, number
from .stats import estimate, interval, mean, paired, wilson

IX = {k: i for i, k in enumerate(DIMS)}
NAME = {"vit.raul": "Raul", "vit.yara": "Yara", "vit.iris": "Íris", "vit.ada": "Ada", "vit.noa": "Noa", "vit.tomas": "Tomás", "vit.eva": "Eva", "vit.nina": "Nina", "vit.luca": "Luca", "vit.caue": "Cauê", "vit.gael": "Gael",
        "vit.amalia": "Amália", "vit.teo": "Téo", "vit.beatriz": "Beatriz", "vit.vera": "Vera", "vit.otavio": "Otávio", "vit.ines": "Inês", "vit.davi": "Davi", "vit.ivo": "Ivo", "vit.marta": "Marta", "vit.nilo": "Nilo",
        "vit.dora": "Dora", "vit.silvia": "Sílvia", "vit.olga": "Olga", "vit.jonas": "Jonas", "vit.alvaro": "Álvaro", "vit.cecilia": "Cecília", "vit.renato": "Renato"}
RY, IR, AI, NT, ET, LN, CN, GN, AT, IM, DI, EN, GO, IY = ("vit.raul|vit.yara", "vit.iris|vit.raul", "vit.ada|vit.iris", "vit.noa|vit.tomas", "vit.eva|vit.tomas", "vit.luca|vit.nina", "vit.caue|vit.nina", "vit.gael|vit.nina",
                                                          "vit.amalia|vit.teo", "vit.ivo|vit.marta", "vit.davi|vit.ines", "vit.eva|vit.nilo", "vit.gael|vit.noa", "vit.ivo|vit.yara")
GOOD, TROUBLE = (T.STABLE, T.UNEASY, T.RECONCILED, T.THAWING), (T.CONFLICT, T.DISTANT, T.APART, T.SUSPICIOUS)


def label(pair: str) -> str:
    return " e ".join(NAME.get(x, x.split(".")[-1].capitalize()) for x in pair.split("|"))


@lru_cache(maxsize=None)
def runs(arm: str) -> dict[int, dict]:
    return {r["seed"]: r for r in romance.load(arm)}


def common(*arms) -> list[int]:
    keep = None
    for a in arms:
        keep = set(runs(a)) if keep is None else keep & set(runs(a))
    return sorted(keep or ())


# -- one run -> one number ---------------------------------------------------------------------------------------------
def at(r: dict, day: int) -> dict:
    return min(r["marks"], key=lambda m: abs(m["day"] - day))


def level(r: dict, pair: str, dim: str, side: int = 0, day: int = 60) -> float:
    """side 0: what the first name of the pair feels; 1: the second."""
    return at(r, day)["pairs"][pair]["ba" if side else "ab"][IX[dim]]


def both(r, pair, dim, day=60) -> float:
    return 0.5 * (level(r, pair, dim, 0, day) + level(r, pair, dim, 1, day))


def spells(r: dict, pair: str, until: float) -> list[tuple[float, float, str]]:
    """(start, end, climate) of a tie, up to a day."""
    t = r["ties"].get(pair)
    if t is None:
        return []
    moves = [h for h in t["history"] if h[1] == "clima"]
    first = moves[0][2] if moves else (at(r, until)["pairs"].get(pair) or {}).get("climate", "")
    out, now, start = [], first, 0.0
    for h in moves:
        if h[0] >= until:
            break
        if h[0] > start:
            out.append((start, h[0], now))
        start, now = h[0], h[3]
    out.append((start, until, now))
    return out


def share_in(r, pair, climates, until=60) -> float:
    s = spells(r, pair, until)
    total = sum(b - a for a, b, _ in s)
    return sum(b - a for a, b, c in s if c in climates) / total if total else 0.0


def reached(r, pair, climates, until=60) -> bool:
    return any(c in climates and a > 0 for a, _, c in spells(r, pair, until))


def when(r, pair, climates, until=60) -> float | None:
    return next((a for a, _, c in spells(r, pair, until) if c in climates and a > 0), None)


def rung(r, pair, day=60) -> int:
    return (at(r, day)["pairs"].get(pair) or {}).get("rung", 0) or 0


def open_tie(r, pair, day=60) -> bool:
    """Is something going on between them now, beyond talking?"""
    p = at(r, day)["pairs"].get(pair) or {}
    return p.get("kind") in ("aproximacao", "namoro", "caso", "casamento") and p.get("climate") != T.ENDED and (p.get("rung") or 0) >= T.KISS


def deeds(r, act: str, a: str = "", b: str = "", out=("sim", "mal", "nao", "sem_resposta")) -> int:
    return sum(n for x, p, q, o, n in r["deeds"] if x == act and (not a or p == a) and (not b or q == b) and o in out)


def mood(r, who: str, what: str, day=60) -> float:
    return at(r, day)["mood"][who][MOOD.index(what)]


def heard(r, fid: str, until=60) -> dict[str, float]:
    """person -> first day at which they suspected or knew."""
    out = {}
    for d, who, f, *_ in r["known"]:
        if f == fid and d <= until:
            out.setdefault(who, d)
    return out


# -- comparisons -----------------------------------------------------------------------------------------------------------
def versus(arm: str, of, base: str = "base") -> dict:
    s = common(base, arm)
    out = paired([float(of(runs(base)[i])) for i in s], [float(of(runs(arm)[i])) for i in s])
    return {**{k: round(v, 4) for k, v in out.items()}, "arm": arm, "base": base}


def each(arm: str, of) -> dict:
    return {**{k: round(v, 4) for k, v in estimate([float(of(r)) for r in runs(arm).values()]).items()}, "arm": arm}


def rate(arm: str, of) -> dict:
    xs = [bool(of(r)) for r in runs(arm).values()]
    lo, hi = wilson(sum(xs), len(xs))
    return {"arm": arm, "k": sum(xs), "n": len(xs), "value": round(sum(xs) / max(1, len(xs)), 4), "lo": round(lo, 4), "hi": round(hi, 4)}


def clear(d: dict) -> bool:
    """The interval of a paired difference leaves zero out."""
    return d["lo"] > 0 or d["hi"] < 0


def say(d: dict, digits: int = 2, k: float = 1, unit: str = "") -> str:
    return f"{number(k * d['value'], digits)}{unit} [{number(k * d['lo'], digits)}; {number(k * d['hi'], digits)}]"


def change(d: dict, digits: int = 2, k: float = 1, unit: str = "") -> str:
    s = f"{number(k * d['value'], digits, True)}{unit} [{number(k * d['lo'], digits, True)}; {number(k * d['hi'], digits, True)}]"
    return s if clear(d) else f"{s}, compatível com nenhuma diferença"


def pct(d: dict) -> str:
    return f"{number(100 * d['value'], 0)}% ({d['k']} de {d['n']}; intervalo de {number(100 * d['lo'], 0)}% a {number(100 * d['hi'], 0)}%)"


def survival(times, until: float, step: float = 3.0) -> tuple[list[float], list[float]]:
    """Kaplan–Meier. Every run is watched to the same day, so censoring happens only at the end."""
    n, days = len(times), [i * step for i in range(int(until / step) + 1)]
    return days, [round(sum(1 for t in times if t is None or t > d) / n, 4) for d in days]


def entropy(counts) -> float:
    n = sum(counts)
    return -sum(c / n * math.log2(c / n) for c in counts if c) if n else 0.0


def branch_title(arm: str) -> str:
    from ..story.overlay import catalogue
    c = catalogue()
    if arm == "base":
        return "Cenário neutro"
    return " + ".join(f"{c[b]['title']} ({b})" if b in c else {"sem_apego": "apego sem peso", "sem_cicatriz": "sem cicatriz nem histerese"}.get(b, b) for b in arm.split("+"))


def result(title, question, arms, findings, charts, data) -> dict:
    have = [a for a in arms if runs(a)]
    return {"title": title, "question": question, "arms": {a: {"seeds": len(runs(a)), "days": round(next(iter(runs(a).values()))["marks"][-1]["day"])} for a in have}, "runs": sum(len(runs(a)) for a in have),
            "integrity": sum(bool(r["problems"]) for a in have for r in runs(a).values()), "findings": [f for f in findings if f], "charts": charts, "data": data}


# -- R01 to R15 ---------------------------------------------------------------------------------------------------------------
def r01():
    arms = ["base", "CF-A0", "YI-A", "YI-B", "YI-C", "CT-A1", "CT-A2", "CT-A3", "YI-C+CT-A2", "YI-C+CT-A3", "sem_cicatriz"]
    arms = [a for a in arms if runs(a)]
    sat = lambda r: both(r, RY, "satisfaction", 90)
    bad = lambda r: share_in(r, RY, TROUBLE, 90)
    apart = lambda r: reached(r, RY, (T.APART, T.ENDED), 90)
    back = lambda r: r["ties"][RY]["history"] and any(h[1] == "clima" and h[3] == T.RECONCILED for h in r["ties"][RY]["history"])
    rows = {a: {"satisfação": each(a, sat), "tempo em crise": each(a, bad), "separação": rate(a, apart), "reconciliação": rate(a, back), "amor": each(a, lambda r: both(r, RY, "love", 90)),
                "diferença de satisfação": None if a == "base" else versus(a, sat, "YI-C" if a in ("YI-C+CT-A2", "YI-C+CT-A3", "sem_cicatriz") else "base")} for a in arms}
    days = None
    curves = []
    for i, a in enumerate([a for a in ("base", "YI-A", "YI-C", "CF-A0") if runs(a)]):
        days, y = survival([when(r, RY, (T.CONFLICT,), 90) for r in runs(a).values()], 90)
        curves.append({"label": branch_title(a), "y": [100 * v for v in y], "hue": HUES[i]})
    f = [f"No cenário neutro, a satisfação média do casal aos 90 dias é {say(rows['base']['satisfação'])}; o casal passa {say(rows['base']['tempo em crise'], 0, 100, '%')} do tempo em crise.",
         f"Separações no cenário neutro: {pct(rows['base']['separação'])}. Reconciliações: {pct(rows['base']['reconciliação'])}."]
    f += [f"{branch_title(a)}: satisfação {change(rows[a]['diferença de satisfação'])}{' em relação à descoberta durante o jogo' if rows[a]['diferença de satisfação']['base'] == 'YI-C' else ''}; separação em {pct(rows[a]['separação'])}." for a in arms if a != "base"]
    return result("Resistência do casamento", "O que mantém Raul e Yara juntos depois de trinta e quatro anos, e o que os separa?", arms, f, [
        chart("intervals", title="Tempo do casal em crise, em 90 dias (%)", rows=[{"label": branch_title(a), "value": 100 * rows[a]["tempo em crise"]["value"], "lo": 100 * rows[a]["tempo em crise"]["lo"], "hi": 100 * rows[a]["tempo em crise"]["hi"]} for a in arms], unit="%", digits=0, zero=True),
        chart("lines", title="Vidas sem nenhuma briga aberta até cada dia (%)", x=days, series=curves, unit="%", digits=0, floor=0, ceiling=100),
        chart("intervals", title="Satisfação média do casal aos 90 dias (0 a 1)", rows=[{"label": branch_title(a), **{k: rows[a]["satisfação"][k] for k in ("value", "lo", "hi")}} for a in arms])], rows)


def r02():
    base, days = runs("base").values(), [7, 30, 60, 90]
    series, data = [], {}
    for i, (name, pair, side, dim) in enumerate((("Atração por Íris", IR, 1, "attraction"), ("Apego a Íris", IR, 1, "attachment"), ("Atração por Yara", RY, 0, "attraction"), ("Apego a Yara", RY, 0, "attachment"))):
        est = [estimate([level(r, pair, dim, side, d) for r in base]) for d in days]
        data[name] = est
        series.append({"label": name, "y": [e["value"] for e in est], "lo": [e["lo"] for e in est], "hi": [e["hi"] for e in est], "hue": HUES[i]})
    to_iris = each("base", lambda r: sum(deeds(r, a, "vit.raul", "vit.iris") for a in ("mensagem", "convidar_cafe", "convidar_jantar", "puxar_assunto", "flertar", "oferecer_presente", "dar_dinheiro")))
    # a message or a coffee may be friendship: only these are counted as courtship
    court = each("base", lambda r: sum(deeds(r, a, "vit.raul", "vit.iris") for a in ("flertar", "convidar_jantar", "sair_juntos", "declarar_se", "beijar")))
    yes = sum(deeds(r, a, "vit.raul", "vit.iris", ("sim", "mal")) for r in base for a in ("mensagem", "convidar_cafe", "convidar_jantar"))
    tried = sum(deeds(r, a, "vit.raul", "vit.iris") for r in base for a in ("mensagem", "convidar_cafe", "convidar_jantar"))
    care = each("base", lambda r: deeds(r, "cuidar_do_outro", "vit.raul", "vit.yara", ("sim", "mal")))
    data |= {"gestos para Íris": to_iris, "gestos românticos para Íris": court, "cuidados com Yara": care, "respostas": [yes, tried]}
    f = [f"Aos 90 dias, Raul sente por Íris atração {number(data['Atração por Íris'][-1]['value'])} e apego {number(data['Apego a Íris'][-1]['value'])}. Por Yara, atração {number(data['Atração por Yara'][-1]['value'])} e apego {number(data['Apego a Yara'][-1]['value'])}.",
         f"Em 90 dias ele procura Íris {say(to_iris, 0)} vezes, contando mensagens e cafés. Gestos claramente românticos são {say(court, 1)}. Ele cuida de Yara {say(care, 0)} vezes.",
         f"Íris aceitou ou respondeu {number(100 * yes / max(1, tried), 0)}% das {tried} mensagens e convites dele, somando todas as vidas.",
         f"Os dois chegaram a um beijo em {pct(rate('base', lambda r: rung(r, IR, 90) >= T.KISS))}."]
    if runs("sem_apego"):
        d = versus("sem_apego", lambda r: share_in(r, RY, TROUBLE, 90))
        data["sem apego: tempo em crise"] = d
        f.append(f"Quando o apego deixa de pesar nas decisões, o tempo do casamento em crise muda {change(d, 0, 100, ' pontos')}.")
    return result("Atração não é apego", "O que Raul sente por Íris e por Yara é a mesma coisa em quantidades diferentes?", ["base", "sem_apego"], f,
                  [chart("lines", title="Raul: atração e apego (0 a 1)", x=days, series=series, digits=2, floor=0, ceiling=1)], data)


def gaps(r, who: str, until: float = 60) -> list[float]:
    t = [d for d, a, _ in r["courts"] if a == who and d <= until]
    return [b - a for a, b in zip(t, t[1:])]


def r03():
    import json
    from .tomas import ROOT
    math_ = json.loads((ROOT / "reports" / "v03" / "tomas_math.json").read_text(encoding="utf8"))
    laws = math_["recurrence"]["laws"]
    grid = [g / 24 for g in math_["recurrence"]["grid_h"]]
    keep = [k for k in laws if "sossego" not in k]
    arms = [a for a in ("base", "forma_0.7", "forma_1.0", "forma_2.6") if runs(a)]
    eng = {}
    for a in arms:
        g = [x for r in runs(a).values() for x in gaps(r, "vit.tomas")]
        n = [sum(1 for d, w, _ in r["courts"] if w == "vit.tomas" and d <= 30) for r in runs(a).values()]
        if len(g) > 2:
            m = mean(g)
            eng[a] = {"intervals": len(g), "mean_days": round(m, 2), "cv": round(math.sqrt(mean((x - m) ** 2 for x in g)) / m, 3), "events_30d": estimate(n), "whom": Counter(NAME.get(o, o) for r in runs(a).values() for d, w, o in r["courts"] if w == "vit.tomas").most_common(5)}
    v = math_["variants"]
    first = v["Tomás como está escrito"]
    causes = list(math_["causes"])
    f = [f"Com o mesmo intervalo médio de {number(math_['recurrence']['laws'][keep[0]]['interval_h']['mean'] / 24, 1)} dias, a chance de dois impulsos em 48 horas vai de {number(100 * laws[keep[0]]['two_in_two_days'], 0)}% (risco caindo) a {number(100 * laws[keep[3]]['two_in_two_days'], 0)}% (risco subindo muito).",
         f"Com risco caindo, os impulsos vêm em rajadas (dispersão {number(laws[keep[0]]['events']['dispersion'])}); com risco subindo, ficam quase regulares ({number(laws[keep[3]]['events']['dispersion'])}). Um processo de Poisson teria 1.",
         "No motor completo, onde o estado de espírito também conta: " + "; ".join(f"{'forma 1,7 (padrão)' if a == 'base' else a.replace('_', ' ').replace('.', ',')}, coeficiente de variação {number(e['cv'])} e {say(e['events_30d'], 1)} impulsos em 30 dias" for a, e in eng.items()) + "." if eng else "",
         f"Diante de quem não responde, as primeiras saídas mais comuns foram {', '.join(f'{c} ({number(100 * first["share"][c], 0)}%)' for c in sorted(causes, key=lambda c: -first['share'][c])[:3])}. Reflexão sobre si veio primeiro em {number(100 * first['share']['reflexão sobre si'], 1)}%.",
         f"Ele procurou de novo, em média, {number(first['attempts']['mean'] - 1, 1)} vezes, sempre depois da pausa que a recusa impõe. Nenhuma saída o transforma em parceiro fiel: isso não existe no modelo.",
         f"A suposição que mais move esse resultado: {math_['sensitivity'][0]['assumption']} (desloca {number(math_['sensitivity'][0]['total_points'], 0)} pontos)."]
    mid = [i for i, d in enumerate(first["days"]) if d <= 60]
    return result("Impulsos que voltam", "Que forma tem a recorrência de Tomás, e o que acontece quando ninguém responde?", arms, f, [
        chart("lines", title="Tempo sem um novo impulso (% de intervalos)", x=grid, series=[{"label": k, "y": [100 * s for s in laws[k]["survival"]], "hue": HUES[i]} for i, k in enumerate(keep[:4])], unit="%", x_name="Dias desde o último", digits=0, floor=0, ceiling=100),
        chart("lines", title="Risco diário de um novo impulso", x=list(range(1, 11)), series=[{"label": k, "y": laws[k]["hazard_per_day"][:10], "hue": HUES[i]} for i, k in enumerate(keep[:4])], x_name="Dias desde o último", digits=2, floor=0),
        chart("lines", title="Olga não responde: o que veio primeiro (% das vidas)", x=[first["days"][i] for i in mid], series=[{"label": c, "y": [100 * first["incidence"][c][i] for i in mid], "hue": HUES[j]} for j, c in enumerate(sorted(causes, key=lambda c: -first["share"][c])[:5])], unit="%", digits=0, floor=0),
        chart("grid", title="Primeira saída, por versão de Tomás (%)", columns=[c.split(" ")[0] if c != "deslocamento para outra" else "outra" for c in causes], rows=list(v), cells=[[100 * v[k]["share"][c] for c in causes] for k in v], digits=0)],
        {"engine": eng, "math": "reports/v03/tomas_math.json"})


def r04():
    arms = [a for a in ("base", "CF-G1", "CF-NG0", "CF-G1+CF-NG0", "CT-G3") if runs(a)]
    m = {"confiança": lambda r: level(r, NT, "trust", 0), "atração": lambda r: level(r, NT, "attraction", 0), "ressentimento": lambda r: level(r, NT, "resentment", 0), "satisfação": lambda r: level(r, NT, "satisfaction", 0), "tempo em suspeita": lambda r: share_in(r, NT, (T.SUSPICIOUS,), 60)}
    rows = {a: {k: each(a, of) for k, of in m.items()} for a in arms}
    diff = {a: {k: versus(a, of) for k, of in m.items()} for a in arms if a != "base"}
    f = [f"No cenário neutro, aos 60 dias, Noa sente por Tomás atração {say(rows['base']['atração'])} e confiança {say(rows['base']['confiança'])}. As duas coisas convivem."]
    f += [f"{branch_title(a)}: confiança {change(d['confiança'])}; atração {change(d['atração'])}; ressentimento {change(d['ressentimento'])}." for a, d in diff.items()]
    if "CF-G1+CF-NG0" in arms:
        s = common("base", "CF-G1", "CF-NG0", "CF-G1+CF-NG0")
        t = m["confiança"]
        inter = [t(runs("CF-G1+CF-NG0")[i]) - t(runs("CF-G1")[i]) - t(runs("CF-NG0")[i]) + t(runs("base")[i]) for i in s]
        lo, hi = interval(inter)
        diff["interação na confiança"] = {"value": round(mean(inter), 4), "lo": round(lo, 4), "hi": round(hi, 4)}
        f.append(f"A dívida e o abandono anterior somam ou se multiplicam? Interação na confiança: {change(diff['interação na confiança'])}.")
    return result("Atração sem confiança", "Quanto da desconfiança de Noa vem da dívida, e quanto foi escrito antes, por outra pessoa?", arms, f, [
        chart("grid", title="O que Noa sente por Tomás aos 60 dias", columns=list(m), rows=[branch_title(a) for a in arms], cells=[[rows[a][k]["value"] for k in m] for a in arms]),
        chart("intervals", title="Mudança na confiança de Noa", rows=[{"label": branch_title(a), **{k: diff[a]["confiança"][k] for k in ("value", "lo", "hi")}} for a in arms if a != "base"], zero=True, sign=True)], {"levels": rows, "differences": diff})


def nina_life(r, day=60) -> str:
    named = [(k, n) for k, n in ((LN, "Luca"), (CN, "Cauê"), (GN, "Gael"), ("vit.iris|vit.nina", "Íris")) if open_tie(r, k, day)]
    return "ninguém" if not named else named[0][1] if len(named) == 1 else "mais de uma pessoa"


def split(title, arms, of, kinds, hues=None):
    data = {a: Counter(of(r) for r in runs(a).values()) for a in arms}
    return chart("shares", title=title, rows=[{"label": branch_title(a), "values": {k: data[a].get(k, 0) for k in kinds}} for a in arms], parts=[[k, k, (hues or [*HUES, REST])[i]] for i, k in enumerate(kinds)]), {a: dict(c) for a, c in data.items()}


def r05():
    arms = [a for a in ("base", "N-A", "N-B", "N-C", "N-D", "N-E", "N-F", "N-G", "CF-N0") if runs(a)]
    kinds = ["ninguém", "Luca", "Cauê", "Gael", "mais de uma pessoa", "Íris"]
    c, data = split("Com quem Nina está envolvida aos 60 dias (vidas)", arms, nina_life, kinds, [REST, *HUES])
    said = Counter()
    for r in runs("base").values():
        for act, a, b, o, n in r["deeds"]:
            if b == "vit.nina" and act in ("convidar_cafe", "convidar_jantar", "tentar_reconciliacao", "beijar", "declarar_se", "combinar_exclusividade", "assumir_em_publico"):
                said[NAME.get(a, a), "não" if o == "nao" else "sim" if o in ("sim", "mal") else "sem resposta"] += n
    f = [f"No cenário neutro, aos 60 dias, Nina não está com ninguém em {pct(rate('base', lambda r: nina_life(r) == 'ninguém'))}."]
    f += [f"{branch_title(a)}: " + ", ".join(f"{k} {n}" for k, n in sorted(data[a].items(), key=lambda kv: -kv[1])) + f" (de {len(runs(a))} vidas)." for a in arms if a != "base"]
    f.append("Ela disse não, em todas as vidas do cenário neutro somadas: " + ", ".join(f"{who} {said[who, 'não']} vezes em {sum(said[who, k] for k in ('sim', 'não', 'sem resposta'))} propostas" for who in ("Luca", "Cauê", "Gael")) + ".")
    f.append(f"O projeto da loja chega em média a {say(each('base', lambda r: r['nina'] or 0), 2)} do caminho, com ou sem romance.")
    return result("A escolha de Nina", "Quem Nina escolhe, e quantas vezes a resposta é ninguém?", arms, f, [c], {"lives": data, "answers": {f"{a}/{b}": n for (a, b), n in said.items()}})


def r06():
    arms = [a for a in ("base", "AT-A", "AT-B", "AT-C", "AT-D", "AT-E", "AT-F", "AT-G", "CF-AT0") if runs(a)]
    def life(r):
        p = at(r, 60)["pairs"][AT]
        if p.get("kind") == "passado" or not p.get("kind"):
            return "continua no passado"
        return "encontram-se" if p["rung"] < T.KISS else "estão juntos"
    kinds = ["continua no passado", "encontram-se", "estão juntos"]
    c, data = split("Amália e Téo aos 60 dias (vidas)", arms, life, kinds, [REST, HUES[0], HUES[1]])
    f = [f"No cenário neutro, a história recomeça de algum modo em {pct(rate('base', lambda r: life(r) != 'continua no passado'))} até o dia 60."]
    f += [f"{branch_title(a)}: recomeça em {pct(rate(a, lambda r: life(r) != 'continua no passado'))}." for a in arms if a != "base"]
    f.append(f"O apego de Téo aos 60 dias é {say(each('base', lambda r: level(r, AT, 'attachment', 1)))}; o de Amália, {say(each('base', lambda r: level(r, AT, 'attachment', 0)))}. Mais de meio século não o apagou, por hipótese do modelo.")
    f.append("O que aconteceu na noite da queda e como a chave foi parar no piano não foi simulado nem respondido.")
    return result("Uma segunda estação", "O que reaproxima duas pessoas de setenta e tantos anos, e o que mantém cada uma na sua calçada?", arms, f, [c], {"lives": data})


def r07():
    arms = [a for a in ("base", "IR-A", "IR-B", "IR-C", "IR-D", "IR-E", "IR-F") if runs(a)]
    def life(r):
        a, b = open_tie(r, AI), open_tie(r, IR)
        return "Ada e Raul" if a and b else "Ada" if a else "Raul" if b else "nenhum dos dois"
    c, data = split("Com quem Íris está aos 60 dias (vidas)", arms, life, ["nenhum dos dois", "Ada", "Raul", "Ada e Raul"], [REST, HUES[0], HUES[1], HUES[3]])
    ms = ("satisfaction", "stress", "loneliness")
    moods = {a: {m: each(a, lambda r, m=m: mood(r, "vit.iris", m)) for m in ms} for a in arms}
    f = ["A mesma lembrança do pai existe em todas as vidas deste experimento. O que muda é como ela lida com isso, e nem isso decide sozinho o que acontece."]
    f += [f"{branch_title(a)}: " + ", ".join(f"{k} {n}" for k, n in sorted(data[a].items(), key=lambda kv: -kv[1])) + f" (de {len(runs(a))}); satisfação {say(moods[a]['satisfaction'])}." for a in arms]
    f.append("O modelo não tem nenhuma ligação direta entre o episódio do pai e orientação, desejo ou risco: cada ramo declara suas próprias mudanças, listadas na revisão autoral.")
    return result("Íris, de sete maneiras", "A história do pai determina o que Íris faz com a própria vida?", arms, f, [c, chart("grid", title="Como Íris está aos 60 dias (0 a 1)", columns=["satisfação", "estresse", "solidão"], rows=[branch_title(a) for a in arms], cells=[[moods[a][m]["value"] for m in ms] for a in arms])], {"lives": data, "mood": moods})


def r08():
    arms = [a for a in ("base", "NG-A", "NG-B", "NG-C", "NG-D", "NG-E", "NG-F", "CF-NG0") if runs(a)]
    n = {a: each(a, lambda r: len(heard(r, "pai.sol"))) for a in arms if a != "CF-NG0"}
    learned = Counter(NAME.get(w, w.split(".")[-1].capitalize()) for a in n for r in runs(a).values() for w in heard(r, "pai.sol"))
    res = {a: each(a, lambda r: level(r, GO, "resentment", 1)) for a in arms}
    f = [f"No cenário neutro, em 60 dias, {say(n['base'], 1)} pessoas a mais passam a suspeitar ou saber quem é o pai de Sol."]
    f += [f"{branch_title(a)}: {say(n[a], 1)} pessoas a mais; ressentimento de Noa por Gael {say(res[a])}." for a in n if a != "base"]
    f += ["Quem mais descobriu, somando as vidas: " + ", ".join(f"{k} ({v})" for k, v in learned.most_common(5)) + "." if learned else "Ninguém novo descobriu.",
          "Sol e Lua são irmãs por parte de pai mesmo quando ninguém sabe. A regra que impede romance entre parentes lê a genealogia verdadeira, não a pública. As crianças nunca entram em nenhuma medida amorosa."]
    return result("A oitava ponta", "Como circula a informação sobre quem é o pai de Sol, e o que ela muda?", arms, f, [chart("intervals", title="Pessoas a mais que suspeitam ou sabem, em 60 dias", rows=[{"label": branch_title(a), **{k: n[a][k] for k in ("value", "lo", "hi")}} for a in n], digits=1, zero=True)],
                  {"reach": n, "resentment": res, "who": dict(learned)})


def about(r, who: str) -> int:
    return sum(n for k, w, n in r["solo"] if w == who) + sum(1 for t in r["turns"] if who in t) + sum(1 for k in r["known"] if k[1] == who)


def r09():
    arms = [a for a in ("base", "K1", "K2", "K3", "K1+K2+K3") if runs(a)]
    ms = ("satisfaction", "stress", "confidence", "loneliness")
    moods = {a: {m: each(a, lambda r, m=m: mood(r, "vit.beatriz", m)) for m in ms} for a in arms}
    size = {a: each(a, lambda r: about(r, "vit.beatriz")) for a in arms}
    scenes = {a: each(a, lambda r: sum(1 for p in r["picks"] if p[3] == "vit.beatriz" and p[0] <= 60)) for a in arms}
    f = [f"{branch_title(a)}: estresse {say(moods[a]['stress'])}, {say(size[a], 0)} acontecimentos registrados sobre ela e {say(scenes[a], 1)} escolhas em cena." for a in arms]
    if "K1+K2+K3" in arms:
        alone = sum(size[k]["value"] - size["base"]["value"] for k in ("K1", "K2", "K3") if k in size)
        got = size["K1+K2+K3"]["value"] - size["base"]["value"]
        f.append(f"As três hipóteses juntas acrescentam {number(got, 1)} acontecimentos; a soma de cada uma sozinha acrescentaria {number(alone, 1)}. " + ("Juntas elas disputam o mesmo tempo da personagem." if got < 0.85 * alone else "Juntas elas não se atrapalham em quantidade; se cansam o leitor é uma pergunta para Helen."))
    return result("As três gavetas de Beatriz", "A reserva secreta, o homem que ela não escolheu e a relação com a filha enriquecem ou sobrecarregam a personagem?", arms, f, [chart("grid", title="Como Beatriz está aos 60 dias (0 a 1)", columns=["satisfação", "estresse", "confiança em si", "solidão"], rows=[branch_title(a) for a in arms], cells=[[moods[a][m]["value"] for m in ms] for a in arms])],
                  {"mood": moods, "events": size, "scenes": scenes})


def r10():
    arms = [a for a in ("base", "L1", "L2", "L3", "L1+O-A", "O-B", "O-C", "O-D", "O-E", "O-F") if runs(a)]
    m = {"Inês e Davi: confiança dela": lambda r: level(r, DI, "trust", 1), "Noa e Tomás: compromisso dele": lambda r: level(r, NT, "commitment", 1), "Estresse de Otávio": lambda r: mood(r, "vit.otavio", "stress"), "Estresse de Vera": lambda r: mood(r, "vit.vera", "stress"), "Estresse de Inês": lambda r: mood(r, "vit.ines", "stress")}
    d = {a: {k: versus(a, of) for k, of in m.items()} for a in arms if a != "base"}
    strong = [(a, k, x) for a, row in d.items() for k, x in row.items() if clear(x)]
    f = [f"Foram {len(d) * len(m)} comparações; {len(strong)} têm intervalo que exclui o zero, e cerca de {number(0.05 * len(d) * len(m), 0)} seriam esperadas por acaso."]
    f += [f"{branch_title(a)}, {k.lower()}: {change(x)}." for a, k, x in sorted(strong, key=lambda z: -abs(z[2]["dz"]))[:6]]
    f.append("O modelo não transmite comportamento de pai para filho. O que passa de uma geração a outra são lembranças, versões da história e situações que se parecem.")
    return result("O que passa de pais para filhos", "As histórias de Otávio e de Vera mudam a vida amorosa dos mais novos?", arms, f, [chart("grid", title="Diferença em relação ao cenário neutro (centésimos)", columns=list(m), rows=[branch_title(a) for a in d], cells=[[100 * d[a][k]["value"] for k in m] for a in d], digits=0)], d)


FACTS = {"caso.noa.tomas": "Noa e Tomás", "recusa.nina": "O não de Nina", "amor.amalia_teo": "Amália e Téo", "caso.ivo.yara": "Yara e Ivo", "interesse.eva.tomas": "Tomás e Eva", "pai.sol": "O pai de Sol"}


def r11():
    arms = [a for a in ("base", "sem_distorcao", "muita_distorcao", "boato_forte") if runs(a)]
    series, reach, false = [], {}, {}
    days = list(range(0, 61, 5))
    for i, (fid, name) in enumerate(list(FACTS.items())[:5]):
        got = [heard(r, fid) for r in runs("base").values()]
        y = [mean(sum(1 for d in h.values() if d <= t) for h in got) for t in days]
        reach[fid] = {"people": estimate([len(h) for h in got]), "curve": y}
        series.append({"label": name, "y": y, "hue": HUES[i]})
    for a in arms:
        false[a] = {"histórias falsas": each(a, lambda r: sum(1 for t in r["turns"] if t[1] == "boato" and t[0] <= 60)), "acusações falsas": each(a, lambda r: sum(1 for t in r["turns"] if t[1] == "acusacao_falsa" and t[0] <= 60)),
                    "crenças falsas": each(a, lambda r: sum(1 for k in r["known"] if not k[6] and k[0] <= 60)), "descobertas": each(a, lambda r: sum(1 for k in r["known"] if k[6] and k[3] in ("sabe", "acredita") and k[0] <= 60))}
    how = Counter(k[4] for r in runs("base").values() for k in r["known"] if k[0] <= 60)
    total = sum(how.values())
    fid = max(reach, key=lambda k: reach[k]["people"]["value"])
    f = [f"A história que mais anda no cenário neutro é “{FACTS[fid]}”: {say(reach[fid]['people'], 1)} pessoas novas em 60 dias.",
         f"Entre as notícias que mudaram a cabeça de alguém, {number(100 * how['contaram'] / total, 0)}% vieram de uma conversa, {number(100 * how['boato'] / total, 0)}% de ouvir de passagem e {number(100 * (total - how['contaram'] - how['boato']) / total, 0)}% de ver, achar ou deduzir. Nenhuma apareceu sem origem.",
         f"No cenário neutro surgem {say(false['base']['histórias falsas'], 1)} histórias falsas por vida em 60 dias, que viram {say(false['base']['crenças falsas'], 1)} crenças falsas e {say(false['base']['acusações falsas'], 1)} acusações injustas."]
    f += [f"{ {'sem_distorcao': 'Sem distorção', 'muita_distorcao': 'Com muita distorção', 'boato_forte': 'Quando se acredita mais em boato'}[a]}: histórias falsas {say(false[a]['histórias falsas'], 1)}; acusações injustas {say(false[a]['acusações falsas'], 1)}." for a in arms if a != "base"]
    names = {"base": "Padrão", "sem_distorcao": "Sem distorção", "muita_distorcao": "Muita distorção", "boato_forte": "Boato mais forte"}
    return result("Como uma história anda", "Quanto tempo um segredo leva para sair de casa, e quanto dele chega inteiro?", arms, f, [
        chart("lines", title="Pessoas novas que suspeitam ou sabem", x=days, series=series, digits=1, floor=0),
        chart("intervals", title="Crenças falsas por vida, em 60 dias", rows=[{"label": names[a], **{k: false[a]["crenças falsas"][k] for k in ("value", "lo", "hi")}} for a in arms], digits=1, zero=True)],
        {"reach": reach, "falsehood": false, "how": dict(how), "entropy_of_sources": round(entropy(how.values()), 3)})


def r12(mirror: dict | None = None):
    mirror = mirror or {}
    same, n = mirror.get("identical", 0), mirror.get("runs", 0)
    f = [f"Trocamos o gênero e a orientação de toda a cidade ao mesmo tempo, de modo que quem podia se atrair por quem continuasse igual. {same} de {n} cidades espelhadas viveram exatamente os mesmos {mirror.get('days', 0)} dias, acontecimento por acontecimento." if n else "",
         f"Foram comparados {number(mirror.get('entries', 0), 0)} registros." if n else "",
         "Isso é uma prova por construção: orientação só abre ou fecha a possibilidade de atração. Ela não entra em nenhuma conta de honestidade, impulso, fidelidade, fé, álcool ou estabilidade.",
         "O que este teste não mostra: se o texto escrito trata os casais com a mesma riqueza. Isso é leitura, e cabe a Helen."]
    return result("Quem se ama não diz como se é", "Gênero e orientação mudam o caráter ou o comportamento de alguém neste modelo?", [], f, [], mirror)


GESTURES = ("mensagem", "flertar", "elogiar", "convidar_cafe", "convidar_jantar", "puxar_assunto", "declarar_se", "beijar", "falar_do_que_somos", "combinar_exclusividade", "assumir_em_publico", "oferecer_presente", "cuidar_do_outro", "conversa_franca", "contar_boato", "relembrar", "interrogar", "sair_juntos")


def r13():
    arms = [f"tomas_{p}_{d}" for p in ("traits", "drives", "image", "fears", "tudo") for d in ("davi", "nilo")]
    arms = [a for a in arms if runs(a)]
    vec = lambda r: [deeds(r, a, "vit.tomas") for a in GESTURES] + [sum(1 for d, w, _ in r["courts"] if w == "vit.tomas" and d <= 30)]
    def upto30(r):  # transplants run for 30 days; the base goes on, so only its impulses can be cut to the same length
        return sum(1 for d, w, _ in r["courts"] if w == "vit.tomas" and d <= 30)
    n = {a: versus(a, upto30) for a in arms}
    m30 = {k: (lambda r, k=k, i=i: level(r, NT, k, i, 30)) for k, i in (("commitment", 1), ("satisfaction", 0), ("trust", 0))}
    rel = {a: {k: versus(a, of) for k, of in m30.items()} for a in arms}
    part = {"traits": "Traços", "drives": "Motivações", "image": "Autoimagem", "fears": "Medos", "tudo": "Tudo junto"}
    who = {"davi": "Davi", "nilo": "Nilo"}
    nm = lambda a: f"{part[a.split('_')[1]]} de {who[a.split('_')[2]]}"
    f = ["Cada peça foi trocada sozinha, na vida de Tomás, com as mesmas lembranças, dívidas, amigos e acasos. Chamar o pacote inteiro de “personalidade” esconderia de onde vem o efeito."]
    f += [f"{nm(a)}: impulsos em 30 dias {change(n[a], 1)}; compromisso dele com Noa {change(rel[a]['commitment'], 3)}." for a in arms]
    return result("De que é feito Dom Otário", "O jeito de Tomás vem dos traços, das motivações, da autoimagem, dos medos ou da vida em volta?", ["base", *arms], f, [
        chart("intervals", title="Mudança nos impulsos de Tomás em 30 dias", rows=[{"label": nm(a), **{k: n[a][k] for k in ("value", "lo", "hi")}} for a in arms], digits=1, zero=True, sign=True)] if arms else [], {"impulses": n, "relation": rel, "unused": len(vec(next(iter(runs("base").values()))))})


def r14():
    base = list(runs("base").values())
    def state(r, k):
        p = at(r, 90)["pairs"].get(k) or {}
        return (p.get("kind", "nada"), p.get("climate", ""), p.get("rung", 0))
    pairs = [T.pair(*p) for p in FOCUS]
    out = {}
    for k in pairs:
        c = Counter(state(r, k) for r in base)
        out[k] = {"modal": round(c.most_common(1)[0][1] / len(base), 3), "kinds": len(c), "entropy": round(entropy(c.values()), 3), "most": "/".join(map(str, c.most_common(1)[0][0]))}
    stage: dict = {}
    for r in base:
        for d, sid, k, who, choice, p in r["picks"]:
            stage.setdefault((sid, k), Counter())[choice] += 1
    top = {f"{s}/{k}": round(max(c.values()) / sum(c.values()), 3) for (s, k), c in stage.items() if sum(c.values()) >= 20}
    fixed = sorted((k for k, v in top.items() if v >= 0.9), key=lambda k: -top[k])
    order = sorted(pairs, key=lambda k: -out[k]["modal"])
    sure = [k for k in order if out[k]["modal"] >= 0.9]
    f = [f"O final mais comum de cada par aparece, em média, em {number(100 * mean(x['modal'] for x in out.values()), 0)}% das {len(base)} vidas.",
         f"Previsíveis demais (o mesmo final em 90% ou mais): {', '.join(label(k) for k in sure) or 'nenhum par'}.",
         f"Mais abertos: {', '.join(f'{label(k)} ({out[k]["kinds"]} finais diferentes)' for k in order[::-1][:3])}.",
         f"Nas cenas com escolha, {len(fixed)} de {len(top)} momentos têm a mesma resposta em 90% das vidas ou mais" + (f", como {', '.join(fixed[:3])}." if fixed else ".")]
    return result("Previsível demais?", "Dá para adivinhar o final sabendo quem são os personagens?", ["base"], f, [
        chart("bars", title="Vidas que terminam no final mais comum (%)", rows=[{"label": label(k), "value": 100 * out[k]["modal"]} for k in order], unit="%", digits=0, top=100)], {"pairs": out, "scenes": top})


def r15():
    base = list(runs("base").values())
    pairs = (IM, DI, EN, RY, NT)
    calm = {k: each("base", lambda r, k=k: share_in(r, k, TROUBLE, 90)) for k in pairs}
    sat = {k: each("base", lambda r, k=k: both(r, k, "satisfaction", 90)) for k in pairs}
    turns = {k: each("base", lambda r, k=k: len([h for h in r["ties"].get(k, {"history": []})["history"] if h[0] > 0])) for k in pairs}
    f = [f"{label(k)}: satisfação {say(sat[k])}, {say(calm[k], 0, 100, '%')} do tempo em crise e {say(turns[k], 1)} mudanças de fase em 90 dias." for k in pairs]
    f.append("Um casal que se dá bem também tem história, mas ela é feita de passos e hábitos, não de crises. É preciso escrever mais cenas para eles, não mais problemas.")
    if runs("CT-R1"):
        f.append(f"Quando Inês e Davi se mostram às claras (CT-R1), a satisfação deles muda {change(versus('CT-R1', lambda r: both(r, DI, 'satisfaction')))} aos 60 dias.")
    return result("Gente que se dá bem", "O modelo sabe contar um amor tranquilo, ou só funciona com desastre?", ["base", "CT-R1"], f, [
        chart("intervals", title="Tempo em crise, em 90 dias (%)", rows=[{"label": label(k), **{z: 100 * calm[k][z] for z in ("value", "lo", "hi")}} for k in pairs], unit="%", digits=0, zero=True)], {"trouble": calm, "satisfaction": sat, "turns": turns, "n": len(base)})


STUDIES = {"R01": r01, "R02": r02, "R03": r03, "R04": r04, "R05": r05, "R06": r06, "R07": r07, "R08": r08, "R09": r09, "R10": r10, "R11": r11, "R12": r12, "R13": r13, "R14": r14, "R15": r15}


# -- across questions --------------------------------------------------------------------------------------------------------------
def transitions(arm: str = "base") -> dict:
    """How often each climate gives way to each other, over every couple."""
    c = Counter((h[2], h[3]) for r in runs(arm).values() for t in r["ties"].values() for h in t["history"] if h[1] == "clima" and h[0] > 0 and h[2])
    names = [k for k in T.CLIMATES if any(k in p for p in c)]
    return {"states": names, "counts": [[c[a, b] for b in names] for a in names], "titles": [T.CLIMATE_PT[k] for k in names]}


OUTCOMES = {"Raul e Yara: tempo em crise": lambda r: share_in(r, RY, TROUBLE), "Raul e Yara: satisfação": lambda r: both(r, RY, "satisfaction"), "Raul e Íris: degrau": lambda r: rung(r, IR), "Ada e Íris: degrau": lambda r: rung(r, AI),
            "Noa: confiança em Tomás": lambda r: level(r, NT, "trust", 0), "Nina e Luca juntos": lambda r: open_tie(r, LN), "Impulsos de Tomás": lambda r: sum(1 for d, w, _ in r["courts"] if w == "vit.tomas" and d <= 60), "Crenças falsas": lambda r: sum(1 for k in r["known"] if not k[6] and k[0] <= 60)}
KNOBS = {"sem_memoria": "Lembranças sem peso", "sem_apego": "Apego sem peso", "forma_0.7": "Impulsos em rajada (k = 0,7)", "forma_1.0": "Impulsos sem forma (k = 1)", "forma_2.6": "Impulsos regulares (k = 2,6)", "sem_distorcao": "Boato sem distorção", "muita_distorcao": "Muita distorção", "boato_forte": "Boato convence mais"}


def sensitivity() -> dict:
    return {a: {"title": t, "effects": {k: versus(a, of) for k, of in OUTCOMES.items()}} for a, t in KNOBS.items() if runs(a)}


def paths(arm: str = "base") -> dict:
    """Mean and interval of every dimension of the focus pairs over time."""
    days = [m["day"] for m in next(iter(runs(arm).values()))["marks"]]
    return {T.pair(*p): {s: {d: [[round(z, 3) for z in (lambda e: (e["value"], e["lo"], e["hi"]))(estimate([level(r, T.pair(*p), d, i, day) for r in runs(arm).values()], draws=400))] for day in days] for d in DIMS} for i, s in enumerate(("ab", "ba"))} for p in FOCUS} | {"days": days}


def study(mirror: dict | None = None) -> dict:
    return {f"EXP-{k}": (fn(mirror) if k == "R12" else fn()) for k, fn in STUDIES.items()}


def missing() -> list[str]:
    return [f"{a} ({len(runs(a))} de {p['seeds']})" for a, p in romance.arms().items() if len(runs(a)) < p["seeds"]]
