"""Resources of the laboratory: profiles, batched calculations against the reference, and life without any of it."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from vits.compute import profiles

ROOT = Path(__file__).resolve().parents[1]


def test_the_default_never_takes_more_than_four_processes():
    for cpus in (1, 2, 4, 8, 20, 128):
        assert 1 <= profiles.workers(profile=profiles.active("balanced"), cpus=cpus) <= 4


def test_a_profile_chosen_for_a_block_is_undone_after_it(monkeypatch):
    monkeypatch.delenv(profiles.VARIABLE, raising=False)
    with profiles.environment("eco") as p:
        assert p.name == "eco" and os.environ[profiles.VARIABLE] == "eco"
    assert profiles.VARIABLE not in os.environ and profiles.active().name == "balanced"


def test_an_unknown_profile_is_refused():
    with pytest.raises(ValueError):
        profiles.active("turbo")


def test_the_main_process_limits_threads_without_overriding_a_choice(monkeypatch):
    for k in profiles.THREAD_VARIABLES:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("OMP_NUM_THREADS", "2")
    profiles.settle_main()
    assert os.environ["OMP_NUM_THREADS"] == "2" and os.environ["OPENBLAS_NUM_THREADS"] == "4"


def test_the_game_does_not_import_any_optional_library():
    code = "import sys; from vits.simulation import engine; from vits.simulation.scenario import build; w = build(0); engine.run_days(w, 1); print([m for m in ('numpy', 'scipy', 'cupy', 'psutil', 'pynvml') if m in sys.modules])"
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert out.stdout.strip() == "[]", out.stderr


def test_without_a_card_the_calculation_goes_to_the_processor(monkeypatch):
    pytest.importorskip("numpy")
    from vits.compute import backend

    def absent(*a, **k):
        raise backend.Unavailable("nenhuma placa")
    monkeypatch.setattr(backend, "Cuda", absent)
    b, why = backend.pick("gpu")
    assert not b.device and "nenhuma placa" in why


@pytest.mark.parametrize("name", ["impulsos", "telhado", "urnas", "heranca", "populacao", "escolhas", "elenco", "caixa"])
def test_batches_repeat_the_reference_on_the_processor(name):
    pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    from vits.compute import equivalence
    from vits.compute.backend import Backend
    r = equivalence.one(name, Backend(), worlds=4)
    assert r["equal"], r


def test_a_batch_that_does_not_fit_is_halved_and_loses_nothing():
    pytest.importorskip("numpy")
    from vits.compute.backend import Backend, Batches
    b = Backend()
    plan = Batches(b, 1.0, first=64)

    def fn(i, j):
        if j - i > 10:
            raise MemoryError
        return list(range(i, j))
    assert sum(plan.run(100, fn), []) == list(range(100)) and plan.halvings
