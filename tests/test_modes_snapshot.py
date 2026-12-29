"""Two modes over one state, versioned snapshots, replay and import from version 0.1."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import DAY, START, behaviour, simulate

from vits.simulation import control, engine, snapshot
from vits.simulation.scenario import build
from vits.simulation.world import DEEP, FEATURES, LITE

ROOT = Path(__file__).resolve().parents[1]
DEEP_ONLY = ("traits", "traits0", "drives", "drives0", "satiation", "habits", "self_image", "behaviour", "views", "stance", "fears", "urges", "emotions")


def deep_attributes(w):
    state = {v.id: {k: copy.deepcopy(getattr(v, k)) for k in DEEP_ONLY if k not in ("satiation", "emotions")} for v in w.vits.values()}
    clocks = {v.id: {k: (c.accumulated, c.threshold) for k, c in v.clocks.items()} for v in w.vits.values()}
    return state, clocks


def test_lite_is_a_documented_combination():
    assert set(LITE) == set(DEEP) == set(FEATURES)
    assert not any(LITE.values()) and all(DEEP.values())


def test_deep_attributes_survive_a_lite_season():
    w = simulate(2, "deep", 3)
    control.command(w, "mode", mode="lite")
    before = deep_attributes(w)
    memories = {v.id: [m for m in v.memories if m["src"] != "lite"] for v in w.vits.values()}
    engine.advance(w, w.time + 4 * DAY)
    assert deep_attributes(w) == before
    for v in w.vits.values():  # lite adds its own few memories, never erases the deep ones
        kept = {m["id"] for m in v.memories}
        assert sum(m["id"] in kept for m in memories[v.id]) >= min(len(memories[v.id]), 30)
    control.command(w, "mode", mode="deep")
    assert all(c.paused_at is None for v in w.vits.values() for c in v.clocks.values())
    engine.advance(w, w.time + 2 * DAY)
    assert engine.problems(w) == []


def test_paused_clocks_do_not_age():
    w = simulate(2, "deep", 1)
    v = w.vits["vit.ines"]
    control.command(w, "mode", mode="lite")
    before = {k: c.report(w.time) for k, c in v.clocks.items()}
    engine.advance(w, w.time + 5 * DAY)
    after = {k: c.report(w.time) for k, c in v.clocks.items()}
    for k in before:
        assert after[k]["paused"] and after[k]["accumulated"] == pytest.approx(before[k]["accumulated"])
    control.command(w, "mode", mode="deep")
    for k, c in v.clocks.items():
        assert c.report(w.time)["age_h"] == pytest.approx(before[k]["age_h"], abs=0.01)


def test_round_trip_through_both_modes_is_stable():
    """Switching back and forth in the same minute changes nothing at all."""
    a, b = simulate(7, "deep", 2), simulate(7, "deep", 2)
    for _ in range(3):
        control.set_mode(b, "lite")
        control.set_mode(b, "deep")
    engine.advance(a, a.time + DAY)
    engine.advance(b, b.time + DAY)
    assert behaviour(a) == behaviour(b)


@pytest.mark.parametrize("mode", ["lite", "deep"])
def test_saved_world_has_the_same_future(mode):
    w = simulate(9, mode, 2.37)
    text = snapshot.to_json(w)
    copy_, warnings = snapshot.load(text)
    assert warnings == [] and snapshot.digest(copy_) == snapshot.digest(w)
    assert snapshot.to_json(copy_) == text
    engine.advance(w, w.time + 2 * DAY)
    engine.advance(copy_, copy_.time + 2 * DAY)
    assert snapshot.digest(copy_) == snapshot.digest(w)


def test_synthetic_city_is_rebuilt_from_its_recipe():
    w = simulate(3, "deep", 0.6, scenario="sintetica:30/4")
    again, _ = snapshot.load(snapshot.to_json(w))
    engine.advance(w, w.time + 600)
    engine.advance(again, again.time + 600)
    assert snapshot.digest(w) == snapshot.digest(again)


def test_clone_is_independent():
    w = simulate(3, "deep", 1)
    before = snapshot.digest(w)
    c = snapshot.clone(w)
    engine.advance(c, c.time + DAY)
    assert snapshot.digest(w) == before != snapshot.digest(c)


@pytest.mark.parametrize("damage, message", [
    (lambda d: d["state"].update(time=1), "soma de verificação"),
    (lambda d: d.update(schema=99), "versão 99"),
    (lambda d: d.update(format="outro"), "não é um estado salvo"),
    (lambda d: d.pop("state"), "soma de verificação"),
])
def test_damaged_snapshots_are_refused_with_a_reason(damage, message):
    d = snapshot.dump(build(0, "lite"))
    damage(d)
    with pytest.raises(snapshot.SnapshotError, match=message):
        snapshot.load(d)
    with pytest.raises(snapshot.SnapshotError, match="JSON"):
        snapshot.load("{isto não é json")


def test_other_content_version_is_loaded_with_a_warning():
    d = snapshot.dump(build(0, "lite"))
    d["content"] = "0" * 16
    _, warnings = snapshot.load(d)
    assert len(warnings) == 1 and "outra versão" in warnings[0]


def test_session_is_replayed_from_its_commands():
    w = build(4, "deep")
    control.command(w, "autonomy", autonomy="hybrid", vit="vit.ines")
    end = START + 4 * DAY
    n = 0
    while not engine.advance(w, end):
        n += 1
        open_ = [o["id"] for o in w.pending["options"] if not o["blocked"]]
        control.command(w, "answer", option=open_[n % len(open_)] if n % 3 else "")
    control.command(w, "order", vit="vit.ines", act="ler")
    control.command(w, "mode", mode="lite")
    control.command(w, "drives", vit="vit.davi", drives={"justice": 0.2})
    while not engine.advance(w, end + DAY):
        control.command(w, "answer")
    again = control.replay(w.origin, w.commands, w.time)
    assert snapshot.digest(again) == snapshot.digest(w) and len(w.commands) >= 4


def test_refused_commands_leave_no_trace():
    w = build(0)
    before = snapshot.digest(w, ignore=())
    for op, args in (("mode", {"mode": "ultra"}), ("order", {"vit": "vit.ines", "act": "ler"}), ("drives", {"vit": "vit.lua", "drives": {"romance": 0.5}}),
                     ("drives", {"vit": "vit.ines", "drives": {"justice": 3}}), ("params", {"params": {"need_weight": 900}}), ("answer", {"option": "x"}),
                     ("teleporte", {}), ("switches", {"switches": {"telepatia": True}})):
        with pytest.raises(control.CommandError):
            control.command(w, op, **args)
    assert snapshot.digest(w, ignore=()) == before


def test_import_from_version_01(tmp_path):
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "legacy/v0.1/lab.py"), "deep", "3"], capture_output=True, cwd=tmp_path, check=True)
    old = json.loads(out.stdout.decode("utf8"))
    w, warnings = snapshot.load(old)
    assert warnings and w.crowns("casa.valenca") == old["caixa"]["Valença"] and w.crowns("casa.varela") == old["caixa"]["Varela"]
    assert w.vits["vit.ines"].body[0] == pytest.approx(old["pessoas"]["Inês"]["sono"])
    engine.run_days(w, 1)
    assert engine.problems(w) == []
