"""Builds VITS_CRONICAS_DE_PORTO_DA_LUA_V03.html from the canon, the chosen runs and the literary accounts.

Three voices, always told apart on the page: what the author approved, what the engine recorded,
and editorial prose. Prose lives in ``stories/v03/narrative_samples/<letter>.md``; every [number]
in it must be an entry of the run it names, or the page is not built.

    python -m vits.experiments.chronicles
"""
from __future__ import annotations

import json
import re
from collections import Counter
from functools import lru_cache
from html import escape as e

from ..compute.backend import ROOT
from ..simulation.scenario import build
from ..story import measures, narrator, overlay, secrets, terms as T, trajectories as tr
from . import pages, pick, romance_study as Q
from .charts import HUES, REST, chart, number

OUT = ROOT / "VITS_CRONICAS_DE_PORTO_DA_LUA_V03.html"
STORIES = ROOT / "stories" / "v03"
ORDER = "ABCDEFGHIJKLM"
WAY = {"frequente": "A mais frequente", "incomum": "Incomum, mas coerente", "transformacao": "A que mais transformou"}
SHOWN = (("love", "amor"), ("trust", "confiança"), ("attraction", "atração"), ("attachment", "apego"), ("commitment", "compromisso"), ("hope", "esperança"), ("resentment", "mágoa"))
FEELS = {**dict(SHOWN), "affection": "carinho", "admiration": "admiração", "respect": "respeito", "novelty": "novidade", "desire": "desejo", "jealousy": "ciúme", "scar": "cicatriz", "satisfaction": "satisfação", "fear_of_loss": "medo de perder"}
HOUSE_OF = {"casa.valenca": "Valença", "casa.varela": "Varela", "casa.monteiro": "Monteiro", "casa.salles": "Salles", "casa.prado": "Prado"}
RUNG = {0: "nada dito", 1: "um percebeu o outro", 2: "conversa pessoal", 3: "flerte", 4: "encontros", 5: "um beijo", 6: "intimidade", 7: "às claras"}


@lru_cache(maxsize=1)
def world():
    return build(0, "deep", "v03", trace=0)


def name(vid: str) -> str:
    return world().vits[vid].name if vid in world().vits else Q.NAME.get(vid, vid.split(".")[-1].capitalize())


def people(ids) -> str:
    ids = [name(x) for x in ids]
    return ids[0] if len(ids) == 1 else ", ".join(ids[:-1]) + " e " + ids[-1] if ids else ""


def years(y: float) -> str:
    return "menos de um ano antes" if y < 1 else f"{number(y, 0)} anos antes" if y >= 1.5 else "um ano antes"


def day_word(d: float) -> str:
    return f"dia {int(d) + 1}"


def data(folder: str, stem: str) -> dict | None:
    p = STORIES / folder / f"{stem}.json"
    return json.loads(p.read_text(encoding="utf8")) if p.exists() else None


# -- literary accounts ---------------------------------------------------------------------------------------------------
def account(sid: str) -> dict | None:
    """Reads the prose of a storyline and checks that each cited entry exists in the run it says it tells."""
    p = STORIES / "narrative_samples" / f"{sid}.md"
    if not p.exists():
        return None
    head, _, text = p.read_text(encoding="utf8").partition("\n---\n")
    meta = {k.strip(): v.strip() for k, v in (x.split(":", 1) for x in head.strip().splitlines())}
    run = data("representative_trajectories", f"{sid}_{meta['run']}")
    if run is None:
        raise SystemExit(f"{p.name}: a trajetória {meta['run']} não existe")
    have = {x["id"] for x in run["events"]}
    cited = [int(x) for x in re.findall(r"\[(\d+)\]", text)]
    wrong = [x for x in cited if x not in have]
    if wrong or not cited:
        raise SystemExit(f"{p.name}: cita registros que não estão na trajetória {meta['run']}: {wrong or 'nenhum citado'}")
    return {"title": meta["title"], "run": run, "way": meta["run"], "text": text, "cited": sorted(set(cited)), "words": len(text.split())}


# -- small pieces ----------------------------------------------------------------------------------------------------------
def option_label(sid: str, stage: str, choice: str) -> str:
    c = overlay.compose(tuple(overlay.catalogue()) if False else ())
    for content in (c, *_branch_contents()):
        seed = content.seeds.get(sid)
        if seed:
            s = next((s for s in seed["stage"] if s["id"] == stage), None)
            for o in (s or {}).get("option", (s or {}).get("options", ())):
                if o["id"] == choice:
                    return o.get("label", choice)
    return choice


@lru_cache(maxsize=1)
def _branch_contents():
    return tuple(overlay.compose((b,)) for b in overlay.catalogue() if not overlay.catalogue()[b].get("requires"))


def ending_words(end) -> str:
    out = []
    for x in end:
        if len(x) == 4:
            pair, kind, climate, band = x
            who = Q.label(pair)
            if not kind:
                out.append(f"{who}: nada entre os dois")
            elif kind == "passado":
                out.append(f"{who}: continua no passado")
            else:
                step = {"nada": "só conversa", "aproximação": "encontros sem beijo", "envolvimento": "envolvidos, sem nome", "às claras": "às claras"}[band]
                out.append(f"{who}: {T.TIE_PT[kind].lower()}, {T.CLIMATE_PT[climate].lower()}" + (f", {step}" if kind == "aproximacao" else ""))
        else:
            out.append(f"“{option_label(*x)}”")
    return "; ".join(out) if out else "nenhuma decisão tomada"


def timeline(run: dict) -> str:
    out, last, names_ = [], None, {v.name for v in world().vits.values()}
    for x in run["events"]:
        d = day_word(x["day"])
        more = f'<span class="often">aconteceu {x["times"]} vezes no período</span>' if x.get("times", 1) > 2 else ""
        why = f'<span class="why">Pesou na escolha: {e(", ".join(w[0].lower() + w[1:] for w in x["why"]))}.</span>' if x.get("why") else ""
        why += f'<span class="why">Como soube: {e(x["cause"][0].lower() + x["cause"][1:] if not x["cause"].split()[0] in names_ else x["cause"])}.</span>' if x["kind"] == "soube" and x.get("cause") else ""
        choice = f'<span class="choice">{e(name(x["by"]))} escolheu: {e(x["choice"])}.</span> ' if x.get("choice") and x.get("by") else ""
        out.append(f'<li id="r{run["storyline"]}{run["way"][0]}{x["id"]}"><b>{d if d != last else ""}</b><div>{e(x["text"])} {choice}{why}{more}<i>{x["id"]}</i></div></li>')
        last = d
    return f'<ol class="log">{"".join(out)}</ol>'


def changes(run: dict) -> list[str]:
    """What moved most inside each pair, from the first minute to the last."""
    out = []
    for k, last in run["final"].items():
        first = run["initial"][k]
        a, b = k.split("|")
        moved = sorted(((abs(last[s][Q.IX[d]] - first[s][Q.IX[d]]), who, to, d, first[s][Q.IX[d]], last[s][Q.IX[d]]) for s, who, to in (("ab", a, b), ("ba", b, a)) for d in FEELS if d not in ("love", "desire", "novelty")), reverse=True)[:3]
        out += [f"{FEELS[d].capitalize()} de {name(who)} por {name(to)}: de {number(x)} para {number(y)}." for z, who, to, d, x, y in moved if z >= 0.08]
    return out


def evolution(run: dict) -> str:
    k = next(iter(run["evolution"]))
    rows = run["evolution"][k]
    a, b = k.split("|")
    if len(rows) < 3:
        return ""
    x = [r[0] for r in rows]
    return pages.figure(chart("lines", title=f"{name(a)} e {name(b)}: amor e confiança, de cada lado", x=x, floor=min(0, *(r[i] for r in rows for i in (1, 2, 5, 6))), ceiling=1, digits=2, series=[
        {"label": f"Amor de {name(a)}", "y": [r[1] for r in rows], "hue": HUES[1]}, {"label": f"Amor de {name(b)}", "y": [r[5] for r in rows], "hue": HUES[0]},
        {"label": f"Confiança de {name(a)}", "y": [r[2] for r in rows], "hue": HUES[3]}, {"label": f"Confiança de {name(b)}", "y": [r[6] for r in rows], "hue": HUES[2]}]))


def state(run: dict) -> str:
    out = []
    for k, p in run["final"].items():
        if p.get("kind"):
            out.append(f"{Q.label(k)}: {T.TIE_PT[p['kind']].lower()}, {T.CLIMATE_PT[p['climate']].lower()}" + (f"; até aqui, {RUNG[p['rung']]}" if p["kind"] in ("aproximacao", "caso") else ""))
    return ". ".join(out) + "." if out else "Nenhuma relação amorosa entre as pessoas desta história."


def beliefs(run: dict) -> list[str]:
    level = {"sabe": "sabe", "acredita": "acredita", "suspeita": "desconfia", "ouviu": "ouviu dizer"}
    out = []
    line = set(tr.line_of(run["storyline"])["people"])
    near = lambda m: -len(line & set(secrets.fact(world(), m["fact"])["involved_characters"])) if m["fact"] in world().content.story.facts else 0
    for m in sorted(run["minds"], key=lambda m: (near(m), -m["p"])):
        if m["how"] in ("viveu", "origem", "publico"):
            continue
        out.append(f"{name(m['who'])} {level.get(m['level'], m['level'])}: “{m['says']}”" + ("" if m["true"] else " Não é verdade."))
    return out[:7]


def life(run: dict) -> str:
    b = overlay.parse(run["scenario"])
    scenario = Q.branch_title("+".join(b) or "base")
    facts = f'<dl class="facts"><div><dt>Cenário</dt><dd>{e(scenario)} <code>{e(run["scenario"])}</code></dd></div><div><dt>Semente</dt><dd>{run["seed"]}</dd></div><div><dt>Modo</dt><dd>{run["mode"].capitalize()}</dd></div><div><dt>Horizonte</dt><dd>{run["days"]} dias</dd></div><div><dt>Por que esta</dt><dd>{e(run["chosen"][0].upper() + run["chosen"][1:])}.</dd></div></dl>'
    ch, be = changes(run), beliefs(run)
    after = f'<h4>Como termina</h4><p>{e(state(run))}</p>'
    after += ("<h4>O que mudou por dentro</h4><ul>" + "".join(f"<li>{e(x)}</li>" for x in ch) + "</ul>") if ch else ""
    after += ("<h4>Em que cada um acredita</h4><ul>" + "".join(f"<li>{e(x)}</li>" for x in be) + "</ul>") if be else ""
    after += ("<h4>O que fica em aberto</h4><ul>" + "".join(f"<li>{e(x)}</li>" for x in run["open"]) + "</ul>") if run["open"] else ""
    return f'<details class="life" name="vida-{run["storyline"]}"><summary><b>{WAY[run["way"]]}</b><span>{e(state(run))}</span></summary>{facts}{timeline(run)}<div class="after"><div>{after}</div>{evolution(run)}</div></details>'


def fork(sid: str) -> str:
    f = data("counterfactuals", sid)
    if not f:
        return ""
    where = f["first_here"]
    head = f'<p>As duas cidades têm a mesma semente ({f["seed"]}) e os mesmos sorteios. A única diferença é a hipótese.</p>'
    if where:
        sides = "".join(f'<div><h4>{e(t)}</h4><p>{e(x["text"]) if x else "Nada, naquele momento."}</p><ul>' + "".join(f'<li><b>{day_word(y["day"])}</b> {e(y["text"])}</li>' for y in w["events"][:7]) + f'</ul><p class="soft">{e(state({"final": w["final"]}))}</p></div>' for t, x, w in zip(f["titles"], (where["a"], where["b"]), f["worlds"]))
        head += f'<p><b>As duas histórias se separam no {day_word(where["day"])}.</b> É o primeiro acontecimento visível entre essas pessoas que não é igual nos dois lados.</p><div class="fork">{sides}</div>'
    else:
        head += "<p>Em 45 dias, nenhum acontecimento visível entre essas pessoas foi diferente.</p>"
    return f'<h3>E se: {e(f["titles"][1])}</h3>{head}'


def others(sid: str) -> str:
    """How the neutral city ended this storyline over all seeds, and what each hypothesis usually gives."""
    who = tr.line_of(sid)["people"]
    base = Q.runs("base").values()
    out = ""
    if base:
        c = Counter(pick.ending(r, sid, who) for r in base)
        rows = "".join(f"<li><b>{n} de {len(base)}</b> {e(ending_words(k))}</li>" for k, n in c.most_common(5))
        rest = len(c) - 5
        out += f'<h3>Outros finais</h3><p>Como o cenário neutro deixou esta história no dia 60, em {len(base)} vidas:</p><ul class="ends">{rows}</ul>' + (f'<p class="soft">Houve mais {rest} {"final" if rest == 1 else "finais"} menos comuns.</p>' if rest > 0 else "")
    rows = []
    for b, x in overlay.catalogue().items():
        if x["line"] != sid:
            continue
        got = Q.runs(b)
        usual = ""
        if got:
            c = Counter(pick.ending(r, sid, who) for r in got.values()).most_common(1)[0]
            usual = f'<p class="soft">Mais comum em {len(got)} vidas: {e(ending_words(c[0]))} ({c[1]}).</p>'
        rows.append(f'<li><b>{e(x["title"])}</b> <code>{b}</code><p>{e(x["question"])}</p>{usual}</li>')
    return out + (f'<h3>Hipóteses em teste</h3><p>Nenhuma foi promovida a verdade. Quem decide é Helen.</p><ul class="branches">{"".join(rows)}</ul>' if rows else "")


def opening(sid: str) -> str:
    w, out = world(), []
    dims = [(Q.IX[k], n) for k, n in SHOWN]
    for a, b in tr.LINES[sid][0]:
        if a in w.vits and b in w.vits and (T.pair(a, b) in w.story["tie"] or f"{a}>{b}" in w.story["bond"]):
            c = measures.couple(w, a, b)
            out.append(f"<figure>{pages.bond((name(a), name(b)), c['ab'], c['ba'], dims)}</figure>")
    return f'<h3>Na primeira manhã</h3><p>O que cada um sente pelo outro antes de o jogo começar, de 0 a 1. Os lados quase nunca são iguais.</p><div class="figures">{"".join(out)}</div>' if out else ""


def before(sid: str) -> str:
    ev = [x for x in overlay.gather(overlay.sources()[0], "event") if x.get("line") == sid and x["_file"].startswith("historical")]
    if not ev:
        return ""
    rows = "".join(f'<li><b>{years(x["years"])}</b><div><strong>{e(x["title"])}.</strong> {e(x["text"])}{"" if x["status"] in ("original", "approved") else " <em>(hipótese)</em>"}</div></li>' for x in sorted(ev, key=lambda x: -x["years"]))
    return f'<h3>Antes do jogo</h3><ol class="before">{rows}</ol>'


def chapter(sid: str) -> str:
    s = tr.line_of(sid)
    a = account(sid)
    tale = ""
    if a:
        run = a["run"]
        marks = {x: f'r{sid}{a["way"][0]}{x}' for x in a["cited"]}
        tale = (f'<div class="tale"><h3>{e(a["title"])}</h3>{pages.prose(a["text"], marks)}<p class="proof">Prosa editorial, escrita depois da simulação sobre a vida “{WAY[a["way"]].lower()}” (semente {run["seed"]}, <code>{e(run["scenario"])}</code>). '
                f'Cada número leva ao registro do motor que sustenta a frase. Gestos e falas sem número são da narração.</p></div>')
    lives = [data("representative_trajectories", f"{sid}_{w}") for w in WAY]
    lives = "".join(life(r) for r in lives if r)
    return (f'<section class="chapter" id="linha-{sid}"><div class="wide"><header><p class="letter" aria-hidden="true">{sid}</p><div><h2>{e(s["title"])}</h2><p class="lead">{e(s["premise"])}</p><p class="soft">{e(people(s["people"]))}. O objeto que volta: {e(s["motif"])}.</p></div></header>'
            f'<div class="canon"><div><h4>O que é certo</h4><p>{e(s["approved"])}</p></div><div><h4>O que ninguém decidiu</h4><p>{e(s["open"])}</p></div></div>'
            f'{before(sid)}{opening(sid)}{tale}<h3>Três vidas</h3><p>A regra escolheu as três pelos números, antes de qualquer leitura. O texto abaixo é do motor.</p>{lives}{fork(sid)}{others(sid)}</div></section>')


# -- the city --------------------------------------------------------------------------------------------------------------------
def household() -> list[dict]:
    c = world().content
    houses = c.houses if isinstance(c.houses, dict) else {h["id"]: h for h in c.houses}
    out = []
    for hid, n in HOUSE_OF.items():
        h = houses[hid]
        out.append({**h, "id": hid, "hue": pages.HOUSE[hid.split(".")[1]], "people": [(k, v["name"]) for k, v in c.vits.items() if v.get("house") == hid]})
    return out


def person(vid: str) -> str:
    c, w = world().content.vits[vid], world()
    know = []
    for fid, k in sorted(w.story["know"].get(vid, {}).items()):
        f = secrets.fact(w, fid)
        if not f.get("publicly_known") and k["p"] >= 0.12:
            know.append(f"{'Sabe' if secrets.level(k) == 'sabe' else 'Desconfia'}: {f['title']}.")
    loves = [x for x in overlay.gather(overlay.sources()[0], "event") if vid in x["who"] and x["_file"].startswith("historical") and x["status"] in ("original", "approved")]
    past = "".join(f"<li>{e(x['title'])}, {years(x['years'])}.</li>" for x in sorted(loves, key=lambda x: -x["years"])[:6])
    return (f'<article class="person" id="{vid}"><h4>{e(c["name"])}<small>{c["age"]} anos, {e(c["role"])}</small></h4><p class="voice">“{e(c["voice"])}”</p><p>{e(c["bio"])}</p><p><b>Contradição.</b> {e(c["contradiction"])}</p>'
            f'<p class="only"><b>Só quem lê sabe.</b> {e(c["secret"])}</p>' + (f"<details><summary>O que viveu e o que sabe no primeiro dia</summary>" + (f"<ul>{past}</ul>" if past else "") + ("<ul>" + "".join(f"<li>{e(x)}</li>" for x in know) + "</ul>" if know else "") + "</details>" if past or know else "") + "</article>")


def families() -> str:
    out = []
    for h in household():
        out.append(f'<section class="house" id="{h["id"]}" style="--house:{h["hue"]}"><div class="wide"><h2>{e(h["name"])}</h2><p class="lead">{e(h["title"])}.</p><p>{e(h["biography"])}</p><p><b>Em público.</b> {e(h["public_history"])}</p><p class="only"><b>Em casa.</b> {e(h["private_secret"])}</p><div class="people">{"".join(person(v) for v, _ in h["people"])}</div></div></section>')
    return "".join(out)


def trees() -> str:
    c = world().content.vits
    hue = {k: pages.HOUSE.get((v.get("house") or "").split(".")[-1], pages.SOFT) for k, v in c.items()}
    def p(vid, note=""):
        return {"id": vid, "name": c[vid]["name"], "note": note or f'{c[vid]["age"]} anos', "hue": hue[vid]}
    kin = {k: [x for x in v.get("parents", ()) if x in c] for k, v in c.items()}
    out = []
    for title, rows, secret in (("Valença", [["vit.amalia"], ["vit.otavio", "vit.beatriz"], ["vit.ines", "vit.tomas", "vit.lia"]], ()),
                                ("Varela, Prado e um segredo", [["vit.raul", "vit.yara", "vit.teo"], ["vit.eva", "vit.caue", "vit.noa", "vit.gael"], ["vit.sol", "vit.lua"]], (("vit.gael", "vit.sol"),)),
                                ("Prado", [["vit.teo"], ["vit.bia", "vit.gael"], ["vit.iris", "vit.luca", "vit.lua"]], ()),
                                ("Monteiro", [["vit.lidia"], ["vit.rosa", "vit.vera"], ["vit.davi", "vit.nina", "vit.bento"]], ()), ("Salles", [["vit.celia"], ["vit.ivo", "vit.marta", "vit.ada"], ["vit.nilo", "vit.malu"]], ())):
        have = [x for r in rows for x in r]
        links = [(tuple(q for q in kin[x] if q in have), x, False) for x in have if any(q in have for q in kin[x])] + [((a,), b, True) for a, b in secret]
        out.append(f'<figure class="tree"><figcaption>{title}</figcaption><div class="scroll">{pages.tree([[p(x) for x in r] for r in rows], links, f"Árvore: {title}")}</div></figure>')
    return ('<section id="arvores"><div class="wide"><h2>Quem é de quem</h2><p>Linha cheia: parentesco que a cidade conhece. Linha tracejada: parentesco que só o leitor e poucos moradores conhecem. As duas valem do mesmo modo para a regra que impede romance entre parentes.</p>'
            f'<div class="trees">{"".join(out)}</div></div></section>')


def romantic_map() -> str:
    w = world()
    ids = [v for v in ("vit.amalia", "vit.otavio", "vit.vera", "vit.ines", "vit.davi", "vit.tomas", "vit.noa", "vit.gael", "vit.nina", "vit.caue", "vit.luca", "vit.nilo", "vit.eva", "vit.ada", "vit.iris", "vit.raul", "vit.yara", "vit.ivo", "vit.marta", "vit.teo")]
    kinds = {T.MARRIAGE: HUES[0], T.PAST: REST, T.COURTSHIP: HUES[1], T.DATING: HUES[1], T.AFFAIR: HUES[4]}
    links = []
    for key, t in sorted(w.story["tie"].items()):
        a, b = key.split("|")
        if a in ids and b in ids:
            c = measures.couple(w, a, b)
            for x, y, s in ((a, b, "ab"), (b, a, "ba")):
                z = c[s][Q.IX["attraction"]]
                if z >= 0.12:
                    links.append({"a": x, "b": y, "w": min(1, z), "hue": kinds.get(t["kind"], REST), "dash": secrets.between(w, a, b) != [] and t["kind"] == T.PAST, "tip": f"{name(x)} por {name(y)}: atração {number(z)} ({T.TIE_PT[t['kind']].lower()})"})
    shown = [i for i in ids if any(i in (l["a"], l["b"]) for l in links)]
    svg = pages.network([{"id": i, "name": name(i), "hue": pages.HOUSE.get((w.content.vits[i].get("house") or "").split(".")[-1], pages.SOFT)} for i in shown], links, 640, "Mapa dos vínculos amorosos na primeira manhã")
    key = "".join(f'<li><i style="background:{h}"></i>{n}</li>' for n, h in (("Casamento", HUES[0]), ("Aproximação ou namoro", HUES[1]), ("História passada", REST)))
    return f'<section id="mapa"><div class="wide"><h2>Mapa dos afetos</h2><p>Cada seta é a atração de uma pessoa por outra na primeira manhã. Quanto mais grossa, mais forte. Quando só há seta de um lado, o outro não sente o mesmo.</p><ul class="key">{key}</ul><div class="map">{svg}</div></div></section>'


def city_before() -> str:
    ev = [x for x in overlay.gather(overlay.sources()[0], "event") if x["_file"].startswith("historical") and x["status"] in ("original", "approved")]
    rows = "".join(f'<li><b>{years(x["years"])}</b><div><strong>{e(x["title"])}.</strong> {e(x["text"])} <span class="tag">{"a cidade sabe" if x["public"] else "quase ninguém sabe"}</span></div></li>' for x in sorted(ev, key=lambda x: -x["years"]))
    return f'<section id="antes"><div class="wide"><h2>Antes da primeira manhã</h2><p>Quando o jogo começa, estas coisas já aconteceram. O jogador chega depois.</p><ol class="before">{rows}</ol></div></section>'


def hidden() -> str:
    w, rows = world(), []
    for fid, f in w.content.story.facts.items() if isinstance(w.content.story.facts, dict) else [(x["fact_id"], x) for x in w.content.story.facts]:
        if f.get("publicly_known") or f.get("canon_status") == "provisional":
            continue
        groups = {"sabe": [], "suspeita": []}
        for vid in w.vits:
            k = w.story["know"].get(vid, {}).get(fid)
            if k:
                lv = secrets.level(k)
                if lv in ("sabe", "acredita"):
                    groups["sabe"].append(name(vid))
                elif k["p"] >= 0.12:
                    groups["suspeita"].append(name(vid))
        if not groups["sabe"] and not groups["suspeita"]:
            continue
        rows.append(f'<li><h4>{e(f["title"])}{" <em>em aberto</em>" if f["canon_status"] == "unresolved" else ""}</h4><p>{e(f["actual_truth"])}</p><p class="small"><b>Sabem:</b> {e(", ".join(groups["sabe"]) or "ninguém")}. <b>Desconfiam:</b> {e(", ".join(groups["suspeita"]) or "ninguém")}. <b>Prova:</b> {e(f["evidence"])}</p></li>')
    return f'<section id="segredos" class="night"><div class="wide"><h2>O que só o leitor sabe</h2><p>{len(rows)} segredos, e quem sabe de cada um na primeira manhã. Ninguém mais pode agir como se soubesse. Para descobrir, alguém precisa ver, ouvir, achar ou deduzir.</p><ol class="secrets">{"".join(rows)}</ol></div></section>'


CSS = """
.cover{background:var(--ink);color:#f3e9d2;padding:clamp(2rem,7vw,5rem) 0 0;overflow:hidden}.cover h1{font-size:clamp(2.7rem,11vw,6.2rem);max-width:11ch}.cover p{color:#e4d8bd}.cover svg{display:block;width:100%;height:auto;max-height:26rem;margin-top:1.5rem}.cover svg a:focus-visible rect,.cover svg a:hover rect{fill:#ffe0a0}.cover svg text{font-family:"Alegreya Sans",sans-serif}
.bar{position:sticky;top:0;z-index:5;background:var(--paper);border-bottom:1px solid var(--rule);overflow-x:auto;white-space:nowrap}.bar .wide{display:flex;gap:1.3rem;padding-top:.7rem;padding-bottom:.7rem}.bar a{text-decoration:none;font-weight:700;font-size:.98rem}.bar a:hover{color:var(--brick)}
section{padding:clamp(2.6rem,7vw,5rem) 0}.voices{display:grid;gap:1.2rem 2.5rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,17rem),1fr));margin-top:1.6rem}.voices h3{margin-top:0}
.contents{list-style:none;padding:0;max-width:none;columns:2 20rem;column-gap:3rem}.contents li{break-inside:avoid;display:grid;grid-template-columns:2.2rem 1fr;margin:0;padding:.55rem 0;border-bottom:1px solid var(--rule)}.contents b{font:400 1.5rem/1.1 "Abril Fatface",serif;color:var(--brick)}.contents a{text-decoration:none;font-weight:700}.contents span{display:block;color:var(--soft);font-size:.97rem}
.before,.log{list-style:none;padding:0;max-width:46rem}.before li,.log li{display:grid;grid-template-columns:7.6rem 1fr;gap:1rem;margin:0;padding:.55rem 0;border-top:1px solid var(--rule)}.before b{font-weight:400;color:var(--brick)}.tag{color:var(--soft);font-size:.9rem;font-style:italic}
.log li{grid-template-columns:3.6rem 1fr;scroll-margin-top:5rem}.log b{font:700 .84rem/1.9 "Courier Prime",monospace;color:var(--soft)}.log div{font-family:Alegreya,Georgia,serif;font-size:1.08rem;line-height:1.5;position:relative;padding-right:3.2rem}.log i{position:absolute;right:0;top:.15rem;font:700 .76rem/1.6 "Courier Prime",monospace;color:var(--soft)}.log li:target{background:#f6e6bd}.why,.often,.choice{display:block;font:.93rem/1.45 "Alegreya Sans",sans-serif;color:var(--soft);margin-top:.2rem}.choice{color:var(--ink);font-weight:700}
.house{border-top:10px solid var(--house)}.house h2{color:var(--house)}.only{color:var(--brick)}.people{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,19rem),1fr));gap:2.2rem 2.6rem;margin-top:2.4rem}.person{scroll-margin-top:5rem;font-size:1.01rem}.person h4{font:400 1.7rem/1.1 "Abril Fatface",serif;margin:0}.person small{display:block;font:.98rem/1.4 "Alegreya Sans",sans-serif;color:var(--soft);margin-top:.15rem}.voice{font:italic 1.14rem/1.4 Alegreya,serif;color:var(--house)}.person summary{color:var(--soft)}
.trees{display:grid;gap:2.6rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,24rem),1fr))}.tree{max-width:none}.map svg{display:block;width:100%;max-width:44rem;height:auto;margin:1rem auto}.map text{font-family:"Alegreya Sans",sans-serif}.key{list-style:none;display:flex;flex-wrap:wrap;gap:.4rem 1.6rem;padding:0;max-width:none}.key i{display:inline-block;width:1.5rem;height:.3rem;margin-right:.5rem;vertical-align:middle}
.night{background:var(--ink);color:#f3e9d2}.night .small,.night p{color:#e4d8bd}.secrets{list-style:none;padding:0;max-width:none;columns:2 22rem;column-gap:3rem}.secrets li{break-inside:avoid;margin:0 0 1.6rem}.secrets h4{margin:0;color:#f0b94a;font-size:1.15rem}.secrets em{font-weight:400;font-size:.92rem;color:#e4d8bd}
.chapter{border-top:1px solid var(--ink)}.chapter header{display:grid;grid-template-columns:auto 1fr;gap:1.2rem 2rem;align-items:start}.letter{font:400 clamp(4.4rem,17vw,9rem)/.8 "Abril Fatface",serif;color:var(--brick);margin:0}.canon{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:.4rem 2.6rem;margin-top:1.4rem}
.tale{background:var(--deep);margin:3rem calc(-1*clamp(1rem,4vw,2rem)) 0;padding:clamp(1.6rem,5vw,3.4rem) clamp(1rem,8vw,6rem)}.tale h3{font:400 clamp(1.7rem,5vw,2.5rem)/1.12 "Abril Fatface",serif;margin:0 0 1rem}.tale p{font-family:Alegreya,Georgia,serif;font-size:1.24rem;line-height:1.6;max-width:35rem;margin:1rem 0;hanging-punctuation:first}.tale>h3+p::first-letter{font:400 3.5rem/.82 "Abril Fatface",serif;float:left;padding:.1em .1em 0 0;color:var(--brick)}.tale hr{border:0;margin:1.6rem 0;height:1px;background:var(--soft);width:5rem}.tale p.proof{font:.95rem/1.5 "Alegreya Sans",sans-serif;color:var(--soft);margin-top:2rem}.cite{font:700 .62rem/1 "Courier Prime",monospace;vertical-align:super;text-decoration:none;color:var(--brick);margin-left:.15em;padding:.2em}
.life{border-top:1px solid var(--ink);padding:.2rem 0}.life>summary{padding:.8rem 0;display:grid;grid-template-columns:1.4rem 1fr;align-items:baseline;list-style:none}.life>summary::-webkit-details-marker{display:none}.life>summary::before{content:"+";font:700 1.3rem/1 "Courier Prime",monospace;color:var(--brick);grid-row:1/3}.life[open]>summary::before{content:"−"}.life>summary b{font-size:1.2rem}.life>summary span{grid-column:2;color:var(--soft)}.facts{display:flex;flex-wrap:wrap;gap:.5rem 2rem;margin:.4rem 0 1.4rem}.facts dt{color:var(--soft);font-size:.9rem}.facts dd{margin:0;max-width:30rem}code{font:700 .86em "Courier Prime",monospace}.after{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr));gap:1.4rem 3rem;margin:1rem 0 2.4rem}
.fork{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));gap:1rem 3rem}.fork>div{border-top:4px solid var(--brick);padding-top:.2rem}.fork>div:last-child{border-color:#008a72}.fork ul{list-style:none;padding:0}.fork li b{font:700 .84rem "Courier Prime",monospace;color:var(--soft);display:block}
.ends{list-style:none;padding:0}.ends b{color:var(--brick);margin-right:.5rem}.branches{list-style:none;padding:0;max-width:none;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,19rem),1fr));gap:1.2rem 2.4rem}.branches p{margin:.2rem 0}
@media(max-width:34rem){.before li{grid-template-columns:1fr;gap:.1rem}.log li{grid-template-columns:1fr;gap:0}.chapter header{grid-template-columns:1fr}}
"""
JS = """
const go=()=>{const t=location.hash&&document.getElementById(location.hash.slice(1));if(!t)return;const d=t.closest('details');if(d&&!d.open){d.open=true}t.scrollIntoView({block:'center'})};
addEventListener('hashchange',go);if(location.hash)go();
"""


def page() -> str:
    lines = [tr.line_of(s) for s in ORDER]
    n = len(Q.runs("base"))
    tales = sum(1 for s in ORDER if (STORIES / "narrative_samples" / f"{s}.md").exists())
    index = "".join(f'<li><b>{s["id"]}</b><div><a href="#linha-{s["id"]}">{e(s["title"])}</a><span>{e(people(s["people"]))}</span></div></li>' for s in lines)
    houses = "".join(f'<li><b style="color:{h["hue"]}">{e(h["name"][0])}</b><div><a href="#{h["id"]}">{e(h["name"])}</a><span>{e(", ".join(x for _, x in h["people"]))}</span></div></li>' for h in household())
    cover = (f'<header class="cover"><div class="wide"><h1>Crônicas de Porto da Lua</h1><p class="lead">Cinco famílias, {narrator.number_words(len(world().vits))} moradores e treze histórias que já tinham começado quando você chegou.</p><p>Simulador VITS 0.3, laboratório de histórias. Criação e direção de Helen Borges.</p>'
             f'{pages.windows(household())}</div></header>')
    bar = '<nav class="bar noprint" aria-label="Partes do livro"><div class="wide"><a href="#historias">Histórias</a><a href="#familias">Famílias</a><a href="#arvores">Árvores</a><a href="#mapa">Mapa</a><a href="#antes">Antes do jogo</a><a href="#segredos">Segredos</a><a href="#metodo">Como foi feito</a></div></nav>'
    voices = ('<section id="ler"><div class="wide"><h2>Três vozes</h2><p class="lead">Este livro mistura coisas escritas e coisas acontecidas. Elas nunca aparecem com a mesma roupa.</p><div class="voices">'
              '<div><h3>A autora</h3><p>O que Helen aprovou: quem são as pessoas, o que viveram, o que continua sem resposta. Aparece em “O que é certo” e em “O que ninguém decidiu”.</p></div>'
              '<div><h3>O motor</h3><p>O que aconteceu em uma vida simulada, com dia e número de registro. As frases foram escritas antes, à mão, e o motor escolhe qual delas cabe no fato. Nenhum modelo de linguagem participa.</p></div>'
              f'<div><h3>A crônica</h3><p>{tales} contos escritos depois da simulação, com fundo mais escuro. Cada número no texto leva ao registro que sustenta a frase.</p></div></div></div></section>')
    method = (f'<section id="metodo"><div class="wide"><h2>Como foi feito</h2><p>Cada história foi vivida muitas vezes. O cenário neutro rodou {n} vezes, com sementes diferentes; os ramos, 30 vezes ou mais cada um. Desse conjunto, uma regra escolheu três vidas por história, no dia 60:</p><ul>'
              '<li><b>A mais frequente:</b> entre as vidas com o final mais comum, a que fica mais perto de todas as outras.</li><li><b>Incomum, mas coerente:</b> a representante do final mais raro, sem nenhum problema de integridade.</li><li><b>A que mais transformou:</b> a vida em que vínculos e estados de espírito mais mudaram, somando fases e crises, no cenário neutro e nos cenários escritos para a história.</li></ul>'
              '<p>Depois, cada vida foi repetida do zero com as explicações ligadas. A repetição precisa dar exatamente os mesmos números da primeira vez.</p><p>Nada aqui mede pessoas reais. São personagens de um modelo com hipóteses declaradas, e as porcentagens dizem o que este modelo faz, não o que casais fazem.</p>'
              '<p>Romance só existe entre adultos que podem recusar. As crianças aparecem em histórias de família. Cenas íntimas ficam fora do texto.</p></div></section>')
    body = cover + bar + voices + f'<section id="historias"><div class="wide"><h2>As histórias</h2><ol class="contents">{index}</ol></div></section><section id="familias"><div class="wide"><h2>As famílias</h2><ol class="contents">{houses}</ol></div></section>' + families() + trees() + romantic_map() + city_before() + hidden() + "".join(chapter(s) for s in ORDER) + method
    return pages.shell("Crônicas de Porto da Lua", body, CSS, JS, "Treze histórias de amor e família simuladas no VITS 0.3")


if __name__ == "__main__":
    OUT.write_text(page(), encoding="utf8", newline="\n")
    print(OUT.name, OUT.stat().st_size // 1024, "kB")
