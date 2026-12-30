"""The page about Íris: what the author asked, what the engine does now, and what the runs showed.

    python -m vits.experiments.iris_page        writes VITS_IRIS_CHARACTER_LAB.html and reports/v03/iris_study.json

Numbers come from finished arms, never typed by hand. The findings in ``FINDINGS`` were written by a
person after reading them and each one names the measure it stands on.
"""
from __future__ import annotations

import json
from collections import Counter
from html import escape as e

from ..compute.backend import ROOT
from ..story import overlay, phases, terms as T
from . import romance_study as Q
from .charts import HUES, REST, chart, number
from .pages import figure, shell
from .stats import mean

OUT, DATA = ROOT / "VITS_IRIS_CHARACTER_LAB.html", ROOT / "reports" / "v03" / "iris_study.json"
ME = "vit.iris"
ARMS = {"base": "Íris de agora", "CF-IR0": "Íris de antes", "CT-IR1": "Ficha nova, sem estados", "CT-IR2": "Sem o peso das lembranças", "IR-H": "Hipótese IR-H"}
SCENARIOS = {"IR-A": "Mais controle", "IR-B": "Risco e validação", "IR-C": "Apego a Raul", "IR-D": "Íris e Ada", "IR-E": "Recolhimento", "IR-F": "Limites e recuperação"}
GROUPS = (("comando", "No comando", REST, ("controle",)), ("procura", "Inquietação e procura", HUES[1], ("inquietude", "busca", "vitrine")),
          ("distancia", "Recolhimento e limite", HUES[2], ("recolhimento", "limite")), ("perto", "Proximidade e amparo", HUES[0], ("abertura", "amparo")))
LEVEL = {"feito": "IMPLEMENTADO", "testado": "TESTADO", "prov": "PROVISÓRIO", "nao": "NÃO TESTADO"}
CARD = (("autonomy", "Autonomia", 0), ("recognition", "Reconhecimento", 0), ("romance", "Romance", 0), ("adventure", "Aventura", 0), ("affection", "Afeto", 0), ("security", "Segurança", 0), ("competence", "Competência", 0),
        ("assertiveness", "Firmeza", 1), ("risk_tolerance", "Gosto pelo risco", 1), ("impulsivity", "Impulsividade", 1), ("conscientiousness", "Disciplina", 1))
TESTS = (("T01", "Acontecimento, lembrança, conclusão e silêncio ficam separados"), ("T02", "Ninguém descobre sozinho a história reservada"), ("T03", "Nenhum romance entre parentes biológicos"), ("T04", "Orientação não depende das lembranças nem do estado"),
         ("T05", "Mudar só as lembranças"), ("T06", "Mudar só as motivações"), ("T07", "Mudar as duas juntas"), ("T08", "Os estados mudam com o tempo e a ficha fica"), ("T09", "Raul atraído, sem retribuição automática"), ("T10", "Ada com atração e vontade próprias"),
         ("T11", "Recusas e limites são respeitados"), ("T12", "Fofoca só por caminho possível"), ("T13", "A 0.2 e a Íris anterior continuam intactas"), ("T14", "Salvar e retomar não muda o futuro"), ("T15", "Estados sem ciclo obrigatório"),
         ("T16", "A competência profissional não muda"), ("T17", "Desejo alto não é tratado como problema"))


def tag(k: str) -> str:
    return f'<span class="tag t-{k}">{LEVEL[k]}</span>'


# -- numbers -----------------------------------------------------------------------------------------------------------
def her(r, day, dim, pair=Q.IR):
    return Q.level(r, pair, dim, 0 if pair.startswith(ME) else 1, day)


def his(r, day, dim, pair=Q.IR):
    return Q.level(r, pair, dim, 1 if pair.startswith(ME) else 0, day)


def initiatives(r, who, to) -> int:
    adult = {"flertar", "convidar_cafe", "convidar_jantar", "sair_juntos", "beijar", "noite_juntos", "declarar_se"}
    return sum(n for a, p, q, o, n in r["deeds"] if p == who and q == to and a in adult)


MEASURES = (
    ("atracao", "Atração de Íris por Raul", lambda r, d: her(r, d, "attraction"), 100, ""),
    ("esperanca", "Esperança de Íris com Raul", lambda r, d: her(r, d, "hope"), 100, ""),
    ("leitura", "Esperança dele menos a dela", lambda r, d: his(r, d, "hope") - her(r, d, "hope"), 100, ""),
    ("apego_raul", "Apego de Raul por Íris", lambda r, d: his(r, d, "attachment"), 100, ""),
    ("ada", "Apego de Íris por Ada", lambda r, d: her(r, d, "attachment", Q.AI), 100, ""),
    ("ada_volta", "Apego de Ada por Íris", lambda r, d: his(r, d, "attachment", Q.AI), 100, ""),
    ("casal", "Tempo de Raul e Yara em crise", lambda r, d: Q.share_in(r, Q.RY, Q.TROUBLE, d), 100, "% dos dias"),
    ("yara", "Ciúme de Yara", lambda r, d: Q.mood(r, "vit.yara", "jealousy", d), 100, ""),
    ("tensao", "Tensão de Íris", lambda r, d: Q.mood(r, ME, "stress", d), 100, ""),
    ("solidao", "Solidão de Íris", lambda r, d: Q.mood(r, ME, "loneliness", d), 100, ""),
    ("satisfacao", "Satisfação de Íris", lambda r, d: Q.mood(r, ME, "satisfaction", d), 100, ""))
EVENTS = (("beijo_raul", "Íris e Raul além da conversa", lambda r, d: Q.rung(r, Q.IR, d) >= T.KISS), ("beijo_ada", "Íris e Ada além da conversa", lambda r, d: Q.rung(r, Q.AI, d) >= T.KISS),
          ("yara_sabe", "Yara desconfia ou sabe de Raul e Íris", lambda r, d: "vit.yara" in Q.heard(r, "caso.iris.raul", d)), ("separados", "Raul e Yara separados", lambda r, d: Q.reached(r, Q.RY, (T.APART,), d)),
          ("repeticao", "Repetição que ela não queria", lambda r, d: bool((r.get("phases", {}).get(ME) or {}).get("pattern", {}).get("unwanted"))))


def study() -> dict:
    """Every number of the page."""
    have = {a: len(Q.runs(a)) for a in (*ARMS, *SCENARIOS)}
    out = {"seeds": have, "paired": {}, "levels": {}, "events": {}, "states": {}, "scenarios": {}, "early": {}}
    for a in ARMS:
        if not have[a]:
            continue
        out["levels"][a] = {k: Q.each(a, lambda r, f=f: f(r, 90)) for k, _, f, *_ in MEASURES}
        out["early"][a] = {k: Q.each(a, lambda r, f=f: f(r, 7)) for k, _, f, *_ in MEASURES}
        out["events"][a] = {k: Q.rate(a, lambda r, f=f: f(r, 90)) for k, _, f in EVENTS}
        if a != "base":
            out["paired"][a] = {k: Q.versus(a, lambda r, f=f: f(r, 90)) for k, _, f, *_ in MEASURES}
        rows = [r["phases"][ME] for r in Q.runs(a).values() if ME in r.get("phases", {})]
        if rows:
            spent, causes, moves = Counter(), Counter(), Counter()
            for x in rows:
                spent.update(x["spent"])
                causes.update(z[3] for z in x["walk"])
                moves.update(f"{z[1]}>{z[2]}" for z in x["walk"])
            total = sum(spent.values())
            out["states"][a] = {"share": {k: round(v / total, 4) for k, v in spent.most_common()}, "changes": round(mean([len(x["walk"]) for x in rows]), 2), "causes": dict(causes.most_common()), "moves": dict(moves.most_common()),
                                "different_walks": len({tuple(z[2] for z in x["walk"][:8]) for x in rows}), "lives": len(rows), "heavy": round(mean([x["pattern"]["heavy"] for x in rows]), 3)}
    for a in SCENARIOS:
        if have[a]:
            out["scenarios"][a] = {k: Q.versus(a, lambda r, f=f: f(r, 60)) for k, _, f, *_ in MEASURES}
    knows = Counter()
    for r in Q.runs("base").values():
        knows.update(Q.NAME.get(p, p[4:].capitalize()) for p in Q.heard(r, "caso.ada.iris", 90))
    out["who_noticed_ada"] = dict(knows.most_common(8))
    return out


# -- drawings -----------------------------------------------------------------------------------------------------------
def strips(arm: str = "base", n: int = 8, days: int = 90) -> str:
    """One line per life: how Íris was, day after day. Real walks, first seeds, not chosen."""
    where = {p: g for g, _, _, ps in GROUPS for p in ps}
    hue = {g: h for g, _, h, _ in GROUPS}
    w, left, row = 620, 58, 22
    body, y = [], 6
    rows = [(s, r["phases"][ME]["walk"]) for s, r in sorted(Q.runs(arm).items())[:n]]
    for seed, walk in rows:
        t, now = 0.0, walk[0][1] if walk else "controle"
        body.append(f'<text x="{left - 8}" y="{y + 13}" text-anchor="end" font-size="12" fill="#183c39">semente {seed}</text>')
        for d, _, to, _ in [*walk, [days, "", "", ""]]:
            d = min(d, days)
            x0, x1 = left + t / days * (w - left - 6), left + d / days * (w - left - 6)
            if x1 - x0 > 0.4:
                body.append(f'<rect x="{x0:.1f}" y="{y}" width="{max(0.6, x1 - x0 - 1):.1f}" height="{row - 7}" fill="{hue[where[now]]}"><title>dia {int(t) + 1} a {int(d) + 1}: {phase(now)["name"]}</title></rect>')
            t, now = d, to
        y += row
    for d in (0, 30, 60, 90):
        body.append(f'<text x="{left + d / days * (w - left - 6):.1f}" y="{y + 12}" text-anchor="{"start" if d == 0 else "end" if d == days else "middle"}" font-size="12" fill="#5c6f63">{"dia 1" if d == 0 else d}</text>')
    legend = "".join(f'<li><i style="background:{h}"></i>{e(name)}</li>' for _, name, h, _ in GROUPS)
    return f'<div class="strips"><ul class="legend">{legend}</ul><div class="scroll"><svg viewBox="0 0 {w} {y + 18}" role="img" aria-label="Estados de Íris em {len(rows)} vidas de {days} dias">{"".join(body)}</svg></div></div>'


def phase(k: str) -> dict:
    return overlay.compose().story.phases[k]


def table(head, rows, cls="") -> str:
    return f'<div class="scroll"><table class="{cls}"><thead><tr>' + "".join(f'<th scope="col">{h}</th>' for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>"


def value(d: dict, k: float = 100, digits: int = 0, sign: bool = False) -> str:
    return f"{number(d['value'] * k, digits, sign)} <small>({number(d['lo'] * k, digits, sign)} a {number(d['hi'] * k, digits, sign)})</small>"


def scale(rows) -> str:
    """Before and after on one ruler from 0 to 1."""
    out = []
    for name, a, b in rows:
        x0, x1 = 100 * min(a, b), 100 * max(a, b)
        text = "igual" if a == b else f"{number(a)} para {number(b)}"
        dots = f'<i class="now" style="left:{100 * b:.0f}%"></i>' if a == b else f'<i class="gone" style="left:{100 * a:.0f}%"></i><i class="now" style="left:{100 * b:.0f}%"></i>'
        out.append(f'<li><b>{e(name)}</b><span class="rule"><u style="left:{x0:.0f}%;width:{x1 - x0:.0f}%"></u>{dots}</span><em>{text}</em></li>')
    return f'<ul class="ruler">{"".join(out)}</ul>'


def sheets() -> list[tuple[str, float, float]]:
    """Her sheet in the control arm and now, read from the content, not copied."""
    from .. import vocab as V
    old, new = overlay.compose(("CF-IR0",)).vits[ME], overlay.compose().vits[ME]

    def got(v, key, trait):
        x = v["traits" if trait else "drives"]
        return x[key] if isinstance(x, dict) else x[(V.TRAITS if trait else V.DRIVES).index(key)]
    return [(name, got(old, key, t), got(new, key, t)) for key, name, t in CARD]


def results() -> dict[str, str]:
    """What the last real run of tests/test_iris.py said about each T, from its junit file."""
    import re
    import xml.etree.ElementTree as X
    p = ROOT / "reports" / "v03" / "iris_tests.xml"
    if not p.exists():
        return {}
    out: dict[str, str] = {}
    for c in X.parse(p).getroot().iter("testcase"):
        m = re.search(r"test_t(\d\d)", c.get("name", ""))
        if m:
            bad = c.find("failure") is not None or c.find("error") is not None
            k = "T" + m[1]
            out[k] = "falhou" if bad or out.get(k) == "falhou" else "pulado" if c.find("skipped") is not None else "passou"
    return out


def excerpt() -> list[dict]:
    """First life, first month: turning points among Íris, Raul and Ada, as the narrator wrote them."""
    from ..story import trajectories
    out = []
    for sid in ("C", "D"):
        t = trajectories.telling("v03", 0, 30, sid, limit=12)
        out += [{"day": int(x["day"]) + 1, "id": x["id"], "text": x["text"]} for x in t["events"] if ME in x["who"]]
    seen, keep = set(), []
    for x in sorted(out, key=lambda x: (x["day"], x["id"])):
        if x["id"] not in seen:
            seen.add(x["id"])
            keep.append(x)
    return keep[:14]


# -- the page -----------------------------------------------------------------------------------------------------------
SIX = (("O que aconteceu", "happened", "Decidido pela autora"), ("O que ela lembra", "remembers", "Decidido pela autora"), ("O que ela conclui", "believes", "Proposta da equipe"), ("Quem confirma", "corroborated", "Proposta da equipe"),
       ("O que ela não conta", "withholds", "Proposta da equipe"), ("O que ela sente", "meaning", "Proposta da equipe"))

PATHS = (
    ("Raul", ("feito", "testado"), "Ele começa muito atraído (0,88). Ela, pouco (0,20). A atração dela pode crescer com atenção, admiração, novidade e convívio. Dinheiro não conta, e o que ele sente não entra na conta do que ela sente."),
    ("Ada", ("feito", "testado"), "As duas já se atraem no primeiro dia: 0,48 de Íris, 0,42 de Ada. Os valores são os mesmos com ou sem a história reservada. Ada tem motivos, dúvidas e recusas dela. Não está ali para cuidar de ninguém."),
    ("Nina", ("prov",), "O interesse entre Nina e Íris existe só no ramo N-G. Não entrou no cânone e não apaga Luca, Cauê ou Gael. Promover ou descartar é decisão sua."),
    ("Família", ("feito", "testado"), "Bia e Luca não sabem da noite, e o jogo não tem caminho automático para saberem. O pai não é personagem ativo: não há gesto, atração nem laço que o alcance. O parentesco bloqueia romance mesmo quando ninguém sabe dele."))

CSS = """
.hero{background:#183c39;color:#fbf6ea;padding:clamp(3rem,9vw,6.5rem) 0 2.6rem}.hero h1{font-size:clamp(3.4rem,15vw,8rem);line-height:.92}.hero .lead{max-width:32rem;color:#efe6d2}
.notice{border-left:5px solid #cc9417;padding:.2rem 0 .2rem 1rem;margin:1.6rem 0;max-width:38rem}
nav.top{position:sticky;top:0;background:var(--paper);border-bottom:1px solid var(--rule);z-index:2}nav.top .wide{display:flex;gap:1.3rem;overflow-x:auto;padding-top:.7rem;padding-bottom:.7rem;white-space:nowrap}
section{padding:clamp(2.6rem,7vw,4.6rem) 0 0}.tag{display:inline-block;font:700 .74rem/1 "Alegreya Sans",sans-serif;letter-spacing:.05em;padding:.32rem .5rem;border:1.5px solid;margin:0 .35rem .25rem 0;white-space:nowrap}
.t-feito{color:#006b59}.t-testado{color:#fbf6ea;background:#006b59;border-color:#006b59}.t-prov{color:#7a4f00;border-style:dashed}.t-nao{color:var(--soft)}
.ruler{list-style:none;padding:0;max-width:44rem;margin:1.4rem 0}.ruler li{display:grid;grid-template-columns:8.5rem 1fr 7.4rem;gap:.8rem;align-items:center;margin:.1rem 0;min-height:2rem}.ruler b{font-weight:400}.ruler em{font-style:normal;font-variant-numeric:tabular-nums;color:var(--soft);font-size:.95rem}
.rule{position:relative;height:1.1rem;background:linear-gradient(var(--rule),var(--rule)) 0 50%/100% 1px no-repeat}.rule u{position:absolute;top:.45rem;height:3px;background:#a5422a}.rule i{position:absolute;top:.15rem;width:.8rem;height:.8rem;margin-left:-.4rem;border-radius:50%}.rule .gone{background:var(--paper);border:2px solid #a5422a}.rule .now{background:#183c39}
.six{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,17rem),1fr));gap:1.6rem 2.2rem;margin:1.6rem 0}.six h4{margin:0}.six p{margin:.3rem 0}.six small{color:var(--soft)}
.legend{list-style:none;display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;padding:0;max-width:none}.legend i{display:inline-block;width:.85rem;height:.85rem;margin-right:.4rem;vertical-align:-1px}.strips svg{min-width:34rem;width:100%;max-width:52rem;height:auto;display:block}
.path{border-top:1px solid var(--rule);padding:1.1rem 0;display:grid;grid-template-columns:minmax(8rem,12rem) 1fr;gap:.4rem 2rem}.path h3{margin:0}.path p{margin-top:0}
.found{counter-reset:f;list-style:none;padding:0;max-width:44rem}.found li{border-top:1px solid var(--rule);padding:1rem 0;margin:0}.found b{display:block;font-size:1.15rem;line-height:1.3}
.log{list-style:none;padding:0;max-width:44rem}.log li{display:grid;grid-template-columns:4.2rem 1fr;gap:.8rem;border-top:1px solid var(--rule);padding:.6rem 0;margin:0}.log span{color:var(--soft)}.log code{font-size:.8rem;color:var(--soft)}
.end{margin:4rem 0 0;padding:2.4rem 0;background:var(--deep)}
@media(max-width:560px){.ruler li{grid-template-columns:6.6rem 1fr 6.2rem;gap:.5rem;font-size:.95rem}.path{grid-template-columns:1fr}}
"""


def signed(d: dict, k: float = 100) -> str:
    s = value(d, k, 1, True)
    return s if Q.clear(d) else f'{s} <small class="soft">inclui zero</small>'


def build(s: dict, tests: dict[str, str], lines: list[dict]) -> str:
    from . import iris_findings as F
    t = next(x for x in overlay.compose().story.testimonies if x["fact"] == "plantao.iris")
    n = s["seeds"]
    six = "".join(f"<div><h4>{q}</h4><p>{e(t[k])}</p><small>{who}</small></div>" for q, k, who in SIX)
    moods = table(("Estado", "Como é", "Tempo na Íris de agora"), [(f"<b>{e(phase(k)['name'])}</b>", e(phase(k)["about"]), f"{number(100 * v, 0)}%") for k, v in s["states"]["base"]["share"].items()])
    paths = "".join(f'<div class="path"><h3>{e(name)}</h3><div>{"".join(tag(k) for k in tags)}<p>{e(text)}</p></div></div>' for name, tags, text in PATHS)
    arms = [a for a in ("CF-IR0", "CT-IR1", "CT-IR2", "IR-H") if a in s["paired"]]
    week = table(("Medida, de 0 a 100", *(ARMS[a] for a in ("base", *arms))), [(name, *(value(s["early"][a][k], 100, 1) for a in ("base", *arms))) for k, name, *_ in MEASURES if k != "casal"])
    pair = table(("Diferença em relação à Íris de agora", *(ARMS[a] for a in arms)), [(name, *(signed(s["paired"][a][k]) for a in arms)) for k, name, *_ in MEASURES])
    often = table(("Até o dia 90, em quantas vidas", *(ARMS[a] for a in ("base", *arms))), [(name, *(f"{number(100 * s['events'][a][k]['value'], 0)}% <small>({s['events'][a][k]['k']} de {s['events'][a][k]['n']})</small>" for a in ("base", *arms))) for k, name, _ in EVENTS])
    figs = "".join(figure(chart("intervals", title=title, rows=[{"label": ARMS[a], **{z: 100 * s["levels"][a][k][z] for z in ("value", "lo", "hi")}} for a in ("base", *arms)], digits=0)) for k, title in
                   (("atracao", "Atração de Íris por Raul no dia 90"), ("leitura", "Quanto Raul espera a mais que ela"), ("ada", "Apego de Íris por Ada no dia 90"), ("apego_raul", "Apego de Raul por Íris no dia 90")))
    scen = ""
    if s["scenarios"]:
        ks = ("atracao", "esperanca", "ada", "tensao")
        name = {k: x for k, x, *_ in MEASURES}
        scen = "<h3>Os seis cenários controlados</h3><p>Continuam existindo como comparações. Diferença em relação à Íris de agora, no dia 60, em pontos de 0 a 100.</p>" + table(("Cenário", *(name[k] for k in ks)), [(f"{SCENARIOS[a]} <small>{a}, {n[a]} vidas</small>", *(signed(x[k]) for k in ks)) for a, x in s["scenarios"].items()])
    checks = table(("Teste", "O que confere", "Resultado"), [(k, e(text), {"passou": tag("testado") + "passou", "falhou": "<b>falhou</b>"}.get(tests.get(k, ""), tag("nao"))) for k, text in TESTS])
    found = lambda rows: "<ul class='found'>" + "".join(f"<li><b>{e(a)}</b><p>{e(b)}</p></li>" for a, b in rows) + "</ul>"  # noqa: E731
    log = "<ul class='log'>" + "".join(f"<li><span>dia {x['day']}</span><div>{e(x['text'])} <code>[{x['id']}]</code></div></li>" for x in lines) + "</ul>"
    body = f"""
<header class="hero"><div class="wide"><h1>Íris Prado</h1><p class="lead">Médica, 31 anos. Conta as saídas de cada sala e, em algumas noites, tem vontade de não usar nenhuma.</p></div></header>
<nav class="top" aria-label="Partes da página"><div class="wide"><a href="#pedido">Pedido</a><a href="#ficha">Ficha</a><a href="#lembranca">Lembrança</a><a href="#estados">Estados</a><a href="#caminhos">Caminhos</a><a href="#resultados">Resultados</a><a href="#surpresas">Surpresas</a><a href="#aberto">Em aberto</a><a href="#testes">Testes</a></div></nav>
<main class="wide">
<div class="notice"><p><b>Esta página cita uma violência sexual, sem descrevê-la.</b> É a história de uma personagem de ficção.</p></div>
<p class="lead">{e(F.SUMMARY)}</p>
<section id="pedido"><h2>O que Helen pediu</h2>
<p>Íris estava escrita como uma pessoa só prudente. A correção pede uma mulher inteira: excelente no trabalho e, na vida privada, capaz de procurar, recusar, se expor e se recolher, conforme o momento.</p>
<ul><li>Competência não obriga ninguém a ser contida no amor.</li><li>Ela também não vira impulsiva para sempre.</li><li>A violência que sofreu é tratada com seriedade. Não explica a orientação dela, nem o desejo, nem a atração por Ada.</li><li>Ninguém descobre o segredo sem um caminho possível. Ela pode nunca contar.</li></ul></section>
<section id="ficha"><h2>A ficha, antes e agora</h2>{tag("feito")}{tag("testado")}<p>Círculo vazio: antes. Círculo cheio: agora. Helen deu a direção de cada mudança; os números são proposta da equipe.</p>{scale(sheets())}
<p>Disciplina e competência não mudaram. A orientação também não.</p></section>
<section id="lembranca"><h2>Seis respostas para a mesma noite</h2>{tag("feito")}{tag("testado")}{tag("prov")}<p>Antes havia uma lembrança única. Agora o motor guarda cada resposta em separado, e as lacunas continuam lacunas. O narrador não completa, e o jogo não mostra este texto.</p><div class="six">{six}</div>
<p class="small soft">A data, cerca de dois anos e meio antes do início, também é proposta da equipe.</p></section>
<section id="estados"><h2>Uma pessoa, oito jeitos de estar</h2>{tag("feito")}{tag("testado")}<p>A ficha não muda. O que muda é o estado, que dura alguns dias e só age na vida privada. Nenhum estado cria atração, dispensa consentimento ou obriga a agir.</p>{moods}
<h3>Oito vidas, dia a dia</h3><p>São as oito primeiras sementes, sem escolha. Em {s["states"]["base"]["lives"]} vidas de 90 dias, ela mudou de estado {number(s["states"]["base"]["changes"], 1)} vezes em média, e não houve duas com o mesmo começo de percurso: {s["states"]["base"]["different_walks"]} caminhos diferentes.</p>{strips()}</section>
<section id="caminhos"><h2>Quatro caminhos</h2>{paths}</section>
<section id="resultados"><h2>O que as vidas mostraram</h2><p>Cada coluna é uma versão de Íris, com as mesmas sementes. Íris de agora: {n["base"]} vidas. {"; ".join(f"{ARMS[a]}: {n[a]}" for a in arms)}. Entre parênteses, o intervalo de 95%.</p>
<h3>Primeiros sete dias</h3>{week}
<h3>Noventa dias</h3><div class="figures">{figs}</div>{often}
<h3>Diferenças pareadas no dia 90</h3><p>Pontos de 0 a 100. Quando o intervalo inclui zero, os dados são compatíveis com nenhuma diferença. São muitas comparações sem correção: um resultado isolado é indício fraco.</p>{pair}{scen}</section>
<section id="surpresas"><h2>O que saiu diferente do esperado</h2>{found(F.SURPRISES)}<h3>E para os outros?</h3>{found(F.OTHERS)}</section>
<section><h2>Um trecho do registro</h2><p>Primeira semente, primeiro mês, frases do próprio motor. O código entre colchetes é o número do acontecimento.</p>{log}</section>
<section id="aberto"><h2>O que só Helen decide</h2>{tag("prov")}<ul>{"".join(f"<li>{e(x)}</li>" for x in F.OPEN)}</ul><h3>Hipóteses ainda sem resposta</h3><ul>{"".join(f"<li>{e(x)}</li>" for x in F.HYPOTHESES)}</ul></section>
<section><h2>A outra pesquisa</h2><p>Uma sessão separada estuda a psicologia de Íris com uma bateria maior. Esta frente cuida do cânone, do mecanismo e dos testes. Nada da pesquisa foi lido, alterado ou incorporado aqui.</p>
<p>Uma proposta de calibração entra por arquivo: <code>python -m vits.story.patch proposta.toml --days 7</code> mostra cada valor antes e depois e roda vidas pareadas, sem gravar nada. Aceitar é decisão da autora.</p></section>
<section id="testes"><h2>Os dezessete testes</h2>{checks}</section>
</main>
<footer class="end"><div class="wide"><p>{" ".join(tag(k) for k in LEVEL)}</p><p class="small">Implementado: está no motor. Testado: há teste automático, e ele foi executado. Provisório: proposta à espera da autora. Não testado: sem verificação ainda.</p><p class="small">Os números descrevem este modelo, não pessoas. Não há validação psicológica nem clínica.</p></div></footer>"""
    return shell("Íris Prado: laboratório da personagem", body, CSS, "", "O que mudou em Íris Prado, como a personagem funciona agora e o que as vidas simuladas mostraram.")


def main() -> None:
    from .report import rounded
    s = study()
    s["excerpt"] = excerpt()
    s["tests"] = results()
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(rounded(s), ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    OUT.write_text(build(s, s["tests"], s["excerpt"]), encoding="utf8", newline="\n")
    print(OUT, f"{OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
