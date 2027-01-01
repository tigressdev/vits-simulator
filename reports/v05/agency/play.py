"""The acceptance script of V0.5.1: a patient player who wants to know somebody, over two weeks.

python reports/v05/agency/play.py vit.beatriz vit.eva 1 2 3        characters, then seeds
The player asks for at most two things a day, in the same order for every pair. Nothing is forced; every line is read from the game.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3]))
from product import agency as A                                        # noqa: E402
from product.agency import catalogue as C, reach as R                  # noqa: E402
from product.api import game as G, views as X                          # noqa: E402
from product.localisation import words as W                            # noqa: E402
from vits.simulation import engine                                     # noqa: E402
from vits.story.state import tie                                       # noqa: E402

PLAN = ("exchange", "talk", "mentor", "meet", "interests", "event", "know", "coffee", "advice", "ambitions", "invite_home", "past", "help", "closer", "dinner", "auction", "debate", "appearance", "flirt", "date")
DAYS = 14


def play(a, b, seed, days=DAYS):
    w, meta = G.begin(a, "hybrid", seed, "base", False, "reference")
    rows, k, used, first = [], 0, set(), 0

    def go(**c):
        try:
            G.command(w, meta, c)
            return True
        except G.Refused:
            return False
    while w.time < 360 + days * 1440:
        if w.pending:
            go(type="answer", option="")
            continue
        if w.time >= G.end(meta):
            go(type="onward")
        me, x, hour = w.vits[a], w.vits[b], w.time % 1440
        mine = [i for i in A.state(meta)["queue"] if i["what"] not in ("meeting", "attend")]
        slot = (w.time // 1440, hour > 900)
        if 540 <= hour < 1230 and not mine and slot not in used and not meta["agency"]["errands"]:
            if not R.acquainted(w, me, x):
                used.add(slot)
                ways = C.page(w, meta, me, x)["paths"]                         # the ones on the page, from a different one each time
                p = ways[(seed + len(used)) % len(ways)] if ways else None
                if p:
                    go(type="intend", what=p["what"], target="" if p["what"] == "attend" else b, via=p["via"] or (p["choices"][0]["via"] if p["choices"] else ""))
            else:
                first = first or w.time
                menu = {m["id"]: m for g in C.page(w, meta, me, x)["groups"] for m in g["moves"]}
                for n in range(len(PLAN)):
                    what = PLAN[(k + n) % len(PLAN)]
                    m = menu.get(what)
                    if m and m["can"]:
                        used.add(slot)
                        k += n + 1
                        go(type="intend", what=what, target=b, via=m["choices"][0]["via"] if m["choices"] else "")
                        break
        if not w.pending and w.time < G.end(meta):
            go(type="advance", minutes=60)
        for d in meta["agency"]["done"]:
            if not any(d["id"] == r["id"] for r in rows):
                rows.append(d)
    assert not engine.problems(w), engine.problems(w)
    feel = lambda p, q: dict(zip(("affection", "trust", "attraction", "admiration", "respect", "resentment", "familiarity"), (round(z, 2) for z in w.vits[p].rel_to(q))))
    about = lambda p, q: sum(q in m["about"] and m["t"] > 360 for m in w.vits[p].memories)
    t = tie(w, a, b)
    return {"a": a, "b": b, "seed": seed, "met": X.P.stamp(first) if first else None, "asked": len(rows), "results": dict(Counter(r["result"] for r in rows)), "feels": {a: feel(a, b), b: feel(b, a)}, "memories": {a: about(a, b), b: about(b, a)},
            "self": {k: {g: round(z["felt"], 3) for g, z in v.items()} for k, v in w.story.get("self", {}).items() if k in (a, b)}, "tie": t and {"kind": t["kind"], "rung": t["rung"]}, "log": [{"when": "{weekday} {time}".format(**X.P.stamp(r["t"])), "day": r["t"] // 1440 + 1, "asked": r["label"], "result": r["result"], "text": r["text"]} for r in rows]}


if __name__ == "__main__":
    a, b, *seeds = sys.argv[1:]
    out = [play(a, b, int(s)) for s in seeds]
    Path(__file__).with_name(f"{a[4:]}-{b[4:]}-{seeds[0]}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    for r in out:
        print(r["seed"], r["results"], "met", r["met"] and r["met"]["weekday"] + " " + r["met"]["time"], r["feels"][b], "memories", r["memories"], "self", r["self"], r["tie"])
