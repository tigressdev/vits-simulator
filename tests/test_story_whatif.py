"""Two lives with one difference: what may be asked, and what the answer holds."""
import json

import pytest

from vits.experiments import whatif
from vits.story import trajectories as tr

GOOD = {"line": "B", "seed": 7, "days": 4, "a": {}, "b": {"branches": ["YI-C"]}}


@pytest.mark.parametrize("change", [
    {"line": "Z"}, {"seed": -1}, {"seed": True}, {"days": 0}, {"days": 61}, {"mode": "outro"}, {"line": "", "pair": []}, {"pair": ["vit.raul", "vit.raul"]}, {"pair": ["vit.lia", "vit.raul"]},
    {"b": {}}, {"b": {"branches": ["XX"]}}, {"b": {"segredo": 1}}, {"b": {"traits": {"honesty": 0.5}}}, {"b": {"who": "vit.raul", "traits": {"honesty": 2}}}, {"b": {"who": "vit.lia", "drives": {"romance": 0.5}}},
    {"b": {"bond": [{"from": "vit.lia", "to": "vit.raul", "attraction": 0.2}]}}, {"b": {"learn": [["vit.lia", "caso.ivo.yara"]]}}, {"b": {"memory": 9}},
    {"b": {"learn": [["vit.raul", "plantao.iris"]]}}, {"b": {"forget": [["vit.iris", "plantao.iris"]]}}])
def test_unclear_questions_are_refused_before_anything_runs(change):
    with pytest.raises(whatif.Unclear):
        whatif.check({**GOOD, **change})


def test_the_reserved_night_is_not_on_offer():
    o = json.dumps(whatif.options(), ensure_ascii=False)
    assert "plantao.iris" not in o and "caso.ivo.yara" in o


def test_the_same_question_has_the_same_answer_and_both_lives_are_whole():
    q = {**GOOD, "line": "C", "seed": 3, "b": {"branches": ["IR-B"]}}
    r = whatif.ask(q)
    assert r == whatif.ask(q) and not any(w["problems"] for w in r["worlds"]) and json.dumps(r)
    assert r["first_here"] and "Primeira diferença" in whatif.text(r)


def test_equal_worlds_never_part():
    side = {"scenario": "v03", "mode": "deep"}
    out = tr.fork(side, side, 3, 3, "B")
    assert out["first_anywhere"] is None and out["first_here"] is None and out["worlds"][0]["final"] == out["worlds"][1]["final"]
