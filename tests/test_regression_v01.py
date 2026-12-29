"""The original package is intact, still runs, and its people are still here."""
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from vits.content import load

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "legacy" / "v0.1"


def test_original_files_are_untouched():
    listed = dict(reversed(line.split(maxsplit=1)) for line in (ROOT / "legacy/SHA256SUMS_v0.1.txt").read_text(encoding="utf8").splitlines() if line.strip())
    listed = {Path(k.strip().lstrip("*")).name: v for k, v in listed.items()}
    assert len(listed) == 13 and set(listed) == {p.name for p in OLD.iterdir() if p.is_file()}
    for name, digest in listed.items():
        assert hashlib.sha256((OLD / name).read_bytes()).hexdigest() == digest, name


@pytest.fixture(scope="module")
def old(tmp_path_factory):
    folder = tmp_path_factory.mktemp("v01") / "copia"
    shutil.copytree(OLD, folder)
    return folder


def run(folder, *args):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, *args], cwd=folder, env=env, capture_output=True, text=True, encoding="utf8", timeout=300)


def test_original_checks_still_pass(old):
    out = run(old, "check.py")
    assert out.returncode == 0, out.stderr


def test_original_lite_result_is_reproduced(old):
    """47 cooperative, 0 concession, 3 ties over 50 seeds: the baseline of the audit."""
    code = "import lab, collections, json; print(json.dumps(collections.Counter(lab.run(s, 'lite')['resultado'] for s in range(50))))"
    out = run(old, "-c", code)
    assert Counter(json.loads(out.stdout)) == Counter({"cooperativa": 47, "adiamento": 3})


def test_the_thirty_people_are_preserved():
    with (OLD / "elenco.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    people = {v["name"]: v for v in load().vits.values()}
    houses = {h: load().houses[h]["name"] for h in load().houses}
    assert len(rows) == 30 and {r["nome"] for r in rows} == set(people)
    for i, r in enumerate(rows):
        v = people[r["nome"]]
        assert v["age"] == int(r["idade"]), r["nome"]
        assert houses[v["house"]] == ("Valença", "Varela", "Monteiro", "Salles", "Prado")[i // 6]


def test_the_old_kinship_is_preserved():
    parents = {1: [0], 2: [0], 3: [1], 4: [1], 5: [2], 8: [6, 7], 9: [6, 7], 10: [6, 7], 11: [8], 13: [12], 14: [13], 15: [13], 16: [13], 17: [12], 19: [18],
               21: [19, 20], 22: [19, 20], 23: [18], 25: [24], 26: [24], 27: [25], 28: [25], 29: [26]}
    with (OLD / "elenco.csv").open(encoding="utf8") as f:
        names = [r["nome"] for r in csv.DictReader(f, delimiter=";")]
    people = {v["name"]: v for v in load().vits.values()}
    ids = [people[n]["id"] for n in names]
    for child, who in parents.items():
        assert {ids[p] for p in who} <= set(people[names[child]]["parents"]), names[child]
