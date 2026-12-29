"""Numbers taken from a world with a story: day by day while it runs, or once at the end."""
from __future__ import annotations

from ..simulation.clock import day_of
from . import bonds
from .state import tie


def watch(w, pairs) -> None:
    """Ask for a daily row about some pairs of people."""
    w.story["days"] = {"pairs": [list(p) for p in pairs], "rows": []}


def track(w) -> None:
    rows = []
    for a, b in w.story["days"]["pairs"]:
        t = tie(w, a, b)
        rows.append([bonds.full(w, a, b), bonds.full(w, b, a), t["climate"] if t else "", t["tension"] if t else 0.0, t["rung"] if t else 0])
    w.story["days"]["rows"].append([day_of(w.time), rows])
