"""Records which source text each English entry translates.

    python -m product.localisation.fingerprints            lists entries whose source changed
    python -m product.localisation.fingerprints --write    accepts the current sources
"""
from __future__ import annotations

import json
import sys

from vits.experiments.v04 import ARMS
from vits.simulation.scenario import content_for

from . import EN, mark, pairs


def main() -> int:
    got = {k: mark(source) for k, source, _ in pairs(content_for("v03:" + ARMS["P-EVABEA"]["branches"]))}
    file = EN / "fingerprints.json"
    if "--write" in sys.argv:
        file.write_text(json.dumps(got, indent=0, sort_keys=True) + "\n", encoding="utf8", newline="\n")
        print(f"{len(got)} entries recorded")
        return 0
    old = json.loads(file.read_text(encoding="utf8"))
    changed = sorted(k for k in got.keys() | old.keys() if got.get(k) != old.get(k))
    print("\n".join(changed) or f"{len(got)} entries, all current")
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
