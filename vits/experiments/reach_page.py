"""VITS_V04_EVA_REACHABILITY_LAB.html: what can happen between Eva, Beatriz and Otávio, and what the engine still does not allow.

    python -m vits.experiments.reach_page

Offline, one file. Reads the numbers of ``reach_report`` and the sentences of ``reach_findings``. Every figure
carries its origin: whole lives, a controlled condition, the rules asked directly, or a hypothesis.
"""
from __future__ import annotations

import json
from html import escape as e

from ..compute.backend import ROOT
from ..simulation.scenario import build
from ..story.terms import RUNGS
from . import eva_v04 as eva, reach_findings as F, reach_report as R, reach_v04 as lab
from .charts import HUES, chart, number
from .eva_page import say
from .iris_page import CSS as BASE, table
from .pages import figure, shell

OUT = ROOT / "VITS_V04_EVA_REACHABILITY_LAB.html"
TAGS = {"obs": "OBSERVADO", "ctl": "INTERVENÇÃO CONTROLADA", "calc": "CALCULADO", "hip": "HIPÓTESE", "prog": "REGRA DO CÓDIGO"}
SHOW = ("vinculo", "passo", "limite", "desistencia", "descoberta", "atracao", "confianca", "porta", "revisao", "achou", "soube", "convivio", "ausencia", "quimica", "recusa", "quase")


def tag(k: str) -> str:
    return f'<span class="tag t-{k}">{TAGS[k]}</span>'


def ci(x, digits: int = 0, k: float = 100) -> str:
    return f"{number(k * x[0], digits)} <small>({number(k * x[1], digits)} a {number(k * x[2], digits)})</small>"


def events(r: dict, who: dict) -> list:
    """What a life registered between Eva and the two, at most thirty lines, in order."""
    out = []
    for z in r["events"]:
        d, k, p, cause, more = z
        if k not in SHOW or not set(p) & {lab.BEA, lab.OTA} or lab.EVA not in p:
            continue
        a, b = who.get(p[0], p[0]), who.get(p[1], "") if len(p) > 1 else ""
        text = (f"{a} notou {b}: {cause}." if k == "quimica" else f"{b} recusou o que {a} propôs. O que mais pesou: {cause}." if k == "recusa" and not str(cause).startswith("não atendeu") else f"{a} tentou falar com {b}, sem resposta." if k == "recusa"
                else f"{a} quis dar um passo com {b} e não disse nada." if k == "quase" else say(z, who))
        out.append([d, k, text])
    first = [x for x in out if x[1] not in ("recusa", "convivio")]
    keep = sorted((first + [x for x in out if x not in first])[:30], key=lambda x: x[0])
    return [[d, t] for d, _, t in keep]


def lives(d: dict, who: dict) -> dict:
    out = {}
    for name in d["bracos"]:
        rows = lab.load(name)
        out[name] = {"what": lab.ARMS[name]["what"], "kind": "obs" if name == "C0" else "ctl", "lives": {str(s): {"p": d["trajetorias"][name][str(s)], "e": events(r, who), "t": [RUNGS[t[1]] if (t := r["ties"].get(o)) else "sem laço amoroso" for o in (lab.BEA, lab.OTA)], "n": [r["talks"].get(o, 0) for o in (lab.BEA, lab.OTA)]} for s, r in sorted(rows.items())}}
    return out


def direction(way: str, d: dict, who: dict) -> str:
    a, b = (who[x] for x in way.split(">"))
    k, c0 = d["calculado"]["ways"][way], d["bracos"].get("C0")
    name = way.replace("vit.", "")
    rows = [("Pode, pela idade e família?", tag("prog"), "sim, os dois são adultos e não são parentes" if k["can_romance"] else "não"),
            ("A orientação permite?", tag("prog"), "sim, desde o primeiro dia" if k["drawn"] else f"só se houver uma descoberta. Em {number(100 * (1 - k['p_door']), 0)}% das sementes, um sorteio fixo impede que ela venha por essa pessoa"),
            ("Quanto a diferença entre os dois pesa contra um passo?", tag("prog"), f"{number(-k['age'][1], 2)} ponto{'s' if abs(k['age'][1]) >= 2 else ''} de decisão. Pesa em cada passo e em cada resposta, e não proíbe"),
            ("A química inicial seria notada?", tag("calc"), f"em {number(100 * k['p_spark'], 0)}% das sementes, se conviverem"),
            ("Até onde uma boa conversa pode levar a atração, no primeiro dia?", tag("calc"), f"{number(100 * k['goal']['primeiro dia do jogo|conversa boa'][2], 0)} de 100, na melhor de cada dez sementes. A linha para agir é 30"),
            ("E depois de uma amizade formada?", tag("calc"), f"passa de 30 em {number(100 * k['over']['amizade formada|confidência boa'], 0)}% das sementes, com confidências")]
    if c0:
        rows += [("O que aconteceu em 60 dias?", tag("obs"), f"atração máxima de {ci(c0['medias'][f'atracao maxima {name}'])} em 100; passou de 30 em {ci(c0['chegou_a_030'][way])}% das vidas")]
    return f'<article class="way"><h3>{a} e o que sente por {b}</h3>{table(["Pergunta", "Origem", "Resposta"], [[q, t, x] for q, t, x in rows])}<p><b>Em uma frase.</b> {e(F.WAYS[way])}</p></article>'


def outcomes(d: dict) -> str:
    head = ["Cenário", "Origem", "Eva passa a desejar Beatriz", "Eva passa a desejar Otávio", "Beijo com Beatriz", "Beijo com Otávio", "Vidas sem romance"]
    rows = []
    for k, a in d["bracos"].items():
        want = lab.ARMS[k].get("want", {})
        cell = lambda w: "já desejava" if tuple(w.split(">")) in want else f"{ci(a['chegou_a_030'][w])}%"  # noqa: B023,E731
        rows.append([f"<b>{e(F.NAMES[k])}</b><br><small>{e(a['o_que_e'])}</small>", tag("obs" if k == "C0" else "ctl"), cell(f"{lab.EVA}>{lab.BEA}"), cell(f"{lab.EVA}>{lab.OTA}"), f"{ci(a['beijo_ou_mais'][lab.BEA])}%", f"{ci(a['beijo_ou_mais'][lab.OTA])}%", f"{ci(a['sem_romance'])}%"])
    return table(head, rows)


REG = (("casais novos", "Casais novos, por vida", 1), ("atracoes que nascem", "Atrações que nascem", 1), ("atracoes que somem", "Atrações que somem", 1), ("conversas na cidade", "Conversas na cidade", 0), ("pares que conversam", "Pares que conversam", 0), ("admiracao na cidade", "Admiração somada na cidade", 1), ("registros de laco", "Registros de laço", 0), ("projetos de eva", "Projetos de Eva", 1))


def regression(d: dict) -> str:
    arms = [k for k in d["bracos"] if k.startswith("I-")]
    if not arms:
        return ""

    def cell(k, m, digits):
        x = d["bracos"][k]["diferenca_de_C0"][m]
        text = f"{number(x[0], digits, True)} <small>({number(x[1], digits, True)} a {number(x[2], digits, True)})</small>"
        return f"<b>{text}</b>" if x[1] > 0 or x[2] < 0 else text
    return table(["Diferença em relação ao controle", *(e(F.NAMES[k]) for k in arms)], [[e(label), *(cell(k, m, digits) for k in arms)] for m, label, digits in REG])


def minds(d: dict) -> str:
    rows = []
    for q, how, answer, where in F.MINDS:
        rows.append([f"<b>{e(q)}</b>", {"sim": "Sim", "parte": "Em parte", "nao": "Não"}[how], e(answer), f"<code>{e(where)}</code>"])
    return table(["Pergunta", "O motor consegue?", "O que o teste mostrou", "Onde está"], rows)


def build_page(d: dict) -> str:
    w = build(0, "deep", f"v03:{eva.ARMS['DOSSIE']}", None, trace=0)
    who = {v.id: v.name for v in w.vits.values()}
    said = lambda rows: "".join(f"<p>{tag(k)} {e(t)}</p>" for k, t in rows)  # noqa: E731
    five = "".join(f"<li><b>{e(t)}</b>{tag(k)}<p>{e(x)}</p></li>" for t, k, x in F.FIVE)
    v = d["diversidade"]
    born = figure(chart("bars", title="De onde vêm os casais novos em 40 vidas", rows=[{"label": k[0].upper() + k[1:], "value": x["formacoes"]} for k, x in v["por_inicio"].items()], digits=0))
    scr = d["roteirizado"]["scripts"]
    weeks = "".join(figure(chart("bars", title=f"{who[a]} por {who[b]}: em quantas de 16 sementes a atração chega a 30", rows=[{"label": f"{s}, {t}", "value": scr[f"{a}>{b}|{s}|{act} 3x"]["chegam"]} for s in ("do zero", "com a admiração do dossiê", "com amizade formada") for act, t in (("conversar", "conversas"), ("desabafar", "confidências"))], digits=0, top=16)) for a, b in lab.FOUR)
    need = table(["Vínculo", "Origem", "O que precisa existir", "O que pode impedir"], [[f"<b>{e(a)}</b>", tag(k), e(b), e(c)] for a, k, b, c in F.NEEDS])
    data = json.dumps({"arms": lives(d, who), "names": F.NAMES, "ways": [f"{who[a]} por {who[b]}" for a, b in lab.FOUR], "hues": HUES[:4]}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    body = f"""<header class="hero"><div class="wide"><h1>O que pode acontecer com Eva</h1><p class="lead">Quais histórias entre Eva, Beatriz e Otávio o motor permite, quais ele só permite com sorte, e quais ainda não consegue contar.</p></div></header>
<nav class="top" aria-label="Partes da página"><div class="wide"><a href="#cinco">Bloqueios</a><a href="#direcoes">Quatro direções</a><a href="#vidas">Comparar vidas</a><a href="#condicoes">Condições</a><a href="#cenarios">Cenários</a><a href="#mente">Psicologia</a><a href="#casais">Casais</a><a href="#efeitos">Efeitos</a><a href="#decisoes">Decisões</a></div></nav>
<main class="wide"><section id="cinco"><h2>Os cinco principais bloqueios</h2><ol class="found">{five}</ol></section>
<section id="origem"><h2>Como ler esta página</h2><dl class="key">{"".join(f"<dt>{tag(k)}</dt><dd>{e(x)}</dd>" for k, x in F.KEY)}</dl></section>
<section id="direcoes"><h2>As quatro direções</h2><p>Cada sentimento tem dono. O que Eva sente por Beatriz não diz nada sobre o que Beatriz sente por Eva.</p>{"".join(direction(x, d, who) for x in R.WAYS)}</section>
<section id="vidas"><h2>Compare duas vidas</h2><p>Escolha um cenário e duas sementes. Tudo o que não é o controle é uma intervenção controlada, e não existe no jogo.</p>
<div class="pickers"><label>Cenário<select id="arm"></select></label><label>Primeira vida<select id="s1"></select></label><label>Segunda vida<select id="s2"></select></label></div><p id="what"></p><ul class="legend" id="leg"></ul><div id="two" class="two"></div></section>
<section id="condicoes"><h2>O que cada vínculo precisa</h2>{need}<h3>Se a convivência fosse garantida</h3>{tag("ctl")}<p>Três horas boas por semana durante 90 dias, impostas pelo laboratório. Nas direções com Beatriz, a descoberta já estava feita.</p><div class="pics">{weeks}</div></section>
<section id="cenarios"><h2>Cenários e resultados</h2>{outcomes(d)}{said(F.SCENES)}</section>
<section id="mente"><h2>O que cabe na psicologia de Eva</h2>{tag("calc")}{minds(d)}</section>
<section id="casais"><h2>Por que os casais se repetem</h2>{tag("obs")}{born}{said(F.COUPLES)}</section>
<section id="efeitos"><h2>O que cada mudança faria com o resto da cidade</h2>{tag("ctl")}<p>Média por vida, com intervalo de 95%. Em negrito, o que passou do acaso.</p>{regression(d)}{said(F.EFFECTS)}</section>
<section id="decisoes"><h2>O que só Helen decide</h2>{tag("hip")}<ol>{"".join(f"<li>{e(x)}</li>" for x in F.DECISIONS)}</ol></section>
<section><h2>Limites</h2><ul>{"".join(f"<li>{e(x)}</li>" for x in F.LIMITS)}</ul></section></main>
<footer class="end"><div class="wide"><p class="small">Laboratório, fora do cânone. Nenhuma regra do jogo foi mudada.</p></div></footer><script type="application/json" id="data">{data}</script>"""
    return shell("O que pode acontecer com Eva", body, BASE + CSS, JS, "Auditoria de alcançabilidade narrativa de Eva Varela na V0.4 do VITS.")


CSS = """
.tag{margin-right:.4rem}.t-obs{color:#fbf6ea;background:#006b59;border-color:#006b59}.t-ctl{color:#fbf6ea;background:#31508a;border-color:#31508a}.t-calc{color:#31508a}.t-prog{color:var(--ink)}.t-hip{color:#7a4f00;border-style:dashed}
.found .tag{margin:.4rem 0 0}.key{display:grid;grid-template-columns:max-content 1fr;gap:.5rem 1rem;max-width:46rem;align-items:start}.key dd{margin:0}.way{border-top:1px solid var(--rule);padding:1.4rem 0}.way h3{margin-top:0}td .tag{margin:0}
.pickers{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:1rem;margin:1rem 0}.pickers label{display:grid;gap:.3rem}.pickers select{font:inherit;font-size:1rem;padding:.6rem;min-height:2.75rem;width:100%;border:1.5px solid var(--ink);background:var(--paper);color:var(--ink)}
.pics,.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,21rem),1fr));gap:1.4rem 2.4rem}.two h3{margin-top:.6rem}.two svg{display:block;width:100%;height:auto;margin:.2rem 0 1rem}.two .log li{grid-template-columns:4.6rem 1fr}
@media(max-width:560px){.key{grid-template-columns:1fr}.key dd{margin-bottom:.6rem}}
"""
JS = """
const D=JSON.parse(document.getElementById('data').textContent),$=i=>document.getElementById(i),M=['Atração','Afeto','Admiração','Confiança'],esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const opts=(el,xs)=>el.innerHTML=xs.map(([v,t])=>`<option value="${esc(v)}">${esc(t)}</option>`).join('');
opts($('arm'),Object.keys(D.arms).map(k=>[k,D.names[k]]));$('leg').innerHTML=D.ways.map((n,i)=>`<li><i style="background:${D.hues[i]}"></i>${esc(n)}</li>`).join('');
function plot(p,m){const W=360,H=150,x=d=>34+d/p[p.length-1][0]*(W-44),y=v=>8+(100-v*100)/100*(H-32);let s='';for(const g of [0,50,100])s+=`<line x1="34" x2="${W-10}" y1="${y(g/100)}" y2="${y(g/100)}" stroke="#dcd3bf"/><text x="28" y="${y(g/100)+4}" font-size="11" fill="#5d6b62" text-anchor="end">${g}</text>`;
if(m===0)s+=`<line x1="34" x2="${W-10}" y1="${y(.3)}" y2="${y(.3)}" stroke="#5d6b62" stroke-dasharray="4 4"/><text x="${W-10}" y="${y(.3)-4}" font-size="11" fill="#5d6b62" text-anchor="end">linha para agir</text>`;
for(const d of [0,p[p.length-1][0]])s+=`<text x="${x(d)}" y="${H-6}" font-size="11" fill="#5d6b62" text-anchor="${d?'end':'start'}">dia ${d}</text>`;
D.ways.forEach((n,i)=>{const z=p.map(q=>q[1][4*i+m]);s+=`<polyline fill="none" stroke="${D.hues[i]}" stroke-width="2.2" points="${p.map((q,k)=>x(q[0]).toFixed(1)+','+y(Math.max(0,z[k])).toFixed(1)).join(' ')}"><title>${esc(n)}: de ${Math.round(100*z[0])} a ${Math.round(100*z[z.length-1])}</title></polyline>`});
return `<h4>${M[m]}, de 0 a 100</h4><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${M[m]} ao longo dos dias. ${esc(D.ways.map((n,i)=>n+': de '+Math.round(100*p[0][1][4*i+m])+' a '+Math.round(100*p[p.length-1][1][4*i+m])).join('; '))}">${s}</svg>`}
function draw(){const a=D.arms[$('arm').value];$('what').innerHTML=`<span class="tag t-${a.kind}">${a.kind==='obs'?'OBSERVADO':'INTERVENÇÃO CONTROLADA'}</span>${esc(a.what[0].toUpperCase()+a.what.slice(1))}.`;$('two').innerHTML=['s1','s2'].map(i=>{const s=$(i).value,l=a.lives[s];return `<div><h3>Vida ${s}</h3><p>Conversas em 60 dias: ${l.n[0]} com Beatriz e ${l.n[1]} com Otávio. Com Beatriz: ${esc(l.t[0])}. Com Otávio: ${esc(l.t[1])}.</p>${[0,1,2,3].map(m=>plot(l.p,m)).join('')}<h4>O que aconteceu entre eles</h4>${l.e.length?'<ol class="log">'+l.e.map(q=>`<li><span>dia ${q[0]}</span><div>${esc(q[1])}</div></li>`).join('')+'</ol>':'<p>Nada que o motor tenha registrado.</p>'}</div>`}).join('')}
function fill(){const k=Object.keys(D.arms[$('arm').value].lives).map(s=>[s,'Vida '+s]);opts($('s1'),k);opts($('s2'),k);if(k[1])$('s2').value=k[1][0];draw()}
$('arm').onchange=fill;$('s1').onchange=draw;$('s2').onchange=draw;if(Object.keys(D.arms).length)fill();
"""


def main() -> None:
    d = json.loads(R.OUT.read_text(encoding="utf8"))
    OUT.write_text(build_page(d), encoding="utf8", newline="\n")
    print(OUT.name, f"{OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
