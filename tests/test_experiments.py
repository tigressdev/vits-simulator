"""Statistics, charts, designs and the command line. Formulas are checked against NumPy and SciPy."""
import json
import random
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest
import scipy.stats as ss
from conftest import cached, simulate

from vits import vocab as V
from vits.experiments import catalogue, charts, metrics, report, stats
from vits.experiments.compare import compare
from vits.experiments.designs import WORK, transplant, work
from vits.experiments.runner import Pool, branch
from vits.simulation import engine, snapshot
from vits.simulation.scenario import build

ROOT = Path(__file__).resolve().parents[1]


# -- statistics -------------------------------------------------------------------------------------
def test_basic_statistics_match_scipy():
    rnd = random.Random(1)
    a, b = [rnd.gauss(0, 1) for _ in range(60)], [round(rnd.gauss(0, 1), 1) for _ in range(60)]  # b has ties
    assert stats.mean(a) == pytest.approx(np.mean(a)) and stats.sd(a) == pytest.approx(np.std(a, ddof=1))
    for q in (0.025, 0.3, 0.5, 0.99):
        assert stats.quantile(a, q) == pytest.approx(np.quantile(a, q))
    assert stats.pearson(a, b) == pytest.approx(ss.pearsonr(a, b).statistic) and stats.spearman(a, b) == pytest.approx(ss.spearmanr(a, b).statistic)
    assert stats.slope(a, b) == pytest.approx(ss.linregress(a, b).slope) and stats.ranks(b) == pytest.approx(list(ss.rankdata(b)))


def test_wilson_matches_scipy_at_the_edges_too():
    for k, n in ((0, 50), (50, 50), (17, 50), (1, 3), (200, 1000)):
        ci = ss.binomtest(k, n).proportion_ci(method="wilson")
        assert stats.wilson(k, n) == pytest.approx((ci.low, ci.high), abs=1e-6)


def test_bootstrap_interval_covers_the_true_mean():
    rnd = random.Random(5)
    hits = sum(lo <= 2.0 <= hi for lo, hi in (stats.interval([rnd.gauss(2, 1) for _ in range(40)], draws=400, seed=i) for i in range(200)))
    assert 0.88 <= hits / 200 <= 0.985  # nominal 95%


def test_paired_difference_is_more_precise_than_independent():
    rnd = random.Random(2)
    base = [rnd.gauss(0, 5) for _ in range(50)]
    a, b = base, [x + 1 + rnd.gauss(0, 0.2) for x in base]
    d = stats.paired(a, b)
    assert 0.8 < d["lo"] < 1.0 < d["hi"] < 1.2 and d["up"] == 1.0 and d["dz"] > 3
    with pytest.raises(ValueError):
        stats.paired([1, 2], [1])


def test_variance_split_recovers_known_sources():
    rnd = random.Random(3)

    def cells(pa, pb, pe, n=40):
        fa, fb = [rnd.gauss(0, 1) for _ in range(5)], [rnd.gauss(0, 1) for _ in range(5)]
        fa, fb = [x / np.std(fa) for x in fa], [x / np.std(fb) for x in fb]
        return {(a, b): [[pa * fa[a] + pb * fb[b] + pe * rnd.gauss(0, 1)] for _ in range(n)] for a in range(5) for b in range(5)}
    only_noise = stats.two_way(cells(0, 0, 1), root=False)
    assert only_noise["chance"] > 0.97
    mixed = stats.two_way(cells(2, 1, 1), root=False)  # variances 4, 1, 1
    assert mixed["a"] == pytest.approx(4 / 6, abs=0.12) and mixed["b"] == pytest.approx(1 / 6, abs=0.1) and mixed["ab"] < 0.03
    assert sum(mixed[k] for k in ("a", "b", "ab", "chance")) == pytest.approx(1)


def test_recognition_is_chance_for_identical_people_and_perfect_for_opposites():
    rnd = random.Random(4)
    same = [{k: [rnd.random() for _ in range(4)] for k in "abcde"} for _ in range(200)]
    assert abs(stats.recognise(same)["accuracy"] - 0.2) < 0.05
    far = [{k: [float(i == j) + rnd.gauss(0, 0.05) for j in range(5)] for i, k in enumerate("abcde")} for _ in range(10)]
    assert stats.recognise(far)["accuracy"] == 1.0


def test_gini_and_distance_known_values():
    assert metrics.gini([5, 5, 5]) == pytest.approx(0) and metrics.gini([0, 0, 0, 1]) == pytest.approx(0.75) and metrics.gini([]) == 0
    assert metrics.js_distance([1, 0], [1, 0]) == 0 and metrics.js_distance([1, 0], [0, 1]) == pytest.approx(1)
    p, q = [0.2, 0.5, 0.3], [0.1, 0.1, 0.8]
    from scipy.spatial.distance import jensenshannon
    assert metrics.js_distance(p, q) == pytest.approx(jensenshannon(p, q, base=2))


# -- charts --------------------------------------------------------------------------------------------
def test_numbers_are_written_the_brazilian_way():
    assert charts.number(1234.5, 1) == "1.234,5" and charts.number(-0.004, 2) == "0,00" and charts.number(-3.2, 1) == "−3,2" and charts.number(2, 1, True) == "+2,0" and charts.number(float("nan")) == "sem valor"


def test_ticks_are_round_and_inside_the_range():
    rnd = random.Random(6)
    for _ in range(300):
        lo = rnd.uniform(-1e4, 1e4) * rnd.choice((1e-4, 1, 100))
        hi = lo + abs(rnd.uniform(1e-3, 1e4))
        t = charts.ticks(lo, hi)
        assert 2 <= len(t) <= 7 and all(lo - 1e-6 * (hi - lo) <= x <= hi + 1e-6 * (hi - lo) for x in t)


SAMPLES = (
    charts.chart("intervals", title="A & B <x>", rows=[{"label": "um nome bem comprido que quebra", "value": 1.0, "lo": 0.5, "hi": 1.5}, {"label": "b", "value": -1.0, "lo": -2, "hi": 0}], zero=True, unit="u"),
    charts.chart("bars", title="t", rows=[{"label": "a", "value": 0.0}, {"label": "b", "value": 3.0, "lo": 2.0, "hi": 4.0}], reference=["acaso", 1.0]),
    charts.chart("lines", title="t", x=[1, 2, 3], series=[{"label": "a", "y": [1, 2, 3]}, {"label": "b", "y": [3, 2, 1], "lo": [2, 1, 0], "hi": [4, 3, 2]}]),
    charts.chart("lines", title="constante", x=[1, 2], series=[{"label": "a", "y": [5, 5]}]),
    charts.chart("shares", title="t", rows=[{"label": "a", "values": {"x": 3, "y": 0}}, {"label": "vazia", "values": {}}], parts=[("x", "X", "#008a72"), ("y", "Y", "#c24a2c")]),
    charts.chart("grid", title="t", columns=["uma coluna", "b"], rows=["a", "b"], cells=[[1, None], [2, 3]]),
    charts.chart("grid", title="t", columns=[f"imprevisibilidade{i}" for i in range(8)], rows=["a"], cells=[list(range(8))], by_row=True),
    charts.chart("spread", title="t", groups=[{"label": "a", "values": [1, 2, 2, 3]}, {"label": "b", "values": [2, 2, 2]}]),
    charts.chart("spread", title="um valor só", groups=[{"label": "a", "values": [2, 2]}]))


@pytest.mark.parametrize("spec", SAMPLES, ids=lambda s: s["kind"])
def test_charts_are_valid_svg_with_table(spec):
    c = charts.draw(json.loads(json.dumps(spec)))  # stored results travel through JSON
    root = ET.fromstring(c["svg"])
    assert root.attrib["role"] == "img" and root.attrib["aria-label"] == spec["title"] and "nan" not in c["svg"].lower()
    width, height = (float(x) for x in root.attrib["viewBox"].split()[2:])
    for e in root.iter():
        for k in ("x", "x1", "x2", "cx"):
            if k in e.attrib:
                assert -1 <= float(e.attrib[k]) <= width + 1, (e.tag, e.attrib)
        for k in ("y", "y1", "y2", "cy"):
            if k in e.attrib:
                assert -1 <= float(e.attrib[k]) <= height + 1, (e.tag, e.attrib)
    assert c["rows"] and all(len(r) == len(c["head"]) for r in c["rows"])


# -- designs ---------------------------------------------------------------------------------------------
def test_transplant_moves_the_mind_and_nothing_else():
    a, b = build(0), build(0, tweak=lambda w: transplant(w, "vit.iris", "vit.tomas"))
    x, y, d = a.vits["vit.iris"], b.vits["vit.iris"], a.vits["vit.tomas"]
    assert y.traits == d.traits and y.drives == d.drives
    assert (y.house, y.home, y.job, y.body, y.faith, y.politics, y.rel, y.age) == (x.house, x.home, x.job, x.body, x.faith, x.politics, x.rel, x.age)
    assert all(a.vits[k].to_dict() == b.vits[k].to_dict() for k in a.vits if k != "vit.iris")


def test_every_worker_is_deterministic_and_healthy():
    jobs = [{"do": "cross", "seed": 1, "slot": "vit.nina", "donor": "vit.nilo", "days": 2}, {"do": "remembering", "seed": 1, "memory": True, "days": 6}, {"do": "lineage", "seed": 1, "families": 200},
            {"do": "heirs", "seed": 1, "people": 30, "days": 1}, {"do": "roof", "cost": 1.0, "policies": ["condicional"] * 6, "seeds": 5, "rounds": 20}, {"do": "roof", "cost": 1.0, "cast": True, "seeds": 5, "rounds": 20},
            {"do": "ballot", "seed": 1, "mode": "lite"}, {"do": "blow", "seed": 1, "house": "casa.prado", "bill": 60, "days": 3}, {"do": "fortunes", "seed": 1, "people": 30, "days": 5},
            {"do": "nights", "seed": 1, "vit": "vit.ines", "bed": "cama_premium", "sensitivity": 0.8, "noise": 0.9, "days": 2}, {"do": "morris", "seed": 1, "params": {"need_weight": 5.0}, "days": 1}]
    with Pool(6) as pool:
        first, again = pool.map(work, jobs), pool.map(work, jobs)
    for j, a, b in zip(jobs, first, again):
        assert a == b, j["do"]
        assert not a.get("problems"), (j["do"], a.get("problems"))
    assert set(WORK) >= {j["do"] for j in jobs}


def test_parallel_equals_serial():
    jobs = [{"seed": s, "mode": m, "days": 1} for s in (0, 1) for m in ("lite", "deep")]
    with Pool(4) as pool:
        together = pool.map(branch, jobs)
    for j, r in zip(jobs, together):
        alone = branch(j)
        assert {k: v for k, v in alone.items() if k != "seconds"} == {k: v for k, v in r.items() if k != "seconds"}


def test_the_probe_reads_without_touching():
    w = simulate(0, "deep", 1.5)
    before = snapshot.digest(w)
    out = metrics.probe(w)
    assert snapshot.digest(w) == before and out["n"] > 5 and out["flips"]["needs"] > 0


def test_counters_restart_from_the_branch_point():
    w = simulate(0, "deep", 1)
    metrics.restart(w)
    engine.run_days(w, 1)
    p = metrics.person(w, w.vits["vit.ines"])
    assert w.vits["vit.ines"].stats["clock"] <= 1440 and 10 < p["decisions"] < 60 and all(0 <= x <= 100 for x in p["needs"])
    assert sum(p["profile"]) == pytest.approx(1, abs=0.001)


def test_comparison_uses_the_same_people_and_can_start_now():
    w = simulate(4, "deep", 1)
    out = compare(4, 1, 1, {}, snapshot.dump(w), "vit.nilo")
    assert out["from_now"] and out["problems"] == [] and len(out["people"]) == 30 and out["vit"]["id"] == "vit.nilo"
    assert {r["id"] for r in out["rows"]} >= {"entropy", "need_mean"} and all(0 <= p["distance"] <= 1 for p in out["people"])


def test_catalogue_covers_every_question():
    ids = [s.id for s in catalogue.SPECS]
    assert ids[:17] == [f"EXP-{i:02d}" for i in range(1, 17)] + ["EXP-S"]
    for s in catalogue.SPECS:
        assert s.question.endswith("?") and s.quick <= s.live_limit <= s.full or s.id in ("EXP-06",)
        a, b = s.jobs(2, True), s.jobs(2, True)
        assert a == b and all(j["do"] in WORK for j in a)
        json.dumps(a)


def test_morris_moves_one_parameter_at_a_time():
    jobs = [j for j in catalogue.morris_jobs(3, False) if j["seed"] % 2 == 0]
    meta = cached().content.param_meta
    for t in range(3):
        path = [j for j in jobs if j["trajectory"] == t]
        assert len(path) == len(catalogue.KNOBS) + 1
        for a, b in zip(path, path[1:]):
            changed = [k for k in catalogue.KNOBS if a["params"][k] != b["params"][k]]
            assert changed == [b["moved"]]
        for j in path:
            assert all(meta[k]["range"][0] - 1e-6 <= x <= meta[k]["range"][1] + 1e-6 for k, x in j["params"].items())


def test_a_quick_experiment_runs_and_its_report_is_readable(tmp_path):
    spec = catalogue.BY_ID["EXP-06"]
    r = catalogue.run(spec, 10, live=False)
    data = report.write(tmp_path, {"EXP-06": r})
    html = (tmp_path / "experiments.html").read_text(encoding="utf8")
    assert data["experiments"]["EXP-06"]["runs"] == 21 and "<svg" in html and "<script" not in html and spec.title in html
    shown = catalogue.listing(tmp_path.parent)  # no results there
    assert all(e["result"] is None for e in shown["experiments"])


def test_results_of_another_version_are_not_mixed(tmp_path):
    r = catalogue.run(catalogue.BY_ID["EXP-06"], 5, live=False)
    report.write(tmp_path, {"EXP-06": r})
    path = tmp_path / catalogue.RESULTS
    data = json.loads(path.read_text(encoding="utf8"))
    data["made_with"]["content"] = "outro"
    data["experiments"]["EXP-01"] = {"fake": 1}
    path.write_text(json.dumps(data), encoding="utf8")
    assert list(report.write(tmp_path, {"EXP-06": r})["experiments"]) == ["EXP-06"]


# -- command line -----------------------------------------------------------------------------------------------
def cli(*args, cwd=ROOT):
    return subprocess.run([sys.executable, "-m", "vits", *args], capture_output=True, text=True, encoding="utf8", cwd=cwd, timeout=240)


def test_command_line_simulates_saves_and_replays(tmp_path):
    out = tmp_path / "fim.json"
    r = cli("run", "--seed", "3", "--days", "1", "--out", str(out))
    assert r.returncode == 0 and "integridade" in r.stdout and "ok" in r.stdout, r.stderr
    w, warnings = snapshot.load(out.read_text(encoding="utf8"))
    assert warnings == [] and w.time == 360 + 1440 and snapshot.digest(w) in r.stdout
    session = {"format": "vits.session", "content": w.content.hash, "origin": w.origin, "commands": [], "until": w.time, "digest": snapshot.digest(w)}
    (tmp_path / "s.json").write_text(json.dumps(session), encoding="utf8")
    assert cli("replay", str(tmp_path / "s.json")).returncode == 0
    session["digest"] = "0" * 16
    (tmp_path / "s.json").write_text(json.dumps(session), encoding="utf8")
    assert cli("replay", str(tmp_path / "s.json")).returncode == 1


def test_command_line_help_and_lists():
    assert "comando" in cli("--help").stdout
    r = cli("experiment")
    assert r.returncode == 2 and "EXP-10" in r.stdout
    assert cli("--version").stdout.startswith("VITS 0.2")


def test_installation_check_passes():
    r = cli("check")
    assert r.returncode == 0 and "FALHOU" not in r.stdout and r.stdout.count("ok ") == 6, r.stdout + r.stderr


def test_vocabulary_used_by_reports_exists():
    assert all(V.pt(k) for k in (*V.NEEDS, *V.DRIVES, *V.TRAITS))
