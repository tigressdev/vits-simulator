"""VITS_V04_EVA_LAB.html: Eva's laboratory in one offline page. Whole lives, by rule and not by taste.

    python -m vits.experiments.eva_page

Reads the lives of ``eva_v04`` and the sentences of ``eva_findings``. Every life of the arm can be
opened, in the order of its seed.
"""
from __future__ import annotations

from html import escape as e

from ..compute.backend import ROOT
from ..simulation.scenario import build
from ..story.terms import RUNGS
from ..story.views import READ_PT
from . import eva_findings as F, eva_v04 as L
from .charts import chart, number
from .iris_page import CSS as BASE, table
from .pages import figure, shell
from .v04_page import ci, tag

OUT = ROOT / "VITS_V04_EVA_LAB.html"
ARM = "DOSSIE"
DAYS = 90
NUM = {"atracao_eva_beatriz": "Atração de Eva por Beatriz", "atracao_beatriz_eva": "Atração de Beatriz por Eva", "atracao_eva_otavio": "Atração de Eva por Otávio", "atracao_otavio_eva": "Atração de Otávio por Eva", "admiracao_beatriz": "Admiração por Beatriz", "admiracao_otavio": "Admiração por Otávio",
       "confianca_beatriz": "Confiança em Beatriz", "confianca_maxima": "Confiança em si que ficou, no melhor momento", "conversas_entre_os_dois": "Conversas entre Beatriz e Otávio", "atraidos_por_eva": "Pessoas atraídas por Eva", "atraidos_por_outra_pessoa": "Pessoas atraídas por alguém que não é Eva", "sessoes": "Vezes em que trabalhou no próprio projeto", "portas_aceitas": "Oportunidades aceitas por Eva", "portas_recusadas": "Oportunidades recusadas por Eva", "portas_na_cidade": "Oportunidades oferecidas a qualquer pessoa"}
SHOW = ("vinculo", "passo", "limite", "desistencia", "descoberta", "atracao", "releitura", "confianca", "porta", "sem_porta", "revisao", "achou", "soube", "convivio", "ausencia")


def say(ev: list, who: dict) -> str:
    _, k, p, cause, z = ev
    a, b = who.get(p[0], p[0]), who.get(p[1], p[1]) if len(p) > 1 else ""
    up = z.get("to", 0) if isinstance(z.get("to", 0), (int, float)) else 0
    if k == "atracao":
        return f"A atração de {a} por {b} {'subiu' if up > z['frm'] else 'caiu'} de {number(100 * z['frm'], 0)} para {number(100 * up, 0)}. Causa: {cause}."
    if k == "confianca":
        return f"A confiança de {a} em si {'subiu' if up > z['frm'] else 'caiu'} de {number(100 * z['frm'], 0)} para {number(100 * up, 0)}. Causa: {cause}."
    if k == "porta":
        return f"{b} ofereceu uma oportunidade a {a}, pelo trabalho em andamento ({z['project']}){', com uma condição' if z['strings'] else ''}. {a} {'aceitou' if z['accepted'] else 'recusou'}. O que mais pesou: {cause}."
    if k == "sem_porta":
        return f"O trabalho de {a} avançou ({z['project']}), e ninguém de fora se ofereceu."
    if k == "revisao":
        x, y = (number(100 * q, 0) for q in (z["frm"], up))
        return f"{a} passou a ver {b} de outro jeito: {cause}. {f'A admiração foi de {x} para {y}' if x != y else 'A admiração quase não mudou'}."
    if k == "passo" and "rung" in z:
        return f"{a} e {b} chegaram a: {RUNGS[z['rung']]}."
    if k == "convivio":
        return f"{cause}: {', '.join(who.get(x, x) for x in p)}."
    if k == "limite":
        return f"{cause}. Durante um tempo, {b} não propõe nada a {a}."
    if k == "desistencia":
        return f"{a} parou de procurar {b}. Causa: {cause}."
    if k == "ausencia":
        return f"{b} deixou de procurar, e {a} sentiu: {cause}."
    if k == "releitura":
        return f"{a} passou a lembrar de outro jeito uma cena com {b}: {cause}."
    if k == "descoberta":
        return f"{a} percebeu uma atração nova, por causa de {b}: {cause}."
    if k == "achou":
        return f"{a} encontrou um papel que não era para ela."
    if k == "soube":
        return f"{a} passou a {'saber' if z.get('level') == 'sabe' else 'desconfiar' if z.get('level') == 'suspeita' else 'acreditar'}: {cause}."
    return f"{a} e {b}: {cause}." if b else f"{a}: {cause}."


def gist(r: dict, who: dict) -> str:
    """What sets this life apart, by rule: whom she was with, what she accepted or refused, and how she ended with the two."""
    loves = list(dict.fromkeys(who[next(p for p in z[2] if p != L.EVA)] for z in r["events"] if z[1] == "vinculo" and L.EVA in z[2]))
    doors = [z[4]["accepted"] for z in r["events"] if z[1] == "porta" and z[2][0] == L.EVA]
    yes, no = sum(doors), len(doors) - sum(doors)
    end = r["shots"][-1][1]
    trust = lambda o: end[o][0][3]  # noqa: E731
    word = lambda x: "confia em" if x >= 0.40 else "desconfia de" if x <= -0.10 else "confia pouco em"  # noqa: E731
    offers = f"{yes} {'oportunidade aceita' if yes == 1 else 'oportunidades aceitas'} e {no} {'recusada' if no == 1 else 'recusadas'}" if doors else "nenhuma oportunidade"
    return f"{'com ' + ' e '.join(loves) if loves else 'sem vínculo amoroso'}; {offers}; {word(trust(L.BEA))} Beatriz e {word(trust(L.OTA))} Otávio"


def life(r: dict, who: dict, actions) -> str:
    x = [s[0] for s in r["shots"]]
    pct = lambda o, i, back=False: [100 * z for z in L._path(r, o, i, back)]  # noqa: E731
    figs = "".join(figure(chart("lines", title=f"Eva e {who[o]}, de 0 a 100", x=x, series=[{"label": "admiração dela", "y": pct(o, 2)}, {"label": "confiança dela", "y": pct(o, 3)}, {"label": "atração dela", "y": pct(o, 0)}, {"label": f"atração de {who[o]}", "y": pct(o, 0, True)}], digits=0, ceiling=100)) for o in L.TWO)
    figs += figure(chart("lines", title="Eva e o que é dela, de 0 a 100", x=[z[0] for z in r["worth"]], series=[{"label": "confiança que ficou", "y": [100 * z[1] for z in r["worth"]]}, {"label": "projeto atual", "y": [100 * z[2] for z in r["worth"]]}], digits=0, floor=0, ceiling=100))
    ev = [z for z in r["events"] if z[1] in SHOW]
    main = [z for z in ev if z[1] not in ("convivio", "ausencia")] or ev
    li = lambda rows: "".join(f"<li><span>dia {z[0]}</span><div>{e(say(z, who))}</div></li>" for z in rows)  # noqa: E731
    both = []
    for o in r["memories"]:
        mine, theirs = r["memories"][o]
        other = {m["deed"]: m for m in theirs if m["deed"]}
        for m in mine:
            t = other.get(m["deed"]) if m["deed"] else None
            if t:
                both.append((-max(m["imp"], t["imp"]), m["d"], o, m, t))
    side = lambda n, m: f"<div><h4>{n}</h4><p>{e(m['text'])}</p><small>leu como {e(READ_PT.get(m['read'], 'o que aconteceu'))}; hoje a lembrança tem {number(100 * m['sal'], 0)} de 100 de força</small></div>"  # noqa: E731
    mem = "".join(f'<div class="six">{side("Eva, dia " + str(d), m)}{side(who[o], t)}</div>' for _, d, o, m, t in sorted(both, key=lambda z: z[:2])[:3]) or "<p>Nenhuma cena desta vida ficou na lembrança das duas pessoas.</p>"
    rows = []
    for k, c in sorted(r["why"].items(), key=lambda z: -z[1]["n"])[:8]:
        act, _, o = k.partition(">")
        top = sorted(c["why"].items(), key=lambda z: -z[1])[:3]
        rows.append([e(actions[act].label.replace("{alvo}", who.get(o, "")).split("{")[0].strip()), str(c["n"]), e("; ".join(z for z, _ in top))])
    names = gist(r, who)
    return (f'<article class="life" data-life="{r["seed"]}"><h3>Vida {r["seed"]}</h3><p>{e(names[0].upper() + names[1:])}.</p><div class="pics">{figs}</div><h4>O que marcou</h4><ol class="log">{li(main[:18])}</ol>'
            f'{f"<details><summary>Mais {len(ev) - len(main[:18])} acontecimentos</summary><ol class=log>{li([z for z in ev if z not in main[:18]])}</ol></details>" if len(ev) > len(main[:18]) else ""}'
            f"<h4>A mesma hora, duas lembranças</h4>{mem}<h4>O que ela escolheu, e o que mais pesou</h4>{table(['Escolha', 'Vezes', 'Motivos mais fortes'], rows)}</article>")


def build_page(data: dict) -> str:
    w = build(0, "deep", f"v03:{L.ARMS[ARM]}", trace=0)
    who = {v.id: v.name for v in w.vits.values()}
    lives, A = L.load(ARM), data["arms"]
    order = sorted(lives)
    pct = lambda x: ci([100 * z for z in x[:3]], 0)  # noqa: E731
    arms = [k for k in L.LABEL if k in A]
    tests = table(["Pergunta", *(e(L.LABEL[k]) for k in arms)], [[f"<b>{e(q)}</b>", *(pct(A[k]["tests"][t]) for k in arms)] for t, q in L.QUESTIONS.items()])
    nums = table(["Medida, por vida", *(e(L.LABEL[k]) for k in arms)], [[e(n), *(ci(A[k]["numbers"][z]) for k in arms)] for z, n in NUM.items()])
    roads = figure(chart("bars", title=f"Caminhos em {len(lives)} vidas (uma vida pode estar em mais de um)", rows=[{"label": L.ROADS[k], "value": n} for k, n in A[ARM]["roads"].items()], digits=0))
    said = lambda rows: "".join(f"<p>{tag(k)} {e(t)}</p>" for k, t in rows)  # noqa: E731
    pick = "".join(f'<option value="{s}">Vida {s}: {e(gist(lives[s], who))}</option>' for s in order)
    body = f"""<header class="hero"><div class="wide"><h1>Eva, muitas vidas</h1><p class="lead">A mesma pessoa, os mesmos primeiros dias, {len(lives)} vidas de {DAYS} dias. O que muda quando ela é ouvida, desejada, contrariada ou ignorada.</p></div></header>
<main class="wide"><section><h2>Em resumo</h2>{said(F.SUMMARY)}</section>
<section><h2>O que aconteceu, e com que frequência</h2>{tag("obs")}<p>Em que parte das vidas cada situação aconteceu, em %, com o intervalo de 95%. Nenhuma tinha meta.</p>{tests}{roads}</section>
<section><h2>Abra uma vida</h2>{tag("obs")}<p>Todas as vidas desta versão estão na lista, em ordem de semente. Ninguém escolheu as mais bonitas.</p><label class="pick">Vida<select id="pick">{pick}</select></label>{"".join(life(lives[s], who, w.content.actions) for s in order)}</section>
<section><h2>O que muda de versão para versão</h2>{tag("obs")}{nums}</section>
<section><h2>Como funciona</h2>{said(F.HOW)}</section>
<section><h2>O que só Helen decide</h2>{tag("hip")}<ul>{"".join(f"<li>{e(x)}</li>" for x in F.DECISIONS)}</ul></section>
<section><h2>Limites</h2><ul>{"".join(f"<li>{e(x)}</li>" for x in F.LIMITS)}</ul></section></main>
<footer class="end"><div class="wide"><p class="small">Laboratório, fora do cânone. As ocasiões com Beatriz e Otávio e o lote da rua da gráfica existem só aqui.</p></div></footer>"""
    return shell("Eva, muitas vidas", body, BASE + CSS, JS, "Laboratório de Eva Varela na V0.4 do VITS.")


CSS = """
.tag{margin-right:.4rem}.t-obs{color:#fbf6ea;background:#006b59;border-color:#006b59}.t-prog{color:#31508a}.t-hip{color:#7a4f00;border-style:dashed}td small{white-space:nowrap}
.pick{display:grid;gap:.3rem;max-width:40rem;margin:1rem 0 2rem}.pick select{font:inherit;font-size:1rem;padding:.6rem;min-height:2.75rem;width:100%;border:1.5px solid var(--ink);background:var(--paper);color:var(--ink)}
.js .life{display:none}.js .life.on{display:block}.pics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,21rem),1fr));gap:1rem 2rem}.life h4{margin-top:2rem}.log li{grid-template-columns:4.6rem 1fr}
"""
JS = """
document.documentElement.classList.add('js');const s=document.getElementById('pick'),go=()=>document.querySelectorAll('.life').forEach(a=>a.classList.toggle('on',a.dataset.life===s.value));s.onchange=go;go();
"""


def main() -> None:
    data = L.collect(ROOT / "reports" / "v04" / "EVA_LAB_RESULTS.json")
    OUT.write_text(build_page(data), encoding="utf8", newline="\n")
    print(OUT.name, f"{OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
