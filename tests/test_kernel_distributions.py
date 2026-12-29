"""Every family against SciPy, plus truncation, copula and matrix validity."""
import math

import pytest
from hypothesis import given, settings, strategies as st

from vits.simulation import distributions as D
from vits.simulation.linalg import GaussianCopula, check_correlation, cholesky, jacobi_eigen, nearest_correlation
from vits.simulation.rng import RngHub

ss = pytest.importorskip("scipy.stats")
US = [1e-6, .001, .05, .25, .5, .75, .95, .999, 1 - 1e-6]

CONTINUOUS = [
    (D.Uniform(lo=-2, hi=5), ss.uniform(-2, 7)),
    (D.Normal(mu=3, sigma=2), ss.norm(3, 2)),
    (D.Lognormal(median=22, sigma=.4), ss.lognorm(.4, scale=22)),
    (D.Beta(a=2, b=2), ss.beta(2, 2)),
    (D.Beta(a=.7, b=3.5), ss.beta(.7, 3.5)),
    (D.Weibull(k=1.6, scale=4), ss.weibull_min(1.6, scale=4)),
    (D.Weibull(k=.8, scale=9), ss.weibull_min(.8, scale=9)),
    (D.Exponential(scale=3), ss.expon(scale=3)),
    (D.Gamma(k=2.3, scale=1.7), ss.gamma(2.3, scale=1.7)),
    (D.Gamma(k=.6, scale=5), ss.gamma(.6, scale=5)),
]
DISCRETE = [
    (D.Bernoulli(p=.3), ss.bernoulli(.3)),
    (D.Poisson(rate=2.4), ss.poisson(2.4)),
    (D.NegativeBinomial(mu=3, r=1.5), ss.nbinom(1.5, 1.5 / 4.5)),
]


@pytest.mark.parametrize("mine,ref", CONTINUOUS)
def test_quantiles_cdf_and_mean_match_scipy(mine, ref):
    for u in US:
        assert mine.ppf(u) == pytest.approx(ref.ppf(u), rel=1e-7, abs=1e-9)
        x = ref.ppf(u)
        assert mine.cdf(x) == pytest.approx(ref.cdf(x), rel=1e-9, abs=1e-12)
    assert mine.mean() == pytest.approx(ref.mean(), rel=1e-9)


@pytest.mark.parametrize("mine,ref", DISCRETE)
def test_discrete_match_scipy(mine, ref):
    for u in [.01, .2, .5, .69, .71, .9, .99, .9999]:
        assert mine.ppf(u) == ref.ppf(u)
    for k in range(8):
        assert mine.cdf(k) == pytest.approx(ref.cdf(k), abs=1e-12)
    assert mine.mean() == pytest.approx(ref.mean())


def test_sampling_through_streams_matches_theory():
    hub = RngHub(9)
    for i, (mine, ref) in enumerate(CONTINUOUS):
        xs = [mine.ppf(hub.uniform("ks", str(i))) for _ in range(3000)]
        assert ss.kstest(xs, ref.cdf).pvalue > 1e-3, type(mine).__name__


def test_truncation_keeps_shape_instead_of_clipping():
    t = D.build("normal", {"mu": 0, "sigma": 1}, [-1, 2])
    ref = ss.truncnorm(-1, 2)
    hub = RngHub(1)
    xs = [t.ppf(hub.uniform("t")) for _ in range(4000)]
    assert min(xs) > -1 and max(xs) < 2, "no mass piled on the bounds"
    assert ss.kstest(xs, ref.cdf).pvalue > 1e-3


@settings(max_examples=60)
@given(st.floats(.2, 20), st.floats(.2, 20), st.floats(1e-9, 1 - 1e-9))
def test_beta_stays_in_unit_interval_and_inverts(a, b, u):
    x = D.Beta(a=a, b=b).ppf(u)
    assert 0 <= x <= 1
    if 1e-6 < x < 1 - 1e-6:
        assert D.beta_cdf(x, a, b) == pytest.approx(u, abs=1e-6)


@given(st.lists(st.floats(0, 5), min_size=1, max_size=8).filter(lambda w: sum(w) > 1e-6), st.floats(1e-9, 1 - 1e-9))
def test_categorical_never_returns_zero_weight(w, u):
    assert w[D.categorical(u, w)] > 0


def test_invalid_parameters_are_rejected():
    for bad in (lambda: D.Beta(a=0, b=1), lambda: D.Weibull(k=1), lambda: D.Bernoulli(p=1.2),
                lambda: D.Uniform(lo=1, hi=1), lambda: D.categorical(.5, [0, 0]),
                lambda: D.build("normal", {"mu": 0, "sigma": .1}, [50, 60])):
        with pytest.raises(ValueError):
            bad()


def test_eigen_and_cholesky():
    r = [[1, .5, .2], [.5, 1, .3], [.2, .3, 1]]
    w, v = jacobi_eigen(r)
    assert math.fsum(w) == pytest.approx(3)
    for i in range(3):
        for j in range(3):
            assert sum(v[i][k] * w[k] * v[j][k] for k in range(3)) == pytest.approx(r[i][j])
    low = cholesky(r)
    assert sum(low[2][k] * low[1][k] for k in range(3)) == pytest.approx(.3)


def test_invalid_correlation_is_detected_and_repaired():
    bad = [[1, .9, -.9], [.9, 1, .9], [-.9, .9, 1]]  # pairwise plausible, jointly impossible
    assert check_correlation(bad)
    fixed = nearest_correlation(bad)
    assert not check_correlation(fixed, 1e-7)
    # known solution by symmetry: |rho| shrinks to about 0.5
    assert fixed[0][1] == pytest.approx(.5, abs=.01)


def test_copula_reproduces_requested_correlation():
    c = GaussianCopula(["a", "b", "c"], {("a", "b"): .6, ("b", "c"): -.4})
    assert not c.repaired
    hub, z = RngHub(4), []
    for _ in range(6000):
        z.append(c.latent([hub.uniform("cop") for _ in range(3)]))
    a, b, d = zip(*z)
    assert ss.pearsonr(a, b).statistic == pytest.approx(.6, abs=.04)
    assert ss.pearsonr(b, d).statistic == pytest.approx(-.4, abs=.04)
    assert ss.pearsonr(a, d).statistic == pytest.approx(0, abs=.04)
