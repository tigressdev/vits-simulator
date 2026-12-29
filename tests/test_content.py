"""Story data: identity, genealogy, age rules, references and readable validation errors."""
import re

import pytest
from conftest import content_copy

from vits import vocab as V
from vits.content import validate


def test_shipped_content_is_valid():
    assert validate(content_copy()) == []


def test_five_families_of_six():
    c = content_copy()
    assert [h["name"] for h in c.houses.values()] == ["Valença", "Varela", "Monteiro", "Salles", "Prado"]
    assert {h: sum(v["house"] == h for v in c.vits.values()) for h in c.houses} == dict.fromkeys(c.houses, 6)


def test_every_vit_has_a_complete_profile():
    for v in content_copy().vits.values():
        assert set(v["traits"]) == set(V.TRAITS)
        assert sum(x >= 0.5 for x in v["drives"].values()) >= 1, v["id"]
        assert len(v["memory"]) >= 3 and v["fear"] and v["want"] and v["milestone"]
        for field in ("role", "bio", "public", "secret", "contradiction", "hook", "humor", "aspiration", "education", "voice"):
            assert len(v[field]) > 3, (v["id"], field)
        assert ("politics" in v) == (v["age"] >= 18)


def test_no_two_people_share_a_profile():
    """Version 0.1 had 28 distinct decision profiles for 30 people."""
    c = content_copy()
    assert len({tuple(v["traits"].values()) for v in c.vits.values()}) == 30
    assert len({tuple(sorted(v["drives"].items())) for v in c.vits.values()}) == 30
    assert len({v["bio"] for v in c.vits.values()}) == 30


def test_genealogy_is_consistent():
    c = content_copy()
    for v in c.vits.values():
        for p in v["parents"]:
            assert c.vits[p]["age"] - v["age"] >= 15
        seen, layer = set(), list(v["parents"])
        while layer:  # nobody is their own ancestor
            p = layer.pop()
            assert p != v["id"]
            if p not in seen:
                seen.add(p)
                layer += c.vits[p]["parents"]


def test_shared_memories_point_to_people_old_enough():
    c = content_copy()
    for v in c.vits.values():
        for m in v["memory"]:
            for other in m["about"]:
                assert c.vits[other]["age"] * 365.25 > m["days_ago"], (v["id"], other, m["text"])


def test_minors_have_no_romance_vote_or_salary():
    c = content_copy()
    minors = [v for v in c.vits.values() if v["age"] < 18]
    assert len(minors) >= 5
    for v in minors:
        assert v["drives"].get("romance", 0) == 0 and "politics" not in v and "job" not in v
        assert not any(b.get("attraction") for b in v["bonds"].values())
    for v in c.vits.values():
        for other, b in v["bonds"].items():
            assert not (b.get("attraction") and c.vits[other]["age"] < 18)


def test_seed_catalogue():
    c = content_copy()
    done = [s for s in c.seeds.values() if s["status"] == "implementada"]
    assert len(c.seeds) >= 20 and len(done) >= 5
    for wanted in ("prata_jantar", "duas_escrituras", "protesto_varela", "vespera_urna", "conta_vencida"):
        assert c.seeds[wanted]["status"] == "implementada"
    for s in done:
        assert all(len(st["choice"]) >= 2 for st in s["stage"])
        outcomes = [ch["outcome"] for st in s["stage"] for ch in st["choice"]]
        assert len(set(outcomes)) == len(outcomes)


@pytest.mark.parametrize("damage, expected", [
    (lambda c: c.vits["vit.ines"]["traits"].pop("openness"), "traços"),
    (lambda c: c.vits["vit.ines"]["bonds"].update({"vit.ninguem": {"trust": 1}}), "pessoa desconhecido 'vit.ninguem'"),
    (lambda c: c.vits["vit.lua"]["drives"].update(romance=0.4), "motivação romântica"),
    (lambda c: c.vits["vit.ines"].update(parents=["vit.lua"]), "diferença de idade"),
    (lambda c: c.seeds["prata_jantar"]["stage"][0]["choice"][0]["effects"].append({"telepatia": 1}), "efeito desconhecido"),
    (lambda c: c.houses["casa.prado"]["objects"].append({"type": "piscina", "n": 1}), "objeto desconhecido"),
    (lambda c: c.vits["vit.ines"]["self_image"].update(courage=1.7), "fora de 0..1"),
])
def test_validation_explains_the_mistake(damage, expected):
    c = content_copy()
    damage(c)
    assert any(expected in p for p in validate(c)), validate(c)


def test_no_diagnosis_and_no_real_market_in_story_data():
    """The brief forbids psychiatric labels and real cryptocurrency references."""
    text = " ".join(str(v) for v in content_copy().vits.values()).lower()
    for word in ("depressão", "bipolar", "esquizofr", "borderline", "psicopat", "autis", "bitcoin", "ethereum", "binance"):
        assert not re.search(rf"\b{word}", text), word
