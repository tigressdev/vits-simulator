"""Signatures of whole simulations, recorded before the engine was optimised for speed.

``python tests/golden.py`` compares the current engine with the stored ones and
``--write "reason"`` stores new ones; the reason is kept in the file, because a signature only
changes when somebody decided to change what the simulation does. Exponentials may differ in the last bit between C libraries, so signatures only
hold for the platform that recorded them; elsewhere the comparison is skipped.
"""
from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

FILE = Path(__file__).parent / "data" / "engine_digests.json"
RUNS = ([{"seed": s, "mode": m, "scenario": "porto_da_lua", "days": 9, "trace": t} for s, m, t in ((0, "deep", 0), (1, "deep", 0), (2, "deep", 0), (3, "deep", 2), (4, "deep", 1), (0, "lite", 0), (5, "lite", 2))]
        + [{"seed": 6, "mode": m, "scenario": "sintetica:60/4", "days": 4, "trace": 0} for m in ("deep", "lite")]
        + [{"seed": 7, "mode": "deep", "scenario": "porto_da_lua", "days": 30, "trace": 0}])


def where() -> dict:
    return {"system": platform.system(), "machine": platform.machine(), "python": ".".join(platform.python_version_tuple()[:2]), "compiler": platform.python_compiler()}


def signature(run: dict) -> str:
    from vits.simulation import engine, snapshot
    from vits.simulation.scenario import build
    w = build(run["seed"], run["mode"], run["scenario"], trace=run["trace"])
    engine.run_days(w, run["days"])
    return snapshot.digest(w)


def main() -> int:
    from concurrent.futures import ProcessPoolExecutor

    from vits.content import load
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(signature, RUNS))
    if "--write" in sys.argv:
        why = " ".join(sys.argv[sys.argv.index("--write") + 1:]).strip()
        if not why:
            print("Diga o motivo: python tests/golden.py --write \"o que mudou\"")
            return 2
        past = json.loads(FILE.read_text(encoding="utf8")).get("changes", []) if FILE.exists() else []
        FILE.parent.mkdir(exist_ok=True)
        FILE.write_text(json.dumps({"platform": where(), "content": load().hash, "changes": past + [{"content": load().hash, "why": why}],
                                    "runs": [r | {"digest": d} for r, d in zip(RUNS, got)]}, indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")
        print(f"{len(got)} assinaturas gravadas")
        return 0
    old = json.loads(FILE.read_text(encoding="utf8"))
    bad = [r for r, d in zip(old["runs"], got) if r["digest"] != d]
    print(f"{len(got) - len(bad)} de {len(got)} assinaturas iguais")
    for r in bad:
        print("  diferente:", {k: v for k, v in r.items() if k != "digest"})
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
