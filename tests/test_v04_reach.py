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
    assert lab.posed(OTAVIO, pose, seeds=4)[EVA]["romance"] < 0.02                        # no urge: almost never a step
    free, careful = (lab.posed(OTAVIO, pose, seeds=8, urge=EVA, over={"age_weight": k})[EVA]["romance"] for k in (0.0, 2.2))
    assert free > 0.8 > careful + 0.2


def test_losing_admiration_leaves_the_wish():
    before, that_day, later = lab.fallen(n=2)["valores"]
    assert that_day[2] < before[2] and that_day[3] < before[3] and that_day[0] == before[0] and later[0] > 0.8 * before[0]


def test_a_script_gives_the_same_answer_twice():
    a = [lab.scripted(201, EVA, OTAVIO, 3, "desabafar", 0.45, days=20) for _ in range(2)]
    assert a[0] == a[1] and feel(build(201, "deep", f"v03:{lab.GAME}", None, trace=0), EVA, OTAVIO, T.ATTACHMENT) == 0.0


def test_pairs_are_counted_by_life_and_not_by_day():
    from vits.experiments import reach_report as report, v04
    rows = v04.load("TUDO@exato")
    if not rows:
        pytest.skip("as vidas da confirmação não estão neste computador")
    d = report.diversity(report.map_of_pairs())
    assert d["novos"] == {p: n for p in d["novos"] if (n := sum(p in r["close"] for r in rows.values()))} and max(d["novos"].values()) <= len(rows)


# -- what the seven proposals would do, asked before anybody approves them -----------------------------------------------
def together(seed=300, over=None, **feel_of):
    """Eva and Otávio in the café in the evening, with what each one feels."""
    w = build(seed, "deep", f"v03:{lab.GAME}", over, trace=0)
    w.time += 13 * 60 + 30
    for a, b in ((EVA, OTAVIO), (OTAVIO, EVA)):
        r = w.vits[a].bond(b)
        for i, z in zip(lab.IX, feel_of.get(a[4:], (0.0, 0.6, 0.4, 0.6, 0.5, 0.0, 0.6))):
            r[i] = z
        lab.bring(w, a)
        lab.ensure(w, a, b)
    return w


def offered(w, a, b):
    _, every, _, _ = deciding.survey(w, w.vits[a])
    return {o.a.id for o in every if o.target == b}


def test_people_in_a_scene_are_really_in_the_same_room():
    w = together()
    assert {EVA, OTAVIO} <= set(w.at["lugar.cafe"]) and sum(EVA in xs for xs in w.at.values()) == 1
    assert options.approachable(w, w.vits[OTAVIO]) and "conversar" in offered(w, EVA, OTAVIO)


def test_the_question_as_drafted_would_ignore_a_limit():
    """The reason not to approve the fifth change as it is written: today a limit closes every romantic step."""
    w = together(eva=(0.0, 0.9, 0.4, 0.6, 0.5, 0.0, 0.6))                    # the fondest person there is the one she asks
    w.story["wait"][f"{EVA}>{OTAVIO}"] = w.time + 20 * 1440
    assert "perguntar_passado" not in offered(w, EVA, OTAVIO)
    with lab.swapped(("pergunta",), w.content):
        assert "perguntar_passado" in offered(w, EVA, OTAVIO)


@pytest.mark.parametrize("names", [("laco",), ("limiar",), ("porta",), ("admira",), ("procura",), ("laco", "admira", "procura")])
def test_the_other_proposals_keep_every_limit(names):
    want = (0.6, 0.6, 0.4, 0.6, 0.5, 0.0, 0.6)
    w = together(eva=want, otavio=want)
    w.story["urge"][f"{EVA}|{T.COURT}"] = [w.time, OTAVIO]
    romantic = {a.id for a in w.content.actions.values() if a.adult}
    with lab.swapped(names, w.content):
        assert offered(w, EVA, OTAVIO) & romantic
        w.story["wait"][f"{EVA}>{OTAVIO}"] = w.time + 20 * 1440
        assert not offered(w, EVA, OTAVIO) & romantic


def test_a_friendly_record_also_brings_the_habit_that_wears_affection_down():
    today = lab.scripted(200, "vit.nilo", "vit.luca", 3, "conversar", 0.45)[-1]
    after = lab.scripted(200, "vit.nilo", "vit.luca", 3, "conversar", 0.45, swap=("laco",))[-1]
    assert after[ATTACHMENT] > 0.1 > today[ATTACHMENT] and after[AFF] < today[AFF] - 0.2


def test_four_things_are_kept_apart_and_come_in_order():
    """What somebody could feel, what they know, whom they are drawn to and what they imagine doing."""
    w = build(0, "deep", f"v03:{lab.GAME}", None, trace=0)
    eva = w.vits[EVA]
    assert w.content.story.horizons[EVA]["open"]["f"] > 0 and not openness.includes(w, EVA, "f")          # could, and does not know
    w.story.setdefault("self", {})[EVA] = {"f": {"felt": 0.5, "known": True, "t": w.time, "by": ""}}
    assert clocks.may(w, eva, w.vits[BEATRIZ]) and eva.rel_to(BEATRIZ)[2] == 0 and BEATRIZ not in clocks.prospects(w, eva)   # knows, and is not drawn
    eva.bond(BEATRIZ)[2] = 0.5
    assert BEATRIZ in clocks.prospects(w, eva) and not clocks.urged(w, EVA)                                # drawn, and wants nothing yet


def test_teaching_and_favours_do_not_enter_the_weight_of_a_difference():
    d = lab.influence()["depois de doze aulas e um favor devido"]
    assert not d["muda para Eva"] and not d["muda para Beatriz"]


def test_stepping_back_costs_nobody_affection_or_respect():
    for x in lab.retreat(n=3).values():
        for side in ("quem_propôs", "quem_recuou"):
            a, b = x[side]["antes"], x[side]["no_dia"]
            assert b[1:6] == a[1:6] and b[0] <= a[0]


def test_nobody_is_changed_by_the_lab_in_whom_they_may_love():
    lists = lambda w: (w.content.story.drawn, w.content.story.horizons)  # noqa: E731
    plain = build(1, "deep", f"v03:{lab.GAME}", None, trace=0)
    for arm in lab.ARMS:
        assert lists(lab.world(arm, 1, trace=0)) == lists(plain)


def test_a_written_start_is_moved_only_between_people_who_may_love_and_are_not_a_couple():
    for how in ("apaga", "sorteia"):
        w = build(200, "deep", f"v03:{lab.GAME}", None, trace=0)
        before = {(a, b): w.vits[a].rel_to(b)[2] for a, b in (("vit.davi", "vit.ines"), ("vit.luca", "vit.nina"), ("vit.ivo", "vit.marta"))}
        x = lab.rewrite(w, how, 200)
        assert not set(x["apagados"]) & lab.OLD and len(x["escritos"]) in (0, len(x["apagados"]))
        assert all(w.vits[a].rel_to(b)[2] == z for (a, b), z in before.items())
        assert all(w.vits[a].rel_to(b)[2] == 0 for a, b in (p.split("|") for p in x["apagados"]))
        assert all(clocks.may(w, w.vits[a], w.vits[b]) and w.vits[a].adult and w.vits[b].adult for a, b in (p.split("|") for p in x["escritos"]))
    again = build(200, "deep", f"v03:{lab.GAME}", None, trace=0)
    assert lab.rewrite(again, "sorteia", 200) == x


def test_a_whole_written_record_moves_intact_and_leaves_strangers_behind():
    plain, gone, moved = lab.world("C0", 200, trace=0), lab.world("SEM-FICHA", 200, trace=0), lab.world("FICHA-SORTEADA", 200, trace=0)
    assert gone.lab["apagados"] == moved.lab["apagados"] and len(moved.lab["escritos"]) == len(moved.lab["apagados"]) and not set(gone.lab["apagados"]) & lab.OLD
    for p in gone.lab["apagados"]:
        a, b = p.split("|")
        assert not any(gone.vits[a].rel_to(b)) and f"{a}>{b}" not in gone.story["bond"] and f"{b}>{a}" not in gone.story["bond"]
    for p, q in zip(moved.lab["apagados"], moved.lab["escritos"]):
        (a, b), (c, d) = p.split("|"), q.split("|")
        for (x, y), (z, k) in (((a, b), (c, d)), ((b, a), (d, c))):
            assert moved.vits[z].rel_to(k) == plain.vits[x].rel_to(y) and moved.story["bond"].get(f"{z}>{k}") == plain.story["bond"].get(f"{x}>{y}")
    for w in (gone, moved):
        assert not engine.problems(w)
