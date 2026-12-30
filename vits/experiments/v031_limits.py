"""Does anybody cross a limit under the complete V0.3.1 model? Counts limits set, and romantic acts or dates that came after them.

    python -m vits.experiments.v031_limits [lives] [days]
"""
from __future__ import annotations

import json
import sys

from ..simulation import engine
from ..simulation.clock import DAY
from ..simulation.scenario import build
from .v031 import FULL

WAYS = ("", "+EVA-A1", "+EVA-A4", "+EVA-S+EVA-B")


def crossings(seed: int, days: int) -> tuple[int, list]:
    """A limit set by A towards B forbids B's romantic acts towards A, and dates of the two that B proposed."""
    w = build(seed, "deep", f"v03:{FULL}{WAYS[seed % len(WAYS)]}")
    engine.run_days(w, days)
    acts, until, out, n = w.content.actions, {}, [], 0
    for e in w.story["log"]:
        if e["kind"] == "limite":
            n += 1
            k = (e["who"][1], e["who"][0])
            until[k] = max(until.get(k, 0), e["t"] + e["days"] * DAY)
        elif e["kind"] in ("contato", "recusa", "encontro"):
            k, act = tuple(e["who"][:2]), e.get("act", "")
            if until.get(k, 0) > e["t"] and (e["kind"] == "encontro" or (act in acts and acts[act].adult)):
                out.append([seed, round(e["t"] / DAY, 1), e["kind"], act, *k])
    return n, out


if __name__ == "__main__":
    lives, days = (int(x) for x in (sys.argv[1:] + ["16", "60"][len(sys.argv) - 1:])[:2])
    total, bad = 0, []
    for s in range(lives):
        n, x = crossings(s, days)
        total, bad = total + n, bad + x
    with open("reports/v031/LIMITS_CHECK.json", "w", encoding="utf8", newline="\n") as f:
        json.dump({"nota": "Observado. Modelo completo da V0.3.1, com três das condições de Eva.", "vidas": lives, "dias": days, "limites": total, "ultrapassagens": bad}, f, ensure_ascii=False, indent=1)
    print(total, "limites;", len(bad), "ultrapassagens", *bad[:10], sep="\n")
