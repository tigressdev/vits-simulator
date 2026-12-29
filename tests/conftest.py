"""Shared worlds and helpers. Runs are cached per process: tests must not modify a cached world."""
import copy
import hashlib
import json
from functools import lru_cache

import pytest

from vits.content import load
from vits.simulation import engine
from vits.simulation.scenario import build

DAY = 1440
START = 360
TEXT = {"text", "label", "name", "memo", "title", "card", "loc", "short", "chronicle", "journal", "log", "alerts", "origin", "commands"}


def simulate(seed=0, mode="deep", days=3.0, **kw):
    w = build(seed, mode, **kw)
    engine.run_days(w, days)
    return w


@lru_cache(maxsize=6)
def cached(seed=0, mode="deep", days=9, trace=2):
    return simulate(seed, mode, days, trace=trace)


def strip_text(x):
    """State without prose, so two worlds can be compared by behaviour alone."""
    if isinstance(x, dict):
        return {k: strip_text(v) for k, v in x.items() if k not in TEXT}
    if isinstance(x, (list, tuple)):
        return [strip_text(v) for v in x]
    return x


def behaviour(w) -> str:
    """Fingerprint of everything that happened except the words used to tell it."""
    d = strip_text(w.to_dict())
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def content_copy():
    """Authored content that a test may edit without touching the shared cache."""
    base = load()
    c = copy.copy(base)
    c.vits = {k: copy.deepcopy(v) for k, v in base.vits.items()}
    c.houses = {k: copy.deepcopy(v) for k, v in base.houses.items()}
    c.institutions = {k: copy.deepcopy(v) for k, v in base.institutions.items()}
    c.facts = {k: copy.deepcopy(v) for k, v in base.facts.items()}
    c.seeds = {k: copy.deepcopy(v) for k, v in base.seeds.items()}
    c.places = {k: copy.deepcopy(v) for k, v in base.places.items()}
    c.politics = copy.deepcopy(base.politics)
    c.options = {o["id"]: o for o in c.politics["option"]}
    c.param_meta = copy.deepcopy(base.param_meta)
    return c


@pytest.fixture
def world():
    """A fresh Deep world at the opening minute, free to modify."""
    return build(0, "deep")


@pytest.fixture
def deep():
    return cached(0, "deep", 9)


@pytest.fixture
def lite():
    return cached(0, "lite", 9)
