"""What the three pages of 0.3 share: fonts inside the file, one visual language, a few drawings.

Every page is a single file that opens offline. No request leaves it: fonts are embedded, there
are no analytics and no external script.
"""
from __future__ import annotations

import base64
import math
import re
from functools import lru_cache
from html import escape as e

from ..compute.backend import ROOT
from .charts import GRID, HUES, INK, PAPER, REST, SOFT, _text, draw, width

FACES = (("Abril Fatface", 400, "normal", "abril-fatface-latin-400-normal"), ("Alegreya", 400, "normal", "alegreya-latin-400-normal"), ("Alegreya", 400, "italic", "alegreya-latin-400-italic"), ("Alegreya", 700, "normal", "alegreya-latin-700-normal"),
         ("Alegreya Sans", 400, "normal", "alegreya-sans-latin-400-normal"), ("Alegreya Sans", 700, "normal", "alegreya-sans-latin-700-normal"), ("Courier Prime", 700, "normal", "courier-prime-latin-700-normal"))
BRICK = "#a5422a"
HOUSE = {"valenca": "#8a3a72", "varela": "#0f7173", "monteiro": "#a5642b", "salles": "#3f5da3", "prado": "#4f6b2f"}

CSS = f"""
:root{{color-scheme:light;--ink:{INK};--paper:{PAPER};--soft:{SOFT};--rule:{GRID};--brick:{BRICK};--deep:#efe6d2;--measure:39rem}}
*{{box-sizing:border-box}}html{{scroll-padding-top:4rem}}
body{{margin:0;background:var(--paper);color:var(--ink);font:1.0625rem/1.6 "Alegreya Sans","Segoe UI",sans-serif;overflow-wrap:break-word}}
h1,h2,h3,h4{{line-height:1.12;margin:0;text-wrap:balance}}h1,h2{{font-family:"Abril Fatface",Georgia,serif;font-weight:400}}h3,h4{{font-family:"Alegreya Sans",sans-serif;font-weight:700}}
h2{{font-size:clamp(1.9rem,6vw,3rem)}}h3{{font-size:1.35rem;margin:2.6rem 0 .6rem}}h4{{font-size:1.08rem;margin:1.4rem 0 .3rem}}
p{{margin:.7rem 0;max-width:var(--measure)}}ul,ol{{padding-left:1.2rem;max-width:var(--measure)}}li{{margin:.35rem 0}}
a{{color:inherit;text-decoration-color:var(--brick);text-underline-offset:.18em}}a:focus-visible,summary:focus-visible,button:focus-visible,select:focus-visible,textarea:focus-visible,input:focus-visible{{outline:3px solid #cc9417;outline-offset:2px}}
.wide{{max-width:66rem;margin:0 auto;padding:0 clamp(1rem,4vw,2rem)}}.soft{{color:var(--soft)}}.small{{font-size:.92rem;line-height:1.5}}
.lead{{font-family:Alegreya,Georgia,serif;font-size:1.32rem;line-height:1.45;max-width:36rem}}
figure{{margin:0;max-width:27rem}}figure svg{{display:block;width:100%;height:auto;overflow:visible}}figcaption{{font-weight:700;margin-bottom:.45rem}}figure>p{{font-size:.9rem;color:var(--soft);margin:.35rem 0}}
figure svg text{{font-family:"Alegreya Sans","Segoe UI",sans-serif}}
.figures{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr));gap:2rem 2.5rem;margin:1.6rem 0;align-items:start}}
details>summary{{cursor:pointer}}figure details{{font-size:.9rem;color:var(--soft);margin-top:.4rem}}
table{{border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.95rem}}td,th{{border-bottom:1px solid var(--rule);padding:.35rem .9rem .35rem 0;text-align:left;vertical-align:top}}.scroll{{overflow-x:auto;max-width:100%}}
@media print{{details{{display:block}}.noprint{{display:none!important}}body{{font-size:10.5pt}}section{{break-inside:auto}}}}
"""


@lru_cache(maxsize=1)
def fonts() -> str:
    out, folder = [], ROOT / "frontend" / "dist" / "assets"
    for family, weight, style, stem in FACES:
        found = sorted(folder.glob(stem + "-*.woff2"))
        if found:
            out.append(f'@font-face{{font-family:"{family}";font-weight:{weight};font-style:{style};font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode(found[0].read_bytes()).decode()}) format("woff2")}}')
    return "".join(out)


def shell(title: str, body: str, css: str = "", script: str = "", description: str = "") -> str:
    policy = "default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'"
    return (f'<!doctype html>\n<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="{policy}">'
            f'<meta name="description" content="{e(description)}"><title>{e(title)}</title><style>{fonts()}{CSS}{css}</style></head><body>{body}{f"<script>{script}</script>" if script else ""}</body></html>\n')


def figure(spec: dict) -> str:
    c = draw(spec)
    head = "".join(f'<th scope="col">{e(str(x))}</th>' for x in c["head"])
    rows = "".join("<tr>" + "".join(f"<td>{e(str(x))}</td>" for x in r) + "</tr>" for r in c["rows"])
    note = f"<p>{e(c['note'])}</p>" if c.get("note") else ""
    return f'<figure><figcaption>{e(c["title"])}</figcaption>{c["svg"]}{note}<details><summary>Ver os números</summary><div class="scroll"><table><tr>{head}</tr>{rows}</table></div></details></figure>'


def prose(text: str, notes: dict[int, str] | None = None) -> str:
    """Tiny markdown: paragraphs, *italics*, and [123] turned into a mark that opens the engine entry it cites."""
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        t = e(" ".join(block.split()), quote=False)
        t = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", t)
        t = re.sub(r"\s*\[(\d+)\]", lambda m: f'<a class="cite" href="#{(notes or {}).get(int(m[1]), "r" + m[1])}" title="Registro {m[1]} do motor">{m[1]}</a>', t)
        out.append(f"<p>{t}</p>" if t != "* * *" else "<hr>")
    return "".join(out)


# -- drawings ------------------------------------------------------------------------------------------------------------------
def bond(names: tuple[str, str], ab: list[float], ba: list[float], dims) -> str:
    """Two people, the same feelings, each on their own side: asymmetry is the point of the drawing. ``dims``: (index, name)."""
    W, mid, y = 360, 180, 34
    body = [_text(mid - 52, 15, names[0], 13, INK, "end", 700), _text(mid + 52, 15, names[1], 13, INK, "start", 700)]
    rows = []
    for ix, name in dims:
        a, b = ab[ix], ba[ix]
        body.append(_text(mid, y + 5, name, 12, SOFT, "middle"))
        for v, sign in ((a, -1), (b, 1)):
            x0, w = mid + sign * 48, max(1.0, abs(v) * 98)
            x = x0 - w if sign < 0 else x0
            body.append(f'<rect x="{x:.1f}" y="{y - 6}" width="{w:.1f}" height="13" rx="2" fill="{HUES[0] if v >= 0 else HUES[1]}"/>' + _text(x0 + sign * (w + 5), y + 5, f"{v:.2f}".replace(".", ",").replace("-", "−"), 11, INK, "end" if sign < 0 else "start"))
        rows.append((name, a, b))
        y += 23
    label = "; ".join(f"{n}: {names[0]} {a:.2f}, {names[1]} {b:.2f}" for n, a, b in rows)
    return f'<svg viewBox="0 0 {W} {y - 4}" role="img" aria-label="{e(label)}">{"".join(body)}</svg>'


def network(people: list[dict], links: list[dict], size: int = 640, title: str = "") -> str:
    """People around a circle, one arrow per one-sided feeling. people: {id, name, hue}; links: {a, b, w, hue, dash, tip}. Both directions bend apart."""
    n, R, c = len(people), size * 0.37, size / 2
    at = {p["id"]: (c + R * math.sin(2 * math.pi * i / n), c - R * math.cos(2 * math.pi * i / n), 2 * math.pi * i / n) for i, p in enumerate(people)}
    body = ['<defs>' + "".join(f'<marker id="p{i}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 0.6L8 4L0 7.4z" fill="{h}"/></marker>' for i, h in enumerate((*HUES, REST))) + "</defs>"]
    for l in sorted(links, key=lambda l: l["w"]):
        (x1, y1, _), (x2, y2, _) = at[l["a"]], at[l["b"]]
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy) or 1
        ux, uy = dx / d, dy / d
        x1, y1, x2, y2 = x1 + ux * 10, y1 + uy * 10, x2 - ux * 12, y2 - uy * 12
        mx, my = (x1 + x2) / 2 - uy * d * 0.09 + (c - (x1 + x2) / 2) * 0.18, (y1 + y2) / 2 + ux * d * 0.09 + (c - (y1 + y2) / 2) * 0.18
        k = (*HUES, REST).index(l["hue"])
        body.append(f'<path d="M{x1:.1f} {y1:.1f}Q{mx:.1f} {my:.1f} {x2:.1f} {y2:.1f}" fill="none" stroke="{l["hue"]}" stroke-width="{1 + 3.4 * l["w"]:.1f}" stroke-opacity=".85" marker-end="url(#p{k})"{" stroke-dasharray=" + chr(34) + "5 5" + chr(34) if l.get("dash") else ""}><title>{e(l["tip"])}</title></path>')
    for p in people:
        x, y, t = at[p["id"]]
        s, k = math.sin(t), math.cos(t)
        anchor = "middle" if abs(s) < 0.25 else "start" if s > 0 else "end"
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{p["hue"]}" stroke="{PAPER}" stroke-width="2"/>' + _text(x + 14 * s, y - 14 * k + (5 if abs(k) < 0.9 else 0 if k > 0 else 10), p["name"], 17, INK, anchor, 700, True))
    return f'<svg viewBox="0 0 {size} {size}" role="img" aria-label="{e(title)}">{"".join(body)}</svg>'


def tree(rows: list[list[dict]], links: list[tuple], title: str) -> str:
    """Generations from top to bottom. rows: [{id, name, note, hue}]; links: (parents, child, dashed)."""
    slot = max(92, *(width(p["name"], 15) + 26 for r in rows for p in r), *(width(p["note"], 11) + 18 for r in rows for p in r))
    W = max(360, max(len(r) for r in rows) * slot + 10)
    at, body = {}, []
    for j, r in enumerate(rows):
        step = W / len(r)
        for i, p in enumerate(r):
            at[p["id"]] = (step * (i + 0.5), 30 + j * 96)
    for parents, child, dashed in links:
        xs = [at[p] for p in parents]
        x2, y2 = at[child]
        x1, y1 = sum(x for x, _ in xs) / len(xs) - (8 if dashed else 0), xs[0][1] + (0 if len(xs) > 1 else 26)
        if len(xs) > 1:
            body.append(f'<line x1="{min(x for x, _ in xs) + 30:.0f}" x2="{max(x for x, _ in xs) - 30:.0f}" y1="{y1:.0f}" y2="{y1:.0f}" stroke="{SOFT}" stroke-width="1.5"/>')
        my = (y1 + y2 - 24) / 2 + 12 - (9 if dashed else 0)
        x2 += 8 if dashed else 0
        body.append(f'<path d="M{x1:.0f} {y1:.0f}V{my:.0f}H{x2:.0f}V{y2 - 22:.0f}" fill="none" stroke="{BRICK if dashed else SOFT}" stroke-width="1.5"{" stroke-dasharray=" + chr(34) + "4 4" + chr(34) if dashed else ""}/>')
    for r in rows:
        for p in r:
            x, y = at[p["id"]]
            body.append(_text(x, y + 2, p["name"], 15, p.get("hue", INK), "middle", 700, True) + _text(x, y + 18, p["note"], 11, SOFT, "middle", 400, True))
    H = 30 + (len(rows) - 1) * 96 + 28
    return f'<svg viewBox="0 0 {W:.0f} {H}" style="max-width:{W:.0f}px" role="img" aria-label="{e(title)}">{"".join(body)}</svg>'


def windows(houses: list[dict]) -> str:
    """The cover: the city at night, one lit window per person, grouped by house. Each window is a link to that person. houses: {name, hue, people: [(id, name)]}."""
    out, x, base = [], 22, 300
    heights = {0: 5, 1: 6, 2: 5, 3: 4, 4: 5}
    for h, house in enumerate(houses):
        cols = 2
        rows = max(heights.get(h, 5), math.ceil(len(house["people"]) / cols) + 1)
        w, top = 104, base - rows * 34 - 14
        roof = f'M{x} {top}L{x + w / 2} {top - 26}L{x + w} {top}Z' if h % 2 == 0 else f'M{x + 10} {top}V{top - 12}H{x + 34}V{top}Z'
        out.append(f'<path d="{roof}" fill="#0c2624"/><rect x="{x}" y="{top}" width="{w}" height="{base - top}" fill="#0c2624"/>')
        spots = [(i // cols, i % cols) for i in range(rows * cols)]
        lit = spots[-len(house["people"]) - 2:-2] if len(spots) - 2 >= len(house["people"]) else spots[:len(house["people"])]
        for r, c in spots[:-2]:
            wx, wy = x + 18 + c * 42, top + 12 + r * 34
            if (r, c) in lit:
                vid, name = house["people"][lit.index((r, c))]
                out.append(f'<a href="#{vid}"><rect x="{wx}" y="{wy}" width="26" height="22" fill="#f0b94a"/><path d="M{wx + 13} {wy}v22M{wx} {wy + 11}h26" stroke="#0c2624" stroke-width="1.6"/><title>{e(name)}</title></a>')
            else:
                out.append(f'<rect x="{wx}" y="{wy}" width="26" height="22" fill="#143734"/>')
        out.append(_text(x + w / 2, base + 20, house["name"], 14, "#e9dcc0", "middle", 700))
        x += w + 14
    W = x + 8
    moon = f'<circle cx="{W - 74}" cy="52" r="26" fill="#f3e6c8"/><circle cx="{W - 63}" cy="45" r="24" fill="#183c39"/>'
    return f'<svg viewBox="0 0 {W} 330" role="img" aria-label="A cidade à noite. Cada janela acesa é uma pessoa e leva à página dela.">{moon}<path d="M0 {base}H{W}" stroke="#0c2624" stroke-width="3"/>{"".join(out)}</svg>'
