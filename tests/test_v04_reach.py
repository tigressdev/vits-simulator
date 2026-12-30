"""The reachability audit (V0.4). What the lab may touch, and today's behaviour of each gate it reports.

The second half describes the engine as it is, not as it should be. If Helen approves a change, the matching
test is expected to change with it.
"""
import pytest

from vits.behavior import deciding, options
from vits.experiments import reach_v04 as lab
from vits.simulation import engine, snapshot
from vits.simulation.scenario import build
from vits.story import chemistry, clocks, moves, openness, terms as T
from vits.story.state import feel

EVA, BEATRIZ, OTAVIO = lab.EVA, lab.BEA, lab.OTA
AFF, FAM = 1, 6                                   # places in the order of ``eva_v04.IX``
ATTACHMENT, DISCLOSURE = 7, 10


# -- the lab leaves nothing behind -------------------------------------------------------------------------------------
def test_every_replacement_is_undone_even_after_an_error():
    w = build(0, "deep", f"v03:{lab.GAME}", None, trace=0)
    a, s = w.content.actions["perguntar_passado"], w.content.story.moves["perguntar_passado"]
    talk = w.content.actions["conversar"]
    look = lambda: (moves.after, moves.circle, clocks.prospects, openness.explore, openness.chemistry, deciding.carry_out, a.adult, options.interest, talk.bond, s.get("step"), s.get("reach"))  # noqa: E731
    before = look()
    with pytest.raises(RuntimeError), lab.swapped(("laco", "limiar", "porta", "admira", "procura", "pergunta"), w.content):
        assert look() != before
        raise RuntimeError
    assert look() == before


def test_a_common_life_is_the_same_before_and_after_the_lab():
    def life():
        w = build(3, "deep", "v03", None, trace=0)
        engine.run_days(w, 2)
        return snapshot.digest(w)
    before = life()
    lab.scripted(200, EVA, BEATRIZ, 3, "conversar", 0.45, days=10, swap=("laco", "admira", "pergunta"))
    lab.posed(EVA, {OTAVIO: (0.6, 0.4, 0.4, 0.3, 0.4, 0.0, 0.5)}, seeds=2, urge=OTAVIO)
    assert life() == before


@pytest.mark.parametrize("arm", list(lab.ARMS))
def test_conditions_respect_age_family_and_who_somebody_likes(arm):
    w = lab.world(arm, 200, trace=0)
    for a, b in lab.ARMS[arm].get("want", {}):
        assert w.vits[a].adult and w.vits[b].adult and clocks.may(w, w.vits[a], w.vits[b])
    assert not engine.problems(w)


def test_a_replacement_names_nobody():
    from pathlib import Path
    text = Path(lab.__file__).read_text(encoding="utf8")
    body = text[text.index("def _laco"):text.index("@contextmanager\ndef swapped")]
    assert "vit." not in body and "EVA" not in body and "BEA" not in body and "OTA" not in body


# -- the engine as it is today ---------------------------------------------------------------------------------------------
def test_talking_alone_builds_no_bond_and_no_admiration():
    end = lab.scripted(200, EVA, BEATRIZ, 3, "conversar", 0.45)[-1]
    assert end[AFF] > 0.7 and end[2] == 0.0 and end[ATTACHMENT] == end[DISCLOSURE] == 0.0


def test_admiring_somebody_brings_nobody_closer():
    pose = lambda adm: {BEATRIZ: (0.0, 0.4, adm, 0.35, 0.45, 0.0, 0.5)}  # noqa: E731
    low, high = (lab.posed(EVA, pose(k), seeds=6)[BEATRIZ] for k in (0.0, 0.8))
    assert low["conversa"] == high["conversa"] and low["confidência"] == high["confidência"]


def test_silence_wears_only_who_already_had_a_record():
    pose = (0.0, 0.35, 0.50, 0.35, 0.50, 0.0, 0.45)
    p = lab.scripted(200, EVA, OTAVIO, 3, "conversar", 0.45, pose=pose, stop=30, days=60)
    assert p[60][AFF] == p[30][AFF] and p[60][FAM] < p[30][FAM]
    p = lab.scripted(200, EVA, OTAVIO, 3, "conversar", 0.45, pose=(0.45, *pose[1:]), stop=30, days=60)
    assert p[60][AFF] < p[30][AFF]


def test_a_fixed_draw_closes_a_discovery_for_a_whole_life():
    w = build(0, "deep", f"v03:{lab.GAME}", None, trace=0)
    shut = next(s for s in range(100) if not setattr(w.rng, "seed", s) and chemistry.click(w, EVA, BEATRIZ) < 0.35)
    w.rng.seed = shut
    for _ in range(400):
        openness.explore(w, w.vits[EVA], w.vits[BEATRIZ], 0.9, 1.0, 0.45)
    assert not w.story.get("self", {}).get(EVA, {}).get("f", {}).get("known") and not clocks.may(w, w.vits[EVA], w.vits[BEATRIZ])


def test_with_what_eva_feels_on_the_first_day_no_hour_reaches_the_line():
    w = build(0, "deep", f"v03:{lab.GAME}", None, trace=0)
    for seed in range(60):
        w.rng.seed = seed
        w.compat.clear()
        assert all(lab.goal(w, a, b, 0.45, r) < lab.LINE for a, b in lab.FOUR for r in (0.0, 0.45, 0.80))


def test_wanting_is_not_acting():
    pose = {EVA: (0.6, 0.4, 0.4, 0.35, 0.45, 0.0, 0.5)}
    assert lab.posed(OTAVIO, pose, seeds=4)[EVA]["romance"] == 0                          # no urge, no step
    free, careful = (lab.posed(OTAVIO, pose, seeds=8, urge=EVA, over={"age_weight": k})[EVA]["romance"] for k in (0.0, 2.2))
    assert free > 0.8 > careful + 0.2


def test_losing_admiration_leaves_the_wish():
    before, that_day, later = lab.fallen(n=2)["valores"]
    assert that_day[2] < before[2] and that_day[3] < before[3] and that_day[0] == before[0] and later[0] > 0.8 * before[0]


def test_a_script_gives_the_same_answer_twice():
    a = [lab.scripted(201, EVA, OTAVIO, 3, "desabafar", 0.45, days=20) for _ in range(2)]
    assert a[0] == a[1] and feel(build(201, "deep", f"v03:{lab.GAME}", None, trace=0), EVA, OTAVIO, T.ATTACHMENT) == 0.0
