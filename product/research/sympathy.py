"""Where do sympathies come from? Takes the first evening apart, term by term. python -m product.research.sympathy"""
from __future__ import annotations

from random import Random

from vits import vocab as V
from vits.simulation import engine

from .. import civic
from ..api import game as G
from ..localisation import words as W

TERMS = ("values", "gains", "leader", "authority", "route")


def parts(w, route: str, m: civic.Model) -> dict[str, list[dict]]:
    here, rent, out = civic.ROUTES.index(route), civic.PLANS[route][2], {}
    for k, v in sorted(w.vits.items()):
        if not v.adult or not v.politics:
            continue
        x, rows = civic._person(w, v, m, {}, rent), []
        for i, leader in enumerate(civic.LEADS):
            r, voice = v.rel.get(leader, [0] * 7), w.vits[leader].traits[V.TRAIT_IX["assertiveness"]]
            rows.append({"values": x["values"][i], "gains": x["gains"][i], "leader": m.reputation * voice * (r[V.RESPECT] + r[V.ADMIRATION] + r[V.TRUST]) / 3,
                         "authority": .13 * x["tradition"] * (i == 0) + .12 * x["rules"] * (i == here), "route": m.mandate * (i == here)})
        out[k] = rows
    return out


def count(rows: dict, m: civic.Model, without: str = "", draws: int = 200) -> list[float]:
    """Average evening: how many people would back each movement, over the daily luck."""
    out = [0] * 4
    for n in range(draws):
        for k, r in rows.items():
            rng = Random(f"{n}-{k}")
            s = [sum(v for t, v in x.items() if t != without) + rng.uniform(-.27, .27) for x in r]
            i = max(range(3), key=s.__getitem__)
            out[i if s[i] >= m.threshold else 3] += 1
    return [round(x / draws, 1) for x in out]


def main() -> None:
    for name, m in civic.MODELS.items():
        for route in civic.ROUTES:
            w, _ = G.begin("vit.eva", "autonomous", 42, "base", False, "reference")
            engine.advance(w, civic.HOUR)
            rows = parts(w, route, m)
            means = {t: [round(sum(r[i][t] for r in rows.values()) / len(rows), 3) for i in range(3)] for t in TERMS}
            print(f"\n{name}, {route}: mean weight per term, for", ", ".join(civic.MOVEMENTS[:3]))
            for t in TERMS:
                print(f"  {t:10}", means[t], "| without it:", count(rows, m, t))
            print("  everything", count(rows, m))
    alone = {t: sum(x["values"][t] >= max(x["values"]) for x in (civic._person(w, v, m, {}, 0) for v in w.vits.values() if v.adult and v.politics)) for t in range(3)}
    print("\nclosest movement by values alone:", {civic.MOVEMENTS[i]: n for i, n in alone.items()})
    print("property axis above zero:", sum(v.politics["property"] > 0 for v in w.vits.values() if v.adult and v.politics), "of 25;", "regime above zero:", sum(v.politics["regime"] > 0 for v in w.vits.values() if v.adult and v.politics))
    assert len(W.PEOPLE) == 30


if __name__ == "__main__":
    main()
