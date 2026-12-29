"""Turns finished experiments into files a person can read: JSON with everything and one HTML page.

The page has no script and no external file: it opens anywhere and prints well.
"""
from __future__ import annotations

import json
from datetime import date
from html import escape
from pathlib import Path

from . import catalogue
from .charts import INK, PAPER, draw, number

STYLE = f"""
:root{{color-scheme:light}}*{{box-sizing:border-box}}
body{{margin:0;background:{PAPER};color:{INK};font:16px/1.55 "Segoe UI",system-ui,sans-serif}}
main{{max-width:62rem;margin:0 auto;padding:2.5rem 1.25rem 4rem}}
h1,h2{{font-family:Georgia,"Times New Roman",serif;line-height:1.15;font-weight:700}}
h1{{font-size:2.2rem;margin:0 0 .5rem}}h2{{font-size:1.5rem;margin:0}}
section{{border-top:2px solid {INK};margin-top:3rem;padding-top:1.25rem}}
.code{{font-weight:600;color:#a5422a;margin:0 0 .25rem}}.answer{{font-size:1.15rem;margin:.75rem 0 1rem;max-width:46rem}}
.method,.meta{{color:#5d6b62;max-width:46rem}}li{{margin:.35rem 0;max-width:46rem}}
.charts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,22rem),1fr));gap:2rem;margin-top:1.5rem;align-items:start}}
figure{{margin:0;max-width:26rem}}figcaption{{font-weight:600;margin-bottom:.5rem}}figure p{{font-size:.875rem;color:#5d6b62;margin:.4rem 0}}
details{{font-size:.875rem;margin-top:.5rem}}summary{{cursor:pointer;color:#5d6b62}}
table{{border-collapse:collapse;margin-top:.5rem;font-variant-numeric:tabular-nums}}td,th{{border-bottom:1px solid #dcd3bf;padding:.25rem .6rem .25rem 0;text-align:left;vertical-align:top}}
nav a{{color:{INK}}}nav li{{margin:.15rem 0}}
@media print{{section{{break-inside:avoid-page}}details{{display:none}}}}
"""


def figure(spec: dict) -> str:
    c = draw(spec)
    head = "".join(f"<th>{escape(str(x))}</th>" for x in c["head"])
    rows = "".join("<tr>" + "".join(f"<td>{escape(str(x))}</td>" for x in r) + "</tr>" for r in c["rows"])
    note = f"<p>{escape(c['note'])}</p>" if c.get("note") else ""
    return f"<figure><figcaption>{escape(c['title'])}</figcaption>{c['svg']}{note}<details><summary>Ver os números</summary><table><tr>{head}</tr>{rows}</table></details></figure>"


def page(data: dict) -> str:
    made = data["made_with"]
    done = [(s, data["experiments"][s.id]) for s in catalogue.SPECS if s.id in data["experiments"]]
    runs = sum(r["runs"] for s, r in done if s.id != "EXP-02")
    body = [f"<h1>Experimentos de Porto da Lua</h1><p class=answer>{number(runs, 0)} simulações, {len(done)} perguntas. Todos os números desta página saíram do motor da versão {made['engine']}.</p>",
            "<p class=method>Os intervalos descrevem a incerteza da média entre sementes do mesmo modelo hipotético. Eles não medem pessoas reais. Cada afirmação é escrita a partir do resultado, então uma nova rodada pode contradizê-la.</p>",
            "<nav><ol>" + "".join(f'<li><a href="#{s.id}">{escape(s.title)}</a></li>' for s, _ in done) + "</ol></nav>"]
    for s, r in done:
        body.append(f'<section id="{s.id}"><p class=code>{s.id}</p><h2>{escape(s.title)}</h2><p class=method>{escape(s.question)}</p><p class=answer>{escape(r["answer"])}</p><ul>'
                    + "".join(f"<li>{escape(f)}</li>" for f in r["findings"]) + f'</ul><p class=method>{escape(s.method)}</p><p class=meta>{number(r["n"], 0)} {escape(r["unit"])}, {number(r["runs"], 0)} simulações. Problemas de integridade: {r["integrity"]}.</p>'
                    + '<div class=charts>' + "".join(figure(c) for c in r["charts"]) + "</div></section>")
    body.append(f"<section><h2>Como repetir</h2><p>Na pasta do projeto: <code>python -m vits experiment todos</code>. Python {escape(made['python'])}, {escape(made['system'])}, conteúdo <code>{escape(made['content'][:16])}</code>, {escape(data['date'])}.</p></section>")
    return f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Experimentos de Porto da Lua</title><style>{STYLE}</style></head><body><main>{"".join(body)}</main></body></html>'


def rounded(x):
    if isinstance(x, float):
        return round(x, 6)
    if isinstance(x, dict):
        return {str(k): rounded(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v) for v in x]
    return x


def write(folder: Path, results: dict[str, dict]) -> dict:
    """Merge new results into the shipped file. Results made with another engine or content are dropped, never mixed."""
    path = folder / catalogue.RESULTS
    old = json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}
    now = catalogue.stamp()
    keep = old.get("experiments", {}) if old.get("made_with", {}).get("content") == now["content"] and old["made_with"]["engine"] == now["engine"] else {}
    done = {**keep, **rounded(results)}
    data = {"made_with": now, "date": date.today().isoformat(), "command": "python -m vits experiment todos", "experiments": {s.id: done[s.id] for s in catalogue.SPECS if s.id in done}}
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    (folder / "experiments.html").write_text(page(data), encoding="utf8")
    return data
