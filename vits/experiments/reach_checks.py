"""Checks of the seven proposed diffs, each one in a temporary copy of the repository. The engine here is never changed.

    python -m vits.experiments.reach_checks --days 60 --seeds 208 --jobs 4

For each diff: is it absent from this engine and does it still apply? Switched on, is the world the one the lab measured?
Switched off, is it the engine of today? Saved and reopened every quarter of the way, is it the same life?
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..compute.backend import ROOT
from . import eva_v04 as eva

PATCHES = ROOT / "reports" / "v04" / "propostas"
OUT = ROOT / "reports" / "v04" / "REACH_CHECKS.json"
SCENARIO = f"v03:{eva.ARMS['DOSSIE']}"
# diff: arm of the lab, switches that turn it on. The question has no switch and the bundle contains it: both act as soon as they are applied.
DIFFS = {"1-laco": ("I-laco", {"friend_bonds": 1.0}), "2-limiar": ("I-limiar", {"prospect_line": 0.20}), "3-porta": ("I-porta", {"discovery_slow": 1.0}), "4-admira": ("I-admira", {"admire_talk": 1.0}),
         "5-pergunta": ("I-pergunta", None), "6-procura": ("I-procura", {"admire_pull": 1.0}), "7-juntos": ("I-juntos", {"friend_bonds": 1.0, "admire_talk": 1.0, "admire_pull": 1.0})}
NO_SWITCH = ("5-pergunta", "7-juntos")
LIFE = '''
import hashlib, json, sys
from vits.simulation import engine, snapshot
from vits.simulation.scenario import build
scenario, over, days, arm, seed, parts = json.loads(sys.argv[1])
w = build(seed, "deep", scenario, over, trace=0)
if arm:
    from vits.experiments import reach_v04 as lab
    with lab.swapped(lab.ARMS[arm].get("swap", ()), w.content):
        engine.advance(w, w.time + days * 1440)
else:
    end = w.time + days * 1440
    for k in range(parts, 0, -1):
        engine.advance(w, w.time + (end - w.time) // k)
        if k > 1:
            w, _ = snapshot.load(json.loads(snapshot.to_json(w)))
# The switches are part of a saved world, so the whole digest cannot compare worlds with different switches: this looks at the lives.
lives = [[v.id, v.rel, v.stats["min"], v.memories] for _, v in sorted(w.vits.items())] + [w.story["bond"], w.story["tie"], w.story["log"]]
print(json.dumps([hashlib.sha256(json.dumps(lives, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16], len(engine.problems(w))]))
'''


def git(*args, cwd=ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf8")


def absent(patch: Path) -> dict:
    """A diff that applies forward and not backward is not in this engine."""
    return {"aplica": git("apply", "--check", str(patch)).returncode == 0, "ja_incorporado": git("apply", "--check", "-R", str(patch)).returncode == 0}


def life(job) -> list:
    where, over, days, arm, seed, parts = job
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", LIFE, json.dumps([SCENARIO, over, days, arm, seed, parts])], cwd=where, env={**os.environ, "PYTHONPATH": "."}, capture_output=True, text=True, encoding="utf8")
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return json.loads(r.stdout)


def run(days: int, seeds: list[int], jobs: int) -> dict:
    home = Path(tempfile.mkdtemp(prefix="vits_diffs_"))
    try:
        todo = {}
        for name, (arm, over) in DIFFS.items():
            copy = home / name
            for step in (git("clone", "-q", "--no-hardlinks", str(ROOT), str(copy)), git("apply", str(PATCHES / f"{name}.patch"), cwd=copy)):
                if step.returncode:
                    raise RuntimeError(step.stderr[-800:])
            for s in seeds:
                todo[name, s, "lab"], todo[name, s, "on"], todo[name, s, "saved"] = (ROOT, None, days, arm, s, 1), (copy, over, days, "", s, 1), (copy, over, days, "", s, 4)
                if name not in NO_SWITCH:
                    todo[name, s, "off"] = (copy, None, days, "", s, 1)
        for s in seeds:
            todo["motor", s, "on"], todo["motor", s, "saved"] = (ROOT, None, days, "", s, 1), (ROOT, None, days, "", s, 4)
        with ThreadPoolExecutor(min(jobs, 4)) as pool:
            got = dict(zip(todo, pool.map(life, todo.values())))
    finally:
        shutil.rmtree(home, ignore_errors=True)
    out = {"motor": {str(s): {"reabre_igual": got["motor", s, "on"] == got["motor", s, "saved"]} for s in seeds}}
    for name in DIFFS:
        out[name] = {**absent(PATCHES / f"{name}.patch"), "sementes": {str(s): {
            "ligado_igual_ao_laboratorio": got[name, s, "on"] == got[name, s, "lab"], "muda_a_vida": got[name, s, "on"] != got["motor", s, "on"],
            "desligado_igual_ao_motor": got[name, s, "off"] == got["motor", s, "on"] if name not in NO_SWITCH else None, "reabre_igual": got[name, s, "on"] == got[name, s, "saved"]} for s in seeds}}
    return {"commit": git("rev-parse", "HEAD").stdout.strip(), "cenario": SCENARIO, "dias": days, "sementes": seeds, "problemas": sum(x[1] for x in got.values()), "vidas": len(got), "diffs": out}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--seeds", type=int, nargs="+", default=[208])
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    d = run(a.days, a.seeds, a.jobs)
    a.out.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    for k, z in d["diffs"].items():
        print(k, z)
    bad = d["problemas"] or any(z.get("ja_incorporado") or not z.get("aplica", True) for z in d["diffs"].values()) or any(v is False for z in d["diffs"].values() for s in z.get("sementes", z).values() for k, v in s.items() if k != "muda_a_vida")
    print("vidas", d["vidas"], "problemas", d["problemas"], "FALHOU" if bad else "tudo confere")
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main())
