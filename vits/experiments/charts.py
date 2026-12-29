"""Charts as plain SVG text, drawn from the numbers of a finished experiment.

One renderer serves the laboratory screen and the report, so both always show the same data.
Drawn 360 units wide to stay readable on a phone. Hues were checked for colour-blind
separation on the paper background; ochre has low contrast and is therefore always labelled.
Every chart also carries its values as a table.
"""
from __future__ import annotations

import math
from html import escape

W = 360
INK, SOFT, GRID, PAPER, REST = "#183c39", "#5d6b62", "#dcd3bf", "#fbf6ea", "#b9b09c"
HUES = ("#008a72", "#c24a2c", "#3f5da3", "#cc9417", "#8a3a72")
SEA = ("#e4efe6", "#c3ded1", "#97c8b7", "#62ad99", "#2f907c", "#0d6f5f", "#0b5147")  # one hue, light to dark


def number(x: float, digits: int = 2, sign: bool = False) -> str:
    """Brazilian notation: 1.234,5"""
    if x is None or isinstance(x, float) and not math.isfinite(x):
        return "sem valor"
    text = f"{x:{'+' if sign else ''},.{digits}f}"
    if float(text.replace(",", "") or 0) == 0:
        text = text.replace("-", "").replace("+", "")
    return text.replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "−")


def width(text: str, size: float = 12) -> float:
    return sum(0.30 if c in "il.,:;'|! " else 0.86 if c in "mwMW%" else 0.66 if c.isupper() else 0.535 for c in str(text)) * size


def _text(x, y, s, size=12, fill=INK, anchor="start", weight=400, halo=False) -> str:
    ring = f' stroke="{PAPER}" stroke-width="3" paint-order="stroke" stroke-linejoin="round"' if halo else ""  # lines never cross the digits
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}"{ring}>{escape(str(s))}</text>'


def _wrap(text: str, room: float, size: float = 12) -> list[str]:
    lines, now = [], ""
    for word in str(text).split():
        if now and width(f"{now} {word}", size) > room:
            lines.append(now)
            now = word
        else:
            now = f"{now} {word}".strip()
    return lines + [now] if now else lines


def ticks(lo: float, hi: float, n: int = 4) -> list[float]:
    """Round numbers that cover the range."""
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    step = 10 ** math.floor(math.log10(raw))
    step *= next(m for m in (1, 2, 2.5, 5, 10) if raw <= m * step * 1.0001)
    out, x = [], math.ceil(lo / step - 1e-9) * step
    while x <= hi + 1e-9 * step:
        out.append(round(x, 10))
        x += step
    return out


def decimals(values) -> int:
    for d in range(5):
        if all(abs(v - round(v, d)) < 1e-9 for v in values):
            return d
    return 4


def _svg(height: float, body: list[str], title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height:.0f}" width="100%" role="img" aria-label="{escape(title, quote=True)}" '
            f'font-family="inherit"><title>{escape(title)}</title>{"".join(body)}</svg>')


def _axis(vals, sx, top, bottom, unit: str = "", digits: int | None = None) -> list[str]:
    d = decimals(vals) if digits is None else digits
    out = [f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{top:.1f}" y2="{bottom:.1f}" stroke="{GRID}" stroke-width="1"/>' for v in vals]
    last = -1e9
    for v in vals:
        s = number(v, d)
        if sx(v) - width(s, 11) / 2 > last + 4:
            out.append(_text(sx(v), bottom + 14, s, 11, SOFT, "middle"))
            last = sx(v) + width(s, 11) / 2
    if unit:
        out.append(_text(W - 6, bottom + 29, unit, 11, SOFT, "end"))
    return out


def intervals(title: str, rows: list[dict], unit: str = "", digits: int = 2, zero: bool = False, sign: bool = False) -> dict:
    """Estimate and confidence interval, one line per row: {label, value, lo, hi, hue?}."""
    label_w = min(150, max(width(r["label"]) for r in rows) + 10)
    names = [_wrap(r["label"], label_w - 8) for r in rows]
    x0, x1 = label_w + 8, W - 14
    lo, hi = min(r["lo"] for r in rows), max(r["hi"] for r in rows)
    if zero:
        lo, hi = min(lo, 0), max(hi, 0)
    pad = (hi - lo or abs(hi) or 1) * 0.10
    lo, hi = lo - pad, hi + pad
    sx = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)  # noqa: E731
    marks = ticks(lo, hi, 4)
    y, body, mid = 10.0, [], []
    for n in names:
        h = max(34, 15 * len(n) + 16)
        mid.append(y + h / 2)
        y += h
    body += _axis(marks, sx, 6, y, unit)
    if zero:
        body.append(f'<line x1="{sx(0):.1f}" x2="{sx(0):.1f}" y1="6" y2="{y:.1f}" stroke="{SOFT}" stroke-width="1.5" stroke-dasharray="6 4"/>')
    for r, n, m in zip(rows, names, mid):
        c = r.get("hue", HUES[0])
        tip = f"{r['label']}: {number(r['value'], digits, sign)} (de {number(r['lo'], digits, sign)} a {number(r['hi'], digits, sign)})"
        for i, line in enumerate(n):
            body.append(_text(label_w, m + 4 + 15 * (i - (len(n) - 1) / 2), line, 12, INK, "end"))
        body.append(f'<g><title>{escape(tip)}</title><rect x="{x0:.1f}" y="{m - 16:.1f}" width="{x1 - x0:.1f}" height="32" fill="transparent"/>'
                    f'<line x1="{sx(r["lo"]):.1f}" x2="{sx(r["hi"]):.1f}" y1="{m:.1f}" y2="{m:.1f}" stroke="{c}" stroke-width="2" stroke-linecap="round"/>'
                    f'<circle cx="{sx(r["value"]):.1f}" cy="{m:.1f}" r="5" fill="{c}" stroke="{PAPER}" stroke-width="2"/></g>')
        s = number(r["value"], digits, sign)
        at = sx(r["value"])
        body.append(_text(min(max(at, x0 + width(s, 11) / 2), x1 - width(s, 11) / 2), m - 9, s, 11, INK, "middle", 600, True))
    return {"title": title, "svg": _svg(y + (34 if unit else 20), body, title), "head": ["", "Estimativa", "Limite inferior", "Limite superior"], "note": "",
            "rows": [[r["label"], number(r["value"], digits, sign), number(r["lo"], digits, sign), number(r["hi"], digits, sign)] for r in rows]}


def bars(title: str, rows: list[dict], unit: str = "", digits: int = 1, top: float | None = None, reference: tuple[str, float] | None = None) -> dict:
    """Horizontal bars from zero: {label, value, hue?, lo?, hi?}."""
    label_w = min(150, max(width(r["label"]) for r in rows) + 10)
    names = [_wrap(r["label"], label_w - 8) for r in rows]
    end = top if top is not None else max([r.get("hi", r["value"]) for r in rows] + ([reference[1]] if reference else [])) or 1
    room = max(width(number(r["value"], digits), 11) for r in rows) + 10
    x0, x1 = label_w + 8, W - 6 - room
    sx = lambda v: x0 + max(0.0, v) / end * (x1 - x0)  # noqa: E731
    y, body = 8.0, []
    for r, n in zip(rows, names):
        h = max(30, 15 * len(n) + 12)
        m, t, x = y + h / 2, 16, sx(r["value"])
        for i, line in enumerate(n):
            body.append(_text(label_w, m + 4 + 15 * (i - (len(n) - 1) / 2), line, 12, INK, "end"))
        c, long = r.get("hue", HUES[0]), x - x0
        k = min(4, long)
        shape = f'M{x0:.1f} {m - t / 2:.1f}H{x - k:.1f}Q{x:.1f} {m - t / 2:.1f} {x:.1f} {m - t / 2 + k:.1f}V{m + t / 2 - k:.1f}Q{x:.1f} {m + t / 2:.1f} {x - k:.1f} {m + t / 2:.1f}H{x0:.1f}Z'
        body.append(f'<g><title>{escape(r["label"])}: {number(r["value"], digits)} {escape(unit)}</title><path d="{shape}" fill="{c}"/>')
        edge = x
        if "hi" in r:
            edge = sx(r["hi"])
            body.append(f'<line x1="{sx(r["lo"]):.1f}" x2="{edge:.1f}" y1="{m:.1f}" y2="{m:.1f}" stroke="{INK}" stroke-width="1.5"/>')
        body.append("</g>" + _text(edge + 6, m + 4, number(r["value"], digits), 11, INK, "start", 600, True))
        y += h
    body.append(f'<line x1="{x0:.1f}" x2="{x0:.1f}" y1="6" y2="{y:.1f}" stroke="{SOFT}" stroke-width="1"/>')
    foot = 6
    if reference:
        rx = sx(reference[1])
        body.append(f'<line x1="{rx:.1f}" x2="{rx:.1f}" y1="6" y2="{y:.1f}" stroke="{SOFT}" stroke-width="1.5" stroke-dasharray="6 4"/>')
        body.append(_text(min(max(rx, 60), W - 70), y + 14, f"{reference[0]}: {number(reference[1], digits)}", 11, SOFT, "middle"))
        foot += 14
    if unit:
        body.append(_text(W - 6, y + foot + 9, unit, 11, SOFT, "end"))
        foot += 14
    ranged = any("hi" in r for r in rows)
    head = ["", "Valor"] + (["Limite inferior", "Limite superior"] if ranged else [])
    return {"title": title, "svg": _svg(y + foot, body, title), "head": head, "note": "",
            "rows": [[r["label"], number(r["value"], digits)] + ([number(r[k], digits) if k in r else "" for k in ("lo", "hi")] if ranged else []) for r in rows]}


def lines(title: str, x: list[float], series: list[dict], unit: str = "", x_name: str = "Dia", digits: int = 1, floor: float | None = None, ceiling: float | None = None) -> dict:
    """Lines over time: {label, y, lo?, hi?, hue?}. Names ride at the line ends when they do not collide."""
    everything = [v for s in series for k in ("y", "lo", "hi") for v in s.get(k, ())]
    lo = min(everything) if floor is None else floor
    hi = max(everything) if ceiling is None else ceiling
    if hi - lo < 1e-9:
        hi = lo + 1
    marks = ticks(lo, hi, 4)
    lo, hi = min(lo, marks[0]), max(hi, marks[-1])
    d = decimals(marks)
    many = len(series) > 1
    side = max(width(s["label"], 11) for s in series) + 12 if many else 10
    side = min(side, 118)
    x0, x1, top, bottom = max(width(number(v, d), 11) for v in marks) + 10, W - side, 10, 178
    sx = lambda v: x0 + (v - x[0]) / ((x[-1] - x[0]) or 1) * (x1 - x0)  # noqa: E731
    sy = lambda v: bottom - (v - lo) / (hi - lo) * (bottom - top)  # noqa: E731
    body = [f'<line x1="{x0:.1f}" x2="{x1:.1f}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{GRID}" stroke-width="1"/>' + _text(x0 - 6, sy(v) + 4, number(v, d), 11, SOFT, "end") for v in marks]
    for v in ticks(x[0], x[-1], 5):
        body.append(_text(sx(v), bottom + 15, number(v, 0), 11, SOFT, "middle"))
    body.append(_text(x1, bottom + 29, x_name, 11, SOFT, "end"))
    for i, s in enumerate(series):
        c = s.get("hue", HUES[i % len(HUES)])
        if "lo" in s:
            edge = " ".join(f"{sx(a):.1f},{sy(b):.1f}" for a, b in [*zip(x, s["hi"]), *reversed(list(zip(x, s["lo"])))])
            body.append(f'<polygon points="{edge}" fill="{c}" opacity="0.12"/>')
        body.append(f'<polyline points="{" ".join(f"{sx(a):.1f},{sy(b):.1f}" for a, b in zip(x, s["y"]))}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        body.append(f'<circle cx="{sx(x[-1]):.1f}" cy="{sy(s["y"][-1]):.1f}" r="4" fill="{c}" stroke="{PAPER}" stroke-width="2"/>')
        step = max(1, len(x) // 40)
        for a, b in list(zip(x, s["y"]))[::step]:
            body.append(f'<circle cx="{sx(a):.1f}" cy="{sy(b):.1f}" r="7" fill="transparent"><title>{escape(s["label"])}, {escape(x_name.lower())} {number(a, 0)}: {number(b, digits)}</title></circle>')
    height, legend = bottom + 36, ""
    if many:
        ends = sorted((sy(s["y"][-1]), i) for i, s in enumerate(series))
        apart = all(b[0] - a[0] >= 13 for a, b in zip(ends, ends[1:]))
        if apart:
            for y, i in ends:
                body.append(_text(x1 + 8, y + 4, series[i]["label"], 11, INK))
        else:
            cx, cy = x0, height + 8
            for i, s in enumerate(series):
                room = width(s["label"], 11) + 30
                if cx + room > W and cx > x0:
                    cx, cy = x0, cy + 17
                body.append(f'<line x1="{cx:.1f}" x2="{cx + 14:.1f}" y1="{cy - 4:.1f}" y2="{cy - 4:.1f}" stroke="{s.get("hue", HUES[i % len(HUES)])}" stroke-width="3" stroke-linecap="round"/>' + _text(cx + 19, cy, s["label"], 11, INK))
                cx += room
            height = cy + 8
    step = max(1, len(x) // 14)
    return {"title": title, "svg": _svg(height, body, title), "legend": legend, "note": f"Eixo vertical: {unit}." if unit else "", "head": [x_name, *(s["label"] for s in series)],
            "rows": [[number(a, 0), *(number(s["y"][k], digits) for s in series)] for k, a in list(enumerate(x))[::step]]}


def shares(title: str, rows: list[dict], parts: list, note: str = "", counts: bool = True) -> dict:
    """Whole split into parts, one bar per row. rows: {label, values:{part:amount}}; parts: (key, name, hue).

    ``counts=False`` when the amounts are already fractions of a whole (shares of variance).
    """
    y, body = 4.0, []
    cx, cy = 0.0, 14.0
    for _, name, hue in parts:
        room = width(name, 11) + 28
        if cx + room > W:
            cx, cy = 0.0, cy + 17
        body.append(f'<rect x="{cx:.1f}" y="{cy - 9:.1f}" width="11" height="11" rx="2" fill="{hue}"/>' + _text(cx + 16, cy, name, 11, INK))
        cx += room
    y = cy + 14
    table = []
    for r in rows:
        total = sum(r["values"].get(k, 0) for k, _, _ in parts) or 1
        body.append(_text(0, y + 10, r["label"], 12, INK) + (_text(W, y + 10, f"n = {number(total, 0)}", 11, SOFT, "end") if counts else ""))
        x = 0.0
        shown = [(k, name, hue) for k, name, hue in parts if r["values"].get(k, 0) > 0]
        room = W - 2 * (len(shown) - 1)
        for k, name, hue in shown:
            q = r["values"][k] / total
            w = q * room
            s = f"{number(100 * q, 0)}%"
            tip = f"{r['label']}, {name}: " + (f"{r['values'][k]} de {total} ({number(100 * q, 1)}%)" if counts else f"{number(100 * q, 1)}%")
            body.append(f'<g><title>{escape(tip)}</title><rect x="{x:.1f}" y="{y + 16:.1f}" width="{w:.1f}" height="24" rx="4" fill="{hue}"/>'
                        + (_text(x + 7, y + 32, s, 12, "#1c1a14" if hue in ("#cc9417", REST) else "#ffffff", "start", 600) if w > width(s) + 14 else "") + "</g>")
            x += w + 2
        table.append([r["label"], *((f"{r['values'].get(k, 0)} (" if counts else "") + number(100 * r["values"].get(k, 0) / total, 0) + "%" + (")" if counts else "") for k, _, _ in parts)])
        y += 52
    return {"title": title, "svg": _svg(y, body, title), "note": note, "head": ["", *(name for _, name, _ in parts)], "rows": table}


def grid(title: str, columns: list[str], rows: list[str], cells: list[list[float]], digits: int = 2, lo: float | None = None, hi: float | None = None, corner: str = "", note: str = "", by_row: bool = False) -> dict:
    """Matrix of values, darker is larger. The number is always printed.

    ``by_row`` shades each row on its own scale, for rows that measure different things.
    """
    def span(values):
        flat = [v for v in values if v is not None]
        return min(flat) if lo is None else lo, max(flat) if hi is None else hi
    spans = [span(r) if by_row else span([v for q in cells for v in q]) for r in cells]
    left = min(138, max(width(r, 11) for r in rows) + 10)
    cw = (W - left) / len(columns)
    if max(width(word, 11) for c in columns for word in c.split()) > cw - 4:  # narrow columns: slanted names
        top = 0.8 * max(width(c, 11) for c in columns) + 16
        body = [f'<text x="{left + cw * (j + 0.5) + 3:.1f}" y="{top - 6:.1f}" font-size="11" fill="{SOFT}" text-anchor="start" transform="rotate(-55 {left + cw * (j + 0.5) + 3:.1f} {top - 6:.1f})">{escape(c)}</text>' for j, c in enumerate(columns)]
    else:
        heads = [_wrap(c, cw - 4, 11) for c in columns]
        top = 13 * max(map(len, heads)) + 8
        body = [_text(left + cw * (j + 0.5), top - 6 - 13 * (len(h) - 1 - i), t, 11, SOFT, "middle") for j, h in enumerate(heads) for i, t in enumerate(h)]
    if corner:
        body.append(_text(0, top - 6, corner, 11, SOFT))
    y = float(top)
    for name, row, (a, b) in zip(rows, cells, spans):
        lines_ = _wrap(name, left - 8, 11)
        h = max(28, 13 * len(lines_) + 8)
        for i, t in enumerate(lines_):
            body.append(_text(left - 7, y + h / 2 + 4 + 13 * (i - (len(lines_) - 1) / 2), t, 11, INK, "end"))
        for j, v in enumerate(row):
            if v is None:
                continue
            k = min(6, max(0, int(7 * (v - a) / ((b - a) or 1) * 0.9999)))
            body.append(f'<g><title>{escape(name)}, {escape(columns[j])}: {number(v, digits)}</title><rect x="{left + cw * j + 1:.1f}" y="{y + 1:.1f}" width="{cw - 2:.1f}" height="{h - 2}" rx="2" fill="{SEA[k]}"/>'
                        + _text(left + cw * (j + 0.5), y + h / 2 + 4, number(v, digits), 11, "#ffffff" if k >= 4 else INK, "middle") + "</g>")
        y += h
    return {"title": title, "svg": _svg(y + 4, body, title), "note": note, "head": [corner, *columns], "rows": [[n, *(number(v, digits) if v is not None else "" for v in r)] for n, r in zip(rows, cells)]}


def spread(title: str, groups: list[dict], unit: str = "", digits: int = 1, bins: int = 24) -> dict:
    """Distributions compared as small histograms on one shared scale: {label, values, hue?}. A tick marks the median."""
    pool = sorted(v for g in groups for v in g["values"])
    lo, hi = pool[0], pool[-1]
    if hi - lo < 1e-9:
        lo, hi = lo - 0.5, hi + 0.5
    x0, x1 = 6, W - 6
    sx = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)  # noqa: E731
    counts = []
    for g in groups:
        c = [0] * bins
        for v in g["values"]:
            c[min(bins - 1, int((v - lo) / (hi - lo) * bins))] += 1
        counts.append([n / len(g["values"]) for n in c])
    peak = max(max(c) for c in counts)
    y, body, table = 4.0, [], []
    for i, (g, c) in enumerate(zip(groups, counts)):
        hue, vs = g.get("hue", HUES[0]), sorted(g["values"])
        med = vs[len(vs) // 2] if len(vs) % 2 else 0.5 * (vs[len(vs) // 2 - 1] + vs[len(vs) // 2])
        body.append(_text(x0, y + 11, g["label"], 12, INK) + _text(x1, y + 11, f"mediana {number(med, digits)}", 11, SOFT, "end"))
        base = y + 58
        for k, q in enumerate(c):
            if q:
                h = 38 * q / peak
                body.append(f'<rect x="{x0 + (x1 - x0) * k / bins + 1:.1f}" y="{base - h:.1f}" width="{(x1 - x0) / bins - 2:.1f}" height="{h:.1f}" fill="{hue}"><title>{escape(g["label"])}: {number(100 * q, 1)}% entre {number(lo + (hi - lo) * k / bins, digits)} e {number(lo + (hi - lo) * (k + 1) / bins, digits)}</title></rect>')
        body.append(f'<line x1="{x0}" x2="{x1}" y1="{base}" y2="{base}" stroke="{GRID}" stroke-width="1"/><line x1="{sx(med):.1f}" x2="{sx(med):.1f}" y1="{base - 42}" y2="{base + 4}" stroke="{INK}" stroke-width="1.5"/>')
        q = lambda p: vs[min(len(vs) - 1, int(p * len(vs)))]  # noqa: E731
        table.append([g["label"], str(len(vs)), number(q(0.05), digits), number(med, digits), number(q(0.95), digits)])
        y = base + 14
    for v in ticks(lo, hi, 5):
        body.append(_text(min(max(sx(v), 12), W - 14), y + 2, number(v, decimals(ticks(lo, hi, 5))), 11, SOFT, "middle"))
    if unit:
        body.append(_text(x1, y + 17, unit, 11, SOFT, "end"))
    return {"title": title, "svg": _svg(y + (22 if unit else 8), body, title), "note": "", "head": ["", "n", "5%", "Mediana", "95%"], "rows": table}


FORMS = {"intervals": intervals, "bars": bars, "lines": lines, "shares": shares, "grid": grid, "spread": spread}


def chart(kind: str, **args) -> dict:
    """A chart as data (kind and arguments), which is what experiment files store."""
    return {"kind": kind, **args}


def draw(spec: dict) -> dict:
    """Turn stored data into SVG and an equivalent table."""
    args = {k: v for k, v in spec.items() if k != "kind"}
    return FORMS[spec["kind"]](**args)
