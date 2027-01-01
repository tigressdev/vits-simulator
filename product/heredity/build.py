"""Draws the portraits. Needs Node, only when the art changes: python -m product.heredity.build"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from vits.simulation.scenario import content_for

from . import EXPRESSIONS, model, profiles

HERE = Path(__file__).parent


def people() -> dict[str, dict]:
    return {k: {"house": v["house"], "parents": list(v.get("parents", ()))} for k, v in content_for("v03").vits.items()}


def main() -> None:
    who, cards = people(), content_for("v03").vits
    features = profiles(who)
    (HERE / "features.json").write_text(json.dumps(features, indent=2) + "\n", encoding="utf8", newline="\n")
    wardrobe = {x["id"]: x for x in json.loads((HERE / "wardrobe.json").read_text(encoding="utf8"))}
    models = [model(features[k], cards[k]["age"], cards[k]["gender"] == "f", wardrobe[k]["look"], x) | {"id": k, "colors": wardrobe[k]["colors"], "size": 128} for k in who for x in EXPRESSIONS]
    subprocess.run(["node", str(HERE / "draw.cjs"), str(HERE.parent / "assets/portraits")], input=json.dumps(models).encode(), check=True)
    print(f"{len(models)} portraits")


if __name__ == "__main__":
    main()
