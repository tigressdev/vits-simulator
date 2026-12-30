"""Small measurements of problems P3 and P4, straight from the functions of the game. No city runs here.

    python -m vits.experiments.v031_audit out.json
"""
from __future__ import annotations

import json
import sys

from .. import vocab as V
from ..psychology import drives
from ..simulation.scenario import build
from ..story import echo, roles

EVA = "vit.eva"
SHOW = ("justice", "autonomy", "knowledge", "affection", "wealth", "recognition", "security")


def pushes(free: float, change: dict[str, float]) -> dict[str, float]:
    w = build(1, "deep", "v03", {"drive_independence": free})
    v = w.vits[EVA]
    v.satiation = [0.0] * len(v.drives)
    for k, x in change.items():
        v.drives[V.DRIVE_IX[k]] = x
    p = drives.push(v, w.time, w.p, True)
    return {k: round(p[V.DRIVE_IX[k]], 4) for k in SHOW} | {"soma": round(sum(p), 4)}


def normalisation() -> dict:
    cases = {"como está": {}, "riqueza 0,50": {"wealth": 0.50}, "riqueza 0,65": {"wealth": 0.65}, "riqueza 0,80": {"wealth": 0.80}, "riqueza 0,95": {"wealth": 0.95},
             "EVA-W (riqueza 0,78, reconhecimento 0,70, segurança 0,45)": {"wealth": 0.78, "recognition": 0.70, "security": 0.45}}
    out = {}
    for name, change in cases.items():
        out[name] = {}
        for rule, free in (("v03", 0.0), ("meio", 0.5), ("v031", 1.0)):
            a, b = pushes(free, {}), pushes(free, change)
            out[name][rule] = {"empurrao": b, "mudanca_%": {k: round(100 * (b[k] / a[k] - 1), 1) if a[k] else None for k in a}}
    return out


def meaning() -> list[dict]:
    """Every memory with more than one person: what it says about each of them, before and after roles."""
    w = build(0, "deep", "v03:V31-M")
    out = []
    for vid in sorted(w.vits):
        v = w.vits[vid]
        for m in v.memories:
            if len(m["about"]) < 2:
                continue
            a, b = echo.sides(m)
            for who in m["about"]:
                x = roles.of(w, v, m, who)
                k, good, bad = roles.share(w, v, m, who)
                out.append({"de": vid, "texto": m["text"], "sobre": who, "papel": x["role"] if x else "sem papel", "antes": round(a - b, 3), "depois": round(k * (good - bad), 3)})
    return out


def views() -> list[dict]:
    """The same people asked what they remember about somebody, with and without roles. Only pairs where the answer moves."""
    w0, w1 = build(0, "deep", "v03:EVA-I"), build(0, "deep", "v03:EVA-I+V31-M")
    out = []
    for vid in sorted(w0.vits):
        who = sorted({o for m in w0.vits[vid].memories for o in m["about"]})
        for o in who:
            a, b = echo.recall(w0, w0.vits[vid], o), echo.recall(w1, w1.vits[vid], o)
            x, y = a.pos - a.neg, b.pos - b.neg
            if abs(x - y) >= 0.02:
                out.append({"de": vid, "sobre": o, "antes": round(x, 3), "depois": round(y, 3), "vira": x * y < 0})
    return sorted(out, key=lambda r: -abs(r["antes"] - r["depois"]))


def audit() -> dict:
    m = meaning()
    return {"normalizacao": normalisation(), "lembrancas_com_mais_de_uma_pessoa": len({(r["de"], r["texto"]) for r in m}), "papeis": m, "sem_papel": sum(r["papel"] == "sem papel" for r in m), "opinioes_que_mudam": views()}


if __name__ == "__main__":
    got = audit()
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf8", newline="\n") as f:
            json.dump(got, f, ensure_ascii=False, indent=1)
    for k, x in got["normalizacao"].items():
        print(k, {r: {n: z["mudanca_%"][n] for n in ("justice", "autonomy", "affection", "wealth", "soma")} for r, z in x.items()})
    print(got["lembrancas_com_mais_de_uma_pessoa"], got["sem_papel"], len(got["opinioes_que_mudam"]))
    for r in got["opinioes_que_mudam"][:14]:
        print(r)
