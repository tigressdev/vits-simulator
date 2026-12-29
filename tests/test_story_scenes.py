"""Story layer: every branch composes, and no romantic dimension ever touches a minor or a relative."""
import pytest

from vits.simulation import engine
from vits.simulation.scenario import build
from vits.story import bonds, overlay, terms as T

BRANCHES = overlay.catalogue()


@pytest.mark.parametrize("branch", list(BRANCHES))
def test_every_branch_composes(branch):
    c = overlay.compose(overlay.parse("v03:" + "+".join([*BRANCHES[branch].get("requires", []), branch])))
    assert c.story.scenes


def test_scenes_only_ask_required_or_invited_people_to_choose():
    for s in overlay.compose().story.scenes.values():
        assert {st["actor"] for st in s["stage"]} <= {*s["required"], *s["guests"]}, s["id"]


def test_family_bonds_never_gain_a_romantic_dimension():
    w = build(1, "deep", "v03")
    pairs = [("vit.gael", "vit.sol"), ("vit.sol", "vit.gael"), ("vit.otavio", "vit.ines")]
    for a, b in pairs:
        bonds.wound(w, a, b, 0.1)   # any write opens the record
        assert not bonds.courtable(w, a, b)
    for _ in range(30):
        bonds.daily(w)
    for a, b in pairs:
        x = w.story["bond"][f"{a}>{b}"]
        assert x[T.COMMITMENT] == x[T.DESIRE] == x[T.JEALOUSY] == 0.0


def test_a_story_run_keeps_its_integrity():
    w = build(2, "deep", "v03")
    engine.run_days(w, 21)
    assert engine.problems(w) == []


@pytest.mark.parametrize("scenario", ["v03:YI-D+NG-C+T-A+AT-B+K1+L1+O-C", "v03:YI-C+NG-F+T-B+AT-D+K2+L2+O-E", "v03:NG-E+T-C+N-G+K3+L3+O-D+O-F"])
def test_branches_together_run_without_breaking_a_rule(scenario):
    """Composition alone does not prove a branch: strangers, visitors and secrets only meet while it runs."""
    w = build(0, "deep", scenario)
    engine.run_days(w, 24)
    assert engine.problems(w) == []
