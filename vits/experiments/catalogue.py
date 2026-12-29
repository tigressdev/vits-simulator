"""The ten experiments of the laboratory plus the sensitivity analysis.

Each one is a list of jobs and a reading of their results. The sentences shown to the reader are
written from the measured numbers, so a new run can contradict an old conclusion.
"""
from __future__ import annotations

import json
import platform
import random
import time
from collections import Counter
from dataclasses import dataclass
from importlib.util import find_spec
from pathlib import Path
from typing import Callable

from .. import __version__, vocab as V
from ..compute.backend import Unavailable
from ..content import load
from ..society.cooperation import RoofGame, nash_pure, optimum_workers
from . import batched as B, metrics
from .charts import HUES, REST, chart, draw, number
from .designs import PATHS, work
from .runner import Pool
from .stats import estimate, interval, mean, paired, recognise, sd, two_way, wilson

RESULTS = "experiment_results.json"
SEA, BRICK, BLUE, OCHRE, PLUM = HUES
CAST = ("vit.tomas", "vit.caue", "vit.nina", "vit.nilo", "vit.iris")  # one adult per household, 22 to 31 years old
HOMES = ("casa.valenca", "casa.varela", "casa.monteiro", "casa.salles", "casa.prado")
VOTE = (("cooperativa", "Cooperativa", SEA), ("concessao", "Concessão", BRICK), ("adiamento", "Adiamento ou empate", REST))


@dataclass(frozen=True)
class Spec:
    id: str
    title: str
    question: str
    method: str
    unit: str  # what ``n`` counts
    full: int
    quick: int
    live_limit: int
    jobs: Callable[[int, bool], list[dict]]
    read: Callable[[list[dict], list[dict], int], dict]
    design: str = ""  # experiments with the same design share their runs
    needs: tuple[str, ...] = ()  # optional libraries, checked before anything runs


# -- words ---------------------------------------------------------------------------------------
def pct(x: float, digits: int = 0) -> str:
    return f"{number(100 * x, digits)}%"


def span(e: dict, digits: int = 2, scale: float = 1.0, unit: str = "", sign: bool = False) -> str:
    return f"{number(e['value'] * scale, digits, sign)}{unit} (IC 95%: {number(e['lo'] * scale, digits, sign)} a {number(e['hi'] * scale, digits, sign)})"


def moves(e: dict, up: str = "sobe", down: str = "cai", flat: str = "não muda de forma detectável") -> str:
    return up if e["lo"] > 0 else down if e["hi"] < 0 else flat


def name(x: str) -> str:
    c = load()
    return c.vits[x]["name"] if x in c.vits else c.houses[x]["name"]


def baseline() -> dict:
    """Numbers of version 0.1, measured by scripts/audit_v01.py. Empty when the file is not there."""
    path = Path(__file__).resolve().parents[2] / "reports" / "baseline_v01.json"
    return json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}


def _row(label: str, e: dict, hue: str = SEA, scale: float = 1.0) -> dict:
    return {"label": label, "value": e["value"] * scale, "lo": e["lo"] * scale, "hi": e["hi"] * scale, "hue": hue}


def _share(label: str, k: int, n: int, hue: str = SEA) -> dict:
    lo, hi = wilson(k, n)
    return {"label": label, "value": 100 * k / n, "lo": 100 * lo, "hi": 100 * hi, "hue": hue}


# -- EXP-01 and EXP-02: personality and circumstance ------------------------------------------------
GROUPS = (("social", "Conversa"), ("cuidado", "Cuidado"), ("romance", "Romance"), ("cívico", "Cidade"), ("espírito", "Fé"), ("criação", "Criar"), ("lazer", "Lazer"))


def cross_jobs(n: int, live: bool) -> list[dict]:
    return [{"do": "cross", "seed": s, "slot": a, "donor": b, "days": 7} for s in range(n) for a in CAST for b in CAST]


def _cells(jobs, results, pick) -> dict:
    out: dict = {}
    for j, r in zip(jobs, results):
        out.setdefault((j["donor"], j["slot"]), []).append(pick(r))
    return out


def _variance(jobs, results) -> list[dict]:
    """Shares of variation of five behaviours, with the uncertainty from leaving out blocks of seeds."""
    measures = (("Que atividades escolhe", lambda r: r["profile"], True), ("Tempo com pessoas", lambda r: [r["people"]], False), ("Tempo criando ou se divertindo", lambda r: [r["making"]], False),
                ("Dinheiro ganho", lambda r: [r["income"]], False), ("Necessidades atendidas", lambda r: [r["needs"]], False))
    out = []
    for label, pick, root in measures:
        cells = _cells(jobs, results, pick)
        whole = two_way(cells, root)
        n = whole["n"]
        blocks = min(10, n)
        partial = [two_way({k: [x for i, x in enumerate(v) if i % blocks != b] for k, v in cells.items()}, root) for b in range(blocks)] if n >= 6 else []
        err = {k: ((blocks - 1) / blocks * sum((p[k] - mean(q[k] for q in partial)) ** 2 for p in partial)) ** 0.5 for k in ("a", "b", "ab", "chance")} if partial else {}
        out.append({"label": label, "shares": {k: whole[k] for k in ("a", "b", "ab", "chance")}, "se": err})
    return out


def _table_of(jobs, results, key: str) -> list[list[float]]:
    return [[mean(r["minutes"].get(g, 0.0) for j, r in zip(jobs, results) if j[key] == who) for g, _ in GROUPS] for who in CAST]


def _minutes(title: str, rows: list[list[float]], note: str) -> dict:
    return chart("grid", title=title, columns=[name(k) for k in CAST], rows=[t for _, t in GROUPS], cells=[[r[g] for r in rows] for g in range(len(GROUPS))], digits=0, by_row=True, corner="min/dia", note=note + " A cor compara dentro de cada linha.")


def _identify(jobs, results, vary: str, keep: str, n: int) -> tuple[dict, dict]:
    """Recognise the varying factor by actions, separately for each level of the other one."""
    by = {(j["seed"], j[keep], j[vary]): r["profile"] for j, r in zip(jobs, results)}
    each = {k: recognise([{v: by[s, k, v] for v in CAST} for s in range(n)]) for k in CAST}
    hits = sum(round(e["accuracy"] * e["trials"]) for e in each.values())
    trials = sum(e["trials"] for e in each.values())
    lo, hi = wilson(hits, trials)
    return each, {"value": hits / trials, "lo": lo, "hi": hi, "n": trials}


def read_personality(jobs, results, n) -> dict:
    each, total = _identify(jobs, results, "donor", "slot", n)
    rows = _table_of(jobs, results, "donor")
    shares = _variance(jobs, results)
    top = [max(range(len(CAST)), key=lambda i: rows[i][g]) for g in range(len(GROUPS))]
    low = [min(range(len(CAST)), key=lambda i: rows[i][g]) for g in range(len(GROUPS))]
    ratio = [(rows[top[g]][g] / max(1.0, rows[low[g]][g]), g) for g in range(len(GROUPS)) if rows[top[g]][g] > 10]
    _, g = max(ratio)
    return {
        "answer": f"Sim. Vivendo a mesma vida, os cinco temperamentos são reconhecidos pelo que fazem em {pct(total['value'])} das vezes. O acaso acertaria 20%.",
        "findings": [
            f"O reconhecimento usa só a lista de atividades livres de 7 dias, sem olhar para os traços: {span(total, 0, 100, '%')}, em {number(total['n'], 0)} tentativas.",
            f"A maior diferença está em {GROUPS[g][1].lower()}: {number(rows[top[g]][g], 0)} minutos por dia com o temperamento de {name(CAST[top[g]])} e {number(rows[low[g]][g], 0)} com o de {name(CAST[low[g]])}, na média das mesmas cinco vidas.",
            f"O temperamento sozinho explica {pct(shares[0]['shares']['a'])} da variação nas atividades escolhidas. A vida que se leva explica {pct(shares[0]['shares']['b'])}."],
        "numbers": {"recognition": total, "by_life": {k: {"accuracy": e["accuracy"], "ci": e["ci"], "trials": e["trials"]} for k, e in each.items()}, "minutes": {CAST[i]: dict(zip([g for g, _ in GROUPS], r)) for i, r in enumerate(rows)}, "variance": shares},
        "charts": [
            _minutes("O que cada temperamento faz com o mesmo tempo livre", rows, "Cada coluna é um temperamento, na média das mesmas cinco vidas."),
            chart("bars", title="Temperamento reconhecido só pelas ações, em cada vida", rows=[_share(f"Vida de {name(k)}", round(e["accuracy"] * e["trials"]), e["trials"]) for k, e in each.items()], unit="% de acertos", digits=0, top=100, reference=["acaso", 20])]}


def read_circumstance(jobs, results, n) -> dict:
    each, total = _identify(jobs, results, "slot", "donor", n)
    rows = _table_of(jobs, results, "slot")
    shares = _variance(jobs, results)
    money = next(x for x in shares if x["label"] == "Dinheiro ganho")["shares"]
    acts = shares[0]["shares"]
    first, second = (("a vida que se leva", acts["b"]), ("o temperamento", acts["a"])) if acts["b"] > acts["a"] else (("o temperamento", acts["a"]), ("a vida que se leva", acts["b"]))
    return {
        "answer": f"Os três contam. Nas atividades escolhidas, {first[0]} explica {pct(first[1])} da variação, {second[0]} explica {pct(second[1])} e o acaso fica com {pct(acts['chance'])}.",
        "findings": [
            f"Com o mesmo temperamento, a vida em que a pessoa foi colocada é reconhecida pelas ações em {span(total, 0, 100, '%')} dos casos. O acaso acertaria 20%.",
            f"O dinheiro ganho depende quase só da vida: {pct(money['b'])} da variação. O temperamento responde por {pct(money['a'])}.",
            f"A combinação entre temperamento e vida responde por {pct(acts['ab'])} nas atividades: o mesmo jeito se expressa de forma diferente conforme casa, trabalho e vínculos."],
        "numbers": {"recognition": total, "variance": shares, "minutes": {CAST[i]: dict(zip([g for g, _ in GROUPS], r)) for i, r in enumerate(rows)}},
        "charts": [
            chart("shares", title="De onde vem a diferença entre comportamentos", rows=[{"label": x["label"], "values": x["shares"]} for x in shares],
                  parts=[("a", "Temperamento", SEA), ("b", "Vida", BRICK), ("ab", "Combinação", OCHRE), ("chance", "Acaso", REST)], counts=False, note="Partes da variância em 25 combinações de temperamento e vida, já descontado o que o acaso produziria."),
            _minutes("O que cada vida faz com os mesmos temperamentos", rows, "Cada coluna é uma vida, na média dos mesmos cinco temperamentos.")]}


# -- EXP-03: memory -------------------------------------------------------------------------------------
def memory_jobs(n: int, live: bool) -> list[dict]:
    return [{"do": "remembering", "seed": s, "memory": m, "days": 14 if live else 28} for s in range(n) for m in (True, False)]


CITY = (("met", "Encontros por pessoa e dia"), ("help", "Atos de cuidado por dia"), ("variety", "Variedade de atividades"), ("entropy", "Imprevisibilidade das escolhas"), ("between", "Distância entre pessoas"),
        ("affection", "Afeto médio nos vínculos"), ("resentful", "Vínculos com mágoa"), ("need_mean", "Necessidades atendidas"))


def _relative(a: list[float], b: list[float]) -> dict:
    """Paired change from a to b, as a percentage of the average of a."""
    base = mean(a) or 1.0
    return {k: 100 * x / base if k in ("value", "lo", "hi") else x for k, x in paired(a, b).items()}


def read_memory(jobs, results, n) -> dict:
    from ..behavior.utility import PART_PT, PARTS
    on, off = results[0::2], results[1::2]

    def back(rs, kind):
        xs = [r["back"][kind] for r in rs if r["back"][kind] is not None]
        return estimate(xs)
    rows = [_row("Com memória, após encontro bom", back(on, "bom"), SEA, 100), _row("Com memória, após encontro ruim", back(on, "ruim"), BRICK, 100),
            _row("Sem memória, após encontro bom", back(off, "bom"), SEA, 100), _row("Sem memória, após encontro ruim", back(off, "ruim"), BRICK, 100)]
    gap = {m: estimate([r["back"]["bom"] - r["back"]["ruim"] for r in rs if None not in r["back"].values()]) for m, rs in (("on", on), ("off", off))}
    both = [(a, b) for a, b in zip(on, off) if None not in (*a["back"].values(), *b["back"].values())]
    extra = paired([b["back"]["bom"] - b["back"]["ruim"] for _, b in both], [a["back"]["bom"] - a["back"]["ruim"] for a, _ in both])
    flips = sorted(((mean(r["flips"].get(k, 0.0) for r in on), k) for k in PARTS), reverse=True)
    weight = next(x for x, k in flips if k == "memory")
    place = [k for _, k in flips].index("memory") + 1
    change = {k: _relative([r["city"][k] for r in off], [r["city"][k] for r in on]) for k, _ in CITY}
    clear = extra["lo"] > 0
    gaps = f"{number(100 * gap['on']['value'], 1)} pontos com lembranças e {number(100 * gap['off']['value'], 1)} sem elas"
    return {
        "answer": (f"Sim. Um encontro ruim afasta mais quando é lembrado: a diferença entre voltar depois de um encontro bom e de um ruim é de {gaps}." if clear else
                   f"Nas escolhas, sim: {pct(weight, 0)} delas mudariam sem as lembranças. No retorno a quem tratou mal, a diferença é de {gaps}, e esta amostra não separa os dois casos."),
        "findings": [
            f"Efeito próprio da memória sobre essa diferença, na mesma semente: {span(extra, 1, 100, ' pontos', True)}. Sem lembranças sobra parte do efeito, porque o encontro também muda o vínculo.",
            f"Retirar as lembranças do cálculo mudaria a melhor opção em {pct(weight, 1)} das escolhas examinadas ({number(sum(r['examined'] for r in on), 0)} ao todo). É a {place}ª razão mais decisiva entre {len(PARTS)}.",
            f"Na cidade inteira, com memória, a imprevisibilidade {moves(change['entropy'])} e a proporção de vínculos com mágoa {moves(change['resentful'])}."],
        "numbers": {"gap_on": gap["on"], "gap_off": gap["off"], "own_effect": extra, "flips": {k: x for x, k in flips}, "city_change_percent": change, "examined": sum(r["examined"] for r in on)},
        "charts": [
            chart("intervals", title="Chance de procurar a mesma pessoa em até cinco dias", rows=rows, unit="% dos encontros", digits=1),
            chart("bars", title="Escolhas que mudariam se uma razão fosse ignorada", rows=[{"label": PART_PT[k], "value": 100 * x, "hue": BRICK if k == "memory" else SEA} for x, k in flips if x >= 0.001], unit="% das escolhas", digits=1),
            chart("intervals", title="Mudança na cidade quando as lembranças contam", rows=[_row(label, change[k]) for k, label in CITY], unit="% em relação à cidade sem memória", digits=1, zero=True, sign=True)]}


# -- EXP-04: Lite and Deep ---------------------------------------------------------------------------------
def depth_jobs(n: int, live: bool) -> list[dict]:
    return [{"do": "depth", "seed": s, "mode": m, "days": 14} for s in range(n) for m in ("lite", "deep")]


def read_depth(jobs, results, n) -> dict:
    lite, deep = results[0::2], results[1::2]
    change = {k: _relative([r["city"][k] for r in lite], [r["city"][k] for r in deep]) for k, _ in CITY}
    who = {m: recognise([r["profiles"] for r in rs]) for m, rs in (("lite", lite), ("deep", deep))}
    cost = {m: mean(r["ms_day"] for r in rs) for m, rs in (("lite", lite), ("deep", deep))}
    old = baseline().get("behavioural_identifiability")
    rows = [_share("0.2 Lite", round(who["lite"]["accuracy"] * who["lite"]["trials"]), who["lite"]["trials"], OCHRE), _share("0.2 Deep", round(who["deep"]["accuracy"] * who["deep"]["trials"]), who["deep"]["trials"])]
    if old:
        rows = [{"label": f"0.1 {m.capitalize()}", "value": 100 * old[m]["accuracy"], "lo": 100 * old[m]["ci95"][0], "hi": 100 * old[m]["ci95"][1], "hue": REST} for m in ("lite", "deep")] + rows
    split = {m: Counter(r["city"]["result"] or "sem resultado" for r in rs) for m, rs in (("lite", lite), ("deep", deep))}
    better = "mais" if who["deep"]["accuracy"] > who["lite"]["accuracy"] else "menos"
    return {
        "answer": f"O Deep deixa as pessoas menos previsíveis e mais variadas: a imprevisibilidade vai de {number(mean(r['city']['entropy'] for r in lite), 2)} para {number(mean(r['city']['entropy'] for r in deep), 2)} nats e a variedade, de {number(mean(r['city']['variety'] for r in lite), 1)} para {number(mean(r['city']['variety'] for r in deep), 1)} atividades. O Lite calcula um dia em {number(100 * cost['lite'] / cost['deep'], 0)}% do tempo.",
        "findings": [
            f"Cada um dos 30 Vits é reconhecido pelas ações em {pct(who['deep']['accuracy'])} das vezes no Deep e {pct(who['lite']['accuracy'])} no Lite. O acaso acertaria 3%. O Deep é {better} reconhecível que o Lite porque a variabilidade também borra o retrato." if better == "menos" else
            f"Cada um dos 30 Vits é reconhecido pelas ações em {pct(who['deep']['accuracy'])} das vezes no Deep e {pct(who['lite']['accuracy'])} no Lite. O acaso acertaria 3%.",
            *([f"Na 0.1, com a mesma técnica e os mesmos 14 dias, o acerto era de {pct(old['lite']['accuracy'])} no Lite e {pct(old['deep']['accuracy'])} no Deep. A régua não é idêntica: a 0.1 tinha uma decisão por dia e cinco ações."] if old else []),
            f"As necessidades ficam atendidas nos dois modos: {number(mean(r['city']['need_mean'] for r in lite), 0)} de 100 no Lite e {number(mean(r['city']['need_mean'] for r in deep), 0)} no Deep."],
        "numbers": {"change_percent": change, "recognition": {m: {k: x for k, x in e.items() if k != "confused"} for m, e in who.items()}, "confused": {m: [[*k, c] for k, c in e["confused"]] for m, e in who.items()},
                    "ms_per_day": cost, "snapshot_bytes": {m: mean(r["bytes"] for r in rs) for m, rs in (("lite", lite), ("deep", deep))}, "results": {m: dict(c) for m, c in split.items()},
                    "means": {m: {k: mean(r["city"][k] for r in rs) for k, _ in CITY} for m, rs in (("lite", lite), ("deep", deep))}},
        "charts": [
            chart("intervals", title="O que muda do Lite para o Deep", rows=[_row(label, change[k]) for k, label in CITY], unit="% em relação ao Lite", digits=0, zero=True, sign=True),
            chart("bars", title="Vits reconhecidos só pelas ações", rows=rows, unit="% de acertos em 30 pessoas", digits=0, top=100, reference=["acaso", 100 / 30])]}


# -- EXP-05: heredity -------------------------------------------------------------------------------------------
def heredity_jobs(n: int, live: bool) -> list[dict]:
    return [{"do": "lineage", "seed": s, "families": 2000} for s in range(n)] + [{"do": "heirs", "seed": s, "people": 60, "days": 7 if live else 10} for s in range(n)]


def read_heredity(jobs, results, n) -> dict:
    lines_, city = results[:n], results[n:]
    first = {k: estimate([r[k] for r in lines_]) for k in ("slope", "parent_child", "siblings", "apart")}
    drift = [mean(r["variance"][g] / r["variance"][0] for r in lines_) for g in range(9)]
    r = {k: estimate([c["r"][k] for c in city]) for k in city[0]["r"]}
    old = baseline().get("inheritance_variance_drift", {})
    series = [{"label": "Regra da 0.2", "y": [100 * x for x in drift], "hue": SEA}]
    steps = len(drift)
    for label, key, hue in (("0.1, um ascendente", "um ascendente registrado", BRICK), ("0.1, dois ascendentes", "dois ascendentes registrados", BLUE)):
        if key in old:
            ys = [100 * x["variância"] / old[key][0]["variância"] for x in old[key]]
            series.append({"label": label, "y": ys, "hue": hue})
            steps = min(steps, len(ys))
    for s in series:
        s["y"] = s["y"][:steps]
    loose = [(body, act, label) for body, act, label in PATHS]
    seen = [_row(label, r[body]) for body, act, label in loose]
    kin = [_row(f"{V.pt(body).capitalize()}: corpo", r[f"{body}>family"], SEA) for body, _, _ in loose] + [_row(label.split(" e ", 1)[1].capitalize() + ": hábito", r[f"{act}>family"], BRICK) for _, act, label in loose]
    bodies, habits = mean(r[f"{b}>family"]["value"] for b, _, _ in loose), mean(r[f"{a}>family"]["value"] for _, a, _ in loose)
    return {
        "answer": f"Filhos puxam aos pais sem repeti-los. Na regra pura, a correlação entre irmãos é {number(first['siblings']['value'], 2)}. Na cidade simulada, o corpo dos filhos se parece com o dos pais (r = {number(bodies, 2)}), e os hábitos bem menos (r = {number(habits, 2)}).",
        "findings": [
            f"Cada ponto a mais na média dos pais aparece como {span(first['slope'], 2)} nos filhos, em média. A teoria prevê 1, com um sorteio próprio para cada filho.",
            f"A variabilidade da população se mantém: depois de {steps - 1} gerações fica em {number(series[0]['y'][-1], 0)}% da inicial. " + (f"Na regra da 0.1 ia para {number(series[1]['y'][-1], 0)}% com um ascendente e {number(series[2]['y'][-1], 0)}% com dois." if len(series) == 3 else ""),
            f"Predisposição não é destino: sono leve e noites interrompidas têm correlação de {number(r['noise_sensitivity']['value'], 2)}, porque o barulho da casa também decide."],
        "numbers": {"rule": first, "variance_percent": [100 * x for x in drift], "city": r, "people": 60, "children": mean(c["kids"] for c in city)},
        "charts": [
            chart("lines", title="Variabilidade da população ao longo das gerações", x=list(range(steps)), series=series, unit="% da variância inicial", x_name="Geração", digits=0, floor=0),
            chart("intervals", title="Do corpo ao comportamento", rows=seen, unit="correlação entre as pessoas da cidade", zero=True),
            chart("intervals", title="Semelhança entre filhos e pais", rows=kin, unit="correlação", zero=True)]}


# -- EXP-06: the roof ---------------------------------------------------------------------------------------------
TEAMS = (("Todos sempre ajudam", ["sempre"] * 6), ("Ninguém ajuda", ["nunca"] * 6), ("Ajudam se os outros ajudam", ["condicional"] * 6), ("Cinco condicionais e um caronista", ["condicional"] * 5 + ["nunca"]),
         ("Reciprocidade com memória", ["reciprocidade"] * 6), ("Reciprocidade e um caronista", ["reciprocidade"] * 5 + ["nunca"]), ("Vizinhos da cidade", None))
COSTS = (0.6, 1.0, 1.6)


def roof_jobs(n: int, live: bool) -> list[dict]:
    return [{"do": "roof", "team": label, "policies": team, "cast": team is None, "cost": c, "seeds": n, "rounds": 60} for label, team in TEAMS for c in COSTS]


def read_roof(jobs, results, n) -> dict:
    at = {(j["team"], j["cost"]): r for j, r in zip(jobs, results)}
    game = RoofGame(cost=1.0)
    alone = nash_pure(game, game.state0)
    step = nash_pure(game, game.state0, threshold=4)
    best = optimum_workers(game, game.state0)
    rate = {k: estimate(r["rates"]) for k, r in at.items()}
    free, fair = rate["Ajudam se os outros ajudam", 1.0], rate["Cinco condicionais e um caronista", 1.0]
    real = rate["Vizinhos da cidade", 1.0]
    worth = {k: mean(r["pay"]) for k, r in at.items()}
    return {
        "answer": f"A cooperação sobrevive sem ser ótima. Vizinhos com a personalidade dos Vits ajudam em {pct(real['value'])} das rodadas, entre o equilíbrio de quem só pensa em si ({alone[0].count(1) if alone else 0} de 6) e o melhor para todos ({best} de 6).",
        "findings": [
            f"O jogo é um dilema: cada trabalho custa 1 e devolve {number(game.benefit * game.lift, 2)} a quem trabalha, mas {number(game.n * game.benefit * game.lift, 2)} ao grupo. O único equilíbrio de Nash em uma rodada é ninguém ajudar." if alone == [(0,) * 6] else
            f"Em uma rodada há {len(alone)} equilíbrios de Nash em estratégias puras.",
            f"Se o conserto exigir pelo menos 4 pessoas, o jogo vira coordenação e passa a ter {len(step)} equilíbrios: ninguém, ou exatamente quatro. Nesse desenho confiar vale a pena.",
            f"Um caronista entre cinco condicionais muda a participação de {pct(free['value'])} para {pct(fair['value'])}.",
            f"O custo pesa: entre os vizinhos da cidade, a participação vai de {pct(rate['Vizinhos da cidade', 0.6]['value'])} com trabalho barato a {pct(rate['Vizinhos da cidade', 1.6]['value'])} com trabalho caro."],
        "numbers": {"nash_one_round": ["".join(map(str, x)) for x in alone], "nash_threshold_4": len(step), "best_workers": best, "cooperation": {f"{k[0]} | custo {k[1]}": e for k, e in rate.items()}, "payoff": {f"{k[0]} | custo {k[1]}": x for k, x in worth.items()}},
        "charts": [
            chart("grid", title="Participação por estratégia e custo do trabalho", columns=[f"custo {number(c, 1)}" for c in COSTS], rows=[t for t, _ in TEAMS], cells=[[100 * rate[t, c]["value"] for c in COSTS] for t, _ in TEAMS], digits=0, lo=0, hi=100, note="Percentual de vizinhos que trabalham em cada rodada."),
            chart("lines", title="Estado do telhado com custo 1", x=list(range(1, 61)), series=[{"label": short, "y": [100 * x for x in at[t, 1.0]["states"]], "hue": h} for t, short, h in
                  (("Ajudam se os outros ajudam", "Condicionais", SEA), ("Reciprocidade com memória", "Reciprocidade", BLUE), ("Vizinhos da cidade", "Vizinhos da cidade", BRICK), ("Ninguém ajuda", "Ninguém ajuda", REST))],
                  unit="0 (caindo) a 100 (inteiro)", x_name="Rodada", digits=0, floor=0, ceiling=100)]}


# -- EXP-07: the vote ------------------------------------------------------------------------------------------------
ARMS = (("Deep", {"mode": "deep"}), ("Lite", {"mode": "lite"}), ("Deep sem influência social", {"mode": "deep", "switches": {"influence": False, "gossip": False}}))


def vote_jobs(n: int, live: bool) -> list[dict]:
    return [{"do": "ballot", "seed": s, "arm": label, **arm} for s in range(n) for label, arm in ARMS]


def read_vote(jobs, results, n) -> dict:
    by = {label: [r for j, r in zip(jobs, results) if j["arm"] == label] for label, _ in ARMS}
    split = {k: Counter(r["result"] for r in rs) for k, rs in by.items()}
    deep = by["Deep"]
    everyone = Counter(r["everybody"] for r in deep)
    turned = sum(r["result"] != r["everybody"] for r in deep)
    turnout = {k: estimate([r["turnout"] for r in rs]) for k, rs in by.items()}
    old = baseline().get("ablations", {})
    rows = []
    for label, key in (("Versão 0.1, Lite", "lite/original"), ("Versão 0.1, Deep", "deep/original"), ("Versão 0.1, se todos votassem", "deep/comparecimento universal")):
        if key in old:
            o = old[key]["outcomes"]
            rows.append({"label": label, "values": {"cooperativa": o["cooperativa"], "concessao": o["concessão"], "adiamento": o["adiamento"]}})
    rows += [{"label": f"Versão 0.2, {k}", "values": dict(split[k])} for k, _ in ARMS] + [{"label": "Versão 0.2, Deep, se todos votassem", "values": dict(everyone)}]
    who = {}
    for r in deep:
        for v, x in r["voted"].items():
            who.setdefault(v, Counter())[x or "faltou"] += 1
    steady = sorted(who, key=lambda v: (who[v]["faltou"], v))
    lead, k = split["Deep"].most_common(1)[0]
    lo, hi = wilson(k, n)
    return {
        "answer": f"Nenhum resultado é garantido. Em {n} sementes no Deep: cooperativa {split['Deep']['cooperativa']}, concessão {split['Deep']['concessao']}, adiamento {split['Deep']['adiamento']}. Na 0.1, no Lite, eram 47, 0 e 3 em 50.",
        "findings": [
            f"O resultado mais comum no Deep é {dict((a, b.lower()) for a, b, _ in VOTE)[lead]}, em {pct(k / n)} das cidades (IC 95%: {pct(lo)} a {pct(hi)}).",
            f"Comparecem {span(turnout['Deep'], 0, 100, '%')} dos adultos no Deep e {span(turnout['Lite'], 0, 100, '%')} no Lite.",
            f"Quem falta decide: se todos votassem, o resultado seria outro em {pct(turned / n)} das cidades.",
            f"Quem mais comparece: {', '.join(name(v) for v in steady[:3])}. Quem mais falta: {', '.join(name(v) for v in steady[-3:])}."],
        "numbers": {"results": {k: dict(c) for k, c in split.items()}, "if_everybody_voted": dict(everyone), "changed_by_absence": {"value": turned / n, "ci": wilson(turned, n)}, "turnout": turnout,
                    "margin": {k: estimate([r["margin"] for r in rs]) for k, rs in by.items()}, "people": {v: dict(c) for v, c in sorted(who.items())}, "assembly": estimate([r["assembly"] for r in deep])},
        "charts": [
            chart("shares", title="Decisão sobre a estação", rows=rows, parts=[list(x) for x in VOTE]),
            chart("spread", title="Vantagem da cooperativa sobre a concessão", groups=[{"label": k, "values": [r["margin"] for r in by[k]], "hue": h} for (k, _), h in zip(ARMS, (SEA, OCHRE, BLUE))], unit="votos de diferença (negativo: concessão na frente)", digits=0)]}


# -- EXP-08: money ----------------------------------------------------------------------------------------------------
BILL = 60


def money_jobs(n: int, live: bool) -> list[dict]:
    shock = [{"do": "blow", "seed": s, "house": h, "bill": BILL, "days": 21} for s in range(n) for h in ("", *HOMES)]
    return shock + [{"do": "fortunes", "seed": s, "people": 60, "days": 20 if live else 60} for s in range(max(2, n // 4))]


LESSONS = (("security", "Mais segurança", BLUE), ("autonomy", "Mais autonomia", OCHRE), ("cooperation", "Mais cooperação", SEA))


def read_money(jobs, results, n) -> dict:
    by = {(j["seed"], j["house"]): r for j, r in zip(jobs, results) if j["do"] == "blow"}
    city = [r for j, r in zip(jobs, results) if j["do"] == "fortunes"]
    extra, paths, safety, lessons = {}, {}, {}, {}
    for h in HOMES:
        hit, calm = [by[s, h]["houses"][h] for s in range(n)], [by[s, ""]["houses"][h] for s in range(n)]
        extra[h] = estimate([sum(a > b + 1 for a, b in zip(x["debt"], y["debt"])) for x, y in zip(hit, calm)])
        m = min(len(x["debt"]) for x in (*hit, *calm))
        paths[h] = [mean(x["debt"][d] - y["debt"][d] for x, y in zip(hit, calm)) for d in range(m)]
        safety[h] = paired([y["safety"] for y in calm], [x["safety"] for x in hit])
        lessons[h] = Counter(k for x in hit for k in x["lessons"])
    m = min(map(len, paths.values()))
    worst, best = max(HOMES, key=lambda h: extra[h]["value"]), min(HOMES, key=lambda h: extra[h]["value"])
    steps = min(len(r["gini"]) for r in city)
    band = [interval([r["gini"][i] for r in city]) for i in range(steps)]
    rank = estimate([r["rank"] for r in city])
    g0, g1 = mean(r["gini"][0] for r in city), mean(r["gini"][steps - 1] for r in city)
    taught = sum(lessons.values(), Counter())
    still = "quase não muda" if rank["value"] >= 0.8 else "muda em parte" if rank["value"] >= 0.5 else "muda bastante"
    return {
        "answer": f"A mesma conta de {BILL} coroas deixa os {name(worst)} {number(extra[worst]['value'], 1)} dias a mais no vermelho e os {name(best)}, {number(extra[best]['value'], 1)}.",
        "findings": [
            f"O sentimento de segurança {moves(safety[worst])} na casa mais atingida: {span(safety[worst], 3, 1, '', True)} em uma escala de 0 a 1.",
            f"A mesma crise ensina coisas diferentes. Nas casas atingidas houve {sum(taught.values())} mudanças de motivação: {', '.join(f'{taught[k]} por {t.lower()}' for k, t, _ in LESSONS)}." if taught else "Nenhuma crise durou o bastante para mudar motivações neste recorte.",
            f"Em cidades geradas com 60 pessoas, a desigualdade (Gini do patrimônio das casas) vai de {number(g0, 2)} a {number(g1, 2)} em {5 * (steps - 1)} dias. A ordem das casas {still}: correlação de {number(rank['value'], 2)} entre a posição inicial e a final."],
        "numbers": {"extra_debt_days": extra, "safety": safety, "lessons": {h: dict(c) for h, c in lessons.items()}, "gini_start": g0, "gini_end": g1, "rank": rank, "cities": len(city), "bill": BILL, "owing": mean(r["owing"] for r in city)},
        "charts": [
            chart("lines", title="Dívida a mais depois da conta inesperada", x=list(range(1, m + 1)), series=[{"label": name(h), "y": paths[h][:m], "hue": c} for h, c in zip(HOMES, HUES)], unit="coroas acima da mesma cidade sem a conta", x_name="Dias depois", digits=0),
            chart("intervals", title="Dias de dívida a mais", rows=[_row(name(h), extra[h], c) for h, c in zip(HOMES, HUES)], unit="dias", digits=1, zero=True),
            *([chart("shares", title="O que a crise ensinou", rows=[{"label": name(h), "values": dict(lessons[h])} for h in HOMES if lessons[h]], parts=[list(x) for x in LESSONS], note="Mudanças de motivação registradas nas casas que receberam a conta.")] if taught else []),
            chart("lines", title="Desigualdade em cidades geradas", x=[5 * i for i in range(steps)], series=[{"label": "Gini", "y": [mean(r["gini"][i] for r in city) for i in range(steps)], "lo": [b[0] for b in band], "hi": [b[1] for b in band], "hue": SEA}], unit="0 (todos iguais) a 1", digits=2, floor=0, ceiling=1)]}


# -- EXP-09: sleep ------------------------------------------------------------------------------------------------------
SLEEPER, NOISES, LIGHT = "vit.ines", (0.1, 0.5, 0.9), ((0.15, "sono pesado"), (0.85, "sono leve"))
BEDS = (("cama_basica", "Cama básica"), ("cama_premium", "Cama premium"))


def sleep_jobs(n: int, live: bool) -> list[dict]:
    return [{"do": "nights", "seed": s, "vit": SLEEPER, "bed": b, "sensitivity": x, "noise": q, "days": 7} for s in range(n) for b, _ in BEDS for x, _ in LIGHT for q in NOISES]


def read_sleep(jobs, results, n) -> dict:
    by: dict = {}
    for j, r in zip(jobs, results):
        by.setdefault((j["bed"], j["sensitivity"], j["noise"]), []).append(r)
    quality = [[100 * mean(r["quality"] for r in by[b, x, q]) for q in NOISES] for b, _ in BEDS for x, _ in LIGHT]
    labels = [f"{t}, {u}" for _, t in BEDS for _, u in LIGHT]
    gain = {(x, q, k): paired([r[k] for r in by["cama_basica", x, q]], [r[k] for r in by["cama_premium", x, q]]) for x, _ in LIGHT for q in NOISES for k in ("energy", "hours", "free")}
    calm = {x: paired([r["quality"] for r in by["cama_basica", x, NOISES[0]]], [r["quality"] for r in by["cama_basica", x, NOISES[-1]]]) for x, _ in LIGHT}
    hours = paired([mean(r["hours"] for r in rs) for rs in zip(*(by["cama_basica", x, q] for x, _ in LIGHT for q in NOISES))], [mean(r["hours"] for r in rs) for rs in zip(*(by["cama_premium", x, q] for x, _ in LIGHT for q in NOISES))])
    free = paired([mean(r["free"] for r in rs) for rs in zip(*(by["cama_basica", x, q] for x, _ in LIGHT for q in NOISES))], [mean(r["free"] for r in rs) for rs in zip(*(by["cama_premium", x, q] for x, _ in LIGHT for q in NOISES))])
    return {
        "answer": f"Mudam. Com a cama premium a pessoa se recupera antes e dorme {number(-60 * hours['value'], 0)} minutos a menos por noite. A rua barulhenta tira {number(-100 * calm[0.85]['value'], 1)} pontos do sono leve e {number(-100 * calm[0.15]['value'], 1)} do pesado.",
        "findings": [
            f"Da rua quieta à barulhenta, a qualidade do sono muda {span(calm[0.85], 1, 100, ' pontos', True)} com sono leve e {span(calm[0.15], 1, 100, ' pontos', True)} com sono pesado.",
            f"Horas de sono com a cama premium em vez da básica: {span(hours, 2, 1, ' h', True)}. Tempo livre: {span(free, 2, 1, ' h', True)} por dia.",
            f"A energia ao acordar {moves(gain[0.85, 0.9, 'energy'])} com a cama premium para quem tem sono leve em rua barulhenta: {span(gain[0.85, 0.9, 'energy'], 1, 1, ' pontos', True)}. O despertador do corpo compensa parte da diferença dormindo mais."],
        "numbers": {"quality": dict(zip(labels, quality)), "noise_effect": {str(k): e for k, e in calm.items()}, "hours_gain": hours, "free_gain": free, "bed_gain": {f"{x}|{q}|{k}": e for (x, q, k), e in gain.items()},
                    "woken": {f"{b}|{x}|{q}": mean(r["woken"] for r in rs) for (b, x, q), rs in by.items()}},
        "charts": [
            chart("grid", title=f"Qualidade do sono de {name(SLEEPER)}", columns=["rua quieta", "rua média", "rua barulhenta"], rows=labels, cells=quality, digits=0, note="Média de 7 noites. 100 é a recuperação de referência do modelo: cama básica, silêncio e calma. Tudo o mais é igual."),
            chart("intervals", title="Horas de sono poupadas pela cama premium", rows=[_row(f"{u.capitalize()}, {t}", {**e, "value": -e["value"], "lo": -e["hi"], "hi": -e["lo"]}, h) for (x, u), h in zip(LIGHT, (SEA, BRICK)) for q, t in zip(NOISES, ("quieta", "média", "barulhenta")) for e in [gain[x, q, "hours"]]],
                  unit="horas por noite", digits=2, zero=True)]}


# -- EXP-10: half a year --------------------------------------------------------------------------------------------------
def long_jobs(n: int, live: bool) -> list[dict]:
    return [{"do": "seasons", "seed": s, "windows": 2 if live else 6} for s in range(n)]


def read_long(jobs, results, n) -> dict:
    k = len(results[0]["windows"])
    x = [30 * (i + 1) for i in range(k)]

    def path(key, scale=1.0):
        cols = [[r["windows"][i][key] * scale for r in results] for i in range(k)]
        ci = [interval(c) for c in cols]
        return {"y": [mean(c) for c in cols], "lo": [a for a, _ in ci], "hi": [b for _, b in ci]}
    p = {key: path(key, s) for key, s in (("need_mean", 1), ("between", 1), ("entropy", 1), ("resentful", 100), ("affection", 1), ("ms", 1), ("bytes", 1 / 1024), ("money", 0.01), ("debt", 0.01), ("drift", 1), ("memories", 1), ("gini_cash", 1), ("collapses", 1))}
    broken = [q for r in results for q in r["problems"]]
    growth = p["bytes"]["y"][-1] / p["bytes"]["y"][0]
    done = sum(r["repair"] >= 1 for r in results)
    return {
        "answer": f"A cidade se mantém de pé por {30 * k} dias em {n} de {n} sementes, sem conta quebrada nem estado inválido." if not broken else f"Foram encontrados {len(broken)} problemas de integridade em {n} sementes.",
        "findings": [
            f"As necessidades ficam estáveis: {number(p['need_mean']['y'][0], 1)} de 100 no primeiro mês e {number(p['need_mean']['y'][-1], 1)} no último.",
            f"As pessoas continuam diferentes entre si: a distância média de comportamento vai de {number(p['between']['y'][0], 2)} a {number(p['between']['y'][-1], 2)}.",
            f"O temperamento muda devagar: {number(p['drift']['y'][-1], 3)} de distância média depois de {30 * k} dias, em uma escala de 0 a 1.",
            f"O arquivo salvo cresce {number(100 * (growth - 1), 0)}% entre o primeiro e o último mês, e um dia simulado passa de {number(p['ms']['y'][0], 0)} a {number(p['ms']['y'][-1], 0)} ms. A obra da estação terminou em {done} de {n} cidades."],
        "numbers": {**p, "problems": len(broken), "repair_done": done, "lowest_institution_balance": min(r["solvent"] for r in results) / 100, "days": 30 * k},
        "charts": [
            chart("lines", title="Necessidades atendidas", x=x, series=[{"label": "Média", **p["need_mean"], "hue": SEA}], unit="0 a 100", digits=1, floor=0, ceiling=100),
            chart("lines", title="Distância entre o comportamento das pessoas", x=x, series=[{"label": "Distância", **p["between"], "hue": SEA}], unit="0 (iguais) a 1 (nada em comum)", digits=2, floor=0, ceiling=1),
            chart("lines", title="Vínculos com mágoa", x=x, series=[{"label": "Com mágoa", **p["resentful"], "hue": BRICK}], unit="% de todos os vínculos", digits=1, floor=0),
            chart("lines", title="Tamanho do arquivo salvo", x=x, series=[{"label": "KB", **p["bytes"], "hue": BLUE}], unit="KB", digits=0, floor=0)]}


# -- sensitivity -------------------------------------------------------------------------------------------------------------
KNOBS = ("need_weight", "need_curve", "drive_weight", "drive_contrast", "drive_satiation", "personality_weight", "emotion_weight", "hedonic_adaptation", "relation_weight", "memory_weight", "impulse_weight", "habit_weight", "duty_weight", "time_cost",
         "money_cost", "repeat_weight", "temperature_deep", "explore_rate", "negativity", "relation_step", "sleep_tau_h", "wage_scale", "house_cost_scale", "vote_material", "vote_values", "vote_social")
OUTPUTS = (("need_mean", "Necessidades"), ("entropy", "Imprevisibilidade"), ("between", "Diferença"), ("met", "Encontros"), ("resentful", "Mágoa"), ("turnout", "Comparecimento"), ("margin", "Voto"), ("debt", "Dívida"))
LEVELS = 4


def morris_jobs(n: int, live: bool) -> list[dict]:
    """Morris design: n trajectories, each moving one parameter at a time by 2/3 of its range."""
    rnd = random.Random(20)
    meta = load().param_meta
    knobs = KNOBS[:8] if live else KNOBS
    out = []
    for t in range(n):
        point = {k: rnd.randrange(LEVELS // 2) / (LEVELS - 1) for k in knobs}
        order = list(knobs)
        rnd.shuffle(order)
        jump = {k: LEVELS / (2 * (LEVELS - 1)) for k in knobs}
        for k in knobs:
            if rnd.random() < 0.5:  # start from the upper half and move down
                point[k] += jump[k]
                jump[k] = -jump[k]

        def job(step, moved):
            params = {k: round(meta[k]["range"][0] + x * (meta[k]["range"][1] - meta[k]["range"][0]), 6) for k, x in point.items()}
            return [{"do": "morris", "seed": s, "trajectory": t, "step": step, "moved": moved, "jump": jump.get(moved, 0.0), "params": params, "days": 8} for s in (2 * t, 2 * t + 1)]
        out += job(0, "")
        for i, k in enumerate(order, 1):
            point[k] += jump[k]
            out += job(i, k)
    return out


def read_morris(jobs, results, n) -> dict:
    runs: dict = {}
    for j, r in zip(jobs, results):
        runs.setdefault((j["trajectory"], j["step"]), []).append((j, r))
    effects: dict = {k: {o: [] for o, _ in OUTPUTS} for k in KNOBS}
    values: dict = {o: [] for o, _ in OUTPUTS}
    for (t, step), pair in runs.items():
        now = {o: mean(r[o] for _, r in pair) for o, _ in OUTPUTS}
        for o in now:
            values[o].append(now[o])
        if step:
            before = {o: mean(r[o] for _, r in runs[t, step - 1]) for o, _ in OUTPUTS}
            j = pair[0][0]
            for o in now:
                effects[j["moved"]][o].append((now[o] - before[o]) / j["jump"])
    scale = {o: sd(values[o]) or 1.0 for o, _ in OUTPUTS}
    knobs = [k for k in KNOBS if any(effects[k].values())]
    mu = {k: {o: mean(abs(e) for e in effects[k][o]) / scale[o] for o, _ in OUTPUTS} for k in knobs}
    way = {k: {o: mean(effects[k][o]) / scale[o] for o, _ in OUTPUTS} for k in knobs}
    spread_ = {k: {o: sd(effects[k][o]) / scale[o] for o, _ in OUTPUTS} for k in knobs}
    order = sorted(knobs, key=lambda k: -max(mu[k].values()))
    first = {o: max(knobs, key=lambda k: mu[k][o]) for o, _ in OUTPUTS}
    quiet = [k for k in reversed(order)][:4]
    meta = load().param_meta
    title = lambda k: meta[k]["name"]  # noqa: E731
    return {
        "answer": f"Os parâmetros que mais deslocam cada resultado: “{title(first['need_mean'])}” nas necessidades, “{title(first['entropy'])}” na imprevisibilidade, “{title(first['between'])}” na diferença entre pessoas e “{title(first['margin'])}” no voto.",
        "findings": [
            f"Parâmetros com menor efeito em todas as medidas: {', '.join(title(k) for k in quiet)}.",
            f"No voto, o parâmetro mais forte desloca {number(mu[first['margin']]['margin'], 1)} desvios-padrão, com dispersão de {number(spread_[first['margin']]['margin'], 1)}. Quanto maior a dispersão, mais o sentido do efeito depende dos outros parâmetros e do acaso.",
            "Os intervalos testados são hipóteses de desenho, e não faixas medidas em pessoas."],
        "numbers": {"mu_star": mu, "mu": way, "sigma": spread_, "output_sd": scale, "trajectories": n},
        "charts": [chart("grid", title="Quanto cada parâmetro desloca cada medida", columns=[t for _, t in OUTPUTS], rows=[title(k) for k in order], cells=[[mu[k][o] for o, _ in OUTPUTS] for k in order], digits=1, lo=0,
                         note="Efeito elementar médio em valor absoluto (Morris), em desvios-padrão da medida, para um passo do tamanho da faixa inteira.")]}


ARRAYS = "Precisa do NumPy e do SciPy, e usa a placa NVIDIA só quando ela termina antes."
LIBRARIES = ("numpy", "scipy")
SPECS = (
    Spec("EXP-01", "Cinco temperamentos, a mesma vida", "Personalidades diferentes se comportam de forma diferente nas mesmas circunstâncias?",
         "Cinco adultos de 22 a 31 anos, um por família. O temperamento e as motivações de cada um são colocados na vida de cada um dos cinco: 25 combinações, 7 dias, mesmas sementes. Casa, trabalho, corpo, vínculos e lembranças ficam com a vida.",
         "sementes", 100, 4, 12, cross_jobs, read_personality, "cross"),
    Spec("EXP-02", "O mesmo temperamento, cinco vidas", "Quanto do comportamento vem da personalidade, da vida e do acaso?",
         "O mesmo desenho do EXP-01, lido pelo outro lado. A variação é repartida entre temperamento, vida, a combinação dos dois e o acaso entre sementes.", "sementes", 100, 4, 12, cross_jobs, read_circumstance, "cross"),
    Spec("EXP-03", "Com e sem lembranças", "O que alguém viveu muda o que faz depois?",
         "Pares de cidades com a mesma semente, por 28 dias. Em uma delas as lembranças episódicas não entram nas decisões. Além disso, a cada 3 horas cada escolha é refeita sem uma das razões, para ver se a melhor opção mudaria.", "pares de cidades", 100, 6, 20, memory_jobs, read_memory),
    Spec("EXP-04", "Lite e Deep", "O que a profundidade compra, e quanto custa?", "Pares de cidades com a mesma semente, 14 dias, uma em cada modo. O reconhecimento usa a mesma técnica da auditoria da 0.1.", "pares de cidades", 100, 8, 30, depth_jobs, read_depth),
    Spec("EXP-05", "Filhos não são cópias", "A herança cria semelhança sem repetição, e ela aparece no comportamento?",
         "Primeiro a regra de herança sozinha, em 2.000 famílias por semente e nove gerações. Depois cidades geradas com 60 pessoas aparentadas, 10 dias, comparando corpo e hábitos de pais e filhos.", "sementes", 100, 6, 20, heredity_jobs, read_heredity),
    Spec("EXP-06", "O telhado de todo mundo", "Vizinhos cooperam quando seria mais barato esperar pelos outros?",
         "Seis vizinhos, 60 rodadas de chuva. Sete formações e três custos. Os equilíbrios de Nash de uma rodada são calculados por enumeração e servem de referência, sem supor que alguém os siga.", "repetições por formação", 200, 40, 200, roof_jobs, read_roof),
    Spec("EXP-07", "Quem aparece para votar", "O destino da estação está decidido de antemão?", "A campanha e a primeira votação, até o dia 7. No mesmo dia pergunta-se a preferência de todos os adultos, inclusive de quem não vai votar.", "cidades por braço", 200, 16, 40, vote_jobs, read_vote),
    Spec("EXP-08", "A mesma conta em cinco casas", "Quem aguenta um imprevisto, e o que aprende com ele?",
         "No dia 3, uma conta de 60 coroas chega a uma das casas. A comparação é com a mesma cidade sem a conta, por 21 dias. A desigualdade de longo prazo é medida em cidades geradas com 60 pessoas por 60 dias.", "sementes", 100, 3, 8, money_jobs, read_money),
    Spec("EXP-09", "Cama, barulho e sono leve", "Objetos e predisposições mudam o descanso?", "Doze noites possíveis para a mesma pessoa: duas camas, dois tipos de sono e três ruas. Sete noites cada, com as mesmas sementes.", "sementes", 100, 6, 16, sleep_jobs, read_sleep),
    Spec("EXP-10", "Seis meses em Porto da Lua", "A cidade se sustenta no longo prazo?", "Cidades completas por 180 dias, medidas em janelas de 30 dias.", "cidades", 20, 2, 4, long_jobs, read_long),
    Spec("EXP-11", "A sorte do dia da votação", "Quanto do futuro da estação se decide só no dia de votar?",
         "O motor vive a campanha até a manhã da votação. Dali em diante cada adulto tem uma chance de comparecer e uma chance de marcar cada proposta. Esse dia é sorteado de novo milhares de vezes para cada campanha. " + ARRAYS,
         "campanhas", 200, 8, 24, B.ballot_jobs, B.read_ballots, needs=LIBRARIES),
    Spec("EXP-12", "O que pesa na hora de escolher", "Que razões mandam na escolha do minuto, sozinhas e combinadas?",
         "Decisões gravadas do motor são refeitas com milhares de combinações de pesos, todos mudando ao mesmo tempo dentro das faixas do EXP-S. Os índices de Sobol repartem a variação entre os pesos. A situação fica congelada: só o efeito imediato entra. " + ARRAYS,
         "cidades gravadas", 8, 1, 4, B.choice_jobs, B.read_choices, needs=LIBRARIES),
    Spec("EXP-13", "A mesma situação, outra pessoa", "Dois Vits escolheriam igual se estivessem no lugar um do outro?",
         "Cada decisão gravada é refeita pelas 30 pessoas da cidade. Só mudam temperamento, motivações e imprevisibilidade pessoal. Todo o resto continua como estava. " + ARRAYS, "cidades gravadas", 8, 1, 4, B.cast_jobs, B.read_cast, needs=LIBRARIES),
    Spec("EXP-14", "A mesma vida, outra sorte", "O que decide quando um impulso aparece: a vida ou o acaso?",
         "Uma semana de cada pessoa é gravada com tudo o que acelera ou freia seus impulsos. A mesma semana é repetida com outros sorteios dos relógios de Weibull. " + ARRAYS, "semanas gravadas", 24, 2, 8, B.luck_jobs, B.read_luck, needs=LIBRARIES),
    Spec("EXP-15", "Quando a cooperação cede", "A partir de que custo os vizinhos param de ajudar?",
         "O jogo do telhado do EXP-06 em 81 combinações de custo e disposição para cooperar, sempre com as mesmas vizinhanças e os mesmos sorteios. Mais 18 combinações testam a confiança inicial. " + ARRAYS, "vizinhanças por combinação", 2000, 100, 400, B.map_jobs, B.read_map, needs=LIBRARIES),
    Spec("EXP-16", "Quantos dias pagam a conta", "Quanto tempo de vida comum cobre um imprevisto?",
         "Semanas inteiras de entradas e saídas de cada casa são observadas no motor e coladas ao acaso, até meio ano. Mede-se o primeiro dia em que o saldo acumulado cobre a conta. Ninguém reage à conta: isso é o EXP-08. " + ARRAYS,
         "cidades gravadas", 40, 3, 10, B.saving_jobs, B.read_savings, needs=LIBRARIES),
    Spec("EXP-S", "Sensibilidade dos parâmetros", "Quais hipóteses de desenho mais mudam os resultados?",
         "Método de Morris: trajetórias que mexem em um parâmetro por vez, com duas sementes por ponto e 8 dias. A versão ao vivo usa só oito parâmetros.", "trajetórias", 12, 2, 4, morris_jobs, read_morris),
)
BY_ID = {s.id: s for s in SPECS}


def run(spec: Spec, n: int, live: bool = True, progress=None, runs: dict | None = None, pool: Pool | None = None) -> dict:
    """Execute one experiment. ``runs`` caches results of designs shared by two experiments."""
    missing = [x for x in spec.needs if find_spec(x) is None]
    if missing:
        raise Unavailable(f"Este experimento precisa de {' e '.join({'numpy': 'NumPy', 'scipy': 'SciPy'}[x] for x in missing)}. O README explica como instalar o extra opcional.")
    jobs = spec.jobs(n, live)
    key = (spec.design or spec.id, n, live)
    t0 = time.perf_counter()
    if runs is not None and key in runs:
        results, seconds = runs[key]
    else:
        if pool:
            results = pool.map(work, jobs, progress)
        else:
            with Pool() as own:
                results = own.map(work, jobs, progress)
        seconds = round(time.perf_counter() - t0, 1)
        if runs is not None:
            runs[key] = (results, seconds)
    t0 = time.perf_counter()
    out = spec.read(jobs, results, n)
    if spec.needs:  # here the reading is most of the work
        seconds = round(seconds + time.perf_counter() - t0, 1)
    broken = [p for r in results for p in r.get("problems", ())]
    return {"id": spec.id, "n": n, "unit": spec.unit, "runs": out.get("runs", len(jobs)), "seconds": seconds, "live": live, "integrity": len(broken), "charts": [draw(c) for c in out["charts"]] if live else out["charts"],
            **{k: out[k] for k in ("answer", "findings", "numbers")}}


def stamp() -> dict:
    return {"engine": __version__, "content": load().hash, "python": platform.python_version(), "system": f"{platform.system()} {platform.release()}"}


def listing(root: Path) -> dict:
    """Description of every experiment with the results shipped in the package, charts already drawn."""
    path = root / "reports" / RESULTS
    data = json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}
    done = data.get("experiments", {})
    items = []
    for s in SPECS:
        r = done.get(s.id)
        items.append({"id": s.id, "title": s.title, "question": s.question, "method": s.method, "unit": s.unit, "full": s.full, "quick": s.quick, "live_limit": s.live_limit,
                      "result": {**{k: r[k] for k in ("n", "unit", "runs", "seconds", "answer", "findings", "integrity")}, "charts": [draw(c) for c in r["charts"]]} if r else None})
    return {"experiments": items, "made_with": data.get("made_with"), "current": load().hash, "date": data.get("date", "")}
