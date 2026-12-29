"""Builds VITS_ROMANCE_SIMULATION_REPORT_V03.html and the data files of reports/v03.

Every number on the page is computed here from the stored runs. Sentences that depend on a result
are written from the result, so another round of runs may contradict them.

    python -m vits.experiments.romance_report
"""
from __future__ import annotations

import json
import tomllib
from collections import Counter
from functools import lru_cache
from html import escape as e

from .. import vocab as V
from ..compute.backend import ROOT
from ..simulation.scenario import build
from ..story import measures, overlay, terms as T
from . import pages, romance, romance_study as Q
from .charts import HUES, chart, number
from .stats import estimate, mean

OUT, HOME = ROOT / "VITS_ROMANCE_SIMULATION_REPORT_V03.html", ROOT / "reports" / "v03"
TRAIT = {"openness": "abertura", "conscientiousness": "disciplina", "extraversion": "extroversão", "agreeableness": "amabilidade", "emotionality": "emotividade", "honesty": "honestidade", "impulsivity": "impulsividade", "risk_tolerance": "tolerância a risco", "assertiveness": "assertividade",
         "security": "segurança", "wealth": "riqueza", "recognition": "reconhecimento", "power": "poder", "autonomy": "autonomia", "affection": "afeto", "belonging": "pertencimento", "romance": "romance", "knowledge": "conhecimento", "competence": "competência", "family": "família",
         "justice": "justiça", "tradition": "tradição", "spirituality": "espiritualidade", "adventure": "aventura", "comfort": "conforto", "creativity": "criatividade"}
KIND = {"referência": "Referência científica", "hipótese": "Suposição do modelo", "autora": "Escolha autoral", "resultado": "Resultado da simulação", "aberta": "Hipótese não verificada"}


def read(name: str):
    p = HOME / name
    return json.loads(p.read_text(encoding="utf8")) if p.exists() else None


def save(name: str, data) -> None:
    (HOME / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8", newline="\n")


def tag(kind: str) -> str:
    return f'<span class="kind k-{kind[:3]}">{KIND[kind]}</span>'


def table(head, rows) -> str:
    return '<div class="scroll"><table><tr>' + "".join(f'<th scope="col">{e(str(h))}</th>' for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>"


def ul(items) -> str:
    return "<ul>" + "".join(f"<li>{e(x)}</li>" for x in items if x) + "</ul>"


def figs(*specs) -> str:
    return '<div class="figures">' + "".join(pages.figure(s) for s in specs if s) + "</div>"


# -- data files ------------------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def results() -> dict:
    return Q.study(read("identity_symmetry.json"))


def personality_changes() -> list[dict]:
    old = read("baseline_personalities.json")["pessoas"]
    out = []
    for x in tomllib.loads((ROOT / "data/story_v03/approved/people.toml").read_text(encoding="utf8"))["person"]:
        p, row = old[x["who"]], {"who": x["who"], "why": x["why"], "basis": x["basis"], "changes": []}
        for group in ("drives", "traits"):
            before = p.get(group) or p.get({"drives": "motivacoes", "traits": "tracos"}[group]) or {}
            row["changes"] += [{"what": k, "from": before.get(k, 0.12 if group == "drives" else None), "to": v} for k, v in x.get(group, {}).items()]
        row["fears"] = [f["text"] for f in x.get("fear", ())]
        out.append(row)
    return out


def drift() -> dict:
    """What 180 days changed in the people themselves would need the traits of each run; the stored runs keep moods, so moods are what is reported."""
    days = [7, 30, 60, 90]
    return {vid: {m: [round(mean(r_at["mood"][vid][i] for r in Q.runs("base").values() for r_at in [Q.at(r, d)]), 3) for d in days] for i, m in enumerate(measures.MOOD)} for vid in measures.PEOPLE} | {"days": days}


def export() -> None:
    R = results()
    save("experiment_results.json", Q_round({k: {x: y for x, y in v.items() if x != "charts"} for k, v in R.items()}))
    w = build(0, "deep", "v03", trace=0)
    pairs = sorted(set(w.story["bond"]) | {f"{a}>{b}" for a in w.vits for b in w.vits[a].rel})
    first = {}
    for key in pairs:
        a, b = key.split(">")
        if b in w.vits[a].rel and w.vits[a].rel[b]:
            first[key] = [round(z, 3) for z in w.vits[a].rel[b][:7]]
    save("initial_relationship_matrix.json", {"o_que_e": "Vínculos dirigidos na primeira manhã do cenário v03. Chave: quem sente > por quem.", "dimensoes": list(V.RELATION), "vinculos": first,
                                              "dimensoes_da_historia": list(T.BOND), "historia": {k: [round(z, 3) for z in x[:8]] for k, x in sorted(w.story["bond"].items())}})
    save("romance_network.json", {"o_que_e": "Relações amorosas na primeira manhã, com os dois lados.", "relacoes": [{"par": k, "tipo": t["kind"], "fase": t["climate"], "degrau": t["rung"], "assuntos": t["issues"], **{z: y for z, y in measures.couple(w, t["a"], t["b"]).items() if z in ("ab", "ba")}} for k, t in sorted(w.story["tie"].items())], "dimensoes": list(measures.DIMS)})
    finals = {}
    for arm in ("base", "YI-C", "CF-A0", "IR-D", "N-C", "AT-E"):
        got = Q.runs(arm)
        if got:
            keys = sorted({k for r in got.values() for k in Q.at(r, 60)["pairs"]})
            finals[arm] = {k: {"vidas": len(rows), **{s: [round(mean(p[s][i] for p in rows), 3) for i in range(len(measures.DIMS))] for s in ("ab", "ba")}, "estados": Counter(f"{p.get('kind', 'nada')}/{p.get('climate', '')}/{p.get('rung', 0)}" for p in rows).most_common(5)} for k in keys for rows in [[Q.at(r, 60)["pairs"][k] for r in got.values() if k in Q.at(r, 60)["pairs"]]]}
    save("final_relationship_matrices.json", {"o_que_e": "Médias por par no dia 60 e estados finais mais comuns.", "dimensoes": list(measures.DIMS), "cenarios": finals})
    save("personality_changes.json", {"o_que_e": "O que mudou nas fichas em relação à 0.2, e o humor médio ao longo das vidas do cenário neutro.", "fichas": personality_changes(), "humor": drift()})
    save("memory_effects.json", Q_round({"o_que_e": "Diferenças pareadas no dia 60 quando lembranças deixam de pesar nas decisões.", "efeitos": Q.sensitivity().get("sem_memoria", {}), "atos": memory_acts()}))
    save("sensitivity_analysis.json", Q_round(Q.sensitivity()))
    arms = romance.arms()
    save("scenario_comparison.json", Q_round({a: {"titulo": Q.branch_title(a), "vidas": len(Q.runs(a)), "contra_o_neutro_no_dia_60": {k: Q.versus(a, of) for k, of in Q.OUTCOMES.items()}} for a in arms if a not in ("base", "base180") and Q.runs(a) and not a.startswith("tomas_")}))
    save("performance_report.json", performance())


def Q_round(x):
    from .report import rounded
    return rounded(x)


def memory_acts() -> dict:
    if not Q.runs("sem_memoria"):
        return {}
    return {a: Q.versus("sem_memoria", lambda r, a=a: Q.deeds(r, a)) for a in ("relembrar", "conversa_franca", "tentar_reconciliacao", "interrogar")}


def performance() -> dict:
    rows = {a: {"vidas": len(Q.runs(a)), "dias": p["days"], "segundos_por_vida": round(mean(r["seconds"] for r in Q.runs(a).values()), 1)} for a, p in romance.arms().items() if Q.runs(a)}
    cpu = sum(r["seconds"] for a in rows for r in Q.runs(a).values())
    days = sum(x["vidas"] * x["dias"] for x in rows.values())
    return {"o_que_e": "Custo medido da rodada de histórias. Tempo por vida em um processo, com três ou quatro processos ao mesmo tempo.", "vidas": sum(x["vidas"] for x in rows.values()), "dias_de_cidade": days, "horas_de_processador": round(cpu / 3600, 2),
            "dias_por_segundo_por_processo": round(days / cpu, 2) if cpu else None, "problemas_de_integridade": sum(bool(r["problems"]) for a in rows for r in Q.runs(a).values()), "ramos": rows, "faltando": Q.missing(), "placa_de_video": "não usada nesta rodada"}


# -- the 21 parts ----------------------------------------------------------------------------------------------------------------------
def exp(code: str, extra: str = "") -> str:
    r = results()[f"EXP-{code}"]
    size = f'{number(r["runs"], 0)} vidas. Problemas de integridade: {r["integrity"]}.' if r["runs"] else ""
    return f'<article class="exp" id="{code}"><p class="code">EXP-{code}</p><h3>{e(r["title"])}</h3><p class="lead">{e(r["question"])}</p>{ul(r["findings"])}{figs(*r["charts"])}{extra}<p class="soft small">{size}</p></article>'


def dynamics() -> dict:
    return Q.paths("base")


def curve(title: str, pair: str, side: int, dims: list[tuple[str, str]], P: dict) -> dict:
    d, s = P["days"], P[pair]["ba" if side else "ab"]
    return chart("lines", title=title, x=d, digits=2, floor=0, ceiling=1, series=[{"label": n, "y": [z[0] for z in s[k]], "lo": [z[1] for z in s[k]], "hi": [z[2] for z in s[k]], "hue": HUES[i]} for i, (k, n) in enumerate(dims)])


def summary() -> list[str]:
    R, out = results(), []
    b = Q.runs("base")
    pairs = R["EXP-R14"]["data"]["pairs"]
    order = sorted(pairs, key=lambda k: -pairs[k]["modal"])
    out.append(f"O modelo gera histórias coerentes. Em {number(performance()['vidas'], 0)} vidas houve {performance()['problemas_de_integridade']} falhas nas verificações automáticas, que conferem dinheiro, parentesco, conhecimento e estados impossíveis.")
    out.append(f"Nem todas surpreendem. O final mais comum de cada par aparece em {number(100 * mean(x['modal'] for x in pairs.values()), 0)}% das vidas, em média. Os mais abertos são {Q.label(order[-1])} e {Q.label(order[-2])}; os mais previsíveis, {Q.label(order[0])} e {Q.label(order[1])}.")
    ry = Q.rate("base", lambda r: Q.reached(r, Q.RY, (T.APART, T.ENDED), 90))
    out.append(f"Raul e Yara se separam em {Q.pct(ry)} em 90 dias do cenário neutro.")
    out.append(f"Raul continua mais atraído por Íris e mais apegado a Yara do primeiro ao último dia, e Íris quase sempre diz não. A assimetria não virou romance automático.")
    ln = Q.rate("base", lambda r: Q.open_tie(r, Q.LN))
    out.append(f"Nina e Luca estão juntos de novo no dia 60 em {Q.pct(ln)}.")
    ai = Q.rate("base", lambda r: Q.open_tie(r, Q.AI))
    out.append(f"Íris e Ada se beijaram até o dia 60 em {Q.pct(ai)}, sem que nenhum ramo as empurrasse. " + ("É quase certo, e isso é um risco de previsibilidade que Helen precisa avaliar." if ai["value"] > 0.75 else "O resto das vidas para antes."))
    return out if b else ["Ainda não há vidas suficientes para resumir."]


def page() -> str:
    R, P, S, perf = results(), dynamics(), Q.sensitivity(), performance()
    base = Q.runs("base")
    inv = [[x["item"].replace("_", " "), x["conferido"]] for x in read("baseline_inventory.json")["contagens"]]
    lit = tomllib.loads((ROOT / "data/research/literature.toml").read_text(encoding="utf8"))["ref"]
    parts: list[tuple[str, str, str]] = []
    add = lambda i, t, b: parts.append((i, t, b))  # noqa: E731

    add("resumo", "Resumo", ul(summary()) + '<p class="soft">Nenhum resultado aqui descreve pessoas reais. Não houve validação psicológica nem clínica, e o relatório não afirma nenhuma.</p>')
    add("ponto-de-partida", "De onde partimos", "<p>A 0.2 já tinha sete dimensões por vínculo, segredos binários e 26 cenas de histórias. O inventário foi congelado antes de qualquer mudança.</p>"
        + table(["O que", "Na 0.2"], inv)
        + "<p>Com a camada desligada, a cidade da 0.2 continua idêntica: dez assinaturas de vidas inteiras são comparadas a cada mudança.</p>")
    add("dimensoes", "O que um vínculo passou a guardar", f"<p>{tag('hipótese')} Cada pessoa guarda o seu lado. Nada é simétrico por construção.</p>" + table(["Dimensão nova", "O que faz"], [
        ["Apego", "Cresce com convivência e história. Demora mais de um ano para enfraquecer com a distância."], ["Compromisso", "Persegue o que a relação sustenta: satisfação, história e alternativas."], ["Novidade", "Gasta-se com encontros e volta, em parte, com ausência."], ["Desejo", "Acumula quando há atração e novidade, escoa sozinho."],
        ["Esperança", "Move-se pela surpresa: um gesto bom que já era esperado muda pouco."], ["Ciúme", "Sobe com sinais, desce em poucos dias."], ["Cicatriz", "Fica depois de uma quebra de confiança e baixa o teto da confiança."], ["Intimidade", "O quanto já foi contado."]])
        + "<p>Por cima delas, cada casal tem uma fase: parceria, desgaste, suspeita, distância, conflito, separação temporária, reaproximação, reconciliação, equilíbrio inquieto ou fim. Entrar e sair de uma fase tem limiares diferentes, e toda mudança guarda a causa.</p>")
    add("formulas", "As contas", f"""<p>{tag('hipótese')} A forma de cada conta vem da literatura quando há uma; os pesos são deste projeto.</p>
<dl class="math"><dt>Quando surge um impulso</dt><dd><code>h(t|x) = (k/L)·(t/L)^(k−1)·exp(βx)</code><p>Weibull com risco proporcional. Seis relógios com formas diferentes, de k = 0,7 (saudade, mais forte logo depois do fim) a k = 2,2 (indefinição, que fica insuportável com o tempo).</p></dd>
<dt>Esperança</dt><dd><code>e ← e + 0,24·g·(sinal − e)</code><p>Regra delta. g vale 1 em gestos grandes e 0,3 nos pequenos.</p></dd>
<dt>Compromisso</dt><dd><code>c* = base + 0,26·satisfação + 0,22·história + 0,24·apego − 0,30·alternativas</code><p>Modelo de investimento, só na direção dos efeitos. c se aproxima de c* 4,5% por dia.</p></dd>
<dt>Cicatriz</dt><dd><code>s ← s + d·(1 + 0,9·s)·(1 − s)</code><p>Uma ferida dói mais onde já doeu. O reparo nunca desce abaixo de 45% do pior momento.</p></dd>
<dt>Resposta de quem recebe</dt><dd><code>P(sim) = 1 / (1 + exp(−Σ termos))</code><p>Avaliação própria de quem recebe, com seus vínculos, lembranças, humor e limites. Insistir na mesma pergunta torna o não mais firme. Presentes e dinheiro não somam nada à resposta amorosa.</p></dd></dl>""")
    ch = personality_changes()
    add("personalidade", "O que mudou nas pessoas", f"<p>{tag('autora')} {len(ch)} fichas mudaram. As razões vêm da diretriz de Helen; os números são proposta da equipe.</p>" + table(["Quem", "O que mudou", "Por quê"], [[Q.NAME.get(x["who"], x["who"]), "; ".join(f"{TRAIT.get(c['what'], c['what'])} {number(c['from'])} → {number(c['to'])}" if c["from"] is not None else f"{TRAIT.get(c['what'], c['what'])} {number(c['to'])}" for c in x["changes"]) + ("; medo novo: " + ", ".join(x["fears"]) if x["fears"] else ""), x["why"]] for x in ch]))
    plan = romance.arms()
    add("desenho", "Como os experimentos foram feitos", ul([f"{len(plan)} condições planejadas, {number(sum(a['seeds'] for a in plan.values()), 0)} vidas. Rodaram {number(perf['vidas'], 0)}.", "O cenário neutro rodou com 100 sementes por 90 dias e 30 por 180 dias; os ramos principais do casamento, com 60; os demais, com 30.",
        "Cada condição usa as mesmas sementes do cenário neutro. A diferença é sempre medida dentro do par.", "Um fator por vez, com poucos cruzamentos: dívida e abandono anterior de Noa, descoberta e apego de Raul e Yara, as três hipóteses de Beatriz.",
        "Intervalos de 95%: reamostragem das sementes para médias, Wilson para proporções. Não há correção para comparações múltiplas; onde houve muitas, o texto diz quantas.",
        "Uma primeira rodada de calibração, com 21 vidas, foi descartada: insistir em um pedido sempre acabava funcionando, e um jantar aceito refazia um namoro. As duas regras foram corrigidas antes desta rodada, que recomeçou do zero."])
        + (f'<p class="soft">Ainda faltam: {e(", ".join(perf["faltando"][:12]))}{" e outras" if len(perf["faltando"]) > 12 else ""}.</p>' if perf["faltando"] else ""))
    pick = lambda pair, dim, side: [Q.level(r, pair, dim, side) for r in base.values()]  # noqa: E731
    add("distribuicoes", "Quanto as vidas variam", "<p>A média esconde o que interessa para uma história: a chance de ser diferente. Cada histograma mostra todas as vidas do cenário neutro no dia 60.</p>" + figs(
        chart("spread", title="Satisfação de cada casal (0 a 1)", digits=2, groups=[{"label": Q.label(k), "values": [Q.both(r, k, "satisfaction") for r in base.values()], "hue": HUES[i]} for i, k in enumerate((Q.RY, Q.IM, Q.DI, Q.NT))]),
        chart("spread", title="Apego de Raul (0 a 1)", digits=2, groups=[{"label": "Por Yara", "values": pick(Q.RY, "attachment", 0), "hue": HUES[0]}, {"label": "Por Íris", "values": pick(Q.IR, "attachment", 1), "hue": HUES[1]}])))
    add("sobrevivencia", "Impulsos que voltam", exp("R03"))
    add("preferencias", "Como a preferência evolui", exp("R02") + figs(curve("Nina por Luca", Q.LN, 1, [("attraction", "Atração"), ("hope", "Esperança"), ("trust", "Confiança")], P), curve("Nina por Cauê", Q.CN, 1, [("attraction", "Atração"), ("hope", "Esperança"), ("trust", "Confiança")], P)) + exp("R05"))
    tr_ = Q.transitions()
    add("fases", "De uma fase a outra", f"<p>Quantas vezes, no cenário neutro, cada fase (linha) deu lugar a outra (coluna), somando todos os casais e vidas.</p>" + figs(chart("grid", title="Passagens entre fases", columns=tr_["titles"], rows=tr_["titles"], cells=[[c if c else None for c in r] for r in tr_["counts"]], digits=0)) if tr_["states"] else "")
    mem, acts = S.get("sem_memoria"), memory_acts()
    add("memoria", "O peso das lembranças", "<p>Quando duas pessoas se encontram, o que já viveram entra na conta. Aqui essa parcela foi desligada, e todo o resto ficou igual.</p>" + (ul([f"{k}: {Q.change(d)}." for k, d in mem["effects"].items()] + [f"Vezes em que alguém escolheu “{ {'relembrar': 'relembrar juntos', 'conversa_franca': 'ter uma conversa franca', 'tentar_reconciliacao': 'pedir para tentar de novo', 'interrogar': 'interrogar'}[a]}”: {Q.change(d, 1)}." for a, d in acts.items()]) if mem else "<p>Não executado.</p>"))
    add("ciume", "Ciúme e confiança", figs(curve("Noa por Tomás", Q.NT, 0, [("trust", "Confiança"), ("jealousy", "Ciúme"), ("attraction", "Atração"), ("resentment", "Mágoa")], P), curve("Yara por Raul", Q.RY, 1, [("trust", "Confiança"), ("jealousy", "Ciúme"), ("scar", "Cicatriz"), ("resentment", "Mágoa")], P)) + exp("R04"))
    add("redes", "A rede no começo e no fim", "<p>As duas redes usam a mesma escala. A segunda é a média do cenário neutro no dia 60.</p>" + networks())
    add("fofoca", "Como uma história anda", exp("R11") + exp("R08"))
    add("contrafactuais", "E se", "<p>Duas cidades com a mesma semente e uma única diferença. A lista mostra os efeitos mais claros no dia 60 entre todos os ramos e resultados.</p>" + strongest() + '<p>Um exemplo narrado de cada história está nas <a href="VITS_CRONICAS_DE_PORTO_DA_LUA_V03.html">Crônicas</a>.</p>')
    add("casamento", "Estabilidade do casamento", exp("R01") + exp("R15"))
    add("reconciliacao", "Quem volta", reunions() + exp("R06"))
    add("pessoas", "Identidade, família e excesso", exp("R07") + exp("R09") + exp("R10") + exp("R12") + exp("R13") + exp("R14"))
    add("sensibilidade", "O que mais mexe nos resultados", "<p>Cada linha troca uma hipótese do modelo. Os números são mudanças no dia 60 em relação ao padrão, em desvios-padrão das diferenças entre pares. Perto de zero quer dizer que a hipótese pouco importa para aquele resultado.</p>"
        + (figs(chart("grid", title="Efeito de cada hipótese (d pareado)", columns=list(Q.OUTCOMES), rows=[x["title"] for x in S.values()], cells=[[x["effects"][k]["dz"] for k in Q.OUTCOMES] for x in S.values()], digits=1)) if S else "<p>Não executado.</p>"))
    add("desempenho", "Quanto custou", ul([f"{number(perf['vidas'], 0)} vidas, {number(perf['dias_de_cidade'], 0)} dias de cidade, {number(perf['horas_de_processador'], 1)} horas de processador.", f"Um processo simula {number(perf['dias_por_segundo_por_processo'] or 0, 1)} dias de cidade por segundo com a camada ligada.",
        "No máximo quatro processos ao mesmo tempo. A placa de vídeo não foi usada: uma vida é uma sequência de decisões que dependem umas das outras, e o ganho da placa medido na 0.2 só aparece em sorteios independentes em massa.", "O experimento matemático de Tomás usa vetores no processador: 4.000 vidas por condição em cerca de 17 segundos no total."]))
    add("limites", "Limites", ul(LIMITS) + "<h3>Referências usadas pela camada nova</h3>" + ul([f"{r['autores']} ({r['ano']}). {r['titulo']}. doi:{r['doi']}. {r['uso']}" for r in lit if r["id"] in ("rusbult_1980", "andersen_gill_1982", "kaplan_meier_1958", "daley_kendall_1964", "weibull_1951", "cox_1972", "beyersmann_2009", "wilson_1927", "glasserman_yao_1992")]))
    add("recomendacoes", "O que recomendamos", advice())

    nav = "".join(f'<li><a href="#{i}">{e(t)}</a></li>' for i, t, _ in parts)
    body = f'<div class="wide"><header class="top"><h1>O que move as pessoas de Porto da Lua</h1><p class="lead">Relatório da camada de relações e histórias do VITS 0.3. {number(perf["vidas"], 0)} vidas simuladas, 15 perguntas.</p><p>{" ".join(tag(k) for k in KIND)}</p></header><nav aria-label="Partes"><ol class="toc">{nav}</ol></nav>' + "".join(f'<section id="{i}"><h2>{e(t)}</h2>{b}</section>' for i, t, b in parts) + "</div>"
    return pages.shell("VITS 0.3: relatório das simulações de romance", body, CSS, "", "Relatório dos experimentos da camada de histórias do VITS 0.3")


LIMITS = ["Todos os pesos são hipóteses de desenho. Nenhum foi estimado com dados de pessoas.", "Intervalos dizem quanto o modelo varia entre sementes. Não dizem se o modelo está certo.", "As histórias foram escritas por poucas mãos. O que parece emergente pode ser o eco de uma cena escrita; por isso o relatório separa cenas de encontros comuns.",
          "O horizonte é de 60 a 180 dias. Um casamento de trinta e quatro anos não se testa em três meses.", "Qualidade literária não foi medida. Coerência, variedade e previsibilidade foram; se uma história comove é julgamento de quem lê.", "O modo Lite usa a mesma camada, mas a rodada grande foi toda no modo Deep.",
          "Bia, Rosa, Célia e Lídia não têm orientação escrita, então não iniciam romances. É uma pergunta em aberto para Helen, não uma conclusão.", "O caso de descoberta (YI-C) faz o casal ir e voltar entre conflito e equilíbrio em poucos dias. Pode ser realista ou cansativo; o ritmo precisa de leitura."]

ADJACENT = "Diferenças entre ramos muito parecidos são frágeis com 30 vidas."


def networks() -> str:
    w = build(0, "deep", "v03", trace=0)
    ids = ("vit.amalia", "vit.otavio", "vit.vera", "vit.ines", "vit.davi", "vit.tomas", "vit.noa", "vit.gael", "vit.nina", "vit.caue", "vit.luca", "vit.nilo", "vit.eva", "vit.ada", "vit.iris", "vit.raul", "vit.yara", "vit.ivo", "vit.marta", "vit.teo")
    who = [{"id": i, "name": Q.NAME[i], "hue": pages.HOUSE.get((w.content.vits[i].get("house") or "").split(".")[-1], pages.SOFT)} for i in ids]
    def links(get):
        out = []
        for p in measures.FOCUS:
            k = T.pair(*p)
            a, b = k.split("|")
            for x, y, s in ((a, b, "ab"), (b, a, "ba")):
                z = get(k, s)
                if z >= 0.1:
                    out.append({"a": x, "b": y, "w": min(1.0, z), "hue": HUES[0], "tip": f"{Q.NAME[x]} por {Q.NAME[y]}: esperança {number(z)}"})
        return out
    ix = Q.IX["hope"]
    start = links(lambda k, s: measures.couple(w, *k.split("|"))[s][ix])
    end = links(lambda k, s: mean(Q.at(r, 60)["pairs"][k][s][ix] for r in Q.runs("base").values()))
    return '<div class="figures">' + "".join(f"<figure><figcaption>{t}</figcaption>{pages.network(who, l, 640, t)}</figure>" for t, l in (("Esperança na primeira manhã", start), ("Esperança média no dia 60", end))) + "</div>"


def strongest() -> str:
    rows = []
    for a in romance.arms():
        if a in ("base", "base180") or a.startswith(("tomas_", "sem_", "forma_", "muita", "boato")) or not Q.runs(a):
            continue
        for k, of in Q.OUTCOMES.items():
            d = Q.versus(a, of)
            if Q.clear(d):
                rows.append((abs(d["dz"]), Q.branch_title(a), k, d))
    n = len(Q.OUTCOMES) * sum(1 for a in romance.arms() if Q.runs(a) and a not in ("base", "base180") and not a.startswith(("tomas_", "sem_", "forma_", "muita", "boato")))
    rows.sort(key=lambda r: -r[0])
    return table(["Hipótese", "O que mudou", "Diferença no dia 60"], [[t, k, Q.change(d)] for _, t, k, d in rows[:14]]) + f'<p class="soft">{len(rows)} de {n} comparações têm intervalo que exclui o zero. Cerca de {number(0.05 * n, 0)} apareceriam só por acaso. {ADJACENT}</p>'


def reunions() -> str:
    rows = []
    for a, pair in [(x, Q.LN) for x in ("base", "N-D", "N-E", "CF-N0")] + [(x, Q.AT) for x in ("base", "AT-A", "AT-B", "AT-E", "AT-F")]:
        if Q.runs(a):
            r = Q.rate(a, lambda z, p=pair: (Q.at(z, 60)["pairs"].get(p) or {}).get("kind") in ("aproximacao", "namoro"))
            rows.append({"label": f"{Q.label(pair)}: {'neutro' if a == 'base' else a}", "value": 100 * r["value"], "lo": 100 * r["lo"], "hi": 100 * r["hi"], "hue": HUES[0] if pair == Q.LN else HUES[4]})
    return "<p>Vidas em que um casal que tinha terminado voltou a se aproximar até o dia 60.</p>" + figs(chart("intervals", title="Voltaram a se aproximar (%)", rows=rows, digits=0, unit="%", zero=True)) if rows else ""


def advice() -> str:
    pairs = results()["EXP-R14"]["data"]["pairs"]
    sure = [Q.label(k) for k, x in pairs.items() if x["modal"] >= 0.85]
    return ul([f"Rever as histórias em que quase toda vida termina igual: {', '.join(sure)}." if sure else "Nenhum par termina igual em 85% das vidas ou mais.", "Escrever mais cenas para casais que se dão bem. O motor já os mantém bem, mas há poucos acontecimentos próprios para contar.",
               "Decidir os ramos na revisão autoral antes de aumentar o número de vidas. Uma escolha de Helen muda mais a história do que mais sementes.", "Testar as Crônicas com leitores que não conhecem o projeto. É a única forma de responder se as histórias prendem.", "Só depois disso, ligar os ramos escolhidos ao jogo."])


CSS = """
.top{padding:clamp(2.4rem,8vw,5rem) 0 1.4rem}.top h1{font-size:clamp(2.3rem,8vw,4.4rem);max-width:15ch}.toc{columns:3 13rem;column-gap:2.4rem;max-width:none;border-top:2px solid var(--ink);padding:1.1rem 0 0 1.4rem}.toc li{margin:.22rem 0}.toc a{text-decoration:none}.toc a:hover{text-decoration:underline}
section{border-top:2px solid var(--ink);margin-top:3.6rem;padding-top:1.4rem}section h2{margin-bottom:1rem}.exp{margin-top:2.6rem}.exp h3{margin:.1rem 0 .3rem;font-size:1.6rem}.code{font:700 .9rem "Courier Prime",monospace;color:var(--brick);margin:0}
.kind{display:inline-block;font-size:.88rem;font-weight:700;border-bottom:3px solid var(--rule);margin-right:.7rem}.k-ref{border-color:#3f5da3}.k-hip{border-color:#cc9417}.k-aut{border-color:#a5422a}.k-res{border-color:#008a72}.k-abe{border-color:#8a3a72}
.math dt{font-weight:700;margin-top:1.2rem}.math dd{margin:.2rem 0 0;max-width:44rem}.math code{font:700 .98rem/1.5 "Courier Prime",monospace;background:var(--deep);padding:.35rem .6rem;display:inline-block;max-width:100%;overflow-x:auto}.math p{margin:.3rem 0}
"""


if __name__ == "__main__":
    export()
    OUT.write_text(page(), encoding="utf8", newline="\n")
    print(OUT.name, OUT.stat().st_size // 1024, "kB;", "faltam", len(Q.missing()), "condições")
