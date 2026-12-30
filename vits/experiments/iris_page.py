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


__all__ = ["study", "strips", "table", "value", "tag"]
