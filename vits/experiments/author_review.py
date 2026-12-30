"""Builds VITS_STORY_AUTHOR_REVIEW_V03.html: every proposal of 0.3 waiting for a decision by the author.

The page keeps drafts in the browser that opens it and exports Markdown and JSON. It cannot send
anything: its security policy forbids every connection.

    python -m vits.experiments.author_review [--examples]     --examples replays one short run per branch first
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from html import escape as e

from ..compute.backend import ROOT
from ..story import overlay, trajectories as tr
from . import pages, pick, romance_study as Q
from .charts import number
from .chronicles import ending_words, people, world
from .romance_report import TRAIT, personality_changes

OUT = ROOT / "VITS_STORY_AUTHOR_REVIEW_V03.html"
SAMPLES = ROOT / "stories" / "v03" / "narrative_samples" / "ramos.json"
CHOICES = ("APROVAR", "APROVAR COM ALTERAÇÕES", "MANTER COMO CENÁRIO ALTERNATIVO", "REJEITAR", "REESCREVER", "DECIDIR DEPOIS")
KIND = {"ramo": "Hipótese", "contrafactual": "E se", "controle": "Condição de comparação"}

NONE = '<p>Esta história não tem ramos próprios. Ela muda quando mudam <a href="#linha-B">o segredo da passarela</a> e <a href="#IR-C">o apego de Íris a Raul</a>.</p>'

# Questions that no branch answers. They come from contradictions and gaps found while building.
QUESTIONS = (
    ("q.malu", "Malu nasceu logo depois da passarela", "Pelas idades aprovadas, Marta engravidou de Malu quando o caso de Ivo e Yara terminava. A história não diz nada sobre isso.", "Ela pode ser lida como a filha da reconciliação, ou a coincidência pode incomodar. Quer assumir, mudar a data do caso ou deixar como está?"),
    ("q.ngb", "As idades já escolhem o ramo NG-B", "Lua tem 10 anos e Sol tem 9. Gael e Noa ficaram juntos entre 10,8 e 9,9 anos atrás.", "Com essas idades, Gael já esperava uma filha, ou tinha acabado de ser pai, quando prometeu assumir Noa. O ramo NG-B deixa de ser só uma hipótese. Confirma, ou muda uma idade?"),
    ("q.gael_raul", "Raul paga a campanha do pai de Sol", "Na 0.2, Raul financia Gael. Na 0.3, Gael é o pai que não aparece no registro.", "Se Raul souber (NG-C), a ironia vira escolha dele. Se não souber, o leitor sabe antes. Qual das duas?"),
    ("q.sol_ficha", "A ficha de Sol diz que o pai está fora do elenco", "O texto da 0.1 continua na ficha.", "Tratamos a frase como a versão pública, não como a verdade. Concorda?"),
    ("q.orientacao", "Quatro pessoas sem orientação escrita", "Bia, Rosa, Célia e Lídia não têm orientação declarada. O motor não inventa: elas não começam romances.", "Quer escrever, ou deixar que a vida amorosa delas continue fora do jogo?"),
    ("q.acordos", "Os casamentos tinham dez anos", "Na 0.2, todo acordo de exclusividade começava com dez anos de duração, mesmo o de quem está casado há trinta e quatro.", "Corrigimos para 34 e 23 anos, só na 0.3. Confere?"),
    ("q.amalia_teo", "Amália e Téo não tinham vínculo", "A 0.2 contava a história dos dois em texto, mas nenhum sentia nada pelo outro nos números.", "Demos aos dois um vínculo, com apego de 0,66 e 0,72. Está forte demais, fraco demais ou certo?"),
    ("q.nomes", "Nomes que a equipe inventou", "Dora, Sílvia, Olga, Jonas, Álvaro, Cecília e Renato existem só dentro de ramos.", "Pode trocar qualquer nome, idade ou ofício. Escreva aqui."),
)


def branches() -> list[dict]:
    return list(overlay.catalogue().values())


def example_job(bid: str) -> dict:
    line = overlay.catalogue()[bid]["line"]
    needs = overlay.catalogue()[bid].get("requires", ())
    out = tr.telling(overlay.scenario(bid, *needs), 1, 30, line, limit=12)
    who = set(out["people"][:4])
    rows = sorted((x for x in out["events"] if len(x["text"]) > 60), key=lambda x: (x["kind"] != "cena", -len(who & set(x["who"])), x["id"]))[:2]
    return {"id": bid, "scenario": out["scenario"], "seed": 1, "days": 30, "problems": out["problems"], "lines": [{"id": x["id"], "day": x["day"], "text": x["text"], "choice": x.get("choice", "")} for x in sorted(rows, key=lambda x: x["id"])]}


def examples(jobs=None) -> None:
    from .runner import Pool
    ids = [b["id"] for b in branches()]
    with Pool(jobs) as pool:
        got = pool.map(example_job, ids)
    SAMPLES.parent.mkdir(parents=True, exist_ok=True)
    SAMPLES.write_text(json.dumps({"o_que_e": "Um trecho do motor para cada ramo: semente 1, 30 dias.", "ramos": {x["id"]: x for x in got}}, ensure_ascii=False, indent=1), encoding="utf8", newline="\n")


def outcome(bid: str) -> str:
    """What the runs say about a branch, or that nothing ran."""
    got = Q.runs(bid)
    if not got:
        near = [a for a in ("L1+O-A", "K1+K2+K3") if bid in a.split("+") and Q.runs(a)]
        return f"Rodou só combinado: {near[0]}." if near else "Não foi simulado em lote."
    line = overlay.catalogue()[bid]["line"]
    who = tr.line_of(line)["people"]
    c = Counter(pick.ending(r, line, who) for r in got.values()).most_common(1)[0]
    b = Counter(pick.ending(r, line, who) for r in Q.runs("base").values()).get(c[0], 0)
    out = [f"{len(got)} vidas. Final mais comum no dia 60, em {c[1]}: {ending_words(c[0])}. No cenário neutro, o mesmo final apareceu em {b} de {len(Q.runs('base'))}."]
    found = sorted(((abs(d["dz"]), k, d) for k, of in Q.OUTCOMES.items() for d in [Q.versus(bid, of)] if Q.clear(d)), reverse=True)[:2]
    out += [f"{k}: {Q.change(d)}." for _, k, d in found] or ["Nenhum dos oito resultados acompanhados mudou de forma clara."]
    return " ".join(out)


def ago(m: dict) -> str:
    y = m["years"] if "years" in m else m.get("days_ago", 0) / 365
    d = round(365 * y)
    return f"{number(y, 0)} anos antes" if y >= 2 else f"{round(12 * y)} meses antes" if d > 60 else f"{d} dias antes"


def field(name: str, text) -> str:
    return f"<dt>{name}</dt><dd>{text if text.startswith('<') else e(text)}</dd>" if text else ""


def item(iid: str, kicker: str, title: str, fields: str, question: str = "") -> str:
    radios = "".join(f'<label><input type="radio" name="{iid}" value="{c}"><span>{c.capitalize()}</span></label>' for c in CHOICES)
    return (f'<article class="item" id="{iid}" data-title="{e(title)}"><p class="code">{e(kicker)}</p><h3>{e(title)}</h3>{f"<p class=lead>{e(question)}</p>" if question else ""}<dl>{fields}</dl>'
            f'<fieldset><legend>Sua decisão</legend>{radios}</fieldset><label class="note">Comentário<textarea rows="3" data-id="{iid}"></textarea></label></article>')


def branch(x: dict, samples: dict) -> str:
    s = samples.get(x["id"], {})
    quote = "".join(f'<blockquote>{e(q["text"])}{" " + e("Escolha: " + q["choice"] + ".") if q["choice"] else ""}<cite>dia {int(q["day"]) + 1}, registro {q["id"]}</cite></blockquote>' for q in s.get("lines", ()))
    mem = "".join(f'<blockquote>{e(m["text"])}<cite>{e(people([m["who"]]))}, {ago(m)}{", inventada pela equipe" if m.get("invented") else ""}</cite></blockquote>' for m in x.get("memory", ())[:3])
    new = [f"{people([v])} entra na cidade só neste ramo" for v in x.get("external", ())] + [f"fato provisório: {f['title']}" for f in x.get("fact", ()) if f.get("title")]
    return item(x["id"], f'{x["id"]} · {KIND[x["kind"]]}', x["title"], field("Muda", x.get("changes", "")) + field("Acrescenta", "; ".join(new)) + field("Lembranças", mem) + field("O que move", x.get("drivers", "")) + field("Contradição", x.get("clash", ""))
                + field("Resultado", outcome(x["id"])) + field("Trecho do motor", quote) + field("Risco de previsibilidade", x.get("sameness", "")) + field("Risco de coincidência", x.get("chance", "")), x.get("question", ""))


def page() -> str:
    samples = json.loads(SAMPLES.read_text(encoding="utf8"))["ramos"] if SAMPLES.exists() else {}
    raw = overlay.sources()[0]
    out, nav, n = [], [], 0
    for sid in "ABCDEFGHIJKLM":
        s, mine = tr.line_of(sid), [b for b in branches() if b["line"] == sid]
        nav.append(f'<li><a href="#linha-{sid}">{sid}. {e(s["title"])}</a> <span data-count="linha-{sid}"></span></li>')
        out.append(f'<section id="linha-{sid}"><h2>{sid}. {e(s["title"])}</h2><div class="canon"><div><h4>Já aprovado</h4><p>{e(s["approved"])}</p></div><div><h4>Em aberto</h4><p>{e(s["open"])}</p></div></div>{"".join(branch(b, samples) for b in mine) or NONE}</section>')
        n += len(mine)
    cards = []
    for x in personality_changes():
        old = world().content.vits[x["who"]]
        moved = "; ".join(f"{TRAIT.get(c['what'], c['what'])}: {number(c['from'])} → {number(c['to'])}" if c["from"] is not None else f"{TRAIT.get(c['what'], c['what'])}: {number(c['to'])}" for c in x["changes"])
        cards.append(item("ficha." + x["who"].split(".")[1], x["basis"], old["name"], field("Cânone", old["contradiction"]) + field("Muda", moved + ("; medo novo: " + ", ".join(x["fears"]) if x["fears"] else "")) + field("Por quê", x["why"])))
    asks = [item(i, "Pergunta", t, field("O que há hoje", have), ask) for i, t, have, ask in QUESTIONS]
    invented = [m for m in overlay.gather(raw, "memory") if m.get("invented") and not m["_file"].startswith("scenarios")]
    memo = [item("mem." + m["id"], people([m["who"]]) + f", {ago(m)}", "“" + m["text"][:64].rsplit(" ", 1)[0] + "…”", field("Lembrança", m["text"]) + field("Base", m.get("basis", ""))) for m in invented]
    props = [(s.get("id", ""), st["proposes"]) for s in overlay.gather(raw, "scene") for st in [s] if st.get("proposes")] + [(s.get("id", ""), t["proposes"]) for s in overlay.gather(raw, "scene") for t in s.get("stage", ()) if t.get("proposes")]
    objects = [item("obj." + str(i), "Detalhe de cena", p, field("Cena", sid)) for i, (sid, p) in enumerate(props)]
    total = n + len(cards) + len(asks) + len(memo) + len(objects)
    nav += [f'<li><a href="#{i}">{t}</a> <span data-count="{i}"></span></li>' for i, t in (("perguntas", "Perguntas em aberto"), ("fichas", "Mudanças nas fichas"), ("lembrancas", "Lembranças inventadas"), ("detalhes", "Detalhes de cena"))]
    body = (f'<div class="wide"><header class="top"><h1>O que vira verdade em Porto da Lua</h1><p class="lead">{total} propostas esperam uma decisão de Helen. Enquanto ela não decide, nenhuma entra no cânone.</p>'
            '<p>As respostas ficam guardadas neste navegador, neste computador. A página não envia nada. Para compartilhar, baixe o arquivo.</p>'
            '<div class="tools noprint"><button id="md">Baixar em Markdown</button><button id="js">Baixar em JSON</button><label class="pick">Continuar de um arquivo JSON<input type="file" id="load" accept="application/json"></label><label>Mostrar <select id="show"><option value="">tudo</option><option value="open">só o que falta decidir</option></select></label><span id="state" role="status"></span></div></header>'
            f'<nav aria-label="Partes"><ol class="toc">{"".join(nav)}</ol></nav><p class="jump">Se tiver pouco tempo, comece pelas <a href="#perguntas">perguntas em aberto</a>: elas afetam mais de uma história.</p>'
            + "".join(out) + f'<section id="perguntas"><h2>Perguntas em aberto</h2><p>Contradições e lacunas que apareceram ao construir.</p>{"".join(asks)}</section><section id="fichas"><h2>Mudanças nas fichas</h2><p>De 0 a 1. As razões vêm da sua diretriz; os números são proposta.</p>{"".join(cards)}</section>'
            f'<section id="lembrancas"><h2>Lembranças inventadas</h2><p>{len(memo)} lembranças foram escritas pela equipe para dar corpo a fatos que você aprovou. Elas já valem no cenário 0.3, marcadas como invenção.</p>{"".join(memo)}</section><section id="detalhes"><h2>Detalhes de cena</h2>{"".join(objects)}</section></div>')
    return pages.shell("VITS 0.3: revisão da autora", body, CSS, JS, "Decisões autorais da camada de histórias do VITS 0.3")


CSS = """
.top{padding:clamp(2.2rem,7vw,4.4rem) 0 1rem}.top h1{font-size:clamp(2.2rem,8vw,4.2rem);max-width:14ch}.tools{display:flex;flex-wrap:wrap;gap:.8rem 1.4rem;align-items:center;margin-top:1.4rem}
button,select,.pick{font:700 1rem "Alegreya Sans",sans-serif;color:var(--paper);background:var(--ink);border:0;padding:.7rem 1.1rem;min-height:44px;cursor:pointer}select{background:var(--paper);color:var(--ink);border:2px solid var(--ink)}button:hover{background:#0c2624}.pick{background:none;color:var(--ink);border:2px solid var(--ink);display:inline-flex;align-items:center}.pick input{position:absolute;opacity:0;width:1px;height:1px}.pick:focus-within{outline:3px solid #cc9417;outline-offset:2px}
.toc{columns:3 14rem;column-gap:2.4rem;max-width:none;list-style:none;padding:1.1rem 0 0;border-top:2px solid var(--ink)}.toc li{margin:.25rem 0;break-inside:avoid}.toc a{text-decoration:none;font-weight:700}.toc span{color:var(--soft);font-size:.92rem}
section{border-top:2px solid var(--ink);margin-top:3.4rem;padding-top:1.4rem}.canon{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:0 2.6rem}
.item{border-top:1px solid var(--rule);margin-top:2.4rem;padding-top:1.2rem;scroll-margin-top:1rem}.item h3{margin:.1rem 0 .3rem;font-size:1.5rem}.item.done h3::after{content:" ✓";color:#008a72}.code{font:700 .86rem "Courier Prime",monospace;color:var(--brick);margin:0}.item .lead{font-size:1.2rem;margin:.2rem 0 1rem}
dl{display:grid;grid-template-columns:11rem 1fr;gap:.45rem 1.6rem;max-width:54rem;margin:.8rem 0}dt{color:var(--soft)}dd{margin:0}blockquote{margin:0 0 .7rem;font:1.1rem/1.5 Alegreya,serif;border-left:3px solid var(--rule);padding-left:.9rem}cite{display:block;font:.88rem "Alegreya Sans",sans-serif;color:var(--soft)}
fieldset{border:0;padding:0;margin:1.1rem 0 .6rem;display:flex;flex-wrap:wrap;gap:.45rem}legend{font-weight:700;padding:0;margin-bottom:.45rem}fieldset label{cursor:pointer}fieldset input{position:absolute;opacity:0}fieldset span{display:inline-flex;align-items:center;min-height:42px;padding:.3rem .9rem;border:1.5px solid var(--ink)}fieldset input:checked+span{background:var(--ink);color:var(--paper);font-weight:700}fieldset input:focus-visible+span{outline:3px solid #cc9417;outline-offset:2px}
.note{display:block;max-width:46rem;font-weight:700}textarea{display:block;width:100%;font:1.05rem/1.5 "Alegreya Sans",sans-serif;color:var(--ink);background:#fffdf6;border:1.5px solid var(--soft);padding:.6rem .8rem;margin-top:.3rem;resize:vertical}
@media(max-width:36rem){dl{grid-template-columns:1fr;gap:.1rem}dd{margin-bottom:.6rem}}
"""
JS = r"""
const KEY='vits.v03.revisao';let S={};const $=q=>document.querySelector(q),A=q=>[...document.querySelectorAll(q)];
const say=t=>{$('#state').textContent=t};
try{S=JSON.parse(localStorage.getItem(KEY)||'{}')}catch{S={}}
const keep=()=>{try{localStorage.setItem(KEY,JSON.stringify(S));return true}catch{say('Este navegador não guarda rascunhos. Baixe o arquivo antes de fechar.');return false}};
const paint=()=>{A('.item').forEach(i=>{const s=S[i.id]||{};A(`input[name="${CSS.escape(i.id)}"]`).forEach(r=>{r.checked=r.value===s.decisao});i.querySelector('textarea').value=s.comentario||'';i.classList.toggle('done',!!s.decisao)});count()};
const count=()=>{let n=0,t=0;A('[data-count]').forEach(c=>{const x=[...document.getElementById(c.dataset.count).querySelectorAll('.item')],d=x.filter(i=>(S[i.id]||{}).decisao).length;n+=d;t+=x.length;c.textContent=x.length?`${d} de ${x.length}`:''});say(`${n} de ${t} decididas`);const only=$('#show').value==='open';A('.item').forEach(i=>{i.hidden=only&&!!(S[i.id]||{}).decisao})};
document.addEventListener('change',e=>{if(e.target.type==='radio'){const id=e.target.name;S[id]={...S[id],decisao:e.target.value};document.getElementById(id).classList.add('done');if(keep())count()}});
document.addEventListener('input',e=>{if(e.target.matches('textarea')){const id=e.target.dataset.id;S[id]={...S[id],comentario:e.target.value};keep()}});
const rows=()=>A('.item').filter(i=>{const s=S[i.id];return s&&(s.decisao||(s.comentario||'').trim())}).map(i=>({id:i.id,titulo:i.dataset.title,parte:i.closest('section').querySelector('h2').textContent,decisao:S[i.id].decisao||'DECIDIR DEPOIS',comentario:(S[i.id].comentario||'').trim()}));
const down=(name,text,type)=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),4000);say('Arquivo preparado.')};
$('#js').onclick=()=>down('revisao_v03.json',JSON.stringify({formato:'vits-revisao-v03',versao:1,data:new Date().toISOString().slice(0,10),decisoes:rows()},null,1),'application/json');
$('#md').onclick=()=>{let part='',t='# Revisão autoral do VITS 0.3\n';for(const r of rows()){if(r.parte!==part){part=r.parte;t+=`\n## ${part}\n`}t+=`\n### ${r.titulo} (${r.id})\n\n**${r.decisao}**\n${r.comentario?`\n${r.comentario}\n`:''}`}down('revisao_v03.md',t,'text/markdown')};
$('#load').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{const d=JSON.parse(await f.text());if(d.formato!=='vits-revisao-v03')throw 0;for(const r of d.decisoes)if(document.getElementById(r.id))S[r.id]={decisao:String(r.decisao),comentario:String(r.comentario||'')};keep();paint();say('Arquivo carregado.')}catch{say('Esse arquivo não é uma revisão desta página.')}e.target.value=''};
$('#show').onchange=count;paint();
"""


if __name__ == "__main__":
    if "--examples" in sys.argv:
        examples()
    OUT.write_text(page(), encoding="utf8", newline="\n")
    print(OUT.name, OUT.stat().st_size // 1024, "kB")
