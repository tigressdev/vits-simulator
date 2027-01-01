"""Visual heredity: what a face inherits, kept apart from what a person wears, how old they are and how they feel.

Fictional art direction, not biology. Each visible trait has two tokens; a child takes one from each parent and shows
one of its two. Nothing here reads or writes psychology, class or ideology, and no function accepts a world's random
streams: every draw comes from its own generator, seeded by name, so portraits can never move a simulation.

Layers, in the order they are applied:

    inherited    skin, hair, eyes, texture, face, detail     fixed at birth
    age          greying, line of the face                   changes with the calendar
    styling      hairstyle, clothing, accessories            chosen, from the wardrobe
    expression   mouth, brow, eyes                           the current feeling
"""
from __future__ import annotations

import random

FIELDS = ("skin", "hair", "eyes", "texture", "face", "detail")
FOUNDERS = {  # tokens carried by people without known parents, per family
    "casa.valenca": ("ivory peach", "blond chestnut", "blue grey green", "straight wavy", "oval long", "clear clear freckles"),
    "casa.varela": ("peach olive", "espresso chestnut", "hazel brown green", "wavy straight", "square oval", "clear clear freckles"),
    "casa.monteiro": ("ivory peach", "chestnut copper", "hazel green blue", "wavy curly", "round oval", "freckles freckles clear"),
    "casa.salles": ("peach ivory", "chestnut brown", "green blue", "straight wavy", "long oval", "clear freckles"),
    "casa.prado": ("olive peach", "espresso brown", "hazel brown", "curly wavy", "square long", "clear clear freckles"),
}
SWATCH = {"ivory": "#f4d6bf", "peach": "#eac0a0", "olive": "#ce9872", "espresso": "#2d1e20", "brown": "#543528", "chestnut": "#754532", "blond": "#bf925a", "copper": "#a44e2c"}
GREY, GREY_FROM = "#b6aaa0", 65
FACE = {"long": "longo", "square": "quadrado", "round": "redondo", "oval": "oval"}           # names used by the drawing code
NATURAL = {"curly": ("cacheado_medio", "cacheado_longo"), "straight": ("repartido", "liso_longo"), "wavy": ("ondulado", "ondulado_longo")}
LOOSE = {"crespo_volumoso", "crespo_curto", "trancas_presas", "cacheado", "ondulado", "liso_longo", "cacheado_longo", "cacheado_medio", "ondulado_longo", "repartido"}
SAME_FATHER = {"vit.iris": "absent-prado", "vit.luca": "absent-prado"}                       # one absent parent, two children
EXPRESSIONS = {"calm": (.2, 0., .9), "glad": (.85, .25, .8), "troubled": (-.55, -.45, .85), "asleep": (.1, 0., 0.)}


def founder(seed: int, person: str, house: str) -> list[list[str]]:
    rng = random.Random(f"{seed}/{person}")
    return [rng.choices(x.split(), k=2) for x in FOUNDERS[house]]


def inherit(seed: int, person: str, one: list[list[str]], other: list[list[str]]) -> list[list[str]]:
    """Tokens of a child. Also the entry point for births during a game."""
    rng = random.Random(f"{seed}/{person}")
    return [[rng.choice(p[i]) for p in (one, other)] for i in range(len(FIELDS))]


def tokens(people: dict[str, dict], seed: int) -> dict[str, list[list[str]]]:
    """Both tokens of every trait. ``people``: id -> {house, parents}."""
    pool: dict[str, list[list[str]]] = {}

    def of(k: str, house: str) -> list[list[str]]:
        if k not in pool:
            parents = list(people[k]["parents"]) if k in people else []
            if not parents:
                pool[k] = founder(seed, k, house)
            else:
                if len(parents) == 1:
                    parents.append(SAME_FATHER.get(k, "unknown-" + k))
                pool[k] = inherit(seed, k, *(of(p, house) for p in parents))
        return pool[k]
    return {k: of(k, x["house"]) for k, x in people.items()}


def visible(seed: int, person: str, pairs: list[list[str]]) -> dict:
    """Which token of each pair shows, and which ones are only carried."""
    rng = random.Random(f"expression/{seed}/{person}")
    shown = dict(zip(FIELDS, map(rng.choice, pairs)))
    return shown | {"carried": [x for f, p in zip(FIELDS, pairs) for x in p if x != shown[f]]}


def profiles(people: dict[str, dict], seed: int = 42) -> dict[str, dict]:
    return {k: visible(seed, k, p) for k, p in tokens(people, seed).items()}


def model(features: dict, age: int, woman: bool, styling: dict, expression: str = "calm") -> dict:
    """Everything the drawing code needs, one layer over the other."""
    look = dict(styling)
    look |= {"skin": SWATCH[features["skin"]], "hair": SWATCH[features["hair"]] if age < GREY_FROM else GREY, "face": FACE[features["face"]]}
    if look["style"] in LOOSE:
        look["style"] = NATURAL[features["texture"]][woman]
    mouth, brow, eyes = EXPRESSIONS[expression]
    return {"look": look, "age": age, "features": {k: features[k] for k in FIELDS}, "face": {"mouth": mouth, "brow": brow, "eyes": eyes}, "expression": expression}
