"""Appearance is inherited by its own random streams and says nothing about the person."""
import inspect
import json

from product import heredity as H
from product.api.server import ROOT
from product.localisation import words as W


def family(w):
    return {k: {"house": v.house, "parents": list(v.parents)} for k, v in w.vits.items()}


def test_profiles_repeat_and_match_the_published_portraits(week):
    people = family(week[0])
    a = H.profiles(people)
    assert set(a) == set(W.PEOPLE) and a == H.profiles(people) != H.profiles(people, 43)
    kept = json.loads((ROOT / "heredity/features.json").read_text(encoding="utf8"))
    for k, f in a.items():
        assert all(kept[k][x] == f[x] for x in H.FIELDS), k


def test_children_carry_one_token_of_each_parent(week):
    people = family(week[0])
    t = H.tokens(people, 42)
    checked = 0
    for k, x in people.items():
        if len(x["parents"]) == 2:
            one, other = (t[p] for p in x["parents"])
            assert all(c[0] in a and c[1] in b for c, a, b in zip(t[k], one, other)), k
            checked += 1
    assert checked == 5                 # the couples whose two parents both live in Port-Lune


def test_a_birth_during_a_game_uses_the_same_entrance():
    one, other = H.founder(42, "vit.x", "casa.varela"), H.founder(42, "vit.y", "casa.prado")
    child = H.inherit(42, "vit.new", one, other)
    assert child == H.inherit(42, "vit.new", one, other) and set(H.visible(42, "vit.new", child)) == {*H.FIELDS, "carried"}


def test_appearance_never_reads_character():
    source = inspect.getsource(H)
    for word in ("traits", "drives", "politics", "iq", "moral"):
        assert f".{word}" not in source and f'["{word}"]' not in source
