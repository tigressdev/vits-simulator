"""VITS_V04_RELATIONAL_FREEDOM.html: one offline page, before and after, with the events of whole lives to search.

    python -m vits.experiments.v04_page

Numbers come from the finished arms. Sentences come from ``v04_findings``.
"""
from __future__ import annotations

import json
from html import escape as e

from ..compute.backend import ROOT
from ..simulation.scenario import build
from ..story.terms import RUNGS
from . import v04 as X, v04_findings as F, v04_report as R
from .charts import chart, number
from .iris_page import CSS as BASE, table
from .pages import figure, shell

OUT = ROOT / "VITS_V04_RELATIONAL_FREEDOM.html"
TAG = "confirma"
ARMS = (("V03", "V0.3"), ("V031", "V0.3.1"), ("TUDO", "V0.4"))
LEVEL = {"obs": ("OBSERVADO", "aconteceu em vidas simuladas"), "prog": ("PROGRAMADO", "é regra escrita no código"), "hip": ("HIPÓTESE", "escolha nossa ou proposta, espera a autora")}
KIND = {"passo": "Um passo a mais", "vinculo": "Vínculo", "limite": "Limite", "desistencia": "Desistência", "ausencia": "Ausência sentida", "interesse_renovado": "Interesse que volta", "descoberta": "Descoberta", "entendimento": "Entendimento tácito",
        "fim_do_entendimento": "Fim do entendimento", "atracao": "Atração que muda", "quimica": "Química notada", "releitura": "Lembrança relida", "clima": "Clima do casal", "convivio": "Ocasião"}
SHOW = ("casais_novos", "pares_que_conversam", "concentracao", "desistencias", "retornos", "maior_busca", "interesses_percebidos", "obrigacoes", "atracoes_que_cruzam", "atracoes_que_somem", "satisfacao_dos_casamentos", "casamentos_em_crise")
CUT = ("casais_novos", "atracoes_que_cruzam", "desistencias", "interesses_percebidos", "pares_que_conversam")


def tag(k: str) -> str:
    return f'<span class="tag t-{k}">{LEVEL[k][0]}</span>'


def ci(x, digits=2) -> str:
    return "sem dado" if x[0] != x[0] else f"{number(x[0], digits)} <small>({number(x[1], digits)} a {number(x[2], digits)})</small>"


def sentence(ev: list, who: dict) -> str:
    _, k, p, cause, z = ev
    cause = str(cause).replace("uma conversa que fluiu ou não", "uma conversa")      # the wording of the first runs
    a, b = (who.get(p[0], p[0]), who.get(p[1], p[1]) if len(p) > 1 else "")
    if k == "atracao":
        return f"A atração de {a} por {b} {'subiu' if z['to'] > z['frm'] else 'caiu'} de {number(100 * z['frm'], 0)} para {number(100 * z['to'], 0)}. Causa: {cause}."
    if k == "quimica":
        return f"{a} reparou em {b}. O que chamou atenção: {cause}."
    if k == "desistencia":
        return f"{a} parou de procurar {b}. Causa: {cause}. Tentativas: {z['go']}. Recusas: {z['no']}."
    if k == "ausencia":
        return f"{b} deixou de procurar, e {a} sentiu: {cause}."
    if k == "passo":
        return f"{a} e {b} chegaram a: {RUNGS[z['rung']]}. {cause[:1].upper() + cause[1:]}." if "rung" in z else f"{a} e {b}: {cause}."
    if k == "convivio":
        return f"{cause}: {', '.join(who.get(x, x) for x in p)}."
    if k == "limite":
        return f"{cause}. Durante um tempo, {b} não propõe nada a {a}."      # [who asked, who has to respect it]
    if k == "releitura":
        return f"{a} passou a lembrar de outro jeito uma cena com {b}: {cause}."
    if k == "descoberta":
        return f"{a} percebeu uma atração nova, por causa de {b}: {cause}."
    if k in ("entendimento", "fim_do_entendimento"):
        return f"{a} e {b}: {cause}."
    if k == "interesse_renovado":
        return f"{a} voltou a se interessar. {cause}."
    return f"{a} e {b}: {cause}." if b else f"{a}: {cause}."


def events(who: dict, seeds: int = 4) -> list:
    """[arm, seed, day, kind, people, sentence] of a few whole lives, the first seeds and not chosen ones."""
    out = []
    for i, (arm, _) in enumerate(ARMS[1:]):
        rows = X.load(f"{arm}@{TAG}")
        for s in sorted(rows)[:seeds]:
            out += [[i, s, ev[0], ev[1], [who[p] for p in ev[2] if p in who], sentence(ev, who)] for ev in rows[s]["events"] if ev[1] in KIND]
    return out


def build_page() -> str:
    w = build(0, "deep", "v03", trace=0)
    who = {v.id: v.name for v in w.vits.values()}
    data, wide = R.collect(TAG), R.collect()
    A = {k: data["arms"][k] for k, _ in ARMS}
    n, days = A["TUDO"]["vidas"], A["TUDO"]["dias"]
    before = table(["Medida, por vida", *(name for _, name in ARMS)], [[e(R.MEASURES[k]), *(ci(A[a]["medidas"][k]) for a, _ in ARMS)] for k in SHOW])
    pair = lambda p: " e ".join(who[x] for x in p.split("|"))  # noqa: E731
    pairs = table(["Par", *(name for _, name in ARMS)], [[e(pair(p)), *(ci([100 * z for z in A[a]["pares"][p]["beijo"]], 0) for a, _ in ARMS)] for p in R.PAIRS if p != "vit.raul|vit.yara"])
    cuts = [k for k in wide["arms"] if k.startswith("sem-")]
    lost = table(["Sem esta peça", *(e(R.MEASURES[k].split(",")[0]) for k in CUT)], [[e(X.PIECES[k[4:]]), *(ci(wide["diferencas"][f"{k} - TUDO"][m]) for m in CUT)] for k in cuts])
    drawn = figure(chart("intervals", title="Vidas em que o par chegou ao beijo, na V0.4 (%)", rows=[{"label": pair(p), "value": 100 * z[0], "lo": 100 * z[1], "hi": 100 * z[2]} for p in R.PAIRS if p != "vit.raul|vit.yara" and (z := A["TUDO"]["pares"][p]["beijo"])[0] > 0], digits=0))
    ev = events(who)
    said = lambda rows: "".join(f"<p>{tag(k)} {e(t)}</p>" for k, t in rows)  # noqa: E731
    names = sorted({p for x in ev for p in x[4]})
    pick = lambda i, label, opts: f'<label>{label}<select id="{i}"><option value="">Todos</option>{"".join(f"<option value={json.dumps(str(v))}>{e(str(t))}</option>" for v, t in opts)}</select></label>'  # noqa: E731
    body = f"""<header class="hero"><div class="wide"><h1>Liberdade relacional</h1><p>VITS V0.4, experimental. O que muda em Porto da Lua quando ninguém tem par marcado.</p></div></header>
<main class="wide"><section><h2>Em resumo</h2>{said(F.SUMMARY)}<p class="small">{" ".join(f"{t[0].capitalize()}: {t[1]}." for t in LEVEL.values())}</p></section>
<section><h2>O que mudou no motor</h2>{tag("prog")}{table(["Peça", "Antes", "Agora"], [[e(x) for x in r] for r in F.PIECES])}</section>
<section><h2>Antes e depois</h2>{tag("obs")}<p>{n} vidas de {days} dias por versão, com as mesmas sementes. Entre parênteses, o intervalo de 95%.</p>{before}</section>
<section><h2>Quem se aproxima de quem</h2>{tag("obs")}<p>Percentual de vidas em que o par chegou ao beijo. Não há meta: é o que aconteceu.</p>{drawn}{pairs}</section>
<section><h2>O que cada peça faz</h2>{tag("obs")}<p>Diferença ao tirar uma peça da V0.4 completa, em {wide["arms"]["TUDO"]["vidas"]} vidas. Se o intervalo passa pelo zero, não dá para afirmar efeito.</p>{lost}</section>
<section><h2>Procure nas vidas</h2>{tag("obs")}<p>Tudo o que aconteceu nas quatro primeiras vidas, sem escolher as melhores.</p>
<div class="find">{pick("f-arm", "Versão", [(0, "V0.3.1"), (1, "V0.4")])}{pick("f-seed", "Vida", [(s, s) for s in sorted({x[1] for x in ev})])}{pick("f-who", "Pessoa", [(x, x) for x in names])}{pick("f-kind", "Acontecimento", [(k, t) for k, t in KIND.items()])}<label>Causa ou palavra<input id="f-word" type="search"></label></div><p id="f-n" aria-live="polite"></p><ol id="f-out"></ol><button type="button" id="f-more">Mostrar mais</button></section>
<section><h2>O que só Helen decide</h2>{tag("hip")}<ul>{"".join(f"<li>{e(x)}</li>" for x in F.DECISIONS)}</ul></section>
<section><h2>Limites</h2><ul>{"".join(f"<li>{e(x)}</li>" for x in F.LIMITS)}</ul></section></main>
<footer class="end"><div class="wide"><p class="small">Tudo aqui está desligado por padrão e fora do cânone. Os números descrevem este modelo, não pessoas.</p></div></footer>"""
    return shell("VITS V0.4: liberdade relacional", body, BASE + CSS, JS.replace("__DATA__", json.dumps(ev, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")), "Revisão experimental das relações de Porto da Lua: antes e depois.")


CSS = """
.hero h1{font-size:clamp(3rem,11vw,6rem)}.tag{margin-right:.4rem}.t-obs{color:#fbf6ea;background:#006b59;border-color:#006b59}.t-prog{color:#31508a}.t-hip{color:#7a4f00;border-style:dashed}td small{white-space:nowrap}
.find{display:flex;flex-wrap:wrap;gap:.8rem;margin:1rem 0}.find label{display:grid;gap:.2rem;font-size:.95rem}.find select,.find input{font:inherit;font-size:1rem;padding:.5rem;min-height:2.75rem;border:1.5px solid var(--ink);background:var(--paper);color:var(--ink);max-width:14rem}
#f-out{list-style:none;padding:0}#f-out li{padding:.55rem 0;border-top:1px solid #d8d2c0}#f-out b{font-weight:700;margin-right:.5rem}#f-more{font:inherit;font-weight:700;padding:.6rem 1rem;min-height:2.75rem;border:1.5px solid var(--ink);background:none;color:var(--ink);cursor:pointer}
"""
JS = """
const D=__DATA__,$=i=>document.getElementById(i),A=['V0.3.1','V0.4'],F=['arm','seed','who','kind','word'].map(k=>$('f-'+k));let n=40;
const show=()=>{const[a,s,p,k,t]=F.map(f=>f.value),q=t.trim().toLowerCase(),r=D.filter(x=>(a===''||x[0]==a)&&(s===''||x[1]==s)&&(p===''||x[4].includes(p))&&(k===''||x[3]===k)&&(!q||x[5].toLowerCase().includes(q)));
$('f-n').textContent=r.length+(r.length===1?' acontecimento':' acontecimentos');$('f-out').replaceChildren(...r.slice(0,n).map(x=>{const l=document.createElement('li'),b=document.createElement('b');b.textContent=A[x[0]]+', vida '+x[1]+', dia '+x[2];l.append(b,x[5]);return l}));$('f-more').hidden=r.length<=n};
F.forEach(f=>f.oninput=()=>{n=40;show()});$('f-more').onclick=()=>{n+=40;show()};show();
"""


def main() -> None:
    OUT.write_text(build_page(), encoding="utf8", newline="\n")
    print(OUT.name, f"{OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
