"""Writes the four reports for the author, in Brazilian Portuguese: python -m product.research.reports

Every figure comes from reports/v05/experiments.json. The reading of the figures is written by hand.
"""
from __future__ import annotations

import base64
import html
import json
from pathlib import Path

TOP = Path(__file__).parents[2]
OUT, ASSETS = TOP / "reports/v05", TOP / "product/assets"
DATA = json.loads((OUT / "experiments.json").read_text(encoding="utf8"))
CHECKS = json.loads((OUT / "checks.json").read_text(encoding="utf8"))
RUNS = {(r["name"], r["seed"]): r for r in DATA["runs"]}
SEEDS, WEEK = DATA["seeds"], dict(zip(DATA["seeds"], "ABC"))
VOTE, COLOR = ("Cooperativa", "Concessão", "Adiamento"), ("#1f6b63", "#802e46", "#b58a3c")
RESULT = {"Cooperative": "Cooperativa", "Private concession": "Concessão", "Postponement": "Adiamento"}
IDS = {"Eva": "eva", "Béatrice": "beatriz", "Ottavio": "otavio", "Iris": "iris", "Rodolfo": "raul", "Yvonne": "yara", "Tommaso": "tomas", "Inès": "ines", "David": "davi", "Nora": "noa", "Ada": "ada", "Niels": "nilo"}


def b64(p: Path) -> str:
    return base64.b64encode(p.read_bytes()).decode()


def face(name: str, mood: str = "calm", size: int = 96) -> str:
    return f'<img class="face" width="{size}" height="{size}" alt="{name}" src="data:image/svg+xml;base64,{b64(ASSETS / f"portraits/vit.{IDS[name]}.{mood}.svg")}">'


def shot(name: str, text: str, wide: bool = False) -> str:
    return f'<figure class="{"wide" if wide else "tall"}"><img alt="{html.escape(text)}" src="data:image/jpeg;base64,{b64(OUT / "screens" / (name + ".jpg"))}"><figcaption>{text}</figcaption></figure>'


def table(head, rows) -> str:
    return '<div class="scroll"><table><thead><tr>' + "".join(f"<th>{x}</th>" for x in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</tbody></table></div>"


def bar(votes) -> str:
    total, x, out = sum(votes), 0, ""
    for v, c in zip(votes, COLOR):
        w = 300 * v / total
        out += f'<rect x="{x:.1f}" width="{max(0, w - 2):.1f}" height="26" fill="{c}"/>' + (f'<text x="{x + w / 2 - 1:.1f}" y="18" text-anchor="middle" fill="#fff" font-size="14">{v}</text>' if v else "")
        x += w
    return f'<svg viewBox="0 0 300 26" role="img" aria-label="{", ".join(f"{n} {v}" for n, v in zip(VOTE, votes))}">{out}</svg>'


KEYS = '<p class="key">' + "".join(f'<span><i class="k{i}"></i>{n}</span>' for i, n in enumerate(VOTE)) + "</p>"


def votes(name: str) -> list[list]:
    return [[f"{WEEK[s]} · semente {s}", bar(list(RUNS[name, s]["votes"].values())), RESULT[RUNS[name, s]["result"]]] for s in SEEDS]


def pair(name: str, seed: int, a: str, b: str) -> dict:
    for p in RUNS[name, seed]["pairs"]:
        if (p["a"], p["b"]) == (a, b):
            return {"before": p["before"][0], "after": p["after"][0], "met": p["met"]}
        if (p["a"], p["b"]) == (b, a):
            return {"before": p["before"][1], "after": p["after"][1], "met": p["met"]}
    raise KeyError((a, b))


def n(x: float, signed: bool = False) -> str:
    return (f"{x:+.2f}" if signed else f"{x:.2f}").replace(".", ",").replace("-", "−")


def path(name: str, a: str, b: str, what: str, signed: bool = False) -> list[str]:
    return [f"{n(pair(name, s, a, b)['before'][what], signed)} → {n(pair(name, s, a, b)['after'][what], signed)}" for s in SEEDS]


STYLE = """:root{--ink:#213c42;--wine:#802e46;--gold:#a17b42;--line:#d9ccb3}*{box-sizing:border-box}body{margin:0;background:#f7f1e3;color:var(--ink);font:19px/1.55 Alegreya,Georgia,serif}main{max-width:820px;margin:auto;padding:0 20px 80px}header{background:#1b353c;color:#f8eed9;border-bottom:4px solid var(--gold);padding:56px 20px 44px;margin-bottom:40px}header>div{max-width:780px;margin:auto}h1,h2,h3{font-family:Abril,Georgia,serif;font-weight:400;line-height:1.15;text-wrap:balance}h1{font-size:clamp(38px,7vw,64px);margin:6px 0 14px}h2{font-size:34px;margin:56px 0 12px}h3{font-size:24px;margin:30px 0 6px}header p{font-size:21px;max-width:42em}p{margin:10px 0;text-wrap:pretty}a{color:var(--wine)}header a{color:#d9bd85}small,figcaption{font-size:16px;color:#5f5a50}.scroll{overflow-x:auto;margin:16px 0}table{border-collapse:collapse;width:100%;font-size:17px;font-variant-numeric:tabular-nums}th,td{text-align:left;vertical-align:top;padding:8px 14px 8px 0;border-bottom:1px solid var(--line)}th{color:var(--wine);font-weight:400}td svg{width:240px;max-width:100%;display:block}.face{float:left;margin:4px 20px 6px 0;border-radius:50%;border:2px solid var(--gold)}.person{clear:both;border-top:1px solid var(--line);padding-top:22px;margin-top:30px}.person h2{margin-top:0}.person:after{content:"";display:block;clear:both}.tag{display:inline-block;font-size:14px;padding:0 8px;border:1px solid;margin-right:8px;white-space:nowrap}.sim{color:#1f6b63}.orig{color:#8a6425}.prop{color:#3e5c8a}.read{color:#802e46}.box{background:#fffcf5;border:1px solid var(--line);border-top:3px solid var(--gold);padding:18px 22px;margin:24px 0}.shots{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:20px;margin:24px 0}figure{margin:0}figure img{width:100%;display:block;border:1px solid var(--line)}.tall img{max-height:520px;object-fit:cover;object-position:top}.wide{margin:24px 0}.wide img{max-height:620px;object-fit:cover;object-position:top}.key span{margin-right:18px;font-size:16px}.key i{display:inline-block;width:12px;height:12px;margin-right:6px}.k0{background:#1f6b63}.k1{background:#802e46}.k2{background:#b58a3c}code{font-size:16px;background:#ece2cc;padding:1px 5px;overflow-wrap:anywhere}li{margin:6px 0}blockquote{margin:16px 0;font-style:italic;border-left:3px solid var(--gold);padding-left:16px}@media print{header{background:none;color:inherit}}"""


def page(name: str, kicker: str, title: str, lead: str, body: str) -> None:
    font = "".join(f'@font-face{{font-family:{f};font-style:{s};src:url(data:font/woff2;base64,{b64(ASSETS / "fonts" / x)}) format("woff2")}}' for f, s, x in (("Alegreya", "normal", "alegreya-latin-400-normal.woff2"), ("Alegreya", "italic", "alegreya-latin-400-italic.woff2"), ("Abril", "normal", "abril-fatface-latin-400-normal.woff2")))
    text = f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{font}{STYLE}</style></head><body><header><div>{kicker}<h1>{title}</h1><p>{lead}</p></div></header><main>{body}</main></body></html>\n'
    (OUT / name).write_text(text, encoding="utf8", newline="\n")
    print(name, len(text) // 1024, "KB")


SIM, ORIG, PROP, READ = ('<span class="tag sim">Simulado</span>', '<span class="tag orig">História de origem</span>', '<span class="tag prop">Proposta</span>', '<span class="tag read">Leitura</span>')


# -- 1. the author's review -----------------------------------------------------------------------------------------
def authorial() -> None:
    father = path("autonomous", "Eva", "Rodolfo", "affection", True)
    niels, nora, tom_eva = path("autonomous", "Eva", "Niels", "attraction"), path("autonomous", "Nora", "Tommaso", "attraction"), path("autonomous", "Eva", "Tommaso", "attraction")
    marriage, umbrella, ada = path("autonomous", "Rodolfo", "Yvonne", "resentment"), path("autonomous", "Iris", "Rodolfo", "attraction"), path("autonomous", "Iris", "Ada", "attraction")
    cash = [RUNS["autonomous", s]["cash"]["de Valence"] for s in SEEDS]
    body = f"""
<div class="box"><p>{SIM}aconteceu em uma semana calculada pelo motor.</p><p>{ORIG}já estava escrito antes de o relógio começar.</p><p>{PROP}ideia ainda não construída ou não decidida.</p><p>{READ}interpretação minha, que você pode recusar.</p></div>
<p>As três semanas partem da mesma segunda-feira, com as mesmas pessoas e os mesmos segredos. Só o acaso muda. Ninguém jogou: os trinta viveram sozinhos. Chamo de A a semente 42, de B a 7 e de C a 2026.</p>

<section class="person">{face("Eva", "troubled")}<h2>Eva</h2>
<p>{ORIG}Ela quer que o pai a escute sem chamar o advogado.</p>
<p>{SIM}Na semana A, Rodolfo não apareceu no protesto e o megafone ficou no chão. Na B, o advogado a cumprimentou pelo nome completo e leu a cláusula para a calçada inteira. Eva saiu de casa no mesmo minuto e foi dormir com os Sorel. Na C, aconteceu o que ela pedia: Rodolfo desligou na cara do advogado e disse “Cláusula nove. Explique.”</p>
<p>{SIM}O afeto dela pelo pai foi de {father[0]} na A, {father[1]} na B e {father[2]} na C.</p>
<p>{READ}A semana em que o pai enfim escuta é uma das que a deixam mais longe dele. Uma hora depois da cena, Eva já o confrontava de novo. Vieram mais três brigas até domingo. Ser ouvida uma vez não pagou o que vinha de antes.</p>
<p>{SIM}Com Niels, a atração cresceu nas três: {niels[0]}, {niels[1]}, {niels[2]}. Na B e na C ela lhe pediu que tirasse dezoito segundos do filme. Ele tirou quarenta. Com Tommaso quase não se mexeu: {tom_eva[0]}, {tom_eva[1]}, {tom_eva[2]}. Nas três sextas ele apareceu com o balde de cola.</p></section>

<section class="person">{face("Béatrice", "troubled")}<h2>Béatrice</h2>
<p>{ORIG}A prata da mãe está na mesa de Rodolfo. Faltam vinte e três peças na gaveta.</p>
<p>{SIM}O jantar da prata aconteceu nas três semanas. Em duas, ela largou os talheres, comeu com as mãos e chamou aquilo de tradição de março. Léa adorou. Ottavio procurou a referência. Na C, pediu a prata de volta entre a sopa e o arroz, e Rodolfo deu o preço: um convite por mês.</p>
<p>{SIM}Ela terminou de pagar o telhado nas semanas A e C. Na A, na mesma madrugada, a casa não teve como pagar as contas do dia.</p>
<p>{SIM}Nenhum amor novo. Ninguém passou de 0,06 na atração dela. Com Eva, abri a oportunidade do leilão. Em duas sementes o convite nem surgiu. Na outra, as duas conferiram o catálogo juntas por cem minutos, e nenhuma guardou uma lembrança disso.</p>
<p>{READ}O motor não recusa Béatrice e Eva por falta de encontro apenas. Nas duas direções, a configuração atual diz que uma não sente atração pela outra. Se você quer essa porta aberta, é uma decisão de cânone, e não de probabilidade.</p></section>

<section class="person">{face("Ottavio", "troubled")}<h2>Ottavio</h2>
<p>{SIM}Terminou o brasão de madeira para a estação às 14h18 do domingo, na semana A, enquanto a cidade votava. Nas três semanas teve com Inès a conversa do chá frio: “Uma de Valence não faz isso.” Inès respondeu que uma acabara de fazer. Nas três terminou magoado.</p>
<p>{SIM}Não tomou nenhuma iniciativa romântica. A maior atração que sentiu por alguém foi 0,04. O motor só começa a procurar a partir de 0,30.</p>
<p>{READ}Ottavio não está sendo rejeitado. Ele não está vendo ninguém. Dedica à tradição e ao reconhecimento o tempo que os outros gastam com gente. Nas confidências, porém, está em toda parte: participou de dezesseis nas três semanas. Entre os sete que acompanhei, só Rodolfo teve mais.</p></section>

<section class="person">{face("Iris")}<h2>Iris</h2>
<p>{ORIG}Há uma lembrança reservada. O jogo diz que ela existe e não conta mais nada.</p>
<p>{SIM}Rodolfo apareceu na quarta com o guarda-chuva da mãe em todas as semanas. Em duas falou de metragem e caução. Na B, pendurou o guarda-chuva na cadeira dela e saiu na chuva de sapato italiano. Iris escreveu num receituário: “um guarda-chuva preto, cabo rachado, a devolver”. Ele assinou e pediu cópia.</p>
<p>{SIM}O interesse dele começa em 0,88. O dela foi {umbrella[0]}, {umbrella[1]} e {umbrella[2]}. Na C ela pediu espaço, e o pedido valeu.</p>
<p>{SIM}Com Ada a atração já era mútua: {ada[0]}, {ada[1]}, {ada[2]}. Só na B elas se encontraram o bastante: conversa na sexta, flerte no sábado. Nas outras duas estiveram juntas uma única vez.</p>
<p>{READ}O que separa Iris e Ada é agenda.</p></section>

<section class="person">{face("Rodolfo")}{face("Yvonne")}<h2>Rodolfo e Yvonne</h2>
<p>{SIM}O ressentimento de Rodolfo no casamento foi {marriage[0]}, {marriage[1]} e {marriage[2]}. Na A passaram a noite juntos na quinta e ela lhe deu um presente no domingo. Na C ele terminou mais longe dela.</p>
<p>{SIM}Nas semanas A e B, Yvonne levou a própria régua à sala de Yves. Falaram de milímetros por vinte minutos. Havia duas cadeiras e os dois ficaram de pé. Na A, na manhã seguinte, o relatório era público, e era isso que ela queria.</p>
<p>{READ}Três semanas não explicam por que a C foi pior. O que dá para ver é que o passado de Yvonne com Yves não esfriou o casamento em A nem em B.</p></section>

<section class="person">{face("Tommaso", "glad")}{face("Nora")}<h2>Tommaso e Nora</h2>
<p>{ORIG}Ele deve a ela o primeiro Vitcoin. Ela guarda o recibo.</p>
<p>{SIM}Na A flertaram na quinta e na sexta, e ele pagou no sábado. Na B ela leu o recibo em voz alta no mercado, com data, valor e assinatura. Uma hora depois ele lhe ofereceu a Fragata Dois, e ela pôs na mesa o recibo plastificado. Na C se beijaram na segunda, ele pagou na sexta, e mesmo assim ela terminou desconfiada e pediu espaço.</p>
<p>{SIM}A atração de Nora foi {nora[0]}, {nora[1]} e {nora[2]}.</p>
<p>{READ}Pagar não bastou. O dinheiro era a parte fácil da dívida.</p></section>

<section class="person">{face("Inès")}{face("David")}<h2>O que eu não esperava</h2>
<p>{SIM}<b>A arquivista e o sindicalista.</b> Inès de Valence e David Montel se aproximaram em duas das três semanas: um encontro na B, um beijo na C. Há um passado escrito entre os dois: um bilhete arquivado na letra D, uma ata corrigida a lápis. O passo foi do motor.</p>
<p>{SIM}<b>Eva decide a estação sem querer.</b> Repeti as três semanas com um jogador de mentira respondendo por ela ao acaso. Em duas, mudou quem ficou com a Estação Real. Ela tem um voto. O resto são conversas, brigas e horários que mudam ao redor dela.</p>
<p>{SIM}<b>O aluguel que ninguém vê.</b> No cenário do consórcio real, a casa de Valence recebe seis coroas por dia. O caixa quase não muda. O dinheiro vira jantar e parcela do telhado.</p></section>

<h2>O dinheiro apertou?</h2>
<p>{SIM}A casa de Valence começa a semana com {cash[0][0]:.0f} coroas e termina com {", ".join(f"{c[1]:.0f}" for c in cash[:2])} e {cash[2][1]:.0f}. A casa Varelli perde mais de cem por semana e ainda tem de sobra. As outras três ficam perto do equilíbrio. A pressão aparece nas contas atrasadas de Béatrice, no mau humor de Ottavio e em pouca coisa mais. Nos sete que acompanhei, não vi trabalho novo nem rompimento por dinheiro.</p>

<h2>A política nasceu sozinha?</h2>
<p>{SIM}Em parte. Sem nenhum cenário industrial, a cidade votou assim:</p>
{table(["Semana", "Votos", "Resultado"], votes("autonomous"))}{KEYS}
<p>{READ}A disputa é real: poucos votos decidem. Já a simpatia pelo Círculo Comunista, alta em todos os cenários industriais, vem do elenco. Pelos valores que você lhes deu, 14 dos 25 adultos já estão mais perto dele. A rede de amizades acrescenta alguns. Isso descreve Port-Lune e nenhum outro lugar.</p>

<h2>Da personalidade à decisão</h2>
<p>{SIM}As razões abaixo saíram do registro do motor na semana A.</p>
{table(["Quem", "O que fez", "O que mais pesou"], [["Eva", "Discutir com Rodolfo", "Ressentimento, depois independência"], ["Béatrice", "Pagar as contas", "Segurança, e o desejo de passar um dia sem fazer contas"], ["Ottavio", "Trabalhar no brasão", "Tradição"], ["Tommaso", "Falar com Nora", "Querer uma hora com ela, e que ela ria antes de cobrar"], ["Tommaso", "Negociar Vitcoin", "Gosto pelo risco, depois dinheiro"]])}

<h2>O que precisa de você</h2>
<ol>
<li><b>Quando caiu a monarquia?</b> O cânone diz há 41 anos. A abertura nova diz ontem à noite. Recomendo ontem: a edição inteira respira essa manhã. Exigiria rever as lembranças ligadas à primeira bandeira.</li>
<li><b>O filme de Niels.</b> A Bíblia diz que Eva hesita antes do protesto. O motor diz que ela chora no fim e pede para ir para casa. Recomendo o choro: torna o pedido de apagar mais íntimo.</li>
<li><b>Béatrice e Eva.</b> Deixar a porta fechada, como está, ou abrir uma amizade com memória própria. Recomendo começar pela amizade.</li>
<li><b>Ottavio pode amar?</b> Hoje nada o impede e nada o convida. Falta alguém que ele admire de perto.</li>
<li><b>Os arcos da Bíblia.</b> Hoje são perguntas que o jogo acompanha e não responde. Recomendo manter assim.</li>
<li><b>Os experimentos do Volume III.</b> {PROP}Véu, ala norte, jantares, filme e propriedade estão no arquivo do jogo como propostas. Recomendo construir primeiro a ala norte.</li>
</ol>"""
    page("VITS_V05_AUTHORIAL_REVIEW.html", "Para Helen · leitura de autora", "Três semanas em Port-Lune", "O que aconteceu com cada um quando ninguém estava olhando, o que se moveu entre eles e o que só você pode decidir.", body)


# -- 2. science -----------------------------------------------------------------------------------------------------
def scientific() -> None:
    def civic(name):
        rows = []
        for s in SEEDS:
            r = RUNS[name, s]
            h = r["civic"]["history"]
            rows.append([WEEK[s], "/".join(str(x) for x in r["votes"].values()), "/".join(map(str, h[-1]["counts"])), "/".join(map(str, h[-1]["authority"])), sum(d["strike"] for d in h), f"{r['civic']['output']:.0f}", f"{r['cash']['Montel'][1] - r['cash']['Montel'][0]:+.0f}".replace("-", "−")])
        return rows
    names = {"court": "Consórcio real", "private": "Expansão privada", "council": "Carta dos trabalhadores"}
    blocks = "".join(f"<h3>{t} · modelo {'de referência' if m == 'reference' else 'equilibrado'}</h3>" + table(["Semana", "Votos", "Simpatias", "Autoridade", "Dias parados", "Vendas", "Caixa Montel"], civic(f"{k}, {m}")) for k, t in names.items() for m in ("reference", "balanced"))
    same = [RUNS["auction", s]["digest"] == RUNS["autonomous", s]["digest"] or RUNS["auction", s]["people"] == RUNS["autonomous", s]["people"] for s in SEEDS]
    body = f"""
<div class="box"><p><b>Limite principal.</b> Três sementes por condição mostram o que pode acontecer. Não medem frequência, não estimam efeito e não validam teoria social.</p></div>
<h2>Como foi feito</h2>
<p>{len(DATA["runs"])} semanas completas, três sementes pareadas (42, 7 e 2026), {DATA["processes"]} processos, {DATA["seconds"]} segundos. Nenhum parâmetro foi ajustado depois de ver os resultados. Nas semanas híbridas, um sorteio com semente fixa respondeu no lugar do jogador. A contabilidade fechou em todas.</p>
<h2>Resultados por experimento</h2>
{table(["Código", "Pergunta", "Resultado"], [
 ["P01", "Eva sozinha", "Briga com o pai nas três semanas. Aproxima-se de Niels nas três."],
 ["P02", "Eva com um jogador ao acaso", "O resultado da estação mudou em duas de três sementes."],
 ["P03", "Oportunidade do leilão", f"Semana idêntica em {sum(same)} de 3 sementes. Na outra, um encontro sem lembrança."],
 ["P04", "Relações de Iris", "Rodolfo a procura sempre, sem reciprocidade. Ada e Iris só avançam quando se encontram."],
 ["P05", "Casamento Varelli", "Estável em duas, pior em uma."],
 ["P06", "Ottavio e Tommaso", "Ottavio não toma iniciativa. Tommaso toma várias, quase todas com Nora."],
 ["P07", "Quatro cenários industriais", "Ver as tabelas abaixo."],
 ["P08", "Mobilização e economia", "No modelo de referência, a greve começa e não termina mais. No equilibrado, vai e volta."],
 ["P09", "Salvar e continuar", "Futuro idêntico nas três sementes, conferido em cinco momentos."],
 ["P10", "Trocar de personagem", "As vidas ficam idênticas com ou sem trocas. Nenhum vazamento de lembrança ou evento privado."],
 ["P11", "Mesmo aluguel, outra assinatura", "Trocar o nome não mudou nenhum voto. Retirar o aluguel mudou a votação de uma semana em três."]])}
<h2>A linha de base</h2>{table(["Semana", "Votos", "Resultado"], votes("autonomous"))}{KEYS}
<p>Com um jogador ao acaso no lugar de Eva:</p>{table(["Semana", "Votos", "Resultado"], votes("hybrid"))}
<p>O 8 a 8 da semana C é empate, e a regra da cidade adia quando há empate.</p>
<h2>Os cenários industriais</h2>
<p>Votos: cooperativa, concessão, adiamento. Simpatias no domingo: Liga da Restauração, Liberais Industriais, Círculo Comunista, independentes. Autoridade aceita: tradicional, carismática, por regras. Valores em coroas.</p>{blocks}
<h2>O que é do modelo e o que é da cidade</h2>
<ul><li><b>Círculo Comunista alto.</b> Vem dos valores do elenco: 14 de 25 adultos. No cenário da carta, retirar a influência da rede baixa o domingo de 16, 13 e 15 para 13, 11 e 11.</li>
<li><b>Autoridade por regras.</b> O 18 de 25 do modelo de referência era artefato de escala. Comparando cada pessoa com a dispersão da cidade, fica perto de 9, 7 e 9.</li>
<li><b>Greve permanente.</b> Era consequência de um limiar fixo de três pessoas.</li>
<li><b>Carta imune à greve.</b> Era regra embutida. Sem ela, houve 4 dias parados em 21.</li>
<li><b>Persuasão.</b> Pesa pouco: 0,045 por dia contra um ruído de voto de 0,30. Em nove pares, os dois modelos deram a mesma votação em oito.</li></ul>
<h2>Não concluir</h2>
<ul><li>Que dinheiro pesa mais que nome. São três sementes e um único valor de aluguel.</li><li>Que uma classe vota de um jeito. Os valores são de cada pessoa, escritos para uma história.</li><li>Que Weber foi testado. Os três tipos de autoridade são usados como razões de um personagem para aceitar uma ordem.</li></ul>
<h2>Próximo passo</h2><p>Cem sementes para separar rede de convicção, e um protocolo próprio para a assinatura do aluguel. Os detalhes técnicos estão em <code>docs/v05/POLITICAL_MODEL_REVIEW.md</code>. Para repetir tudo: <code>python -m product.research.playable</code>.</p>"""
    page("VITS_V05_SCIENTIFIC_REPORT.html", "Experimentos EXP-P01 a P11", "O que três sementes mostram", "Resultados pequenos, pareados e reproduzíveis, com os vieses do próprio modelo à vista.", body)


# -- 3. gameplay ------------------------------------------------------------------------------------------------------
def gameplay() -> None:
    m = CHECKS["measure"]
    body = f"""
<p>Percorri o jogo inteiro em um navegador real, em tamanho de telefone e de computador. Nenhuma pessoa jogou ainda. A opinião que falta é a sua.</p>
<h2>A primeira manhã</h2>
<div class="shots">{shot("01-welcome-mobile", "A abertura")}{shot("02-character-selection-mobile", "As casas e seus brasões")}{shot("03-eva-life-mobile", "Segunda-feira, seis da manhã")}</div>
<h2>O que funciona</h2>
<ul><li><b>Cada gesto responde.</b> Toda ordem termina em uma frase: feito, a caminho, disse não, não foi encontrado, apareceu outra coisa.</li>
<li><b>O “não” tem motivo.</b> O que não é possível agora aparece com a explicação.</li>
<li><b>O mundo guarda segredo.</b> Você sabe o que a sua personagem sabe. Os sentimentos dos outros não saem do servidor.</li>
<li><b>A decisão pesa.</b> O tempo para. As escolhas mostram o que custam quando há um custo escrito, e sempre se pode deixar a pessoa decidir.</li></ul>
<div class="shots">{shot("08-player-decision-mobile", "Alguém espera uma resposta")}{shot("07-relationship-mobile", "Rodolfo, visto por Eva. O traço marca o começo")}{shot("05-iris-memories-mobile", "As lembranças de Iris")}</div>
<h2>As camadas da Bíblia</h2>
<ul><li>Epíteto, dossiê e pergunta em aberto de cada um dos trinta.</li><li>Brasão, lema e número de cada casa.</li><li>O resumo da semana junta o que aconteceu perto da pergunta e não a responde.</li><li>O arquivo, com os volumes de votos, dinheiro e ideias.</li><li>No Author Lab, a cédula com pesos móveis, calculada na hora para qualquer adulto.</li></ul>
<div class="shots">{shot("06-household-album-mobile", "O álbum de Valence")}{shot("10-gazette-mobile", "A Gazette separa fato de boato")}{shot("11-weekly-summary-mobile", "O fim da semana")}</div>
{shot("17-author-person-desktop", "Author Lab: razões, impulsos e a cédula", True)}
<h2>O que ainda incomoda</h2>
<ul><li><b>Frases repetidas.</b> Conversas comuns voltam com o mesmo texto depois de alguns dias. É o primeiro ponto a melhorar.</li>
<li><b>A segunda semana é mais quieta.</b> As 48 situações escritas pertencem à primeira.</li>
<li><b>Decisões pequenas demais.</b> Às vezes o jogo para o tempo para perguntar se Eva quer um lanche. Sugiro que só interrompa por pessoas, dinheiro, cidade e amor.</li>
<li><b>Muita gente cedo.</b> Trinta nomes são muitos. Comece por Eva ou Béatrice.</li></ul>
<h2>Como está de velocidade</h2>
{table(["O quê", "Medido neste computador"], [["Um passo de meia hora, já salvo", f"{m['api_ms']['advance 30 min, saved'] / 1000:.2f} s".replace(".", ",")], ["Um dia inteiro", f"{m['day_s']:.1f} s".replace(".", ",")], ["Uma semana inteira", f"{m['week_s']:.1f} s".replace(".", ",")], ["Abrir uma tela", f"{min(v for k, v in m['api_ms'].items() if k in ('relationships', 'gazette', 'republic', 'memories')):.0f} a {max(v for k, v in m['api_ms'].items() if k in ('relationships', 'gazette', 'republic', 'memories')):.0f} ms"], ["Código da página, comprimido", f"{m['interface_gzip_kb']:.0f} KB"], ["Imagem do porto", f"{m['harbour_kb']:.0f} KB"], ["Memória no pico", f"{m['peak_memory_mb']:.0f} MB"]])}
<h2>Não testado</h2><p>iPhone de verdade, Safari e leitor de tela. Os tamanhos de telefone foram emulados no Edge.</p>"""
    page("VITS_V05_GAMEPLAY_REVIEW.html", "Revisão do jogo", "Jogando a primeira semana", "O que já funciona, o que as camadas da Bíblia acrescentaram e o que ainda cansa.", body)


# -- 4. the prototype ---------------------------------------------------------------------------------------------------
def prototype() -> None:
    body = f"""
<p>A cidade de Port-Lune tem trinta pessoas, cinco casas e uma estação a decidir no domingo. O motor de pesquisa não foi alterado. Ao redor dele há agora um jogo em inglês, feito para o telefone, que salva a cada passo.</p>
{shot("09-republic-desktop", "A República no fim da semana", True)}
<h2>Jogar agora, neste computador</h2>
<p>Na pasta do projeto, rode <code>.venv\\Scripts\\python.exe -m product</code> e abra o endereço que aparecer. Sem uma chave configurada, ele cria uma e mostra no terminal.</p>
<h2>O que existe</h2>
{table(["Parte", "Situação"], [["Jogo para telefone e computador", "Pronto"], ["Três modos de viver, troca de personagem, semanas seguidas", "Pronto"], ["Cinco lugares para salvar, cópia diária, backup em arquivo", "Pronto"], ["Author Lab, com exportação", "Pronto"], ["Quatro cenários industriais, dois modelos políticos", "Pronto, opcional"], ["Camadas da Story Bible", "Prontas"], ["Publicação em Railway ou Render", "Preparada. Nada foi publicado"]])}
<h2>O que foi testado</h2>
{table(["Verificação", "Resultado"], CHECKS["tests"])}
<h2>O que não foi</h2>
<ul><li>A imagem Docker não foi construída: o serviço do Docker estava desligado. Um teste joga usando só os arquivos que ela recebe.</li><li>Nenhum iPhone real.</li><li>Nenhuma publicação.</li></ul>
<h2>Publicar</h2>
<p>Recomendo o Railway, pelo plano de 5 dólares por mês. O passo a passo está em <code>docs/v05/DEPLOY_RAILWAY.md</code>. O formato <code>railway.toml</code>, pedido na especificação, deixa de ser aceito pela Railway em 1º de janeiro de 2027. Incluí o formato novo e o caminho pelo painel, que dispensa os dois.</p>
<h2>Ler a seguir</h2>
<ul><li><a href="VITS_V05_AUTHORIAL_REVIEW.html">Três semanas em Port-Lune</a>, para decidir o cânone</li><li><a href="VITS_V05_GAMEPLAY_REVIEW.html">Jogando a primeira semana</a></li><li><a href="VITS_V05_SCIENTIFIC_REPORT.html">O que três sementes mostram</a></li></ul>"""
    page("VITS_V05_PLAYABLE_PROTOTYPE.html", "VITS · The First Republic · V0.5", "O primeiro protótipo jogável", "O que foi construído, como abrir e o que falta verificar.", body)


if __name__ == "__main__":
    authorial(), scientific(), gameplay(), prototype()
