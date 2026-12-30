"""VITS_V031_HUMAN_RELATIONSHIPS_LAB.html: one offline page about how feelings change, before and after the review.

    python -m vits.experiments.v031_page

Numbers come from the finished arms and from the scripted laboratory. Sentences come from ``v031_findings``.
"""
from __future__ import annotations

import json
from html import escape as e

from ..compute.backend import ROOT
from ..simulation.scenario import build
from . import v031 as X, v031_study as S, v031_findings as F
from .charts import GRID, HUES, INK, SEA, SOFT, _svg, _text, chart, number
from .iris_page import CSS as BASE, signed, table
from .pages import HOUSE, figure, shell
from .stats import mean, quantile

OUT = ROOT / "VITS_V031_HUMAN_RELATIONSHIPS_LAB.html"
LEVEL = {"obs": "OBSERVADO", "calc": "CALCULADO", "prog": "PROGRAMADO", "inf": "INFERIDO", "prop": "PROPOSTO"}
MEANS = {"obs": "aconteceu em vidas simuladas", "calc": "conta feita sobre elas, ou laboratório com roteiro imposto", "prog": "é regra escrita no código", "inf": "leitura nossa, pode estar errada", "prop": "espera decisão da autora"}


def tag(k: str) -> str:
    return f'<span class="tag t-{k}">{LEVEL[k]}</span>'


def names() -> dict:
    w = build(0, "deep", "v03", trace=0)
    return {v.id: (v.name, v.house, v.age) for v in w.vits.values() if v.adult and v.id not in w.story["away"]}


# -- drawings ----------------------------------------------------------------------------------------------------------
def shade(z: float) -> tuple[str, str]:
    k = min(6, int(7 * z * 0.9999))
    return SEA[k], "#ffffff" if k >= 4 else INK


def matrix(who: dict, layers: list[tuple[str, str, dict]]) -> str:
    """Every direction that can exist, in one table; the buttons change the moment. Rows feel, columns are felt about."""
    order = sorted(who, key=lambda v: (list(HOUSE).index(who[v][1].split(".")[1]), -who[v][2]))
    head = "".join(f'<th scope="col"><span>{e(who[b][0])}</span></th>' for b in order)
    rows = ""
    for a in order:
        cells = ""
        for b in order:
            k = f"{a}>{b}"
            if k not in layers[0][2]:
                cells += "<td class='no'></td>"
                continue
            z = [round(100 * layer.get(k, 0)) for _, _, layer in layers]
            bg, fg = shade(z[0] / 100)
            cells += f'<td tabindex="0" data-z="{" ".join(map(str, z))}" data-n="{e(who[a][0])} por {e(who[b][0])}" style="background:{bg if z[0] else "transparent"};color:{fg}">{z[0] or "·"}</td>'
        rows += f'<tr><th scope="row" style="border-left:4px solid {HOUSE[who[a][1].split(".")[1]]}">{e(who[a][0])}</th>{cells}</tr>'
    buttons = "".join(f'<button type="button" aria-pressed="{str(i == 0).lower()}" data-i="{i}">{e(n)}</button>' for i, (n, _, _) in enumerate(layers))
    notes = "".join(f"<p data-i='{i}'{' hidden' if i else ''}>{e(t)}</p>" for i, (_, t, _) in enumerate(layers))
    return f'<div class="mat" id="mat"><div class="pick" role="group" aria-label="Momento">{buttons}</div>{notes}<div class="scroll"><table><thead><tr><th></th>{head}</tr></thead><tbody>{rows}</tbody></table></div><p class="say" aria-live="polite">Toque em um número para ver os dois sentidos.</p></div>'


def pair_chart(a: str, b: str, who: dict, old: dict, new: dict) -> str:
    """One pair, both directions, both rules: hue is who feels, dashes are the present rule, the band is the middle 80% of lives."""
    W, H, L, T_, B = 360, 190, 30, 12, 164
    days = len(next(iter(new.values()))["path"][f"{a}>{b}"]) - 1
    x = lambda d: L + (W - L - 8) * d / days  # noqa: E731
    y = lambda z: B - (B - T_) * z  # noqa: E731
    body = [f'<line x1="{L}" x2="{W - 8}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="{GRID}"/>' + _text(L - 6, y(g) + 4, number(100 * g, 0), 11, SOFT, "end") for g in (0, 0.25, 0.5, 0.75, 1)]
    body.append(f'<line x1="{L}" x2="{W - 8}" y1="{y(0.3):.1f}" y2="{y(0.3):.1f}" stroke="{SOFT}" stroke-dasharray="1 4"/>')
    body += [_text(x(d), B + 16, f"dia {d}" if d else "início", 11, SOFT, "start" if d == 0 else "end" if d == days else "middle") for d in (0, days // 2, days)]
    out = []
    for hue, k in ((HUES[0], f"{a}>{b}"), (HUES[1], f"{b}>{a}")):
        for runs, dash in ((old, True), (new, False)):
            rows = [r["path"][k] for r in runs.values() if k in r["path"]]
            if not rows:
                continue
            m = [mean([r[d] for r in rows]) for d in range(days + 1)]
            if not dash:
                lo, hi = ([quantile([r[d] for r in rows], q) for d in range(days + 1)] for q in (0.1, 0.9))
                pts = " ".join(f"{x(d):.1f},{y(z):.1f}" for d, z in enumerate(hi)) + " " + " ".join(f"{x(d):.1f},{y(lo[d]):.1f}" for d in range(days, -1, -1))
                body.append(f'<polygon points="{pts}" fill="{hue}" fill-opacity=".14"/>')
            body.append(f'<polyline points="{" ".join(f"{x(d):.1f},{y(z):.1f}" for d, z in enumerate(m))}" fill="none" stroke="{hue}" stroke-width="2.2"{" stroke-dasharray=" + chr(34) + "5 4" + chr(34) if dash else ""}/>')
            out.append((k, dash, m[0], m[-1], min(r[-1] for r in rows), max(r[-1] for r in rows)))
    na, nb = who[a][0], who[b][0]
    rows = "".join(f"<tr><td>{e(na if k.startswith(a) else nb)}</td><td>{'atual' if d else 'nova'}</td><td>{number(100 * p, 0)}</td><td>{number(100 * q, 0)}</td><td>{number(100 * lo, 0)} a {number(100 * hi, 0)}</td></tr>" for k, d, p, q, lo, hi in out)
    key = f'<p class="key"><i style="background:{HUES[0]}"></i>{e(na)} por {e(nb)} <i style="background:{HUES[1]}"></i>{e(nb)} por {e(na)}</p>'
    return f'<figure><figcaption>{e(na)} e {e(nb)}</figcaption>{_svg(H, body, f"Atração entre {na} e {nb}")}{key}<details><summary>Ver os números</summary><div class="scroll"><table><tr><th>Quem sente</th><th>Regra</th><th>Início</th><th>Fim</th><th>Menor e maior</th></tr>{rows}</table></div></details></figure>'


def lab_chart(case: dict) -> str:
    n = len(case["v031"]["p50"])
    return figure(chart("lines", title=case["question"], x=list(range(n)), digits=0, floor=0, ceiling=100, series=[
        {"label": "nova", "y": [100 * z for z in case["v031"]["p50"]], "lo": [100 * z for z in case["v031"]["p10"]], "hi": [100 * z for z in case["v031"]["p90"]], "hue": HUES[0]},
        {"label": "atual", "y": [100 * z for z in case["v03"]["p50"]], "hue": HUES[1]}]))


# -- page ----------------------------------------------------------------------------------------------------------------
MEASURES = (("nascem", "Interesses que nasceram"), ("acabam", "Interesses que acabaram"), ("pares_novos", "Pares novos, com volta"), ("amizades_sem_romance", "Amizades sem romance"), ("pedidos_romanticos", "Pedidos românticos"), ("aceitos_%", "Pedidos aceitos, %"),
            ("atos_boundary", "Limites postos"), ("atos_withdrawal", "Afastamentos"), ("interesse_percebido", "Interesse notado"))
ORDER = ("E1", "E2-atual", "E2-revista", "E3", "E4", "E5", "E6", "E7", "E8")


def said(rows) -> str:
    return "<ul class='found'>" + "".join(f"<li>{tag(k)}<b>{e(a)}</b><p>{e(b)}</p></li>" for k, a, b in rows) + "</ul>"


def births(who: dict, arm: str, limit: int = 14) -> str:
    n = lambda v: who[v][0] if v in who else v.split(".")[-1].capitalize()  # noqa: E731
    from ..story.plastic import WHY_PT
    rows = []
    for k, x in list(S.emergent(arm).items())[:limit]:
        a, b = k.split(">")
        why = [c for z in x["casos"] for c in z["causas"]]
        rows.append((f"{e(n(a))} por {e(n(b))}", f"{x['vidas']} de {x['de']}", str(x["reciproco"]), "sim" if x["vinculo_escrito"] else "não", str(x["com_laco"]), e(WHY_PT.get(max(set(why), key=why.count), "")) if why else "química e convívio"))
    return table(("Interesse que passou de 30", "Vidas", "Com volta", "Vínculo já escrito", "Virou laço", "Causa principal"), rows) if rows else "<p>Nenhum.</p>"


def friends(arm: str) -> str:
    t = S.summary(arm)["amizade_em_cinco"]
    n = lambda v: v.split(".")[-1].capitalize().replace("Ines", "Inês").replace("Amalia", "Amália").replace("Otavio", "Otávio").replace("Iris", "Íris").replace("Tomas", "Tomás")  # noqa: E731
    rows = [(f"{n(k.split('>')[0])} sobre {n(k.split('>')[1])}", *(number(100 * x[q], 0) for q in ("gosta", "confia", "admira", "precisa", "se_beneficia", "deve"))) for k, x in t.items()]
    return table(("", "Gosta", "Confia", "Admira", "Precisa", "Se beneficia", "Deve"), rows)


def build_page() -> str:
    who = names()
    t, old, new = S.table(), X.load("E0"), X.load("E6")
    lab = json.loads((S.OUT / "EXPERIMENT_RESULTS.json").read_text(encoding="utf8"))["laboratorio"]
    n, days = t["E6"]["vidas"], t["E6"]["dias"]
    layers = [("Início", "Dia de abertura, igual nas duas regras. O que a autora escreveu, em uma escala de 0 a 100.", t["E0"]["matriz"]["inicio"]), (f"Dia {days}, regra atual", f"Média de {t['E0']['vidas']} vidas com a regra da V0.3.", t["E0"]["matriz"]["fim"]),
              (f"Dia {days}, regra nova", f"Média de {n} vidas com o modelo completo, nas mesmas sementes.", t["E6"]["matriz"]["fim"])]
    pairs = "".join(pair_chart(a, b, who, old, new) for a, b in X.PAIRS)
    diff = table(("Diferença por vida", *(f"{S.NAMES[a]}" for a in ORDER if a in t)), [(name, *(signed(t[a]["diferenca"][k], 1) for a in ORDER if a in t)) for k, name in MEASURES])
    level = table(("Média por vida", "Regra atual", *(S.NAMES[a] for a in ORDER if a in t)), [(name, *(number(t[a]["medidas"][k]["value"], 1) for a in ("E0", *ORDER) if a in t)) for k, name in MEASURES])
    labs = "".join(lab_chart(lab[k]) for k in ("fraca_boas", "fraca_amizade", "forte_ruins", "forte_uma_ruim", "trinta_e_ausencia", "so_dinheiro"))
    fund = S.funding()
    fund_t = table(("De onde vem o dinheiro", "O que Eva decidiu", "Romance com Otávio"), [(e(x["nome"]), "; ".join(f"{e(k)}: {v}" for k, v in x["escolhas"].items()), str(x["romance_eva_otavio"])) for x in fund.values()])
    nav = "".join(f'<a href="#{i}">{x}</a>' for i, x in (("resposta", "Resposta"), ("matriz", "Matriz"), ("pares", "Pares"), ("nascem", "O que nasceu"), ("dinheiro", "Dinheiro"), ("versoes", "Versões"), ("surpresas", "Surpresas"), ("ovos", "Easter eggs"), ("decidir", "Decidir")))
    body = f"""
<header class="hero"><div class="wide"><h1>O que a convivência ensina</h1><p class="lead">Revisão V0.3.1 de Porto da Lua: atração, dinheiro, prestígio e amizade, antes e depois.</p></div></header>
<nav class="top" aria-label="Partes da página"><div class="wide">{nav}</div></nav>
<main class="wide">
<section id="resposta"><h2>As pessoas mudam de ideia?</h2><p class="lead">{e(F.ANSWER)}</p>{said(F.FOUND)}
<p class="small">{" ".join(f"{tag(k)}{MEANS[k]}." for k in LEVEL)}</p></section>
<section id="matriz"><h2>Quem se atrai por quem</h2>{tag("obs")}{tag("calc")}<p>Quem sente está na linha; por quem, na coluna. Casa vazia é uma direção que não pode existir: idade, parentesco, mesma casa ou orientação. O motor nunca abre registro para ela.</p>{matrix(who, layers)}</section>
<section id="pares"><h2>Dez pares, dia a dia</h2>{tag("obs")}<p>Linha cheia: regra nova. Linha tracejada: regra atual. A faixa cobre as oito vidas do meio, entre {n}. A linha pontilhada é 30, a partir de onde alguém pode flertar.</p><div class="figures">{pairs}</div></section>
<section id="nascem"><h2>O que nasceu sem estar escrito</h2>{tag("obs")}<p>Interesses que começaram abaixo de 30 e terminaram acima, em {n} vidas de {days} dias. Ninguém foi escolhido para isso.</p><h3>Regra nova, modelo completo</h3>{births(who, "E6")}<h3>Regra atual</h3>{births(who, "E0")}</section>
<section id="laboratorio"><h2>O que cada regra consegue fazer</h2>{tag("calc")}<p>Aqui o roteiro é imposto: duas pessoas, contatos fixos, sem cidade. Mostra o alcance da regra, não o que acontece em Porto da Lua.</p><div class="figures">{labs}</div></section>
<section id="dinheiro"><h2>Gostar, admirar, precisar</h2>{tag("obs")}{tag("prog")}<p>Seis perguntas diferentes sobre a mesma pessoa, de 0 a 100. A tabela usa a Eva experimental, com ambição, curiosidade pelos Valença e as amizades com Beatriz e Íris.</p>{friends("E6-eva") if "E6-eva" in t else ""}
<h3>Cinco formas de pagar os estudos de Eva</h3>{fund_t}<p>Aceitar dinheiro não entra na conta de atração. Entre Eva e Otávio o romance é impossível por regra de idade.</p></section>
<section id="versoes"><h2>Uma peça de cada vez</h2>{tag("calc")}<p>Mesmas sementes. As versões sem uma peça são comparadas com o modelo completo; “sem supressão” com a mesma Eva na regra atual; as outras com a regra atual. Entre parênteses, o intervalo de 95%. São muitas comparações com {n} vidas: um resultado isolado é indício fraco.</p>{diff}<details><summary>Ver as médias</summary>{level}</details></section>
<section id="surpresas"><h2>As ações mais estranhas, explicadas</h2>{said(F.SURPRISES)}</section>
<section id="ovos"><h2>Easter eggs</h2><h3>Aconteceram</h3>{said(F.EGGS)}<h3>São só hipóteses</h3>{said(F.HYPOTHESES)}</section>
<section id="decidir"><h2>O que só Helen decide</h2>{said(F.DECISIONS)}<h3>Limites</h3>{said(F.LIMITS)}</section>
</main><footer class="end"><div class="wide"><p class="small">Tudo aqui é experimental e está desligado por padrão. Nada entrou no cânone nem na versão principal. Os números descrevem este modelo, não pessoas.</p></div></footer>"""
    return shell("VITS V0.3.1: o que a convivência ensina", body, BASE + CSS, JS, "Revisão experimental do modelo de relações de Porto da Lua: antes e depois.")


CSS = """
h3+.scroll,p+.scroll{margin-top:1rem}.hero h1{font-size:clamp(3rem,11vw,6.4rem);max-width:12ch}.tag{margin-top:.5rem}h2+p,.tag+p{margin-top:.8rem}
.t-obs{color:#fbf6ea;background:#006b59;border-color:#006b59}.t-calc{color:#006b59}.t-prog{color:#31508a}.t-inf{color:var(--soft);border-style:dashed}.t-prop{color:#7a4f00;border-style:dashed}
.pick{display:flex;flex-wrap:wrap;gap:.5rem;margin:1.2rem 0 .4rem}.pick button{font:700 1rem "Alegreya Sans",sans-serif;color:var(--ink);background:none;border:1.5px solid var(--ink);padding:.55rem .9rem;min-height:2.75rem;cursor:pointer}.pick button[aria-pressed=true]{background:var(--ink);color:var(--paper)}
.mat table{border-collapse:separate;border-spacing:2px;font-size:.8rem}.mat td,.mat th{border:0;padding:0}.mat td{width:1.75rem;min-width:1.75rem;height:1.75rem;text-align:center;vertical-align:middle;cursor:pointer}.mat td.no{cursor:default;background:none}.mat td:focus-visible{outline:3px solid #cc9417}
.mat tbody th{position:sticky;left:0;background:var(--paper);padding:0 .5rem;white-space:nowrap;vertical-align:middle;font-weight:400;font-size:.95rem}.mat thead th{height:4.6rem;vertical-align:bottom}.mat thead span{writing-mode:vertical-rl;transform:rotate(180deg);font-weight:400;white-space:nowrap}
.say{font-weight:700;min-height:1.6rem}.key{font-size:.9rem}.key i{display:inline-block;width:.8rem;height:.8rem;margin:0 .3rem 0 0;vertical-align:-1px}.key i+i,.key i:nth-of-type(2){margin-left:.9rem}
"""
JS = """
const m=document.getElementById('mat'),C=%s,cells=[...m.querySelectorAll('td[data-z]')];let i=0;
const paint=()=>cells.forEach(c=>{const z=+c.dataset.z.split(' ')[i],k=Math.min(6,Math.floor(7*z/100*.9999));c.textContent=z||'·';c.style.background=z?C[k]:'transparent';c.style.color=z&&k>=4?'#fff':'#183c39'});
m.querySelectorAll('button').forEach(b=>b.onclick=()=>{i=+b.dataset.i;m.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));m.querySelectorAll('p[data-i]').forEach(p=>p.hidden=+p.dataset.i!==i);paint()});
const by=Object.fromEntries(cells.map(c=>[c.dataset.n,c])),line=c=>{const z=c.dataset.z.split(' ');return c.dataset.n+': '+z[0]+' no início, '+z[1]+' na regra atual, '+z[2]+' na nova'};
const tell=c=>{const[a,b]=c.dataset.n.split(' por '),o=by[b+' por '+a];m.querySelector('.say').textContent=line(c)+'. '+(o?line(o)+'.':'Sem direção contrária possível.')};
cells.forEach(c=>{c.onclick=()=>tell(c);c.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();tell(c)}}});
""" % json.dumps(SEA)


def main() -> None:
    OUT.write_text(build_page(), encoding="utf8", newline="\n")
    print(OUT, f"{OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
