"""Scenes: possible without the player, open outcomes, consequences that last."""
from concurrent.futures import ProcessPoolExecutor

import pytest
from conftest import START, simulate

from vits.content import load
from vits.narrative import director
from vits.simulation import engine, snapshot
from vits.simulation.scenario import build

DONE = [s["id"] for s in load().seeds.values() if s["status"] == "implementada"]
PAIRS = [(s, st["id"], ch["id"]) for s in DONE for st in load().seeds[s]["stage"] for ch in st["choice"]]


def set_the_table(w, sid):
    """Gather exactly the cast of a scene in its place, as the director would."""
    from vits.behavior import activities
    from vits.society import schedule
    seed = w.content.seeds[sid]
    engine.advance(w, START + 200)
    cast = list(dict.fromkeys(seed["required"] + seed["guests"] + [st["actor"] for st in seed["stage"]]))
    st = w.scenes[sid]
    st["gid"] = schedule.gather(w, "cena", seed["place"], w.time, w.time + seed["minutes"], seed["title"], dict.fromkeys(cast, 6.0), sid)
    g = w.gatherings[st["gid"]]
    for x in cast:
        v = w.vits[x]
        activities.interrupt(w, v, "teste")
        g["present"].append(x)
        activities.perform(w, [v], w.content.actions["cena"], seed["place"], seed["minutes"], {"ref": st["gid"], "drives": {}})
    return seed, st


@pytest.mark.parametrize("sid, stage, choice", PAIRS)
def test_every_choice_works_and_leaves_a_mark(sid, stage, choice):
    w = build(0, "deep", trace=0)
    set_the_table(w, sid)
    before = snapshot.digest(w)
    memories = {v.id: len(v.memories) for v in w.vits.values()}
    director.resolve(w, sid, stage, choice, "teste")
    assert snapshot.digest(w) != before
    assert w.scenes[sid]["log"][-1]["choice"] == choice
    touched = sum(len(v.memories) != memories[v.id] for v in w.vits.values())
    facts = set(w.public) | set(w.flags) | {d["reason"] for d in w.debts}
    assert touched or facts, "a choice without consequence"
    engine.run_days(w, 0.4)
    assert engine.problems(w) == []


@pytest.mark.parametrize("sid", DONE)
def test_alternatives_lead_to_different_worlds(sid):
    seed = load().seeds[sid]
    for st in seed["stage"]:
        ends = set()
        for ch in st["choice"]:
            w = build(0, "deep", trace=0)
            set_the_table(w, sid)
            director.resolve(w, sid, st["id"], ch["id"], "teste")
            ends.add(snapshot.digest(w))
        assert len(ends) == len(st["choice"])


@pytest.mark.parametrize("sid", DONE)
def test_no_outcome_is_guaranteed_at_the_opening(sid):
    """The person in the scene has a preference, never a certainty."""
    from vits.behavior import choice as C
    w = build(0, "deep", trace=0)
    seed, _ = set_the_table(w, sid)
    st = seed["stage"][0]
    v = w.vits[st["actor"]]
    fit = [o for o in director.weigh(w, v, st) if not o["blocked"]]
    p = C.probabilities([o["score"] for o in fit], "softmax", w.p.temperature_scene * v._cache.temperature, 0, 1)
    assert len(fit) >= 2 and max(p) < 0.97 and all(o["why"] for o in fit)


def _story(seed):
    w = simulate(seed, "deep", 12, trace=0)
    assert all(x["by"] == "vit" for st in w.scenes.values() for x in st["log"])
    return {sid: tuple(x["choice"] for x in st["log"]) for sid, st in w.scenes.items() if st["log"]}


def test_story_happens_without_the_player():
    """Nobody plays, the scenes still open, and the same scene ends differently in other seeds."""
    with ProcessPoolExecutor(4) as pool:
        runs = list(pool.map(_story, range(4)))
    outcomes = {}
    for r in runs:
        for sid, path in r.items():
            outcomes.setdefault(sid, set()).add(path)
    assert {"prata_jantar", "duas_escrituras", "protesto_varela"} <= set(outcomes)
    assert sum(len(x) > 1 for x in outcomes.values()) >= 4


def test_scene_waits_for_a_missing_guest_then_gives_up():
    w = build(0, "deep")
    engine.advance(w, START + 200)
    sid = "prata_jantar"
    st = w.scenes[sid]
    from vits.society import schedule
    seed = w.content.seeds[sid]
    st["gid"] = schedule.gather(w, "cena", seed["place"], w.time, w.time + seed["minutes"], seed["title"], {}, sid)
    director.open_scene(w, sid, attempt=9)
    assert st["misses"] == 1 and st["state"] == "dormente" and w.chronicle[-1]["kind"] == "ausencia"


def test_outcome_text_is_never_told_before_it_happens():
    """Everyone in the news of a scene was in the room."""
    w = simulate(1, "deep", 9, trace=0)
    for e in w.chronicle:
        if e["kind"] == "cena" and "choice" in e.get("detail", {}):
            seed = w.content.seeds[e["detail"]["seed"]]
            assert set(e["vits"]) <= set(seed["required"]) | set(seed["guests"])
            assert e["detail"]["vit"] in e["vits"]


def test_explaining_never_changes_a_choice(monkeypatch):
    """Scores come from the exact numbers. Rounding, shortening or silencing the reasons moves nothing."""
    told = simulate(3, "deep", 12, trace=2)
    monkeypatch.setattr(director, "reasons", lambda w, c, terms: [])
    silent = simulate(3, "deep", 12, trace=0)
    paths = [{sid: [x["choice"] for x in st["log"]] for sid, st in w.scenes.items()} for w in (told, silent)]
    assert paths[0] == paths[1] and any(paths[0].values())
    assert [e["t"] for e in told.chronicle] == [e["t"] for e in silent.chronicle] and told.rng.to_dict() == silent.rng.to_dict()


def test_score_is_the_sum_of_every_contribution():
    w = build(0, "deep", trace=0)
    for sid in DONE:
        for st in w.content.seeds[sid]["stage"]:
            v = w.vits[st["actor"]]
            for terms, o in zip(director.contributions(w, v, st), director.weigh(w, v, st)):
                assert o["score"] == pytest.approx(sum(z[3] for z in terms), abs=1e-12)
                assert abs(o["score"] - sum(d["v"] for d in o["why"])) < 0.0005 * len(terms) + 0.005 * len(terms)
