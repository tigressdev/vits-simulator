"""Random streams: reproducibility, independence, statistical quality."""
import math

import pytest
from hypothesis import given, settings, strategies as st

from vits.simulation.rng import RngHub, splitmix64, to_unit


def test_splitmix64_reference_vector():
    # Published sequence for seed 1234567 (reference C implementation by S. Vigna).
    assert splitmix64(1234567, 5) == [6457827717110365317, 3203168211198807973, 9817491932198370423,
                                      4593380528125082431, 16408922859458223821]


def test_same_seed_same_numbers_and_other_seed_differs():
    a, b, c = RngHub(7), RngHub(7), RngHub(8)
    xs = [a.uniform("decisao", "vit.ines") for _ in range(50)]
    assert xs == [b.uniform("decisao", "vit.ines") for _ in range(50)]
    assert xs != [c.uniform("decisao", "vit.ines") for _ in range(50)]


def test_streams_do_not_couple():
    """Extra draws in one stream never change another stream."""
    quiet, noisy = RngHub(3), RngHub(3)
    for _ in range(137):
        noisy.uniform("ruido", "casa.varela")
        noisy.uniform("decisao", "vit.raul")
    assert [quiet.uniform("decisao", "vit.ines") for _ in range(20)] == \
           [noisy.uniform("decisao", "vit.ines") for _ in range(20)]


def test_day_resynchronises_after_divergence():
    a, b = RngHub(3), RngHub(3)
    a.uniform("decisao", "x")
    for _ in range(9):
        b.uniform("decisao", "x")
    a.day = b.day = 2
    assert a.uniform("decisao", "x") == b.uniform("decisao", "x")


@given(st.integers(0, 2 ** 64 - 1))
def test_unit_interval_is_open(bits):
    assert 0.0 < to_unit(bits) < 1.0


@settings(max_examples=40)
@given(st.lists(st.tuples(st.sampled_from(["a", "b", "c"]), st.sampled_from(["x", "y"])), max_size=30), st.integers(0, 5))
def test_roundtrip_continues_identically(draws, day):
    hub = RngHub(11)
    hub.day = day
    for s, e in draws:
        hub.uniform(s, e)
    copy = RngHub.from_dict(hub.to_dict())
    for s, e in draws + [("novo", "z")]:
        assert hub.uniform(s, e) == copy.uniform(s, e)


def test_uniformity_and_cross_stream_correlation():
    stats = pytest.importorskip("scipy.stats")
    hub, n = RngHub(2024), 20000
    a = [hub.uniform("s1", "e") for _ in range(n)]
    b = [hub.uniform("s2", "e") for _ in range(n)]
    assert stats.kstest(a, "uniform").pvalue > 1e-3
    assert abs(stats.pearsonr(a, b).statistic) < 4 / math.sqrt(n)
    assert abs(stats.pearsonr(a[:-1], a[1:]).statistic) < 4 / math.sqrt(n)
    # first number of consecutive days, the pattern most used by the engine
    firsts = []
    for d in range(4000):
        hub.day = d
        firsts.append(hub.uniform("s3", "e"))
    assert stats.kstest(firsts, "uniform").pvalue > 1e-3
    assert abs(stats.pearsonr(firsts[:-1], firsts[1:]).statistic) < 4 / math.sqrt(len(firsts))


def test_tiebreak_is_fair():
    hub, wins = RngHub(5), 0
    for t in range(4000):
        wins += hub.tiebreak(t, "vit.amalia") < hub.tiebreak(t, "vit.yara")
    assert abs(wins / 4000 - .5) < .04
